"""Corrupt single values the way real systems and tired people do."""

import random
from datetime import date

from readiness.catalog import Part
from readiness.generate.part_variants import SHORTHAND, VAGUE
from readiness.generate.simulate import Aircraft


def messy_part_name(rng: random.Random, part: Part) -> str:
    if rng.random() < 0.04:
        return rng.choice(VAGUE)
    if rng.random() < 0.45 and part.name in SHORTHAND:
        text = rng.choice(SHORTHAND[part.name])
    else:
        text = rng.choice((part.name, part.name.lower(), part.name.title()))
    if rng.random() < 0.15:
        text = add_typo(rng, text)
    if rng.random() < 0.10:
        text = rng.choice(("LH ", "RH ", "#1 ", "no. 2 ")) + text
    return text


def add_typo(rng: random.Random, text: str) -> str:
    """Drop, double or swap one letter. Short codes such as "IDG" stay readable."""
    if len(text) < 6:
        return text
    i = rng.randrange(1, len(text) - 1)
    kind = rng.choice(("drop", "double", "swap"))
    if kind == "drop":
        return text[:i] + text[i + 1 :]
    if kind == "double":
        return text[:i] + text[i] + text[i:]
    return text[: i - 1] + text[i] + text[i - 1] + text[i + 1 :]


def maintenance_aircraft_id(rng: random.Random, aircraft: Aircraft) -> str:
    """The maintenance system takes tails in any style, and sometimes the serial number."""
    number = aircraft.tail.removeprefix("RD-")
    roll = rng.random()
    if roll < 0.60:
        return aircraft.tail
    if roll < 0.80:
        return rng.choice((f"RD{number}", f"rd-{number}", f"RD {number}", f" RD-{number} "))
    if roll < 0.94:
        return rng.choice((aircraft.serial, f"S/N {aircraft.serial}", f"SN{aircraft.serial}"))
    if roll < 0.97:
        return f"RD-{number}".replace("0", "O").replace("11", "1l")
    return rng.choice(("", "UNK", f"RD-{number[:2]}?", "RD-1"))


def flight_log_aircraft_id(rng: random.Random, aircraft: Aircraft) -> str:
    """Flight operations writes the short side number. A few entries name no real aircraft."""
    number = aircraft.tail.removeprefix("RD-")
    roll = rng.random()
    if roll < 0.85:
        return number
    if roll < 0.99:
        return rng.choice((aircraft.tail, f"RD{number}", f"#{number}"))
    return rng.choice(("", f"9{number[1:]}"))


def maintenance_date(rng: random.Random, value: date | None) -> str:
    """The maintenance system writes slash dates month first."""
    if value is None:
        return ""
    style = rng.choices(("%Y-%m-%d", "%m/%d/%Y", "%d-%b-%y", "%Y%m%d"), (45, 35, 15, 5))[0]
    return value.strftime(style)


def flight_log_date(rng: random.Random, value: date) -> str:
    """Flight operations writes slash dates day first, unlike maintenance."""
    style = rng.choices(("%d/%m/%Y", "%Y-%m-%d", "%d %b %Y"), (45, 35, 20))[0]
    return value.strftime(style)


def messy_part_number(rng: random.Random, part: Part) -> str:
    roll = rng.random()
    if roll < 0.60:
        return part.part_number
    if roll < 0.80:
        return part.part_number.replace("-", "")
    if roll < 0.92:
        return part.part_number.replace("-", " ")
    return ""


def maybe_blank(rng: random.Random, value: str, chance: float) -> str:
    return "" if rng.random() < chance else value
