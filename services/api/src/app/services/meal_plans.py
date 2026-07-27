from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Final, Literal
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.meal_plan_schemas import MealPlanContract, MealSlot
from app.models import (
    Household,
    MealPlan,
    MealPlanDay,
    PlannedMeal,
    ShoppingList,
    UserPreference,
)

SEOUL: Final = ZoneInfo("Asia/Seoul")
SATURDAY_INDEX: Final = 5


@dataclass(frozen=True, slots=True)
class EligibilityPreferences:
    allergens: frozenset[str]
    disliked_ingredients: frozenset[str]
    weekday_max_cooking_minutes: int
    weekend_max_cooking_minutes: int


@dataclass(frozen=True, slots=True)
class RecipeCandidate:
    recipe_id: str
    meal_types: frozenset[MealSlot]
    cooking_minutes: int
    allergens: frozenset[str]
    ingredient_names: frozenset[str]
    catalog_key: str = ""


@dataclass(frozen=True, slots=True)
class RecipeEligibilityRequest:
    plan_date: date
    slot: MealSlot
    preferences: EligibilityPreferences
    candidates: tuple[RecipeCandidate, ...]


@dataclass(frozen=True, slots=True)
class EligibleRecipeCandidates:
    candidates: tuple[RecipeCandidate, ...]


@dataclass(frozen=True, slots=True)
class InfeasibleRecipeEligibility:
    plan_date: date
    slot: MealSlot
    code: Literal["NO_ELIGIBLE_RECIPES"] = "NO_ELIGIBLE_RECIPES"


type RecipeEligibilityResult = EligibleRecipeCandidates | InfeasibleRecipeEligibility


@dataclass(frozen=True, slots=True)
class PlannedMealChange:
    recipe_id: str
    servings: int


class LockedMealMutationError(Exception):
    __slots__ = ("planned_meal_id",)

    def __init__(self, planned_meal_id: str) -> None:
        self.planned_meal_id = planned_meal_id
        super().__init__(planned_meal_id)

    def __str__(self) -> str:
        return f"planned meal {self.planned_meal_id} is locked"


type MealPlanRegenerationBlockReason = Literal["locked_meals", "shopping_list"]


class MealPlanRegenerationBlockedError(Exception):
    __slots__ = ("meal_plan_id", "reason")

    def __init__(
        self,
        meal_plan_id: str,
        reason: MealPlanRegenerationBlockReason,
    ) -> None:
        self.meal_plan_id = meal_plan_id
        self.reason = reason
        super().__init__(meal_plan_id, reason)

    def __str__(self) -> str:
        return f"meal plan {self.meal_plan_id} cannot be regenerated: {self.reason}"


class NaivePlanningMomentError(Exception):
    def __str__(self) -> str:
        return "planning moment must include timezone information"


class HouseholdServingsMismatchError(Exception):
    __slots__ = ("expected_servings", "household_id", "requested_servings")

    def __init__(
        self,
        household_id: str,
        expected_servings: int,
        requested_servings: int,
    ) -> None:
        self.household_id = household_id
        self.expected_servings = expected_servings
        self.requested_servings = requested_servings
        super().__init__(household_id, expected_servings, requested_servings)

    def __str__(self) -> str:
        return (
            f"household {self.household_id} requires {self.expected_servings} servings, "
            f"received {self.requested_servings}"
        )


def seoul_week_start(moment: datetime) -> date:
    if moment.tzinfo is None or moment.utcoffset() is None:
        raise NaivePlanningMomentError
    local_date = moment.astimezone(SEOUL).date()
    return local_date - timedelta(days=local_date.weekday())


