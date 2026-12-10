"""Neutral questions a patient may want to ask, built from the results by code."""

from __future__ import annotations

from app.models import AnalysedRow, Status

MAX_QUESTIONS = 8
_SIDE = {Status.ABOVE: "above", Status.BELOW: "below", Status.DIFFERENT: "different from"}
GENERAL = (
    "Which of these results matter most for me, and why?",
    "Could my medicines, food, exercise or a recent illness have affected any of these results?",
    "Do any of these results need a repeat test or a follow-up, and when?",
    "Is there anything in this report you would like to watch over time?",
)


def _about(row: AnalysedRow) -> str:
    unit = f" {row.unit}" if row.unit else ""
    if row.critical:
        return (
            f"My report marks {row.plain_name} ({row.value}{unit}) as critical. "
            "What should I do next, and how soon?"
        )
    side = _SIDE[row.status]
    printed = f" ({row.range_text})" if row.range_text else ""
    return (
        f"My {row.plain_name} is {row.value}{unit}, {side} the range printed on my report"
        f"{printed}. What could this mean for me?"
    )


def questions_for(rows: list[AnalysedRow]) -> list[str]:
    """One question per flagged value (critical ones first), then general questions."""
    flagged = [r for r in rows if r.critical or r.status in _SIDE]
    flagged.sort(key=lambda r: not r.critical)
    specific = [_about(r) for r in flagged[: MAX_QUESTIONS - 2]]
    return [*specific, *GENERAL][:MAX_QUESTIONS]
