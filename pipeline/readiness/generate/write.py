"""Write the simulated squadron as four messy CSV files plus the answer key.

Row numbers count data rows from 1, so the first line after the header is row 1.
"""

import csv
import random
from collections.abc import Callable
from dataclasses import asdict, dataclass, fields
from pathlib import Path

from readiness.catalog import load_catalog
from readiness.config import HISTORY_START, RANDOM_SEED
from readiness.generate import mess
from readiness.generate.simulate import (
    Aircraft,
    Flight,
    Squadron,
    StockLine,
    WorkOrder,
    simulate_squadron,
)

Row = dict[str, str]


@dataclass(frozen=True)
class Truth:
    """The correct reading of one messy row. An empty string means "does not apply"."""

    true_aircraft: str = ""
    true_part: str = ""
    true_date: str = ""
    duplicate_of_row: str = ""


@dataclass
class MessyFile:
    name: str
    rows: list[Row]
    truths: list[Truth]


def generate(output_dir: Path, seed: int = RANDOM_SEED) -> None:
    # Two generators, so changing the mess never changes the squadron's true history.
    squadron = simulate_squadron(random.Random(seed), load_catalog())
    rng = random.Random(seed + 1)
    files = [
        _roster(rng, squadron),
        _work_orders(rng, squadron),
        _inventory(rng, squadron),
        _flight_log(rng, squadron),
    ]
    output_dir.mkdir(parents=True, exist_ok=True)
    for file in files:
        _write_csv(output_dir / f"{file.name}.csv", list(file.rows[0]), file.rows)
    _write_answer_key(output_dir / "answer_key.csv", files)


def _roster(rng: random.Random, squadron: Squadron) -> MessyFile:
    def make_row(aircraft: Aircraft) -> Row:
        return {
            "Tail No": rng.choice((aircraft.tail, aircraft.tail, aircraft.tail.lower())),
            "Serial": aircraft.serial,
            "Type": rng.choice((aircraft.variant, aircraft.variant.replace("-", " ", 1))),
            "Base": rng.choice((aircraft.base, aircraft.base.title())),
            "Delivered": mess.maintenance_date(rng, aircraft.delivered_on),
            "Airframe Hrs": f"{aircraft.baseline_hours:,}",
            "Hrs As Of": mess.maintenance_date(rng, HISTORY_START),
            "Last 100HR At": f"{aircraft.last_inspection_hours['100HR']:,}",
            "Last 500HR At": f"{aircraft.last_inspection_hours['500HR']:,}",
        }

    def make_truth(aircraft: Aircraft) -> Truth:
        return Truth(true_aircraft=aircraft.tail, true_date=aircraft.delivered_on.isoformat())

    return _build(rng, "fleet_roster", squadron.aircraft, make_row, make_truth, 0.08)


def _work_orders(rng: random.Random, squadron: Squadron) -> MessyFile:
    def make_row(order: WorkOrder) -> Row:
        is_closed = order.closed_on is not None
        full_number = f"WO-{order.number:05d}"
        impact = order.impact
        part_text = mess.messy_part_name(rng, order.part) if order.part else ""
        hours_down = "" if order.hours_down is None else str(order.hours_down)
        return {
            "WO": rng.choice((full_number, full_number, f"wo{order.number}")),
            "ACFT": mess.maintenance_aircraft_id(rng, order.aircraft),
            "Type": _messy_work_type(rng, order.work_type),
            "Impact": rng.choice((impact, impact, impact.lower(), impact[0])),
            "Status": rng.choice(("CLOSED", "Closed", "C") if is_closed else ("OPEN", "Open", "O")),
            "Opened": mess.maybe_blank(rng, mess.maintenance_date(rng, order.opened_on), 0.01),
            "Closed": mess.maybe_blank(rng, mess.maintenance_date(rng, order.closed_on), 0.02),
            "ATA": mess.maybe_blank(rng, order.part.ata_chapter if order.part else "", 0.25),
            "Part": part_text,
            "Qty": str(order.quantity) if order.part else "",
            "Condition": _messy_condition(rng, order.condition),
            "Hours Down": mess.maybe_blank(rng, hours_down, 0.06),
            "ACFT Hrs": str(order.aircraft_hours),
        }

    def make_truth(order: WorkOrder) -> Truth:
        return Truth(
            true_aircraft=order.aircraft.tail,
            true_part=order.part.part_number if order.part else "",
            true_date=order.opened_on.isoformat(),
        )

    return _build(rng, "work_orders", squadron.work_orders, make_row, make_truth, 0.05)


