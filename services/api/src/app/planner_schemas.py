from datetime import date
from typing import Literal, Self

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator
from pydantic_core import PydanticCustomError

from app.meal_plan_schemas import (
    INVALID_WEEK_CODE,
    INVALID_WEEK_MESSAGE,
    MealPlanDayResponse,
    MealSlot,
)


class GenerateMealPlanRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    week_start: date
    period_weeks: Literal[1, 4] = 1

    @model_validator(mode="after")
    def validate_week_start(self) -> Self:
        if self.week_start.weekday() != 0:
            raise PydanticCustomError(INVALID_WEEK_CODE, INVALID_WEEK_MESSAGE)
        return self


class OptimizeMealPlanRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class PlannedMealPatch(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    recipe_id: str = Field(min_length=1, max_length=36)
    servings: int = Field(ge=1, le=20)


class ShoppingListCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    idempotency_key: str = Field(min_length=1, max_length=120)
    as_of: AwareDatetime


class ShoppingListItemPatch(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    checked: bool


class MealPlanCostSummary(BaseModel):
    model_config = ConfigDict(frozen=True)

    estimated_cost_krw: int
    weekly_budget_krw: int
    remaining_budget_krw: int


class MealPlanApiResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    household_id: str
    week_start: date
    period_weeks: Literal[1, 4]
    days: list[MealPlanDayResponse]
    summary: MealPlanCostSummary


class PlannedMealApiResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    recipe_id: str
    slot: MealSlot
    servings: int
    locked: bool


class MealPlanDifference(BaseModel):
    model_config = ConfigDict(frozen=True)

    planned_meal_id: str
    plan_date: date
    slot: MealSlot
    previous_recipe_id: str
    new_recipe_id: str


class MealPlanOptimizationResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    meal_plan: MealPlanApiResponse
    differences: list[MealPlanDifference]
