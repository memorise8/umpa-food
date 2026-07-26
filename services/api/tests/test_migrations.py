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
            "meal_plan_days",
            "meal_plans",
            "pantry_items",
            "planned_meals",
            "purchase_records",
            "recipe_ingredients",
            "recipes",
            "shopping_list_items",
            "shopping_lists",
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
        assert {column["name"] for column in inspector.get_columns("pantry_items")} == {
            "expires_at",
            "household_id",
            "id",
            "ingredient_id",
            "normalized_quantity",
            "normalized_unit",
            "opened",
            "purchased_at",
            "quantity",
            "storage_location",
            "unit",
        }
        assert {column["name"] for column in inspector.get_columns("meal_plans")} == {
            "created_at",
            "household_id",
            "id",
            "week_start",
        }
        assert {column["name"] for column in inspector.get_columns("planned_meals")} == {
            "id",
            "locked",
            "meal_plan_day_id",
            "recipe_id",
            "servings",
            "slot",
        }
        assert {column["name"] for column in inspector.get_columns("shopping_lists")} == {
            "created_at",
            "household_id",
            "id",
            "idempotency_key",
            "meal_plan_id",
            "total_estimated_price_krw",
        }
        assert {column["name"] for column in inspector.get_columns("shopping_list_items")} == {
            "category",
            "checked",
            "estimated_price_krw",
            "excluded_keywords",
            "id",
            "ingredient_id",
            "ingredient_name",
            "package_count",
            "package_size",
            "package_unit",
            "pantry_quantity_used",
            "position",
            "price_source",
            "purchase_quantity",
            "required_quantity",
            "required_unit",
            "shopping_list_id",
            "shortage_quantity",
            "shortage_unit",
        }
        assert {column["name"] for column in inspector.get_columns("purchase_records")} == {
            "actual_price_krw",
            "household_id",
            "id",
            "idempotency_key",
            "ingredient_id",
            "purchased_at",
            "quantity",
            "shopping_list_item_id",
            "unit",
        }
    engine.dispose()
