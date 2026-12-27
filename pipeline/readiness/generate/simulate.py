"""Simulate one squadron's clean history, day by day.

An aircraft only flies on days it is not down, and inspections come due from the
hours it has flown. The sources therefore agree with each other before we corrupt them.
"""

import math
import random
from dataclasses import dataclass, field
from datetime import date, timedelta

from readiness.catalog import Part
from readiness.config import AS_OF, HISTORY_START

FLEET_SIZE = 40
VARIANTS = ("737-700C", "737-800", "737-800ER")
BASES = ("NAS NORTH POINT", "NAS CEDAR BAY")
CONDITIONS = ("LEAKING", "INOPERATIVE", "CRACKED", "WORN", "DAMAGED", "CORRODED", "FAULT")

INSPECTION_INTERVALS = {"100HR": 100, "500HR": 500}

FLY_CHANCE_PER_DAY = 0.35
FAILURE_CHANCE_PER_FLIGHT = 0.14

# Parts that fail often, so the downtime ranking has clear leaders. Others weigh 1.
FAILURE_WEIGHTS = {
    "HYDRAULIC PUMP": 9,
    "BRAKE ASSEMBLY": 7,
    "INTEGRATED DRIVE GENERATOR": 6,
    "MAIN GEAR TIRE": 6,
    "FUEL BOOST PUMP": 5,
    "BLEED AIR REGULATOR": 5,
    "ANTI-SKID VALVE": 4,
    "WEATHER RADAR TRANSCEIVER": 4,
}

# Aircraft with one failure that keeps coming back, for the "recurring failures" question.
CHRONIC_FAILURES = {
    "RD-107": "HYDRAULIC PUMP",
    "RD-119": "INTEGRATED DRIVE GENERATOR",
    "RD-133": "ANTI-SKID VALVE",
}
CHRONIC_SHARE = 0.6


@dataclass
class Aircraft:
    tail: str
    serial: str
    variant: str
    base: str
    delivered_on: date
    baseline_hours: float  # airframe hours on HISTORY_START
    last_inspection_hours: dict[str, float]  # airframe hours at each inspection, on HISTORY_START


@dataclass
class Flight:
    aircraft: Aircraft
    departed_on: date
    departed_at: str
    hours: float


@dataclass
class WorkOrder:
    aircraft: Aircraft
    work_type: str  # REPAIR, 100HR or 500HR
    impact: str  # NMC: not mission capable. PMC: partially mission capable.
    opened_on: date
    closed_on: date | None  # None means still open on AS_OF
    hours_down: float | None  # None while the order is open
    aircraft_hours: float
    part: Part | None = None
    condition: str = ""
    quantity: int = 0
    number: int = 0  # assigned after sorting by date


@dataclass
class StockLine:
    bin: str
    part: Part
    on_hand: int
    unit_cost: float
    counted_on: date


@dataclass
class Squadron:
    aircraft: list[Aircraft] = field(default_factory=list)
    flights: list[Flight] = field(default_factory=list)
    work_orders: list[WorkOrder] = field(default_factory=list)
    stock: list[StockLine] = field(default_factory=list)


def simulate_squadron(rng: random.Random, catalog: list[Part]) -> Squadron:
    squadron = Squadron(aircraft=_make_fleet(rng), stock=_make_stock(rng, catalog))
    for aircraft in squadron.aircraft:
        _simulate_aircraft(rng, aircraft, catalog, squadron)
    squadron.flights.sort(key=lambda f: (f.departed_on, f.departed_at, f.aircraft.tail))
    squadron.work_orders.sort(key=lambda w: (w.opened_on, w.aircraft.tail))
    for number, order in enumerate(squadron.work_orders, start=1):
        order.number = number
    return squadron


def _make_fleet(rng: random.Random) -> list[Aircraft]:
    serials = rng.sample(range(30000, 45000), FLEET_SIZE)
    fleet = []
    for index, serial in enumerate(serials):
        hours = round(rng.uniform(3000, 18000), 1)
        fleet.append(
            Aircraft(
                tail=f"RD-{101 + index}",
                serial=str(serial),
                variant=rng.choice(VARIANTS),
                base=rng.choice(BASES),
                delivered_on=date(rng.randint(2005, 2020), rng.randint(1, 12), rng.randint(1, 28)),
                baseline_hours=hours,
                last_inspection_hours={
                    name: round(hours - rng.uniform(0, interval * 0.9), 1)
                    for name, interval in INSPECTION_INTERVALS.items()
                },
            )
        )
    return fleet


