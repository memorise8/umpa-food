# Data model / 데이터 모델

All identifiers are UUID-shaped strings. Alembic revisions `0001` through
`0004` define the current schema. The default store is SQLite; timestamps are
handled as UTC-aware values at API boundaries.

| Domain | Tables and relationships |
| --- | --- |
| Household | `users` owns `households`; a household has `household_members`, `dietary_restrictions`, and one `user_preferences` row. Preferences carry household size, budget, meal settings, allergies, dislikes, and cuisines. |
| Catalog | `ingredients` has aliases, storage/package metadata, allergy tags, and `ingredient_prices`. `recipes` has ordered `recipe_ingredients`, cost/nutrition estimate flags, tags, allergens, and instructions. |
| Pantry | `pantry_items` belongs to a household and ingredient. It stores entered and normalized quantities, storage location, optional dates, and opened state. |
| Meal plan | `meal_plans` is unique per `(household_id, week_start)`, with either seven or 28 `meal_plan_days`; each day has at most one `planned_meals` record per breakfast/lunch/dinner slot. |
| Shopping and purchase | `shopping_lists` is idempotent per household key and contains aggregated `shopping_list_items`. `purchase_records` reference an item/ingredient and are idempotent per household key. |

The data model has household foreign keys on mutable domain records, which is a
useful future authorization seam. It is not an RLS implementation: current
route ownership is limited to the seeded demo household, there is no identity
claim, and SQLite does not enforce Supabase/PostgreSQL policies.

## Pricing and accounting rules

Price estimation is deterministic and local. Unit conversion keeps compatible
mass/volume measures, uses explicit piece mass or density only when present, and
rejects unsupported/incompatible conversions instead of guessing. Price lookup
prefers the household median from the preceding 90 days (inclusive), then the
whole-demo median from that same 90-day window, then seed defaults; KRW is
rounded with `ROUND_HALF_UP`.

A shopping list is a snapshot: it records required quantity, pantry use,
shortage, package rounding, price source, and estimated price. Creating it with
the same household idempotency key returns the same list rather than applying a
second pantry deduction. Recording a purchase writes a household price
observation and is also idempotent. `GET /api/price-history?as_of=<aware ISO>`
is a computed read model over these records and pantry expiry dates: it exposes
Korean ingredient names, actual purchase values, and `expired` or
`expiring_soon` signals. None of these figures is a live retailer price or a
financial transaction.

## PostgreSQL / Supabase seam

The schema’s household keys, migrations, and request boundaries make a future
PostgreSQL/Supabase adapter feasible, but it is not supported today. The current
runtime ships no PostgreSQL driver, uses SQLite-oriented engine options, has no
authentication subject, and defines no RLS policy. A future implementation must
add a tested Postgres engine path, authenticated household resolution, RLS
policies on every household-scoped table, migration rehearsal, and a real
authorization test suite before calling that path available.
