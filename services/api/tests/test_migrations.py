from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_empty_sqlite_database_upgrades_to_head(tmp_path: Path) -> None:
    # Given
    database_path = tmp_path / "empty.db"
    config = Config("alembic.ini")
    config.set_main_option("sqlalchemy.url", f"sqlite:///{database_path}")

    # When
    command.upgrade(config, "head")

    # Then
    engine = create_engine(f"sqlite:///{database_path}")
    with engine.connect() as connection:
        assert inspect(connection).has_table("alembic_version")
    engine.dispose()
