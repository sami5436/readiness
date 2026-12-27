.PHONY: setup check format

BIN := $(CURDIR)/.venv/bin

setup:
	python3.14 -m venv .venv
	$(BIN)/pip install -e 'pipeline[dev]'

check:
	cd pipeline && $(BIN)/ruff check . && $(BIN)/ruff format --check . && $(BIN)/mypy && $(BIN)/pytest -q

format:
	cd pipeline && $(BIN)/ruff format . && $(BIN)/ruff check --fix .
