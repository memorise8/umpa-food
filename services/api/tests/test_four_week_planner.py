from collections.abc import Iterator
from dataclasses import replace
from datetime import date, timedelta
from itertools import pairwise
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.main import create_app
from app.meal_plan_schemas import MealSlot
from app.seed import seed_database
from app.services.optimization import (
    LockedMeal,
    OptimizationConfig,
    SolverFailureReason,
    optimize_meal_plan,
)
from app.services.planner_api import demo_household
from app.services.planner_candidates import optimization_request

WEEK_START = date(2026, 7, 27)


@pytest.fixture
def four_week_api(tmp_path: Path) -> Iterator[tuple[TestClient, sessionmaker[Session]]]:
    database_url = f"sqlite:///{tmp_path / 'four-week.db'}"
    config = Config("alembic.ini")
    config.set_main_option("sqlalchemy.url", database_url)
    command.upgrade(config, "head")
    engine = create_engine(database_url, connect_args={"check_same_thread": False})
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    seed_database(factory)
    with TestClient(create_app(factory)) as client:
        yield client, factory
    engine.dispose()


def test_generate_four_weeks_preserves_weekly_budgets_and_pantry(
    four_week_api: tuple[TestClient, sessionmaker[Session]],
) -> None:
    # Given: a seeded household with an unchanged pantry snapshot
    client, _factory = four_week_api
    pantry_before = client.get("/api/pantry").json()

    # When: the client requests a four-week plan
    response = client.post(
        "/api/meal-plans/generate",
        json={"period_weeks": 4, "week_start": WEEK_START.isoformat()},
    )

    # Then: 28 days and 84 slots are returned without consuming pantry stock
    assert response.status_code == 201
    plan = response.json()
    assert plan["period_weeks"] == 4
    assert len(plan["days"]) == 28
    assert sum(len(day["meals"]) for day in plan["days"]) == 84
    assert client.get("/api/pantry").json() == pantry_before
    recipe_costs = {
        recipe["id"]: recipe["estimated_cost_krw"] for recipe in client.get("/api/recipes").json()
    }
    for week_index in range(4):
        week = plan["days"][week_index * 7 : (week_index + 1) * 7]
        weekly_cost = sum(recipe_costs[meal["recipe_id"]] for day in week for meal in day["meals"])
        assert weekly_cost <= plan["summary"]["weekly_budget_krw"]


def test_generate_four_weeks_replaces_an_uncommitted_one_week_plan_safely(
    four_week_api: tuple[TestClient, sessionmaker[Session]],
) -> None:
    # Given: an unlocked one-week plan for the requested start date
    client, _factory = four_week_api
    pantry_before = client.get("/api/pantry").json()
    first = client.post(
        "/api/meal-plans/generate",
        json={"period_weeks": 1, "week_start": WEEK_START.isoformat()},
    ).json()

    # When: the household confirms a four-week regeneration for the same date
    replacement = client.post(
        "/api/meal-plans/generate",
        json={"period_weeks": 4, "week_start": WEEK_START.isoformat()},
    )

    # Then: the draft is replaced without consuming pantry or retaining the stale plan
    assert replacement.status_code == 201
    replacement_plan = replacement.json()
    assert replacement_plan["id"] != first["id"]
    assert replacement_plan["period_weeks"] == 4
    assert len(replacement_plan["days"]) == 28
    assert client.get(f"/api/meal-plans/{first['id']}").status_code == 404
    assert client.get("/api/pantry").json() == pantry_before


