from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001_api_foundation"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("display_name", sa.String(length=100), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
    )
    op.create_table(
        "households",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("owner_user_id", sa.String(length=36), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["owner_user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_households_owner_user_id", "households", ["owner_user_id"])
    op.create_table(
        "household_members",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("household_id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=True),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["household_id"], ["households.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_household_members_household_id",
        "household_members",
        ["household_id"],
    )
    op.create_table(
        "dietary_restrictions",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("household_id", sa.String(length=36), nullable=False),
        sa.Column("member_id", sa.String(length=36), nullable=True),
        sa.Column("restriction_type", sa.String(length=40), nullable=False),
        sa.Column("value", sa.String(length=120), nullable=False),
        sa.Column(
            "severity",
            sa.String(length=20),
            server_default=sa.text("'avoid'"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["household_id"], ["households.id"]),
        sa.ForeignKeyConstraint(["member_id"], ["household_members.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_dietary_restrictions_household_id",
        "dietary_restrictions",
        ["household_id"],
    )
    op.create_table(
        "user_preferences",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("household_id", sa.String(length=36), nullable=False),
        sa.Column("member_count", sa.Integer(), nullable=False),
        sa.Column("monthly_budget_krw", sa.Integer(), nullable=False),
        sa.Column(
            "planning_weeks",
            sa.Integer(),
            server_default=sa.text("1"),
            nullable=False,
        ),
        sa.Column(
            "breakfast_simple",
            sa.Boolean(),
            server_default=sa.text("1"),
            nullable=False,
        ),
        sa.Column("weekday_max_cooking_minutes", sa.Integer(), nullable=False),
        sa.Column("weekend_max_cooking_minutes", sa.Integer(), nullable=False),
        sa.Column("allergies", sa.JSON(), nullable=False),
        sa.Column("disliked_ingredients", sa.JSON(), nullable=False),
        sa.Column("preferred_cuisines", sa.JSON(), nullable=False),
        sa.CheckConstraint("member_count > 0", name="ck_user_preferences_member_count"),
        sa.CheckConstraint(
            "monthly_budget_krw >= 0",
            name="ck_user_preferences_monthly_budget",
        ),
        sa.CheckConstraint(
            "planning_weeks > 0",
            name="ck_user_preferences_planning_weeks",
        ),
        sa.ForeignKeyConstraint(["household_id"], ["households.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_user_preferences_household_id",
        "user_preferences",
        ["household_id"],
        unique=True,
    )
    op.create_table(
        "ingredients",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("canonical_name", sa.String(length=120), nullable=False),
        sa.Column("display_name_ko", sa.String(length=120), nullable=False),
        sa.Column("category", sa.String(length=60), nullable=False),
        sa.Column("default_unit", sa.String(length=20), nullable=False),
        sa.Column("grams_per_piece", sa.Float(), nullable=True),
        sa.Column("shelf_life_days", sa.Integer(), nullable=True),
        sa.Column("storage_type", sa.String(length=30), nullable=False),
        sa.Column("default_package_size", sa.Float(), nullable=True),
        sa.Column("default_package_unit", sa.String(length=20), nullable=True),
        sa.Column(
            "default_price_krw",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column("aliases", sa.JSON(), nullable=False),
        sa.Column("allergen_tags", sa.JSON(), nullable=False),
        sa.CheckConstraint(
            "default_price_krw >= 0",
            name="ck_ingredients_default_price",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_ingredients_canonical_name",
        "ingredients",
        ["canonical_name"],
        unique=True,
    )
    op.create_table(
        "ingredient_prices",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("ingredient_id", sa.String(length=36), nullable=False),
        sa.Column("household_id", sa.String(length=36), nullable=True),
        sa.Column("price_krw", sa.Integer(), nullable=False),
        sa.Column("package_size", sa.Float(), nullable=False),
        sa.Column("package_unit", sa.String(length=20), nullable=False),
        sa.Column("source", sa.String(length=30), nullable=False),
        sa.Column(
            "observed_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.CheckConstraint("package_size > 0", name="ck_ingredient_prices_package_size"),
        sa.CheckConstraint("price_krw >= 0", name="ck_ingredient_prices_price"),
        sa.ForeignKeyConstraint(["household_id"], ["households.id"]),
        sa.ForeignKeyConstraint(["ingredient_id"], ["ingredients.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_ingredient_prices_household_id",
        "ingredient_prices",
        ["household_id"],
    )
    op.create_index(
        "ix_ingredient_prices_ingredient_id",
        "ingredient_prices",
        ["ingredient_id"],
    )
    op.create_table(
        "recipes",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("meal_types", sa.JSON(), nullable=False),
        sa.Column("servings", sa.Integer(), nullable=False),
        sa.Column("cooking_minutes", sa.Integer(), nullable=False),
        sa.Column("difficulty", sa.String(length=30), nullable=False),
        sa.Column("cuisine", sa.String(length=60), nullable=False),
        sa.Column("instructions", sa.JSON(), nullable=False),
        sa.Column("nutrition_per_serving", sa.JSON(), nullable=False),
        sa.Column(
            "nutrition_is_estimate",
            sa.Boolean(),
            server_default=sa.text("1"),
            nullable=False,
        ),
        sa.Column("estimated_cost_krw", sa.Integer(), nullable=False),
        sa.Column(
            "cost_is_estimate",
            sa.Boolean(),
            server_default=sa.text("1"),
            nullable=False,
        ),
        sa.Column("tags", sa.JSON(), nullable=False),
        sa.Column("allergens", sa.JSON(), nullable=False),
        sa.CheckConstraint("cooking_minutes >= 0", name="ck_recipes_cooking_minutes"),
        sa.CheckConstraint("estimated_cost_krw >= 0", name="ck_recipes_estimated_cost"),
        sa.CheckConstraint("servings > 0", name="ck_recipes_servings"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_recipes_name", "recipes", ["name"], unique=True)
    op.create_table(
        "recipe_ingredients",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("recipe_id", sa.String(length=36), nullable=False),
        sa.Column("ingredient_id", sa.String(length=36), nullable=False),
        sa.Column("quantity", sa.Float(), nullable=False),
        sa.Column("unit", sa.String(length=20), nullable=False),
        sa.Column(
            "position",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column("note", sa.String(length=200), nullable=True),
        sa.CheckConstraint("quantity > 0", name="ck_recipe_ingredients_quantity"),
        sa.ForeignKeyConstraint(["ingredient_id"], ["ingredients.id"]),
        sa.ForeignKeyConstraint(["recipe_id"], ["recipes.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_recipe_ingredients_ingredient_id",
        "recipe_ingredients",
        ["ingredient_id"],
    )
    op.create_index(
        "ix_recipe_ingredients_recipe_id",
        "recipe_ingredients",
        ["recipe_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_recipe_ingredients_recipe_id", table_name="recipe_ingredients")
    op.drop_index("ix_recipe_ingredients_ingredient_id", table_name="recipe_ingredients")
    op.drop_table("recipe_ingredients")
    op.drop_index("ix_recipes_name", table_name="recipes")
    op.drop_table("recipes")
    op.drop_index("ix_ingredient_prices_ingredient_id", table_name="ingredient_prices")
    op.drop_index("ix_ingredient_prices_household_id", table_name="ingredient_prices")
    op.drop_table("ingredient_prices")
    op.drop_index("ix_ingredients_canonical_name", table_name="ingredients")
    op.drop_table("ingredients")
    op.drop_index("ix_user_preferences_household_id", table_name="user_preferences")
    op.drop_table("user_preferences")
    op.drop_index(
        "ix_dietary_restrictions_household_id",
        table_name="dietary_restrictions",
    )
    op.drop_table("dietary_restrictions")
    op.drop_index("ix_household_members_household_id", table_name="household_members")
    op.drop_table("household_members")
    op.drop_index("ix_households_owner_user_id", table_name="households")
    op.drop_table("households")
    op.drop_table("users")
