from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.main import create_app
from app.models import Household, Ingredient
from app.seed import seed_database


@dataclass(frozen=True, slots=True)
class PantryApiFixture:
    client: TestClient
    household_id: str
    ingredient_ids: dict[str, str]


@dataclass(frozen=True, slots=True)
class NormalizationCase:
    ingredient_name: str
    quantity: float
    unit: str
    normalized_quantity: float
    normalized_unit: str


@pytest.fixture
def pantry_api(tmp_path: Path) -> Iterator[PantryApiFixture]:
    # Given
    database_url = f"sqlite:///{tmp_path / 'pantry-api.db'}"
    config = Config("alembic.ini")
    config.set_main_option("sqlalchemy.url", database_url)
    command.upgrade(config, "head")
    engine = create_engine(database_url, connect_args={"check_same_thread": False})
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    seed_database(factory)
    with factory() as session:
        household_id = session.scalar(select(Household.id))
        ingredient_ids: dict[str, str] = dict(
            session.execute(
                select(Ingredient.canonical_name, Ingredient.id).where(
                    Ingredient.canonical_name.in_(("onion", "egg", "kimchi"))
                )
            )
            .tuples()
            .all()
        )
    assert household_id is not None

    with TestClient(create_app(factory)) as client:
        yield PantryApiFixture(
            client=client,
            household_id=household_id,
            ingredient_ids=ingredient_ids,
        )

    engine.dispose()


def test_seeded_onion_is_exposed_and_piece_quantity_normalizes(
    pantry_api: PantryApiFixture,
) -> None:
    # Given
    ingredients_response = pantry_api.client.get("/api/ingredients")
    onion = next(
        ingredient
        for ingredient in ingredients_response.json()
        if ingredient["canonical_name"] == "onion"
    )

    # When
    pantry_response = pantry_api.client.post(
        "/api/pantry",
        json={
            "household_id": pantry_api.household_id,
            "ingredient_id": onion["id"],
            "quantity": 3,
            "unit": "개",
            "storage_location": "room",
        },
    )

    # Then
    assert ingredients_response.status_code == 200
    assert onion["display_name_ko"] == "양파"
    assert onion["category"] == "채소"
    assert onion["default_unit"] == "개"
    assert onion["grams_per_piece"] == 200.0
    assert onion["shelf_life_days"] == 30
    assert onion["storage_type"] == "pantry"
    assert onion["default_package_size"] == 1.0
    assert onion["default_package_unit"] == "개"
    assert onion["default_price_krw"] == 1000
    assert onion["aliases"] == ["양파"]
    assert onion["allergen_tags"] == []
    assert pantry_response.status_code == 201
    assert pantry_response.json()["normalized_quantity"] == 3
    assert pantry_response.json()["normalized_unit"] == "개"


@pytest.mark.parametrize(
    "case",
    [
        NormalizationCase("onion", 3, "개", 3, "개"),
        NormalizationCase("egg", 10, "개", 10, "개"),
        NormalizationCase("kimchi", 1, "kg", 1000, "g"),
    ],
)
def test_pantry_post_normalizes_and_persists_quantity(
    pantry_api: PantryApiFixture,
    case: NormalizationCase,
) -> None:
    # Given
    payload = {
        "household_id": pantry_api.household_id,
        "ingredient_id": pantry_api.ingredient_ids[case.ingredient_name],
        "quantity": case.quantity,
        "unit": case.unit,
        "storage_location": "refrigerator",
        "purchased_at": "2026-07-25T09:30:00Z",
        "expires_at": "2026-08-01T09:30:00Z",
        "opened": case.ingredient_name == "kimchi",
    }

    # When
    create_response = pantry_api.client.post("/api/pantry", json=payload)
    list_response = pantry_api.client.get("/api/pantry")

    # Then
    assert create_response.status_code == 201
    assert list_response.status_code == 200
    assert len(list_response.json()) == 1
    saved = list_response.json()[0]
    assert saved["quantity"] == case.quantity
    assert saved["unit"] == case.unit
    assert saved["normalized_quantity"] == case.normalized_quantity
    assert saved["normalized_unit"] == case.normalized_unit
    assert saved["storage_location"] == "refrigerator"
    assert saved["purchased_at"] == "2026-07-25T09:30:00Z"
    assert saved["expires_at"] == "2026-08-01T09:30:00Z"
    assert saved["opened"] is (case.ingredient_name == "kimchi")


@pytest.mark.parametrize(
    "payload_update",
    [
        {"storage_location": "garage"},
        {"unit": "cup"},
    ],
)
def test_invalid_pantry_post_rolls_back_without_persisting(
    pantry_api: PantryApiFixture,
    payload_update: dict[str, str],
) -> None:
    # Given
    payload = {
        "household_id": pantry_api.household_id,
        "ingredient_id": pantry_api.ingredient_ids["onion"],
        "quantity": 3,
        "unit": "개",
        "storage_location": "room",
        **payload_update,
    }
    count_before = len(pantry_api.client.get("/api/pantry").json())

    # When
    response = pantry_api.client.post("/api/pantry", json=payload)

    # Then
    assert response.status_code == 422
    assert response.json()["error"]["code"] in {
        "INVALID_UNIT_CONVERSION",
        "VALIDATION_ERROR",
    }
    assert len(pantry_api.client.get("/api/pantry").json()) == count_before


def test_pantry_patch_recomputes_normalized_quantity_and_preserves_metadata(
    pantry_api: PantryApiFixture,
) -> None:
    # Given
    created = pantry_api.client.post(
        "/api/pantry",
        json={
            "household_id": pantry_api.household_id,
            "ingredient_id": pantry_api.ingredient_ids["kimchi"],
            "quantity": 1,
            "unit": "kg",
            "storage_location": "refrigerator",
            "purchased_at": "2026-07-25T09:30:00Z",
            "expires_at": "2026-08-01T09:30:00Z",
            "opened": False,
        },
    ).json()

    # When
    response = pantry_api.client.patch(
        f"/api/pantry/{created['id']}",
        json={"quantity": 0.5, "unit": "kg", "storage_location": "freezer", "opened": True},
    )

    # Then
    assert response.status_code == 200
    patched = response.json()
    assert patched["normalized_quantity"] == 500
    assert patched["normalized_unit"] == "g"
    assert patched["storage_location"] == "freezer"
    assert patched["opened"] is True
    assert patched["purchased_at"] == "2026-07-25T09:30:00Z"
    assert patched["expires_at"] == "2026-08-01T09:30:00Z"


def test_pantry_delete_removes_item(pantry_api: PantryApiFixture) -> None:
    # Given
    created = pantry_api.client.post(
        "/api/pantry",
        json={
            "household_id": pantry_api.household_id,
            "ingredient_id": pantry_api.ingredient_ids["egg"],
            "quantity": 10,
            "unit": "개",
            "storage_location": "room",
        },
    ).json()

    # When
    response = pantry_api.client.delete(f"/api/pantry/{created['id']}")

    # Then
    assert response.status_code == 204
    assert pantry_api.client.get("/api/pantry").json() == []