def _inventory(rng: random.Random, squadron: Squadron) -> MessyFile:
    def make_row(line: StockLine) -> Row:
        return {
            "Bin": line.bin,
            "Part Number": mess.messy_part_number(rng, line.part),
            "Description": mess.messy_part_name(rng, line.part),
            "On Hand": str(line.on_hand),
            "Unit Cost": rng.choice((f"${line.unit_cost:,.2f}", f"{line.unit_cost:.2f}")),
            "Counted": mess.maintenance_date(rng, line.counted_on),
        }

    def make_truth(line: StockLine) -> Truth:
        return Truth(true_part=line.part.part_number, true_date=line.counted_on.isoformat())

    return _build(rng, "parts_inventory", squadron.stock, make_row, make_truth, 0.05)


def _flight_log(rng: random.Random, squadron: Squadron) -> MessyFile:
    def make_row(flight: Flight) -> Row:
        return {
            "Date": mess.flight_log_date(rng, flight.departed_on),
            "Dep": rng.choice((flight.departed_at, flight.departed_at.replace(":", ""))),
            "Acft": mess.flight_log_aircraft_id(rng, flight.aircraft),
            "Hours": str(flight.hours),
        }

    def make_truth(flight: Flight) -> Truth:
        return Truth(true_aircraft=flight.aircraft.tail, true_date=flight.departed_on.isoformat())

    return _build(rng, "flight_log", squadron.flights, make_row, make_truth, 0.02)


def _build[Record](
    rng: random.Random,
    name: str,
    records: list[Record],
    make_row: Callable[[Record], Row],
    make_truth: Callable[[Record], Truth],
    duplicate_chance: float,
) -> MessyFile:
    """Make one row per record. A duplicate is the same record typed again, near the end.

    The second typing gets its own mess, so a duplicate rarely looks identical.
    """
    rows = [make_row(record) for record in records]
    truths = [make_truth(record) for record in records]
    for index, record in enumerate(records):
        if rng.random() < duplicate_chance:
            truth = asdict(make_truth(record)) | {"duplicate_of_row": str(index + 1)}
            rows.append(make_row(record))
            truths.append(Truth(**truth))
    return MessyFile(name, rows, truths)


def _messy_work_type(rng: random.Random, work_type: str) -> str:
    if work_type == "REPAIR":
        return rng.choice(("REPAIR", "Repair", "RPR", "UNSCHED"))
    hours = work_type.removesuffix("HR")
    return rng.choice((work_type, f"{hours} HR INSP", f"{hours}-hour inspection", f"INSP {hours}H"))


def _messy_condition(rng: random.Random, condition: str) -> str:
    if not condition:
        return ""
    synonyms = {
        "LEAKING": ("leaking", "LEAK", "leaks fluid"),
        "INOPERATIVE": ("INOP", "inoperative", "won't run"),
        "CRACKED": ("cracked", "CRACK FOUND"),
        "WORN": ("worn", "WORN PAST LIMITS"),
        "DAMAGED": ("damaged", "DMG"),
        "CORRODED": ("corroded", "CORROSION"),
        "FAULT": ("fault", "FAULT LIGHT ON", "faulty"),
    }
    return rng.choice(synonyms[condition])


def _write_csv(path: Path, columns: list[str], rows: list[Row]) -> None:
    with path.open("w", newline="") as file:
        writer = csv.DictWriter(file, columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def _write_answer_key(path: Path, files: list[MessyFile]) -> None:
    rows = [
        {"source": file.name, "row": str(number), **asdict(truth)}
        for file in files
        for number, truth in enumerate(file.truths, start=1)
    ]
    _write_csv(path, ["source", "row", *(f.name for f in fields(Truth))], rows)
