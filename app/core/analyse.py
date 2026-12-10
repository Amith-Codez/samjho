"""Turn printed report rows into checked results. Pure code: no AI, no network."""

from __future__ import annotations

from app.core import glossary
from app.core.ranges import is_critical, parse_range, status_of, to_number
from app.models import AnalysedRow, Explanation, ReportRow

UNKNOWN = Explanation(
    what="We don't have a reviewed explanation for this test yet.",
    why="Your doctor or the lab can tell you what it measures.",
    source="Samjho",
)


def explanation_for(entry: glossary.Entry | None) -> Explanation:
    """The curated explanation, or a neutral placeholder the AI may later fill."""
    if entry is None:
        return UNKNOWN
    return Explanation(
        what=entry.what, why=entry.why, source="MedlinePlus (NIH)", source_url=entry.url
    )


def analyse_row(row: ReportRow) -> AnalysedRow:
    """Parse the value and range, compare them, and attach the curated explanation."""
    entry = glossary.lookup(row.name)
    rng = parse_range(row.range_text)
    return AnalysedRow(
        name=row.name,
        plain_name=entry.name if entry else row.name,
        category=entry.category if entry else "Other",
        value=row.value,
        number=to_number(row.value),
        unit=row.unit,
        range_text=row.range_text,
        low=rng.low if rng else None,
        high=rng.high if rng else None,
        status=status_of(row.value, row.range_text),
        flag=row.flag,
        critical=is_critical(row.flag),
        unit_note=glossary.unit_note(entry, row.unit),
        explanation=explanation_for(entry),
    )


def analyse(rows: list[ReportRow]) -> list[AnalysedRow]:
    """Analyse every row, keeping the order printed on the report."""
    return [analyse_row(r) for r in rows]
