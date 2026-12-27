import csv

import pytest

from readiness.catalog import load_catalog
from readiness.clean.aircraft_id import parse_aircraft_id
from readiness.config import SYNTHETIC_DIR
from readiness.report.scoring import Score, score_matches
from readiness.resolve.aircraft_matcher import AircraftMatcher
from readiness.resolve.match import Method
from readiness.resolve.part_matcher import PartMatcher, load_aliases

HYDRAULIC_PUMP = "29-1101-1"


@pytest.fixture(scope="module")
def parts():
    return PartMatcher(load_catalog(), load_aliases())


@pytest.mark.parametrize(
    ("name", "method"),
    [
        ("Hydraulic Pump", Method.NAME),
        ("hyd pump", Method.NAME),
        ("Hydraulic Pmp", Method.NAME),
        ("PUMP, HYD", Method.NAME),
        ("RH hyd pmp assy", Method.NAME),
        ("EDP", Method.ALIAS),
        ("hydrulic pump", Method.FUZZY),
        ("hydraulicp ump", Method.FUZZY),
    ],
)
def test_spellings_of_one_part_resolve_to_it(parts, name, method):
    match = parts.match(name)
    assert (match.resolved_id, match.method) == (HYDRAULIC_PUMP, method)


def test_a_vague_name_resolves_only_when_the_system_is_known(parts):
    assert parts.match("pump").resolved_id is None
    assert parts.match("pump", ata_chapter="29").resolved_id == HYDRAULIC_PUMP
    assert parts.match("pump", ata_chapter="28").resolved_id == "28-2201-3"


def test_a_similar_spelling_in_another_system_is_a_different_part(parts):
    """The FAA data has SLAT TRACK reports. Slats are on the wing and seat tracks are not."""
    assert parts.match("SLAT TRACK", ata_chapter="57").resolved_id is None
    assert parts.match("SEET TRACK", ata_chapter="53").resolved_id == "53-1106-1"


@pytest.mark.parametrize("name", ["", "see remarks", "TBD", "valve"])
def test_names_that_identify_nothing_stay_unresolved(parts, name):
    assert parts.match(name).method is Method.UNRESOLVED


def test_a_part_number_outranks_the_description(parts):
    match = parts.match("brake", part_number="2911011")
    assert (match.resolved_id, match.method) == (HYDRAULIC_PUMP, Method.PART_NUMBER)


@pytest.mark.parametrize(
    ("text", "tail"),
    [("107", "RD-107"), ("S/N 33817", "RD-107"), ("RD-917", None), ("99999", None), ("", None)],
)
def test_aircraft_ids_must_be_on_the_roster(text, tail):
    matcher = AircraftMatcher({"33817": "RD-107"})
    assert matcher.match(parse_aircraft_id(text)).resolved_id == tail


def test_score_separates_wrong_from_missed():
    score = score_matches([("a", "a"), ("a", "a"), ("b", "a"), (None, "a")])
    assert score == Score(correct=2, wrong=1, missed=1)
    assert score.precision == pytest.approx(2 / 3)
    assert score.recall == pytest.approx(1 / 2)


def test_work_order_parts_meet_the_accuracy_floor(parts):
    def read(name):
        with (SYNTHETIC_DIR / f"{name}.csv").open(newline="") as file:
            return list(csv.DictReader(file))

    truth = [r["true_part"] for r in read("answer_key") if r["source"] == "work_orders"]
    matches = [parts.match(r["Part"], r["ATA"] or None).resolved_id for r in read("work_orders")]
    score = score_matches((m, t) for m, t in zip(matches, truth, strict=True) if t)
    assert score.precision >= 0.98
    assert score.recall >= 0.85
