from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003_meal_plan_contract"
down_revision: str | None = "0002_pantry_items"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "meal_plans",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("household_id", sa.String(length=36), nullable=False),
        sa.Column("week_start", sa.Date(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["household_id"], ["households.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "household_id",
            "week_start",
            name="uq_meal_plans_household_week",
        ),
    )
    op.create_index("ix_meal_plans_household_id", "meal_plans", ["household_id"])
    op.create_table(
        "meal_plan_days",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("meal_plan_id", sa.String(length=36), nullable=False),
        sa.Column("plan_date", sa.Date(), nullable=False),
        sa.ForeignKeyConstraint(["meal_plan_id"], ["meal_plans.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "meal_plan_id",
            "plan_date",
            name="uq_meal_plan_days_plan_date",
        ),
    )
    op.create_index("ix_meal_plan_days_meal_plan_id", "meal_plan_days", ["meal_plan_id"])
    op.create_table(
        "planned_meals",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("meal_plan_day_id", sa.String(length=36), nullable=False),
        sa.Column("recipe_id", sa.String(length=36), nullable=False),
        sa.Column("slot", sa.String(length=20), nullable=False),
        sa.Column("servings", sa.Integer(), nullable=False),
        sa.Column("locked", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.CheckConstraint(
            "slot IN ('breakfast', 'lunch', 'dinner')",
            name="ck_planned_meals_slot",
        ),
        sa.CheckConstraint("servings > 0", name="ck_planned_meals_servings"),
        sa.ForeignKeyConstraint(["meal_plan_day_id"], ["meal_plan_days.id"]),
        sa.ForeignKeyConstraint(["recipe_id"], ["recipes.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "meal_plan_day_id",
            "slot",
            name="uq_planned_meals_day_slot",
        ),
    )
    op.create_index(
        "ix_planned_meals_meal_plan_day_id",
        "planned_meals",
        ["meal_plan_day_id"],
    )
    op.create_index("ix_planned_meals_recipe_id", "planned_meals", ["recipe_id"])


def downgrade() -> None:
    op.drop_index("ix_planned_meals_recipe_id", table_name="planned_meals")
    op.drop_index("ix_planned_meals_meal_plan_day_id", table_name="planned_meals")
    op.drop_table("planned_meals")
    op.drop_index("ix_meal_plan_days_meal_plan_id", table_name="meal_plan_days")
    op.drop_table("meal_plan_days")
    op.drop_index("ix_meal_plans_household_id", table_name="meal_plans")
    op.drop_table("meal_plans")
