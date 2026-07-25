from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import JSON, CheckConstraint, DateTime, Float, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models._common import new_id, utc_now

if TYPE_CHECKING:
    from app.models.household import Household
    from app.models.recipe import RecipeIngredient


class Ingredient(Base):
    __tablename__ = "ingredients"
    __table_args__ = (
        CheckConstraint(
            "default_price_krw >= 0",
            name="ck_ingredients_default_price",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    canonical_name: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    display_name_ko: Mapped[str] = mapped_column(String(120))
    category: Mapped[str] = mapped_column(String(60))
    default_unit: Mapped[str] = mapped_column(String(20))
    grams_per_piece: Mapped[float | None] = mapped_column(Float, nullable=True)
    shelf_life_days: Mapped[int | None] = mapped_column(nullable=True)
    storage_type: Mapped[str] = mapped_column(String(30))
    default_package_size: Mapped[float | None] = mapped_column(Float, nullable=True)
    default_package_unit: Mapped[str | None] = mapped_column(String(20), nullable=True)
    default_price_krw: Mapped[int] = mapped_column(default=0)
    aliases: Mapped[list[str]] = mapped_column(JSON, default=list)
    allergen_tags: Mapped[list[str]] = mapped_column(JSON, default=list)
    prices: Mapped[list["IngredientPrice"]] = relationship(
        back_populates="ingredient",
        cascade="all, delete-orphan",
    )
    recipe_ingredients: Mapped[list["RecipeIngredient"]] = relationship(
        back_populates="ingredient",
    )


class IngredientPrice(Base):
    __tablename__ = "ingredient_prices"
    __table_args__ = (
        CheckConstraint("price_krw >= 0", name="ck_ingredient_prices_price"),
        CheckConstraint("package_size > 0", name="ck_ingredient_prices_package_size"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    ingredient_id: Mapped[str] = mapped_column(ForeignKey("ingredients.id"), index=True)
    household_id: Mapped[str | None] = mapped_column(
        ForeignKey("households.id"),
        nullable=True,
        index=True,
    )
    price_krw: Mapped[int]
    package_size: Mapped[float] = mapped_column(Float)
    package_unit: Mapped[str] = mapped_column(String(20))
    source: Mapped[str] = mapped_column(String(30))
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    ingredient: Mapped[Ingredient] = relationship(back_populates="prices")
    household: Mapped["Household | None"] = relationship()
