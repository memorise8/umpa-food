from typing import Annotated, Final, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator
from pydantic_core import PydanticCustomError

SettingText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
SettingList = Annotated[list[SettingText], Field(max_length=20)]
NULL_ERROR_CODE: Final = "null_not_allowed"
NULL_ERROR_MESSAGE: Final = "Null is not allowed"
EMPTY_PATCH_ERROR_CODE: Final = "empty_patch"
EMPTY_PATCH_ERROR_MESSAGE: Final = "At least one setting is required"


class HouseholdMemberResponse(BaseModel):
    model_config = ConfigDict(frozen=True, from_attributes=True)

    id: str
    name: str


class HouseholdResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    name: str
    members: list[HouseholdMemberResponse]
    member_count: int
    monthly_budget_krw: int
    allergies: list[str]
    disliked_ingredients: list[str]
    preferred_cuisines: list[str]
    weekday_max_cooking_minutes: int
    weekend_max_cooking_minutes: int
    breakfast_simple: bool


class HouseholdPatch(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    name: SettingText | None = None
    members: SettingList | None = None
    member_count: int | None = Field(default=None, ge=1, le=20)
    monthly_budget_krw: int | None = Field(default=None, ge=0, le=100_000_000)
    allergies: SettingList | None = None
    disliked_ingredients: SettingList | None = None
    preferred_cuisines: SettingList | None = None
    weekday_max_cooking_minutes: int | None = Field(default=None, ge=1, le=240)
    weekend_max_cooking_minutes: int | None = Field(default=None, ge=1, le=360)
    breakfast_simple: bool | None = None

    @model_validator(mode="after")
    def validate_patch_fields(self) -> Self:
        if not self.model_fields_set:
            raise PydanticCustomError(
                EMPTY_PATCH_ERROR_CODE,
                EMPTY_PATCH_ERROR_MESSAGE,
            )
        for field_name in self.model_fields_set:
            if getattr(self, field_name) is None:
                raise PydanticCustomError(NULL_ERROR_CODE, NULL_ERROR_MESSAGE)
        return self


class IngredientResponse(BaseModel):
    model_config = ConfigDict(frozen=True, from_attributes=True)

    id: str
    canonical_name: str
    display_name_ko: str
    category: str
    default_unit: str
    grams_per_piece: float | None
    shelf_life_days: int | None
    storage_type: str
    default_package_size: float | None
    default_package_unit: str | None
    default_price_krw: int
    aliases: list[str]
    allergen_tags: list[str]


class RecipeSummaryResponse(BaseModel):
    model_config = ConfigDict(frozen=True, from_attributes=True)

    id: str
    name: str
    meal_types: list[str]
    servings: int
    cooking_minutes: int
    difficulty: str
    cuisine: str
    estimated_cost_krw: int
    cost_is_estimate: bool
    tags: list[str]
    allergens: list[str]


class NutritionResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    calories_kcal: float
    protein_g: float
    carbs_g: float
    fat_g: float
    sodium_mg: float | None = None


class RecipeIngredientResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    ingredient_id: str
    display_name_ko: str
    quantity: float
    unit: str
    position: int
    note: str | None


class RecipeDetailResponse(RecipeSummaryResponse):
    instructions: list[str]
    nutrition_per_serving: NutritionResponse
    nutrition_is_estimate: bool
    ingredients: list[RecipeIngredientResponse]
