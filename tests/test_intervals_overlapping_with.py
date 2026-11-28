from __future__ import annotations

import itertools
from datetime import datetime, timedelta

import pytest

from pyintervals import Interval, IntervalHandler, overlaps

T0 = datetime(2024, 1, 1)


def _at(hours: float) -> datetime:
    return T0 + timedelta(hours=hours)


def _query(start: float, end: float) -> Interval:
    return Interval(_at(start), _at(end))


# Layout (hours after T0). Non-degenerate intervals are half-open, [start, end).
#
#   A: [1, 5)
#   B: [3, 8)
#   C: [10, 12)
#   P: degenerate at 3   (on a change point: B starts here)
#   Q: degenerate at 6   (in the middle of B)
#   R: degenerate at 9   (in the gap between B and C)
A = Interval(_at(1), _at(5), 2)
B = Interval(_at(3), _at(8), 3)
C = Interval(_at(10), _at(12), -1)
P = Interval(_at(3), _at(3), 10)
Q = Interval(_at(6), _at(6), 20)
R = Interval(_at(9), _at(9), 30)

ALL = [A, B, C, P, Q, R]


@pytest.fixture
def handler() -> IntervalHandler:
    return IntervalHandler(ALL)


def _sorted(intervals: list[Interval]) -> list[Interval]:
    # The order of the result is not part of the contract, the content (including duplicates) is.
    return sorted(intervals)


CASES = [
    # id, start, end, expected
    ("before_everything", -5, 0, []),
    ("after_everything", 13, 20, []),
    ("covers_everything", -5, 30, [A, B, C, P, Q, R]),
    ("ends_exactly_where_first_starts", 0, 1, []),
    ("starts_exactly_where_last_ends", 12, 20, []),
    ("spans_start_of_first", 0, 2, [A]),
    ("strictly_inside_one_interval", 1.5, 2.5, [A]),
    ("ends_exactly_at_next_start", 1, 3, [A]),
    ("starts_at_change_point_with_degenerate", 3, 4, [A, B, P]),
    ("spans_change_point_with_degenerate", 2, 4, [A, B, P]),
    ("starts_exactly_where_one_ends", 5, 5.5, [B]),
    ("inside_interval_before_its_degenerate", 5, 6, [B]),
    ("inside_interval_spanning_its_degenerate", 5.5, 6.5, [B, Q]),
    ("starts_at_degenerate", 6, 7, [B, Q]),
    ("inside_interval_after_its_degenerate", 7, 7.5, [B]),
    ("empty_gap_before_degenerate", 8, 9, []),
    ("gap_spanning_degenerate", 8.5, 9.5, [R]),
    ("gap_starting_at_degenerate", 9, 10, [R]),
    ("gap_after_degenerate", 9.5, 10, []),
    ("from_gap_into_last", 9.5, 11, [C]),
    ("exactly_last", 10, 12, [C]),
    ("spans_several", 4, 11, [A, B, C, Q, R]),
    ("degenerate_query_before_everything", 0, 0, []),
    ("degenerate_query_at_interval_start", 1, 1, [A]),
    ("degenerate_query_mid_interval", 2, 2, [A]),
    ("degenerate_query_at_change_point_with_degenerate", 3, 3, [A, B, P]),
    ("degenerate_query_at_interval_end", 5, 5, [B]),
    ("degenerate_query_at_degenerate", 6, 6, [B, Q]),
    ("degenerate_query_after_degenerate_same_segment", 7, 7, [B]),
    ("degenerate_query_at_end_of_everything_before_gap", 8, 8, []),
    ("degenerate_query_at_degenerate_in_gap", 9, 9, [R]),
    ("degenerate_query_in_gap_after_degenerate", 9.5, 9.5, []),
    ("degenerate_query_at_last_end", 12, 12, []),
]


@pytest.mark.parametrize(
    "start,end,expected",
    [pytest.param(start, end, expected, id=test_id) for test_id, start, end, expected in CASES],
)
def test_intervals_overlapping_with(
    handler: IntervalHandler, start: float, end: float, expected: list[Interval]
) -> None:
    assert _sorted(handler.intervals_overlapping_with(_query(start, end))) == _sorted(expected)


_GRID = [x / 2 for x in range(-2, 28)]


@pytest.mark.parametrize(
    "start,end",
    [(s, e) for s, e in itertools.combinations_with_replacement(_GRID, 2)],
)
def test_intervals_overlapping_with_agrees_with_overlaps(handler: IntervalHandler, start: float, end: float) -> None:
    query = _query(start, end)
    expected = [i for i in ALL if overlaps(i, query)]
    assert _sorted(handler.intervals_overlapping_with(query)) == _sorted(expected)


@pytest.mark.parametrize("start,end", [(1, 5), (3, 3)], ids=["non_degenerate_query", "degenerate_query"])
def test_intervals_overlapping_with_empty_handler(start: float, end: float) -> None:
    assert IntervalHandler().intervals_overlapping_with(_query(start, end)) == []


def test_intervals_overlapping_with_keeps_duplicates() -> None:
    handler = IntervalHandler([A, A, C])
    assert _sorted(handler.intervals_overlapping_with(_query(2, 4))) == [A, A]


def test_intervals_overlapping_with_after_remove(handler: IntervalHandler) -> None:
    handler.remove([B, Q])
    assert _sorted(handler.intervals_overlapping_with(_query(4, 11))) == _sorted([A, C, R])


def test_intervals_overlapping_with_ignores_the_value_of_the_query(handler: IntervalHandler) -> None:
    query = Interval(_at(1.5), _at(2.5), value=1000)
    assert handler.intervals_overlapping_with(query) == [A]
