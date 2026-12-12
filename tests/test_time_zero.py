from __future__ import annotations

import copy
import pickle
from datetime import datetime, timedelta, timezone

import pytest

from pyintervals import Interval, IntervalHandler
from pyintervals.constants import TIME_ZERO, NegativeInfinity

UTC = timezone.utc
AMSTERDAM_WINTER = timezone(timedelta(hours=1))


@pytest.mark.parametrize(
    "other",
    [
        datetime.min,
        datetime.max,
        datetime(2024, 1, 1),
        datetime(2024, 1, 1, tzinfo=UTC),
        0,
        -float("inf"),
        "a",
    ],
    ids=["datetime_min", "datetime_max", "naive_datetime", "aware_datetime", "int", "float_negative_inf", "str"],
)
def test_time_zero_sorts_before_any_other_value(other: object) -> None:
    assert TIME_ZERO < other
    assert TIME_ZERO <= other
    assert not TIME_ZERO > other
    assert not TIME_ZERO >= other
    assert TIME_ZERO != other

    # Reflected: the other value is on the left hand side.
    assert other > TIME_ZERO
    assert other >= TIME_ZERO
    assert not other < TIME_ZERO
    assert not other <= TIME_ZERO
    assert other != TIME_ZERO


def test_time_zero_compared_with_itself() -> None:
    assert TIME_ZERO == TIME_ZERO
    assert TIME_ZERO <= TIME_ZERO
    assert TIME_ZERO >= TIME_ZERO
    assert not TIME_ZERO < TIME_ZERO
    assert not TIME_ZERO > TIME_ZERO
    assert hash(TIME_ZERO) == hash(NegativeInfinity())


def test_time_zero_is_the_only_instance() -> None:
    assert NegativeInfinity() is TIME_ZERO
    assert copy.copy(TIME_ZERO) is TIME_ZERO
    assert copy.deepcopy(TIME_ZERO) is TIME_ZERO
    assert pickle.loads(pickle.dumps(TIME_ZERO)) is TIME_ZERO


def test_time_zero_sorts_first() -> None:
    points = [datetime(2024, 1, 2), TIME_ZERO, datetime(2024, 1, 1)]
    assert sorted(points) == [TIME_ZERO, datetime(2024, 1, 1), datetime(2024, 1, 2)]  # type: ignore[type-var]


@pytest.mark.parametrize("tz", [None, UTC, AMSTERDAM_WINTER], ids=["naive", "utc", "fixed_offset"])
def test_handler_starts_at_time_zero_whatever_the_timezone(tz: timezone | None) -> None:
    interval = Interval(datetime(2024, 1, 1, tzinfo=tz), datetime(2024, 1, 2, tzinfo=tz), 1)
    handler = IntervalHandler([interval])

    assert [n.time_point for n in handler.projection_graph] == [TIME_ZERO, interval.start, interval.end]
    assert handler.value_at_time(interval.start - timedelta(days=1)) == 0
    assert handler.value_at_time(interval.start) == 1
    assert handler.value_at_time(interval.end) == 0


@pytest.mark.parametrize("tz", [None, UTC, AMSTERDAM_WINTER], ids=["naive", "utc", "fixed_offset"])
def test_remove_keeps_only_the_time_zero_node(tz: timezone | None) -> None:
    # Removing used to raise for timezone-aware intervals, since the nodes were compared with a naive `datetime.min`.
    interval = Interval(datetime(2024, 1, 1, tzinfo=tz), datetime(2024, 1, 2, tzinfo=tz), 1)
    handler = IntervalHandler([interval])

    handler.remove([interval])

    assert [n.time_point for n in handler.projection_graph] == [TIME_ZERO]
    assert handler.value_at_time(interval.start) == 0


def test_operators_never_return_time_zero() -> None:
    a = IntervalHandler([Interval(datetime(2024, 1, 1), datetime(2024, 1, 3), 2)])
    b = IntervalHandler([Interval(datetime(2024, 1, 2), datetime(2024, 1, 4), 1)])

    for result in (a + b, a - b, a * b):
        assert TIME_ZERO not in [point for i in result.intervals for point in (i.start, i.end)]
        assert result.projection_graph[0].time_point is TIME_ZERO


def test_get_area_from_before_the_first_interval() -> None:
    handler = IntervalHandler([Interval(datetime(2024, 1, 2), datetime(2024, 1, 4), 3)])

    assert handler.get_area(Interval(datetime(2024, 1, 1), datetime(2024, 1, 3), 1)) == timedelta(days=3)
