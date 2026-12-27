"""Small helpers to read raw rows and write final ones."""

from collections.abc import Mapping, Sequence

import psycopg
from psycopg import sql
from psycopg.rows import dict_row

from readiness.clean.dates import SlashOrder, infer_slash_order
from readiness.ingest.sources import Source

RawRows = dict[int, dict[str, str]]  # row number -> column name -> text


def read_raw(conn: psycopg.Connection, source: Source) -> RawRows:
    query = sql.SQL("SELECT * FROM {} ORDER BY row_number").format(
        sql.Identifier("raw", source.name)
    )
    with conn.cursor(row_factory=dict_row) as cursor:
        return {row.pop("row_number"): row for row in cursor.execute(query)}


def slash_order(raw: RawRows, *date_columns: str) -> SlashOrder | None:
    return infer_slash_order(row[column] for row in raw.values() for column in date_columns)


def insert_rows(conn: psycopg.Connection, table: str, rows: Sequence[Mapping[str, object]]) -> None:
    """Insert rows with COPY, which is much faster than one INSERT per row.

    Every row must have the same keys as the first one. The keys are the column names.
    """
    if not rows:
        return
    columns = list(rows[0])
    copy_sql = sql.SQL("COPY {} ({}) FROM STDIN").format(
        sql.Identifier(*table.split(".")), sql.SQL(", ").join(map(sql.Identifier, columns))
    )
    with conn.cursor() as cursor, cursor.copy(copy_sql) as copy:
        for row in rows:
            copy.write_row([row[column] for column in columns])
