"""Load the roster and the flight log."""

import psycopg

from readiness.clean.duplicates import remove_duplicates
from readiness.clean.records import Flight, clean_flight, clean_roster_entry
from readiness.ingest.sources import FLEET_ROSTER, FLIGHT_LOG
from readiness.load.ledger import Ledger
from readiness.load.table import insert_rows, read_raw, slash_order
from readiness.resolve.aircraft_matcher import AircraftMatcher


def load_roster(conn: psycopg.Connection, ledger: Ledger) -> AircraftMatcher:
    """Load the aircraft, and return a matcher that knows them."""
    source = FLEET_ROSTER.name
    raw = read_raw(conn, FLEET_ROSTER)
    order = slash_order(raw, "delivered", "hrs_as_of")
    entries = [clean_roster_entry(number, row, order) for number, row in raw.items()]
    unique = remove_duplicates(entries, key=lambda entry: entry.aircraft)
    ledger.duplicates(source, unique.duplicate_of)

    aircraft = []
    inspections = []
    for entry in unique.kept:
        if entry.aircraft is None or entry.baseline_hours is None or entry.baseline_on is None:
            ledger.quarantined(source, entry.row_number, "no tail number or baseline hours")
            continue
        ledger.loaded(source, entry.row_number)
        tail = entry.aircraft.value
        aircraft.append(
            {
                "tail": tail,
                "serial": entry.serial,
                "variant": entry.variant,
                "base": entry.base,
                "delivered_on": entry.delivered_on,
                "baseline_hours": entry.baseline_hours,
                "baseline_on": entry.baseline_on,
            }
        )
        for code, hours in (("100HR", entry.last_100hr_at), ("500HR", entry.last_500hr_at)):
            if hours is not None:
                inspections.append({"tail": tail, "type": code, "aircraft_hours": hours})

    insert_rows(conn, "ops.aircraft", aircraft)
    insert_rows(conn, "ops.inspection", inspections)
    return AircraftMatcher({str(row["serial"]): str(row["tail"]) for row in aircraft})


def load_flights(conn: psycopg.Connection, ledger: Ledger, aircraft: AircraftMatcher) -> None:
    source = FLIGHT_LOG.name
    raw = read_raw(conn, FLIGHT_LOG)
    order = slash_order(raw, "date")
    flights = [clean_flight(number, row, order) for number, row in raw.items()]
    unique = remove_duplicates(flights, key=_flight_key)
    ledger.duplicates(source, unique.duplicate_of)

    rows = []
    for flight in unique.kept:
        number = flight.row_number
        match = aircraft.match(flight.aircraft)
        ledger.aircraft_match(source, number, raw[number]["acft"], match)
        if match.resolved_id is None:
            ledger.quarantined(source, number, "unknown aircraft")
        elif flight.flown_on is None or flight.departed_at is None or flight.hours is None:
            ledger.quarantined(source, number, "no date, time or hours")
        else:
            ledger.loaded(source, number)
            rows.append(
                {
                    "tail": match.resolved_id,
                    "flown_on": flight.flown_on,
                    "departed_at": flight.departed_at,
                    "hours": flight.hours,
                }
            )
    insert_rows(conn, "ops.flight", rows)


def _flight_key(flight: Flight) -> tuple[object, ...] | None:
    key = (flight.aircraft, flight.flown_on, flight.departed_at)
    return None if None in key else key
