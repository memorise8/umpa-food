from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select

from app.errors import UnsupportedUnitConversionError
from app.models import (
    Ingredient,
    IngredientPrice,
    PantryItem,
    PurchaseRecord,
    RecipeIngredient,
    ShoppingList,
)
from app.services.shopping import (
    PurchaseCommand,
    record_purchase,
)
from tests.shopping_test_support import ShoppingFixture, create_list


def test_create_aggregates_shortages_rounds_packages_and_sorts_categories(
    shopping_fixture: ShoppingFixture,
) -> None:
    # Given
    command_key = "fixture-key"

    # When
    shopping_list = create_list(shopping_fixture, command_key)

    # Then
    assert [
        (
            item.ingredient.canonical_name,
            item.required_quantity,
            item.pantry_quantity_used,
            item.shortage_quantity,
            item.package_count,
            item.purchase_quantity,
            item.estimated_price_krw,
        )
        for item in shopping_list.items
    ] == [
        ("egg", 12, 10, 2, 1, 10, 5_000),
        ("kimchi", 1_500, 1_000, 500, 1, 500, 3_000),
        ("onion", 8, 3, 5, 2, 8, 800),
    ]
    assert [item.category for item in shopping_list.items] == ["단백질", "반찬", "채소"]
    assert shopping_list.total_estimated_price_krw == 8_800
    with shopping_fixture.factory() as session:
        assert session.scalars(select(PantryItem)).all() == []


def test_create_consumes_expiring_pantry_first(shopping_fixture: ShoppingFixture) -> None:
    # Given
    with shopping_fixture.factory.begin() as session:
        onion = session.scalars(
            select(Ingredient).where(Ingredient.canonical_name == "onion")
        ).one()
        onion_lines = session.scalars(
            select(RecipeIngredient).where(RecipeIngredient.ingredient_id == onion.id)
        ).all()
        for line in onion_lines:
            line.quantity = 1
        pantry = session.scalars(
            select(PantryItem).where(PantryItem.ingredient_id == onion.id)
        ).one()
        pantry.quantity = 2
        pantry.normalized_quantity = 2
        pantry.expires_at = datetime(2026, 8, 2, tzinfo=UTC)
        session.add(
            PantryItem(
                household_id=shopping_fixture.household_id,
                ingredient=onion,
                quantity=1,
                unit="개",
                normalized_quantity=1,
                normalized_unit="개",
                storage_location="refrigerator",
                expires_at=datetime(2026, 7, 28, tzinfo=UTC),
            )
        )

    # When
    create_list(shopping_fixture)

    # Then
    with shopping_fixture.factory() as session:
        onion_stock = session.scalars(
            select(PantryItem).join(Ingredient).where(Ingredient.canonical_name == "onion")
        ).all()
        assert len(onion_stock) == 1
        assert onion_stock[0].normalized_quantity == 1
        expected_expiry = datetime(2026, 8, 2, tzinfo=UTC)
        assert onion_stock[0].expires_at == expected_expiry.replace(tzinfo=None)


def test_duplicate_idempotency_key_returns_same_list_without_second_deduction(
    shopping_fixture: ShoppingFixture,
) -> None:
    # Given
    first = create_list(shopping_fixture)

    # When
    duplicate = create_list(shopping_fixture)

    # Then
    assert duplicate.id == first.id
    with shopping_fixture.factory() as session:
        assert len(session.scalars(select(ShoppingList)).all()) == 1
        assert session.scalars(select(PantryItem)).all() == []


def test_invalid_package_unit_rolls_back_pantry_and_list(
    shopping_fixture: ShoppingFixture,
) -> None:
    # Given
    with shopping_fixture.factory.begin() as session:
        onion = session.scalars(
            select(Ingredient).where(Ingredient.canonical_name == "onion")
        ).one()
        onion.default_package_unit = "봉"

    # When
    with pytest.raises(UnsupportedUnitConversionError, match=r"개.*봉|봉.*개"):
        create_list(shopping_fixture)

    # Then
    with shopping_fixture.factory() as session:
        assert len(session.scalars(select(PantryItem)).all()) == 3
        assert session.scalars(select(ShoppingList)).all() == []


