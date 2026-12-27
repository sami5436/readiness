"""Check the views that turn the final tables and people's actions into a current picture."""

from uuid import uuid4

import pytest

from readiness.load.build import build

HYDRAULIC_PUMP = "29-1101-1"


@pytest.fixture
def squadron(conn):
    """One aircraft that is down for a repair needing two pumps, with three in stock."""
    build(conn)  # the raw tables are empty here, so this loads the catalog and nothing else
    conn.execute(
        "INSERT INTO ops.aircraft (tail, serial, variant, base, baseline_hours, baseline_on)"
        " VALUES ('RD-101', '30001', '737-800', 'NORTH', 1000, '2025-01-01')"
    )
    conn.execute(
        "INSERT INTO ops.inspection (tail, type, aircraft_hours) VALUES ('RD-101', '100HR', 950)"
    )
    conn.execute(
        "INSERT INTO ops.work_order (number, tail, work_type, impact, is_open, opened_on,"
        " hours_down_is_estimate) VALUES (1, 'RD-101', 'REPAIR', 'NMC', true, '2026-01-10', false)"
    )
    conn.execute(
        "INSERT INTO ops.failure (source, tail, work_order_number, part_number, part_text,"
        " occurred_on) VALUES ('squadron', 'RD-101', 1, %s, 'hyd pump', '2026-01-10')",
        (HYDRAULIC_PUMP,),
    )
    conn.execute("INSERT INTO ops.work_order_part VALUES (1, %s, 2)", (HYDRAULIC_PUMP,))
    conn.execute(
        "INSERT INTO ops.stock (bin, part_number, on_hand) VALUES ('A1', %s, 3)",
        (HYDRAULIC_PUMP,),
    )
    return conn


def value(conn, query):
    return conn.execute(query).fetchone()[0]


def stage(conn):
    return value(conn, "SELECT stage FROM app.open_work_order")


def status(conn):
    return value(conn, "SELECT status FROM app.aircraft_status")


def issue(conn, quantity):
    conn.execute(
        "INSERT INTO app.part_issue (request_id, work_order_number, bin, part_number, quantity)"
        " VALUES (%s, 1, 'A1', %s, %s)",
        (uuid4(), HYDRAULIC_PUMP, quantity),
    )


def test_a_repair_moves_from_stock_to_installed_to_flying(squadron):
    assert (stage(squadron), status(squadron)) == ("part in stock", "down")
    issue(squadron, 1)
    assert stage(squadron) == "part in stock"
    issue(squadron, 1)
    assert (stage(squadron), status(squadron)) == ("ready to install", "down")
    assert value(squadron, "SELECT available FROM app.stock") == 1
    squadron.execute("INSERT INTO app.repair_completion (work_order_number) VALUES (1)")
    assert status(squadron) == "mission capable"


def test_too_little_stock_is_shown_as_out_of_stock(squadron):
    squadron.execute("UPDATE ops.stock SET on_hand = 1")
    assert stage(squadron) == "out of stock"


def test_an_unidentified_part_is_not_reported_as_ready(squadron):
    squadron.execute("DELETE FROM ops.work_order_part")
    squadron.execute("UPDATE ops.failure SET part_number = NULL")
    assert stage(squadron) == "part not identified"


def test_a_partial_problem_degrades_the_aircraft(squadron):
    squadron.execute("UPDATE ops.work_order SET impact = 'PMC'")
    assert status(squadron) == "degraded"


def test_an_overdue_inspection_grounds_the_aircraft(squadron):
    squadron.execute("DELETE FROM ops.failure")
    squadron.execute("DELETE FROM ops.work_order_part")
    squadron.execute("DELETE FROM ops.work_order")
    assert value(squadron, "SELECT hours_left FROM app.inspection_due") == 50
    assert status(squadron) == "mission capable"
    squadron.execute("INSERT INTO ops.flight VALUES ('RD-101', '2025-02-01', '08:00', 50)")
    assert status(squadron) == "down"


def test_a_rebuild_keeps_what_people_did(squadron):
    issue(squadron, 1)
    build(squadron)
    assert value(squadron, "SELECT count(*) FROM app.part_issue") == 1
