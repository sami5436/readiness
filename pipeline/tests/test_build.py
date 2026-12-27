import csv
from datetime import date
from decimal import Decimal

import psycopg
import pytest

from readiness.clean.records import FLEET_MODEL, WorkOrder
from readiness.ingest.load_raw import ingest, ingest_all
from readiness.ingest.make_sample import FAA_SAMPLE
from readiness.ingest.sources import ALL_SOURCES, FAA_REPORTS
from readiness.load.build import build
from readiness.load.maintenance import hours_down_or_estimate

FINAL_TABLES = [
    "ops.aircraft",
    "ops.part",
    "ops.part_alias",
    "ops.stock",
    "ops.work_order",
    "ops.work_order_part",
    "ops.failure",
    "ops.inspection",
    "ops.flight",
    "quality.row_outcome",
    "quality.entity_match",
]


def count(conn, query):
    (number,) = conn.execute(f"SELECT count(*) FROM {query}").fetchone()
    return number


@pytest.fixture
def built(conn):
    ingest_all(conn, FAA_SAMPLE)
    build(conn)
    return conn


def test_every_source_row_has_exactly_one_outcome(built):
    for source in ALL_SOURCES:
        missing = count(
            built,
            f"raw.{source.name} AS raw FULL JOIN"
            f" (SELECT * FROM quality.row_outcome WHERE source = '{source.name}') AS outcome"
            " USING (row_number) WHERE raw IS NULL OR outcome IS NULL",
        )
        assert missing == 0, source.name


@pytest.mark.parametrize(
    ("source", "table"),
    [
        ("fleet_roster", "ops.aircraft"),
        ("work_orders", "ops.work_order"),
        ("parts_inventory", "ops.stock"),
        ("flight_log", "ops.flight"),
        ("faa_reports", "ops.failure WHERE source = 'faa'"),
    ],
)
def test_rows_marked_loaded_are_in_the_final_table(built, source, table):
    loaded = count(built, f"quality.row_outcome WHERE source = '{source}' AND outcome = 'loaded'")
    assert loaded == count(built, table) > 0


def test_building_twice_gives_the_same_tables(built):
    def snapshot():
        return {t: sorted(map(str, built.execute(f"SELECT * FROM {t}"))) for t in FINAL_TABLES}

    first = snapshot()
    build(built)
    assert snapshot() == first


def test_the_whole_fleet_is_loaded(built):
    assert count(built, "ops.aircraft") == 40


def test_an_faa_report_cannot_point_at_our_aircraft(built):
    with pytest.raises(psycopg.errors.CheckViolation, match="failure_source_rule"):
        built.execute(
            "INSERT INTO ops.failure (source, tail, faa_control_number, part_text, occurred_on)"
            " VALUES ('faa', 'RD-101', 'TEST', 'PUMP', '2025-01-01')"
        )


def test_faa_duplicates_must_agree_on_every_column(built, tmp_path):
    """Two airliners can have reports with the same words. Those are two real failures."""
    with FAA_SAMPLE.open(newline="") as file:
        fleet_reports = [
            r for r in csv.DictReader(file) if FLEET_MODEL.fullmatch(r["AircraftModel"])
        ]
    # A day above 12 proves the date order. Without that proof the rows would be quarantined.
    report = next(r for r in fleet_reports if int(r["DifficultyDate"][3:5]) > 12)
    reports = [
        report,
        report | {"OperatorControlNumber": "FILED-TWICE"},
        report | {"OperatorControlNumber": "OTHER-AIRCRAFT", "RegistryNNumber": "OTHER"},
    ]
    path = tmp_path / "faa.csv"
    with path.open("w", newline="") as file:
        writer = csv.DictWriter(file, list(report))
        writer.writeheader()
        writer.writerows(reports)

    ingest(built, FAA_REPORTS, path)
    build(built)
    outcomes = built.execute(
        "SELECT outcome FROM quality.row_outcome WHERE source = 'faa_reports' ORDER BY row_number"
    )
    assert [outcome for (outcome,) in outcomes] == ["loaded", "duplicate", "loaded"]


def closed_order(**changes):
    values = {
        "row_number": 1,
        "number": 1,
        "aircraft": None,
        "work_type": "REPAIR",
        "impact": "NMC",
        "is_open": False,
        "opened_on": date(2025, 3, 1),
        "closed_on": date(2025, 3, 3),
        "ata_chapter": None,
        "part_text": "",
        "quantity": None,
        "condition": None,
        "hours_down": None,
        "aircraft_hours": None,
    }
    return WorkOrder(**(values | changes))


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({"hours_down": Decimal("30.5")}, (Decimal("30.5"), False)),
        ({}, (Decimal(48), True)),
        ({"impact": "PMC"}, (Decimal(0), False)),
        ({"closed_on": None}, (None, False)),
        ({"is_open": True, "closed_on": None}, (None, False)),
    ],
    ids=["reported", "estimated from dates", "could still fly", "no evidence", "still open"],
)
def test_missing_downtime(changes, expected):
    assert hours_down_or_estimate(closed_order(**changes)) == expected
