from dataclasses import dataclass
from typing import assert_never

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.ai_schemas import CommandIntent
from app.meal_change_schemas import MealPlanNamedDifference
from app.meal_plan_schemas import MealSlot, PlannedMealContract
from app.models import PlannedMeal, Recipe
from app.planner_schemas import MealPlanApiResponse
from app.services.meal_change_rules import (
    PreparedChange,
    UnavailableChange,
    prepare_change,
)
from app.services.optimization import LockedMeal, optimize_meal_plan
from app.services.planner_api import (
    _plan_meals,
    demo_household,
    owned_plan,
    plan_response,
)
from app.services.planner_candidates import optimization_request
from app.services.planning_period import period_weeks as stored_period_weeks


class StaleMealPlanError(Exception):
    __slots__ = ("meal_plan_id",)

    def __init__(self, meal_plan_id: str) -> None:
        self.meal_plan_id = meal_plan_id
        super().__init__(meal_plan_id)


@dataclass(frozen=True, slots=True)
class MealChangeExecution:
    before: MealPlanApiResponse
    after: MealPlanApiResponse
    differences: list[MealPlanNamedDifference]
    applied: bool
    guidance_ko: str


def meal_plan_signature(plan: MealPlanApiResponse) -> str:
    rows = (
        f"{meal.id}|{meal.recipe_id}|{int(meal.locked)}" for day in plan.days for meal in day.meals
    )
    return "\n".join(rows)


def apply_meal_change(
    factory: sessionmaker[Session],
    meal_plan_id: str,
    intent: CommandIntent,
    expected_plan_signature: str,
) -> MealChangeExecution:
    with factory.begin() as session:
        household, preference = demo_household(session)
        plan = owned_plan(session, household.id, meal_plan_id)
        before = plan_response(session, plan, preference)
        if meal_plan_signature(before) != expected_plan_signature:
            raise StaleMealPlanError(meal_plan_id)
        meals = _plan_meals(session, plan.id)
        preparation = prepare_change(
            session,
            optimization_request(
                session,
                preference,
                plan.week_start,
                _locked_meals(meals),
                stored_period_weeks(len(plan.days)),
            ),
            intent,
            meals,
        )
        match preparation:
            case UnavailableChange(guidance_ko=guidance):
                return MealChangeExecution(
                    before=before,
                    after=before,
                    differences=[],
                    applied=False,
                    guidance_ko=guidance,
                )
            case PreparedChange(
                request=request,
                weekly_budget_krw=budget,
                guidance_ko=guidance,
            ):
                result = optimize_meal_plan(request)
                if result.plan is None:
                    return MealChangeExecution(
                        before=before,
                        after=before,
                        differences=[],
                        applied=False,
                        guidance_ko="조건에 맞는 안전한 변경을 찾지 못해 기존 식단을 유지했어요.",
                    )
                differences = _apply_result(session, meals, result.plan.meals)
                session.flush()
                after = plan_response(
                    session,
                    plan,
                    preference,
                    weekly_budget_krw=budget,
                )
                return MealChangeExecution(
                    before=before,
                    after=after,
                    differences=differences,
                    applied=bool(differences) or budget is not None,
                    guidance_ko=guidance,
                )
            case unreachable:
                assert_never(unreachable)


def _locked_meals(meals: list[PlannedMeal]) -> tuple[LockedMeal, ...]:
    return tuple(
        LockedMeal(
            plan_date=meal.day.plan_date,
            slot=MealSlot(meal.slot),
            recipe_id=meal.recipe_id,
        )
        for meal in meals
        if meal.locked
    )


def _apply_result(
    session: Session,
    meals: list[PlannedMeal],
    selected_meals: tuple[PlannedMealContract, ...],
) -> list[MealPlanNamedDifference]:
    selected = {(item.plan_date, item.slot): item.recipe_id for item in selected_meals}
    recipe_names = dict[str, str](session.execute(select(Recipe.id, Recipe.name)).tuples().all())
    differences: list[MealPlanNamedDifference] = []
    for meal in meals:
        replacement_id = selected[(meal.day.plan_date, MealSlot(meal.slot))]
        if meal.locked or replacement_id == meal.recipe_id:
            continue
        differences.append(
            MealPlanNamedDifference(
                planned_meal_id=meal.id,
                plan_date=meal.day.plan_date,
                slot=MealSlot(meal.slot),
                previous_recipe_id=meal.recipe_id,
                previous_recipe_name=recipe_names[meal.recipe_id],
                new_recipe_id=replacement_id,
                new_recipe_name=recipe_names[replacement_id],
            )
        )
        meal.recipe_id = replacement_id
    return differences
