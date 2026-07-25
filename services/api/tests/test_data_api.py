from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import create_app
from app.seed import seed_database


@pytest.fixture
def seeded_client(tmp_path: Path) -> Iterator[TestClient]:
    # Given
    database_url = f"sqlite:///{tmp_path / 'data-api.db'}"
    config = Config("alembic.ini")
    config.set_main_option("sqlalchemy.url", database_url)
    command.upgrade(config, "head")
    engine = create_engine(database_url, connect_args={"check_same_thread": False})
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    seed_database(factory)

    with TestClient(create_app(factory)) as client:
        yield client

    engine.dispose()


def test_household_patch_persists_demo_budget(seeded_client: TestClient) -> None:
    # Given
    updated_budget = 850_000

    # When
    patch_response = seeded_client.patch(
        "/api/household",
        json={"monthly_budget_krw": updated_budget},
    )
    get_response = seeded_client.get("/api/household")

    # Then
    assert patch_response.status_code == 200
    assert get_response.status_code == 200
    assert get_response.json()["monthly_budget_krw"] == updated_budget


def test_household_patch_persists_member_names(seeded_client: TestClient) -> None:
    # Given
    member_names = ["엄마", "아빠", "아이 1", "아이 2"]

    # When
    patch_response = seeded_client.patch(
        "/api/household",
        json={"members": member_names},
    )
    get_response = seeded_client.get("/api/household")

    # Then
    assert patch_response.status_code == 200
    assert [member["name"] for member in get_response.json()["members"]] == member_names


def test_household_patch_rejects_negative_member_count(seeded_client: TestClient) -> None:
    # Given
    malformed_settings = {"member_count": -1}

    # When
    response = seeded_client.patch("/api/household", json=malformed_settings)

    # Then
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_household_patch_rejects_empty_payload(seeded_client: TestClient) -> None:
    # Given
    empty_settings: dict[str, int] = {}

    # When
    response = seeded_client.patch("/api/household", json=empty_settings)

    # Then
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


@pytest.mark.parametrize(
    "malformed_settings",
    [
        {"monthly_budget_krw": -1},
        {"allergies": ["  "]},
        {"weekday_max_cooking_minutes": 0},
        {"breakfast_simple": None},
        {"unknown_setting": "ignored"},
    ],
)
def test_household_patch_rejects_malformed_setting_values(
    seeded_client: TestClient,
    malformed_settings: dict[str, int | str | list[str] | None],
) -> None:
    # Given: one malformed settings field from the parametrized boundary cases
    # When
    response = seeded_client.patch("/api/household", json=malformed_settings)

    # Then
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_ingredient_list_and_detail_return_seeded_catalog(
    seeded_client: TestClient,
) -> None:
    # Given
    list_response = seeded_client.get("/api/ingredients")

    # When
    first_ingredient = list_response.json()[0]
    detail_response = seeded_client.get(f"/api/ingredients/{first_ingredient['id']}")

    # Then
    assert list_response.status_code == 200
    assert len(list_response.json()) >= 18
    assert detail_response.status_code == 200
    assert detail_response.json()["canonical_name"] == first_ingredient["canonical_name"]


def test_recipe_list_and_detail_return_ordered_ingredients(
    seeded_client: TestClient,
) -> None:
    # Given
    list_response = seeded_client.get("/api/recipes")

    # When
    first_recipe = list_response.json()[0]
    detail_response = seeded_client.get(f"/api/recipes/{first_recipe['id']}")

    # Then
    assert list_response.status_code == 200
    assert len(list_response.json()) == 30
    assert detail_response.status_code == 200
    assert detail_response.json()["ingredients"]
    assert detail_response.json()["name"] == first_recipe["name"]


def test_missing_recipe_uses_error_envelope(seeded_client: TestClient) -> None:
    # Given
    missing_recipe_id = "00000000-0000-0000-0000-000000000000"

    # When
    response = seeded_client.get(f"/api/recipes/{missing_recipe_id}")

    # Then
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"
