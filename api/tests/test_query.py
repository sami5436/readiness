import psycopg
import pytest

from readiness_api import query
from readiness_api.query import MAX_ROWS, QueryRefused, run


@pytest.fixture(autouse=True)
def use_test_database(client):
    """Point the API at the test database."""


def test_a_query_returns_its_columns_and_rows_in_order():
    table = run("SELECT status, count(*) AS total FROM ask.aircraft GROUP BY status ORDER BY 2;")
    assert table.columns == ["status", "total"]
    assert table.rows == [["down", 5], ["degraded", 9], ["mission capable", 26]]


def test_two_columns_with_one_name_both_survive():
    assert run("SELECT count(*), max(total_hours) AS count FROM ask.aircraft").columns == [
        "count",
        "count",
    ]


def test_a_long_answer_is_cut_and_says_so():
    table = run("SELECT * FROM ask.flight")
    assert len(table.rows) == MAX_ROWS
    assert table.truncated


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT pg_advisory_lock(1)",
        "SELECT PG_SLEEP (10)",
        "SELECT pg_catalog.set_config('role', 'postgres', false)",
        "SELECT set_config/**/('role', 'postgres', false)",
        "SELECT \"set_config\"('role', 'postgres', false)",
        "SELECT E'\\'', set_config('role', 'postgres', false), ''",
        "SELECT 'it''s', repeat('x', 1000000000)",
        "SELECT * FROM query_to_xml('DELETE FROM ops.flight', true, true, '')",
        "SELECT 1; DELETE FROM app.part_issue",
        "SELECT 1 -- a comment",
        "DELETE FROM app.part_issue",
        "WITH gone AS (DELETE FROM app.part_issue RETURNING *) SELECT * FROM gone",
        "SELECT * FROM app.part_issue",
        "SELECT * FROM ops.flight",
        "SELECT no_such_column FROM ask.aircraft",
    ],
)
def test_anything_but_a_plain_read_of_the_views_is_refused(sql):
    with pytest.raises(QueryRefused):
        run(sql)


def test_the_database_refuses_a_write_even_if_the_check_is_fooled(monkeypatch, db):
    monkeypatch.setattr(query, "check", lambda sql: sql)
    before = db.execute("SELECT count(*) FROM ops.flight").fetchone()
    for sql in (
        "SELECT 1) AS a; DELETE FROM ops.flight; SELECT (SELECT 1",
        "SELECT query_to_xml('DELETE FROM ops.flight', true, true, '')",
        "SELECT set_config('transaction_read_only', 'off', true)",
    ):
        with pytest.raises(QueryRefused):
            run(sql)
    assert db.execute("SELECT count(*) FROM ops.flight").fetchone() == before


def test_a_slow_query_is_stopped(monkeypatch):
    monkeypatch.setattr(query, "TIMEOUT", "50ms")
    with pytest.raises(QueryRefused, match="timeout"):
        run("SELECT count(*) FROM ask.flight AS a, ask.flight AS b, ask.flight AS c")


def test_every_view_and_its_status_words_are_described(db):
    undescribed = db.execute(
        "SELECT relname FROM pg_class WHERE relnamespace = 'ask'::regnamespace"
        " AND obj_description(oid, 'pg_class') IS NULL"
    ).fetchall()
    assert undescribed == []


def test_repairs_agree_with_the_downtime_page(client, db: psycopg.Connection):
    ((hours,),) = run("SELECT sum(hours_down) FROM ask.repair").rows
    assert hours == client.get("/api/downtime").json()["total_hours"]
