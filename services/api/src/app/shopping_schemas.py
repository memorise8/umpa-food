from datetime import datetime
from enum import StrEnum

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, PastDatetime


class ShoppingListCommand(BaseModel):
    model_config = ConfigDict(frozen=True)

    meal_plan_id: str = Field(min_length=1, max_length=36)
    idempotency_key: str = Field(min_length=1, max_length=120)
    as_of: AwareDatetime


class PurchaseCommand(BaseModel):
    model_config = ConfigDict(frozen=True)

    shopping_list_item_id: str = Field(min_length=1, max_length=36)
    quantity: float = Field(gt=0)
    unit: str = Field(min_length=1, max_length=20)
    actual_price_krw: int = Field(ge=0)
    idempotency_key: str = Field(min_length=1, max_length=120)
    purchased_at: PastDatetime


class ShoppingListItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, frozen=True)

    id: str
    ingredient_id: str
    ingredient_name: str
    category: str
    required_quantity: float
    required_unit: str
    pantry_quantity_used: float
    shortage_quantity: float
    shortage_unit: str
    package_size: float
    package_unit: str
    package_count: int
    purchase_quantity: float
    estimated_price_krw: int
    price_source: str
    checked: bool
    excluded_keywords: list[str]
    position: int


class ShoppingListResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, frozen=True)

    id: str
    household_id: str
    meal_plan_id: str
    idempotency_key: str
    total_estimated_price_krw: int
    created_at: datetime
    items: list[ShoppingListItemResponse]


class PurchaseRecordResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, frozen=True)

    id: str
    household_id: str
    shopping_list_item_id: str
    ingredient_id: str
    quantity: float
    unit: str
    actual_price_krw: int
    idempotency_key: str
    purchased_at: datetime


class PantryWasteStatus(StrEnum):
    EXPIRED = "expired"
    EXPIRING_SOON = "expiring_soon"


class PriceHistoryPurchaseResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    ingredient_id: str
    ingredient_name: str
    quantity: float = Field(gt=0)
    unit: str
    actual_price_krw: int = Field(ge=0)
    purchased_at: datetime


class PantryWasteSignalResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    item_id: str
    ingredient_id: str
    ingredient_name: str
    quantity: float = Field(gt=0)
    unit: str
    expires_at: datetime
    status: PantryWasteStatus


class PriceHistoryResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    as_of: datetime
    purchases: list[PriceHistoryPurchaseResponse]
    pantry_signals: list[PantryWasteSignalResponse]
