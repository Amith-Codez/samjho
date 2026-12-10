"""Neutral questions a patient may want to ask, built from the results by code."""

from __future__ import annotations

from app.core import i18n
from app.models import AnalysedRow, Lang, Status

MAX_QUESTIONS = 8
_KEY = {Status.ABOVE: "q_above", Status.BELOW: "q_below", Status.DIFFERENT: "q_different"}
GENERAL_KEYS = ("q_general_1", "q_general_2", "q_general_3", "q_general_4")


def _about(row: AnalysedRow, lang: Lang) -> str:
    value = f"{row.value} {row.unit}".strip()
    if row.critical:
        return i18n.t(lang, "q_critical", name=row.plain_name, value=value)
    printed = f" ({row.range_text})" if row.range_text else ""
    return i18n.t(lang, _KEY[row.status], name=row.plain_name, value=value, printed=printed)


def questions_for(rows: list[AnalysedRow], lang: Lang = Lang.EN) -> list[str]:
    """One question per flagged value (critical ones first), then general questions."""
    flagged = [r for r in rows if r.critical or r.status in _KEY]
    flagged.sort(key=lambda r: not r.critical)
    specific = [_about(r, lang) for r in flagged[: MAX_QUESTIONS - 2]]
    general = [i18n.t(lang, key) for key in GENERAL_KEYS]
    return [*specific, *general][:MAX_QUESTIONS]
