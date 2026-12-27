from dataclasses import dataclass
from datetime import date, time
from decimal import Decimal

import pytest

from readiness.clean.aircraft_id import AircraftId, IdKind, parse_aircraft_id
from readiness.clean.dates import SlashOrder, infer_slash_order, parse_date
from readiness.clean.duplicates import remove_duplicates
from readiness.clean.records import FLEET_MODEL
from readiness.clean.values import (
    parse_condition,
    parse_impact,
    parse_number,
    parse_time,
    parse_work_order_number,
    parse_work_type,
)

MARCH_4 = date(2026, 3, 4)
APRIL_3 = date(2026, 4, 3)


@pytest.mark.parametrize(
    "text", ["2026-03-04", "04-Mar-26", "04 Mar 2026", "20260304", " 2026-03-04 "]
)
def test_dates_with_one_possible_reading_need_no_slash_order(text):
    assert parse_date(text, slash_order=None) == MARCH_4


def test_a_slash_date_follows_the_order_its_source_uses():
    assert parse_date("03/04/2026", SlashOrder.MONTH_FIRST) == MARCH_4
    assert parse_date("03/04/2026", SlashOrder.DAY_FIRST) == APRIL_3


def test_a_slash_date_is_not_guessed_when_the_order_is_unknown():
    assert parse_date("03/04/2026", slash_order=None) is None


@pytest.mark.parametrize("text", ["", "TBD", "2026-02-30", "13/13/2026"])
def test_unreadable_dates_become_none(text):
    assert parse_date(text, SlashOrder.MONTH_FIRST) is None


@pytest.mark.parametrize(
    ("texts", "expected"),
    [
        (["03/04/2026", "03/25/2026"], SlashOrder.MONTH_FIRST),
        (["03/04/2026", "25/03/2026"], SlashOrder.DAY_FIRST),
        (["03/04/2026", "2026-03-25"], None),
        (["03/25/2026", "25/03/2026"], None),
    ],
    ids=["month first", "day first", "no proof", "proof of both"],
)
def test_slash_order_comes_from_dates_that_read_only_one_way(texts, expected):
    assert infer_slash_order(texts) == expected


@pytest.mark.parametrize(
    "text", ["RD-107", "rd-107", "RD107", "RD 107", " RD-107 ", "107", "#107", "RD-1O7", "RD-l07"]
)
def test_tail_styles_share_one_standard_form(text):
    assert parse_aircraft_id(text) == AircraftId(IdKind.TAIL, "RD-107")


@pytest.mark.parametrize("text", ["33817", "S/N 33817", "SN33817"])
def test_serial_styles_share_one_standard_form(text):
    assert parse_aircraft_id(text) == AircraftId(IdKind.SERIAL, "33817")


@pytest.mark.parametrize("text", ["", "UNK", "RD-10?", "RD-1", "RD-1077"])
def test_incomplete_aircraft_ids_are_not_guessed(text):
    assert parse_aircraft_id(text) is None


def test_numbers_and_times():
    assert parse_number("$33,330.85") == Decimal("33330.85")
    assert parse_number("") is None
    assert parse_time("0650") == parse_time("06:50") == time(6, 50)
    assert parse_time("2561") is None


def test_coded_values():
    assert parse_impact("n") == parse_impact("NMC") == "NMC"
    assert parse_impact("?") is None
    assert parse_work_type("INSP 100H") == parse_work_type("100-hour inspection") == "100HR"
    assert parse_work_type("rpr") == "REPAIR"
    assert parse_work_order_number("wo12") == parse_work_order_number("WO-00012") == 12


def test_conditions_from_both_systems_share_one_list():
    assert parse_condition("leaks fluid") == parse_condition("LEAKING") == "LEAKING"
    assert parse_condition("SMELLS ODD") == "OTHER"
    assert parse_condition("") is None


@pytest.mark.parametrize("model", ["7378H4", "737824", "7377BD", "737900ER"])
def test_fleet_models(model):
    assert FLEET_MODEL.fullmatch(model)


@pytest.mark.parametrize("model", ["7378", "7378200", "737300", "A320232", "757232"])
def test_other_models_are_out_of_scope(model):
    assert not FLEET_MODEL.fullmatch(model)


@dataclass(frozen=True)
class Record:
    row_number: int
    key: str | None
    value: str | None = None


def test_the_most_complete_duplicate_is_kept():
    records = [Record(1, "a"), Record(2, "a", "filled"), Record(3, "b")]
    result = remove_duplicates(records, key=lambda r: r.key)
    assert [r.row_number for r in result.kept] == [2, 3]
    assert result.duplicate_of == {1: 2}


def test_equally_complete_duplicates_keep_the_first():
    records = [Record(1, "a", "x"), Record(2, "a", "x")]
    assert remove_duplicates(records, key=lambda r: r.key).duplicate_of == {2: 1}


def test_records_without_a_key_are_never_merged():
    records = [Record(1, None), Record(2, None)]
    assert remove_duplicates(records, key=lambda r: r.key).kept == records
