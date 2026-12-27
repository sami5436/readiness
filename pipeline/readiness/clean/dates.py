"""Read dates written in five styles, including slash dates in either order."""

import re
from collections.abc import Iterable
from datetime import date, datetime
from enum import Enum

SLASH_DATE = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")
UNAMBIGUOUS_FORMATS = ("%Y-%m-%d", "%d-%b-%y", "%d %b %Y", "%Y%m%d")


class SlashOrder(Enum):
    MONTH_FIRST = "month first"  # 03/04/2025 is March 4
    DAY_FIRST = "day first"  # 03/04/2025 is 3 April


def infer_slash_order(texts: Iterable[str]) -> SlashOrder | None:
    """Work out which order one source uses from the dates that can only be read one way.

    03/25/2025 must be month first, because there is no month 25. If the source contains
    proof of both orders, or no proof at all, return None instead of guessing.
    """
    month_first = day_first = False
    for text in texts:
        match = SLASH_DATE.fullmatch(text.strip())
        if match:
            month_first = month_first or int(match[2]) > 12
            day_first = day_first or int(match[1]) > 12
    if month_first == day_first:
        return None
    return SlashOrder.MONTH_FIRST if month_first else SlashOrder.DAY_FIRST


def parse_date(text: str, slash_order: SlashOrder | None) -> date | None:
    text = text.strip()
    match = SLASH_DATE.fullmatch(text)
    if match:
        return _parse_slash_date(int(match[1]), int(match[2]), int(match[3]), slash_order)
    for style in UNAMBIGUOUS_FORMATS:
        try:
            return datetime.strptime(text, style).date()
        except ValueError:
            continue
    return None


def _parse_slash_date(
    first: int, second: int, year: int, slash_order: SlashOrder | None
) -> date | None:
    if slash_order is None:
        return None
    month, day = (first, second) if slash_order is SlashOrder.MONTH_FIRST else (second, first)
    try:
        return date(year, month, day)
    except ValueError:
        return None
