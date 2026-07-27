# 개발 현황 / Current implementation status

기준일: 2026-07-27. 이 문서는 현재 소스와 검증 명령을 기준으로 한다. “구현”은
로컬 데모 경로가 소스에 존재한다는 뜻이며, production deployment 또는 Android
기기 인증을 뜻하지 않는다.

| Area | Current local behavior |
| --- | --- |
| API | FastAPI health endpoint plus household, ingredient, recipe, pantry, 1/4-week meal-plan, shopping-list, purchase, and price-history routes under `/api` (except `/health` and `/units/convert`). |
| Storage | Alembic revisions `0001`–`0004`; default SQLite database at `./data/umpa-food.db` when run from the repository root. |
| Demo | An idempotent seed creates a demo household, catalog, recipes, and price observations. |
| Planning | Deterministic CP-SAT planning with a deterministic greedy fallback; it applies the persisted preferences, preserves locked meals, and supports a Monday-start 1- or 4-week period. |
| Web | Expo Web loads the demo household, pantry and generation screens after **데모 시작하기**. A generated 1- or 4-week plan can be navigated, adjusted/locked, and used to make a shopping list. |
| Android | The same Expo route is intended to load on Android with a reachable API URL. Device/emulator installation and visual acceptance are not asserted by this document. |
| Extension | `apps/coupang-extension` is a package placeholder; no browser-extension behavior exists. |

The visible local flow is: start the seeded API → open the Expo app → **데모
시작하기** → pantry CRUD → **식단 조건** → select 1주 or 4주 and confirm
generation → optionally navigate/adjust/lock meals → generate a shopping list
→ mark items or record a purchase. The shopping view also requests a read-only
price-history snapshot with recent actual purchases and expired/expiring pantry
signals.
Detailed operational commands are in [local development](local-development.md).

Not implemented: authentication, authorization/RLS, a supported PostgreSQL or
Supabase runtime, external price ingestion, AI requests, retailer automation,
hosted deployment, and a Play Store release. These limits are intentional
boundaries, not deferred functionality that a local command enables.
