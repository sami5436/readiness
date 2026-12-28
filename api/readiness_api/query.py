"""Run a query that a language model wrote, without trusting it.

Three separate things have to fail before such a query could do harm:
1. `check` refuses any function that is not on a short list.
2. The transaction is read only, and Postgres stops it after a few seconds.
3. The query runs as a role that can read the `ask` views and nothing else of ours.
"""

import json
import re
from contextlib import contextmanager
from dataclasses import dataclass

import psycopg

from readiness_api.database import connect

MAX_ROWS = 100
MAX_ROW_LENGTH = 10_000
TIMEOUT = "5s"

Value = str | int | float | bool | None

# Comments, quoted names, escapes and dollar quotes all make SQL hard to read safely.
# No question needs them, so refusing them keeps the check below simple.
HARD_TO_READ = ("--", "/*", '"', "\\", "$", ";")

# Every word that may come right before an opening bracket. Postgres has functions that change
# settings, take locks or fill memory, so anything not listed here is refused.
LANGUAGE = """
    all and any as between by case cast date distinct else except exists extract filter from group
    having in intersect interval join lateral limit not numeric on or over partition select then
    union values when where with within
"""
FUNCTIONS = """
    abs age avg bool_and bool_or ceil ceiling coalesce concat count cume_dist date_part date_trunc
    dense_rank first_value floor greatest lag last_value lead least left length lower make_date max
    min mode nullif percent_rank percentile_cont percentile_disc position rank replace right round
    row_number split_part stddev string_agg strpos substring sum to_char trim upper variance
"""
ALLOWED_BEFORE_BRACKET = frozenset(LANGUAGE.split() + FUNCTIONS.split())


class QueryRefused(Exception):
    """The query is not one we are willing to run, or Postgres could not run it."""


@dataclass(frozen=True)
class Table:
    columns: list[str]
    rows: list[list[Value]]
    truncated: bool


def check(sql: str) -> str:
    """Return the query without its final semicolon, or raise if it looks unsafe."""
    sql = sql.strip().removesuffix(";").rstrip()
    for symbol in HARD_TO_READ:
        if symbol in sql:
            raise QueryRefused(f"The query may not contain {symbol}")
    without_text = re.sub(r"'[^']*'", "''", sql)
    for word in re.findall(r"(\w+)\s*\(", without_text):
        if word.lower() not in ALLOWED_BEFORE_BRACKET:
            raise QueryRefused(f"The query may not use {word}()")
    return sql


def run(sql: str) -> Table:
    """Run one SELECT and return at most MAX_ROWS rows."""
    sql = check(sql)
    with contextmanager(connect)() as conn:
        conn.execute("SET TRANSACTION READ ONLY")
        conn.execute(f"SET LOCAL statement_timeout = '{TIMEOUT}'")
        conn.execute("SET LOCAL ROLE readiness_question")
        try:
            # Placed inside another SELECT, so only a SELECT can work here. binary=True makes
            # psycopg use the protocol that accepts one statement at a time.
            rows = conn.execute(
                f"SELECT left(to_json(answer)::text, {MAX_ROW_LENGTH}) AS row"
                f" FROM (\n{sql}\n) AS answer LIMIT {MAX_ROWS + 1}",
                binary=True,
            ).fetchall()
        except psycopg.Error as error:
            conn.rollback()
            raise QueryRefused(error.diag.message_primary or "The query failed") from error
    # Pairs, not a dict, so two columns with the same name both survive.
    try:
        answers = [json.loads(row["row"], object_pairs_hook=list) for row in rows]
    except json.JSONDecodeError as error:
        raise QueryRefused("The query returned too much text") from error
    return Table(
        columns=[name for name, _ in answers[0]] if answers else [],
        rows=[[value for _, value in answer] for answer in answers[:MAX_ROWS]],
        truncated=len(answers) > MAX_ROWS,
    )
