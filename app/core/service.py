"""The two journeys: read a report into rows, and explain checked rows in plain language."""

from __future__ import annotations

from collections import OrderedDict
from typing import Literal

from app.core import ai, files, glossary
from app.core.analyse import analyse
from app.core.questions import questions_for
from app.core.safety import RULES, Guard, points_to_care
from app.core.summary import summarise
from app.core.textparse import parse_text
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
_explained: OrderedDict[str, Explanation] = OrderedDict()


class UnreadableReportError(ValueError):
    """The report couldn't be read; the message is safe to show to the user."""


async def read(req: ReadRequest, client: Chain | None) -> ReadResult:
    """Text and text-layer PDFs are parsed by code; only photos and scans need the AI."""
    if req.kind == "text":
        return await _from_text(req.data, client)
    blob = files.decode(req.data, req.mime)
    if req.kind == "pdf":
        text = files.pdf_text(blob)
        rows = parse_text(text)
        if len(rows) >= MIN_TEXT_ROWS or client is None or not client.can_read_files:
            return _result(rows, "pdf-text", "Code", [])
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
    return _result(
        rows, "ai", provider, ["Read by AI. Please check every value against your report."]
    )


async def _from_text(text: str, client: Chain | None) -> ReadResult:
    rows = parse_text(text)
    if len(rows) >= MIN_TEXT_ROWS or client is None:
        return _result(rows, "text", "Code", [])
    try:
        ai_rows, provider = await ai.read_text(client, text)
    except AIUnavailableError:
        return _result(rows, "text", "Code", [])
    best = ai_rows if len(ai_rows) > len(rows) else rows
    used_ai = best is ai_rows
    return _result(best, "ai" if used_ai else "text", provider if used_ai else "Code", [])


def _result(rows: list[ReportRow], method: Method, provider: str, notes: list[str]) -> ReadResult:
    if not rows:
        raise UnreadableReportError(
            "We couldn't find any test results. Check the file, or type the values."
        )
    return ReadResult(rows=rows, method=method, provider=provider, notes=notes)


async def explain(req: ExplainRequest, client: Chain | None) -> ExplainResult:
    """Check every value in code, explain it, ask neutral questions, optionally translate."""
    guard = Guard()
    rows = analyse(req.rows)
    notes: list[str] = []
    rows, provider = await _fill_unknown(rows, client, guard, notes)
    english = summarise(rows)
    summary = english
    questions = questions_for(rows)
    lang = req.lang
    if lang is not Lang.EN:
        rows, summary_text, questions, lang = await _translate(
            rows=rows,
            summary=summary.sentence,
            questions=questions,
            lang=req.lang,
            client=client,
            notes=notes,
        )
        summary = summary.model_copy(update={"sentence": guard.clean(summary_text)})
    safety = SafetyReport(
        rules=len(RULES) + 1,
        sentences_checked=guard.checked,
        sentences_removed=guard.removed,
        passed=points_to_care(english.sentence),
    )
    return ExplainResult(
        rows=rows,
        summary=summary,
        questions=questions,
        terms=terms_found(rows),
        safety=safety,
        lang=lang,
        provider=provider,
        notes=notes,
    )


async def _fill_unknown(
    rows: list[AnalysedRow], client: Chain | None, guard: Guard, notes: list[str]
) -> tuple[list[AnalysedRow], str]:
    missing = sorted({r.name for r in rows if glossary.lookup(r.name) is None} - set(_explained))
    provider = "Curated glossary"
    if missing and client is not None:
        try:
            found, provider = await ai.explain_unknown(client, missing, guard)
            _remember(found)
        except AIUnavailableError:
            notes.append("Some tests have no explanation yet because the AI is offline.")
    ai_rows = [r for r in rows if r.name in _explained]
    if ai_rows:
        noun = "explanation was" if len(ai_rows) == 1 else "explanations were"
        notes.append(f"{len(ai_rows)} {noun} written by AI and checked by the Safety Guard.")
    filled = [_with_ai(r, _explained[r.name], guard) if r.name in _explained else r for r in rows]
    return filled, provider


def _with_ai(row: AnalysedRow, cached: Explanation, guard: Guard) -> AnalysedRow:
    """Attach an AI explanation, re-checking it so every response proves its own safety."""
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


async def _translate(
    *,
    rows: list[AnalysedRow],
    summary: str,
    questions: list[str],
    lang: Lang,
    client: Chain | None,
    notes: list[str],
) -> tuple[list[AnalysedRow], str, list[str], Lang]:
    texts = [t for r in rows for t in (r.explanation.what, r.explanation.why, r.unit_note)]
    texts += [summary, *questions]
    if client is None:
        notes.append("Translation needs the AI, which is offline, so this is in English.")
        return rows, summary, questions, Lang.EN
    try:
        out = await ai.translate(client, [t or "-" for t in texts], lang)
    except AIUnavailableError:
        notes.append("Translation is unavailable right now, so this is in English.")
        return rows, summary, questions, Lang.EN
    notes.append("Translated by AI from the checked English text.")
    translated = [_swap(r, out[i * 3 : i * 3 + 3]) for i, r in enumerate(rows)]
    base = len(rows) * 3
    return translated, out[base], out[base + 1 :], lang


def _swap(row: AnalysedRow, parts: list[str]) -> AnalysedRow:
    what, why, note = parts
    explanation = row.explanation.model_copy(update={"what": what, "why": why})
    return row.model_copy(
        update={"explanation": explanation, "unit_note": note if row.unit_note else ""}
    )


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
