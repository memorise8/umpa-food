from collections.abc import Iterator
from datetime import date, timedelta
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from app.meal_plan_schemas import MealPlanContract, MealSlot, PlannedMealContract
from app.models import Household, MealPlan, MealPlanDay, PlannedMeal, Recipe
from app.seed import seed_database
from app.services.meal_plans import (
    HouseholdServingsMismatchError,
    LockedMealMutationError,
    PlannedMealChange,
    change_planned_meal,
    create_meal_plan,
)


@pytest.fixture
def seeded_factory(tmp_path: Path) -> Iterator[sessionmaker[Session]]:
    database_url = f"sqlite:///{tmp_path / 'meal-plan.db'}"
    config = Config("alembic.ini")
    config.set_main_option("sqlalchemy.url", database_url)
    command.upgrade(config, "head")
    engine = create_engine(database_url)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    seed_database(factory)
    yield factory
    engine.dispose()


def _contract_meals(week_start: date, member_count: int) -> tuple[PlannedMealContract, ...]:
    return tuple(
        PlannedMealContract(
            plan_date=week_start + timedelta(days=offset),
            slot=slot,
            recipe_id=f"{slot}-{offset}",
            servings=member_count,
        )
        for offset in range(7)
        for slot in MealSlot
    )


def test_locked_meal_rejects_change_without_partial_mutation(
    seeded_factory: sessionmaker[Session],
) -> None:
    # Given
    with seeded_factory.begin() as session:
        household = session.scalars(select(Household)).one()
        recipes = session.scalars(select(Recipe).order_by(Recipe.name).limit(2)).all()
        plan = MealPlan(household=household, week_start=date(2026, 7, 27))
        day = MealPlanDay(meal_plan=plan, plan_date=date(2026, 7, 27))
        meal = PlannedMeal(
            day=day,
            recipe=recipes[0],
            slot=MealSlot.DINNER,
            servings=4,
            locked=True,
        )
        session.add(meal)
    meal_id = meal.id
    replacement_id = recipes[1].id

    # When / Then
    with pytest.raises(LockedMealMutationError):
        change_planned_meal(
            seeded_factory,
            meal_id,
            PlannedMealChange(recipe_id=replacement_id, servings=2),
        )
    with seeded_factory() as session:
        unchanged = session.scalars(select(PlannedMeal).where(PlannedMeal.id == meal_id)).one()
        assert (unchanged.recipe_id, unchanged.servings) == (recipes[0].id, 4)


def test_meal_change_cannot_override_persisted_household_servings(
    seeded_factory: sessionmaker[Session],
) -> None:
    # Given
    with seeded_factory.begin() as session:
        household = session.scalars(select(Household)).one()
        recipes = session.scalars(select(Recipe).order_by(Recipe.name).limit(2)).all()
        plan = MealPlan(household=household, week_start=date(2026, 7, 27))
        day = MealPlanDay(meal_plan=plan, plan_date=date(2026, 7, 27))
        meal = PlannedMeal(
            day=day,
            recipe=recipes[0],
            slot=MealSlot.LUNCH,
            servings=4,
            locked=False,
        )
        session.add(meal)

    # When
    with pytest.raises(HouseholdServingsMismatchError) as exception_info:
        change_planned_meal(
            seeded_factory,
            meal.id,
            PlannedMealChange(recipe_id=recipes[1].id, servings=3),
        )

    # Then
    assert exception_info.value.expected_servings == 4
    assert exception_info.value.requested_servings == 3
    with seeded_factory() as session:
        unchanged = session.scalars(select(PlannedMeal)).one()
        assert unchanged.servings == 4


def test_meal_plan_creation_rejects_caller_controlled_servings(
    seeded_factory: sessionmaker[Session],
) -> None:
    # Given
    week_start = date(2026, 7, 27)
    with seeded_factory() as session:
        household_id = session.scalars(select(Household.id)).one()
    contract = MealPlanContract(
        week_start=week_start,
        member_count=3,
        meals=_contract_meals(week_start, 3),
    )

    # When
    with pytest.raises(HouseholdServingsMismatchError) as exception_info:
        create_meal_plan(seeded_factory, household_id, contract)

    # Then
    assert exception_info.value.expected_servings == 4
    assert exception_info.value.requested_servings == 3
    with seeded_factory() as session:
        assert session.scalars(select(MealPlan)).all() == []


def test_meal_plan_models_persist_complete_week_contract(
    seeded_factory: sessionmaker[Session],
) -> None:
    # Given
    week_start = date(2026, 7, 27)
    with seeded_factory.begin() as session:
        household = session.scalars(select(Household)).one()
        recipes = session.scalars(select(Recipe).order_by(Recipe.name).limit(3)).all()
        plan = MealPlan(household=household, week_start=week_start)
        for offset in range(7):
            day = MealPlanDay(meal_plan=plan, plan_date=week_start + timedelta(days=offset))
            for index, slot in enumerate(MealSlot):
                day.meals.append(
                    PlannedMeal(
                        recipe=recipes[index],
                        slot=slot,
                        servings=4,
                        locked=slot == MealSlot.DINNER and offset == 4,
                    )
                )
        session.add(plan)

    # When
    with seeded_factory() as session:
        saved = session.scalars(select(MealPlan)).one()

        # Then
        assert saved.week_start == week_start
        assert len(saved.days) == 7
        assert sum(len(day.meals) for day in saved.days) == 21
        assert {meal.servings for day in saved.days for meal in day.meals} == {4}
