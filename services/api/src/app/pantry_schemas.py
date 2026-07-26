from datetime import datetime
from typing import Final, Literal, Self

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator
from pydantic_core import PydanticCustomError

type StorageLocation = Literal["refrigerator", "freezer", "room"]

EMPTY_PATCH_ERROR_CODE: Final = "empty_patch"
EMPTY_PATCH_ERROR_MESSAGE: Final = "At least one pantry field is required"
NULL_ERROR_CODE: Final = "null_not_allowed"
NULL_ERROR_MESSAGE: Final = "Null is not allowed"
NON_NULLABLE_PATCH_FIELDS: Final = frozenset({"quantity", "unit", "storage_location", "opened"})


class PantryItemCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, allow_inf_nan=False)

    household_id: str = Field(min_length=1, max_length=36)
    ingredient_id: str = Field(min_length=1, max_length=36)
    quantity: float = Field(gt=0)
    unit: str = Field(min_length=1, max_length=20)
    storage_location: StorageLocation
    purchased_at: AwareDatetime | None = None
    expires_at: AwareDatetime | None = None
    opened: bool = False


class PantryItemPatch(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, allow_inf_nan=False)

    quantity: float | None = Field(default=None, gt=0)
    unit: str | None = Field(default=None, min_length=1, max_length=20)
    storage_location: StorageLocation | None = None
    purchased_at: AwareDatetime | None = None
    expires_at: AwareDatetime | None = None
    opened: bool | None = None

    @model_validator(mode="after")
    def validate_patch_fields(self) -> Self:
        if not self.model_fields_set:
            raise PydanticCustomError(
                EMPTY_PATCH_ERROR_CODE,
                EMPTY_PATCH_ERROR_MESSAGE,
            )
        for field_name in self.model_fields_set & NON_NULLABLE_PATCH_FIELDS:
            if getattr(self, field_name) is None:
                raise PydanticCustomError(NULL_ERROR_CODE, NULL_ERROR_MESSAGE)
        return self


class PantryItemResponse(BaseModel):
    model_config = ConfigDict(frozen=True, from_attributes=True)

    id: str
    household_id: str
    ingredient_id: str
    quantity: float
    unit: str
    normalized_quantity: float
    normalized_unit: str
    storage_location: StorageLocation
    purchased_at: datetime | None
    expires_at: datetime | None
    opened: bool