def test_regeneration_preserves_a_locked_plan(
    four_week_api: tuple[TestClient, sessionmaker[Session]],
) -> None:
    # Given: a one-week plan with a confirmed locked meal
    client, _factory = four_week_api
    plan = client.post(
        "/api/meal-plans/generate",
        json={"period_weeks": 1, "week_start": WEEK_START.isoformat()},
    ).json()
    locked_meal = plan["days"][0]["meals"][0]
    assert client.post(f"/api/planned-meals/{locked_meal['id']}/lock").status_code == 200

    # When: a different duration is requested for the same start date
    replacement = client.post(
        "/api/meal-plans/generate",
        json={"period_weeks": 4, "week_start": WEEK_START.isoformat()},
    )

    # Then: replacement is blocked and the locked plan is unchanged
    assert replacement.status_code == 409
    assert replacement.json()["error"]["code"] == "MEAL_PLAN_REGENERATION_BLOCKED"
    assert replacement.json()["error"]["details"]["reason"] == "locked_meals"
    readback = client.get(f"/api/meal-plans/{plan['id']}").json()
    retained = next(
        meal for day in readback["days"] for meal in day["meals"] if meal["id"] == locked_meal["id"]
    )
    assert retained["locked"] is True


def test_regeneration_preserves_a_confirmed_shopping_list(
    four_week_api: tuple[TestClient, sessionmaker[Session]],
) -> None:
    # Given: a one-week plan with a persisted shopping transaction
    client, _factory = four_week_api
    plan = client.post(
        "/api/meal-plans/generate",
        json={"period_weeks": 1, "week_start": WEEK_START.isoformat()},
    ).json()
    shopping = client.post(
        f"/api/meal-plans/{plan['id']}/shopping-list",
        json={"as_of": "2026-07-27T12:00:00Z", "idempotency_key": "regeneration"},
    ).json()

    # When: a different duration is requested for the same start date
    replacement = client.post(
        "/api/meal-plans/generate",
        json={"period_weeks": 4, "week_start": WEEK_START.isoformat()},
    )

    # Then: replacement is blocked and shopping data remains readable
    assert replacement.status_code == 409
    assert replacement.json()["error"]["code"] == "MEAL_PLAN_REGENERATION_BLOCKED"
    assert replacement.json()["error"]["details"]["reason"] == "shopping_list"
    assert client.get(f"/api/shopping-lists/{shopping['id']}").json() == shopping
    assert client.get(f"/api/meal-plans/{plan['id']}").status_code == 200


def test_four_week_lock_survives_optimization_and_infeasible_error_is_typed(
    four_week_api: tuple[TestClient, sessionmaker[Session]],
) -> None:
    # Given: a dinner in the fourth week is locked
    client, _factory = four_week_api
    plan = client.post(
        "/api/meal-plans/generate",
        json={"period_weeks": 4, "week_start": WEEK_START.isoformat()},
    ).json()
    dinner = next(meal for meal in plan["days"][-1]["meals"] if meal["slot"] == MealSlot.DINNER)
    assert client.post(f"/api/planned-meals/{dinner['id']}/lock").status_code == 200

    # When: optimization runs once successfully and once with an impossible budget
    optimized = client.post(f"/api/meal-plans/{plan['id']}/optimize", json={})
    client.patch("/api/household", json={"monthly_budget_krw": 1})
    infeasible = client.post(f"/api/meal-plans/{plan['id']}/optimize", json={})

    # Then: the lock remains and the failed solve returns a typed error without mutation
    assert optimized.status_code == 200
    readback = optimized.json()["meal_plan"]
    locked = next(
        meal for day in readback["days"] for meal in day["meals"] if meal["id"] == dinner["id"]
    )
    assert locked["recipe_id"] == dinner["recipe_id"]
    assert locked["locked"] is True
    assert isinstance(optimized.json()["differences"], list)
    assert infeasible.status_code == 422
    assert infeasible.json()["error"]["code"] == "OVER_BUDGET"


