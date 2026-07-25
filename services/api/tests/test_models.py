from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import (
    DietaryRestriction,
    Household,
    HouseholdMember,
    Ingredient,
    IngredientPrice,
    Recipe,
    RecipeIngredient,
    User,
    UserPreference,
)


@pytest.fixture
def migrated_database_url(tmp_path: Path) -> str:
    database_url = f"sqlite:///{tmp_path / 'models.db'}"
    config = Config("alembic.ini")
    config.set_main_option("sqlalchemy.url", database_url)
    command.upgrade(config, "head")
    return database_url


def test_models_round_trip_domain_metadata(migrated_database_url: str) -> None:
    # Given
    engine = create_engine(migrated_database_url)
    with Session(engine) as session:
        user = User(email="owner@example.test", display_name="보호자")
        household = Household(name="우리 집", owner=user)
        member = HouseholdMember(household=household, name="아이", user=user)
        restriction = DietaryRestriction(
            household=household,
            member=member,
            restriction_type="allergy",
            value="땅콩",
            severity="avoid",
        )
        preference = UserPreference(
            household=household,
            member_count=3,
            monthly_budget_krw=600_000,
            planning_weeks=1,
            breakfast_simple=True,
            weekday_max_cooking_minutes=30,
            weekend_max_cooking_minutes=60,
            allergies=["땅콩", "갑각류"],
            disliked_ingredients=["고수"],
            preferred_cuisines=["한식"],
        )
        ingredient = Ingredient(
            canonical_name="egg",
            display_name_ko="달걀",
            category="단백질",
            default_unit="개",
            grams_per_piece=50.0,
            shelf_life_days=21,
            storage_type="refrigerated",
            default_package_size=10.0,
            default_package_unit="팩",
            default_price_krw=5_000,
            aliases=["계란", "달걀"],
            allergen_tags=["egg"],
        )
        price = IngredientPrice(
            ingredient=ingredient,
            household=household,
            price_krw=5_000,
            package_size=10.0,
            package_unit="개",
            source="household",
        )
        recipe = Recipe(
            name="달걀찜",
            meal_types=["breakfast", "dinner"],
            servings=3,
            cooking_minutes=20,
            difficulty="easy",
            cuisine="한식",
            instructions=["달걀을 푼다", "찐다"],
            nutrition_per_serving={
                "calories_kcal": 180.0,
                "protein_g": 12.0,
                "carbs_g": 4.0,
                "fat_g": 11.0,
            },
            nutrition_is_estimate=True,
            estimated_cost_krw=4_500,
            cost_is_estimate=True,
            tags=["간단식"],
            allergens=["egg"],
        )
        recipe.ingredients.append(RecipeIngredient(ingredient=ingredient, quantity=6.0, unit="개"))
        session.add_all([restriction, preference, price, recipe])

        # When
        session.commit()
        session.expire_all()

        # Then
        saved_ingredient = session.scalars(
            select(Ingredient).where(Ingredient.canonical_name == "egg")
        ).one()
        saved_recipe = session.scalars(select(Recipe).where(Recipe.name == "달걀찜")).one()
        saved_preference = session.scalars(select(UserPreference)).one()
        saved_restriction = session.scalars(select(DietaryRestriction)).one()
        assert saved_ingredient.aliases == ["계란", "달걀"]
        assert saved_ingredient.allergen_tags == ["egg"]
        assert (saved_ingredient.default_package_size, saved_ingredient.default_package_unit) == (
            10.0,
            "팩",
        )
        assert saved_recipe.nutrition_is_estimate is True
        assert saved_recipe.nutrition_per_serving["protein_g"] == 12.0
        assert saved_recipe.cost_is_estimate is True
        assert saved_preference.allergies == ["땅콩", "갑각류"]
        assert saved_restriction.value == "땅콩"
    engine.dispose()


def test_duplicate_canonical_ingredient_rolls_back(migrated_database_url: str) -> None:
    # Given
    engine = create_engine(migrated_database_url)
    first = Ingredient(
        canonical_name="egg",
        display_name_ko="달걀",
        category="other",
        default_unit="g",
        storage_type="pantry",
    )
    duplicate = Ingredient(
        canonical_name="egg",
        display_name_ko="계란",
        category="other",
        default_unit="g",
        storage_type="pantry",
    )

    # When
    with Session(engine) as session:
        session.add_all([first, duplicate])
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()

        # Then
        assert session.scalars(select(Ingredient)).all() == []
    engine.dispose()
