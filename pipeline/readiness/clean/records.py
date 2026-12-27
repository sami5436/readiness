"""The clean form of a row from each source, and how to build it from raw text."""

import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, time
from decimal import Decimal

from readiness.clean.aircraft_id import AircraftId, parse_aircraft_id
from readiness.clean.dates import SlashOrder, parse_date
from readiness.clean.values import (
    parse_condition,
    parse_impact,
    parse_is_open,
    parse_number,
    parse_time,
    parse_work_order_number,
    parse_work_type,
)

RawRow = Mapping[str, str]

# FAA model codes drop the dash: 7378H4 is a 737-8H4. A bare 7378 or 7378200 is a 737 MAX,
# which shares few systems with the squadron's aircraft.
FLEET_MODEL = re.compile(r"737[789](?!200$).+")


@dataclass(frozen=True)
class RosterEntry:
    row_number: int
    aircraft: AircraftId | None
    serial: str
    variant: str
    base: str
    delivered_on: date | None
    baseline_hours: Decimal | None
    baseline_on: date | None
    last_100hr_at: Decimal | None
    last_500hr_at: Decimal | None


@dataclass(frozen=True)
class WorkOrder:
    row_number: int
    number: int | None
    aircraft: AircraftId | None
    work_type: str | None
    impact: str | None
    is_open: bool | None
    opened_on: date | None
    closed_on: date | None
    ata_chapter: str | None
    part_text: str
    quantity: Decimal | None
    condition: str | None
    hours_down: Decimal | None
    aircraft_hours: Decimal | None


@dataclass(frozen=True)
class StockLine:
    row_number: int
    bin: str
    part_number: str
    description: str
    on_hand: Decimal | None
    unit_cost: Decimal | None
    counted_on: date | None


@dataclass(frozen=True)
class Flight:
    row_number: int
    aircraft: AircraftId | None
    flown_on: date | None
    departed_at: time | None
    hours: Decimal | None


@dataclass(frozen=True)
class FaaReport:
    row_number: int
    control_number: str
    occurred_on: date | None
    ata_chapter: str
    is_fleet_model: bool
    aircraft_model: str
    part_text: str
    condition: str | None
    description: str
    fingerprint: str


def clean_roster_entry(row_number: int, row: RawRow, order: SlashOrder | None) -> RosterEntry:
    return RosterEntry(
        row_number=row_number,
        aircraft=parse_aircraft_id(row["tail_no"]),
        serial=row["serial"].strip(),
        variant=row["type"].strip().replace(" ", "-"),
        base=row["base"].strip().upper(),
        delivered_on=parse_date(row["delivered"], order),
        baseline_hours=parse_number(row["airframe_hrs"]),
        baseline_on=parse_date(row["hrs_as_of"], order),
        last_100hr_at=parse_number(row["last_100hr_at"]),
        last_500hr_at=parse_number(row["last_500hr_at"]),
    )


def clean_work_order(row_number: int, row: RawRow, order: SlashOrder | None) -> WorkOrder:
    return WorkOrder(
        row_number=row_number,
        number=parse_work_order_number(row["wo"]),
        aircraft=parse_aircraft_id(row["acft"]),
        work_type=parse_work_type(row["type"]),
        impact=parse_impact(row["impact"]),
        is_open=parse_is_open(row["status"]),
        opened_on=parse_date(row["opened"], order),
        closed_on=parse_date(row["closed"], order),
        ata_chapter=row["ata"].strip() or None,
        part_text=row["part"].strip(),
        quantity=parse_number(row["qty"]),
        condition=parse_condition(row["condition"]),
        hours_down=parse_number(row["hours_down"]),
        aircraft_hours=parse_number(row["acft_hrs"]),
    )


def clean_stock_line(row_number: int, row: RawRow, order: SlashOrder | None) -> StockLine:
    return StockLine(
        row_number=row_number,
        bin=row["bin"].strip().upper(),
        part_number=row["part_number"].strip(),
        description=row["description"].strip(),
        on_hand=parse_number(row["on_hand"]),
        unit_cost=parse_number(row["unit_cost"]),
        counted_on=parse_date(row["counted"], order),
    )


def clean_flight(row_number: int, row: RawRow, order: SlashOrder | None) -> Flight:
    return Flight(
        row_number=row_number,
        aircraft=parse_aircraft_id(row["acft"]),
        flown_on=parse_date(row["date"], order),
        departed_at=parse_time(row["dep"]),
        hours=parse_number(row["hours"]),
    )


def clean_faa_report(row_number: int, row: RawRow, order: SlashOrder | None) -> FaaReport:
    make, model = row["aircraft_make"].strip(), row["aircraft_model"].strip()
    return FaaReport(
        row_number=row_number,
        control_number=row["control_number"].strip(),
        occurred_on=parse_date(row["difficulty_date"], order),
        ata_chapter=row["jasc_code"].strip()[:2],
        is_fleet_model=make == "BOEING" and FLEET_MODEL.fullmatch(model) is not None,
        aircraft_model=model,
        part_text=row["part_name"].strip(),
        condition=parse_condition(row["part_condition"]),
        description=row["discrepancy"].strip(),
        fingerprint=row["fingerprint"],
    )
