"""Match a cleaned aircraft ID to an aircraft on the roster."""

from collections.abc import Mapping

from readiness.clean.aircraft_id import AircraftId, IdKind
from readiness.resolve.match import Match, Method, exact

UNRESOLVED = Match(None, Method.UNRESOLVED, 0.0)


class AircraftMatcher:
    def __init__(self, tail_by_serial: Mapping[str, str]) -> None:
        self._tail_by_serial = tail_by_serial
        self._tails = set(tail_by_serial.values())

    def match(self, aircraft_id: AircraftId | None) -> Match:
        """IDs match exactly or not at all. RD-107 and RD-108 are one digit apart, so a
        similar ID is usually a different aircraft."""
        if aircraft_id is None:
            return UNRESOLVED
        if aircraft_id.kind is IdKind.TAIL:
            known = aircraft_id.value in self._tails
            return exact(aircraft_id.value, Method.TAIL) if known else UNRESOLVED
        tail = self._tail_by_serial.get(aircraft_id.value)
        return exact(tail, Method.SERIAL) if tail else UNRESOLVED
