# A git-ignored .env file can hold MODEL_API_KEY.
-include .env
export

.PHONY: setup data run api web types eval check check-pipeline check-api check-web format

BIN := $(CURDIR)/.venv/bin

setup:
	python3.14 -m venv .venv
	$(BIN)/pip install -e 'pipeline[dev]' -e 'api[dev]'
	cd web && pnpm install

data:
	$(BIN)/python -m readiness download

run:
	$(BIN)/python -m readiness run

api:
	$(BIN)/uvicorn readiness_api.main:app --reload --reload-dir api --port 8000

web:
	cd web && pnpm dev

# Regenerate the web app's types from the API.
types:
	$(BIN)/python -c "import json; from readiness_api.main import app; print(json.dumps(app.openapi(), indent=2))" > web/openapi.json
	cd web && pnpm types

# Ask the scored questions and write the accuracy into the README. Needs MODEL_API_KEY.
eval:
	$(BIN)/python api/evaluation/run.py

check: check-pipeline check-api check-web

check-web:
	cd web && pnpm lint && pnpm build && pnpm test

check-pipeline check-api: check-%:
	cd $* && $(BIN)/ruff check . && $(BIN)/ruff format --check . && $(BIN)/mypy && $(BIN)/pytest -q

format:
	$(BIN)/ruff format pipeline api
	$(BIN)/ruff check --fix pipeline api
