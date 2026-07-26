from collections.abc import Iterator
from dataclasses import replace
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session, sessionmaker

from app.models import (
    Household,
    Ingredient,
    IngredientPrice,
    Recipe,
    RecipeIngredient,
    UserPreference,
)
from app.seed import (
    DEMO_HOUSEHOLD_NAME,
    REQUIRED_RECIPE_NAMES,
    SeedDataError,
    seed_database,
)
from app.seed.data import DEMO_RECIPES, RecipeIngredientSeed


@pytest.fixture
def migrated_session_factory(tmp_path: Path) -> Iterator[sessionmaker[Session]]:
    # Given
    database_url = f"sqlite:///{tmp_path / 'seed.db'}"
    config = Config("alembic.ini")
    config.set_main_option("sqlalchemy.url", database_url)
    command.upgrade(config, "head")
    engine = create_engine(database_url)

    yield sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    engine.dispose()


def test_seed_database_creates_exact_demo_data_once_when_run_twice(
    migrated_session_factory: sessionmaker[Session],
) -> None:
    # Given
    required_names = set(REQUIRED_RECIPE_NAMES)

    # When
    seed_database(migrated_session_factory)
    seed_database(migrated_session_factory)

    # Then
    with migrated_session_factory() as session:
        household = session.scalars(
            select(Household).where(Household.name == DEMO_HOUSEHOLD_NAME)
        ).one()
        preference = session.scalars(
            select(UserPreference).where(UserPreference.household_id == household.id)
        ).one()
        saved_recipes = session.scalars(select(Recipe)).all()
        assert (
            session.scalar(
                select(func.count())
                .select_from(Household)
                .where(Household.name == DEMO_HOUSEHOLD_NAME)
            )
            == 1
        )
        assert len(saved_recipes) == 30
        assert {recipe.name for recipe in saved_recipes} == required_names
        assert len({recipe.name for recipe in saved_recipes}) == 30
        assert preference.member_count == 4
        assert preference.monthly_budget_krw == 800_000
        assert preference.planning_weeks == 4
        assert preference.breakfast_simple is True
        assert preference.weekday_max_cooking_minutes == 40
        assert preference.weekend_max_cooking_minutes == 70
        assert preference.allergies == []
        assert preference.disliked_ingredients == []
        assert preference.preferred_cuisines == ["한식", "간편식", "면요리"]
        ingredient_count = session.scalar(select(func.count()).select_from(Ingredient))
        onion_count = session.scalar(
            select(func.count()).select_from(Ingredient).where(Ingredient.canonical_name == "onion")
        )
        price_count = session.scalar(select(func.count()).select_from(IngredientPrice))
        assert ingredient_count is not None
        assert ingredient_count >= 18
        assert onion_count == 1
        assert price_count is not None
        assert price_count >= 18
        assert all(recipe.nutrition_is_estimate for recipe in saved_recipes)
        assert all(recipe.cost_is_estimate for recipe in saved_recipes)
        assert all(recipe.ingredients for recipe in saved_recipes)
        assert all(recipe.instructions for recipe in saved_recipes)
        assert all(recipe.tags for recipe in saved_recipes)


def test_seed_database_rolls_back_when_a_recipe_references_an_unknown_ingredient(
    migrated_session_factory: sessionmaker[Session],
) -> None:
    # Given
    malformed_recipe = replace(
        DEMO_RECIPES[0],
        ingredients=(RecipeIngredientSeed("missing-ingredient", 1.0, "g"),),
    )

    # When
    with pytest.raises(SeedDataError, match="unknown ingredient"):
        seed_database(migrated_session_factory, recipes=(malformed_recipe,))

    # Then
    with migrated_session_factory() as session:
        assert session.scalars(select(Household)).all() == []
        assert session.scalars(select(Ingredient)).all() == []
        assert session.scalars(select(Recipe)).all() == []


def test_seed_database_uses_household_scale_recipe_quantities_and_retail_packages(
    migrated_session_factory: sessionmaker[Session],
) -> None:
    # Given / When
    seed_database(migrated_session_factory)

    # Then
    with migrated_session_factory() as session:
        egg_quantity = session.scalar(
            select(RecipeIngredient.quantity)
            .join(RecipeIngredient.recipe)
            .join(RecipeIngredient.ingredient)
            .where(Recipe.name == "김치볶음밥", Ingredient.canonical_name == "egg")
        )
        egg_package_size = session.scalar(
            select(Ingredient.default_package_size).where(Ingredient.canonical_name == "egg")
        )
        rice_package_size = session.scalar(
            select(Ingredient.default_package_size).where(Ingredient.canonical_name == "rice")
        )
        assert egg_quantity == 4
        assert egg_package_size == 10
        assert rice_package_size == 500
