from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.models import (
    Household,
    Ingredient,
    IngredientPrice,
    Recipe,
    RecipeIngredient,
    User,
    UserPreference,
)
from app.seed.data import (
    DEMO_HOUSEHOLD_NAME,
    DEMO_OWNER_EMAIL,
    DEMO_OWNER_NAME,
    DEMO_RECIPES,
    INGREDIENTS,
    RecipeSeed,
)
from app.seed.data import (
    REQUIRED_RECIPE_NAMES as REQUIRED_RECIPE_NAMES,
)


class SeedDataError(Exception):
    pass


__all__ = ["DEMO_HOUSEHOLD_NAME", "REQUIRED_RECIPE_NAMES", "SeedDataError", "seed_database"]


def seed_database(
    factory: sessionmaker[Session], recipes: tuple[RecipeSeed, ...] = DEMO_RECIPES
) -> None:
    with factory.begin() as session:
        household = _seed_household(session)
        ingredients = _seed_ingredients(session, household)
        _seed_recipes(session, ingredients, recipes)


def _seed_household(session: Session) -> Household:
    household = session.scalars(
        select(Household).join(User).where(User.email == DEMO_OWNER_EMAIL)
    ).one_or_none()
    if household is not None:
        return household
    owner = User(email=DEMO_OWNER_EMAIL, display_name=DEMO_OWNER_NAME)
    household = Household(name=DEMO_HOUSEHOLD_NAME, owner=owner)
    household.preference = UserPreference(
        household=household,
        member_count=4,
        monthly_budget_krw=800_000,
        planning_weeks=4,
        breakfast_simple=True,
        weekday_max_cooking_minutes=40,
        weekend_max_cooking_minutes=70,
        allergies=[],
        disliked_ingredients=[],
        preferred_cuisines=["한식", "간편식", "면요리"],
    )
    session.add(household)
    session.flush()
    return household


def _seed_ingredients(session: Session, household: Household) -> dict[str, Ingredient]:
    saved: dict[str, Ingredient] = {}
    for seed in INGREDIENTS:
        ingredient = session.scalars(
            select(Ingredient).where(Ingredient.canonical_name == seed.canonical_name)
        ).one_or_none()
        if ingredient is None:
            ingredient = Ingredient(
                canonical_name=seed.canonical_name,
                display_name_ko=seed.display_name_ko,
                category=seed.category,
                default_unit=seed.unit,
                grams_per_piece=seed.grams_per_piece,
                shelf_life_days=seed.shelf_life_days,
                storage_type=seed.storage_type,
                default_package_size=seed.default_package_size,
                default_package_unit=seed.default_package_unit or seed.unit,
                default_price_krw=seed.price_krw,
                aliases=[seed.display_name_ko],
                allergen_tags=list(seed.allergens),
            )
            session.add(ingredient)
            session.flush()
        if (
            session.scalars(
                select(IngredientPrice).where(
                    IngredientPrice.ingredient_id == ingredient.id,
                    IngredientPrice.household_id == household.id,
                )
            ).one_or_none()
            is None
        ):
            session.add(
                IngredientPrice(
                    ingredient=ingredient,
                    household=household,
                    price_krw=seed.price_krw,
                    package_size=seed.default_package_size,
                    package_unit=seed.default_package_unit or seed.unit,
                    source="seed_estimate",
                )
            )
        saved[seed.canonical_name] = ingredient
    return saved


def _seed_recipes(
    session: Session, ingredients: dict[str, Ingredient], recipes: tuple[RecipeSeed, ...]
) -> None:
    names = [recipe.name for recipe in recipes]
    if len(names) != len(set(names)):
        message = "seed recipes contain duplicate names"
        raise SeedDataError(message)
    for seed in recipes:
        if (
            session.scalars(select(Recipe).where(Recipe.name == seed.name)).one_or_none()
            is not None
        ):
            continue
        try:
            recipe_ingredients = [
                RecipeIngredient(
                    ingredient=ingredients[item.canonical_name],
                    quantity=item.quantity,
                    unit=item.unit,
                    position=position,
                )
                for position, item in enumerate(seed.ingredients)
            ]
        except KeyError as error:
            message = f"recipe '{seed.name}' references an unknown ingredient: {error.args[0]}"
            raise SeedDataError(message) from error
        recipe = Recipe(
            name=seed.name,
            meal_types=list(seed.meal_types),
            servings=seed.servings,
            cooking_minutes=seed.cooking_minutes,
            difficulty=seed.difficulty,
            cuisine="한식",
            instructions=list(seed.instructions),
            nutrition_per_serving=seed.nutrition_per_serving,
            nutrition_is_estimate=True,
            estimated_cost_krw=seed.estimated_cost_krw,
            cost_is_estimate=True,
            tags=list(seed.tags),
            allergens=list(seed.allergens),
            ingredients=recipe_ingredients,
        )
        session.add(recipe)
