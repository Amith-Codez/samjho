"""Typed shapes for everything that crosses the API boundary. Unknown fields are rejected."""

from __future__ import annotations

from datetime import date
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Short = Annotated[str, StringConstraints(strip_whitespace=True, max_length=80)]
Tiny = Annotated[str, StringConstraints(strip_whitespace=True, max_length=40)]
MAX_ROWS = 80
MAX_TEXT_CHARS = 50_000  # pasted report text; keeps the line parser fast
MAX_UPLOAD_B64_CHARS = 4_200_000  # 3 MB file once base64-encoded
FILE_MIMES = {"pdf": {"application/pdf"}, "image": {"image/png", "image/jpeg", "image/webp"}}


class Strict(BaseModel):
    """Base model: strict about unknown fields, immutable once built."""

    model_config = ConfigDict(extra="forbid", frozen=True)


class Status(StrEnum):
    """Where a value sits against the reference range printed on the report."""

    WITHIN = "within"
    BELOW = "below"
    ABOVE = "above"
    DIFFERENT = "different"  # a word result (e.g. "Positive") that differs from the reference
    NO_RANGE = "no_range"


class Lang(StrEnum):
    """Languages the explanations can be shown and read aloud in."""

    EN = "en"
    HI = "hi"
    TE = "te"


class ReportRow(Strict):
    """One line of a lab report, exactly as printed."""

    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
    value: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=30)]
    unit: Tiny = ""
    range_text: Short = ""
    flag: Tiny = ""


class ExplainRequest(Strict):
    """Rows to explain and the language to explain them in."""

    rows: list[ReportRow] = Field(min_length=1, max_length=MAX_ROWS)
    lang: Lang = Lang.EN


class DatedReport(Strict):
    """A report with the date the sample was taken, for comparisons."""

    rows: list[ReportRow] = Field(min_length=1, max_length=MAX_ROWS)
    taken_on: date | None = None


class CompareRequest(Strict):
    """Two reports to compare, oldest first."""

    earlier: DatedReport
    later: DatedReport


class ReadRequest(Strict):
    """A report to read: a PDF or photo as base64, or pasted text."""

    kind: Literal["pdf", "image", "text"]
    mime: Tiny = ""
    data: Annotated[str, StringConstraints(min_length=1, max_length=MAX_UPLOAD_B64_CHARS)]

    @model_validator(mode="after")
    def _kind_matches(self) -> ReadRequest:
        """A PDF must say it is a PDF, a photo an image, and text must be a sane size."""
        if self.kind == "text":
            if len(self.data) > MAX_TEXT_CHARS:
                raise ValueError("Pasted text can be up to 50,000 characters.")
        elif self.mime not in FILE_MIMES[self.kind]:
            raise ValueError("The file type does not match.")
        return self


class Explanation(Strict):
    """What a test measures and why it is done, with where the words came from."""

    what: str
    why: str
    source: str
    source_url: str = ""
    ai_written: bool = False


class AnalysedRow(Strict):
    """A report line after the code checks: parsed numbers, status and explanation."""

    name: str
    plain_name: str
    category: str
    value: str
    number: float | None
    unit: str
    range_text: str
    low: float | None
    high: float | None
    status: Status
    flag: str
    critical: bool
    unit_note: str
    lab_note: str = ""
    explanation: Explanation


class Summary(Strict):
    """Counts and one neutral sentence about the whole report."""

    total: int
    within: int
    outside: int
    no_range: int
    sentence: str


class SafetyReport(Strict):
    """What the Safety Guard checked on this answer."""

    rules: int
    sentences_checked: int
    sentences_removed: int
    passed: bool


class Term(Strict):
    """An abbreviation or unit found on the report, decoded."""

    term: str
    meaning: str


class ExplainResult(Strict):
    """Everything the explanation screen shows."""

    rows: list[AnalysedRow]
    summary: Summary
    questions: list[str]
    terms: list[Term]
    safety: SafetyReport
    lang: Lang
    provider: str
    notes: list[str]
    labels: dict[str, str] = Field(default_factory=dict)


class ReadResult(Strict):
    """Rows read from a file or text, for the user to check before explaining."""

    rows: list[ReportRow]
    method: Literal["pdf-text", "text", "ai"]
    provider: str
    notes: list[str]
    skipped: list[str] = Field(default_factory=list)


class Change(Strict):
    """One test compared across two reports."""

    name: str
    unit: str
    before: str
    after: str
    delta: float | None
    direction: Literal["up", "down", "same", "not_compared"]
    status_before: Status
    status_after: Status
    note: str


class CompareResult(Strict):
    """A side-by-side of two reports, matched by test name and unit."""

    earlier_on: date | None
    later_on: date | None
    changes: list[Change]
    only_earlier: list[str]
    only_later: list[str]
