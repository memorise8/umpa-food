from dataclasses import dataclass
from datetime import timedelta
from typing import Final

from app.meal_plan_schemas import DAY_COUNT, MealSlot, PlannedMealContract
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
    by_id = {candidate.recipe.recipe_id: candidate for candidate in request.candidates}
    slots: list[PlanningSlot] = []
    for day_offset in range(DAY_COUNT):
        plan_date = request.week_start + timedelta(days=day_offset)
        for slot in SLOT_ORDER:
            result = eligible_recipes(
                RecipeEligibilityRequest(
                    plan_date=plan_date,
                    slot=slot,
                    preferences=request.preferences,
                    candidates=tuple(candidate.recipe for candidate in request.candidates),
                )
            )
            match result:
                case EligibleRecipeCandidates(candidates=eligible):
                    candidates = tuple(by_id[candidate.recipe_id] for candidate in eligible)
                case InfeasibleRecipeEligibility():
                    return None
            if request.breakfast_simple and slot is MealSlot.BREAKFAST:
                candidates = tuple(
                    candidate for candidate in candidates if candidate.simple_breakfast
                )
            locked_id = next(
                (
                    locked.recipe_id
                    for locked in request.locked_meals
                    if locked.plan_date == plan_date and locked.slot is slot
                ),
                None,
            )
            if locked_id is not None:
                candidates = tuple(
                    candidate for candidate in candidates if candidate.recipe.recipe_id == locked_id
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
