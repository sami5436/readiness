import json

import pytest

from readiness.ingest.load_raw import ingest_all
from readiness.ingest.make_sample import FAA_SAMPLE
from readiness.load.build import build
from readiness.report.measure import measure
from readiness.report.render import QUALITY_JSON, quality_block, render, replace_block


@pytest.fixture
def report(conn):
    ingest_all(conn, FAA_SAMPLE)
    build(conn)
    return json.loads(json.dumps(measure(conn)))


def without_faa(report):
    """Drop the FAA numbers, because tests use a small sample of that file."""
    return {
        "rows": {name: counts for name, counts in report["rows"].items() if name != "faa_reports"},
        "matches": [match for match in report["matches"] if match["source"] != "faa_reports"],
        "duplicates": report["duplicates"],
        "gaps": report["gaps"],
    }


def test_published_squadron_numbers_match_a_fresh_build(report):
    assert without_faa(json.loads(QUALITY_JSON.read_text())) == without_faa(report)


def test_the_readme_shows_the_published_numbers():
    assert quality_block() == render(json.loads(QUALITY_JSON.read_text()))


def test_rows_add_up(report):
    for source, counts in report["rows"].items():
        parts = counts["loaded"] + counts["duplicate"] + counts["quarantined"]
        assert counts["ingested"] == parts + counts["out of scope"], source


def test_accuracy_stays_above_the_floor(report):
    for match in without_faa(report)["matches"]:
        assert match["precision"] >= 0.98, match
        assert match["recall"] >= 0.85, match
    for source, score in report["duplicates"].items():
        assert score["precision"] == score["recall"] == 1.0, source


def test_only_the_marked_block_is_replaced():
    document = "top\n<!-- quality:start -->\nold\n<!-- quality:end -->\nbottom\n"
    replaced = replace_block(document, "new")
    assert replaced == "top\n<!-- quality:start -->\nnew\n<!-- quality:end -->\nbottom\n"
