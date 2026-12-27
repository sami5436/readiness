"""Read an aircraft ID written as a tail number, a side number or a serial number."""

import re
from dataclasses import dataclass
from enum import Enum

TAIL = re.compile(r"(?:RD)?[- #]*(\d{3})")
SERIAL = re.compile(r"(?:S/?N)?\s*(\d{5})")

# Letters that people type in place of digits. The only letters a tail may keep are its "RD".
LOOKALIKE_DIGITS = str.maketrans({"O": "0", "I": "1", "L": "1"})


class IdKind(Enum):
    TAIL = "tail"
    SERIAL = "serial"


@dataclass(frozen=True)
class AircraftId:
    """An ID in standard form. It may still name an aircraft that does not exist."""

    kind: IdKind
    value: str


def parse_aircraft_id(text: str) -> AircraftId | None:
    text = text.upper().strip().translate(LOOKALIKE_DIGITS)
    if match := TAIL.fullmatch(text):
        return AircraftId(IdKind.TAIL, f"RD-{match[1]}")
    if match := SERIAL.fullmatch(text):
        return AircraftId(IdKind.SERIAL, match[1])
    return None
