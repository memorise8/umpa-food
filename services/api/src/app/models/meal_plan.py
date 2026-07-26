from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models._common import new_id, utc_now

if TYPE_CHECKING:
    from app.models.household import Household
    from app.models.recipe import Recipe


class MealPlan(Base):
    __tablename__ = "meal_plans"
    __table_args__ = (
        UniqueConstraint("household_id", "week_start", name="uq_meal_plans_household_week"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    household_id: Mapped[str] = mapped_column(ForeignKey("households.id"), index=True)
    week_start: Mapped[date] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    household: Mapped["Household"] = relationship()
    days: Mapped[list["MealPlanDay"]] = relationship(
        back_populates="meal_plan",
        cascade="all, delete-orphan",
        order_by="MealPlanDay.plan_date",
    )


class MealPlanDay(Base):
    __tablename__ = "meal_plan_days"
    __table_args__ = (
        UniqueConstraint("meal_plan_id", "plan_date", name="uq_meal_plan_days_plan_date"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    meal_plan_id: Mapped[str] = mapped_column(ForeignKey("meal_plans.id"), index=True)
    plan_date: Mapped[date] = mapped_column(Date)
    meal_plan: Mapped[MealPlan] = relationship(back_populates="days")
    meals: Mapped[list["PlannedMeal"]] = relationship(
        back_populates="day",
        cascade="all, delete-orphan",
        order_by="PlannedMeal.slot",
    )


class PlannedMeal(Base):
    __tablename__ = "planned_meals"
    __table_args__ = (
        CheckConstraint(
            "slot IN ('breakfast', 'lunch', 'dinner')",
            name="ck_planned_meals_slot",
        ),
        CheckConstraint("servings > 0", name="ck_planned_meals_servings"),
        UniqueConstraint("meal_plan_day_id", "slot", name="uq_planned_meals_day_slot"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    meal_plan_day_id: Mapped[str] = mapped_column(ForeignKey("meal_plan_days.id"), index=True)
    recipe_id: Mapped[str] = mapped_column(ForeignKey("recipes.id"), index=True)
    slot: Mapped[str] = mapped_column(String(20))
    servings: Mapped[int]
    locked: Mapped[bool] = mapped_column(Boolean, default=False)
    day: Mapped[MealPlanDay] = relationship(back_populates="meals")
    recipe: Mapped["Recipe"] = relationship()
