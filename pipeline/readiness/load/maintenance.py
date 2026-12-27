"""Load work orders, and the failures, part requests and inspections they describe."""

from datetime import timedelta
from decimal import Decimal

import psycopg

from readiness.clean.duplicates import remove_duplicates
from readiness.clean.records import WorkOrder, clean_work_order
from readiness.ingest.sources import WORK_ORDERS
from readiness.load.ledger import Ledger
from readiness.load.table import insert_rows, read_raw, slash_order
from readiness.resolve.aircraft_matcher import AircraftMatcher
from readiness.resolve.part_matcher import PartMatcher

Row = dict[str, object]


def load_work_orders(
    conn: psycopg.Connection, ledger: Ledger, aircraft: AircraftMatcher, parts: PartMatcher
) -> None:
    source = WORK_ORDERS.name
    raw = read_raw(conn, WORK_ORDERS)
    date_order = slash_order(raw, "opened", "closed")
    orders = [clean_work_order(number, row, date_order) for number, row in raw.items()]
    unique = remove_duplicates(orders, key=lambda order: order.number)
    ledger.duplicates(source, unique.duplicate_of)

    work_orders: list[Row] = []
    failures: list[Row] = []
    part_requests: list[Row] = []
    inspections: list[Row] = []
    for order in unique.kept:
        row_number = order.row_number
        aircraft_match = aircraft.match(order.aircraft)
        ledger.aircraft_match(source, row_number, raw[row_number]["acft"], aircraft_match)
        tail = aircraft_match.resolved_id

        part_number = None
        if order.work_type == "REPAIR":
            part_match = parts.match(order.part_text, order.ata_chapter)
            ledger.part_match(source, row_number, order.part_text, order.ata_chapter, part_match)
            part_number = part_match.resolved_id

        problem = _find_problem(order, tail)
        if problem:
            ledger.quarantined(source, row_number, problem)
            continue

        ledger.loaded(source, row_number)
        work_orders.append(_work_order_row(order, tail))
        if order.work_type == "REPAIR":
            failures.append(_failure_row(order, tail, part_number))
            if part_number and order.quantity:
                part_requests.append(
                    {
                        "work_order_number": order.number,
                        "part_number": part_number,
                        "quantity_needed": order.quantity,
                    }
                )
        elif not order.is_open and order.aircraft_hours is not None:
            inspections.append(
                {
                    "tail": tail,
                    "type": order.work_type,
                    "aircraft_hours": order.aircraft_hours,
                    "completed_on": order.closed_on,
                    "work_order_number": order.number,
                }
            )

    insert_rows(conn, "ops.work_order", work_orders)
    insert_rows(conn, "ops.failure", failures)
    insert_rows(conn, "ops.work_order_part", part_requests)
    insert_rows(conn, "ops.inspection", inspections)


def _find_problem(order: WorkOrder, tail: str | None) -> str | None:
    """Say why an order cannot be used, or return None when it can."""
    if tail is None:
        return "unknown aircraft"
    if order.opened_on is None:
        return "no opened date"
    if None in (order.number, order.work_type, order.impact, order.is_open):
        return "unreadable number, type, impact or status"
    return None


def _work_order_row(order: WorkOrder, tail: str | None) -> Row:
    hours_down, is_estimate = hours_down_or_estimate(order)
    return {
        "number": order.number,
        "tail": tail,
        "work_type": order.work_type,
        "impact": order.impact,
        "is_open": order.is_open,
        "opened_on": order.opened_on,
        "closed_on": order.closed_on,
        "hours_down": hours_down,
        "hours_down_is_estimate": is_estimate,
        "aircraft_hours": order.aircraft_hours,
    }


def _failure_row(order: WorkOrder, tail: str | None, part_number: str | None) -> Row:
    return {
        "source": "squadron",
        "tail": tail,
        "work_order_number": order.number,
        "part_number": part_number,
        "part_text": order.part_text,
        "ata_chapter": order.ata_chapter,
        "condition": order.condition,
        "occurred_on": order.opened_on,
    }


def hours_down_or_estimate(order: WorkOrder) -> tuple[Decimal | None, bool]:
    """Return the downtime, and whether it is an estimate from the dates."""
    if order.is_open or order.hours_down is not None:
        return order.hours_down, False
    if order.impact == "PMC":
        return Decimal(0), False  # the aircraft could still fly
    if order.opened_on and order.closed_on:
        return Decimal((order.closed_on - order.opened_on) // timedelta(hours=1)), True
    return None, False
