"""Load the parts catalog, the stock on hand and the spellings seen for each part."""

from collections import Counter
from dataclasses import asdict

import psycopg

from readiness.catalog import load_catalog
from readiness.clean.duplicates import remove_duplicates
from readiness.clean.records import clean_stock_line
from readiness.ingest.sources import PARTS_INVENTORY
from readiness.load.ledger import Ledger
from readiness.load.table import insert_rows, read_raw, slash_order
from readiness.resolve.part_matcher import PartMatcher, load_aliases


def load_parts(conn: psycopg.Connection) -> PartMatcher:
    """Load the catalog, and return a matcher that knows it."""
    catalog = load_catalog()
    insert_rows(conn, "ops.part", [asdict(part) for part in catalog])
    return PartMatcher(catalog, load_aliases())


def load_stock(conn: psycopg.Connection, ledger: Ledger, parts: PartMatcher) -> None:
    source = PARTS_INVENTORY.name
    raw = read_raw(conn, PARTS_INVENTORY)
    order = slash_order(raw, "counted")
    lines = [clean_stock_line(number, row, order) for number, row in raw.items()]
    unique = remove_duplicates(lines, key=lambda line: line.bin or None)
    ledger.duplicates(source, unique.duplicate_of)

    rows = []
    for line in unique.kept:
        match = parts.match(line.description, part_number=line.part_number)
        ledger.part_match(source, line.row_number, line.description, None, match)
        if match.resolved_id is None:
            ledger.quarantined(source, line.row_number, "unknown part")
        elif not line.bin or line.on_hand is None:
            ledger.quarantined(source, line.row_number, "no bin or count")
        else:
            ledger.loaded(source, line.row_number)
            rows.append(
                {
                    "bin": line.bin,
                    "part_number": match.resolved_id,
                    "on_hand": line.on_hand,
                    "unit_cost": line.unit_cost,
                    "counted_on": line.counted_on,
                }
            )
    insert_rows(conn, "ops.stock", rows)


def load_part_aliases(conn: psycopg.Connection, ledger: Ledger) -> None:
    """Save each spelling that resolved to a part, and how often it was seen."""
    seen = Counter(
        (match.raw_value, match.ata_chapter, match.resolved_id)
        for match in ledger.matches
        if match.entity == "part" and match.resolved_id and match.raw_value
    )
    rows = [
        {"alias": alias, "ata_chapter": chapter, "part_number": number, "times_seen": count}
        for (alias, chapter, number), count in seen.items()
    ]
    insert_rows(conn, "ops.part_alias", rows)
