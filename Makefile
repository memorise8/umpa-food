PNPM := pnpm
PYTHON := .venv/bin/python
UV := uv
API_HOST ?= 127.0.0.1
API_PORT ?= 8000

.PHONY: bootstrap workspace install seed dev test lint typecheck api-venv api-sync api-python api-migrate api-seed api-test api-check api-dev

bootstrap:
	corepack enable
	$(PNPM) install --frozen-lockfile

workspace:
	$(PNPM) run bootstrap:check
	$(PNPM) run workspace:list

install: bootstrap api-sync

seed: api-seed

dev: api-dev

test: api-test

lint:
	$(PYTHON) -m ruff check services/api/src services/api/tests
	$(PYTHON) -m ruff format --check services/api/src services/api/tests

typecheck:
	cd services/api && ../../$(PYTHON) -m mypy src tests

api-python:
	test -x $(PYTHON)
	$(PYTHON) --version

api-venv:
	$(UV) venv .venv --python 3.12

api-sync: api-venv
	VIRTUAL_ENV="$(CURDIR)/.venv" $(UV) sync --project services/api --active --locked

api-migrate:
	PYTHONPATH=services/api/src $(PYTHON) -m alembic -c services/api/alembic.ini upgrade head

api-seed:
	PYTHONPATH=services/api/src $(PYTHON) -m app.seed

api-test:
	cd services/api && PYTHONPATH=src ../../$(PYTHON) -m pytest

api-check:
	$(MAKE) lint
	$(MAKE) typecheck
	$(MAKE) test

api-dev:
	PYTHONPATH=services/api/src $(PYTHON) -m uvicorn app.main:app --host $(API_HOST) --port $(API_PORT)
