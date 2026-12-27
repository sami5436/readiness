"""Rank what costs the squadron the most flying time."""

from typing import Literal

from fastapi import APIRouter

from readiness_api.database import Connection, Database, Row
from readiness_api.models import Downtime

router = APIRouter()

RECURRING_AT_LEAST = 3

# What each choice in the app groups by. The keys are the only values the API accepts.
GROUPINGS = {
    "part": "coalesce(part.name, 'Part not identified')",
    "condition": "coalesce(failure.condition, 'Not recorded')",
    "base": "aircraft.base",
}


@router.get("/downtime")
def get_downtime(db: Database, by: Literal["part", "condition", "base"] = "part") -> Downtime:
    drivers = db.execute(
        f"""
        SELECT {GROUPINGS[by]} AS label,
               sum(work_order.hours_down) AS hours_lost,
               count(*) AS work_orders,
               count(DISTINCT work_order.tail) AS aircraft
        FROM ops.work_order
        JOIN ops.aircraft USING (tail)
        JOIN ops.failure ON failure.work_order_number = work_order.number
        LEFT JOIN ops.part USING (part_number)
        WHERE work_order.hours_down > 0
        GROUP BY label
        ORDER BY hours_lost DESC, label
        """
    ).fetchall()
    return Downtime.model_validate(
        {
            "total_hours": sum(row["hours_lost"] for row in drivers),
            "drivers": drivers,
            "recurring_failures": find_recurring_failures(db),
        }
    )


def find_recurring_failures(db: Connection, tail: str | None = None) -> list[Row]:
    """Find parts that failed again and again on the same aircraft."""
    return db.execute(
        """
        SELECT failure.tail, part_number, part.name AS part_name,
               count(*) AS failures,
               coalesce(sum(work_order.hours_down), 0) AS hours_lost,
               max(failure.occurred_on) AS last_failed_on
        FROM ops.failure
        JOIN ops.part USING (part_number)
        JOIN ops.work_order ON work_order.number = failure.work_order_number
        WHERE failure.source = 'squadron' AND (%(tail)s::text IS NULL OR failure.tail = %(tail)s)
        GROUP BY failure.tail, part_number, part.name
        HAVING count(*) >= %(minimum)s
        ORDER BY failures DESC, hours_lost DESC, failure.tail
        """,
        {"tail": tail, "minimum": RECURRING_AT_LEAST},
    ).fetchall()
