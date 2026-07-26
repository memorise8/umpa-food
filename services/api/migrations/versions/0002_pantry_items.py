from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002_pantry_items"
down_revision: str | None = "0001_api_foundation"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "pantry_items",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("household_id", sa.String(length=36), nullable=False),
        sa.Column("ingredient_id", sa.String(length=36), nullable=False),
        sa.Column("quantity", sa.Float(), nullable=False),
        sa.Column("unit", sa.String(length=20), nullable=False),
        sa.Column("normalized_quantity", sa.Float(), nullable=False),
        sa.Column("normalized_unit", sa.String(length=20), nullable=False),
        sa.Column("storage_location", sa.String(length=30), nullable=False),
        sa.Column("purchased_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "opened",
            sa.Boolean(),
            server_default=sa.false(),
            nullable=False,
        ),
        sa.CheckConstraint("quantity > 0", name="ck_pantry_items_quantity"),
        sa.CheckConstraint(
            "normalized_quantity > 0",
            name="ck_pantry_items_normalized_quantity",
        ),
        sa.CheckConstraint(
            "storage_location IN ('refrigerator', 'freezer', 'room')",
            name="ck_pantry_items_storage_location",
        ),
        sa.ForeignKeyConstraint(["household_id"], ["households.id"]),
        sa.ForeignKeyConstraint(["ingredient_id"], ["ingredients.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_pantry_items_household_id",
        "pantry_items",
        ["household_id"],
    )
    op.create_index(
        "ix_pantry_items_ingredient_id",
        "pantry_items",
        ["ingredient_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_pantry_items_ingredient_id", table_name="pantry_items")
    op.drop_index("ix_pantry_items_household_id", table_name="pantry_items")
    op.drop_table("pantry_items")
