from collections import Counter
from dataclasses import dataclass

from app.meal_plan_schemas import DAYS_PER_WEEK, MealPlanContract
from app.services.optimization_common import (
    PlanningSlot,
    candidate_cost,
    candidate_sort_key,
    planned_meal,
    planning_slots,
)
from app.services.optimization_models import (
    OptimizationCandidate,
    OptimizationRequest,
    SolverFailure,
    SolverFailureReason,
    SolverOutcome,
    SolverPlan,
)


@dataclass(slots=True)
class _SearchState:
    selected: list[OptimizationCandidate]
    counts: Counter[str]
    protein_foods: set[str]
    weekly_costs_krw: list[int]
    visited_nodes: int = 0


@dataclass(frozen=True, slots=True)
class _SearchProblem:
    request: OptimizationRequest
    slots: tuple[PlanningSlot, ...]


@dataclass(frozen=True, slots=True)
class _SelectionContext:
    problem: _SearchProblem
    index: int


def solve_greedily(request: OptimizationRequest) -> SolverOutcome:
    slots = planning_slots(request)
    if slots is None:
        return SolverFailure(reason=SolverFailureReason.FALLBACK_INFEASIBLE)
    problem = _SearchProblem(request=request, slots=slots)
    state = _SearchState(
        selected=[],
        counts=Counter(),
        protein_foods=set(),
        weekly_costs_krw=[0] * request.period_weeks,
    )
    if not _search(problem, state, 0):
        return SolverFailure(reason=SolverFailureReason.FALLBACK_INFEASIBLE)
    meals = tuple(
        planned_meal(request, slot, candidate.recipe.recipe_id)
        for slot, candidate in zip(slots, state.selected, strict=True)
    )
    return SolverPlan(
        plan=MealPlanContract(
            week_start=request.week_start,
            period_weeks=request.period_weeks,
            member_count=request.member_count,
            meals=meals,
        )
    )


def _search(
    problem: _SearchProblem,
    state: _SearchState,
    index: int,
) -> bool:
    if index == len(problem.slots):
        return len(state.protein_foods) >= problem.request.config.minimum_protein_foods
    if state.visited_nodes >= problem.request.config.greedy_node_limit:
        return False
    slot = problem.slots[index]
    needs_protein_variety = len(state.protein_foods) < problem.request.config.minimum_protein_foods
    ordered = sorted(
        slot.candidates,
        key=lambda candidate: (
            needs_protein_variety and candidate.protein_food in state.protein_foods,
            candidate_cost(candidate, problem.request)
            + state.counts[candidate.recipe.recipe_id] * problem.request.config.weights.repetition,
            candidate_sort_key(candidate),
        ),
    )
    for candidate in ordered:
        if state.visited_nodes >= problem.request.config.greedy_node_limit:
            return False
        state.visited_nodes += 1
        context = _SelectionContext(
            problem=problem,
            index=index,
        )
        if not _can_select(context, state, candidate):
            continue
        recipe_id = candidate.recipe.recipe_id
        state.selected.append(candidate)
        state.counts[recipe_id] += 1
        previous_foods = set(state.protein_foods)
        state.protein_foods.add(candidate.protein_food)
        week_index = slot.day_offset // DAYS_PER_WEEK
        state.weekly_costs_krw[week_index] += candidate.estimated_cost_krw
        if _search(problem, state, index + 1):
            return True
        state.weekly_costs_krw[week_index] -= candidate.estimated_cost_krw
        state.protein_foods.clear()
        state.protein_foods.update(previous_foods)
        state.counts[recipe_id] -= 1
        state.selected.pop()
    return False


def _can_select(
    context: _SelectionContext,
    state: _SearchState,
    candidate: OptimizationCandidate,
) -> bool:
    recipe_id = candidate.recipe.recipe_id
    if state.selected and state.selected[-1].recipe.recipe_id == recipe_id:
        return False
    next_index = context.index + 1
    if next_index < len(context.problem.slots):
        next_candidates = context.problem.slots[next_index].candidates
        if all(item.recipe.recipe_id == recipe_id for item in next_candidates):
            return False
    request = context.problem.request
    week_index = context.problem.slots[context.index].day_offset // DAYS_PER_WEEK
    if (
        state.weekly_costs_krw[week_index] + candidate.estimated_cost_krw
        > request.weekly_budget_krw
    ):
        return False
    possible_foods = state.protein_foods | {candidate.protein_food}
    for remaining_slot in context.problem.slots[context.index + 1 :]:
        possible_foods.update(item.protein_food for item in remaining_slot.candidates)
    return len(possible_foods) >= request.config.minimum_protein_foods
