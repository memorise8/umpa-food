from datetime import date, timedelta
from enum import StrEnum
from typing import Final, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator
from pydantic_core import PydanticCustomError

DAY_COUNT: Final = 7
INVALID_WEEK_CODE: Final = "invalid_week_start"
INVALID_WEEK_MESSAGE: Final = "week_start must be a Monday"
INVALID_SLOTS_CODE: Final = "invalid_meal_slots"
INVALID_SLOTS_MESSAGE: Final = "each day must contain breakfast, lunch, and dinner exactly once"
INVALID_SERVINGS_CODE: Final = "invalid_servings"
INVALID_SERVINGS_MESSAGE: Final = "planned meal servings must equal household member count"
DUPLICATE_MEALS_CODE: Final = "duplicate_lunch_dinner"
DUPLICATE_MEALS_MESSAGE: Final = "lunch and dinner recipes must differ"


class MealSlot(StrEnum):
    BREAKFAST = "breakfast"
    LUNCH = "lunch"
    DINNER = "dinner"


class PlannedMealContract(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    plan_date: date
    slot: MealSlot
    recipe_id: str = Field(min_length=1)
    servings: int = Field(ge=1, le=20)
    locked: bool = False


class MealPlanContract(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    week_start: date
    member_count: int = Field(ge=1, le=20)
    meals: tuple[PlannedMealContract, ...] = Field(min_length=21, max_length=21)

    @model_validator(mode="after")
    def validate_week_contract(self) -> Self:
        if self.week_start.weekday() != 0:
            raise PydanticCustomError(INVALID_WEEK_CODE, INVALID_WEEK_MESSAGE)
        expected = {
            (self.week_start + timedelta(days=offset), slot)
            for offset in range(DAY_COUNT)
            for slot in MealSlot
        }
        actual = {(meal.plan_date, meal.slot) for meal in self.meals}
        if actual != expected:
            raise PydanticCustomError(
                INVALID_SLOTS_CODE,
                INVALID_SLOTS_MESSAGE,
            )
        if any(meal.servings != self.member_count for meal in self.meals):
            raise PydanticCustomError(
                INVALID_SERVINGS_CODE,
                INVALID_SERVINGS_MESSAGE,
            )
        by_day = {
            day: {meal.slot: meal.recipe_id for meal in self.meals if meal.plan_date == day}
            for day, _slot in actual
        }
        if any(recipes[MealSlot.LUNCH] == recipes[MealSlot.DINNER] for recipes in by_day.values()):
            raise PydanticCustomError(
                DUPLICATE_MEALS_CODE,
                DUPLICATE_MEALS_MESSAGE,
            )
        return self


class PlannedMealResponse(BaseModel):
    model_config = ConfigDict(frozen=True, from_attributes=True)

    id: str
    recipe_id: str
    slot: MealSlot
    servings: int
    locked: bool


class MealPlanDayResponse(BaseModel):
    model_config = ConfigDict(frozen=True, from_attributes=True)

    id: str
    plan_date: date
    meals: list[PlannedMealResponse]


class MealPlanResponse(BaseModel):
    model_config = ConfigDict(frozen=True, from_attributes=True)

    id: str
    household_id: str
    week_start: date
    days: list[MealPlanDayResponse]
