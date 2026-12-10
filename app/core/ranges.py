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
_UNIT_AFTER = re.compile(r"^(.*\d\)?)\s*[A-Za-zµμ%/][^\d]*$")
_NONE_WORDS = {"nil", "absent", "negative", "not detected", "non reactive", "none"}
_FULL = re.compile(rf"^\s*(<=|>=|<|>|≤|≥)?\s*({_NUM})\s*$")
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


def _num(text: str) -> float:
    """A printed number: "7,400" is seven thousand four hundred, but "4,5" is a decimal comma."""
    if re.fullmatch(r"[-+]?\d+,\d{1,2}", text):
        return float(text.replace(",", "."))
    return float(text.replace(",", ""))


def to_number(text: str) -> float | None:
    """The value when ``text`` is one number ("1,200" -> 1200.0, "<5" -> 5.0), else None.

    "4-6" or "12 to 15" are not one number, so they are never compared with a range.
    """
    match = _FULL.match(text.strip())
    return _num(match.group(2)) if match else None


def _word(text: str) -> str:
    return re.sub(r"[\s-]+", " ", text.strip().lower())


def _same_words(value: str, reference: str) -> bool:
    """ "Nil" and "Absent" both mean none was found; otherwise the words must match."""
    a, b = _word(value), _word(reference)
    return a == b or (a in _NONE_WORDS and b in _NONE_WORDS)


def parse_range(text: str) -> Range | None:
    """Parse "13.0-17.0", "<200", "Up to 5.7", ">= 40", "(12-15) g/dL" and similar, or None."""
    cleaned = text.strip().rstrip(".").replace("\u2009", " ")
    found = _parse(cleaned.strip("()[] "))
    if found is None and (unit_after := _UNIT_AFTER.match(cleaned)):
        found = _parse(unit_after.group(1).strip("()[] "))
    return found


def _parse(cleaned: str) -> Range | None:
    if match := _BETWEEN.match(cleaned):
        low, high = (_num(g) for g in match.groups())
        return Range(min(low, high), max(low, high))
    if match := _UPPER.match(cleaned):
        strict = _word(match.group(1)) in _STRICT_UPPER
        return Range(None, _num(match.group(2)), high_inclusive=not strict)
    if match := _LOWER.match(cleaned):
        strict = _word(match.group(1)) in _STRICT_LOWER
        return Range(_num(match.group(2)), None, low_inclusive=not strict)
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
    if range_text.strip() and rng is None and number is None and to_number(range_text) is None:
        return Status.WITHIN if _same_words(value_text, range_text) else Status.DIFFERENT
    return Status.NO_RANGE


def is_critical(flag: str) -> bool:
    """Whether the lab itself marked the value as critical (we never decide that)."""
    return bool(_CRITICAL.search(flag))
