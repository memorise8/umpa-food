from dataclasses import dataclass
from datetime import date
from typing import Literal, Self

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload, sessionmaker

from app.meal_plan_schemas import (
    MealPlanDayResponse,
    MealSlot,
    PlannedMealResponse,
)
from app.models import (
    Household,
    MealPlan,
    MealPlanDay,
    PlannedMeal,
    Recipe,
    UserPreference,
)
from app.planner_schemas import (
    MealPlanApiResponse,
    MealPlanCostSummary,
    MealPlanDifference,
)
from app.seed.data import DEMO_OWNER_EMAIL
from app.services.meal_plans import create_meal_plan
from app.services.optimization import (
    LockedMeal,
    optimize_meal_plan,
)
from app.services.planner_candidates import optimization_request
from app.services.planning_period import WEEKS_PER_MONTH
from app.services.planning_period import period_weeks as stored_period_weeks


class PlannerResourceNotFoundError(Exception):
    __slots__ = ("resource", "resource_id")

    def __init__(self, resource: str, resource_id: str) -> None:
        self.resource = resource
        self.resource_id = resource_id
        super().__init__(resource, resource_id)

    def __str__(self) -> str:
        return f"{self.resource} {self.resource_id} not found"

    @classmethod
    def demo_household(cls) -> Self:
        return cls("household", "demo")

    @classmethod
    def meal_plan(cls, resource_id: str) -> Self:
        return cls("meal plan", resource_id)

    @classmethod
    def planned_meal(cls, resource_id: str) -> Self:
        return cls("planned meal", resource_id)

    @classmethod
    def recipe(cls, resource_id: str) -> Self:
        return cls("recipe", resource_id)

    @classmethod
    def shopping_list(cls, resource_id: str) -> Self:
        return cls("shopping list", resource_id)

    @classmethod
    def shopping_list_item(cls, resource_id: str) -> Self:
        return cls("shopping list item", resource_id)


class OverBudgetError(Exception):
    __slots__ = ("weekly_budget_krw",)

    def __init__(self, weekly_budget_krw: int) -> None:
        self.weekly_budget_krw = weekly_budget_krw
        super().__init__(weekly_budget_krw)

    def __str__(self) -> str:
        return f"no meal plan fits weekly budget {self.weekly_budget_krw}"


@dataclass(frozen=True, slots=True)
class GeneratedPlan:
    meal_plan_id: str


def generate_plan(
    factory: sessionmaker[Session],
    week_start: date,
    period_weeks: Literal[1, 4] = 1,
) -> GeneratedPlan:
    with factory() as session:
        household, preference = demo_household(session)
        request = optimization_request(session, preference, week_start, (), period_weeks)
    result = optimize_meal_plan(request)
    if result.plan is None:
        raise OverBudgetError(request.weekly_budget_krw)
    return GeneratedPlan(create_meal_plan(factory, household.id, result.plan))


def optimize_saved_plan(
    factory: sessionmaker[Session],
    meal_plan_id: str,
) -> list[MealPlanDifference]:
    with factory.begin() as session:
        household, preference = demo_household(session)
        plan = owned_plan(session, household.id, meal_plan_id)
        meals = _plan_meals(session, plan.id)
        locked = tuple(
            LockedMeal(
                plan_date=meal.day.plan_date,
                slot=MealSlot(meal.slot),
                recipe_id=meal.recipe_id,
            )
            for meal in meals
            if meal.locked
        )
        period_weeks = stored_period_weeks(len({meal.day.plan_date for meal in meals}))
        request = optimization_request(
            session,
            preference,
            plan.week_start,
            locked,
            period_weeks,
        )
        result = optimize_meal_plan(request)
        if result.plan is None:
            raise OverBudgetError(request.weekly_budget_krw)
        selected = {(meal.plan_date, meal.slot): meal for meal in result.plan.meals}
        differences: list[MealPlanDifference] = []
        for meal in meals:
            replacement = selected[(meal.day.plan_date, MealSlot(meal.slot))]
            if replacement.recipe_id == meal.recipe_id:
                continue
            differences.append(
                MealPlanDifference(
                    planned_meal_id=meal.id,
                    plan_date=meal.day.plan_date,
                    slot=MealSlot(meal.slot),
                    previous_recipe_id=meal.recipe_id,
                    new_recipe_id=replacement.recipe_id,
                )
            )
            meal.recipe_id = replacement.recipe_id
        return differences


def read_plan(
    factory: sessionmaker[Session],
    meal_plan_id: str,
) -> MealPlanApiResponse:
    with factory() as session:
        household, preference = demo_household(session)
        plan = owned_plan(session, household.id, meal_plan_id)
        return plan_response(session, plan, preference)


def plan_response(
    session: Session,
    plan: MealPlan,
    preference: UserPreference,
    *,
    weekly_budget_krw: int | None = None,
) -> MealPlanApiResponse:
    session.refresh(plan, attribute_names=["days"])
    for day in plan.days:
        session.refresh(day, attribute_names=["meals"])
    costs = _recipe_costs(session)
    estimated = sum(costs[meal.recipe_id] for day in plan.days for meal in day.meals)
    budget = (
        preference.monthly_budget_krw // WEEKS_PER_MONTH
        if weekly_budget_krw is None
        else weekly_budget_krw
    )
    period_weeks = stored_period_weeks(len(plan.days))
    return MealPlanApiResponse(
        id=plan.id,
        household_id=plan.household_id,
        week_start=plan.week_start,
        period_weeks=period_weeks,
        days=[
            MealPlanDayResponse(
                id=day.id,
                plan_date=day.plan_date,
                meals=[
                    PlannedMealResponse(
                        id=meal.id,
                        recipe_id=meal.recipe_id,
                        slot=MealSlot(meal.slot),
                        servings=meal.servings,
                        locked=meal.locked,
                    )
                    for meal in day.meals
                ],
            )
            for day in plan.days
        ],
        summary=MealPlanCostSummary(
            estimated_cost_krw=estimated,
            weekly_budget_krw=budget,
            remaining_budget_krw=budget * period_weeks - estimated,
        ),
    )


def demo_household(session: Session) -> tuple[Household, UserPreference]:
    household = session.scalar(
        select(Household)
        .join(Household.owner)
        .where(Household.owner.has(email=DEMO_OWNER_EMAIL))
        .options(selectinload(Household.preference))
    )
    if household is None or household.preference is None:
        raise PlannerResourceNotFoundError.demo_household()
    return household, household.preference


def owned_plan(session: Session, household_id: str, meal_plan_id: str) -> MealPlan:
    plan = session.scalar(
        select(MealPlan).where(
            MealPlan.id == meal_plan_id,
            MealPlan.household_id == household_id,
        )
    )
    if plan is None:
        raise PlannerResourceNotFoundError.meal_plan(meal_plan_id)
    return plan


def _plan_meals(session: Session, meal_plan_id: str) -> list[PlannedMeal]:
    return list(
        session.scalars(
            select(PlannedMeal)
            .join(MealPlanDay)
            .where(MealPlanDay.meal_plan_id == meal_plan_id)
            .options(selectinload(PlannedMeal.day))
            .order_by(MealPlanDay.plan_date, PlannedMeal.slot)
        ).all()
    )


def _recipe_costs(session: Session) -> dict[str, int]:
    rows = session.execute(select(Recipe.id, Recipe.estimated_cost_krw))
    return {row.id: row.estimated_cost_krw for row in rows}
