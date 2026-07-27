from http import HTTPStatus
from uuid import UUID

from fastapi import APIRouter
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.meal_plan_schemas import MealSlot
from app.models import MealPlanDay, PlannedMeal, Recipe
from app.planner_schemas import (
    GenerateMealPlanRequest,
    MealPlanApiResponse,
    MealPlanOptimizationResponse,
    OptimizeMealPlanRequest,
    PlannedMealApiResponse,
    PlannedMealPatch,
)
from app.services.meal_plans import PlannedMealChange, change_planned_meal
from app.services.planner_api import (
    PlannerResourceNotFoundError,
    demo_household,
    generate_plan,
    optimize_saved_plan,
    read_plan,
)


def create_planner_router(factory: sessionmaker[Session]) -> APIRouter:
    router = APIRouter()

    @router.post(
        "/meal-plans/generate",
        status_code=HTTPStatus.CREATED,
    )
    def post_generate(payload: GenerateMealPlanRequest) -> MealPlanApiResponse:
        generated = generate_plan(factory, payload.week_start, payload.period_weeks)
        return read_plan(factory, generated.meal_plan_id)

    @router.get("/meal-plans/{meal_plan_id}")
    def get_plan(meal_plan_id: UUID) -> MealPlanApiResponse:
        return read_plan(factory, str(meal_plan_id))

    @router.post(
        "/meal-plans/{meal_plan_id}/optimize",
    )
    def post_optimize(
        meal_plan_id: UUID,
        _payload: OptimizeMealPlanRequest,
    ) -> MealPlanOptimizationResponse:
        plan_id = str(meal_plan_id)
        differences = optimize_saved_plan(factory, plan_id)
        return MealPlanOptimizationResponse(
            meal_plan=read_plan(factory, plan_id),
            differences=differences,
        )

    @router.patch(
        "/planned-meals/{planned_meal_id}",
    )
    def patch_planned_meal(
        planned_meal_id: UUID,
        payload: PlannedMealPatch,
    ) -> PlannedMealApiResponse:
        meal_id = str(planned_meal_id)
        with factory() as session:
            meal = _owned_meal(session, meal_id)
            if session.get(Recipe, payload.recipe_id) is None:
                raise PlannerResourceNotFoundError.recipe(payload.recipe_id)
            household_id = meal.day.meal_plan.household_id
            demo, _preference = demo_household(session)
            if household_id != demo.id:
                raise PlannerResourceNotFoundError.planned_meal(meal_id)
        change_planned_meal(
            factory,
            meal_id,
            PlannedMealChange(
                recipe_id=payload.recipe_id,
                servings=payload.servings,
            ),
        )
        with factory() as session:
            return _meal_response(_owned_meal(session, meal_id))

    @router.post(
        "/planned-meals/{planned_meal_id}/lock",
    )
    def post_lock(planned_meal_id: UUID) -> PlannedMealApiResponse:
        meal_id = str(planned_meal_id)
        with factory.begin() as session:
            meal = _owned_meal(session, meal_id)
            demo, _preference = demo_household(session)
            if meal.day.meal_plan.household_id != demo.id:
                raise PlannerResourceNotFoundError.planned_meal(meal_id)
            meal.locked = True
            session.flush()
            return _meal_response(meal)

    return router


def _owned_meal(session: Session, meal_id: str) -> PlannedMeal:
    meal = session.scalar(select(PlannedMeal).join(MealPlanDay).where(PlannedMeal.id == meal_id))
    if meal is None:
        raise PlannerResourceNotFoundError.planned_meal(meal_id)
    return meal


def _meal_response(meal: PlannedMeal) -> PlannedMealApiResponse:
    return PlannedMealApiResponse(
        id=meal.id,
        recipe_id=meal.recipe_id,
        slot=MealSlot(meal.slot),
        servings=meal.servings,
        locked=meal.locked,
    )
