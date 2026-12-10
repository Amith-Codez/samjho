"""Read values and reference ranges exactly as labs print them, and compare them in code.

Only the range printed on the user's own report is used: Samjho never substitutes its own
"normal" values, so it can't contradict the lab or make a clinical judgement.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.models import Status

_NUM = r"[-+]?\d[\d,]*(?:\.\d+)?|[-+]?\.\d+"
_BETWEEN = re.compile(rf"^\s*({_NUM})\s*(?:-|\u2013|\u2014|to)\s*({_NUM})\s*$", re.IGNORECASE)
_UPPER = re.compile(
    rf"^\s*(<=|≤|<|up\s*to|less\s*than|below|under|max(?:imum)?)\s*:?\s*({_NUM})\s*$",
    re.IGNORECASE,
)
_LOWER = re.compile(
    rf"^\s*(>=|≥|>|more\s*than|above|over|at\s*least|min(?:imum)?)\s*:?\s*({_NUM})\s*$",
    re.IGNORECASE,
)
_VALUE = re.compile(rf"^\s*(<=|>=|<|>|≤|≥)?\s*({_NUM})")
_CRITICAL = re.compile(r"crit|panic|\*\*|alert", re.IGNORECASE)
_STRICT_UPPER = {"<", "less than", "below", "under"}
_STRICT_LOWER = {">", "more than", "above", "over"}


@dataclass(frozen=True)
class Range:
    """A reference range. A missing bound means the range is open on that side."""

    low: float | None
    high: float | None
    low_inclusive: bool = True
    high_inclusive: bool = True


def to_number(text: str) -> float | None:
    """The first number in ``text`` ("1,200" -> 1200.0, "<5" -> 5.0), or None."""
    match = _VALUE.match(text.strip())
    return float(match.group(2).replace(",", "")) if match else None


def _word(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


def parse_range(text: str) -> Range | None:
    """Parse "13.0-17.0", "<200", "Up to 5.7", ">= 40" and similar, or return None."""
    cleaned = text.strip().rstrip(".").replace("\u2009", " ")
    if match := _BETWEEN.match(cleaned):
        low, high = (float(g.replace(",", "")) for g in match.groups())
        return Range(min(low, high), max(low, high))
    if match := _UPPER.match(cleaned):
        strict = _word(match.group(1)) in _STRICT_UPPER
        return Range(None, float(match.group(2).replace(",", "")), high_inclusive=not strict)
    if match := _LOWER.match(cleaned):
        strict = _word(match.group(1)) in _STRICT_LOWER
        return Range(float(match.group(2).replace(",", "")), None, low_inclusive=not strict)
    return None


def _below(value: float, rng: Range) -> bool:
    if rng.low is None:
        return False
    return value < rng.low or (value == rng.low and not rng.low_inclusive)


def _above(value: float, rng: Range) -> bool:
    if rng.high is None:
        return False
    return value > rng.high or (value == rng.high and not rng.high_inclusive)


def status_of(value_text: str, range_text: str) -> Status:
    """Compare a printed value with the printed range: within, below, above or different."""
    rng = parse_range(range_text)
    number = to_number(value_text)
    if rng is not None and number is not None:
        if _below(number, rng):
            return Status.BELOW
        return Status.ABOVE if _above(number, rng) else Status.WITHIN
    if range_text.strip() and number is None and to_number(range_text) is None:
        same = _word(value_text) == _word(range_text)
        return Status.WITHIN if same else Status.DIFFERENT
    return Status.NO_RANGE


def is_critical(flag: str) -> bool:
    """Whether the lab itself marked the value as critical (we never decide that)."""
    return bool(_CRITICAL.search(flag))
