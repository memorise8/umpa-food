from datetime import date, timedelta
from itertools import pairwise

import pytest

from app.meal_plan_schemas import MealSlot
from app.services.meal_plans import EligibilityPreferences, RecipeCandidate
from app.services.optimization import (
    LockedMeal,
    OptimizationCandidate,
    OptimizationConfig,
    OptimizationConfigError,
    OptimizationMode,
    OptimizationRequest,
    OptimizationResult,
    OptimizationWeights,
    SolverFailure,
    SolverFailureReason,
    optimize_meal_plan,
)
from app.services.optimization_models import SolverFactory

WEEK_START = date(2026, 7, 27)


def _breakfast_candidate(
    recipe_id: str,
    cost: int,
    protein_food: str,
) -> OptimizationCandidate:
    return OptimizationCandidate(
        recipe=RecipeCandidate(
            recipe_id=recipe_id,
            meal_types=frozenset({MealSlot.BREAKFAST}),
            cooking_minutes=5,
            allergens=frozenset(),
            ingredient_names=frozenset(),
        ),
        estimated_cost_krw=cost,
        inventory_score=2,
        reuse_score=1,
        waste_score=0,
        protein_score=3,
        protein_food=protein_food,
        simple_breakfast=True,
    )


def _meal_candidate(
    recipe_id: str,
    cost: int,
    protein_food: str,
) -> OptimizationCandidate:
    return OptimizationCandidate(
        recipe=RecipeCandidate(
            recipe_id=recipe_id,
            meal_types=frozenset({MealSlot.LUNCH, MealSlot.DINNER}),
            cooking_minutes=20,
            allergens=frozenset(),
            ingredient_names=frozenset(),
        ),
        estimated_cost_krw=cost,
        inventory_score=2,
        reuse_score=1,
        waste_score=0,
        protein_score=3,
        protein_food=protein_food,
        simple_breakfast=False,
    )


def _request(
    *,
    locked_meals: tuple[LockedMeal, ...] = (),
    budget: int = 80_000,
    candidates: tuple[OptimizationCandidate, ...] | None = None,
) -> OptimizationRequest:
    available = candidates or (
        _breakfast_candidate("breakfast-a", 500, "egg"),
        _breakfast_candidate("breakfast-b", 600, "tofu"),
        _meal_candidate("meal-a", 1_500, "chicken"),
        _meal_candidate("meal-b", 1_600, "fish"),
        OptimizationCandidate(
            recipe=RecipeCandidate(
                recipe_id="meal-allergen",
                meal_types=frozenset({MealSlot.LUNCH, MealSlot.DINNER}),
                cooking_minutes=1,
                allergens=frozenset({"shellfish"}),
                ingredient_names=frozenset(),
            ),
            estimated_cost_krw=1,
            inventory_score=2,
            reuse_score=1,
            waste_score=0,
            protein_score=3,
            protein_food="shrimp",
            simple_breakfast=False,
        ),
        OptimizationCandidate(
            recipe=RecipeCandidate(
                recipe_id="meal-disliked",
                meal_types=frozenset({MealSlot.LUNCH, MealSlot.DINNER}),
                cooking_minutes=1,
                allergens=frozenset(),
                ingredient_names=frozenset({"cilantro"}),
            ),
            estimated_cost_krw=1,
            inventory_score=2,
            reuse_score=1,
            waste_score=0,
            protein_score=3,
            protein_food="beef",
            simple_breakfast=False,
        ),
        OptimizationCandidate(
            recipe=RecipeCandidate(
                recipe_id="meal-slow",
                meal_types=frozenset({MealSlot.LUNCH, MealSlot.DINNER}),
                cooking_minutes=90,
                allergens=frozenset(),
                ingredient_names=frozenset(),
            ),
            estimated_cost_krw=1,
            inventory_score=2,
            reuse_score=1,
            waste_score=0,
            protein_score=3,
            protein_food="pork",
            simple_breakfast=False,
        ),
    )
    return OptimizationRequest(
        week_start=WEEK_START,
        member_count=2,
        weekly_budget_krw=budget,
        breakfast_simple=True,
        preferences=EligibilityPreferences(
            allergens=frozenset({"shellfish"}),
            disliked_ingredients=frozenset({"cilantro"}),
            weekday_max_cooking_minutes=30,
            weekend_max_cooking_minutes=40,
        ),
        candidates=available,
        locked_meals=locked_meals,
        config=OptimizationConfig(minimum_protein_foods=3),
    )


