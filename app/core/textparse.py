"""Read report lines from plain text (pasted, or the text layer of a PDF) without any AI.

A lab line is usually "name  value  [flag]  [unit]  [range]". We try each number in the line
as the value and keep the first reading whose range we understand, so names that contain
digits ("Vitamin B12", "T3") are still read correctly.
"""

from __future__ import annotations

import re

from pydantic import ValidationError

from app.core.ranges import parse_range
from app.models import MAX_ROWS, ReportRow

_WORD_VALUES = {"positive", "negative", "reactive", "non-reactive", "nil", "absent", "present"}
_VALUE = re.compile(r"^[<>≤≥]?\d[\d,]*(?:\.\d+)?$")
_FLAGS = {"h", "l", "high", "low", "critical", "*", "**", "h*", "l*"}
_JUNK = re.compile(r"^[:|]+$")


def _is_value(token: str) -> bool:
    return bool(_VALUE.match(token)) or token.lower() in _WORD_VALUES


def _is_unit(token: str) -> bool:
    has_letters = bool(re.search(r"[a-zA-Z%µμ]", token))
    return has_letters and token.lower() not in _WORD_VALUES and not parse_range(token)


def _reading(name: list[str], value: str, rest: list[str]) -> ReportRow | None:
    flag = rest.pop(0) if rest and rest[0].lower() in _FLAGS else ""
    unit = rest.pop(0) if rest and _is_unit(rest[0]) else ""
    range_text = " ".join(rest)
    if range_text and parse_range(range_text) is None and range_text.lower() not in _WORD_VALUES:
        return None
    try:
        return ReportRow(
            name=" ".join(name), value=value, unit=unit, range_text=range_text, flag=flag
        )
    except ValidationError:
        return None


def parse_line(line: str) -> ReportRow | None:
    """One report row from one line of text, or None if it doesn't look like a result."""
    tokens = [t for t in line.replace("\t", " ").split() if not _JUNK.match(t)]
    for i in range(1, len(tokens)):
        name = [t.rstrip(":") for t in tokens[:i]]
        if _is_value(tokens[i]) and re.search(r"[A-Za-z]", " ".join(name)):
            row = _reading(name, tokens[i], tokens[i + 1 :])
            if row is not None:
                return row
    return None


def parse_text(text: str) -> list[ReportRow]:
    """Every result row found in the text, in order, up to the row limit."""
    rows = [row for line in text.splitlines() if (row := parse_line(line))]
    return rows[:MAX_ROWS]
