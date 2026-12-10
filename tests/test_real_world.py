"""Real report lines, real deployment conditions and the frozen translations."""

from __future__ import annotations

import json
import re

import pytest
from app.core import glossary, i18n
from app.core.analyse import analyse_row
from app.core.ranges import parse_range, status_of, to_number
from app.core.textparse import parse_line, read_lines
from app.main import create_app
from app.models import Lang, ReadRequest, ReportRow, Status
from app.security.middleware import RateLimiter, _client
from fastapi.testclient import TestClient
from pydantic import ValidationError


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app())


LINES = {  # real Indian report lines -> (name, value, unit, range, flag)
    "Hemoglobin 11.2* g/dL 12.0 - 15.5": ("Hemoglobin", "11.2", "g/dL", "12.0 - 15.5", "*"),
    "Hemoglobin 11.2 (L) g/dL 12.0 - 15.5": ("Hemoglobin", "11.2", "g/dL", "12.0 - 15.5", "(L)"),
    "Hemoglobin L 11.2 g/dL 12.0 - 15.5": ("Hemoglobin", "11.2", "g/dL", "12.0 - 15.5", "L"),
    "Hemoglobin 11.2 12.0 - 15.5 g/dL": ("Hemoglobin", "11.2", "g/dL", "12.0 - 15.5", ""),
    "Hemoglobin 11.2 g/dL 12-15.5 g/dL": ("Hemoglobin", "11.2", "g/dL", "12-15.5", ""),
    "Urine Protein Trace Nil": ("Urine Protein", "Trace", "", "Nil", ""),
    "HBsAg Non Reactive Non Reactive": ("HBsAg", "Non-Reactive", "", "Non-Reactive", ""),
    "ESR 28 mm/1st hr 0-20": ("ESR", "28", "mm/1st hr", "0-20", ""),
    "25 OH Vitamin D 18.2 ng/mL 30-100": ("25 OH Vitamin D", "18.2", "ng/mL", "30-100", ""),
    "Urine Microalbumin Present (+) Absent": ("Urine Microalbumin", "Present", "", "Absent", "(+)"),
    "Hemoglobin 11.2 g/dL 12.0 - 15.5 Method: Photometry": (
        "Hemoglobin", "11.2", "g/dL", "12.0 - 15.5", "",
    ),
}  # fmt: skip
PERSONAL = [
    "Phone 9876543210", "Bill No 12345", "Ref. by Dr. Sharma Page 1 of 2", "Pin code 560001",
    "Patient Age 45 Yrs", "Sample collected on 12/11/2025 10:30",
]  # fmt: skip


@pytest.mark.parametrize(("line", "want"), LINES.items())
def test_parser_reads_real_lines_exactly(line: str, want: tuple[str, ...]) -> None:
    row = parse_line(line)
    assert row is not None
    assert (row.name, row.value, row.unit, row.range_text, row.flag) == want


@pytest.mark.parametrize("line", PERSONAL)
def test_personal_details_never_become_tests(line: str) -> None:
    assert parse_line(line) is None


def test_unreadable_lines_are_returned_and_pdf_breaks_rejoined() -> None:
    rows, skipped = read_lines("Pus Cells 4-6 /hpf 0-5\nESR 32 mm/hr 0 -\n20\nPhone 98765")
    assert skipped == ["Pus Cells 4-6 /hpf 0-5"]
    assert rows[0].range_text == "0 - 20"
    assert parse_line("x " * 150) is None  # long lines are refused, not parsed slowly


def test_tiered_ranges_are_shown_as_printed_not_guessed() -> None:
    row = parse_line("Vitamin D 18 ng/mL Deficiency: <20 Insufficiency: 20-30 Sufficiency: 30-100")
    assert row is not None and row.value == "18"
    assert status_of(row.value, row.range_text) is Status.NO_RANGE


def test_numbers_ranges_and_words() -> None:
    assert to_number("4,5") == 4.5 and to_number("7,400") == 7400 and to_number("4-6") is None
    assert parse_range("(12.0 - 15.5) g/dL") is not None and parse_range("4.0 to 5.6 %") is not None
    assert status_of("4-6", "0-5") is Status.NO_RANGE
    assert status_of("Nil", "Absent") is Status.WITHIN
    assert status_of("Non Reactive", "Non-Reactive") is Status.WITHIN


