from dataclasses import dataclass
from datetime import datetime
from math import ceil

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload, sessionmaker

from app.models import (
    Ingredient,
    MealPlan,
    MealPlanDay,
    PantryItem,
    PlannedMeal,
    Recipe,
    RecipeIngredient,
    ShoppingList,
    ShoppingListItem,
)
from app.services import shopping_purchase
from app.services.pricing import (
    PriceEstimateRequest,
    PricingIngredient,
    estimate_price,
)
from app.services.shopping_helpers import price_observations, unit_metadata
from app.services.units import Quantity, convert_quantity
from app.shopping_schemas import PurchaseCommand, ShoppingListCommand

__all__ = [
    "PurchaseCommand",
    "ShoppingListCommand",
    "create_shopping_list",
    "record_purchase",
]

ShoppingListItemNotFoundError = shopping_purchase.ShoppingListItemNotFoundError
record_purchase = shopping_purchase.record_purchase


@dataclass(frozen=True, slots=True)
class MealPlanNotFoundError(Exception):
    meal_plan_id: str

    def __str__(self) -> str:
        return f"meal plan {self.meal_plan_id} not found"


@dataclass(frozen=True, slots=True)
class PackageMetadataMissingError(Exception):
    ingredient_id: str

    def __str__(self) -> str:
        return f"ingredient {self.ingredient_id} has no package metadata"


@dataclass(frozen=True, slots=True)
class _Requirement:
    ingredient: Ingredient
    quantity: float


@dataclass(frozen=True, slots=True)
class _CreationContext:
    shopping_list: ShoppingList
    as_of: datetime


def create_shopping_list(
    factory: sessionmaker[Session],
    command: ShoppingListCommand,
) -> ShoppingList:
    """Create one atomic, idempotent shopping-list inventory transaction."""
    with factory.begin() as session:
        plan = session.scalar(select(MealPlan).where(MealPlan.id == command.meal_plan_id))
        if plan is None:
            raise MealPlanNotFoundError(command.meal_plan_id)
        existing = session.scalar(
            select(ShoppingList)
            .where(
                ShoppingList.household_id == plan.household_id,
                ShoppingList.idempotency_key == command.idempotency_key,
            )
            .options(selectinload(ShoppingList.items).selectinload(ShoppingListItem.ingredient))
        )
        if existing is not None:
            return existing
        shopping_list = ShoppingList(
            household_id=plan.household_id,
            meal_plan_id=plan.id,
            idempotency_key=command.idempotency_key,
        )
        context = _CreationContext(shopping_list=shopping_list, as_of=command.as_of)
        requirements = _aggregate_requirements(session, plan.id)
        items = [
            item
            for requirement in requirements
            if (item := _create_shortage_item(session, context, requirement)) is not None
        ]
        items.sort(key=lambda item: (item.category, item.ingredient_name, item.ingredient_id))
        for position, item in enumerate(items):
            item.position = position
        shopping_list.items.extend(items)
        shopping_list.total_estimated_price_krw = sum(item.estimated_price_krw for item in items)
        session.add(shopping_list)
        session.flush()
        return shopping_list


def _aggregate_requirements(session: Session, meal_plan_id: str) -> list[_Requirement]:
    meals = session.scalars(
        select(PlannedMeal)
        .join(MealPlanDay)
        .where(MealPlanDay.meal_plan_id == meal_plan_id)
        .options(
            selectinload(PlannedMeal.recipe)
            .selectinload(Recipe.ingredients)
            .selectinload(RecipeIngredient.ingredient)
        )
        .order_by(MealPlanDay.plan_date, PlannedMeal.slot, PlannedMeal.id)
    ).all()
    totals: dict[str, _Requirement] = {}
    for meal in meals:
        scale = meal.servings / meal.recipe.servings
        for recipe_item in meal.recipe.ingredients:
            ingredient = recipe_item.ingredient
            normalized = convert_quantity(
                Quantity(recipe_item.quantity * scale, recipe_item.unit),
                ingredient.default_unit,
                unit_metadata(ingredient),
            )
            prior = totals.get(ingredient.id)
            totals[ingredient.id] = _Requirement(
                ingredient=ingredient,
                quantity=normalized.value + (prior.quantity if prior is not None else 0),
            )
    return sorted(
        totals.values(),
        key=lambda requirement: (
            requirement.ingredient.category,
            requirement.ingredient.display_name_ko,
            requirement.ingredient.id,
        ),
    )


def _create_shortage_item(
    session: Session,
    context: _CreationContext,
    requirement: _Requirement,
) -> ShoppingListItem | None:
    pantry_used = _consume_pantry(
        session,
        context.shopping_list.household_id,
        requirement,
    )
    shortage = requirement.quantity - pantry_used
    if shortage <= 0:
        return None
    ingredient = requirement.ingredient
    match (ingredient.default_package_size, ingredient.default_package_unit):
        case (float() | int() as package_size, str() as package_unit) if package_size > 0:
            shortage_in_package_unit = convert_quantity(
                Quantity(shortage, ingredient.default_unit),
                package_unit,
                unit_metadata(ingredient),
            )
        case _:
            raise PackageMetadataMissingError(ingredient.id)
    package_count = ceil(shortage_in_package_unit.value / package_size)
    purchase_quantity = package_count * package_size
    estimate = estimate_price(
        PriceEstimateRequest(
            ingredient=PricingIngredient(
                seed_price_krw=ingredient.default_price_krw,
                unit_metadata=unit_metadata(ingredient),
            ),
            required_quantity=Quantity(purchase_quantity, package_unit),
            household_id=context.shopping_list.household_id,
            observations=price_observations(
                ingredient.prices,
                context.shopping_list.household_id,
            ),
            as_of=context.as_of,
        )
    )
    return ShoppingListItem(
        ingredient=ingredient,
        ingredient_name=ingredient.display_name_ko,
        category=ingredient.category,
        required_quantity=requirement.quantity,
        required_unit=ingredient.default_unit,
        pantry_quantity_used=pantry_used,
        shortage_quantity=shortage,
        shortage_unit=ingredient.default_unit,
        package_size=package_size,
        package_unit=package_unit,
        package_count=package_count,
        purchase_quantity=purchase_quantity,
        estimated_price_krw=estimate.amount_krw,
        price_source=estimate.source.value,
        excluded_keywords=[],
        position=0,
    )


def _consume_pantry(
    session: Session,
    household_id: str,
    requirement: _Requirement,
) -> float:
    ingredient = requirement.ingredient
    remaining = requirement.quantity
    used = 0.0
    pantry_items = session.scalars(
        select(PantryItem)
        .where(
            PantryItem.household_id == household_id,
            PantryItem.ingredient_id == ingredient.id,
        )
        .order_by(
            PantryItem.expires_at.asc().nulls_last(),
            PantryItem.purchased_at.asc().nulls_last(),
            PantryItem.id,
        )
    ).all()
    for pantry_item in pantry_items:
        consumed = min(remaining, pantry_item.normalized_quantity)
        used += consumed
        remaining -= consumed
        normalized_remainder = pantry_item.normalized_quantity - consumed
        if normalized_remainder <= 0:
            session.delete(pantry_item)
        else:
            original_remainder = convert_quantity(
                Quantity(normalized_remainder, ingredient.default_unit),
                pantry_item.unit,
                unit_metadata(ingredient),
            )
            pantry_item.normalized_quantity = normalized_remainder
            pantry_item.quantity = original_remainder.value
        if remaining <= 0:
            break
    return used
