from typing import TYPE_CHECKING, NotRequired, TypedDict

from sqlalchemy import JSON, Boolean, CheckConstraint, Float, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models._common import new_id

if TYPE_CHECKING:
    from app.models.ingredient import Ingredient


class NutritionPerServing(TypedDict):
    calories_kcal: float
    protein_g: float
    carbs_g: float
    fat_g: float
    sodium_mg: NotRequired[float]


class Recipe(Base):
    __tablename__ = "recipes"
    __table_args__ = (
        CheckConstraint("servings > 0", name="ck_recipes_servings"),
        CheckConstraint("cooking_minutes >= 0", name="ck_recipes_cooking_minutes"),
        CheckConstraint("estimated_cost_krw >= 0", name="ck_recipes_estimated_cost"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    name: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    meal_types: Mapped[list[str]] = mapped_column(JSON, default=list)
    servings: Mapped[int]
    cooking_minutes: Mapped[int]
    difficulty: Mapped[str] = mapped_column(String(30))
    cuisine: Mapped[str] = mapped_column(String(60))
    instructions: Mapped[list[str]] = mapped_column(JSON, default=list)
    nutrition_per_serving: Mapped[NutritionPerServing] = mapped_column(JSON)
    nutrition_is_estimate: Mapped[bool] = mapped_column(Boolean, default=True)
    estimated_cost_krw: Mapped[int]
    cost_is_estimate: Mapped[bool] = mapped_column(Boolean, default=True)
    tags: Mapped[list[str]] = mapped_column(JSON, default=list)
    allergens: Mapped[list[str]] = mapped_column(JSON, default=list)
    ingredients: Mapped[list["RecipeIngredient"]] = relationship(
        back_populates="recipe",
        cascade="all, delete-orphan",
        order_by="RecipeIngredient.position",
    )


class RecipeIngredient(Base):
    __tablename__ = "recipe_ingredients"
    __table_args__ = (CheckConstraint("quantity > 0", name="ck_recipe_ingredients_quantity"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    recipe_id: Mapped[str] = mapped_column(ForeignKey("recipes.id"), index=True)
    ingredient_id: Mapped[str] = mapped_column(ForeignKey("ingredients.id"), index=True)
    quantity: Mapped[float] = mapped_column(Float)
    unit: Mapped[str] = mapped_column(String(20))
    position: Mapped[int] = mapped_column(default=0)
    note: Mapped[str | None] = mapped_column(String(200), nullable=True)
    recipe: Mapped[Recipe] = relationship(back_populates="ingredients")
    ingredient: Mapped["Ingredient"] = relationship(back_populates="recipe_ingredients")
