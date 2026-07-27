from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.main import create_app
from app.meal_plan_schemas import PlannedMealResponse
from app.models import Household, MealPlan, User
from app.planner_schemas import MealPlanApiResponse, MealPlanOptimizationResponse
from app.seed import seed_database

WEEK_START = date(2026, 7, 27)


@dataclass(frozen=True, slots=True)
class PlannerApiFixture:
    client: TestClient
    factory: sessionmaker[Session]


@pytest.fixture
def planner_api(tmp_path: Path) -> Iterator[PlannerApiFixture]:
    database_url = f"sqlite:///{tmp_path / 'planner-api.db'}"
    config = Config("alembic.ini")
    config.set_main_option("sqlalchemy.url", database_url)
    command.upgrade(config, "head")
    engine = create_engine(database_url, connect_args={"check_same_thread": False})
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    seed_database(factory)

    with TestClient(create_app(factory)) as client:
        yield PlannerApiFixture(client=client, factory=factory)

    engine.dispose()


def _generate(client: TestClient) -> MealPlanApiResponse:
    response = client.post(
        "/api/meal-plans/generate",
        json={"week_start": WEEK_START.isoformat()},
    )
    assert response.status_code == 201
    return MealPlanApiResponse.model_validate(response.json())


def _friday_dinner(plan: MealPlanApiResponse) -> PlannedMealResponse:
    friday = next(day for day in plan.days if day.plan_date == date(2026, 7, 31))
    return next(meal for meal in friday.meals if meal.slot == "dinner")


def test_generate_get_lock_and_optimize_preserves_friday_dinner(
    planner_api: PlannerApiFixture,
) -> None:
    # Given
    planner_client = planner_api.client
    generated = _generate(planner_client)
    plan_id = generated.id
    friday_dinner = _friday_dinner(generated)
    lock_response = planner_client.post(f"/api/planned-meals/{friday_dinner.id}/lock")

    # When
    optimized = planner_client.post(f"/api/meal-plans/{plan_id}/optimize", json={})
    readback = planner_client.get(f"/api/meal-plans/{plan_id}")

    # Then
    assert lock_response.status_code == 200
    assert optimized.status_code == 200
    assert readback.status_code == 200
    readback_plan = MealPlanApiResponse.model_validate(readback.json())
    optimized_plan = MealPlanOptimizationResponse.model_validate(optimized.json())
    assert len(readback_plan.days) == 7
    assert sum(len(day.meals) for day in readback_plan.days) == 21
    assert _friday_dinner(readback_plan) == friday_dinner.model_copy(update={"locked": True})
    assert (
        optimized_plan.meal_plan.summary.estimated_cost_krw
        <= optimized_plan.meal_plan.summary.weekly_budget_krw
    )
    assert isinstance(optimized_plan.differences, list)


