from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from pyintervals import Interval, IntervalHandler

T0 = datetime(2024, 1, 1)


def _at(hours: float) -> datetime:
    return T0 + timedelta(hours=hours)


def _query(start: float, end: float) -> Interval:
    return Interval(_at(start), _at(end))


# The handler below projects to this step function (hours after T0):
#
#   (-inf, 1) -> 0
#   [1, 3)    -> 2
#   [3, 5)    -> 5
#   [5, 8)    -> 3    (the degenerate interval at 6 carries no value)
#   [8, 10)   -> 0
#   [10, 12)  -> -1
#   [12, inf) -> 0
#
# Queries are read as half-open, [start, end): a value that only begins at `end` is not included.
# A degenerate query, [t, t], is read as the value at `t`.
@pytest.fixture
def handler() -> IntervalHandler:
    return IntervalHandler(
        [
            Interval(_at(1), _at(5), 2),
            Interval(_at(3), _at(8), 3),
            Interval(_at(10), _at(12), -1),
            Interval(_at(6), _at(6), 100),
        ]
    )


CASES = [
    # id, start, end, expected_min, expected_max
    ("before_everything", -5, 0, 0, 0),
    ("after_everything", 12, 20, 0, 0),
    ("covers_everything", -5, 30, -1, 5),
    ("exactly_one_segment", 1, 3, 2, 2),
    ("strictly_inside_one_segment", 1.5, 2.5, 2, 2),
    ("ends_exactly_at_step_up", 2, 3, 2, 2),
    ("starts_and_ends_at_change_points", 3, 5, 5, 5),
    ("spans_step_up_from_zero", 0, 2, 0, 2),
    ("spans_step_up", 1, 5, 2, 5),
    ("spans_step_down", 4, 6, 3, 5),
    ("segment_holding_degenerate_interval", 5, 8, 3, 3),
    ("gap_between_intervals", 8, 10, 0, 0),
    ("exactly_negative_segment", 10, 12, -1, -1),
    ("spans_gap_into_negative", 7, 11, -1, 3),
    ("starts_before_ends_in_gap", 0, 9, 0, 5),
    ("starts_in_gap_ends_after", 9, 20, -1, 0),
    ("degenerate_query_before_everything", 0, 0, 0, 0),
    ("degenerate_query_mid_segment", 4, 4, 5, 5),
    ("degenerate_query_at_change_point", 3, 3, 5, 5),
    ("degenerate_query_at_degenerate_interval", 6, 6, 3, 3),
    ("degenerate_query_at_last_change_point", 12, 12, 0, 0),
]


@pytest.mark.parametrize(
    "start,end,expected",
    [pytest.param(start, end, expected_min, id=test_id) for test_id, start, end, expected_min, _ in CASES],
)
def test_min_over(handler: IntervalHandler, start: float, end: float, expected: float) -> None:
    assert handler.min_over(_query(start, end)) == expected


@pytest.mark.parametrize(
    "start,end,expected",
    [pytest.param(start, end, expected_max, id=test_id) for test_id, start, end, _, expected_max in CASES],
)
def test_max_over(handler: IntervalHandler, start: float, end: float, expected: float) -> None:
    assert handler.max_over(_query(start, end)) == expected


@pytest.mark.parametrize("start,end", [(1, 5), (3, 3)], ids=["non_degenerate_query", "degenerate_query"])
def test_min_and_max_over_empty_handler(start: float, end: float) -> None:
    handler = IntervalHandler()
    assert handler.min_over(_query(start, end)) == 0
    assert handler.max_over(_query(start, end)) == 0


def test_min_and_max_over_ignore_the_value_of_the_query_interval(handler: IntervalHandler) -> None:
    query = Interval(_at(1), _at(5), value=1000)
    assert handler.min_over(query) == 2
    assert handler.max_over(query) == 5
