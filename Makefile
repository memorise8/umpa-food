PNPM := pnpm
PYTHON := .venv/bin/python

.PHONY: bootstrap workspace api-python

bootstrap:
	corepack enable
	$(PNPM) install --frozen-lockfile

workspace:
	$(PNPM) run bootstrap:check
	$(PNPM) run workspace:list

api-python:
	test -x $(PYTHON)
	$(PYTHON) --version
