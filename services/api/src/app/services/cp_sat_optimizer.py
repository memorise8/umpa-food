from typing import Final

from ortools.sat.python import cp_model

from app.meal_plan_schemas import DAYS_PER_WEEK, MealPlanContract, MealSlot
from app.services.optimization_common import (
    PlanningSlot,
    candidate_cost,
    candidate_sort_key,
    planned_meal,
    planning_slots,
)
from app.services.optimization_models import (
    OptimizationRequest,
    SolverFailure,
    SolverFailureReason,
    SolverOutcome,
    SolverPlan,
)

DETERMINISTIC_SEARCH_LIMIT: Final = 1.5
FIXED_SEARCH_SEED: Final = 0


def solve_with_cp_sat(request: OptimizationRequest) -> SolverOutcome:
    slots = planning_slots(request)
    if slots is None:
        return SolverFailure(reason=SolverFailureReason.NO_FEASIBLE_SOLUTION)
    model = cp_model.CpModel()
    variables = {
        (slot_index, candidate.recipe.recipe_id): model.new_bool_var(
            f"meal_{slot_index}_{candidate.recipe.recipe_id}"
        )
        for slot_index, slot in enumerate(slots)
        for candidate in slot.candidates
    }
    for slot_index, slot in enumerate(slots):
        model.add_exactly_one(
            variables[slot_index, candidate.recipe.recipe_id] for candidate in slot.candidates
        )
    _add_adjacency_constraints(model, slots, variables)
    for week_index in range(request.period_weeks):
        model.add(
            sum(
                candidate.estimated_cost_krw * variables[slot_index, candidate.recipe.recipe_id]
                for slot_index, slot in enumerate(slots)
                if slot.day_offset // DAYS_PER_WEEK == week_index
                for candidate in slot.candidates
            )
            <= request.weekly_budget_krw
        )
    protein_variables = _add_protein_constraint(model, request, slots, variables)
    ranked_candidates = sorted(request.candidates, key=candidate_sort_key)
    recipe_ids = [candidate.recipe.recipe_id for candidate in ranked_candidates]
    repeated = {}
    for recipe_id in recipe_ids:
        recipe_variables = [
            variable
            for (slot_index, candidate_id), variable in variables.items()
            if candidate_id == recipe_id
        ]
        repeated[recipe_id] = model.new_int_var(0, len(slots), f"repeat_{recipe_id}")
        model.add(repeated[recipe_id] >= sum(recipe_variables) - 1)
    tie_scale = len(slots) * max(len(recipe_ids), 1) + 1
    ranks = {recipe_id: rank for rank, recipe_id in enumerate(recipe_ids)}
    model.minimize(
        sum(
            (candidate_cost(candidate, request) * tie_scale + ranks[candidate.recipe.recipe_id])
            * variables[slot_index, candidate.recipe.recipe_id]
            for slot_index, slot in enumerate(slots)
            for candidate in slot.candidates
        )
        + request.config.weights.repetition * tie_scale * sum(repeated.values())
        - request.config.weights.protein * tie_scale * sum(protein_variables.values())
    )
    model.add_decision_strategy(
        [
            variables[slot_index, candidate.recipe.recipe_id]
            for slot_index, slot in enumerate(slots)
            for candidate in sorted(slot.candidates, key=candidate_sort_key)
        ],
        cp_model.CHOOSE_FIRST,
        cp_model.SELECT_MAX_VALUE,
    )
    model.add_decision_strategy(
        list(repeated.values()),
        cp_model.CHOOSE_FIRST,
        cp_model.SELECT_MIN_VALUE,
    )
    model.add_decision_strategy(
        list(protein_variables.values()),
        cp_model.CHOOSE_FIRST,
        cp_model.SELECT_MAX_VALUE,
    )
    solver = cp_model.CpSolver()
    solver.parameters.random_seed = FIXED_SEARCH_SEED
    solver.parameters.num_search_workers = 1
    solver.parameters.max_deterministic_time = DETERMINISTIC_SEARCH_LIMIT
    solver.parameters.max_time_in_seconds = request.config.max_time_seconds
    solver.parameters.search_branching = cp_model.FIXED_SEARCH
    status = solver.solve(model)
    if status not in (cp_model.FEASIBLE, cp_model.OPTIMAL):
        return SolverFailure(reason=SolverFailureReason.NO_FEASIBLE_SOLUTION)
    meals = tuple(
        planned_meal(
            request,
            slot,
            next(
                candidate.recipe.recipe_id
                for candidate in slot.candidates
                if solver.boolean_value(variables[slot_index, candidate.recipe.recipe_id])
            ),
        )
        for slot_index, slot in enumerate(slots)
    )
    return SolverPlan(
        plan=MealPlanContract(
            week_start=request.week_start,
            period_weeks=request.period_weeks,
            member_count=request.member_count,
            meals=meals,
        )
    )


def _add_adjacency_constraints(
    model: cp_model.CpModel,
    slots: tuple[PlanningSlot, ...],
    variables: dict[tuple[int, str], cp_model.IntVar],
) -> None:
    for slot_index in range(len(slots) - 1):
        left_ids = {candidate.recipe.recipe_id for candidate in slots[slot_index].candidates}
        right_ids = {candidate.recipe.recipe_id for candidate in slots[slot_index + 1].candidates}
        for recipe_id in sorted(left_ids & right_ids):
            model.add(variables[slot_index, recipe_id] + variables[slot_index + 1, recipe_id] <= 1)
    for slot_index, slot in enumerate(slots):
        if slot.slot is not MealSlot.LUNCH:
            continue
        dinner_index = slot_index + 1
        lunch_ids = {candidate.recipe.recipe_id for candidate in slot.candidates}
        dinner_ids = {candidate.recipe.recipe_id for candidate in slots[dinner_index].candidates}
        for recipe_id in sorted(lunch_ids & dinner_ids):
            model.add(variables[slot_index, recipe_id] + variables[dinner_index, recipe_id] <= 1)


def _add_protein_constraint(
    model: cp_model.CpModel,
    request: OptimizationRequest,
    slots: tuple[PlanningSlot, ...],
    variables: dict[tuple[int, str], cp_model.IntVar],
) -> dict[str, cp_model.IntVar]:
    protein_foods = sorted(
        {candidate.protein_food for slot in slots for candidate in slot.candidates}
    )
    used = {food: model.new_bool_var(f"protein_{food}") for food in protein_foods}
    for food in protein_foods:
        selected = [
            variables[slot_index, candidate.recipe.recipe_id]
            for slot_index, slot in enumerate(slots)
            for candidate in slot.candidates
            if candidate.protein_food == food
        ]
        for variable in selected:
            model.add(variable <= used[food])
        model.add(used[food] <= sum(selected))
    model.add(sum(used.values()) >= request.config.minimum_protein_foods)
    return used