def test_the_labs_own_flag_wins_over_a_boundary_value() -> None:
    row = analyse_row(ReportRow(name="Potassium", value="5.1", range_text="3.5 - 5.1", flag="H"))
    assert row.status is Status.ABOVE and "lab" in row.lab_note
    plain = analyse_row(ReportRow(name="Potassium", value="5.1", range_text="3.5 - 5.1"))
    assert plain.status is Status.WITHIN and plain.lab_note == ""


@pytest.mark.parametrize("name", ["Non-HDL Cholesterol", "Indirect Bilirubin", "Free T3 Index"])
def test_fuzzy_matching_never_drops_a_qualifier(name: str) -> None:
    entry = glossary.lookup(name)
    assert entry is None or entry.name.lower().split()[0] in name.lower()


def test_urea_and_bun_are_different_tests() -> None:
    urea, bun = glossary.lookup("Blood Urea"), glossary.lookup("BUN")
    assert urea is not None and bun is not None and urea.id != bun.id


@pytest.mark.parametrize("lang", ["hi", "te"])
def test_frozen_translations_are_complete_and_safe(lang: str) -> None:
    data = json.loads((i18n.DATA / f"{lang}.json").read_text(encoding="utf-8"))
    english = {**i18n.EN, **{f"g_{e.id}_{f}": getattr(e, f) for e in glossary.entries()
                             for f in ("what", "why")}}  # fmt: skip
    assert set(english) <= set(data)
    for key, text in english.items():
        assert set(re.findall(r"\{\w+\}", text)) == set(re.findall(r"\{\w+\}", data[key])), key
    banned = r"(?<!अ)स्वस्थ|सामान्य|సాధారణ|ఆరోగ్యకర|normal|healthy"
    script = r"[ऀ-ॿ]" if lang == "hi" else r"[ఀ-౿]"
    for key, text in data.items():
        assert not re.search(banned, text), key
        stray = [c for c in text if ord(c) > 0x24F and not re.match(script, c)]
        assert all(c in "\u200c\u200d\u2013\u2014\u2018\u2019\u201c\u201d\u2026" for c in stray)


def test_request_shapes_are_strict() -> None:
    with pytest.raises(ValidationError):
        ReadRequest(kind="image", mime="application/pdf", data="eA==")
    with pytest.raises(ValidationError):
        ReadRequest(kind="text", data="a" * 50_001)
    assert ReadRequest(kind="pdf", mime="application/pdf", data="eA==").kind == "pdf"


def test_chunked_bodies_are_refused_and_api_answers_are_never_cached(client: TestClient) -> None:
    body = json.dumps({"kind": "text", "data": "Haemoglobin 11 g/dL 12-15"})
    chunked = client.post(
        "/api/read", content=iter([body.encode()]), headers={"content-type": "application/json"}
    )
    assert chunked.status_code == 411
    assert client.get("/api/health").headers["cache-control"] == "no-store"


def test_forwarded_ip_header_is_trusted_only_on_vercel(monkeypatch: pytest.MonkeyPatch) -> None:
    class Req:
        def __init__(self) -> None:
            self.headers = {"x-vercel-forwarded-for": "1.2.3.4"}
            self.client = type("C", (), {"host": "9.9.9.9"})()

    monkeypatch.delenv("VERCEL", raising=False)
    assert _client(Req()) == "9.9.9.9"  # type: ignore[arg-type]
    monkeypatch.setenv("VERCEL", "1")
    assert _client(Req()) == "1.2.3.4"  # type: ignore[arg-type]


def test_rate_limiter_forgets_idle_callers() -> None:
    limiter = RateLimiter({"/x": 1}, window_s=1)
    for i in range(5_002):
        limiter.allow(f"ip{i}", "/x", now=0)
    limiter.allow("late", "/x", now=10)
    assert len(limiter._hits) == 1


def test_summary_and_questions_follow_the_language() -> None:
    rows = [ReportRow(name="Haemoglobin", value="9.8", unit="g/dL", range_text="12 - 15")]
    analysed = [analyse_row(r, Lang.HI) for r in rows]
    assert analysed[0].explanation.what != analyse_row(rows[0]).explanation.what
    assert i18n.t(Lang.TE, "summary_within_many", checked=3).count("3") == 1
