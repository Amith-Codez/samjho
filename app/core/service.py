"""The two journeys: read a report into rows, and explain checked rows in plain language."""

from __future__ import annotations

import asyncio
from collections import OrderedDict
from typing import Literal

from app.core import ai, files, glossary, i18n
from app.core.analyse import analyse
from app.core.questions import questions_for
from app.core.safety import RULES, Guard, points_to_care, violations
from app.core.summary import summarise
from app.core.textparse import read_lines
from app.llm.client import AIUnavailableError, Chain
from app.models import (
    AnalysedRow,
    ExplainRequest,
    ExplainResult,
    Explanation,
    Lang,
    ReadRequest,
    ReadResult,
    ReportRow,
    SafetyReport,
    Term,
)

Method = Literal["pdf-text", "text", "ai"]
MIN_TEXT_ROWS = 3
CACHE_SIZE = 256
AI_READ_NOTE = "Read by AI. Please check every value against your report."
_explained: OrderedDict[str, Explanation] = OrderedDict()


class UnreadableReportError(ValueError):
    """The report couldn't be read; the message is safe to show to the user."""


async def read(req: ReadRequest, client: Chain | None) -> ReadResult:
    """Text and text-layer PDFs are parsed by code; only photos and scans need the AI."""
    if req.kind == "text":
        return await _from_text(req.data, client)
    blob = files.decode(req.data, req.mime)
    if req.kind == "pdf":
        text = await asyncio.to_thread(files.pdf_text, blob)
        rows, skipped = await asyncio.to_thread(read_lines, text)
        if len(rows) >= MIN_TEXT_ROWS or client is None or not client.can_read_files:
            return _result(rows, "pdf-text", "Code", [], skipped)
    if client is None or not client.can_read_files:
        raise UnreadableReportError(
            "Reading photos needs the AI, which is offline. Type the values instead."
        )
    try:
        rows, provider = await ai.read_file(client, blob, req.mime)
    except AIUnavailableError as exc:
        raise UnreadableReportError(
            "We couldn't read this file right now. Try again or type the values."
        ) from exc
    return _result(rows, "ai", provider, [AI_READ_NOTE])


async def _from_text(text: str, client: Chain | None) -> ReadResult:
    rows, skipped = await asyncio.to_thread(read_lines, text)
    if len(rows) >= MIN_TEXT_ROWS or client is None:
        return _result(rows, "text", "Code", [], skipped)
    try:
        ai_rows, provider = await ai.read_text(client, text)
    except AIUnavailableError:
        return _result(rows, "text", "Code", [], skipped)
    if len(ai_rows) > len(rows):
        return _result(ai_rows, "ai", provider, [AI_READ_NOTE])
    return _result(rows, "text", "Code", [], skipped)


def _result(
    rows: list[ReportRow],
    method: Method,
    provider: str,
    notes: list[str],
    skipped: list[str] | None = None,
) -> ReadResult:
    if not rows:
        raise UnreadableReportError(
            "We couldn't find test results here. Each line needs a test name and a value, "
            "for example: Haemoglobin 11.2 g/dL 12.0 - 15.5"
        )
    return ReadResult(
        rows=rows, method=method, provider=provider, notes=notes, skipped=skipped or []
    )


async def explain(req: ExplainRequest, client: Chain | None) -> ExplainResult:
    """Check every value in code and explain it with fixed, pre-translated sentences.

    The only AI text is the explanation of a test our glossary doesn't cover. It is checked by
    the Safety Guard and always shown in English, because the guard's rules read English.
    """
    guard = Guard()
    lang = req.lang
    notes: list[str] = []
    rows, provider = await _fill_unknown(analyse(req.rows, lang), client, guard, notes, lang)
    summary = summarise(rows, lang)
    ai_rows = [r.explanation for r in rows if r.explanation.ai_written]
    shown = [s for e in ai_rows for s in (e.what, e.why)]
    safety = SafetyReport(
        rules=len(RULES),
        sentences_checked=guard.checked,
        sentences_removed=guard.removed,
        passed=all(not violations(s) for s in shown) and points_to_care(summarise(rows).sentence),
    )
    return ExplainResult(
        rows=rows,
        summary=summary,
        questions=questions_for(rows, lang),
        terms=terms_found(rows),
        safety=safety,
        lang=lang,
        provider=provider,
        notes=notes,
        labels=i18n.ui(lang),
    )


async def _fill_unknown(
    rows: list[AnalysedRow], client: Chain | None, guard: Guard, notes: list[str], lang: Lang
) -> tuple[list[AnalysedRow], str]:
    missing = sorted({r.name for r in rows if glossary.lookup(r.name) is None} - set(_explained))
    missing = [n for n in missing if ai.explainable(n)]
    provider = "Curated glossary"
    if missing and client is not None:
        try:
            found, provider = await ai.explain_unknown(client, missing)
            _remember(found)
        except AIUnavailableError:
            notes.append(i18n.t(lang, "note_ai_offline"))
    filled = [_with_ai(r, _explained[r.name], guard) if r.name in _explained else r for r in rows]
    count = sum(r.explanation.ai_written for r in filled)
    if count:
        key = "note_ai_one" if count == 1 else "note_ai_many"
        notes.append(i18n.t(lang, key, count=count))
        if lang is not Lang.EN:
            notes.append(i18n.t(lang, "note_ai_english"))
    return filled, provider


def _with_ai(row: AnalysedRow, cached: Explanation, guard: Guard) -> AnalysedRow:
    """Attach an AI explanation, checking it here so every response proves its own safety."""
    checked = cached.model_copy(
        update={"what": guard.clean(cached.what), "why": guard.clean(cached.why)}
    )
    return row.model_copy(update={"explanation": checked})


def _remember(found: dict[str, Explanation]) -> None:
    for name, explanation in found.items():
        _explained[name] = explanation
        _explained.move_to_end(name)
    while len(_explained) > CACHE_SIZE:
        _explained.popitem(last=False)


def terms_found(rows: list[AnalysedRow]) -> list[Term]:
    """Units, flags and words on this report, decoded once each."""
    known = glossary.terms()
    shown = [("reference range", "Reference range")]
    shown += [(glossary.unit_key(r.unit), r.unit) for r in rows if r.unit]
    shown += [(r.flag.lower(), r.flag.upper()) for r in rows if r.flag.lower() in ("h", "l")]
    seen: dict[str, Term] = {}
    for key, label in shown:
        if key in known and key not in seen:
            seen[key] = Term(term=label, meaning=known[key])
    return list(seen.values())
