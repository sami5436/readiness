from collections import Counter


def test_the_fleet_has_every_aircraft_with_a_status_and_a_reason(client):
    fleet = client.get("/api/fleet").json()
    assert fleet["as_of"] == "2026-01-15"
    assert Counter(a["status"] for a in fleet["aircraft"]) == {
        "mission capable": 26,
        "degraded": 9,
        "down": 5,
    }
    for aircraft in fleet["aircraft"]:
        has_reason = bool(aircraft["open_work_orders"])
        assert has_reason == (aircraft["status"] != "mission capable"), aircraft["tail"]


def test_the_fleet_admits_the_open_job_it_cannot_place(client):
    assert client.get("/api/fleet").json()["unplaced_open_work_orders"] == 1
    (order,) = client.get("/api/data-gaps").json()["unplaced_open_work_orders"]
    assert order["aircraft_text"] == "RD-10?"


def test_an_aircraft_shows_its_history_hours_and_repeat_failures(client):
    aircraft = client.get("/api/aircraft/RD-119").json()
    assert aircraft["recurring_failures"][0]["part_name"] == "INTEGRATED DRIVE GENERATOR"
    assert len(aircraft["monthly_hours"]) == 12
    opened = [event["opened_on"] for event in aircraft["history"]]
    assert opened == sorted(opened, reverse=True)
    open_numbers = {order["number"] for order in aircraft["open_work_orders"]}
    assert open_numbers.isdisjoint(event["work_order_number"] for event in aircraft["history"])


def test_an_unknown_aircraft_is_a_clear_404(client):
    response = client.get("/api/aircraft/RD-999")
    assert response.status_code == 404
    assert response.json()["detail"] == "There is no aircraft RD-999."


def test_every_way_of_grouping_downtime_has_the_same_total(client, db):
    (expected,) = db.execute(
        "SELECT sum(hours_down) FROM ops.work_order WHERE work_type = 'REPAIR'"
    ).fetchone()
    for by in ("part", "condition", "base"):
        downtime = client.get("/api/downtime", params={"by": by}).json()
        assert downtime["total_hours"] == float(expected), by
        hours = [driver["hours_lost"] for driver in downtime["drivers"]]
        assert hours == sorted(hours, reverse=True)


def test_downtime_rejects_an_unknown_grouping(client):
    assert client.get("/api/downtime", params={"by": "tail; DROP TABLE"}).status_code == 422
