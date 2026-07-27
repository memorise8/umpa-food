from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date
from enum import StrEnum
from math import isfinite
from typing import Final, Literal

from app.meal_plan_schemas import MealPlanContract, MealSlot
from app.services.meal_plans import EligibilityPreferences, RecipeCandidate

DEFAULT_SOLVER_SECONDS: Final = 5.0


class OptimizationConfigError(Exception):
    __slots__ = ("field_name", "value")

    def __init__(self, field_name: str, value: float) -> None:
        self.field_name = field_name
        self.value = value
        super().__init__(field_name, value)

    def __str__(self) -> str:
        return f"{self.field_name} has invalid optimization value {self.value}"


@dataclass(frozen=True, slots=True)
class OptimizationWeights:
    cost: int = 10
    inventory: int = 5
    reuse: int = 4
    waste: int = 6
    repetition: int = 20
    time: int = 1
    protein: int = 2

    def __post_init__(self) -> None:
        for field_name in self.__dataclass_fields__:
            value = getattr(self, field_name)
            if value < 0:
                raise OptimizationConfigError(field_name, value)


@dataclass(frozen=True, slots=True)
class OptimizationConfig:
    weights: OptimizationWeights = field(default_factory=OptimizationWeights)
    random_seed: int = 47
    max_time_seconds: float = DEFAULT_SOLVER_SECONDS
    minimum_protein_foods: int = 3
    greedy_node_limit: int = 100_000

    def __post_init__(self) -> None:
        values = (
            ("random_seed", self.random_seed, self.random_seed >= 0),
            (
                "max_time_seconds",
                self.max_time_seconds,
                self.max_time_seconds > 0 and isfinite(self.max_time_seconds),
            ),
            (
                "minimum_protein_foods",
                self.minimum_protein_foods,
                self.minimum_protein_foods >= 0,
            ),
            ("greedy_node_limit", self.greedy_node_limit, self.greedy_node_limit > 0),
        )
        for field_name, value, valid in values:
            if not valid:
                raise OptimizationConfigError(field_name, value)


@dataclass(frozen=True, slots=True)
class OptimizationCandidate:
    recipe: RecipeCandidate
    estimated_cost_krw: int
    inventory_score: int
    reuse_score: int
    waste_score: int
    protein_score: int
    protein_food: str
    simple_breakfast: bool

    def __post_init__(self) -> None:
        nonnegative = (
            ("estimated_cost_krw", self.estimated_cost_krw),
            ("inventory_score", self.inventory_score),
            ("reuse_score", self.reuse_score),
            ("waste_score", self.waste_score),
            ("protein_score", self.protein_score),
        )
        for field_name, value in nonnegative:
            if value < 0:
                raise OptimizationConfigError(field_name, value)


@dataclass(frozen=True, slots=True)
class LockedMeal:
    plan_date: date
    slot: MealSlot
    recipe_id: str


@dataclass(frozen=True, slots=True)
class OptimizationRequest:
    week_start: date
    member_count: int
    weekly_budget_krw: int
    breakfast_simple: bool
    preferences: EligibilityPreferences
    candidates: tuple[OptimizationCandidate, ...]
    period_weeks: Literal[1, 4] = 1
    locked_meals: tuple[LockedMeal, ...] = ()
    config: OptimizationConfig = field(default_factory=OptimizationConfig)


class OptimizationMode(StrEnum):
    CP_SAT = "cp_sat"
    GREEDY = "greedy"


class SolverFailureReason(StrEnum):
    SOLVER_UNAVAILABLE = "solver_unavailable"
    NO_FEASIBLE_SOLUTION = "no_feasible_solution"
    FALLBACK_INFEASIBLE = "fallback_infeasible"


@dataclass(frozen=True, slots=True)
class SolverPlan:
    plan: MealPlanContract


@dataclass(frozen=True, slots=True)
class SolverFailure:
    reason: SolverFailureReason


type SolverOutcome = SolverPlan | SolverFailure
type OptimizationSolver = Callable[[OptimizationRequest], SolverOutcome]
type SolverFactory = Callable[[], OptimizationSolver | None]


@dataclass(frozen=True, slots=True)
class OptimizationResult:
    plan: MealPlanContract | None
    mode: OptimizationMode
    reason: SolverFailureReason | None = None