def _make_stock(rng: random.Random, catalog: list[Part]) -> list[StockLine]:
    stock: list[StockLine] = []
    for part in catalog:
        for _ in range(rng.choice((1, 1, 2))):
            stock.append(
                StockLine(
                    bin=f"{rng.choice('ABCDEF')}{len(stock) + 1:03d}",
                    part=part,
                    on_hand=rng.choice((0, 0, 1, 2, 3, 5, 8)),
                    unit_cost=round(rng.uniform(40, 45000), 2),
                    counted_on=AS_OF - timedelta(days=rng.randint(1, 120)),
                )
            )
    return stock


def _simulate_aircraft(
    rng: random.Random, aircraft: Aircraft, catalog: list[Part], squadron: Squadron
) -> None:
    hours = aircraft.baseline_hours
    last_inspection = dict(aircraft.last_inspection_hours)
    flies_again_on = HISTORY_START

    day = HISTORY_START
    while day < AS_OF:
        if day >= flies_again_on:
            due = _inspection_due(rng, hours, last_inspection)
            if due:
                order = _make_order(rng, aircraft, due, "NMC", day, hours, mean_days=2)
                last_inspection[due] = hours
            else:
                order = None
                if rng.random() < FLY_CHANCE_PER_DAY:
                    flight = _make_flight(rng, aircraft, day)
                    squadron.flights.append(flight)
                    hours = round(hours + flight.hours, 1)
                    if rng.random() < FAILURE_CHANCE_PER_FLIGHT:
                        order = _make_repair(rng, aircraft, catalog, day, hours)
            if order:
                squadron.work_orders.append(order)
                if order.impact == "NMC":
                    flies_again_on = (order.closed_on or AS_OF) + timedelta(days=1)
        day += timedelta(days=1)


def _inspection_due(
    rng: random.Random, hours: float, last_inspection: dict[str, float]
) -> str | None:
    # Crews schedule an inspection a few hours before the limit, not exactly on it.
    for name, interval in INSPECTION_INTERVALS.items():
        if hours - last_inspection[name] >= interval - rng.uniform(1, 6):
            return name
    return None


def _make_flight(rng: random.Random, aircraft: Aircraft, day: date) -> Flight:
    departed_at = f"{rng.randint(5, 21):02d}:{rng.randrange(0, 60, 5):02d}"
    return Flight(aircraft, day, departed_at, hours=round(rng.uniform(1.0, 5.5), 1))


def _make_repair(
    rng: random.Random, aircraft: Aircraft, catalog: list[Part], day: date, hours: float
) -> WorkOrder:
    chronic_part = CHRONIC_FAILURES.get(aircraft.tail)
    if chronic_part and rng.random() < CHRONIC_SHARE:
        part = next(p for p in catalog if p.name == chronic_part)
    else:
        weights = [FAILURE_WEIGHTS.get(p.name, 1) for p in catalog]
        part = rng.choices(catalog, weights)[0]
    impact = rng.choices(("NMC", "PMC"), (45, 55))[0]
    order = _make_order(
        rng, aircraft, "REPAIR", impact, day, hours, mean_days=8 if impact == "NMC" else 12
    )
    order.part = part
    order.condition = rng.choice(CONDITIONS)
    order.quantity = rng.choice((1, 1, 1, 2))
    return order


def _make_order(
    rng: random.Random,
    aircraft: Aircraft,
    work_type: str,
    impact: str,
    day: date,
    hours: float,
    mean_days: float,
) -> WorkOrder:
    duration_hours = round(max(4.0, rng.expovariate(1 / mean_days) * 24), 1)
    closes_on = day + timedelta(days=math.ceil(duration_hours / 24))
    is_open = closes_on > AS_OF
    # Only an NMC order grounds the aircraft, so only NMC orders cost downtime.
    hours_down = duration_hours if impact == "NMC" else 0.0
    return WorkOrder(
        aircraft=aircraft,
        work_type=work_type,
        impact=impact,
        opened_on=day,
        closed_on=None if is_open else closes_on,
        hours_down=None if is_open else hours_down,
        aircraft_hours=hours,
    )
