from datetime import UTC, datetime

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.main import create_app
from app.models import Household, Ingredient, PantryItem, UserPreference
from app.seed.data import DEMO_OWNER_EMAIL
from app.services.shopping import PurchaseCommand, record_purchase
from tests.shopping_test_support import ShoppingFixture, create_list


def test_price_history_returns_purchase_and_expired_pantry_signal(
    shopping_fixture: ShoppingFixture,
) -> None:
    # Given: an actual purchase and expired pantry stock remain for the household
    shopping_list = create_list(shopping_fixture)
    onion_item = next(
        item for item in shopping_list.items if item.ingredient.canonical_name == "onion"
    )
    with shopping_fixture.factory.begin() as session:
        household = session.get(Household, shopping_fixture.household_id)
        assert household is not None
        household.owner.email = DEMO_OWNER_EMAIL
        household.preference = UserPreference(
            member_count=4,
            monthly_budget_krw=800_000,
            planning_weeks=1,
            breakfast_simple=True,
            weekday_max_cooking_minutes=30,
            weekend_max_cooking_minutes=60,
        )
        onion = session.scalars(
            select(Ingredient).where(Ingredient.canonical_name == "onion")
        ).one()
        session.add(
            PantryItem(
                household_id=shopping_fixture.household_id,
                ingredient=onion,
                quantity=100,
                unit="개",
                normalized_quantity=100,
                normalized_unit="개",
                storage_location="refrigerator",
                expires_at=datetime(2026, 7, 20, tzinfo=UTC),
            )
        )
    purchase = record_purchase(
        shopping_fixture.factory,
        PurchaseCommand(
            shopping_list_item_id=onion_item.id,
            quantity=4,
            unit="개",
            actual_price_krw=1_200,
            idempotency_key="history-onion",
            purchased_at=datetime(2026, 7, 26, 13, tzinfo=UTC),
        ),
    )
    client = TestClient(create_app(shopping_fixture.factory))

    # When: the caregiver opens deterministic price history
    response = client.get(
        "/api/price-history",
        params={"as_of": "2026-07-27T00:00:00Z"},
    )

    # Then: the purchase and pantry-derived waste risk are both observable
    assert response.status_code == 200
    payload = response.json()
    assert payload["purchases"] == [
        {
            "actual_price_krw": 1_200,
            "id": purchase.id,
            "ingredient_id": onion_item.ingredient_id,
            "ingredient_name": "양파",
            "purchased_at": "2026-07-26T13:00:00Z",
            "quantity": 4.0,
            "unit": "개",
        }
    ]
    assert payload["pantry_signals"] == [
        {
            "expires_at": "2026-07-20T00:00:00Z",
            "ingredient_id": onion_item.ingredient_id,
            "ingredient_name": "양파",
            "item_id": payload["pantry_signals"][0]["item_id"],
            "quantity": 100.0,
            "status": "expired",
            "unit": "개",
        }
    ]


def test_purchase_api_rejects_negative_and_future_price_records(
    shopping_fixture: ShoppingFixture,
) -> None:
    # Given: a real shopping item and two invalid price-history payloads
    shopping_list = create_list(shopping_fixture)
    item = shopping_list.items[0]
    client = TestClient(create_app(shopping_fixture.factory))
    base_payload = {
        "shopping_list_item_id": item.id,
        "quantity": item.package_size,
        "unit": item.package_unit,
        "idempotency_key": "invalid-history",
    }

    # When: negative and future-dated actual prices cross the typed API boundary
    negative = client.post(
        "/api/purchases",
        json={
            **base_payload,
            "actual_price_krw": -1,
            "purchased_at": "2026-07-26T13:00:00Z",
        },
    )
    future = client.post(
        "/api/purchases",
        json={
            **base_payload,
            "actual_price_krw": 1_000,
            "purchased_at": "2099-01-01T00:00:00Z",
        },
    )

    # Then: neither invalid record is accepted
    assert negative.status_code == 422
    assert future.status_code == 422
