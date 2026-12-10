"""Read report lines from plain text (pasted, or the text layer of a PDF) without any AI.

A lab line is usually "name  value  [flag]  [unit]  [range]". We take the first value after
the name whose range we understand; if no reading has a range we understand, we keep the
first value and show the range as printed, so nothing is silently guessed. Lines with personal
details (name, phone, doctor, bill) are dropped before anything else sees them, and lines that
look like results but can't be read are returned so the user can add them by hand.
"""

from __future__ import annotations

import re
from collections.abc import Iterator

from pydantic import ValidationError

from app.core.ranges import parse_range
from app.models import MAX_ROWS, ReportRow

MAX_LINE_CHARS = 200
MAX_TOKENS = 24
MAX_SKIPPED = 20
_WORD_VALUES = {
    "positive", "negative", "reactive", "non-reactive", "nil", "absent", "present", "trace",
    "detected", "not-detected",
}  # fmt: skip
_FLAGS = {
    "h", "l", "high", "low", "critical", "*", "**", "h*", "l*", "hh", "ll", "(h)", "(l)",
    "↑", "↓", "+", "++", "+++", "(+)", "(++)", "(+++)",
}  # fmt: skip
_VALUE = re.compile(r"^[<>≤≥]?\d[\d,]*(?:\.\d+)?$")
_JUNK = re.compile(r"^[:|]+$")
_STOP = re.compile(
    r"^\W*(?:patient|name|age|sex|gender|phone|mobile|tel|contact|bill|invoice|receipt|ref|"
    r"referred|referring|dr|doctor|consultant|uhid|mrn|reg|registration|id|sample|specimen|"
    r"collected|received|reported|report|page|address|hospital|laboratory|lab|date|time|"
    r"barcode|visit|email|signature|pathologist|method|end of|pin|pincode|city|state)(?![a-z])",
    re.IGNORECASE,
)
_GLUED_FLAG = re.compile(r"(?<=\d)(\*{1,2}|\([HL]\)|[HL]\*?)(?=\s|$)", re.IGNORECASE)
_TIME_UNITS = {"hr", "hrs", "hour", "hours"}


def _prepare(line: str) -> list[str]:
    """Tokens, with "Non Reactive" kept together and "11.2*" split into value and flag."""
    text = re.sub(r"\bnon[\s-]+reactive\b", "Non-Reactive", line.replace("\t", " "), flags=re.I)
    text = re.sub(r"\bnot\s+detected\b", "Not-Detected", text, flags=re.I)
    text = _GLUED_FLAG.sub(r" \1", text)
    text = re.sub(r"\s(?:method|technique|specimen)\s*:.*$", "", text, flags=re.I)
    return [t for t in text.split() if not _JUNK.match(t)][:MAX_TOKENS]


def _is_value(token: str) -> bool:
    return bool(_VALUE.match(token)) or token.lower() in _WORD_VALUES


def _is_flag(token: str) -> bool:
    return token.lower() in _FLAGS


def _is_unit(token: str) -> bool:
    has_letters = bool(re.search(r"[a-zA-Z%µμ]", token))
    plain = token.lower() not in _WORD_VALUES and not _is_flag(token)
    return has_letters and plain and not parse_range(token)


def _split_rest(rest: list[str]) -> tuple[str, str, str]:
    """(flag, unit, range) from what follows the value; the unit may come before or after."""
    flags = [t for t in rest if _is_flag(t)]
    others = [t for t in rest if not _is_flag(t)]
    unit = ""
    if others and _is_unit(others[0]):
        unit = others.pop(0)
        if others and others[0].lower() in _TIME_UNITS:  # "mm/1st hr"
            unit = f"{unit} {others.pop(0)}"
    elif len(others) > 1 and _is_unit(others[-1]):
        unit = others.pop()
    if unit and others and others[-1].lower() == unit.lower():  # "12-15.5 g/dL" repeats it
        others.pop()
    return (flags[0] if flags else ""), unit, " ".join(others)


def _clean_name(name: list[str]) -> bool:
    """A name may start with a number ("25 OH Vitamin D") but never carries a value after a word."""
    seen_word = False
    for token in name:
        if seen_word and _is_value(token):
            return False
        seen_word = seen_word or bool(re.search(r"[A-Za-z]", token))
    return seen_word


def _candidates(tokens: list[str]) -> Iterator[tuple[list[str], str, list[str]]]:
    for i in range(1, len(tokens)):
        name = [t.rstrip(":") for t in tokens[:i]]
        if _is_value(tokens[i]) and _clean_name(name):
            yield name, tokens[i], tokens[i + 1 :]


def _row(name: list[str], value: str, rest: list[str], *, strict: bool) -> ReportRow | None:
    flag, unit, range_text = _split_rest(rest)
    if len(name) > 1 and _is_flag(name[-1]):  # "Hemoglobin L 11.2"
        flag, name = flag or name[-1], name[:-1]
    understood = not range_text or parse_range(range_text) or range_text.lower() in _WORD_VALUES
    if strict and not understood:
        return None
    try:
        return ReportRow(
            name=" ".join(name),
            value=value.replace("Not-Detected", "Not detected"),
            unit=unit[:40],
            range_text=range_text[:80],
            flag=flag,
        )
    except ValidationError:
        return None


def parse_line(line: str) -> ReportRow | None:
    """One report row from one line of text, or None if it doesn't look like a result."""
    if len(line) > MAX_LINE_CHARS or _STOP.match(line):
        return None
    found = list(_candidates(_prepare(line)))
    for name, value, rest in found:
        if row := _row(name, value, rest, strict=True):
            return row
    return _row(*found[0], strict=False) if found else None


def _joined(lines: list[str]) -> Iterator[str]:
    """Rejoin a range a PDF split across lines ("0 -" then "20")."""
    held = ""
    for line in lines:
        if held and _VALUE.match(line.strip()):
            yield f"{held} {line.strip()}"
            held = ""
            continue
        if held:
            yield held
        held = line if re.search(r"\d\s*[-\u2013]\s*$", line) else ""
        if not held:
            yield line
    if held:
        yield held


def _looks_like_result(line: str) -> bool:
    text = line.strip()
    has_both = bool(re.search(r"[A-Za-z]{2}", text)) and bool(re.search(r"\d", text))
    return has_both and len(text) <= MAX_LINE_CHARS and not _STOP.match(text)


def read_lines(text: str) -> tuple[list[ReportRow], list[str]]:
    """Every result row found in the text, plus result-like lines we couldn't read."""
    rows: list[ReportRow] = []
    skipped: list[str] = []
    for line in _joined(text.splitlines()):
        if row := parse_line(line):
            rows.append(row)
        elif _looks_like_result(line):
            skipped.append(line.strip()[:80])
    return rows[:MAX_ROWS], skipped[:MAX_SKIPPED]


def parse_text(text: str) -> list[ReportRow]:
    """Every result row found in the text, in order, up to the row limit."""
    return read_lines(text)[0]
