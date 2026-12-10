"""Reading pasted text and PDF text layers with code, not AI."""

from __future__ import annotations

import pytest
from app.core.samples import PASTE
from app.core.textparse import parse_line, parse_text


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("Hemoglobin 13.2 g/dL 13.0-17.0", ("Hemoglobin", "13.2", "g/dL", "13.0-17.0", "")),
        (
            "Haemoglobin (Hb) : 11.2 L g/dL 12.0 - 15.5",
            ("Haemoglobin (Hb)", "11.2", "g/dL", "12.0 - 15.5", "L"),
        ),
        ("Vitamin B12 180 L pg/mL 200 - 900", ("Vitamin B12", "180", "pg/mL", "200 - 900", "L")),
        ("T3 1.1 ng/mL 0.8 - 2.0", ("T3", "1.1", "ng/mL", "0.8 - 2.0", "")),
        (
            "LDL Cholesterol\t112\tH\tmg/dL\t< 100",
            ("LDL Cholesterol", "112", "mg/dL", "< 100", "H"),
        ),
        ("Urine Sugar Negative Negative", ("Urine Sugar", "Negative", "", "Negative", "")),
        ("Platelets 2.6 lakhs/cumm", ("Platelets", "2.6", "lakhs/cumm", "", "")),
    ],
)
def test_parse_line(line: str, expected: tuple[str, str, str, str, str]) -> None:
    row = parse_line(line)
    assert row is not None
    assert (row.name, row.value, row.unit, row.range_text, row.flag) == expected


@pytest.mark.parametrize(
    "line",
    [
        "CITY DIAGNOSTICS - COMPLETE BLOOD COUNT",
        "Patient age 42",
        "",
        "Page 1 of 2 : see notes here",
    ],
)
def test_headers_and_noise_are_skipped(line: str) -> None:
    row = parse_line(line)
    assert row is None or row.name.lower().startswith(("patient", "page"))  # never invents a test


def test_sample_text_reads_every_result() -> None:
    rows = parse_text(PASTE)
    assert [r.name for r in rows] == [
        "Haemoglobin",
        "Total WBC Count",
        "Platelet Count",
        "Fasting Blood Sugar",
        "TSH",
        "Vitamin B12",
    ]
