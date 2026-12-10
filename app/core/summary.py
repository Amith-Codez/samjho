"""One neutral sentence about the whole report. It never says "healthy" or "normal".

The sentence is a fixed, pre-translated template; code fills in the counts and names, so no
number ever passes through a language model.
"""

from __future__ import annotations

from app.core import i18n
from app.models import AnalysedRow, Lang, Status, Summary

_OUTSIDE = {Status.ABOVE, Status.BELOW, Status.DIFFERENT}


def _names(rows: list[AnalysedRow], lang: Lang) -> str:
    names = [r.plain_name for r in rows]
    if len(names) == 1:
        return names[0]
    return f"{', '.join(names[:-1])} {i18n.t(lang, 'and')} {names[-1]}"


def _key(outside: int, checked: int) -> str:
    if not checked:
        return "summary_none"
    if outside:
        return "summary_outside_one" if outside == 1 else "summary_outside_many"
    return "summary_within_one" if checked == 1 else "summary_within_many"


def summarise(rows: list[AnalysedRow], lang: Lang = Lang.EN) -> Summary:
    """Count results against the report's own ranges and describe them calmly."""
    outside = [r for r in rows if r.status in _OUTSIDE]
    no_range = sum(r.status is Status.NO_RANGE for r in rows)
    within = len(rows) - len(outside) - no_range
    checked = within + len(outside)
    sentence = i18n.t(
        lang,
        _key(len(outside), checked),
        within=within,
        checked=checked,
        names=_names(outside, lang) if outside else "",
    )
    return Summary(
        total=len(rows), within=within, outside=len(outside), no_range=no_range, sentence=sentence
    )
