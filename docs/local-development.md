# Local development / 로컬 개발

## Prerequisites

Run all commands from the repository root. The pinned JavaScript toolchain is
Node `20.20.2`, Corepack `0.34.6`, and pnpm `10.14.0`. The API requires Python
3.12; `uv` creates the repository-local `.venv`, so no system Python or global
package installation is needed.

```sh
corepack enable
pnpm install --frozen-lockfile
make install
make api-python
```

`make install` runs `pnpm install --frozen-lockfile`, then `uv venv .venv
--python 3.12`, and syncs `services/api/uv.lock` into that exact environment. It
is safe to rerun. If the lock file changes intentionally, regenerate it from
`services/api` and review that change separately; normal setup uses `--locked`.

## Database, seed, and API

The default database URL is `sqlite:///./data/umpa-food.db`. With the documented
Make targets, `./` means the repository root. The database is local state and
is not a fixture to commit. Apply schema changes and seed the demo data:

```sh
make seed
make dev
```

`make seed` includes migration and is idempotent. It creates the demo
household, 21 ingredients, 30 recipes, and deterministic price observations if
they are missing. Visit `http://127.0.0.1:8000/health` to confirm the API.
If port 8000 is already occupied, choose an explicit local port and use the
same port in `EXPO_PUBLIC_API_BASE_URL`:

```sh
API_PORT=8013 make dev
```

Use a separate SQLite file for an isolated experiment rather than overwriting a
working demo database:

```sh
API_DATABASE_URL=sqlite:///./data/experiment.db make seed
API_DATABASE_URL=sqlite:///./data/experiment.db make dev
```

## Web and Android loading

Start the API first, then launch the mobile package.

```sh
EXPO_PUBLIC_API_BASE_URL=http://127.0.0.1:8000 pnpm --filter @umpa-food/mobile start:web
```

For Web, select **데모 시작하기**. The initial request fetches the household,
ingredients, and pantry in parallel. The pantry tab supports create/edit/delete;
the **식단 조건** tab selects a Monday-start 1- or 4-week period. The resulting
screen supports meal replacement/locking, four-week navigation when selected,
shopping-list generation, checks, purchase recording, recent actual-purchase
history, and expired/soon-expiring pantry signals. The app is not offline-first:
a missing API shows a Korean retry message.

For Android, start Expo instead of `start:web` and give the app an address the
device can reach:

```sh
# Android Emulator, after starting the API on all interfaces:
PYTHONPATH=services/api/src .venv/bin/python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
EXPO_PUBLIC_API_BASE_URL=http://10.0.2.2:8000 pnpm --filter @umpa-food/mobile start
```

For a physical device, replace `10.0.2.2` with the development computer’s LAN
address and use a trusted local network. Do not expose this unauthenticated demo
API to the public internet. Android install/device visual QA is not a documented
completion claim.

## Environment and no-key mode

Copying the example is optional for the default run:

```sh
cp .env.example .env
```

`app.config.Settings` accepts `API_`-prefixed environment variables. The only
active settings are `API_ENVIRONMENT` (`development` or `production`),
`API_DATABASE_URL`, and `API_CORS_ORIGINS`. In production mode, CORS origins
must be a JSON array such as `["https://app.example.com"]`; development uses
the fixed localhost origins in source.

The optional intent adapter reads `OPENAI_BASE_URL`, `OPENAI_MODEL`, optional
`OPENAI_API_KEY`, and `OPENAI_TIMEOUT_SECONDS`. Leave the base URL blank to
disable provider calls; seed, planning, shopping, and the demo API continue to
use deterministic local code. A local OpenAI-compatible service may leave the
key blank. When a service is configured to listen on `0.0.0.0`, the adapter
connects through `127.0.0.1` while preserving the documented setting. Never put
a real secret in `EXPO_PUBLIC_*`, source control, screenshots, or test output.

## Verification

Run the API quality gate and the TypeScript package checks after setup:

```sh
make lint
make typecheck
make test
pnpm --filter @umpa-food/shared typecheck
pnpm --filter @umpa-food/shared test
pnpm --filter @umpa-food/mobile typecheck
pnpm --filter @umpa-food/mobile test
pnpm --filter @umpa-food/mobile config:validate
```

`pnpm --filter @umpa-food/mobile export:web` makes a production-style static
export; it does not start an API or prove an Android installation.

## Optional Docker Compose adapter

`docker-compose.yml` is deliberately a local adapter: it bind-mounts this
checkout, creates the root `.venv` in a named volume, migrates/seeds local
SQLite state under `./data`, and publishes the API only on `127.0.0.1:8000`.
It is not a production image, orchestration, secret-management, or deployment
configuration.

```sh
docker compose config
docker compose up api
```

Stop it with `docker compose down`. That stops containers but intentionally
retains the named virtual-environment volume and the bind-mounted `./data`
database; remove only those local resources when you explicitly want a reset.
