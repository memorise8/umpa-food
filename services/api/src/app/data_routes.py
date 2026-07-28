from http import HTTPStatus

from fastapi import APIRouter
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload, sessionmaker
from starlette.exceptions import HTTPException

from app.data_schemas import (
    HouseholdMemberResponse,
    HouseholdPatch,
    HouseholdResponse,
    IngredientResponse,
    NutritionResponse,
    RecipeDetailResponse,
    RecipeIngredientResponse,
    RecipeSummaryResponse,
)
from app.meal_change_routes import create_meal_change_router
from app.models import (
    Household,
    HouseholdMember,
    Ingredient,
    Recipe,
    RecipeIngredient,
    UserPreference,
)
from app.pantry_routes import create_pantry_router
from app.planner_routes import create_planner_router
from app.services.ai_adapter import OpenAIIntentAdapter
from app.shopping_routes import create_shopping_router


def create_data_router(
    factory: sessionmaker[Session],
    intent_adapter: OpenAIIntentAdapter | None = None,
) -> APIRouter:
    router = APIRouter(prefix="/api")
    router.include_router(_create_household_router(factory))
    router.include_router(_create_ingredient_router(factory))
    router.include_router(_create_recipe_router(factory))
    router.include_router(create_pantry_router(factory))
    router.include_router(create_planner_router(factory))
    router.include_router(create_meal_change_router(factory, intent_adapter))
    router.include_router(create_shopping_router(factory))
    return router


def _create_household_router(factory: sessionmaker[Session]) -> APIRouter:
    router = APIRouter()

    @router.get("/household")
    def get_household() -> HouseholdResponse:
        with factory() as session:
            household = _get_household(session)
            return _household_response(household)

    @router.patch("/household")
    def patch_household(payload: HouseholdPatch) -> HouseholdResponse:
        with factory.begin() as session:
            household = _get_household(session)
            preference = _get_preference(household)
            _apply_household_identity_patch(household, payload)
            _apply_preference_patch(preference, payload)
            session.flush()
            return _household_response(household)

    return router


def _create_ingredient_router(factory: sessionmaker[Session]) -> APIRouter:
    router = APIRouter()

    @router.get("/ingredients")
    def list_ingredients() -> list[IngredientResponse]:
        with factory() as session:
            ingredients = session.scalars(
                select(Ingredient).order_by(Ingredient.display_name_ko)
            ).all()
            return [IngredientResponse.model_validate(ingredient) for ingredient in ingredients]

    @router.get("/ingredients/{ingredient_id}")
    def get_ingredient(ingredient_id: str) -> IngredientResponse:
        with factory() as session:
            ingredient = session.get(Ingredient, ingredient_id)
            if ingredient is None:
                raise HTTPException(HTTPStatus.NOT_FOUND, "Ingredient not found")
            return IngredientResponse.model_validate(ingredient)

    return router


def _create_recipe_router(factory: sessionmaker[Session]) -> APIRouter:
    router = APIRouter()

    @router.get("/recipes")
    def list_recipes() -> list[RecipeSummaryResponse]:
        with factory() as session:
            recipes = session.scalars(select(Recipe).order_by(Recipe.name)).all()
            return [RecipeSummaryResponse.model_validate(recipe) for recipe in recipes]

    @router.get("/recipes/{recipe_id}")
    def get_recipe(recipe_id: str) -> RecipeDetailResponse:
        with factory() as session:
            recipe = session.scalar(
                select(Recipe)
                .where(Recipe.id == recipe_id)
                .options(selectinload(Recipe.ingredients).selectinload(RecipeIngredient.ingredient))
            )
            if recipe is None:
                raise HTTPException(HTTPStatus.NOT_FOUND, "Recipe not found")
            return _recipe_detail_response(recipe)

    return router


def _get_household(session: Session) -> Household:
    household = session.scalar(
        select(Household)
        .order_by(Household.created_at)
        .options(selectinload(Household.members), selectinload(Household.preference))
    )
    if household is None:
        raise HTTPException(HTTPStatus.NOT_FOUND, "Household not found")
    return household


def _get_preference(household: Household) -> UserPreference:
    preference = household.preference
    if preference is None:
        raise HTTPException(HTTPStatus.NOT_FOUND, "Household preference not found")
    return preference


def _apply_household_identity_patch(
    household: Household,
    payload: HouseholdPatch,
) -> None:
    if payload.name is not None:
        household.name = payload.name
    if payload.members is not None:
        household.members = [HouseholdMember(name=name) for name in payload.members]


def _apply_preference_patch(
    preference: UserPreference,
    payload: HouseholdPatch,
) -> None:
    if payload.member_count is not None:
        preference.member_count = payload.member_count
    if payload.monthly_budget_krw is not None:
        preference.monthly_budget_krw = payload.monthly_budget_krw
    if payload.allergies is not None:
        preference.allergies = payload.allergies
    if payload.disliked_ingredients is not None:
        preference.disliked_ingredients = payload.disliked_ingredients
    if payload.preferred_cuisines is not None:
        preference.preferred_cuisines = payload.preferred_cuisines
    if payload.weekday_max_cooking_minutes is not None:
        preference.weekday_max_cooking_minutes = payload.weekday_max_cooking_minutes
    if payload.weekend_max_cooking_minutes is not None:
        preference.weekend_max_cooking_minutes = payload.weekend_max_cooking_minutes
    if payload.breakfast_simple is not None:
        preference.breakfast_simple = payload.breakfast_simple


def _household_response(household: Household) -> HouseholdResponse:
    preference = _get_preference(household)
    return HouseholdResponse(
        id=household.id,
        name=household.name,
        members=[
            HouseholdMemberResponse.model_validate(member)
            for member in sorted(
                household.members,
                key=lambda member: (member.created_at, member.id),
            )
        ],
        member_count=preference.member_count,
        monthly_budget_krw=preference.monthly_budget_krw,
        allergies=preference.allergies,
        disliked_ingredients=preference.disliked_ingredients,
        preferred_cuisines=preference.preferred_cuisines,
        weekday_max_cooking_minutes=preference.weekday_max_cooking_minutes,
        weekend_max_cooking_minutes=preference.weekend_max_cooking_minutes,
        breakfast_simple=preference.breakfast_simple,
    )


def _recipe_detail_response(recipe: Recipe) -> RecipeDetailResponse:
    return RecipeDetailResponse(
        id=recipe.id,
        name=recipe.name,
        meal_types=recipe.meal_types,
        servings=recipe.servings,
        cooking_minutes=recipe.cooking_minutes,
        difficulty=recipe.difficulty,
        cuisine=recipe.cuisine,
        estimated_cost_krw=recipe.estimated_cost_krw,
        cost_is_estimate=recipe.cost_is_estimate,
        tags=recipe.tags,
        allergens=recipe.allergens,
        instructions=recipe.instructions,
        nutrition_per_serving=NutritionResponse.model_validate(recipe.nutrition_per_serving),
        nutrition_is_estimate=recipe.nutrition_is_estimate,
        ingredients=[
            RecipeIngredientResponse(
                ingredient_id=item.ingredient_id,
                display_name_ko=item.ingredient.display_name_ko,
                quantity=item.quantity,
                unit=item.unit,
                position=item.position,
                note=item.note,
            )
            for item in recipe.ingredients
        ],
    )
