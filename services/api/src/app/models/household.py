from datetime import datetime

from sqlalchemy import JSON, Boolean, CheckConstraint, DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models._common import new_id, utc_now


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    email: Mapped[str] = mapped_column(String(320), unique=True)
    display_name: Mapped[str] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
    )
    owned_households: Mapped[list["Household"]] = relationship(
        back_populates="owner",
        cascade="all, delete-orphan",
    )


class Household(Base):
    __tablename__ = "households"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    name: Mapped[str] = mapped_column(String(100))
    owner_user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
    )
    owner: Mapped[User] = relationship(back_populates="owned_households")
    members: Mapped[list["HouseholdMember"]] = relationship(
        back_populates="household",
        cascade="all, delete-orphan",
    )
    restrictions: Mapped[list["DietaryRestriction"]] = relationship(
        back_populates="household",
        cascade="all, delete-orphan",
    )
    preference: Mapped["UserPreference | None"] = relationship(
        back_populates="household",
        cascade="all, delete-orphan",
        uselist=False,
    )


class HouseholdMember(Base):
    __tablename__ = "household_members"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    household_id: Mapped[str] = mapped_column(ForeignKey("households.id"), index=True)
    user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    name: Mapped[str] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    household: Mapped[Household] = relationship(back_populates="members")
    user: Mapped[User | None] = relationship()
    restrictions: Mapped[list["DietaryRestriction"]] = relationship(
        back_populates="member",
    )


class DietaryRestriction(Base):
    __tablename__ = "dietary_restrictions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    household_id: Mapped[str] = mapped_column(ForeignKey("households.id"), index=True)
    member_id: Mapped[str | None] = mapped_column(
        ForeignKey("household_members.id"),
        nullable=True,
    )
    restriction_type: Mapped[str] = mapped_column(String(40))
    value: Mapped[str] = mapped_column(String(120))
    severity: Mapped[str] = mapped_column(String(20), default="avoid")
    household: Mapped[Household] = relationship(back_populates="restrictions")
    member: Mapped[HouseholdMember | None] = relationship(back_populates="restrictions")


class UserPreference(Base):
    __tablename__ = "user_preferences"
    __table_args__ = (
        CheckConstraint("member_count > 0", name="ck_user_preferences_member_count"),
        CheckConstraint(
            "monthly_budget_krw >= 0",
            name="ck_user_preferences_monthly_budget",
        ),
        CheckConstraint("planning_weeks > 0", name="ck_user_preferences_planning_weeks"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    household_id: Mapped[str] = mapped_column(
        ForeignKey("households.id"),
        unique=True,
        index=True,
    )
    member_count: Mapped[int]
    monthly_budget_krw: Mapped[int]
    planning_weeks: Mapped[int] = mapped_column(default=1)
    breakfast_simple: Mapped[bool] = mapped_column(Boolean, default=True)
    weekday_max_cooking_minutes: Mapped[int]
    weekend_max_cooking_minutes: Mapped[int]
    allergies: Mapped[list[str]] = mapped_column(JSON, default=list)
    disliked_ingredients: Mapped[list[str]] = mapped_column(JSON, default=list)
    preferred_cuisines: Mapped[list[str]] = mapped_column(JSON, default=list)
    household: Mapped[Household] = relationship(back_populates="preference")
