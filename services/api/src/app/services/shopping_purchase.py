from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload, sessionmaker

from app.models import IngredientPrice, PurchaseRecord, ShoppingListItem
from app.services.shopping_helpers import unit_metadata
from app.services.units import Quantity, convert_quantity
from app.shopping_schemas import PurchaseCommand


@dataclass(frozen=True, slots=True)
class ShoppingListItemNotFoundError(Exception):
    shopping_list_item_id: str

    def __str__(self) -> str:
        return f"shopping list item {self.shopping_list_item_id} not found"


def record_purchase(
    factory: sessionmaker[Session],
    command: PurchaseCommand,
) -> PurchaseRecord:
    """Persist an actual purchase and expose it to household price history."""
    with factory.begin() as session:
        item = session.scalar(
            select(ShoppingListItem)
            .where(ShoppingListItem.id == command.shopping_list_item_id)
            .options(
                selectinload(ShoppingListItem.shopping_list),
                selectinload(ShoppingListItem.ingredient),
            )
        )
        if item is None:
            raise ShoppingListItemNotFoundError(command.shopping_list_item_id)
        household_id = item.shopping_list.household_id
        existing = session.scalar(
            select(PurchaseRecord).where(
                PurchaseRecord.household_id == household_id,
                PurchaseRecord.idempotency_key == command.idempotency_key,
            )
        )
        if existing is not None:
            return existing
        convert_quantity(
            Quantity(command.quantity, command.unit),
            item.ingredient.default_unit,
            unit_metadata(item.ingredient),
        )
        purchase = PurchaseRecord(
            household_id=household_id,
            shopping_list_item_id=item.id,
            ingredient_id=item.ingredient_id,
            quantity=command.quantity,
            unit=command.unit,
            actual_price_krw=command.actual_price_krw,
            idempotency_key=command.idempotency_key,
            purchased_at=command.purchased_at,
        )
        observation = IngredientPrice(
            ingredient_id=item.ingredient_id,
            household_id=household_id,
            price_krw=command.actual_price_krw,
            package_size=command.quantity,
            package_unit=command.unit,
            source="actual_purchase",
            observed_at=command.purchased_at,
        )
        session.add_all((purchase, observation))
        session.flush()
        return purchase
