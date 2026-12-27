"""Compare matches with the answer key."""

from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True)
class Score:
    correct: int
    wrong: int  # matched to the wrong thing, which is worse than no match
    missed: int  # left unresolved

    @property
    def precision(self) -> float:
        """Of the matches made, the share that are right."""
        return self.correct / (self.correct + self.wrong)

    @property
    def recall(self) -> float:
        """Of all values, the share matched correctly."""
        return self.correct / (self.correct + self.wrong + self.missed)


def score_matches(pairs: Iterable[tuple[str | None, str]]) -> Score:
    """Score pairs of (resolved ID or None, true ID)."""
    correct = wrong = missed = 0
    for resolved, true in pairs:
        if resolved is None:
            missed += 1
        elif resolved == true:
            correct += 1
        else:
            wrong += 1
    return Score(correct, wrong, missed)
