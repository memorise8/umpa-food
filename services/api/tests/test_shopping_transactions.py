from datetime import UTC, datetime

import pytest
from pydantic import ValidationError
from sqlalchemy import event, func, select
from sqlalchemy.engine import Connection
from sqlalchemy.orm import Mapper

from app.models import IngredientPrice, PantryItem, PurchaseRecord, ShoppingList, ShoppingListItem
from app.services.shopping import PurchaseCommand, record_purchase
from app.shopping_schemas import ShoppingListCommand
from tests.shopping_test_support import ShoppingFixture, create_list


def test_failed_item_write_restores_all_pantry_mutations(
    shopping_fixture: ShoppingFixture,
) -> None:
    # Given
    def fail_item_insert(
        _mapper: Mapper[ShoppingListItem],
        _connection: Connection,
        _target: ShoppingListItem,
    ) -> None:
        message = "forced shopping item write failure"
        raise RuntimeError(message)

    event.listen(ShoppingListItem, "before_insert", fail_item_insert)

    # When
    try:
        with pytest.raises(RuntimeError, match="forced shopping item write failure"):
            create_list(shopping_fixture)
    finally:
        event.remove(ShoppingListItem, "before_insert", fail_item_insert)

    # Then
    with shopping_fixture.factory() as session:
        pantry = session.scalars(select(PantryItem).order_by(PantryItem.ingredient_id)).all()
        assert sorted(item.normalized_quantity for item in pantry) == [3, 10, 1_000]
        assert session.scalar(select(func.count()).select_from(ShoppingList)) == 0


def test_malformed_shopping_command_is_rejected_before_database_work() -> None:
    # Given
    malformed_list = {
        "meal_plan_id": "",
        "idempotency_key": "",
        "as_of": "not-a-date",
    }

    # When
    with pytest.raises(ValidationError) as exception_info:
        ShoppingListCommand.model_validate(malformed_list)

    # Then
    assert len(exception_info.value.errors()) == 3


def test_malformed_purchase_command_is_rejected_before_database_work() -> None:
    # Given
    malformed_purchase = {
        "shopping_list_item_id": "",
        "quantity": 0,
        "unit": "",
        "actual_price_krw": -1,
        "idempotency_key": "",
        "purchased_at": "not-a-date",
    }

    # When
    with pytest.raises(ValidationError) as exception_info:
        PurchaseCommand.model_validate(malformed_purchase)

    # Then
    assert len(exception_info.value.errors()) == 6
    with pytest.raises(ValidationError):
        PurchaseCommand.model_validate(malformed_purchase)


def test_duplicate_purchase_key_does_not_duplicate_price_history(
    shopping_fixture: ShoppingFixture,
) -> None:
    # Given
    shopping_list = create_list(shopping_fixture)
    item = shopping_list.items[0]
    command = PurchaseCommand(
        shopping_list_item_id=item.id,
        quantity=item.purchase_quantity,
        unit=item.package_unit,
        actual_price_krw=7_000,
        idempotency_key="purchase-repeat",
        purchased_at=datetime(2026, 7, 26, 14, tzinfo=UTC),
    )
    first = record_purchase(shopping_fixture.factory, command)

    # When
    duplicate = record_purchase(shopping_fixture.factory, command)

    # Then
    assert duplicate.id == first.id
    with shopping_fixture.factory() as session:
        assert session.scalar(select(func.count()).select_from(PurchaseRecord)) == 1
        assert (
            session.scalar(
                select(func.count())
                .select_from(IngredientPrice)
                .where(IngredientPrice.source == "actual_purchase")
            )
            == 1
        )
