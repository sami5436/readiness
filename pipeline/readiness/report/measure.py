"""Measure the data quality of the last build.

This is the only pipeline step that reads the answer key. It runs after the build,
so the key cannot influence the results it scores.
"""

import csv
from dataclasses import asdict, dataclass

import psycopg

from readiness.config import SYNTHETIC_DIR
from readiness.ingest.sources import ALL_SOURCES, FLIGHT_LOG, SYNTHETIC_SOURCES, WORK_ORDERS
from readiness.report.scoring import Score, score_matches

Report = dict[str, object]


@dataclass(frozen=True)
class Truth:
    aircraft: str
    part: str
    duplicate_of_row: int | None


AnswerKey = dict[tuple[str, int], Truth]


def measure(conn: psycopg.Connection) -> Report:
    key = _read_answer_key()
    return {
        "rows": {source.name: _count_outcomes(conn, source.name) for source in ALL_SOURCES},
        "matches": _measure_matches(conn, key),
        "duplicates": {
            source.name: _score_duplicates(conn, source.name, key) for source in SYNTHETIC_SOURCES
        },
        "gaps": _measure_gaps(conn),
    }


def _read_answer_key() -> AnswerKey:
    with (SYNTHETIC_DIR / "answer_key.csv").open(newline="") as file:
        return {
            (row["source"], int(row["row"])): Truth(
                aircraft=row["true_aircraft"],
                part=row["true_part"],
                duplicate_of_row=int(row["duplicate_of_row"]) if row["duplicate_of_row"] else None,
            )
            for row in csv.DictReader(file)
        }


def _count_outcomes(conn: psycopg.Connection, source: str) -> dict[str, int]:
    counts = {"loaded": 0, "duplicate": 0, "quarantined": 0, "out of scope": 0}
    query = "SELECT outcome, count(*) FROM quality.row_outcome WHERE source = %s GROUP BY outcome"
    for outcome, number in conn.execute(query, (source,)):
        counts[outcome] = number
    return {"ingested": sum(counts.values()), **counts}


def _measure_matches(conn: psycopg.Connection, key: AnswerKey) -> list[Report]:
    rows = conn.execute(
        "SELECT source, entity, row_number, resolved_id FROM quality.entity_match"
        " ORDER BY source, entity, row_number"
    )
    pairs: dict[tuple[str, str], list[tuple[str | None, str | None]]] = {}
    for source, entity, row_number, resolved_id in rows:
        truth = key.get((source, row_number))
        true_id = (truth.aircraft if entity == "aircraft" else truth.part) if truth else None
        pairs.setdefault((source, entity), []).append((resolved_id, true_id))

    results: list[Report] = []
    for (source, entity), found in pairs.items():
        matched = sum(resolved is not None for resolved, _ in found)
        result: Report = {
            "source": source,
            "entity": entity,
            "values": len(found),
            "matched": matched,
            "unresolved": len(found) - matched,
        }
        known = [(resolved, true) for resolved, true in found if true is not None]
        if known:  # the FAA data has no answer key, so its accuracy is unknown
            result |= _score_fields(score_matches(known))
        results.append(result)
    return results


def _score_duplicates(conn: psycopg.Connection, source: str, key: AnswerKey) -> Report:
    """Compare pairs of rows, because the build may keep either copy of a record."""
    found = {
        frozenset(pair)
        for pair in conn.execute(
            "SELECT row_number, kept_row FROM quality.row_outcome"
            " WHERE source = %s AND outcome = 'duplicate'",
            (source,),
        )
    }
    true = {
        frozenset((row, truth.duplicate_of_row))
        for (name, row), truth in key.items()
        if name == source and truth.duplicate_of_row
    }
    score = Score(correct=len(found & true), wrong=len(found - true), missed=len(true - found))
    return _score_fields(score)


def _score_fields(score: Score) -> Report:
    precision, recall = round(score.precision, 4), round(score.recall, 4)
    return asdict(score) | {"precision": precision, "recall": recall}


def _measure_gaps(conn: psycopg.Connection) -> Report:
    """Count the quarantined rows that could make an aircraft look healthier than it is."""
    quarantined = (
        "JOIN quality.row_outcome AS outcome USING (row_number)"
        " WHERE outcome.source = %s AND outcome.outcome = 'quarantined'"
    )
    open_orders = conn.execute(
        f"SELECT count(*) FROM raw.work_orders {quarantined} AND upper(status) IN ('OPEN', 'O')",
        (WORK_ORDERS.name,),
    ).fetchone()
    flight_hours = conn.execute(
        f"SELECT coalesce(sum(hours::numeric), 0) FROM raw.flight_log {quarantined}",
        (FLIGHT_LOG.name,),
    ).fetchone()
    logged = conn.execute("SELECT sum(hours) FROM ops.flight").fetchone()
    assert open_orders and flight_hours and logged  # an aggregate always returns one row
    return {
        "open_work_orders_without_an_aircraft": open_orders[0],
        "flight_hours_without_an_aircraft": float(flight_hours[0]),
        "flight_hours_loaded": float(logged[0]),
    }
