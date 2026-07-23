from pathlib import Path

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
