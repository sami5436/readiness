# The tools, explained

Each entry says what the tool is, what it does here, and why it was picked over the obvious alternative.

## Python

The language of the data pipeline. Python has good libraries for text matching and Postgres, and the API in M2 will use it too.

If you come from C++: a `@dataclass` is close to a plain `struct`. `frozen=True` makes its fields `const`. Type hints such as `list[Part]` are checked by a separate tool before the code runs, and Python itself ignores them at run time.

## PostgreSQL

The database. It stores tables and answers questions written in SQL.

It also enforces rules. If a rule says every work order must belong to a real aircraft, Postgres refuses a row that breaks it, even when the Python code has a bug.

**Why not SQLite?** SQLite is simpler, but the web app needs a database server that several people can use at once.

## psycopg

The library that lets Python send SQL to Postgres.

**Why not an ORM such as SQLAlchemy?** An ORM writes the SQL for you. Here the SQL is part of what the project is meant to show, so it stays visible.

## RapidFuzz

A library that scores how similar two pieces of text are, from 0 to 100. `HYDRAULIC PUMP` and `HYDRULIC PUMP` score above 90.

The pipeline uses it last, after exact matching fails, because a similarity score can be wrong.

**Why not an AI model?** A score is fast, free and gives the same result every time. You can also explain it to a customer.

## pytest

Runs the tests. A test calls a piece of code with a known input and checks the output.

## Ruff

Finds common mistakes and keeps formatting the same everywhere.

## mypy

Reads the type hints and reports code that uses a value the wrong way. It does for Python part of what a C++ compiler does for C++.

## GitHub Actions

Runs Ruff, mypy and pytest on GitHub for every pull request. A change that breaks a check does not get merged.

## make

Gives short names to long commands. `make setup` installs everything and `make check` runs every check.
