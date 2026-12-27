# Readiness

Portfolio project: joins messy squadron maintenance data into one Postgres model.
Built in milestones M1 to M4. Stop for review after each one.

- Setup: `make setup`. Checks: `make check`. Fix formatting: `make format`.
- Readable over clever. Plain SQL and psycopg, no ORM, no pandas.
- FAA reports describe real airline aircraft. Never link them to the squadron's fictional tails.
- Pipeline code never reads `data/synthetic/answer_key.csv`. Only tests and the quality report do.
- `docs/overview.md` is the plain overview. Update it and the matching detail page in the same PR as the code.