def test_actual_purchase_becomes_household_price_observation(
    shopping_fixture: ShoppingFixture,
) -> None:
    # Given
    shopping_list = create_list(shopping_fixture)
    onion_item = next(
        item for item in shopping_list.items if item.ingredient.canonical_name == "onion"
    )

    # When
    purchase = record_purchase(
        shopping_fixture.factory,
        PurchaseCommand(
            shopping_list_item_id=onion_item.id,
            quantity=4,
            unit="개",
            actual_price_krw=1_000,
            idempotency_key="purchase-onion",
            purchased_at=datetime(2026, 7, 26, 13, tzinfo=UTC),
        ),
    )

    # Then
    assert purchase.actual_price_krw == 1_000
    repriced = create_list(
        shopping_fixture,
        "repriced-list",
        datetime(2026, 7, 26, 14, tzinfo=UTC),
    )
    repriced_onion = next(
        item for item in repriced.items if item.ingredient.canonical_name == "onion"
    )
    assert (repriced_onion.estimated_price_krw, repriced_onion.price_source) == (
        2_000,
        "household_median",
    )
    with shopping_fixture.factory() as session:
        saved = session.scalars(select(PurchaseRecord)).one()
        observation = session.scalars(
            select(IngredientPrice).where(IngredientPrice.source == "actual_purchase")
        ).one()
        assert saved.shopping_list_item_id == onion_item.id
        assert (observation.price_krw, observation.package_size, observation.package_unit) == (
            1_000,
            4,
            "개",
        )


def test_demo_median_precedes_seed_price_with_distinct_fixture_values(
    shopping_fixture: ShoppingFixture,
) -> None:
    # Given: whole-demo observations and a deliberately different seed price
    with shopping_fixture.factory.begin() as session:
        onion = session.scalars(
            select(Ingredient).where(Ingredient.canonical_name == "onion")
        ).one()
        onion.default_price_krw = 9_999
        onion.prices.append(
            IngredientPrice(
                price_krw=800,
                package_size=4,
                package_unit="개",
                source="demo",
                observed_at=datetime(2025, 1, 1, tzinfo=UTC),
            )
        )

    # When: the first shopping list has no household purchase history
    shopping_list = create_list(shopping_fixture)

    # Then: the normalized whole-demo median, not the seed, prices the package
    onion_item = next(
        item for item in shopping_list.items if item.ingredient.canonical_name == "onion"
    )
    assert (onion_item.estimated_price_krw, onion_item.price_source) == (
        1_200,
        "demo_median",
    )


def test_household_median_uses_inclusive_90_day_boundary_deterministically(
    shopping_fixture: ShoppingFixture,
) -> None:
    # Given: two recent household prices, one exactly on the boundary, and one stale
    initial = create_list(shopping_fixture)
    onion_item = next(item for item in initial.items if item.ingredient.canonical_name == "onion")
    as_of = datetime(2026, 7, 27, 12, tzinfo=UTC)
    purchases = (
        ("boundary", 1_000, as_of - timedelta(days=90)),
        ("recent", 3_000, as_of - timedelta(days=1)),
        ("stale", 99, as_of - timedelta(days=90, seconds=1)),
    )
    for key, price, purchased_at in purchases:
        record_purchase(
            shopping_fixture.factory,
            PurchaseCommand(
                shopping_list_item_id=onion_item.id,
                quantity=4,
                unit="개",
                actual_price_krw=price,
                idempotency_key=f"purchase-{key}",
                purchased_at=purchased_at,
            ),
        )

    # When: equivalent lists are repriced from the same fixed observation set
    first = create_list(shopping_fixture, "repriced-a", as_of)
    second = create_list(shopping_fixture, "repriced-b", as_of)

    # Then: the inclusive boundary participates, stale data does not, and output is stable
    first_onion = next(item for item in first.items if item.ingredient.canonical_name == "onion")
    second_onion = next(item for item in second.items if item.ingredient.canonical_name == "onion")
    assert (first_onion.estimated_price_krw, first_onion.price_source) == (
        4_000,
        "household_median",
    )
    assert second_onion.estimated_price_krw == first_onion.estimated_price_krw
