"""Turn printed report rows into checked results. Pure code: no AI, no network."""

from __future__ import annotations

from app.core import glossary, i18n
from app.core.ranges import is_critical, parse_range, status_of, to_number
from app.models import AnalysedRow, Explanation, Lang, ReportRow, Status

FLAG_HIGH = {"h", "high", "h*", "hh", "(h)", "↑"}
FLAG_LOW = {"l", "low", "l*", "ll", "(l)", "↓"}


def explanation_for(entry: glossary.Entry | None, lang: Lang = Lang.EN) -> Explanation:
    """The curated explanation in ``lang``, or a neutral placeholder the AI may later fill."""
    if entry is None:
        return Explanation(
            what=i18n.t(lang, "unknown_what"), why=i18n.t(lang, "unknown_why"), source="Samjho"
        )
    return Explanation(
        what=i18n.maybe(lang, f"g_{entry.id}_what") or entry.what,
        why=i18n.maybe(lang, f"g_{entry.id}_why") or entry.why,
        source="MedlinePlus (NIH)",
        source_url=entry.url,
    )


def _with_lab_flag(status: Status, flag: str) -> Status:
    """The lab knows its exact cut-offs: if it printed H or L, we never say "within"."""
    key = flag.strip().lower()
    if status in (Status.WITHIN, Status.NO_RANGE) and key in FLAG_HIGH:
        return Status.ABOVE
    if status in (Status.WITHIN, Status.NO_RANGE) and key in FLAG_LOW:
        return Status.BELOW
    return status


def analyse_row(row: ReportRow, lang: Lang = Lang.EN) -> AnalysedRow:
    """Parse the value and range, compare them, and attach the curated explanation."""
    entry = glossary.lookup(row.name)
    rng = parse_range(row.range_text)
    computed = status_of(row.value, row.range_text)
    status = _with_lab_flag(computed, row.flag)
    lab_note = i18n.t(lang, "lab_flag", flag=row.flag) if status is not computed else ""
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
        status=status,
        flag=row.flag,
        critical=is_critical(row.flag),
        unit_note=glossary.unit_note(entry, row.unit, lang),
        lab_note=lab_note,
        explanation=explanation_for(entry, lang),
    )


def analyse(rows: list[ReportRow], lang: Lang = Lang.EN) -> list[AnalysedRow]:
    """Analyse every row, keeping the order printed on the report."""
    return [analyse_row(r, lang) for r in rows]
