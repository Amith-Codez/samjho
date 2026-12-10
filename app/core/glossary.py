"""The curated test glossary: plain-language explanations, written once and reviewed."""

from __future__ import annotations

import difflib
import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from app.core import i18n
from app.models import Lang

DATA = Path(__file__).resolve().parents[1] / "data" / "glossary.json"
MATCH_CUTOFF = 0.88
QUALIFIERS = {
    "non",
    "indirect",
    "direct",
    "free",
    "total",
    "ionised",
    "ionized",
    "fasting",
    "random",
    "pp",
    "post",
}


@dataclass(frozen=True)
class Entry:
    """One test as the glossary describes it."""

    id: str
    name: str
    category: str
    what: str
    why: str
    url: str
    units: tuple[str, ...]


def normalise(text: str) -> str:
    """Lower-case, drop punctuation and lab prefixes: "S. Creatinine," -> "creatinine"."""
    cleaned = re.sub(r"[^a-z0-9%+/ ]", " ", text.lower())
    cleaned = re.sub(r"\b(serum|s|plasma|blood|level|levels|test)\b", " ", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def unit_key(unit: str) -> str:
    """A comparable unit: "mg/dL" -> "mg/dl", "µIU/mL" -> "uiu/ml", "x10³/µL" -> "10^3/ul"."""
    key = unit.lower().replace(" ", "").replace("µ", "u").replace("μ", "u")
    key = key.replace("³", "^3").replace("x10", "10").replace("cmm", "cumm")
    return key.replace("thou/ul", "10^3/ul")


@lru_cache(maxsize=1)
def _load() -> tuple[dict[str, Entry], dict[str, str], dict[str, str]]:
    raw = json.loads(DATA.read_text(encoding="utf-8"))
    entries: dict[str, Entry] = {}
    aliases: dict[str, str] = {}
    for item in raw["tests"]:
        units = tuple(unit_key(u) for u in item["units"])
        fields = {k: item[k] for k in ("id", "name", "category", "what", "why", "url")}
        entries[item["id"]] = Entry(**fields, units=units)
        for alias in [item["name"], *item["aliases"]]:
            aliases[normalise(alias)] = item["id"]
    return entries, aliases, dict(raw["terms"])


def entries() -> list[Entry]:
    """Every curated test."""
    return list(_load()[0].values())


def terms() -> dict[str, str]:
    """Abbreviations and units with their plain meanings."""
    return _load()[2]


@lru_cache(maxsize=512)
def lookup(name: str) -> Entry | None:
    """Find a test by any of its names, tolerating small spelling differences."""
    all_entries, aliases, _ = _load()
    key = normalise(name)
    if key in aliases:
        return all_entries[aliases[key]]
    bracket = re.search(r"\(([^)]+)\)", name)
    if bracket and normalise(bracket.group(1)) in aliases:
        return all_entries[aliases[normalise(bracket.group(1))]]
    close = difflib.get_close_matches(key, aliases.keys(), n=1, cutoff=MATCH_CUTOFF)
    if not close or _qualifiers(close[0]) != _qualifiers(key):
        return None  # "Non-HDL" is not "HDL"; "Free T4" is not "T4"
    return all_entries[aliases[close[0]]]


def _qualifiers(name: str) -> set[str]:
    return set(re.split(r"[\s/-]+", name)) & QUALIFIERS


def unit_note(entry: Entry | None, unit: str, lang: Lang = Lang.EN) -> str:
    """A gentle note when a unit is not one this test is usually reported in."""
    if entry is None or not unit.strip() or unit_key(unit) in entry.units:
        return ""
    return i18n.t(lang, "unit_note", usual=entry.units[0], unit=unit)
