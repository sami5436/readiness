# The question box

The officer types a question and gets a table. Code: `api/readiness_api/questions.py`, `query.py` and `model.py`.

## How a question becomes an answer

```mermaid
flowchart LR
    q["Question"] --> saved{"Asked before?"}
    saved -->|no| model["Model writes a query"]
    saved -->|yes| check
    model --> check["Check the query"]
    check --> pg[("Postgres runs it")]
    pg --> answer["Table, note and query"]
```

1. The API describes the `ask` views to the model. The description comes from the database, so it cannot fall out of date.
2. The model replies with one query and a sentence about what it counts. It never sees the result, so it cannot invent a number.
3. If the query does not run, the model sees the error and gets one more try.
4. The query is saved. The same question later skips the model, but the query runs again, so the answer is current.

If the records cannot answer, the model sends no query and says what is missing.

## What stops a bad query

Anyone can type into the box, so the API assumes that the model can be tricked into writing something harmful.

| Guard | What it stops |
| --- | --- |
| A list of allowed functions | Taking locks, changing settings, filling memory |
| A single `SELECT`, in a read only transaction | Any change to the data |
| A role that sees only the `ask` views | Reading the other tables |
| A 5 second limit and a 100 row limit | Slow or huge queries |

The tests turn the first guard off and check that Postgres still refuses to delete.

## How it is scored

`make eval` asks the 48 questions in `api/evaluation/questions.toml`.

- Each reference answer is a query written by hand against the underlying tables, not the `ask` views. A mistake in a view shows up as a wrong answer.
- An answer is right if it has the same rows. Extra columns are allowed.
- Seven questions have no answer in the records. The only right reply is to decline.
- A test checks that no reference answer depends on a tie.

The scores go into the README and `docs/question-scores.json`. I wrote both the questions and the instructions, so expect a lower score on questions from a real officer.

## Limits

- A wrong query can still look right. That is why the note says what was counted and the page shows the query.
- It answers one question at a time and does not remember the last one.
- Groq's free plan allows 100 requests a day, shared by everyone who uses the site.
