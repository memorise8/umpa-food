from typing import assert_never

from app.services.greedy_optimizer import solve_greedily
from app.services.optimization_models import (
    LockedMeal,
    OptimizationCandidate,
    OptimizationConfig,
    OptimizationConfigError,
    OptimizationMode,
    OptimizationRequest,
    OptimizationResult,
    OptimizationSolver,
    OptimizationWeights,
    SolverFactory,
    SolverFailure,
    SolverFailureReason,
    SolverPlan,
)

__all__ = [
    "LockedMeal",
    "OptimizationCandidate",
    "OptimizationConfig",
    "OptimizationConfigError",
    "OptimizationMode",
    "OptimizationRequest",
    "OptimizationResult",
    "OptimizationWeights",
    "SolverFailure",
    "SolverFailureReason",
    "optimize_meal_plan",
]


def optimize_meal_plan(
    request: OptimizationRequest,
    solver_factory: SolverFactory | None = None,
) -> OptimizationResult:
    factory = solver_factory or _default_solver_factory
    solver = factory()
    if solver is None:
        return _fallback(request, SolverFailureReason.SOLVER_UNAVAILABLE)
    outcome = solver(request)
    match outcome:
        case SolverPlan(plan=plan):
            return OptimizationResult(plan=plan, mode=OptimizationMode.CP_SAT)
        case SolverFailure(reason=reason):
            return _fallback(request, reason)
        case unreachable:
            assert_never(unreachable)


def _default_solver_factory() -> OptimizationSolver | None:
    try:
        from app.services.cp_sat_optimizer import solve_with_cp_sat  # noqa: PLC0415
    except ModuleNotFoundError as error:
        if error.name is None or not error.name.startswith("ortools"):
            raise
        return None
    return solve_with_cp_sat


def _fallback(
    request: OptimizationRequest,
    reason: SolverFailureReason,
) -> OptimizationResult:
    outcome = solve_greedily(request)
    match outcome:
        case SolverPlan(plan=plan):
            return OptimizationResult(
                plan=plan,
                mode=OptimizationMode.GREEDY,
                reason=reason,
            )
        case SolverFailure():
            return OptimizationResult(
                plan=None,
                mode=OptimizationMode.GREEDY,
                reason=SolverFailureReason.FALLBACK_INFEASIBLE,
            )
        case unreachable:
            assert_never(unreachable)
