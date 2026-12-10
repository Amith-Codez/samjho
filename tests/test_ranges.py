"""The range engine: only the report's own printed range decides a status."""

from __future__ import annotations

import pytest
from app.core.ranges import Range, is_critical, parse_range, status_of, to_number
from app.models import Status
from hypothesis import given
from hypothesis import strategies as st


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("12.0 - 15.5", Range(12.0, 15.5)),
        ("12.0\u201315.5", Range(12.0, 15.5)),  # en dash
        ("4,000 to 11,000", Range(4000.0, 11000.0)),
        ("< 200", Range(None, 200.0, high_inclusive=False)),
        ("Up to 5.7", Range(None, 5.7)),
        ("≤ 1.2", Range(None, 1.2)),
        ("> 40", Range(40.0, None, low_inclusive=False)),
        ("at least 30", Range(30.0, None)),
        ("Desirable: < 200", None),
        ("", None),
        ("see note", None),
        ("15 - 12", Range(12.0, 15.0)),  # a reversed range is read the right way round
    ],
)
def test_parse_range_reads_common_lab_formats(text: str, expected: Range | None) -> None:
    assert parse_range(text) == expected


@pytest.mark.parametrize(
    ("value", "rng", "status"),
    [
        ("11.2", "12.0 - 15.5", Status.BELOW),
        ("12.0", "12.0 - 15.5", Status.WITHIN),
        ("15.5", "12.0 - 15.5", Status.WITHIN),
        ("15.6", "12.0 - 15.5", Status.ABOVE),
        ("200", "< 200", Status.ABOVE),
        ("199", "< 200", Status.WITHIN),
        ("40", "> 40", Status.BELOW),
        ("7,400", "4,000 - 11,000", Status.WITHIN),
        ("< 0.5", "< 1.0", Status.WITHIN),
        ("Negative", "Negative", Status.WITHIN),
        ("Positive", "Negative", Status.DIFFERENT),
        ("Positive", "", Status.NO_RANGE),
        ("13.2", "", Status.NO_RANGE),
        ("13.2", "varies by age", Status.NO_RANGE),
    ],
)
def test_status_uses_only_the_printed_range(value: str, rng: str, status: Status) -> None:
    assert status_of(value, rng) is status


def test_numbers_and_critical_flags() -> None:
    assert to_number("1,234.5") == 1234.5
    assert to_number("Negative") is None
    assert is_critical("Critical") and is_critical("**") and is_critical("PANIC")
    assert not is_critical("H") and not is_critical("")


@given(
    low=st.floats(min_value=0, max_value=1000, allow_nan=False),
    width=st.floats(min_value=0.1, max_value=1000, allow_nan=False),
    value=st.floats(min_value=0, max_value=3000, allow_nan=False),
)
def test_status_agrees_with_plain_arithmetic(low: float, width: float, value: float) -> None:
    high = low + width
    status = status_of(f"{value:.3f}", f"{low:.3f} - {high:.3f}")
    v, lo, hi = (round(x, 3) for x in (value, low, high))
    expected = Status.BELOW if v < lo else Status.ABOVE if v > hi else Status.WITHIN
    assert status is expected
