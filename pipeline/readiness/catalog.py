"""The parts catalog: the one list of real parts that every messy name must resolve to."""

import csv
from dataclasses import dataclass

from readiness.config import DATA_DIR


@dataclass(frozen=True)
class Part:
    part_number: str
    name: str
    ata_chapter: str  # ATA chapters number aircraft systems: 29 is hydraulics, 32 is landing gear.


def load_catalog() -> list[Part]:
    with (DATA_DIR / "part_catalog.csv").open(newline="") as file:
        return [Part(**row) for row in csv.DictReader(file)]
