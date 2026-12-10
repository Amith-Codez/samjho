"""Glossary lookup, analysis, summary sentences, doctor questions and comparisons."""

from __future__ import annotations

from datetime import date

import pytest
from app.core import glossary, i18n
from app.core.analyse import analyse, analyse_row
from app.core.compare import compare
from app.core.questions import GENERAL_KEYS, MAX_QUESTIONS, questions_for
from app.core.samples import EARLIER, LATEST
from app.core.summary import summarise
from app.models import CompareRequest, DatedReport, Lang, ReportRow, Status


def row(name: str, value: str, unit: str = "", rng: str = "", flag: str = "") -> ReportRow:
    return ReportRow(name=name, value=value, unit=unit, range_text=rng, flag=flag)


@pytest.mark.parametrize(
    ("printed", "plain"),
    [
        ("Hb", "Haemoglobin"),
        ("S. Creatinine", "Creatinine"),
        ("Serum TSH", "TSH"),
        ("Haemoglobin (Hb)", "Haemoglobin"),
        ("Total WBC Count", "White blood cell count"),
        ("Hemoglobn", "Haemoglobin"),
    ],
)
def test_lookup_handles_aliases_prefixes_brackets_and_typos(printed: str, plain: str) -> None:
    entry = glossary.lookup(printed)
    assert entry is not None and entry.name == plain


def test_unknown_tests_are_not_guessed() -> None:
    assert glossary.lookup("Mean Platelet Volume (MPV)") is None
    assert glossary.lookup("Zzyzx factor") is None


def test_glossary_is_complete_and_sourced() -> None:
    entries = glossary.entries()
    assert len(entries) >= 45
    assert all(e.url.startswith("https://medlineplus.gov/") and e.what and e.why for e in entries)
    assert len({e.id for e in entries}) == len(entries)


def test_analyse_row_explains_flags_and_notes_units() -> None:
    hb = analyse_row(row("Hb", "11.2", "g/dL", "12.0 - 15.5", "L"))
    assert (hb.status, hb.low, hb.high, hb.plain_name) == (Status.BELOW, 12.0, 15.5, "Haemoglobin")
    assert hb.explanation.source_url.startswith("https://medlineplus.gov/")
    odd = analyse_row(row("Haemoglobin", "11200", "mg/dL", "12000 - 15500"))
    assert odd.unit_note
    crit = analyse_row(row("Potassium", "6.9", "mmol/L", "3.5 - 5.1", "Critical"))
    assert crit.critical and crit.status is Status.ABOVE
    unknown = analyse_row(row("Zzyzx factor", "3"))
    assert unknown.status is Status.NO_RANGE and not unknown.explanation.ai_written


def test_summary_sentences_are_neutral_and_point_to_a_doctor() -> None:
    cases = [
        analyse(LATEST.rows),
        analyse([row("TSH", "2", "µIU/mL", "0.4 - 4.0")]),
        analyse([row("Zzyzx", "3")]),
    ]
    for rows in cases:
        sentence = summarise(rows).sentence.lower()
        assert "doctor" in sentence
        assert "normal" not in sentence and "healthy" not in sentence
    first = summarise(cases[0])
    assert (first.total, first.within, first.outside, first.no_range) == (14, 8, 6, 0)


def test_questions_put_critical_first_and_are_capped() -> None:
    rows = analyse(
        [
            row("Hb", "11.2", "g/dL", "12 - 15.5"),
            row("Potassium", "6.9", "mmol/L", "3.5 - 5.1", "Critical"),
        ]
    )
    questions = questions_for(rows)
    assert "Potassium" in questions[0] and "Haemoglobin" in questions[1]
    assert questions[-1] in [i18n.t(Lang.EN, k) for k in GENERAL_KEYS]
    many = analyse([row(f"Test {i}", "9", "", "1 - 2") for i in range(12)])
    assert len(questions_for(many)) == MAX_QUESTIONS


def test_compare_matches_by_test_and_unit_only() -> None:
    result = compare(CompareRequest(earlier=EARLIER, later=LATEST))
    by_name = {c.name: c for c in result.changes}
    assert by_name["Haemoglobin"].direction == "up" and by_name[
        "Haemoglobin"
    ].delta == pytest.approx(0.6)
    assert by_name["LDL cholesterol"].direction == "down"
    assert "Platelet count" in result.only_later
    assert result.earlier_on == date(2026, 6, 10)


def test_compare_refuses_different_units_and_words() -> None:
    earlier = DatedReport(
        rows=[
            row("Haemoglobin", "112", "g/L"),
            row("Urine sugar", "Negative"),
            row("TSH", "2", "µIU/mL"),
        ]
    )
    later = DatedReport(
        rows=[row("Hb", "11.2", "g/dL"), row("Urine sugar", "Positive"), row("TSH", "2", "uIU/ml")]
    )
    changes = {c.name: c for c in compare(CompareRequest(earlier=earlier, later=later)).changes}
    assert (
        changes["Haemoglobin"].direction == "not_compared"
        and "Units differ" in changes["Haemoglobin"].note
    )
    assert (
        changes["Urine sugar"].direction == "not_compared"
        and "not numbers" in changes["Urine sugar"].note
    )
    assert changes["TSH"].direction == "same"
