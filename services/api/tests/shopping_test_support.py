from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.models import (
    Household,
    Ingredient,
    IngredientPrice,
    MealPlan,
    MealPlanDay,
    PantryItem,
    PlannedMeal,
    Recipe,
    RecipeIngredient,
    ShoppingList,
    User,
)
from app.services.shopping import ShoppingListCommand, create_shopping_list


@dataclass(frozen=True, slots=True)
class ShoppingFixture:
    factory: sessionmaker[Session]
    household_id: str
    meal_plan_id: str


@pytest.fixture
def shopping_fixture(tmp_path: Path) -> Iterator[ShoppingFixture]:
    database_url = f"sqlite:///{tmp_path / 'shopping.db'}"
    config = Config("alembic.ini")
    config.set_main_option("sqlalchemy.url", database_url)
    command.upgrade(config, "head")
    engine = create_engine(database_url)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory.begin() as session:
        household = Household(
            name="쇼핑 테스트",
            owner=User(email="shopping@example.test", display_name="보호자"),
        )
        ingredients = (
            _ingredient(_IngredientData("onion", "양파", "채소", "개", 4, 400)),
            _ingredient(_IngredientData("egg", "달걀", "단백질", "개", 10, 5_000)),
            _ingredient(_IngredientData("kimchi", "김치", "반찬", "g", 500, 3_000)),
        )
        first = _recipe("첫 메뉴", ingredients, (5, 7, 700))
        second = _recipe("둘째 메뉴", ingredients, (3, 5, 800))
        plan = MealPlan(household=household, week_start=date(2026, 7, 27))
        day = MealPlanDay(meal_plan=plan, plan_date=plan.week_start)
        day.meals.extend(
            (
                PlannedMeal(day=day, recipe=first, slot="lunch", servings=4),
                PlannedMeal(day=day, recipe=second, slot="dinner", servings=4),
            )
        )
        session.add_all((plan, *_pantry_fixture(household, ingredients)))
        session.flush()
        fixture = ShoppingFixture(factory, household.id, plan.id)
    yield fixture
    engine.dispose()


@dataclass(frozen=True, slots=True)
class _IngredientData:
    canonical_name: str
    display_name: str
    category: str
    unit: str
    package_size: float
    price: int


def _ingredient(data: _IngredientData) -> Ingredient:
    ingredient = Ingredient(
        canonical_name=data.canonical_name,
        display_name_ko=data.display_name,
        category=data.category,
        default_unit=data.unit,
        storage_type="refrigerated",
        default_package_size=data.package_size,
        default_package_unit=data.unit,
        default_price_krw=data.price,
    )
    ingredient.prices.append(
        IngredientPrice(
            price_krw=data.price,
            package_size=data.package_size,
            package_unit=data.unit,
            source="demo",
        )
    )
    return ingredient


def _recipe(
    name: str,
    ingredients: tuple[Ingredient, ...],
    quantities: tuple[float, ...],
) -> Recipe:
    recipe = Recipe(
        name=name,
        meal_types=["lunch", "dinner"],
        servings=4,
        cooking_minutes=20,
        difficulty="easy",
        cuisine="한식",
        instructions=["조리"],
        nutrition_per_serving={
            "calories_kcal": 100.0,
            "protein_g": 10.0,
            "carbs_g": 10.0,
            "fat_g": 5.0,
        },
        estimated_cost_krw=10_000,
    )
    recipe.ingredients.extend(
        RecipeIngredient(ingredient=ingredient, quantity=quantity, unit=ingredient.default_unit)
        for ingredient, quantity in zip(ingredients, quantities, strict=True)
    )
    return recipe


def _pantry_fixture(
    household: Household,
    ingredients: tuple[Ingredient, ...],
) -> tuple[PantryItem, ...]:
    quantities = (3.0, 10.0, 1.0)
    units = ("개", "개", "kg")
    normalized = (3.0, 10.0, 1_000.0)
    return tuple(
        PantryItem(
            household=household,
            ingredient=ingredient,
            quantity=quantity,
            unit=unit,
            normalized_quantity=normalized_quantity,
            normalized_unit=ingredient.default_unit,
            storage_location="refrigerator",
            expires_at=datetime(2026, 7, 30, tzinfo=UTC),
        )
        for ingredient, quantity, unit, normalized_quantity in zip(
            ingredients,
            quantities,
            units,
            normalized,
            strict=True,
        )
    )


def create_list(
    fixture: ShoppingFixture,
    key: str = "fixture-key",
    as_of: datetime = datetime(2026, 7, 26, 12, tzinfo=UTC),
) -> ShoppingList:
    return create_shopping_list(
        fixture.factory,
        ShoppingListCommand(
            meal_plan_id=fixture.meal_plan_id,
            idempotency_key=key,
            as_of=as_of,
        ),
    )
