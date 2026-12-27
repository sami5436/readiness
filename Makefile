.PHONY: setup data run api check check-pipeline check-api format

BIN := $(CURDIR)/.venv/bin

setup:
	python3.14 -m venv .venv
	$(BIN)/pip install -e 'pipeline[dev]' -e 'api[dev]'

data:
	$(BIN)/python -m readiness download

run:
	$(BIN)/python -m readiness run

api:
	$(BIN)/uvicorn readiness_api.main:app --reload --reload-dir api --port 8000

check: check-pipeline check-api

check-pipeline check-api: check-%:
	cd $* && $(BIN)/ruff check . && $(BIN)/ruff format --check . && $(BIN)/mypy && $(BIN)/pytest -q

format:
	$(BIN)/ruff format pipeline api
	$(BIN)/ruff check --fix pipeline api
