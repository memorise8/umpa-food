from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models._common import new_id, utc_now

if TYPE_CHECKING:
    from app.models.household import Household
    from app.models.ingredient import Ingredient
    from app.models.meal_plan import MealPlan


class ShoppingList(Base):
    __tablename__ = "shopping_lists"
    __table_args__ = (
        CheckConstraint(
            "total_estimated_price_krw >= 0",
            name="ck_shopping_lists_estimated_price",
        ),
        UniqueConstraint(
            "household_id",
            "idempotency_key",
            name="uq_shopping_lists_household_idempotency",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    household_id: Mapped[str] = mapped_column(ForeignKey("households.id"), index=True)
    meal_plan_id: Mapped[str] = mapped_column(ForeignKey("meal_plans.id"), index=True)
    idempotency_key: Mapped[str] = mapped_column(String(120))
    total_estimated_price_krw: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    household: Mapped["Household"] = relationship()
    meal_plan: Mapped["MealPlan"] = relationship()
    items: Mapped[list["ShoppingListItem"]] = relationship(
        back_populates="shopping_list",
        cascade="all, delete-orphan",
        order_by="ShoppingListItem.position",
    )


class ShoppingListItem(Base):
    __tablename__ = "shopping_list_items"
    __table_args__ = (
        CheckConstraint("required_quantity > 0", name="ck_shopping_items_required"),
        CheckConstraint("pantry_quantity_used >= 0", name="ck_shopping_items_pantry"),
        CheckConstraint("shortage_quantity > 0", name="ck_shopping_items_shortage"),
        CheckConstraint("package_size > 0", name="ck_shopping_items_package_size"),
        CheckConstraint("package_count > 0", name="ck_shopping_items_package_count"),
        CheckConstraint("purchase_quantity > 0", name="ck_shopping_items_purchase"),
        CheckConstraint(
            "estimated_price_krw >= 0",
            name="ck_shopping_items_estimated_price",
        ),
        UniqueConstraint(
            "shopping_list_id",
            "ingredient_id",
            name="uq_shopping_items_ingredient",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    shopping_list_id: Mapped[str] = mapped_column(
        ForeignKey("shopping_lists.id"),
        index=True,
    )
    ingredient_id: Mapped[str] = mapped_column(ForeignKey("ingredients.id"), index=True)
    ingredient_name: Mapped[str] = mapped_column(String(120))
    category: Mapped[str] = mapped_column(String(60))
    required_quantity: Mapped[float] = mapped_column(Float)
    required_unit: Mapped[str] = mapped_column(String(20))
    pantry_quantity_used: Mapped[float] = mapped_column(Float)
    shortage_quantity: Mapped[float] = mapped_column(Float)
    shortage_unit: Mapped[str] = mapped_column(String(20))
    package_size: Mapped[float] = mapped_column(Float)
    package_unit: Mapped[str] = mapped_column(String(20))
    package_count: Mapped[int] = mapped_column(Integer)
    purchase_quantity: Mapped[float] = mapped_column(Float)
    estimated_price_krw: Mapped[int] = mapped_column(Integer)
    price_source: Mapped[str] = mapped_column(String(30))
    checked: Mapped[bool] = mapped_column(Boolean, default=False)
    excluded_keywords: Mapped[list[str]] = mapped_column(JSON, default=list)
    position: Mapped[int] = mapped_column(Integer)
    shopping_list: Mapped[ShoppingList] = relationship(back_populates="items")
    ingredient: Mapped["Ingredient"] = relationship()
    purchases: Mapped[list["PurchaseRecord"]] = relationship(
        back_populates="shopping_list_item",
        cascade="all, delete-orphan",
    )


class PurchaseRecord(Base):
    __tablename__ = "purchase_records"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_purchase_records_quantity"),
        CheckConstraint("actual_price_krw >= 0", name="ck_purchase_records_price"),
        UniqueConstraint(
            "household_id",
            "idempotency_key",
            name="uq_purchase_records_household_idempotency",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    household_id: Mapped[str] = mapped_column(ForeignKey("households.id"), index=True)
    shopping_list_item_id: Mapped[str] = mapped_column(
        ForeignKey("shopping_list_items.id"),
        index=True,
    )
    ingredient_id: Mapped[str] = mapped_column(ForeignKey("ingredients.id"), index=True)
    quantity: Mapped[float] = mapped_column(Float)
    unit: Mapped[str] = mapped_column(String(20))
    actual_price_krw: Mapped[int] = mapped_column(Integer)
    idempotency_key: Mapped[str] = mapped_column(String(120))
    purchased_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    shopping_list_item: Mapped[ShoppingListItem] = relationship(back_populates="purchases")
    household: Mapped["Household"] = relationship()
    ingredient: Mapped["Ingredient"] = relationship()
