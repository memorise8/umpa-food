# Umpa Food

Umpa Food is a local-first family meal-planning workspace. This initial
foundation creates the shared package layout; the API, mobile app, and browser
extension are added in later waves.

## Prerequisites

- Node `20.20.2` (pinned in `.node-version`)
- Corepack `0.34.6` (pinned in `.corepack-version`)
- `uv` for the API virtual environment

## Bootstrap

From the repository root:

```sh
corepack enable
corepack prepare pnpm@10.14.0 --activate
pnpm install --frozen-lockfile
uv venv .venv --python 3.12
.venv/bin/python --version
```

Use `pnpm run workspace:list` to see the workspace packages. API commands must
use `.venv/bin/python`; do not invoke a system Python interpreter.

The repository is valid without an AI key. Copy `.env.example` to `.env` only
when configuring optional AI functionality, and leave `OPENAI_API_KEY` blank
for the deterministic local workflow.

## Make targets

```sh
make bootstrap
make workspace
make api-python
```

`make api-python` intentionally calls `.venv/bin/python` and fails with a clear
shell status until the local virtual environment has been created.
