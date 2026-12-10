"""One neutral sentence about the whole report. It never says "healthy" or "normal"."""

from __future__ import annotations

from app.models import AnalysedRow, Status, Summary

_OUTSIDE = {Status.ABOVE, Status.BELOW, Status.DIFFERENT}


def _names(rows: list[AnalysedRow]) -> str:
    names = [r.plain_name for r in rows]
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def summarise(rows: list[AnalysedRow]) -> Summary:
    """Count results against the report's own ranges and describe them calmly."""
    outside = [r for r in rows if r.status in _OUTSIDE]
    no_range = sum(r.status is Status.NO_RANGE for r in rows)
    within = len(rows) - len(outside) - no_range
    checked = within + len(outside)
    if not checked:
        sentence = (
            "Your report has no reference ranges we could read, so we explain each test "
            "without comparing. Your doctor can tell you what the values mean for you."
        )
    elif outside:
        verb = "is" if len(outside) == 1 else "are"
        sentence = (
            f"{within} of {checked} results are within the ranges printed on your report. "
            f"{_names(outside)} {verb} outside. Values outside a range are common and are "
            "not a diagnosis; please go through them with your doctor."
        )
    else:
        sentence = (
            f"All {checked} results with a printed range are within the ranges on your report. "
            "Your doctor can tell you what they mean for you."
        )
    return Summary(
        total=len(rows), within=within, outside=len(outside), no_range=no_range, sentence=sentence
    )
