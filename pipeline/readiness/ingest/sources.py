"""Describe the five sources: which file, which table, which columns."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Source:
    name: str  # also the raw table name
    columns: dict[str, str]  # column title in the file -> column name in Postgres
    # When set, also store a hash of every column in the file except these.
    fingerprint_except: frozenset[str] = frozenset()


FLEET_ROSTER = Source(
    "fleet_roster",
    {
        "Tail No": "tail_no",
        "Serial": "serial",
        "Type": "type",
        "Base": "base",
        "Delivered": "delivered",
        "Airframe Hrs": "airframe_hrs",
        "Hrs As Of": "hrs_as_of",
        "Last 100HR At": "last_100hr_at",
        "Last 500HR At": "last_500hr_at",
    },
)

WORK_ORDERS = Source(
    "work_orders",
    {
        "WO": "wo",
        "ACFT": "acft",
        "Type": "type",
        "Impact": "impact",
        "Status": "status",
        "Opened": "opened",
        "Closed": "closed",
        "ATA": "ata",
        "Part": "part",
        "Qty": "qty",
        "Condition": "condition",
        "Hours Down": "hours_down",
        "ACFT Hrs": "acft_hrs",
    },
)

PARTS_INVENTORY = Source(
    "parts_inventory",
    {
        "Bin": "bin",
        "Part Number": "part_number",
        "Description": "description",
        "On Hand": "on_hand",
        "Unit Cost": "unit_cost",
        "Counted": "counted",
    },
)

FLIGHT_LOG = Source(
    "flight_log",
    {"Date": "date", "Dep": "dep", "Acft": "acft", "Hours": "hours"},
)

FAA_REPORTS = Source(
    "faa_reports",
    {
        "OperatorControlNumber": "control_number",
        "DifficultyDate": "difficulty_date",
        "JASCCode": "jasc_code",
        "AircraftMake": "aircraft_make",
        "AircraftModel": "aircraft_model",
        "PartName": "part_name",
        "PartCondition": "part_condition",
        "Discrepancy": "discrepancy",
    },
    # These differ between two filings of the same report.
    fingerprint_except=frozenset({"OperatorControlNumber", "SubmissionDate"}),
)

SYNTHETIC_SOURCES = (FLEET_ROSTER, WORK_ORDERS, PARTS_INVENTORY, FLIGHT_LOG)
ALL_SOURCES = (*SYNTHETIC_SOURCES, FAA_REPORTS)
