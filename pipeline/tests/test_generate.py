import csv
import re

import pytest

from readiness.catalog import load_catalog
from readiness.config import SYNTHETIC_DIR
from readiness.generate.part_variants import SHORTHAND
from readiness.generate.write import generate

FILES = ["fleet_roster", "work_orders", "parts_inventory", "flight_log", "answer_key"]


@pytest.fixture(scope="module")
def output(tmp_path_factory):
    directory = tmp_path_factory.mktemp("synthetic")
    generate(directory)
    return directory


def read(directory, name):
    with (directory / f"{name}.csv").open(newline="") as file:
        return list(csv.DictReader(file))


@pytest.mark.parametrize("name", FILES)
def test_committed_files_match_the_generator(output, name):
    assert (output / f"{name}.csv").read_text() == (SYNTHETIC_DIR / f"{name}.csv").read_text()


def test_every_row_has_one_answer(output):
    key = {(row["source"], int(row["row"])) for row in read(output, "answer_key")}
    expected = {
        (name, number) for name in FILES[:-1] for number in range(1, len(read(output, name)) + 1)
    }
    assert key == expected


def test_slash_dates_disagree_between_systems(output):
    """Maintenance writes month first and flight operations writes day first."""
    truth = {(r["source"], r["row"]): r["true_date"] for r in read(output, "answer_key")}
    for source, column, month_group in (("work_orders", "Opened", 1), ("flight_log", "Date", 2)):
        checked = 0
        for number, row in enumerate(read(output, source), start=1):
            match = re.fullmatch(r"(\d\d)/(\d\d)/\d{4}", row[column])
            if match:
                assert match.group(month_group) == truth[source, str(number)][5:7]
                checked += 1
        assert checked > 100


def test_each_kind_of_mess_is_present(output):
    orders = read(output, "work_orders")
    assert any(row["ACFT"].strip().isdigit() for row in orders), "serial used instead of tail"
    assert any(row["ACFT"] == "" for row in orders), "missing aircraft"
    assert any(row["Opened"] == "" for row in orders), "missing date"
    assert any(row["Part"].lower() == "hyd pump" for row in orders), "shorthand part name"
    duplicated = {r["source"] for r in read(output, "answer_key") if r["duplicate_of_row"]}
    assert duplicated == set(FILES[:-1]), "duplicates in every source"


def test_shorthand_only_names_real_parts():
    assert set(SHORTHAND) <= {part.name for part in load_catalog()}
