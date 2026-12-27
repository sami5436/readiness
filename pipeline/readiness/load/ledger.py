"""Records what happened to every source row and every match."""

from collections.abc import Mapping
from dataclasses import asdict, dataclass, field

import psycopg

from readiness.load.table import insert_rows
from readiness.resolve.match import Match


@dataclass(frozen=True)
class RowOutcome:
    source: str
    row_number: int
    outcome: str
    kept_row: int | None = None
    reason: str | None = None


@dataclass(frozen=True)
class EntityMatch:
    source: str
    row_number: int
    entity: str
    raw_value: str
    ata_chapter: str
    resolved_id: str | None
    method: str
    score: float


@dataclass
class Ledger:
    outcomes: list[RowOutcome] = field(default_factory=list)
    matches: list[EntityMatch] = field(default_factory=list)

    def loaded(self, source: str, row_number: int) -> None:
        self.outcomes.append(RowOutcome(source, row_number, "loaded"))

    def out_of_scope(self, source: str, row_number: int) -> None:
        self.outcomes.append(RowOutcome(source, row_number, "out of scope"))

    def quarantined(self, source: str, row_number: int, reason: str) -> None:
        self.outcomes.append(RowOutcome(source, row_number, "quarantined", reason=reason))

    def duplicates(self, source: str, duplicate_of: Mapping[int, int]) -> None:
        for row_number, kept_row in duplicate_of.items():
            self.outcomes.append(RowOutcome(source, row_number, "duplicate", kept_row=kept_row))

    def aircraft_match(self, source: str, row_number: int, raw_value: str, match: Match) -> None:
        self._add_match(source, row_number, "aircraft", raw_value, "", match)

    def part_match(
        self, source: str, row_number: int, raw_value: str, ata_chapter: str | None, match: Match
    ) -> None:
        self._add_match(source, row_number, "part", raw_value, ata_chapter or "", match)

    def _add_match(
        self, source: str, row_number: int, entity: str, raw: str, chapter: str, match: Match
    ) -> None:
        resolved_id, method, score = match.resolved_id, match.method.value, match.score
        self.matches.append(
            EntityMatch(source, row_number, entity, raw, chapter, resolved_id, method, score)
        )

    def save(self, conn: psycopg.Connection) -> None:
        insert_rows(conn, "quality.row_outcome", [asdict(outcome) for outcome in self.outcomes])
        insert_rows(conn, "quality.entity_match", [asdict(match) for match in self.matches])
