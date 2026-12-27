"""Read numbers, times and coded values."""

import re
from datetime import time
from decimal import Decimal, InvalidOperation

IMPACTS = {"NMC": "NMC", "N": "NMC", "PMC": "PMC", "P": "PMC"}
OPEN_STATUSES = {"OPEN": True, "O": True, "CLOSED": False, "C": False}
REPAIR_WORDS = {"REPAIR", "RPR", "UNSCHED"}

# The first word found in the text decides the condition, so the order matters.
CONDITION_WORDS = (
    ("LEAK", "LEAKING"),
    ("CRACK", "CRACKED"),
    ("CORRO", "CORRODED"),
    ("INOP", "INOPERATIVE"),
    ("WON'T RUN", "INOPERATIVE"),
    ("FAILED", "INOPERATIVE"),
    ("FAULT", "FAULT"),
    ("MALFUNCTION", "FAULT"),
    ("WORN", "WORN"),
    ("DAMAGE", "DAMAGED"),
    ("DMG", "DAMAGED"),
    ("DENT", "DAMAGED"),
    ("GOUGE", "DAMAGED"),
    ("BROKEN", "DAMAGED"),
)


def parse_number(text: str) -> Decimal | None:
    """Read "17,028.7" or "$33,330.85". Decimal keeps tenths exact when hours are summed."""
    try:
        return Decimal(text.strip().removeprefix("$").replace(",", ""))
    except InvalidOperation:
        return None


def parse_time(text: str) -> time | None:
    match = re.fullmatch(r"(\d\d):?(\d\d)", text.strip())
    if not match or int(match[1]) > 23 or int(match[2]) > 59:
        return None
    return time(int(match[1]), int(match[2]))


def parse_impact(text: str) -> str | None:
    return IMPACTS.get(text.strip().upper())


def parse_is_open(text: str) -> bool | None:
    return OPEN_STATUSES.get(text.strip().upper())


def parse_work_type(text: str) -> str | None:
    """Return REPAIR, 100HR or 500HR."""
    text = text.strip().upper()
    if text in REPAIR_WORDS:
        return "REPAIR"
    match = re.search(r"\b(100|500)", text)
    return f"{match[1]}HR" if match else None


def parse_work_order_number(text: str) -> int | None:
    """Read "WO-00123" and "wo123" as the same order."""
    match = re.fullmatch(r"WO-?0*(\d+)", text.strip().upper())
    return int(match[1]) if match else None


def parse_condition(text: str) -> str | None:
    """Group free text into a short list of conditions. Unlisted text becomes OTHER."""
    text = text.strip().upper()
    if not text:
        return None
    return next((name for word, name in CONDITION_WORDS if word in text), "OTHER")
