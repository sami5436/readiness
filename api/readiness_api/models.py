"""The shape of every response. The web app's TypeScript types are generated from these."""

from datetime import date
from typing import Literal

from pydantic import BaseModel

Status = Literal["mission capable", "degraded", "down"]
Impact = Literal["NMC", "PMC"]
Stage = Literal[
    "in inspection", "part not identified", "ready to install", "part in stock", "out of stock"
]


class OpenWorkOrder(BaseModel):
    number: int
    tail: str
    work_type: str
    impact: Impact
    opened_on: date
    days_open: int
    part_text: str | None  # the name as the mechanic wrote it
    part_number: str | None
    part_name: str | None
    condition: str | None
    quantity_needed: int
    quantity_issued: int
    quantity_available: int
    stage: Stage


class InspectionDue(BaseModel):
    type: str
    hours_left: float


class AircraftSummary(BaseModel):
    tail: str
    variant: str
    base: str
    status: Status
    total_hours: float
    next_inspection: InspectionDue | None
    open_work_orders: list[OpenWorkOrder]


class Fleet(BaseModel):
    as_of: date
    aircraft: list[AircraftSummary]
    unplaced_open_work_orders: int  # open jobs whose aircraft ID nobody could read


class HistoryEvent(BaseModel):
    kind: Literal["repair", "inspection"]
    work_order_number: int
    title: str
    condition: str | None
    impact: Impact
    opened_on: date
    closed_on: date | None
    hours_down: float | None
    hours_down_is_estimate: bool


class MonthlyHours(BaseModel):
    month: date
    hours: float


class RecurringFailure(BaseModel):
    tail: str
    part_number: str
    part_name: str
    failures: int
    hours_lost: float
    last_failed_on: date


class AircraftDetail(AircraftSummary):
    as_of: date
    serial: str
    delivered_on: date | None
    inspections: list[InspectionDue]
    history: list[HistoryEvent]
    monthly_hours: list[MonthlyHours]
    recurring_failures: list[RecurringFailure]


class DowntimeDriver(BaseModel):
    label: str
    hours_lost: float
    work_orders: int
    aircraft: int


class Downtime(BaseModel):
    total_hours: float
    drivers: list[DowntimeDriver]
    recurring_failures: list[RecurringFailure]


class UnplacedWorkOrder(BaseModel):
    work_order: str
    aircraft_text: str
    part_text: str
    impact: str
    opened: str


class UnresolvedName(BaseModel):
    text: str
    times_seen: int


class DataGaps(BaseModel):
    unplaced_open_work_orders: list[UnplacedWorkOrder]
    unplaced_flights: int
    unplaced_flight_hours: float
    loaded_flight_hours: float
    unresolved_part_names: list[UnresolvedName]
    estimated_downtime_orders: int
    unknown_downtime_orders: int


class StockBin(BaseModel):
    bin: str
    part_number: str
    available: int
    counted_on: date | None


class Answer(BaseModel):
    question: str
    note: str  # what the query counts, or why the records cannot answer
    sql: str | None  # missing when the records cannot answer
    columns: list[str]
    rows: list[list[str | int | float | bool | None]]
    truncated: bool
