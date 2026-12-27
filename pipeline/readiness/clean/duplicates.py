"""Find rows that describe the same real record, and keep the most complete one."""

from collections.abc import Callable, Hashable, Iterable
from dataclasses import astuple, dataclass
from typing import Protocol


class CleanRecord(Protocol):
    @property
    def row_number(self) -> int: ...


@dataclass(frozen=True)
class Deduplicated[Record]:
    kept: list[Record]
    duplicate_of: dict[int, int]  # removed row number -> kept row number


def remove_duplicates[Record: CleanRecord](
    records: Iterable[Record], key: Callable[[Record], Hashable | None]
) -> Deduplicated[Record]:
    """Group records by key. A key of None means the record cannot be compared, so keep it."""
    groups: dict[Hashable, list[Record]] = {}
    for record in records:
        record_key = key(record)
        group = ("row", record.row_number) if record_key is None else ("key", record_key)
        groups.setdefault(group, []).append(record)

    kept = []
    duplicate_of = {}
    for group_records in groups.values():
        # min returns the first of equals, so a tie keeps the earliest row.
        best = min(group_records, key=_missing_values)
        kept.append(best)
        for record in group_records:
            if record is not best:
                duplicate_of[record.row_number] = best.row_number
    return Deduplicated(kept, duplicate_of)


def _missing_values(record: CleanRecord) -> int:
    return sum(value is None for value in astuple(record))  # type: ignore[call-overload]
