"""Compare two reports, matching tests by name and unit. Changes are described, not judged."""

from __future__ import annotations

from typing import Literal

from app.core import glossary
from app.core.analyse import analyse
from app.models import AnalysedRow, Change, CompareRequest, CompareResult

Direction = Literal["up", "down", "same", "not_compared"]


def _key(row: AnalysedRow) -> str:
    entry = glossary.lookup(row.name)
    return entry.id if entry else glossary.normalise(row.name)


def _change(before: AnalysedRow, after: AnalysedRow) -> Change:
    same_unit = glossary.unit_key(before.unit) == glossary.unit_key(after.unit)
    delta: float | None = None
    direction: Direction = "not_compared"
    note = "" if same_unit else "Units differ, so these were not compared."
    if same_unit and before.number is not None and after.number is not None:
        delta = round(after.number - before.number, 4)
        direction = "up" if delta > 0 else "down" if delta < 0 else "same"
    elif same_unit:
        note = "These are not numbers, so only the printed results are shown."
    return Change(
        name=after.plain_name,
        unit=after.unit,
        before=before.value,
        after=after.value,
        delta=delta,
        direction=direction,
        status_before=before.status,
        status_after=after.status,
        note=note,
    )


def compare(req: CompareRequest) -> CompareResult:
    """Pair tests found in both reports; list the ones found in only one."""
    earlier = {_key(r): r for r in analyse(req.earlier.rows)}
    later = {_key(r): r for r in analyse(req.later.rows)}
    shared = [k for k in later if k in earlier]
    return CompareResult(
        earlier_on=req.earlier.taken_on,
        later_on=req.later.taken_on,
        changes=[_change(earlier[k], later[k]) for k in shared],
        only_earlier=[earlier[k].plain_name for k in earlier if k not in later],
        only_later=[later[k].plain_name for k in later if k not in earlier],
    )