def eligible_recipes(request: RecipeEligibilityRequest) -> RecipeEligibilityResult:
    restricted_allergens = _normalized(request.preferences.allergens)
    disliked = _normalized(request.preferences.disliked_ingredients)
    max_minutes = (
        request.preferences.weekend_max_cooking_minutes
        if request.plan_date.weekday() >= SATURDAY_INDEX
        else request.preferences.weekday_max_cooking_minutes
    )
    candidates = tuple(
        sorted(
            (
                candidate
                for candidate in request.candidates
                if request.slot in candidate.meal_types
                and candidate.cooking_minutes <= max_minutes
                and _normalized(candidate.allergens).isdisjoint(restricted_allergens)
                and _normalized(candidate.ingredient_names).isdisjoint(disliked)
            ),
            key=lambda candidate: candidate.catalog_key or candidate.recipe_id,
        )
    )
    if candidates:
        return EligibleRecipeCandidates(candidates=candidates)
    return InfeasibleRecipeEligibility(plan_date=request.plan_date, slot=request.slot)


def create_meal_plan(
    factory: sessionmaker[Session],
    household_id: str,
    contract: MealPlanContract,
) -> str:
    with factory.begin() as session:
        household = session.scalars(select(Household).where(Household.id == household_id)).one()
        existing = session.scalar(
            select(MealPlan).where(
                MealPlan.household_id == household_id,
                MealPlan.week_start == contract.week_start,
            )
        )
        if existing is not None:
            shopping_list_id = session.scalar(
                select(ShoppingList.id).where(ShoppingList.meal_plan_id == existing.id).limit(1)
            )
            if shopping_list_id is not None:
                raise MealPlanRegenerationBlockedError(existing.id, "shopping_list")
            locked_meal_id = session.scalar(
                select(PlannedMeal.id)
                .join(MealPlanDay)
                .where(
                    MealPlanDay.meal_plan_id == existing.id,
                    PlannedMeal.locked.is_(True),
                )
                .limit(1)
            )
            if locked_meal_id is not None:
                raise MealPlanRegenerationBlockedError(existing.id, "locked_meals")
            session.delete(existing)
            session.flush()
        expected_servings = session.scalars(
            select(UserPreference.member_count).where(UserPreference.household_id == household_id)
        ).one()
        _require_household_servings(
            household_id,
            expected_servings,
            contract.member_count,
        )
        for meal in contract.meals:
            _require_household_servings(
                household_id,
                expected_servings,
                meal.servings,
            )
        plan = MealPlan(household=household, week_start=contract.week_start)
        days = {
            plan_date: MealPlanDay(meal_plan=plan, plan_date=plan_date)
            for plan_date in sorted({meal.plan_date for meal in contract.meals})
        }
        for meal in contract.meals:
            days[meal.plan_date].meals.append(
                PlannedMeal(
                    recipe_id=meal.recipe_id,
                    slot=meal.slot,
                    servings=expected_servings,
                    locked=meal.locked,
                )
            )
        session.add(plan)
        session.flush()
        return plan.id


def change_planned_meal(
    factory: sessionmaker[Session],
    planned_meal_id: str,
    change: PlannedMealChange,
) -> None:
    with factory.begin() as session:
        meal = session.scalars(select(PlannedMeal).where(PlannedMeal.id == planned_meal_id)).one()
        changed = meal.recipe_id != change.recipe_id or meal.servings != change.servings
        if meal.locked and changed:
            raise LockedMealMutationError(planned_meal_id=meal.id)
        household_id = meal.day.meal_plan.household_id
        expected_servings = session.scalars(
            select(UserPreference.member_count).where(UserPreference.household_id == household_id)
        ).one()
        _require_household_servings(
            household_id,
            expected_servings,
            change.servings,
        )
        meal.recipe_id = change.recipe_id
        meal.servings = change.servings


def _require_household_servings(
    household_id: str,
    expected_servings: int,
    requested_servings: int,
) -> None:
    if requested_servings != expected_servings:
        raise HouseholdServingsMismatchError(
            household_id,
            expected_servings,
            requested_servings,
        )


def _normalized(values: frozenset[str]) -> frozenset[str]:
    return frozenset(value.strip().casefold() for value in values)
