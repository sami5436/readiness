import csv

import pytest

from readiness.config import SYNTHETIC_DIR
from readiness.database import migrate
from readiness.ingest.load_raw import ingest, ingest_all
from readiness.ingest.make_sample import FAA_SAMPLE
from readiness.ingest.sources import ALL_SOURCES, FAA_REPORTS, FLIGHT_LOG


def rows_in_file(source):
    path = FAA_SAMPLE if source is FAA_REPORTS else SYNTHETIC_DIR / f"{source.name}.csv"
    with path.open(newline="") as file:
        return list(csv.DictReader(file))


def test_raw_tables_hold_exactly_what_the_files_hold(conn):
    ingest_all(conn, FAA_SAMPLE)
    for source in ALL_SOURCES:
        columns = ", ".join(source.columns.values())
        stored = conn.execute(f"SELECT {columns} FROM raw.{source.name} ORDER BY row_number")
        expected = [tuple(row[title] for title in source.columns) for row in rows_in_file(source)]
        assert stored.fetchall() == expected, source.name


def test_ingesting_twice_does_not_double_the_rows(conn):
    assert ingest_all(conn, FAA_SAMPLE) == ingest_all(conn, FAA_SAMPLE)
    (count,) = conn.execute("SELECT count(*) FROM raw.flight_log").fetchone()
    assert count == len(rows_in_file(FLIGHT_LOG))


def test_a_renamed_column_stops_the_load(conn, tmp_path):
    path = tmp_path / "flight_log.csv"
    path.write_text("Date,Dep,Aircraft,Hours\n2025-01-01,0800,101,2.0\n")
    with pytest.raises(ValueError, match="Acft"):
        ingest(conn, FLIGHT_LOG, path)


def test_each_migration_runs_once(conn):
    assert migrate(conn) == []
