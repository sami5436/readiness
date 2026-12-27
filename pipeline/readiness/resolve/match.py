"""The result of trying to match one value."""

from dataclasses import dataclass
from enum import Enum


class Method(Enum):
    TAIL = "tail number"
    SERIAL = "serial number"
    PART_NUMBER = "part number"
    NAME = "catalog name"
    ALIAS = "known alias"
    FUZZY = "similar spelling"
    UNRESOLVED = "unresolved"


@dataclass(frozen=True)
class Match:
    resolved_id: str | None  # a tail number or a part number, or None when unresolved
    method: Method
    score: float  # 100 for an exact match. For an unresolved name, the best score seen.


def exact(resolved_id: str, method: Method) -> Match:
    return Match(resolved_id, method, 100.0)