def _meal_ids(result: OptimizationResult) -> tuple[str, ...]:
    assert result.plan is not None
    return tuple(meal.recipe_id for meal in result.plan.meals)


def _unavailable_solver_factory() -> None:
    return None


def test_repeated_cp_sat_solve_is_identical() -> None:
    # Given
    request = _request()

    # When
    first = optimize_meal_plan(request)
    second = optimize_meal_plan(request)

    # Then
    assert first.mode is OptimizationMode.CP_SAT
    assert first == second


def test_missing_solver_falls_back_deterministically() -> None:
    # Given
    request = _request()

    # When
    result = optimize_meal_plan(request, solver_factory=lambda: None)

    # Then
    assert result.mode is OptimizationMode.GREEDY
    assert result.reason is SolverFailureReason.SOLVER_UNAVAILABLE
    assert result.plan is not None


def test_no_feasible_solver_status_falls_back() -> None:
    # Given
    request = _request()

    # When
    result = optimize_meal_plan(
        request,
        solver_factory=lambda: (
            lambda _request: SolverFailure(reason=SolverFailureReason.NO_FEASIBLE_SOLUTION)
        ),
    )

    # Then
    assert result.mode is OptimizationMode.GREEDY
    assert result.reason is SolverFailureReason.NO_FEASIBLE_SOLUTION
    assert result.plan is not None


def test_locked_meal_is_preserved_by_solver_and_fallback() -> None:
    # Given
    lock = LockedMeal(
        plan_date=WEEK_START + timedelta(days=2),
        slot=MealSlot.DINNER,
        recipe_id="meal-b",
    )
    request = _request(locked_meals=(lock,))

    # When
    solved = optimize_meal_plan(request)
    fallback = optimize_meal_plan(request, solver_factory=lambda: None)

    # Then
    for result in (solved, fallback):
        assert result.plan is not None
        locked = next(
            meal
            for meal in result.plan.meals
            if meal.plan_date == lock.plan_date and meal.slot is lock.slot
        )
        assert locked.recipe_id == lock.recipe_id
        assert locked.locked is True


@pytest.mark.parametrize(
    "solver_factory",
    [None, _unavailable_solver_factory],
    ids=["cp_sat", "greedy"],
)
def test_hard_constraints_are_preserved(
    solver_factory: SolverFactory | None,
) -> None:
    # Given
    request = _request(budget=70_000)
    # When
    result = optimize_meal_plan(request, solver_factory=solver_factory)

    # Then
    assert result.plan is not None
    meals = result.plan.meals
    ids = tuple(meal.recipe_id for meal in meals)
    assert len(meals) == 21
    assert all(
        recipe_id not in ids for recipe_id in ("meal-allergen", "meal-disliked", "meal-slow")
    )
    assert all(left != right for left, right in pairwise(ids))
    for day_offset in range(7):
        day = WEEK_START + timedelta(days=day_offset)
        lunch = next(
            meal for meal in meals if meal.plan_date == day and meal.slot is MealSlot.LUNCH
        )
        dinner = next(
            meal for meal in meals if meal.plan_date == day and meal.slot is MealSlot.DINNER
        )
        assert lunch.recipe_id != dinner.recipe_id
    selected = {candidate.recipe.recipe_id: candidate for candidate in request.candidates}
    assert sum(selected[recipe_id].estimated_cost_krw for recipe_id in ids) <= 70_000
    assert all(
        selected[meal.recipe_id].simple_breakfast
        for meal in meals
        if meal.slot is MealSlot.BREAKFAST
    )
    assert len({selected[recipe_id].protein_food for recipe_id in ids}) >= 3


def test_malformed_weights_are_rejected_at_config_boundary() -> None:
    # Given / When / Then
    with pytest.raises(OptimizationConfigError):
        OptimizationWeights(cost=-1)
