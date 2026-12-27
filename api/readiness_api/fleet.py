"""Read the fleet and one aircraft."""

from fastapi import APIRouter, HTTPException

from readiness_api.database import Connection, Database, Row
from readiness_api.downtime import find_recurring_failures
from readiness_api.models import AircraftDetail, Fleet

router = APIRouter()

SUMMARY_COLUMNS = "tail, variant, base, status, total_hours"
SUMMARY_TABLES = (
    "ops.aircraft JOIN app.aircraft_status USING (tail) JOIN ops.aircraft_hours USING (tail)"
)


@router.get("/fleet")
def get_fleet(db: Database) -> Fleet:
    # Three queries for the whole fleet, joined here, instead of two more per aircraft.
    aircraft = db.execute(
        f"SELECT {SUMMARY_COLUMNS} FROM {SUMMARY_TABLES} ORDER BY tail"
    ).fetchall()
    orders = _group_by_tail(
        db.execute("SELECT * FROM app.open_work_order ORDER BY number").fetchall()
    )
    inspections = _group_by_tail(
        db.execute("SELECT * FROM app.inspection_due ORDER BY hours_left").fetchall()
    )
    for row in aircraft:
        row["open_work_orders"] = orders.get(row["tail"], [])
        row["next_inspection"] = next(iter(inspections.get(row["tail"], [])), None)
    return Fleet.model_validate(
        {
            "as_of": read_as_of(db),
            "aircraft": aircraft,
            "unplaced_open_work_orders": _count_unplaced(db),
        }
    )


@router.get("/aircraft/{tail}")
def get_aircraft(tail: str, db: Database) -> AircraftDetail:
    aircraft = db.execute(
        f"SELECT {SUMMARY_COLUMNS}, serial, delivered_on FROM {SUMMARY_TABLES} WHERE tail = %s",
        (tail,),
    ).fetchone()
    if aircraft is None:
        raise HTTPException(404, f"There is no aircraft {tail}.")
    inspections = db.execute(
        "SELECT * FROM app.inspection_due WHERE tail = %s ORDER BY hours_left", (tail,)
    ).fetchall()
    return AircraftDetail.model_validate(
        {
            **aircraft,
            "as_of": read_as_of(db),
            "next_inspection": next(iter(inspections), None),
            "inspections": inspections,
            "open_work_orders": db.execute(
                "SELECT * FROM app.open_work_order WHERE tail = %s ORDER BY number", (tail,)
            ).fetchall(),
            "history": _read_history(db, tail),
            "monthly_hours": _read_monthly_hours(db, tail),
            "recurring_failures": find_recurring_failures(db, tail),
        }
    )


def read_as_of(db: Connection) -> object:
    row = db.execute("SELECT as_of FROM ops.snapshot").fetchone()
    if row is None:
        raise HTTPException(503, "The database is empty. Run the pipeline first.")
    return row["as_of"]


def _group_by_tail(rows: list[Row]) -> dict[str, list[Row]]:
    groups: dict[str, list[Row]] = {}
    for row in rows:
        groups.setdefault(row["tail"], []).append(row)
    return groups


def _count_unplaced(db: Connection) -> int:
    row = db.execute("SELECT count(*) AS total FROM app.unplaced_open_work_order").fetchone()
    assert row  # count always returns one row
    total: int = row["total"]
    return total


def _read_history(db: Connection, tail: str) -> list[Row]:
    """Finished work, newest first. A repair finished in the app closes on the snapshot date."""
    return db.execute(
        """
        SELECT CASE WHEN work_type = 'REPAIR' THEN 'repair' ELSE 'inspection' END AS kind,
               work_order.number AS work_order_number,
               coalesce(part.name, failure.part_text, work_type) AS title,
               failure.condition, impact, opened_on,
               CASE WHEN completion.work_order_number IS NULL THEN closed_on ELSE as_of END
                   AS closed_on,
               hours_down, hours_down_is_estimate
        FROM ops.work_order
        CROSS JOIN ops.snapshot
        LEFT JOIN app.repair_completion AS completion
            ON completion.work_order_number = work_order.number
        LEFT JOIN ops.failure ON failure.work_order_number = work_order.number
        LEFT JOIN ops.part USING (part_number)
        WHERE work_order.tail = %s
          AND (NOT is_open OR completion.work_order_number IS NOT NULL)
        ORDER BY opened_on DESC, work_order.number DESC
        """,
        (tail,),
    ).fetchall()


def _read_monthly_hours(db: Connection, tail: str) -> list[Row]:
    """Hours flown in each month of the last twelve full months, including months with none."""
    return db.execute(
        """
        SELECT month::date AS month, coalesce(sum(flight.hours), 0) AS hours
        FROM ops.snapshot,
             generate_series(date_trunc('month', as_of) - interval '12 months',
                             date_trunc('month', as_of) - interval '1 month',
                             interval '1 month') AS month
        LEFT JOIN ops.flight ON flight.tail = %s AND date_trunc('month', flown_on) = month
        GROUP BY month
        ORDER BY month
        """,
        (tail,),
    ).fetchall()
