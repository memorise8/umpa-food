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
        inspector = inspect(connection)
        assert set(inspector.get_table_names()) >= {
            "alembic_version",
            "dietary_restrictions",
            "household_members",
            "households",
            "ingredient_prices",
            "ingredients",
            "recipe_ingredients",
            "recipes",
            "user_preferences",
            "users",
        }
        assert {column["name"] for column in inspector.get_columns("ingredients")} >= {
            "aliases",
            "allergen_tags",
            "default_package_size",
            "default_package_unit",
            "grams_per_piece",
            "shelf_life_days",
            "storage_type",
        }
        assert {column["name"] for column in inspector.get_columns("recipes")} >= {
            "cost_is_estimate",
            "nutrition_per_serving",
            "nutrition_is_estimate",
        }
    engine.dispose()
