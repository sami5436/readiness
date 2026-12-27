from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest

# From the committed data: RD-126 is down and needs one fuel boost pump. One is left.
PUMP_ORDER = 769
# RD-132 is down and needs two hydraulic lines.
LINE_ORDER = 759
# RD-105 needs a windshield. None are left.
WINDSHIELD_ORDER = 756
UNIDENTIFIED_PART_ORDER = 768
INSPECTION_ORDER = 775


def bin_with_stock(client, order):
    return client.get(f"/api/work-orders/{order}/stock").json()[0]["bin"]


def issue(client, order, bin_name, quantity=1, request_id=None):
    body = {"request_id": str(request_id or uuid4()), "bin": bin_name, "quantity": quantity}
    return client.post(f"/api/work-orders/{order}/parts", json=body)


def status_of(client, tail):
    fleet = client.get("/api/fleet").json()["aircraft"]
    return next(aircraft["status"] for aircraft in fleet if aircraft["tail"] == tail)


def test_issuing_the_part_and_finishing_the_repair_returns_the_aircraft_to_service(client):
    assert status_of(client, "RD-126") == "down"
    issued = issue(client, PUMP_ORDER, bin_with_stock(client, PUMP_ORDER))
    assert issued.json()["stage"] == "ready to install"
    assert status_of(client, "RD-126") == "down", "a part on the bench does not fix an aircraft"

    assert client.post(f"/api/work-orders/{PUMP_ORDER}/complete").status_code == 204
    assert status_of(client, "RD-126") == "mission capable"
    history = client.get("/api/aircraft/RD-126").json()["history"]
    assert history[0]["work_order_number"] == PUMP_ORDER
    assert history[0]["closed_on"] == "2026-01-15"


def test_a_repeated_request_issues_the_part_once(client, db):
    request_id = uuid4()
    bin_name = bin_with_stock(client, LINE_ORDER)
    for _ in range(2):
        assert issue(client, LINE_ORDER, bin_name, request_id=request_id).status_code == 200
    assert db.execute("SELECT sum(quantity) FROM app.part_issue").fetchone() == (1,)


def test_two_people_cannot_take_the_same_last_part(client, db):
    bin_name = bin_with_stock(client, PUMP_ORDER)
    with ThreadPoolExecutor(8) as pool:
        responses = list(pool.map(lambda _: issue(client, PUMP_ORDER, bin_name), range(8)))
    assert sorted(r.status_code for r in responses) == [200] + [409] * 7
    assert db.execute("SELECT available FROM app.stock WHERE bin = %s", (bin_name,)).fetchone() == (
        0,
    )


@pytest.mark.parametrize(
    ("order", "quantity", "message"),
    [
        (LINE_ORDER, 3, "This order still needs 2, not 3."),
        (WINDSHIELD_ORDER, 1, "has 0 left"),
    ],
    ids=["more than needed", "empty bin"],
)
def test_issue_refuses_an_impossible_quantity(client, order, quantity, message):
    response = issue(client, order, bin_with_stock(client, order), quantity)
    assert response.status_code == 409
    assert message in response.json()["detail"]


def test_issue_explains_when_someone_was_faster(client):
    bin_name = bin_with_stock(client, LINE_ORDER)
    issue(client, LINE_ORDER, bin_name, quantity=2)
    response = issue(client, LINE_ORDER, bin_name)
    assert response.status_code == 409
    assert response.json()["detail"] == "Someone already issued every part this order needs."


def test_issue_refuses_the_wrong_part(client):
    response = issue(client, PUMP_ORDER, bin_with_stock(client, LINE_ORDER))
    assert response.status_code == 409
    assert "does not hold the part" in response.json()["detail"]


def test_a_repair_cannot_finish_without_its_parts(client):
    assert client.post(f"/api/work-orders/{PUMP_ORDER}/complete").status_code == 409


def test_an_inspection_is_not_closed_here(client):
    assert client.post(f"/api/work-orders/{INSPECTION_ORDER}/complete").status_code == 409


def test_a_repair_with_an_unidentified_part_can_still_be_finished(client):
    url = f"/api/work-orders/{UNIDENTIFIED_PART_ORDER}/complete"
    assert client.post(url).status_code == 204
    assert client.post(url).status_code == 404, "it is no longer open"


def test_reset_restores_the_starting_data(client):
    before = client.get("/api/fleet").json()
    client.post(f"/api/work-orders/{UNIDENTIFIED_PART_ORDER}/complete")
    assert client.get("/api/fleet").json() != before
    assert client.post("/api/demo/reset").status_code == 204
    assert client.get("/api/fleet").json() == before
