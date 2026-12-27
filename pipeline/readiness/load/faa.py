"""Load FAA reports as failures that belong to a part but to none of our aircraft."""

import psycopg

from readiness.clean.duplicates import remove_duplicates
from readiness.clean.records import clean_faa_report
from readiness.ingest.sources import FAA_REPORTS
from readiness.load.ledger import Ledger
from readiness.load.table import insert_rows, read_raw, slash_order
from readiness.resolve.part_matcher import PartMatcher


def load_faa_reports(conn: psycopg.Connection, ledger: Ledger, parts: PartMatcher) -> None:
    source = FAA_REPORTS.name
    raw = read_raw(conn, FAA_REPORTS)
    order = slash_order(raw, "difficulty_date")
    in_scope = []
    for number, row in raw.items():
        report = clean_faa_report(number, row, order)
        if report.is_fleet_model:
            in_scope.append(report)
        else:
            ledger.out_of_scope(source, number)

    unique = remove_duplicates(in_scope, key=lambda report: report.fingerprint)
    ledger.duplicates(source, unique.duplicate_of)

    failures = []
    for report in unique.kept:
        match = parts.match(report.part_text, report.ata_chapter)
        ledger.part_match(source, report.row_number, report.part_text, report.ata_chapter, match)
        if report.occurred_on is None:
            ledger.quarantined(source, report.row_number, "no date")
            continue
        ledger.loaded(source, report.row_number)
        failures.append(
            {
                "source": "faa",
                "faa_control_number": report.control_number,
                "part_number": match.resolved_id,
                "part_text": report.part_text,
                "ata_chapter": report.ata_chapter,
                "condition": report.condition,
                "occurred_on": report.occurred_on,
                "description": report.description,
            }
        )
    insert_rows(conn, "ops.failure", failures)
