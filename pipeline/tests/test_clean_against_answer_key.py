"""Clean the committed synthetic files and compare every value with the answer key."""

import csv

import pytest

from readiness.clean.aircraft_id import IdKind, parse_aircraft_id
from readiness.clean.dates import SlashOrder, infer_slash_order, parse_date
from readiness.config import SYNTHETIC_DIR


def read(name):
    with (SYNTHETIC_DIR / f"{name}.csv").open(newline="") as file:
        return list(csv.DictReader(file))


@pytest.fixture(scope="module")
def truth():
    return {(row["source"], int(row["row"])): row for row in read("answer_key")}


@pytest.mark.parametrize(
    ("source", "column", "order"),
    [
        ("fleet_roster", "Delivered", SlashOrder.MONTH_FIRST),
        ("work_orders", "Opened", SlashOrder.MONTH_FIRST),
        ("parts_inventory", "Counted", SlashOrder.MONTH_FIRST),
        ("flight_log", "Date", SlashOrder.DAY_FIRST),
    ],
)
def test_every_date_present_is_read_correctly(truth, source, column, order):
    rows = read(source)
    assert infer_slash_order(row[column] for row in rows) == order
    for number, row in enumerate(rows, start=1):
        if row[column]:
            assert parse_date(row[column], order).isoformat() == truth[source, number]["true_date"]


@pytest.mark.parametrize("source", ["work_orders", "flight_log"])
def test_no_tail_is_read_as_a_different_real_aircraft(truth, source):
    fleet = {row["true_aircraft"] for (name, _), row in truth.items() if name == "fleet_roster"}
    for number, row in enumerate(read(source), start=1):
        parsed = parse_aircraft_id(row["ACFT" if source == "work_orders" else "Acft"])
        if parsed and parsed.kind is IdKind.TAIL and parsed.value in fleet:
            assert parsed.value == truth[source, number]["true_aircraft"]