def test_shopping_purchase_flow_is_idempotent_and_updates_forecast(
    planner_api: PlannerApiFixture,
) -> None:
    # Given
    planner_client = planner_api.client
    plan = _generate(planner_client)
    plan_id = plan.id
    first_recipe_id = plan.days[0].meals[0].recipe_id
    recipe = planner_client.get(f"/api/recipes/{first_recipe_id}").json()
    household = planner_client.get("/api/household").json()
    ingredient = recipe["ingredients"][0]
    pantry_create = planner_client.post(
        "/api/pantry",
        json={
            "household_id": household["id"],
            "ingredient_id": ingredient["ingredient_id"],
            "quantity": 1,
            "unit": ingredient["unit"],
            "storage_location": "room",
        },
    )
    assert pantry_create.status_code == 201
    before_pantry = planner_client.get("/api/pantry").json()
    create_payload = {
        "idempotency_key": "shopping-first",
        "as_of": "2026-07-26T12:00:00Z",
    }

    # When
    created = planner_client.post(
        f"/api/meal-plans/{plan_id}/shopping-list",
        json=create_payload,
    )
    duplicate = planner_client.post(
        f"/api/meal-plans/{plan_id}/shopping-list",
        json=create_payload,
    )
    after_pantry = planner_client.get("/api/pantry").json()

    # Then
    assert created.status_code == 201
    assert duplicate.status_code == 201
    assert duplicate.json()["id"] == created.json()["id"]
    assert before_pantry != after_pantry
    shopping_id = created.json()["id"]
    readback = planner_client.get(f"/api/shopping-lists/{shopping_id}")
    assert readback.status_code == 200
    item = readback.json()["items"][0]
    checked = planner_client.patch(
        f"/api/shopping-list-items/{item['id']}",
        json={"checked": True},
    )
    assert checked.status_code == 200
    assert checked.json()["checked"] is True
    purchase = planner_client.post(
        "/api/purchases",
        json={
            "shopping_list_item_id": item["id"],
            "quantity": item["package_size"],
            "unit": item["package_unit"],
            "actual_price_krw": item["estimated_price_krw"] + 1234,
            "idempotency_key": "purchase-first",
            "purchased_at": "2026-07-26T13:00:00Z",
        },
    )
    assert purchase.status_code == 201
    history = planner_client.get("/api/purchases/history")
    assert history.status_code == 200
    assert [record["id"] for record in history.json()] == [purchase.json()["id"]]
    repriced = planner_client.post(
        f"/api/meal-plans/{plan_id}/shopping-list",
        json={
            "idempotency_key": "shopping-repriced",
            "as_of": "2026-07-26T14:00:00Z",
        },
    )
    observed_item = next(
        candidate
        for candidate in repriced.json()["items"]
        if candidate["ingredient_id"] == item["ingredient_id"]
    )
    assert observed_item["price_source"] == "household_median"
    assert observed_item["estimated_price_krw"] != item["estimated_price_krw"]


def test_planner_api_returns_typed_errors_for_invalid_lock_and_budget(
    planner_api: PlannerApiFixture,
) -> None:
    # Given
    planner_client = planner_api.client
    malformed = planner_client.get("/api/meal-plans/not-a-uuid")
    plan = _generate(planner_client)
    dinner = _friday_dinner(plan)
    planner_client.post(f"/api/planned-meals/{dinner.id}/lock")
    recipes = planner_client.get("/api/recipes").json()
    replacement = next(recipe for recipe in recipes if recipe["id"] != dinner.recipe_id)

    # When
    locked_replace = planner_client.patch(
        f"/api/planned-meals/{dinner.id}",
        json={"recipe_id": replacement["id"], "servings": 4},
    )
    planner_client.patch("/api/household", json={"monthly_budget_krw": 1})
    over_budget = planner_client.post(
        f"/api/meal-plans/{plan.id}/optimize",
        json={},
    )

    # Then
    assert malformed.status_code == 422
    assert malformed.json()["error"]["code"] == "VALIDATION_ERROR"
    assert locked_replace.status_code == 409
    assert locked_replace.json()["error"]["code"] == "LOCKED_MEAL"
    assert over_budget.status_code == 422
    assert over_budget.json()["error"]["code"] == "OVER_BUDGET"


def test_generate_rejects_non_monday_week_start_at_request_boundary(
    planner_api: PlannerApiFixture,
) -> None:
    # Given
    tuesday = date(2026, 7, 28)

    # When
    response = planner_api.client.post(
        "/api/meal-plans/generate",
        json={"week_start": tuesday.isoformat()},
    )

    # Then
    assert response.status_code == 422
    assert response.json()["error"] == {
        "code": "VALIDATION_ERROR",
        "message": "Request validation failed",
        "details": [
            {
                "field": "body",
                "message": "week_start must be a Monday",
                "type": "invalid_week_start",
            }
        ],
    }


def test_demo_household_cannot_read_foreign_plan(
    planner_api: PlannerApiFixture,
) -> None:
    # Given
    with planner_api.factory.begin() as session:
        foreign_household = Household(
            name="foreign",
            owner=User(email="foreign@example.test", display_name="foreign"),
        )
        foreign_plan = MealPlan(household=foreign_household, week_start=WEEK_START)
        session.add(foreign_plan)
        session.flush()
        foreign_id = foreign_plan.id

    # When
    response = planner_api.client.get(f"/api/meal-plans/{foreign_id}")

    # Then
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"
