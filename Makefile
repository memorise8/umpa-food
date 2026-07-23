PNPM := pnpm
PYTHON := .venv/bin/python

.PHONY: bootstrap workspace api-python api-migrate api-test api-check api-dev

bootstrap:
	corepack enable
	$(PNPM) install --frozen-lockfile

workspace:
	$(PNPM) run bootstrap:check
	$(PNPM) run workspace:list

api-python:
	test -x $(PYTHON)
	$(PYTHON) --version

api-migrate:
	mkdir -p services/api/data
	cd services/api && ../../$(PYTHON) -m alembic upgrade head

api-test:
	cd services/api && ../../$(PYTHON) -m pytest

api-check:
	cd services/api && ../../$(PYTHON) -m ruff check .
	cd services/api && ../../$(PYTHON) -m ruff format --check .
	cd services/api && ../../$(PYTHON) -m mypy src tests
	$(MAKE) api-test

api-dev:
	cd services/api && ../../$(PYTHON) -m uvicorn app.main:app --host 127.0.0.1 --port 8000
