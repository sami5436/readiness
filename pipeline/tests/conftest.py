import os

import psycopg
import pytest

from readiness.database import migrate


@pytest.fixture
def conn():
    """A connection to a migrated test database. Each test's changes are rolled back."""
    url = os.environ.get("TEST_DATABASE_URL", "postgresql://localhost:5432/readiness_test")
    with psycopg.connect(url) as connection:
        migrate(connection)
        yield connection
        connection.rollback()
