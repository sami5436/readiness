"""Rebuild every final table from the raw tables.

Each source follows the same path: clean every row, remove duplicates, match names,
then load the row or quarantine it with a reason. The ledger gets one entry per source row.
"""

import psycopg

from readiness.config import AS_OF
from readiness.load.faa import load_faa_reports
from readiness.load.fleet import load_flights, load_roster
from readiness.load.ledger import Ledger
from readiness.load.maintenance import load_work_orders
from readiness.load.supply import load_part_aliases, load_parts, load_stock


def build(conn: psycopg.Connection) -> None:
    conn.execute(
        "TRUNCATE ops.aircraft, ops.part, ops.part_alias, ops.stock, ops.work_order,"
        " ops.work_order_part, ops.failure, ops.inspection, ops.flight,"
        " ops.snapshot, quality.row_outcome, quality.entity_match RESTART IDENTITY"
    )
    conn.execute("INSERT INTO ops.snapshot (as_of) VALUES (%s)", (AS_OF,))
    ledger = Ledger()
    # Aircraft and parts come first, because every other record points at one of them.
    aircraft = load_roster(conn, ledger)
    parts = load_parts(conn)
    load_stock(conn, ledger, parts)
    load_flights(conn, ledger, aircraft)
    load_work_orders(conn, ledger, aircraft, parts)
    load_faa_reports(conn, ledger, parts)
    load_part_aliases(conn, ledger)
    ledger.save(conn)
