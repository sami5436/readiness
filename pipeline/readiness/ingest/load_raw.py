"""Copy source files into the raw tables."""

import csv
import hashlib
from pathlib import Path

import psycopg
from psycopg import sql

from readiness.config import SYNTHETIC_DIR
from readiness.ingest.sources import FAA_REPORTS, SYNTHETIC_SOURCES, Source


def ingest_all(conn: psycopg.Connection, faa_file: Path) -> dict[str, int]:
    """Load every source and return the number of rows loaded from each."""
    counts = {
        source.name: ingest(conn, source, SYNTHETIC_DIR / f"{source.name}.csv")
        for source in SYNTHETIC_SOURCES
    }
    counts[FAA_REPORTS.name] = ingest(conn, FAA_REPORTS, faa_file)
    return counts


def ingest(conn: psycopg.Connection, source: Source, path: Path) -> int:
    """Replace the raw table's contents with the file's rows."""
    table = sql.Identifier("raw", source.name)
    names = ["row_number", *source.columns.values()]
    if source.fingerprint_except:
        names.append("fingerprint")
    columns = sql.SQL(", ").join(map(sql.Identifier, names))
    conn.execute(sql.SQL("TRUNCATE {}").format(table))

    # "utf-8-sig" also accepts plain UTF-8. The FAA file starts with a byte order mark.
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        missing = source.columns.keys() - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"{path.name} is missing columns: {sorted(missing)}")

        row_number = 0
        copy_sql = sql.SQL("COPY {} ({}) FROM STDIN").format(table, columns)
        with conn.cursor() as cursor, cursor.copy(copy_sql) as copy:
            for row_number, row in enumerate(reader, start=1):
                values = [row_number, *(row[title] for title in source.columns)]
                if source.fingerprint_except:
                    values.append(_fingerprint(row, source.fingerprint_except))
                copy.write_row(values)
    return row_number


def _fingerprint(row: dict[str, str], ignored: frozenset[str]) -> str:
    compared = [value.strip() for title, value in row.items() if title not in ignored]
    return hashlib.sha256("\x1f".join(compared).encode()).hexdigest()
