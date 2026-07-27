from datetime import date
from typing import Final, Literal

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.meal_plan_schemas import MealSlot
from app.models import Recipe, RecipeIngredient, UserPreference
from app.services.meal_plans import EligibilityPreferences, RecipeCandidate
from app.services.optimization import LockedMeal, OptimizationCandidate, OptimizationRequest
from app.services.planning_period import WEEKS_PER_MONTH

SIMPLE_BREAKFAST_MINUTES: Final = 20


def optimization_request(
    session: Session,
    preference: UserPreference,
    week_start: date,
    locked: tuple[LockedMeal, ...],
    period_weeks: Literal[1, 4] = 1,
) -> OptimizationRequest:
    recipes = session.scalars(
        select(Recipe).options(
            selectinload(Recipe.ingredients).selectinload(RecipeIngredient.ingredient)
        )
    ).all()
    candidates = tuple(_candidate(recipe) for recipe in recipes)
    return OptimizationRequest(
        week_start=week_start,
        period_weeks=period_weeks,
        member_count=preference.member_count,
        weekly_budget_krw=preference.monthly_budget_krw // WEEKS_PER_MONTH,
        breakfast_simple=preference.breakfast_simple,
        preferences=EligibilityPreferences(
            allergens=frozenset(preference.allergies),
            disliked_ingredients=frozenset(preference.disliked_ingredients),
            weekday_max_cooking_minutes=preference.weekday_max_cooking_minutes,
            weekend_max_cooking_minutes=preference.weekend_max_cooking_minutes,
        ),
        candidates=candidates,
        locked_meals=locked,
    )


def _candidate(recipe: Recipe) -> OptimizationCandidate:
    ingredient_names = frozenset(item.ingredient.canonical_name for item in recipe.ingredients)
    protein_food = min(ingredient_names)
    return OptimizationCandidate(
        recipe=RecipeCandidate(
            recipe_id=recipe.id,
            catalog_key=recipe.name,
            meal_types=frozenset(MealSlot(value) for value in recipe.meal_types),
            cooking_minutes=recipe.cooking_minutes,
            allergens=frozenset(recipe.allergens),
            ingredient_names=ingredient_names,
        ),
        estimated_cost_krw=recipe.estimated_cost_krw,
        inventory_score=0,
        reuse_score=0,
        waste_score=0,
        protein_score=int(recipe.nutrition_per_serving["protein_g"]),
        protein_food=protein_food,
        simple_breakfast=recipe.cooking_minutes <= SIMPLE_BREAKFAST_MINUTES,
    )
