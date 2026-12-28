import json

import httpx2
import pytest

from readiness_api import model

COUNT_DOWN = "SELECT count(*) AS grounded FROM ask.aircraft WHERE status = 'down'"


@pytest.fixture
def replies(client, db, monkeypatch):
    """Stand in for the model. Tests add its replies, and `asked` records what it was sent."""
    db.execute("TRUNCATE app.saved_question")
    queue: list[str] = []
    queue_asked: list[list[dict[str, str]]] = []

    def complete(messages, schema):
        queue_asked.append(list(messages))
        return queue.pop(0)

    monkeypatch.setattr(model, "complete", complete)
    return queue, queue_asked


def plan(sql, note="Counts aircraft."):
    return json.dumps({"sql": sql, "note": note})


def ask(client, question="How many aircraft are grounded?"):
    return client.post("/api/questions", json={"question": question})


def test_an_answer_carries_the_numbers_and_the_query(client, replies):
    replies[0].append(plan(COUNT_DOWN))
    body = ask(client).json()
    assert (body["columns"], body["rows"]) == (["grounded"], [[5]])
    assert body["sql"] == COUNT_DOWN


def test_asking_again_skips_the_model_but_reads_current_data(client, replies):
    queue, asked = replies
    queue.append(plan("SELECT count(*) AS open FROM ask.open_work_order"))
    (before,) = ask(client).json()["rows"][0]
    # Work order 752 needs one part. Fix it, then ask in different capitals.
    (stock, *_) = client.get("/api/work-orders/752/stock").json()
    client.post(
        "/api/work-orders/752/parts",
        json={
            "request_id": "00000000-0000-4000-8000-000000000001",
            "bin": stock["bin"],
            "quantity": 1,
        },
    )
    assert client.post("/api/work-orders/752/complete").status_code == 204
    assert ask(client, "how many aircraft  are GROUNDED").json()["rows"] == [[before - 1]]
    assert len(asked) == 1


def test_the_model_gets_one_chance_to_fix_a_broken_query(client, replies):
    queue, asked = replies
    queue += [plan("SELECT nope FROM ask.aircraft"), plan(COUNT_DOWN)]
    assert ask(client).json()["rows"] == [[5]]
    assert 'column "nope" does not exist' in asked[1][-1]["content"]


def test_two_broken_queries_give_a_plain_refusal(client, replies):
    replies[0].extend([plan("DELETE FROM ops.flight"), "not json"])
    response = ask(client)
    assert response.status_code == 422
    assert "another way" in response.json()["detail"]


def test_a_question_the_records_cannot_answer_says_why(client, replies):
    replies[0].append(plan(None, "The records do not name pilots."))
    body = ask(client, "Who flew RD-117 yesterday?").json()
    assert body["sql"] is None
    assert body["rows"] == []
    assert body["note"] == "The records do not name pilots."


def test_the_model_is_told_the_date_and_every_view(client, replies, db):
    queue, asked = replies
    queue.append(plan(COUNT_DOWN))
    ask(client)
    instructions = asked[0][0]["content"]
    assert "Today is 2026-01-15" in instructions
    for (view,) in db.execute("SELECT viewname FROM pg_views WHERE schemaname = 'ask'"):
        assert f"ask.{view}: " in instructions


def test_a_missing_key_is_explained(client, db, monkeypatch):
    db.execute("TRUNCATE app.saved_question")
    monkeypatch.delenv("MODEL_API_KEY", raising=False)
    response = ask(client)
    assert response.status_code == 503
    assert "not connected" in response.json()["detail"]


@pytest.mark.parametrize(
    ("status", "words"), [(429, "limit is used up"), (500, "could not answer")]
)
def test_a_provider_problem_is_explained_without_its_details(
    client, db, monkeypatch, status, words
):
    db.execute("TRUNCATE app.saved_question")
    monkeypatch.setenv("MODEL_API_KEY", "test")
    request = httpx2.Request("POST", "https://model.test")
    monkeypatch.setattr(
        httpx2, "post", lambda *_, **__: httpx2.Response(status, text="secret", request=request)
    )
    response = ask(client)
    assert response.status_code == 503
    assert words in response.json()["detail"]
    assert "secret" not in response.text
