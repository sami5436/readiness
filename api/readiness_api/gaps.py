"""Show what the data cannot say, so nobody trusts the board more than they should."""

from fastapi import APIRouter

from readiness_api.database import Database
from readiness_api.models import DataGaps

router = APIRouter()


@router.get("/data-gaps")
def get_data_gaps(db: Database) -> DataGaps:
    flights = db.execute(
        """
        SELECT count(*) AS unplaced_flights,
               coalesce(sum(raw.hours::numeric), 0) AS unplaced_flight_hours,
               (SELECT coalesce(sum(hours), 0) FROM ops.flight) AS loaded_flight_hours
        FROM raw.flight_log AS raw
        JOIN quality.row_outcome AS outcome
            ON outcome.source = 'flight_log' AND outcome.row_number = raw.row_number
        WHERE outcome.outcome = 'quarantined'
        """
    ).fetchone()
    downtime = db.execute(
        """
        SELECT count(*) FILTER (WHERE hours_down_is_estimate) AS estimated_downtime_orders,
               count(*) FILTER (WHERE hours_down IS NULL AND NOT is_open)
                   AS unknown_downtime_orders
        FROM ops.work_order
        """
    ).fetchone()
    assert flights and downtime  # an aggregate always returns one row
    return DataGaps.model_validate(
        {
            **flights,
            **downtime,
            "unplaced_open_work_orders": db.execute(
                "SELECT * FROM app.unplaced_open_work_order ORDER BY work_order"
            ).fetchall(),
            "unresolved_part_names": db.execute(
                """
                SELECT lower(raw_value) AS text, sum(times_seen) AS times_seen
                FROM quality.unresolved
                WHERE entity = 'part' AND source <> 'faa_reports'
                GROUP BY lower(raw_value)
                ORDER BY times_seen DESC, text
                """
            ).fetchall(),
        }
    )
