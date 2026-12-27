"""Match a messy part name or part number to one part in the catalog."""

import csv
import re
from collections.abc import Iterable
from dataclasses import dataclass

from rapidfuzz import fuzz

from readiness.catalog import Part
from readiness.config import DATA_DIR
from readiness.resolve.match import Match, Method, exact
from readiness.resolve.part_names import meaningful_words, normalize_part_name

# A similar spelling is accepted only when it scores at least MIN_SCORE out of 100 and
# beats every other part by MIN_LEAD. Otherwise two parts are plausible and a human decides.
MIN_SCORE = 88.0
MIN_LEAD = 5.0


@dataclass(frozen=True)
class Alias:
    alias: str
    ata_chapter: str  # when set, the alias only applies to records in this chapter
    part_number: str


def load_aliases() -> list[Alias]:
    with (DATA_DIR / "part_aliases.csv").open(newline="") as file:
        return [Alias(**row) for row in csv.DictReader(file)]


class PartMatcher:
    def __init__(self, catalog: Iterable[Part], aliases: Iterable[Alias]) -> None:
        catalog, aliases = list(catalog), list(aliases)
        self._by_number = {_compact(part.part_number): part.part_number for part in catalog}
        self._chapter_of = {part.part_number: part.ata_chapter for part in catalog}
        self._by_name = {normalize_part_name(part.name): part.part_number for part in catalog}
        self._by_alias = {
            (normalize_part_name(alias.alias), alias.ata_chapter): alias.part_number
            for alias in aliases
        }
        # Aliases tied to a chapter are short words such as PUMP, too vague to compare by spelling.
        names = [(part.name, part.part_number) for part in catalog] + [
            (alias.alias, alias.part_number) for alias in aliases if not alias.ata_chapter
        ]
        self._similar_candidates = [(_Spelling.of(name), number) for name, number in names]

    def match(self, name: str, ata_chapter: str | None = None, part_number: str = "") -> Match:
        """Try the most reliable evidence first, and stop at the first success."""
        if number := self._by_number.get(_compact(part_number)):
            return exact(number, Method.PART_NUMBER)

        normalized = normalize_part_name(name)
        if number := self._by_name.get(normalized):
            return exact(number, Method.NAME)
        for chapter in (ata_chapter or "", ""):
            if number := self._by_alias.get((normalized, chapter)):
                return exact(number, Method.ALIAS)
        return self._match_similar(name, ata_chapter)

    def _match_similar(self, name: str, ata_chapter: str | None) -> Match:
        spelling = _Spelling.of(name)
        best_by_part: dict[str, float] = {}
        for candidate, number in self._similar_candidates:
            score = spelling.similarity(candidate)
            best_by_part[number] = max(score, best_by_part.get(number, 0.0))
        ranked = sorted(best_by_part.items(), key=lambda item: item[1], reverse=True)
        (best_number, best_score), (_, second_score) = ranked[:2]

        # SLAT TRACK (chapter 57, wings) is spelled almost like SEAT TRACK (chapter 53, fuselage).
        same_system = ata_chapter is None or ata_chapter == self._chapter_of[best_number]
        if best_score >= MIN_SCORE and best_score - second_score >= MIN_LEAD and same_system:
            return Match(best_number, Method.FUZZY, round(best_score, 1))
        return Match(None, Method.UNRESOLVED, round(best_score, 1))


@dataclass(frozen=True)
class _Spelling:
    """A name in the two forms used for comparison."""

    sorted_words: str  # forgives a different word order
    joined_words: str  # forgives a misplaced space, as in "FloorP anel"

    @classmethod
    def of(cls, name: str) -> _Spelling:
        return cls(normalize_part_name(name), "".join(meaningful_words(name)))

    def similarity(self, other: _Spelling) -> float:
        """Score from 0 to 100, taking the better of the two comparisons."""
        return max(
            fuzz.ratio(self.sorted_words, other.sorted_words),
            fuzz.ratio(self.joined_words, other.joined_words),
        )


def _compact(part_number: str) -> str:
    """Write 29-1101-1, 2911011 and "29 1101 1" the same way."""
    return re.sub(r"[^A-Z0-9]", "", part_number.upper())
