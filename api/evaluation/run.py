"""Score the question box: ask each question and compare the answer with the reference.

Run `make eval`. It needs MODEL_API_KEY. Questions already answered with the same model and
instructions reuse their saved query, so a run stopped by a free limit continues when run again.
"""

import json
import os
import sys
import time
import tomllib
from collections import Counter
from contextlib import contextmanager
from itertools import permutations
from pathlib import Path
from typing import Any

from readiness_api import model
from readiness_api.database import connect
from readiness_api.query import QueryRefused
from readiness_api.questions import answer

REPO = Path(__file__).parents[2]
SCORES = REPO / "docs" / "question-scores.json"
README = REPO / "README.md"
START, END = "<!-- questions:start -->", "<!-- questions:end -->"

SECONDS_BETWEEN_CALLS = 20  # Groq's free tier allows 8,000 tokens a minute, about 3 questions
MAX_COLUMNS = 7  # keeps the search for matching columns small


def comparable(value: Any) -> Any:
    """Make 5, 5.0 and Decimal('5.04') equal, and ignore how a date was written."""
    if value is None or isinstance(value, bool):
        return value
    try:
        return round(float(value), 1)
    except (TypeError, ValueError):
        return str(value)[:10] if str(value)[:4].isdigit() else str(value).upper()


def matches(expected: list[list[Any]], actual: list[list[Any]]) -> bool:
    """True if the rows are the same in any order. Extra columns in the answer are fine."""
    if len(expected) != len(actual):
        return False
    if not expected:
        return True
    wanted = Counter(tuple(map(comparable, row)) for row in expected)
    rows = [[comparable(value) for value in row] for row in actual]
    choices = permutations(range(min(len(rows[0]), MAX_COLUMNS)), len(expected[0]))
    return any(
        wanted == Counter(tuple(row[i] for i in chosen) for row in rows) for chosen in choices
    )


def grade(question: dict[str, str]) -> dict[str, Any]:
    with contextmanager(connect)() as db:
        result: dict[str, Any] = {"topic": question["topic"], "question": question["text"]}
        try:
            reply = answer(db, question["text"])
        except QueryRefused as error:
            # A failed query is not a clear "I cannot answer", so it is wrong for every question.
            return {**result, "correct": False, "sql": None, "note": f"Failed: {error}"}
        if "sql" not in question:
            correct = reply.sql is None
        else:
            expected = [list(row.values()) for row in db.execute(question["sql"]).fetchall()]
            correct = reply.sql is not None and matches(expected, reply.rows)
        return {**result, "correct": correct, "sql": reply.sql, "note": reply.note}


def render(scores: dict[str, Any]) -> str:
    lines = ["| Topic | Correct | Questions |", "| --- | ---: | ---: |"]
    totals = Counter(result["topic"] for result in scores["results"])
    right = Counter(result["topic"] for result in scores["results"] if result["correct"])
    lines += [f"| {topic.capitalize()} | {right[topic]} | {totals[topic]} |" for topic in totals]
    lines.append(f"| **All** | **{right.total()}** | **{totals.total()}** |")
    return "\n".join(
        [
            f"Model: `{scores['model']}`. Accuracy: **{right.total() / totals.total():.0%}**.",
            "",
            *lines,
        ]
    )


def main() -> None:
    questions = tomllib.loads((Path(__file__).parent / "questions.toml").read_text())["question"]
    results = []
    for number, question in enumerate(questions, 1):
        started = time.monotonic()
        try:
            result = grade(question)
        except model.ModelUnavailable as error:
            sys.exit(f"Stopped at question {number}: {error} Run it again later to continue.")
        results.append(result)
        print(f"{number:>2} {'ok   ' if result['correct'] else 'WRONG'} {question['text']}")
        if not result["correct"]:
            print(f"         {result['sql'] or result['note']}")
        if time.monotonic() - started > 0.3 and number < len(questions):  # it called the model
            time.sleep(float(os.environ.get("EVAL_PAUSE", SECONDS_BETWEEN_CALLS)))
    scores = {"model": model.name(), "results": results}
    SCORES.write_text(json.dumps(scores, indent=2) + "\n")
    before, rest = README.read_text().split(START)
    README.write_text(f"{before}{START}\n{render(scores)}\n{END}{rest.split(END)[1]}")
    print(f"{sum(r['correct'] for r in results)} of {len(results)} correct")


if __name__ == "__main__":
    main()
