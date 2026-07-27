from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Ingredient, PantryItem, PurchaseRecord
from app.services.shopping_helpers import aware_datetime
from app.shopping_schemas import (
    PantryWasteSignalResponse,
    PantryWasteStatus,
    PriceHistoryPurchaseResponse,
    PriceHistoryResponse,
)

_EXPIRY_WARNING_WINDOW = timedelta(days=3)


def get_price_history(
    session: Session,
    household_id: str,
    as_of: datetime,
) -> PriceHistoryResponse:
    purchases = session.execute(
        select(PurchaseRecord, Ingredient.display_name_ko)
        .join(Ingredient, PurchaseRecord.ingredient_id == Ingredient.id)
        .where(PurchaseRecord.household_id == household_id)
        .order_by(PurchaseRecord.purchased_at.desc(), PurchaseRecord.id.desc())
    ).all()
    pantry_items = session.execute(
        select(PantryItem, Ingredient.display_name_ko)
        .join(Ingredient, PantryItem.ingredient_id == Ingredient.id)
        .where(
            PantryItem.household_id == household_id,
            PantryItem.expires_at.is_not(None),
        )
        .order_by(PantryItem.expires_at, PantryItem.id)
    ).all()
    warning_end = as_of + _EXPIRY_WARNING_WINDOW
    signals: list[PantryWasteSignalResponse] = []
    for pantry_item, ingredient_name in pantry_items:
        stored_expiry = pantry_item.expires_at
        if stored_expiry is None:
            continue
        expires_at = aware_datetime(stored_expiry)
        if expires_at > warning_end:
            continue
        signals.append(
            PantryWasteSignalResponse(
                item_id=pantry_item.id,
                ingredient_id=pantry_item.ingredient_id,
                ingredient_name=ingredient_name,
                quantity=pantry_item.quantity,
                unit=pantry_item.unit,
                expires_at=expires_at,
                status=(
                    PantryWasteStatus.EXPIRED
                    if expires_at < as_of
                    else PantryWasteStatus.EXPIRING_SOON
                ),
            )
        )
    return PriceHistoryResponse(
        as_of=as_of,
        purchases=[
            PriceHistoryPurchaseResponse(
                id=purchase.id,
                ingredient_id=purchase.ingredient_id,
                ingredient_name=ingredient_name,
                quantity=purchase.quantity,
                unit=purchase.unit,
                actual_price_krw=purchase.actual_price_krw,
                purchased_at=aware_datetime(purchase.purchased_at),
            )
            for purchase, ingredient_name in purchases
        ],
        pantry_signals=signals,
    )
