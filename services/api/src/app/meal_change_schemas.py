from pydantic import BaseModel, ConfigDict, Field

from app.ai_schemas import NaturalLanguageCommandResolution
from app.planner_schemas import MealPlanApiResponse, MealPlanDifference


class MealPlanChangeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    text: str = Field(min_length=1, max_length=500)
    expected_plan_signature: str = Field(min_length=1, max_length=10_000)


class MealPlanNamedDifference(MealPlanDifference):
    model_config = ConfigDict(frozen=True)

    previous_recipe_name: str
    new_recipe_name: str


class MealPlanChangeResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    before: MealPlanApiResponse
    after: MealPlanApiResponse
    differences: list[MealPlanNamedDifference]
    applied: bool
    guidance_ko: str
    resolution: NaturalLanguageCommandResolution
