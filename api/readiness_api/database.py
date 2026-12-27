"""Give each request its own database transaction."""

import os
from collections.abc import Iterator
from typing import Annotated, Any

import psycopg
from fastapi import Depends
from psycopg.rows import dict_row

Row = dict[str, Any]
Connection = psycopg.Connection[Row]


def connect() -> Iterator[Connection]:
    """Open a connection for one request. Commit if it succeeds, and roll back if it raises.

    `prepare_threshold=None` turns off prepared statements, which connection poolers such as
    the one in front of the hosted database do not keep between requests.
    """
    url = os.environ.get("DATABASE_URL", "postgresql://localhost:5432/readiness")
    with psycopg.connect(url, row_factory=dict_row, prepare_threshold=None) as conn:
        yield conn


# scope="function" commits before the response is sent, so a client that reads
# straight after a write always sees the write.
Database = Annotated[Connection, Depends(connect, scope="function")]
