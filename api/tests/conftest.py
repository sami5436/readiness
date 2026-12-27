"""Build one real database for the API tests, so they run the same SQL the app runs."""

import os

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg.conninfo import make_conninfo
from readiness.database import migrate
from readiness.ingest.load_raw import ingest_all
from readiness.ingest.make_sample import FAA_SAMPLE
from readiness.load.build import build

from readiness_api.main import app

SERVER = os.environ.get("TEST_DATABASE_URL", "postgresql://localhost:5432/readiness_test")
DATABASE = "readiness_api_test"


@pytest.fixture(scope="session")
def database_url():
    with psycopg.connect(SERVER, autocommit=True) as server:
        server.execute(f"DROP DATABASE IF EXISTS {DATABASE}")
        server.execute(f"CREATE DATABASE {DATABASE}")
    url = make_conninfo(SERVER, dbname=DATABASE)
    with psycopg.connect(url) as conn:
        migrate(conn)
        ingest_all(conn, FAA_SAMPLE)
        build(conn)
    return url


@pytest.fixture
def db(database_url):
    """Direct access to the test database, for checking what the API stored."""
    with psycopg.connect(database_url, autocommit=True) as conn:
        yield conn


@pytest.fixture
def client(database_url, db, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", database_url)
    db.execute("TRUNCATE app.part_issue, app.repair_completion")
    return TestClient(app)
