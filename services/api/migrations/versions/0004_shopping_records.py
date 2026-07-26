from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004_shopping_records"
down_revision: str | None = "0003_meal_plan_contract"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "shopping_lists",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("household_id", sa.String(length=36), nullable=False),
        sa.Column("meal_plan_id", sa.String(length=36), nullable=False),
        sa.Column("idempotency_key", sa.String(length=120), nullable=False),
        sa.Column("total_estimated_price_krw", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "total_estimated_price_krw >= 0",
            name="ck_shopping_lists_estimated_price",
        ),
        sa.ForeignKeyConstraint(["household_id"], ["households.id"]),
        sa.ForeignKeyConstraint(["meal_plan_id"], ["meal_plans.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "household_id",
            "idempotency_key",
            name="uq_shopping_lists_household_idempotency",
        ),
    )
    op.create_index("ix_shopping_lists_household_id", "shopping_lists", ["household_id"])
    op.create_index("ix_shopping_lists_meal_plan_id", "shopping_lists", ["meal_plan_id"])
    op.create_table(
        "shopping_list_items",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("shopping_list_id", sa.String(length=36), nullable=False),
        sa.Column("ingredient_id", sa.String(length=36), nullable=False),
        sa.Column("ingredient_name", sa.String(length=120), nullable=False),
        sa.Column("category", sa.String(length=60), nullable=False),
        sa.Column("required_quantity", sa.Float(), nullable=False),
        sa.Column("required_unit", sa.String(length=20), nullable=False),
        sa.Column("pantry_quantity_used", sa.Float(), nullable=False),
        sa.Column("shortage_quantity", sa.Float(), nullable=False),
        sa.Column("shortage_unit", sa.String(length=20), nullable=False),
        sa.Column("package_size", sa.Float(), nullable=False),
        sa.Column("package_unit", sa.String(length=20), nullable=False),
        sa.Column("package_count", sa.Integer(), nullable=False),
        sa.Column("purchase_quantity", sa.Float(), nullable=False),
        sa.Column("estimated_price_krw", sa.Integer(), nullable=False),
        sa.Column("price_source", sa.String(length=30), nullable=False),
        sa.Column("checked", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("excluded_keywords", sa.JSON(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.CheckConstraint("required_quantity > 0", name="ck_shopping_items_required"),
        sa.CheckConstraint("pantry_quantity_used >= 0", name="ck_shopping_items_pantry"),
        sa.CheckConstraint("shortage_quantity > 0", name="ck_shopping_items_shortage"),
        sa.CheckConstraint("package_size > 0", name="ck_shopping_items_package_size"),
        sa.CheckConstraint("package_count > 0", name="ck_shopping_items_package_count"),
        sa.CheckConstraint("purchase_quantity > 0", name="ck_shopping_items_purchase"),
        sa.CheckConstraint(
            "estimated_price_krw >= 0",
            name="ck_shopping_items_estimated_price",
        ),
        sa.ForeignKeyConstraint(["ingredient_id"], ["ingredients.id"]),
        sa.ForeignKeyConstraint(["shopping_list_id"], ["shopping_lists.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "shopping_list_id",
            "ingredient_id",
            name="uq_shopping_items_ingredient",
        ),
    )
    op.create_index(
        "ix_shopping_list_items_ingredient_id",
        "shopping_list_items",
        ["ingredient_id"],
    )
    op.create_index(
        "ix_shopping_list_items_shopping_list_id",
        "shopping_list_items",
        ["shopping_list_id"],
    )
    _create_purchase_records()


def _create_purchase_records() -> None:
    op.create_table(
        "purchase_records",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("household_id", sa.String(length=36), nullable=False),
        sa.Column("shopping_list_item_id", sa.String(length=36), nullable=False),
        sa.Column("ingredient_id", sa.String(length=36), nullable=False),
        sa.Column("quantity", sa.Float(), nullable=False),
        sa.Column("unit", sa.String(length=20), nullable=False),
        sa.Column("actual_price_krw", sa.Integer(), nullable=False),
        sa.Column("idempotency_key", sa.String(length=120), nullable=False),
        sa.Column(
            "purchased_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.CheckConstraint("quantity > 0", name="ck_purchase_records_quantity"),
        sa.CheckConstraint("actual_price_krw >= 0", name="ck_purchase_records_price"),
        sa.ForeignKeyConstraint(["household_id"], ["households.id"]),
        sa.ForeignKeyConstraint(["ingredient_id"], ["ingredients.id"]),
        sa.ForeignKeyConstraint(["shopping_list_item_id"], ["shopping_list_items.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "household_id",
            "idempotency_key",
            name="uq_purchase_records_household_idempotency",
        ),
    )
    op.create_index("ix_purchase_records_household_id", "purchase_records", ["household_id"])
    op.create_index("ix_purchase_records_ingredient_id", "purchase_records", ["ingredient_id"])
    op.create_index(
        "ix_purchase_records_shopping_list_item_id",
        "purchase_records",
        ["shopping_list_item_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_purchase_records_shopping_list_item_id", table_name="purchase_records")
    op.drop_index("ix_purchase_records_ingredient_id", table_name="purchase_records")
    op.drop_index("ix_purchase_records_household_id", table_name="purchase_records")
    op.drop_table("purchase_records")
    op.drop_index("ix_shopping_list_items_shopping_list_id", table_name="shopping_list_items")
    op.drop_index("ix_shopping_list_items_ingredient_id", table_name="shopping_list_items")
    op.drop_table("shopping_list_items")
    op.drop_index("ix_shopping_lists_meal_plan_id", table_name="shopping_lists")
    op.drop_index("ix_shopping_lists_household_id", table_name="shopping_lists")
    op.drop_table("shopping_lists")
