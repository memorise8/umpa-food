from datetime import UTC, date, datetime, timedelta

import pytest
from pydantic import ValidationError

from app.meal_plan_schemas import MealPlanContract, MealSlot, PlannedMealContract
from app.services.meal_plans import (
    EligibilityPreferences,
    EligibleRecipeCandidates,
    InfeasibleRecipeEligibility,
    NaivePlanningMomentError,
    RecipeCandidate,
    RecipeEligibilityRequest,
    eligible_recipes,
    seoul_week_start,
)


def _contract_meals(week_start: date, member_count: int) -> tuple[PlannedMealContract, ...]:
    return tuple(
        PlannedMealContract(
            plan_date=week_start + timedelta(days=offset),
            slot=slot,
            recipe_id=f"{slot}-{offset}",
            servings=member_count,
        )
        for offset in range(7)
        for slot in MealSlot
    )


def _candidate(
    recipe_id: str,
    *,
    minutes: int = 20,
    allergens: frozenset[str] = frozenset(),
    ingredients: frozenset[str] = frozenset(),
) -> RecipeCandidate:
    return RecipeCandidate(
        recipe_id=recipe_id,
        meal_types=frozenset({MealSlot.LUNCH, MealSlot.DINNER}),
        cooking_minutes=minutes,
        allergens=allergens,
        ingredient_names=ingredients,
    )


def test_seoul_week_start_uses_local_monday_across_utc_boundary() -> None:
    # Given: Sunday in UTC is already Monday in Seoul.
    moment = datetime(2026, 7, 26, 15, 30, tzinfo=UTC)

    # When
    result = seoul_week_start(moment)

    # Then
    assert result == date(2026, 7, 27)


def test_seoul_week_start_rejects_timezone_naive_moment() -> None:
    # Given
    moment = datetime(2026, 7, 26, 15, 30, tzinfo=UTC).replace(tzinfo=None)

    # When / Then
    with pytest.raises(NaivePlanningMomentError):
        seoul_week_start(moment)


def test_meal_plan_contract_accepts_three_slots_with_household_servings() -> None:
    # Given
    week_start = date(2026, 7, 27)

    # When
    contract = MealPlanContract(
        week_start=week_start,
        member_count=4,
        meals=_contract_meals(week_start, 4),
    )

    # Then
    assert len(contract.meals) == 21
    assert {meal.slot for meal in contract.meals} == set(MealSlot)
    assert {meal.servings for meal in contract.meals} == {4}


def test_meal_plan_contract_rejects_matching_lunch_and_dinner() -> None:
    # Given
    week_start = date(2026, 7, 27)
    meals = list(_contract_meals(week_start, 4))
    meals[2] = meals[2].model_copy(update={"recipe_id": meals[1].recipe_id})

    # When / Then
    with pytest.raises(ValidationError) as exception_info:
        MealPlanContract(week_start=week_start, member_count=4, meals=tuple(meals))
    assert exception_info.value.errors()[0]["type"] == "duplicate_lunch_dinner"


def test_meal_plan_contract_rejects_non_monday_week_start() -> None:
    # Given
    sunday = date(2026, 7, 26)

    # When / Then
    with pytest.raises(ValidationError) as exception_info:
        MealPlanContract(
            week_start=sunday,
            member_count=4,
            meals=_contract_meals(sunday, 4),
        )
    assert exception_info.value.errors()[0]["type"] == "invalid_week_start"


def test_planned_meal_contract_rejects_unknown_slot() -> None:
    # Given
    malformed = {
        "plan_date": "2026-07-27",
        "slot": "snack",
        "recipe_id": "recipe-1",
        "servings": 4,
    }

    # When / Then
    with pytest.raises(ValidationError) as exception_info:
        PlannedMealContract.model_validate(malformed)
    assert exception_info.value.errors()[0]["type"] == "enum"


def test_eligibility_excludes_allergens_and_disliked_ingredients() -> None:
    # Given
    request = RecipeEligibilityRequest(
        plan_date=date(2026, 7, 27),
        slot=MealSlot.DINNER,
        preferences=EligibilityPreferences(
            allergens=frozenset({" EGG "}),
            disliked_ingredients=frozenset({"고수"}),
            weekday_max_cooking_minutes=30,
            weekend_max_cooking_minutes=60,
        ),
        candidates=(
            _candidate("safe"),
            _candidate("allergen", allergens=frozenset({"egg"})),
            _candidate("disliked", ingredients=frozenset({"고수"})),
        ),
    )

    # When
    result = eligible_recipes(request)

    # Then
    assert result == EligibleRecipeCandidates(candidates=(_candidate("safe"),))


@pytest.mark.parametrize(
    ("plan_date", "expected_ids"),
    [
        (date(2026, 7, 27), ("quick",)),
        (date(2026, 8, 1), ("quick", "weekend")),
    ],
)
def test_eligibility_applies_weekday_and_weekend_cooking_limits(
    plan_date: date,
    expected_ids: tuple[str, ...],
) -> None:
    # Given
    request = RecipeEligibilityRequest(
        plan_date=plan_date,
        slot=MealSlot.LUNCH,
        preferences=EligibilityPreferences(
            allergens=frozenset(),
            disliked_ingredients=frozenset(),
            weekday_max_cooking_minutes=30,
            weekend_max_cooking_minutes=60,
        ),
        candidates=(
            _candidate("weekend", minutes=50),
            _candidate("quick", minutes=20),
            _candidate("too-slow", minutes=70),
        ),
    )

    # When
    result = eligible_recipes(request)

    # Then
    assert isinstance(result, EligibleRecipeCandidates)
    assert tuple(candidate.recipe_id for candidate in result.candidates) == expected_ids


def test_eligibility_returns_typed_infeasible_result_without_candidates() -> None:
    # Given
    request = RecipeEligibilityRequest(
        plan_date=date(2026, 7, 27),
        slot=MealSlot.BREAKFAST,
        preferences=EligibilityPreferences(
            allergens=frozenset(),
            disliked_ingredients=frozenset(),
            weekday_max_cooking_minutes=30,
            weekend_max_cooking_minutes=60,
        ),
        candidates=(_candidate("dinner-only"),),
    )

    # When
    result = eligible_recipes(request)

    # Then
    assert result == InfeasibleRecipeEligibility(
        plan_date=date(2026, 7, 27),
        slot=MealSlot.BREAKFAST,
    )