def test_four_week_solver_is_deterministic_across_seed_variation(
    four_week_api: tuple[TestClient, sessionmaker[Session]],
) -> None:
    # Given: identical four-week problems with different solver seed hashes
    _client, factory = four_week_api
    with factory() as session:
        _household, preference = demo_household(session)
        request = optimization_request(session, preference, WEEK_START, (), 4)
    first_request = replace(
        request,
        config=OptimizationConfig(random_seed=11, max_time_seconds=2),
    )
    second_request = replace(
        request,
        config=OptimizationConfig(random_seed=97, max_time_seconds=2),
    )

    # When: both bounded solver runs start fresh
    first = optimize_meal_plan(first_request)
    second = optimize_meal_plan(second_request)

    # Then: the selected sequence is identical
    assert first.plan is not None
    assert second.plan is not None
    assert tuple(meal.recipe_id for meal in first.plan.meals) == tuple(
        meal.recipe_id for meal in second.plan.meals
    )


def test_four_week_solver_retains_every_hard_constraint(
    four_week_api: tuple[TestClient, sessionmaker[Session]],
) -> None:
    # Given: a four-week request with household eligibility and budget constraints
    _client, factory = four_week_api
    with factory() as session:
        _household, preference = demo_household(session)
        request = optimization_request(session, preference, WEEK_START, (), 4)
    request = replace(
        request,
        config=OptimizationConfig(max_time_seconds=1),
    )

    # When: the bounded optimizer solves the full 84-slot problem
    result = optimize_meal_plan(request)

    # Then: every original hard constraint applies across all four weeks
    assert result.plan is not None
    meals = result.plan.meals
    assert len(meals) == 84
    candidates = {candidate.recipe.recipe_id: candidate for candidate in request.candidates}
    selected_ids = tuple(meal.recipe_id for meal in meals)
    assert all(left != right for left, right in pairwise(selected_ids))
    for meal in meals:
        candidate = candidates[meal.recipe_id]
        max_minutes = (
            request.preferences.weekend_max_cooking_minutes
            if meal.plan_date.weekday() >= 5
            else request.preferences.weekday_max_cooking_minutes
        )
        assert candidate.recipe.allergens.isdisjoint(request.preferences.allergens)
        assert candidate.recipe.ingredient_names.isdisjoint(
            request.preferences.disliked_ingredients
        )
        assert candidate.recipe.cooking_minutes <= max_minutes
        if meal.slot is MealSlot.BREAKFAST:
            assert candidate.simple_breakfast
    for week_index in range(4):
        week_start = WEEK_START + timedelta(days=week_index * 7)
        week_end = week_start + timedelta(days=7)
        weekly_cost = sum(
            candidates[meal.recipe_id].estimated_cost_krw
            for meal in meals
            if week_start <= meal.plan_date < week_end
        )
        assert weekly_cost <= request.weekly_budget_krw
    assert len({candidates[meal.recipe_id].protein_food for meal in meals}) >= 3


@pytest.mark.parametrize("day_offset", [3, 28], ids=["ineligible", "stale"])
def test_invalid_lock_is_infeasible(
    four_week_api: tuple[TestClient, sessionmaker[Session]],
    day_offset: int,
) -> None:
    # Given: a lock is ineligible or outside the requested four-week period
    _client, factory = four_week_api
    with factory() as session:
        _household, preference = demo_household(session)
        request = optimization_request(
            session,
            preference,
            WEEK_START,
            (
                LockedMeal(
                    plan_date=WEEK_START + timedelta(days=day_offset),
                    slot=MealSlot.DINNER,
                    recipe_id="stale-recipe",
                ),
            ),
            4,
        )

    # When: the optimizer parses the invalid lock set
    result = optimize_meal_plan(request)

    # Then: it fails deterministically instead of silently dropping the lock
    assert result.plan is None
    assert result.reason is SolverFailureReason.FALLBACK_INFEASIBLE


def test_generate_rejects_malformed_planning_period(
    four_week_api: tuple[TestClient, sessionmaker[Session]],
) -> None:
    # Given / When: a two-week period crosses the request boundary
    client, _factory = four_week_api
    response = client.post(
        "/api/meal-plans/generate",
        json={"period_weeks": 2, "week_start": WEEK_START.isoformat()},
    )

    # Then: validation rejects it with the typed error envelope
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
