from pathlib import Path

import pytest
from sqlalchemy import text

from app.config import Environment, Settings
from app.database import create_database_engine


def test_development_cors_uses_local_origins() -> None:
    # Given
    settings = Settings(environment=Environment.DEVELOPMENT)

    # When
    origins = settings.allowed_cors_origins

    # Then
    assert "http://localhost:3000" in origins
    assert "http://localhost:8081" in origins


def test_production_cors_uses_only_configured_origins() -> None:
    # Given
    production_origin = "https://app.umpa-food.example"
    settings = Settings(
        environment=Environment.PRODUCTION,
        cors_origins=(production_origin,),
    )

    # When
    origins = settings.allowed_cors_origins

    # Then
    assert origins == (production_origin,)


def test_sync_sqlite_engine_executes_query(tmp_path: Path) -> None:
    # Given
    database_path = tmp_path / "sync.db"
    settings = Settings(database_url=f"sqlite:///{database_path}")
    engine = create_database_engine(settings)

    # When
    with engine.connect() as connection:
        value = connection.execute(text("select 1")).scalar_one()

    # Then
    assert value == 1
    engine.dispose()


def test_ai_backend_is_disabled_when_base_url_is_not_configured(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Given
    monkeypatch.delenv("OPENAI_BASE_URL", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    settings = Settings()

    # When
    enabled = settings.ai_enabled

    # Then
    assert enabled is False
    assert settings.openai_client_base_url is None


def test_openai_model_defaults_to_luna_when_unset(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Given
    monkeypatch.delenv("OPENAI_MODEL", raising=False)

    # When
    settings = Settings()

    # Then
    assert settings.openai_model == "gpt-5.6-luna"


def test_local_ai_backend_is_enabled_without_api_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Given
    monkeypatch.setenv("OPENAI_BASE_URL", "http://0.0.0.0:9999/v1")
    monkeypatch.setenv("OPENAI_MODEL", "local-compatible-model")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    # When
    settings = Settings()

    # Then
    assert settings.ai_enabled is True
    assert settings.openai_model == "local-compatible-model"
    assert settings.openai_api_key is None
    assert settings.openai_client_base_url == "http://127.0.0.1:9999/v1"
