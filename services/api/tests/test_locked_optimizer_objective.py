from collections.abc import Iterator
from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.main import create_app
from app.seed import seed_database
from app.services import greedy_optimizer
from app.services.cp_sat_optimizer import solve_with_cp_sat
from app.services.optimization import (
    LockedMeal,
    OptimizationConfig,
    OptimizationMode,
    optimize_meal_plan,
)
from app.services.optimization_models import OptimizationCandidate, SolverFailure, SolverPlan
from app.services.planner_api import demo_household
from app.services.planner_candidates import optimization_request

WEEK_START = date(2026, 7, 27)


@pytest.fixture
def optimizer_api(tmp_path: Path) -> Iterator[sessionmaker[Session]]:
    database_url = f"sqlite:///{tmp_path / 'locked-objective.db'}"
    config = Config("alembic.ini")
    config.set_main_option("sqlalchemy.url", database_url)
    command.upgrade(config, "head")
    engine = create_engine(database_url, connect_args={"check_same_thread": False})
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    seed_database(factory)
    with TestClient(create_app(factory)):
        yield factory
    engine.dispose()


def test_locked_one_week_preserves_cp_sat_objective_sequence(
    optimizer_api: sessionmaker[Session],
) -> None:
    # Given: a one-week request locked to its CP-SAT-selected final dinner
    with optimizer_api() as session:
        _household, preference = demo_household(session)
        request = optimization_request(session, preference, WEEK_START, (), 1)
    unlocked = solve_with_cp_sat(request)
    assert isinstance(unlocked, SolverPlan)
    final_meal = unlocked.plan.meals[-1]
    locked_request = replace(
        request,
        locked_meals=(
            LockedMeal(
                plan_date=final_meal.plan_date,
                slot=final_meal.slot,
                recipe_id=final_meal.recipe_id,
            ),
        ),
    )
    expected = solve_with_cp_sat(locked_request)
    assert isinstance(expected, SolverPlan)

    # When: the production optimizer solves the identical locked request
    actual = optimize_meal_plan(locked_request)

    # Then: locking does not change the established one-week objective sequence
    assert actual.plan is not None
    assert tuple(meal.recipe_id for meal in actual.plan.meals) == tuple(
        meal.recipe_id for meal in expected.plan.meals
    )


def test_four_week_locked_solver_uses_bounded_deterministic_cp_objective(
    optimizer_api: sessionmaker[Session],
) -> None:
    # Given: a bounded four-week request with its final dinner locked
    with optimizer_api() as session:
        _household, preference = demo_household(session)
        request = optimization_request(session, preference, WEEK_START, (), 4)
    unlocked = optimize_meal_plan(request)
    assert unlocked.plan is not None
    final_meal = unlocked.plan.meals[-1]
    locked_request = replace(
        request,
        locked_meals=(
            LockedMeal(
                plan_date=final_meal.plan_date,
                slot=final_meal.slot,
                recipe_id=final_meal.recipe_id,
            ),
        ),
    )

    # When: production solves the same request across seed and input-order variation
    first = optimize_meal_plan(replace(locked_request, config=OptimizationConfig(random_seed=11)))
    second = optimize_meal_plan(
        replace(
            locked_request,
            candidates=tuple(reversed(locked_request.candidates)),
            config=OptimizationConfig(random_seed=97),
        )
    )

    # Then: both results come from the objective solver with identical selections
    assert first.mode is OptimizationMode.CP_SAT
    assert second.mode is OptimizationMode.CP_SAT
    assert first.plan is not None
    assert second.plan is not None
    assert tuple(meal.recipe_id for meal in first.plan.meals) == tuple(
        meal.recipe_id for meal in second.plan.meals
    )
    retained = first.plan.meals[-1]
    assert retained.recipe_id == final_meal.recipe_id
    assert retained.locked is True


def test_greedy_fallback_stops_at_its_configured_node_limit(
    optimizer_api: sessionmaker[Session],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Given: a four-week fallback limited to two candidate expansions
    with optimizer_api() as session:
        _household, preference = demo_household(session)
        request = optimization_request(session, preference, WEEK_START, (), 4)
    request = replace(
        request,
        config=OptimizationConfig(greedy_node_limit=2),
    )
    observed_expansions = 0
    original_can_select = greedy_optimizer._can_select  # noqa: SLF001

    def count_expansion(
        context: greedy_optimizer._SelectionContext,
        state: greedy_optimizer._SearchState,
        candidate: OptimizationCandidate,
    ) -> bool:
        nonlocal observed_expansions
        observed_expansions += 1
        return original_can_select(context, state, candidate)

    monkeypatch.setattr(greedy_optimizer, "_can_select", count_expansion)

    # When: deterministic fallback search cannot complete within that bound
    result = greedy_optimizer.solve_greedily(request)

    # Then: no open stack frame expands beyond the configured hard cap
    assert isinstance(result, SolverFailure)
    assert observed_expansions == 2
