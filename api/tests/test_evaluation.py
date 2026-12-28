"""Check the scoring itself. A bug here would publish a wrong accuracy number."""

import re
import sys
import tomllib
from pathlib import Path

import pytest

FOLDER = Path(__file__).parents[1] / "evaluation"
sys.path.insert(0, str(FOLDER))

from run import matches  # noqa: E402

QUESTIONS = tomllib.loads((FOLDER / "questions.toml").read_text())["question"]


def test_extra_columns_and_row_order_do_not_matter():
    assert matches([["RD-101"], ["RD-102"]], [[7, "RD-102"], [9, "RD-101"]])
    assert matches([["A", 65.0]], [[65.04, "a"]])


@pytest.mark.parametrize(
    "actual",
    [[], [["RD-101"]], [["RD-101"], ["RD-103"]], [["RD-101"], ["RD-101"]]],
)
def test_a_different_set_of_rows_is_wrong(actual):
    assert not matches([["RD-101"], ["RD-102"]], actual)


def test_values_must_come_from_the_same_row():
    assert not matches([["A", 1], ["B", 2]], [["A", 2], ["B", 1]])


@pytest.mark.parametrize("question", [q for q in QUESTIONS if "sql" in q], ids=lambda q: q["text"])
def test_every_reference_answer_has_one_clear_answer(client, db, question):
    """An empty answer or a tie for first place would make the score a matter of luck."""
    rows = db.execute(question["sql"]).fetchall()
    assert rows
    assert all(value is not None for row in rows for value in row)
    with_ties = re.sub(r"LIMIT (\d+)$", r"FETCH FIRST \1 ROWS WITH TIES", question["sql"])
    assert len(db.execute(with_ties).fetchall()) == len(rows), "tie for the last place"
