# Umpa Food / 엄마 푸드

가족의 팬트리, 1주/4주 식단, 장보기와 구매 기록을 로컬에서 체험하는 한국어 우선
데모입니다. It is a local-development workspace, not a hosted service or a
shopping automation product.

## Quick start / 빠른 시작

Prerequisites: Node `20.20.2`, Corepack `0.34.6`, pnpm `10.14.0`, `uv`, and
Python `3.12` (uv may provision that interpreter). From the repository root:

```sh
corepack enable
pnpm install --frozen-lockfile
make install
make seed
make dev
```

In another terminal, open the Web app:

```sh
EXPO_PUBLIC_API_BASE_URL=http://127.0.0.1:8000 pnpm --filter @umpa-food/mobile start:web
```

Open the shown Expo Web URL, select **데모 시작하기**, add or edit pantry items,
then select **식단 조건** to generate one or four weeks and create a shopping
list. The API must remain running; the app deliberately shows a retryable error
when it cannot reach it.

`make install` installs the pinned pnpm workspace, creates the repository-root
`.venv` with Python 3.12, and syncs the locked API dependencies. The root API
targets use `.venv/bin/python`, not the system Python. `make seed` is idempotent
and runs migrations before inserting demo data.

## Commands

```sh
make install         # pinned pnpm install + root Python 3.12 environment
make seed            # migrate + idempotently seed the demo household/catalog
make dev             # start the API (API_PORT overrides 8000 when needed)
make test            # API tests
make lint            # Ruff lint and formatting check
make typecheck       # API mypy
pnpm --filter @umpa-food/shared typecheck
pnpm --filter @umpa-food/shared test
pnpm --filter @umpa-food/mobile typecheck
pnpm --filter @umpa-food/mobile test
```

For the complete local, Web, Android, environment, and Docker-adapter notes,
read [Local development](docs/local-development.md). The implementation map and
extension boundaries are in [Architecture](docs/architecture.md),
[data model](docs/data-model.md), [AI boundaries](docs/ai-boundaries.md), and
[Coupang safety](docs/coupang-extension.md).

## Deliberate limits

- The app uses one seeded demo household; authentication, multi-tenant access
  control, hosted PostgreSQL/Supabase, and RLS policies are not implemented.
- Pricing is a deterministic local estimate, not a live retailer quote.
- The server has an optional, schema-validated intent adapter, but no client
  bundle contains provider configuration. Leaving `OPENAI_BASE_URL` blank
  keeps the adapter deterministic; no key is required for seed, test, API, or
  demo use.
- The Coupang extension package is a placeholder only. There is no extension
  manifest, page scraping, cart action, checkout, payment, or order automation.
- Docker Compose is an optional local adapter, not a production deployment.
