# Architecture / 아키텍처

```text
Expo Router Web / Android
  └─ apps/mobile (Korean UI, Ky HTTP client, Zod response parsing)
       └─ packages/shared (request/response Zod contracts)
            └─ FastAPI /api routes
                 ├─ services: pantry, planning, pricing, shopping
                 └─ SQLAlchemy 2 + Alembic
                      └─ local SQLite by default
```

`apps/mobile/src/api.ts` is the only mobile HTTP boundary. It reads the public
`EXPO_PUBLIC_API_BASE_URL` at build/start time, uses a five-second timeout, and
validates decoded JSON with `packages/shared/src/api-contract.ts`. The browser
and Android app therefore share contracts but do not contain database or solver
logic.

The API builds a session factory from the `API_DATABASE_URL`, installs a stable
`{ "error": { "code", "message", "details" } }` error envelope, and mounts
all product routes under `/api`. `/health` is intentionally outside that prefix.
The data router mounts household/catalog/recipe routes plus pantry, planner, and
shopping routers. This is a one-demo-household local API, not an authenticated
multi-tenant service.

Planning is local and deterministic. A Monday-start request supports one or four
weeks; candidate eligibility applies dietary and disliked-ingredient exclusions
plus weekday/weekend cooking limits. CP-SAT is attempted with fixed solver
settings; an unavailable or infeasible solver selects a deterministic bounded
greedy path. Locked meals are input constraints, not post-hoc UI decorations.
Each weekly slice has the configured weekly budget constraint; a four-week
response’s remaining-budget value covers its entire period. Shopping aggregates
plan requirements, consumes available pantry amounts, rounds to packages,
records estimate provenance, and uses idempotency keys for list and purchase
writes. A read-only price-history route returns actual purchase history and
computed pantry expiry signals; it does not obtain live retailer prices.

See [data model](data-model.md) for stored relationships and
[AI boundaries](ai-boundaries.md) for what the architecture intentionally does
not delegate to a model.
