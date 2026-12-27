"""Write the measurements to docs/data-quality.json and into the README."""

import json
from pathlib import Path
from typing import Any

from readiness.config import REPO_ROOT

README = REPO_ROOT / "README.md"
QUALITY_JSON = REPO_ROOT / "docs" / "data-quality.json"
START, END = "<!-- quality:start -->", "<!-- quality:end -->"

TITLES = {
    "fleet_roster": "Fleet roster",
    "work_orders": "Work orders",
    "parts_inventory": "Parts inventory",
    "flight_log": "Flight log",
    "faa_reports": "FAA reports",
}

Report = dict[str, Any]


def write_report(report: Report) -> None:
    QUALITY_JSON.write_text(json.dumps(report, indent=2) + "\n")
    README.write_text(replace_block(README.read_text(), render(report)))


def replace_block(document: str, block: str) -> str:
    """Swap the text between the two markers and leave the rest alone."""
    before, rest = document.split(START)
    _, after = rest.split(END)
    return f"{before}{START}\n{block}\n{END}{after}"


def quality_block(readme: Path = README) -> str:
    return readme.read_text().split(START)[1].split(END)[0].strip()


def render(report: Report) -> str:
    return "\n\n".join([_rows_table(report), _matches_table(report), _gaps(report)])


def _rows_table(report: Report) -> str:
    lines = [
        "| Source | Ingested | Out of scope | Duplicates removed | Quarantined | Loaded |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for source, counts in report["rows"].items():
        columns = ("ingested", "out of scope", "duplicate", "quarantined", "loaded")
        cells = " | ".join(f"{counts[column]:,}" for column in columns)
        lines.append(f"| {TITLES[source]} | {cells} |")
    return "\n".join(lines)


def _matches_table(report: Report) -> str:
    lines = [
        "| Names matched | Values | Matched | Unresolved | Precision | Recall |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for match in report["matches"]:
        name = f"{TITLES[match['source']]}: {match['entity']}"
        numbers = " | ".join(f"{match[column]:,}" for column in ("values", "matched", "unresolved"))
        accuracy = " | ".join(
            f"{match[column]:.1%}" if column in match else "not measured"
            for column in ("precision", "recall")
        )
        lines.append(f"| {name} | {numbers} | {accuracy} |")
    return "\n".join(lines)


def _gaps(report: Report) -> str:
    gaps = report["gaps"]
    return "\n".join(
        [
            "Known gaps that could make an aircraft look healthier than it is:",
            "",
            f"- Open work orders with no known aircraft: "
            f"{gaps['open_work_orders_without_an_aircraft']}",
            f"- Flight hours with no known aircraft: {gaps['flight_hours_without_an_aircraft']:,}"
            f" (against {gaps['flight_hours_loaded']:,} loaded)",
        ]
    )
