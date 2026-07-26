from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, DateTime, Float, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models._common import new_id

if TYPE_CHECKING:
    from app.models.household import Household
    from app.models.ingredient import Ingredient


class PantryItem(Base):
    __tablename__ = "pantry_items"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_pantry_items_quantity"),
        CheckConstraint(
            "normalized_quantity > 0",
            name="ck_pantry_items_normalized_quantity",
        ),
        CheckConstraint(
            "storage_location IN ('refrigerator', 'freezer', 'room')",
            name="ck_pantry_items_storage_location",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    household_id: Mapped[str] = mapped_column(ForeignKey("households.id"), index=True)
    ingredient_id: Mapped[str] = mapped_column(ForeignKey("ingredients.id"), index=True)
    quantity: Mapped[float] = mapped_column(Float)
    unit: Mapped[str] = mapped_column(String(20))
    normalized_quantity: Mapped[float] = mapped_column(Float)
    normalized_unit: Mapped[str] = mapped_column(String(20))
    storage_location: Mapped[str] = mapped_column(String(30))
    purchased_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    opened: Mapped[bool] = mapped_column(Boolean, default=False)
    household: Mapped["Household"] = relationship()
    ingredient: Mapped["Ingredient"] = relationship()
