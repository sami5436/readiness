"""Let people act on an open work order: issue a part to it, and finish the repair."""

from uuid import UUID

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from readiness_api.database import Connection, Database, Row
from readiness_api.models import OpenWorkOrder, StockBin

router = APIRouter()


class IssuePart(BaseModel):
    request_id: UUID  # the client makes one per attempt, so sending it twice issues parts once
    bin: str
    quantity: int = Field(gt=0)


@router.get("/work-orders/{number}/stock")
def get_stock_for_order(number: int, db: Database) -> list[StockBin]:
    """List the bins that hold the part this order needs."""
    order = _read_open_order(db, number)
    rows = db.execute(
        "SELECT * FROM app.stock WHERE part_number = %s ORDER BY available DESC, bin",
        (order["part_number"],),
    ).fetchall()
    return [StockBin.model_validate(row) for row in rows]


@router.post("/work-orders/{number}/parts")
def issue_part(number: int, body: IssuePart, db: Database) -> OpenWorkOrder:
    """Move parts from a bin to an open work order."""
    _wait_for_turn(db)
    already_done = db.execute(
        "SELECT 1 FROM app.part_issue WHERE request_id = %s", (body.request_id,)
    ).fetchone()
    order = _read_open_order(db, number)
    if already_done:
        return OpenWorkOrder.model_validate(order)

    stock = db.execute("SELECT * FROM app.stock WHERE bin = %s", (body.bin,)).fetchone()
    if stock is None:
        raise HTTPException(404, f"There is no bin {body.bin}.")
    if order["part_number"] is None or stock["part_number"] != order["part_number"]:
        raise HTTPException(409, f"Bin {body.bin} does not hold the part this order needs.")
    still_needed = order["quantity_needed"] - order["quantity_issued"]
    if still_needed == 0:
        raise HTTPException(409, "Someone already issued every part this order needs.")
    if body.quantity > still_needed:
        raise HTTPException(409, f"This order still needs {still_needed}, not {body.quantity}.")
    if body.quantity > stock["available"]:
        raise HTTPException(409, f"Bin {body.bin} has {stock['available']} left.")

    db.execute(
        "INSERT INTO app.part_issue (request_id, work_order_number, bin, part_number, quantity)"
        " VALUES (%s, %s, %s, %s, %s)",
        (body.request_id, number, body.bin, order["part_number"], body.quantity),
    )
    return OpenWorkOrder.model_validate(_read_open_order(db, number))


@router.post("/work-orders/{number}/complete", status_code=204)
def complete_repair(number: int, db: Database) -> None:
    """Close a repair. The aircraft's status updates by itself, because status is calculated."""
    _wait_for_turn(db)
    order = _read_open_order(db, number)
    if order["stage"] == "in inspection":
        raise HTTPException(409, "Inspections are closed in the maintenance system.")
    if order["stage"] in ("part in stock", "out of stock"):
        raise HTTPException(409, "Issue the parts this repair needs before finishing it.")
    db.execute("INSERT INTO app.repair_completion (work_order_number) VALUES (%s)", (number,))


@router.post("/demo/reset", status_code=204)
def reset_demo(db: Database) -> None:
    """Undo everything people did in the app, so each demo starts from the same data."""
    _wait_for_turn(db)
    db.execute("DELETE FROM app.part_issue")
    db.execute("DELETE FROM app.repair_completion")


def _wait_for_turn(db: Connection) -> None:
    """Let one change run at a time, until its transaction ends.

    Without this, two people could both read "1 left" and both take the last part.
    One lock for the whole squadron is enough for a few changes a minute.
    """
    db.execute("SELECT pg_advisory_xact_lock(hashtext('readiness.actions'))")


def _read_open_order(db: Connection, number: int) -> Row:
    order = db.execute("SELECT * FROM app.open_work_order WHERE number = %s", (number,)).fetchone()
    if order is None:
        raise HTTPException(404, f"Work order {number} is not open.")
    return order
