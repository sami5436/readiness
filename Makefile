.PHONY: setup data run check format

BIN := $(CURDIR)/.venv/bin

setup:
	python3.14 -m venv .venv
	$(BIN)/pip install -e 'pipeline[dev]'

data:
	$(BIN)/python -m readiness download

run:
	$(BIN)/python -m readiness run

check:
	cd pipeline && $(BIN)/ruff check . && $(BIN)/ruff format --check . && $(BIN)/mypy && $(BIN)/pytest -q

format:
	cd pipeline && $(BIN)/ruff format . && $(BIN)/ruff check --fix .
