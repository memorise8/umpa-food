from dataclasses import dataclass
from datetime import timedelta
from typing import Final, assert_never

from app.meal_plan_schemas import DAYS_PER_WEEK, MealSlot, PlannedMealContract
from app.services.meal_plans import (
    EligibleRecipeCandidates,
    InfeasibleRecipeEligibility,
    RecipeEligibilityRequest,
    eligible_recipes,
)
from app.services.optimization_models import OptimizationCandidate, OptimizationRequest

SLOT_ORDER: Final = (MealSlot.BREAKFAST, MealSlot.LUNCH, MealSlot.DINNER)


@dataclass(frozen=True, slots=True)
class PlanningSlot:
    day_offset: int
    slot: MealSlot
    candidates: tuple[OptimizationCandidate, ...]


def planning_slots(request: OptimizationRequest) -> tuple[PlanningSlot, ...] | None:
    expected_coordinates = {
        (request.week_start + timedelta(days=day_offset), slot)
        for day_offset in range(request.period_weeks * DAYS_PER_WEEK)
        for slot in SLOT_ORDER
    }
    locked_coordinates = {(locked.plan_date, locked.slot) for locked in request.locked_meals}
    if len(locked_coordinates) != len(request.locked_meals) or not locked_coordinates.issubset(
        expected_coordinates
    ):
        return None
    by_id = {candidate.recipe.recipe_id: candidate for candidate in request.candidates}
    slots: list[PlanningSlot] = []
    for day_offset in range(request.period_weeks * DAYS_PER_WEEK):
        plan_date = request.week_start + timedelta(days=day_offset)
        for slot in SLOT_ORDER:
            locked_id = next(
                (
                    locked.recipe_id
                    for locked in request.locked_meals
                    if locked.plan_date == plan_date and locked.slot is slot
                ),
                None,
            )
            if locked_id is not None:
                locked_candidate = by_id.get(locked_id)
                if locked_candidate is None:
                    return None
                slots.append(
                    PlanningSlot(
                        day_offset=day_offset,
                        slot=slot,
                        candidates=(locked_candidate,),
                    )
                )
                continue
            result = eligible_recipes(
                RecipeEligibilityRequest(
                    plan_date=plan_date,
                    slot=slot,
                    preferences=request.preferences,
                    candidates=tuple(
                        candidate.recipe
                        for candidate in sorted(request.candidates, key=candidate_sort_key)
                    ),
                )
            )
            match result:
                case EligibleRecipeCandidates(candidates=eligible):
                    candidates = tuple(by_id[candidate.recipe_id] for candidate in eligible)
                case InfeasibleRecipeEligibility():
                    return None
                case unreachable:
                    assert_never(unreachable)
            if request.breakfast_simple and slot is MealSlot.BREAKFAST:
                candidates = tuple(
                    candidate for candidate in candidates if candidate.simple_breakfast
                )
            if not candidates:
                return None
            slots.append(
                PlanningSlot(
                    day_offset=day_offset,
                    slot=slot,
                    candidates=candidates,
                )
            )
    return tuple(slots)


def planned_meal(
    request: OptimizationRequest,
    planning_slot: PlanningSlot,
    recipe_id: str,
) -> PlannedMealContract:
    plan_date = request.week_start + timedelta(days=planning_slot.day_offset)
    return PlannedMealContract(
        plan_date=plan_date,
        slot=planning_slot.slot,
        recipe_id=recipe_id,
        servings=request.member_count,
        locked=any(
            locked.plan_date == plan_date
            and locked.slot is planning_slot.slot
            and locked.recipe_id == recipe_id
            for locked in request.locked_meals
        ),
    )


def candidate_cost(
    candidate: OptimizationCandidate,
    request: OptimizationRequest,
) -> int:
    weights = request.config.weights
    return (
        candidate.estimated_cost_krw * weights.cost
        - candidate.inventory_score * weights.inventory
        - candidate.reuse_score * weights.reuse
        + candidate.waste_score * weights.waste
        + candidate.recipe.cooking_minutes * weights.time
        - candidate.protein_score * weights.protein
    )


def candidate_sort_key(
    candidate: OptimizationCandidate,
) -> tuple[int, int, str, tuple[str, ...], tuple[str, ...], str]:
    return (
        candidate.estimated_cost_krw,
        candidate.recipe.cooking_minutes,
        candidate.protein_food,
        tuple(sorted(candidate.recipe.ingredient_names)),
        tuple(sorted(slot.value for slot in candidate.recipe.meal_types)),
        candidate.recipe.catalog_key or candidate.recipe.recipe_id,
    )
