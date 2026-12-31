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

## FastAPI

Turns Python functions into web addresses. The type hints on each function define what it accepts and returns, and FastAPI rejects anything else.

**Why not Flask?** Flask is older and smaller, but you would write the input checks and the documentation by hand.

## Groq and gpt-oss-120b

Groq is a company that runs open language models and has a free plan. `gpt-oss-120b` is the model. Together they turn a question into SQL.

The code uses a request format that many providers share, so moving to another one means changing `MODEL_API_KEY`, `MODEL_BASE_URL` and `MODEL_NAME`. Groq is not the same as Grok, the model from xAI, which has no free plan.

## httpx2

Sends the request to the model. It is a Python library for calling web addresses.

## React and TypeScript

React builds the screen from small functions called components. When the data changes, React works out which parts of the screen to update.

TypeScript is JavaScript with types that are checked before the code runs. A wrong field name fails the build instead of showing a blank on screen.

## React Query

Fetches data from the API and keeps one copy that every page shares. After someone issues a part, it refreshes that copy, so the board, the aircraft page and the downtime page all agree.

## Vite

Runs the web app while you work on it and updates the page when you save a file. It also builds the small, final version for the internet.

**Why not Next.js?** Next.js can also run a server, but this project already has one in Python. Vite does less, so there is less to explain.

## openapi-typescript

Reads the API's description and writes the matching TypeScript types. `make types` runs it, and CI fails if the two are out of step.

## Playwright

Opens a real browser and clicks through the app. It found a crash that the type checks and the build both missed.

## Neon

Hosts the Postgres database for the live site. It is ordinary Postgres, so the pipeline runs against it without changes. It sleeps when nobody is using it, so the first visit after a quiet spell can take a little longer.

## Vercel

Hosts the web app and the API at one address. A feature called Services, which is in beta, builds the two parts separately and releases them together.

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
