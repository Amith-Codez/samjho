"""Every sentence Samjho writes itself, in English, Hindi and Telugu.

Hindi and Telugu were machine-translated once at build time (scripts/translate.py), frozen in
app/data/i18n/*.json and checked by tests: same placeholders, no numbers changed, no words for
"normal" or "healthy". At runtime nothing is translated by AI, so numbers never pass through a
model and every sentence a user reads in any language is fixed, reviewable text.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from app.models import Lang

DATA = Path(__file__).resolve().parents[1] / "data" / "i18n"

EN: dict[str, str] = {
    "summary_none": (
        "Your report has no reference ranges we could read, so we explain each test without "
        "comparing. Your doctor can tell you what the values mean for you."
    ),
    "summary_outside_one": (
        "{within} of {checked} results are within the ranges printed on your report. {names} is "
        "outside. Values outside a range are common and are not a diagnosis; please go through "
        "them with your doctor."
    ),
    "summary_outside_many": (
        "{within} of {checked} results are within the ranges printed on your report. {names} are "
        "outside. Values outside a range are common and are not a diagnosis; please go through "
        "them with your doctor."
    ),
    "summary_within_one": (
        "The one result with a printed range is within the range on your report. Your doctor can "
        "tell you what it means for you."
    ),
    "summary_within_many": (
        "All {checked} results with a printed range are within the ranges on your report. Your "
        "doctor can tell you what they mean for you."
    ),
    "and": "and",
    "q_critical": (
        "My report marks {name} ({value}) as critical. What should I do next, and how soon?"
    ),
    "q_above": (
        "My {name} is {value}, above the range printed on my report{printed}. "
        "What could this mean for me?"
    ),
    "q_below": (
        "My {name} is {value}, below the range printed on my report{printed}. "
        "What could this mean for me?"
    ),
    "q_different": (
        "My {name} is {value}, different from the result printed as the reference on my "
        "report{printed}. What could this mean for me?"
    ),
    "q_general_1": "Which of these results matter most for me, and why?",
    "q_general_2": (
        "Could my medicines, food, exercise or a recent illness have affected any of these results?"
    ),
    "q_general_3": "Do any of these results need a repeat test or a follow-up, and when?",
    "q_general_4": "Is there anything in this report you would like to watch over time?",
    "unit_note": (
        "This test is usually reported in {usual}, not {unit}. Different units give different "
        "numbers, so compare it only with the range printed beside it."
    ),
    "lab_flag": "Your lab marked this {flag}, so we follow the lab's own flag.",
    "unknown_what": "We don't have a reviewed explanation for this test yet.",
    "unknown_why": "Your doctor or the lab can tell you what it measures.",
    "note_ai_one": "1 explanation was written by AI and checked by the Safety Guard.",
    "note_ai_many": "{count} explanations were written by AI and checked by the Safety Guard.",
    "note_ai_english": (
        "Explanations written by AI are shown in English, because the Safety Guard checks "
        "English text."
    ),
    "note_ai_offline": "Some tests have no explanation yet because the AI is offline.",
    "ui_within": "Within range",
    "ui_above": "Above range",
    "ui_below": "Below range",
    "ui_different": "Differs from the reference",
    "ui_no_range": "Not compared",
    "ui_critical": "Marked critical by the lab",
    "ui_disclaimer": (
        "Samjho explains; it doesn't diagnose. Please go through your results with a doctor or "
        "qualified healthcare professional."
    ),
    "ui_printed": "Range printed on your report",
    "ui_about": "About this test",
    "ui_questions": "Questions for your doctor",
    "ui_results": "Your results",
    "ui_table": "Summary table",
    "ui_test": "Test",
    "ui_result": "Your result",
    "ui_status": "Status",
    "ui_what": "What it is",
    "ui_why": "Why doctors check it",
    "ui_glance": "At a glance",
    "ui_outside": "Outside range",
    "ui_checked": "Tests checked: {count}",
    "ui_no_printed": "Your report did not print a range for this test.",
    "ui_next": "What to do next",
    "ui_next_text": (
        "Take this page to your doctor and go through the questions together. If you feel "
        "unwell, don't wait for an appointment: contact a doctor or hospital now."
    ),
}


@lru_cache(maxsize=4)
def _strings(lang: Lang) -> dict[str, str]:
    if lang is Lang.EN:
        return EN
    data: dict[str, str] = json.loads((DATA / f"{lang.value}.json").read_text(encoding="utf-8"))
    return data


def t(lang: Lang, key: str, **values: object) -> str:
    """A fixed sentence in ``lang`` (English if missing) with code-supplied values filled in."""
    template = _strings(lang).get(key) or EN.get(key) or _strings(lang)[key]
    return template.format(**values)


def maybe(lang: Lang, key: str) -> str | None:
    """A translated sentence if one exists for this language, else None."""
    return None if lang is Lang.EN else _strings(lang).get(key)


def ui(lang: Lang) -> dict[str, str]:
    """Interface labels for the result screen ({count}-style slots are filled in the browser)."""
    return {k: _strings(lang).get(k) or EN[k] for k in EN if k.startswith("ui_")}
