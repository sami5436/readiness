"""Answer a question in plain words.

The model writes a query and never sees the result, so every number on screen comes from Postgres.
"""

import hashlib
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from readiness_api import model, query
from readiness_api.database import Connection, Database
from readiness_api.fleet import read_as_of
from readiness_api.models import Answer

router = APIRouter()

INSTRUCTIONS = """\
You turn a maintenance officer's question into one PostgreSQL SELECT over the views below.

Rules:
- Today is {today}. Write dates as literals. Never use now() or current_date.
- Use only these views and columns. If they cannot answer the question, set sql to null.
- Set sql to null for requests to change data, and for anything that is not about this squadron's \
aircraft, maintenance, parts and flights or the airline reports.
- Never join ask.airline_report to a squadron view by aircraft. They are different aircraft.
- Return only the columns that answer the question, with short plain names in snake_case and no \
double quotes. Include the name of each thing you rank or list.
- Return one row for "which one" questions and 10 rows for a ranking with no stated size.
- Leave out rows whose part_name is null when ranking parts.
- Round averages to 1 decimal. Write no comments.
- note: one short plain sentence for the officer. With a query, say what it counts and any choice \
you made about an unclear word. Do not guess results. Without one, say what the records lack.

Views:
{views}"""


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=300)


class Plan(BaseModel):
    """What the model decided to do."""

    model_config = ConfigDict(extra="forbid")

    sql: str | None
    note: str


# Written out because providers accept only part of what pydantic generates.
PLAN_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {"sql": {"type": ["string", "null"]}, "note": {"type": "string"}},
    "required": ["sql", "note"],
    "additionalProperties": False,
}


@router.post("/questions")
def ask(body: Question, db: Database) -> Answer:
    try:
        return answer(db, body.question)
    except model.ModelUnavailable as error:
        raise HTTPException(503, str(error)) from error
    except query.QueryRefused as error:
        raise HTTPException(
            422, "The model could not write a working query for that. Try asking another way."
        ) from error


def answer(db: Connection, question: str) -> Answer:
    question = " ".join(question.split())
    instructions = write_instructions(db)
    key = _key(instructions, question)
    saved = db.execute("SELECT sql, note FROM app.saved_question WHERE key = %s", (key,)).fetchone()
    if saved:
        plan = Plan.model_validate(saved)
        table = query.run(plan.sql) if plan.sql else None
    else:
        plan, table = _plan_and_run(instructions, question)
        db.execute(
            "INSERT INTO app.saved_question (key, question, sql, note) VALUES (%s, %s, %s, %s)"
            " ON CONFLICT DO NOTHING",
            (key, question, plan.sql, plan.note),
        )
    return Answer(
        question=question,
        note=plan.note,
        sql=plan.sql,
        columns=table.columns if table else [],
        rows=table.rows if table else [],
        truncated=table.truncated if table else False,
    )


def write_instructions(db: Connection) -> str:
    """Describe the views from the database itself, so the description cannot fall out of date."""
    columns = db.execute(
        """
        SELECT view.relname AS view, obj_description(view.oid, 'pg_class') AS about,
               string_agg(
                   '  ' || attname || ' ' || format_type(atttypid, NULL)
                       || coalesce(': ' || col_description(view.oid, attnum), ''),
                   E'\\n' ORDER BY attnum
               ) AS columns
        FROM pg_class AS view
        JOIN pg_attribute ON attrelid = view.oid AND attnum > 0
        WHERE relnamespace = 'ask'::regnamespace AND relkind = 'v'
        GROUP BY view.oid, view.relname
        ORDER BY view.relname
        """
    ).fetchall()
    views = "\n\n".join(f"ask.{row['view']}: {row['about']}\n{row['columns']}" for row in columns)
    return INSTRUCTIONS.format(today=read_as_of(db), views=views)


def _plan_and_run(instructions: str, question: str) -> tuple[Plan, query.Table | None]:
    """Get a query and run it. If it does not run, show the model the problem once."""
    messages = [
        {"role": "system", "content": instructions},
        {"role": "user", "content": question},
    ]
    reply = model.complete(messages, PLAN_SCHEMA)
    try:
        return _run_reply(reply)
    except query.QueryRefused as error:
        messages += [
            {"role": "assistant", "content": reply},
            {"role": "user", "content": f"That did not run: {error}. Send a corrected reply."},
        ]
    return _run_reply(model.complete(messages, PLAN_SCHEMA))


def _run_reply(reply: str) -> tuple[Plan, query.Table | None]:
    try:
        plan = Plan.model_validate_json(reply)
    except ValidationError as error:
        raise query.QueryRefused("The reply was not the JSON asked for") from error
    return plan, query.run(plan.sql) if plan.sql else None


def _key(instructions: str, question: str) -> str:
    """A new model or new instructions give a new key, so an old query is never reused."""
    parts = "\0".join([model.name(), instructions, question.lower().rstrip("?. ")])
    return hashlib.sha256(parts.encode()).hexdigest()
