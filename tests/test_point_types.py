from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from fractions import Fraction
from typing import Any

import pytest
import whenever

from pyintervals import Interval, IntervalHandler, contains, group_connected, overlaps
from pyintervals.constants import TIME_ZERO
from pyintervals.interval import intersection


@dataclass(frozen=True)
class PointType:
    """Four points in increasing order, with what the distance between the first and the last two is."""

    points: tuple[Any, Any, Any, Any]
    # `points[2] - points[0]`, which is also `points[3] - points[1]` divided by 1.5
    four_units: Any = None
    # 14 units, multiplied with a float
    area: Any = None

    @property
    def is_measurable(self) -> bool:
        return self.four_units is not None


def _days(of: type[Any], **kwargs: Any) -> tuple[Any, Any, Any, Any]:
    return tuple(of(2024, 1, day, **kwargs) for day in (1, 3, 5, 9))


MEASURABLE = {
    "int": PointType((1, 3, 5, 9), four_units=4, area=14.0),
    "float": PointType((0.1, 0.3, 0.5, 0.9), four_units=pytest.approx(0.4), area=pytest.approx(1.4)),
    "fraction": PointType(
        (Fraction(1, 10), Fraction(3, 10), Fraction(5, 10), Fraction(9, 10)),
        four_units=Fraction(4, 10),
        area=pytest.approx(1.4),
    ),
    "date": PointType(_days(date), four_units=timedelta(days=4), area=timedelta(days=14)),
    "naive_datetime": PointType(_days(datetime), four_units=timedelta(days=4), area=timedelta(days=14)),
    "aware_datetime": PointType(
        _days(datetime, tzinfo=timezone.utc), four_units=timedelta(days=4), area=timedelta(days=14)
    ),
    "whenever_instant": PointType(
        tuple(whenever.Instant.from_utc(2024, 1, day) for day in (1, 3, 5, 9)),  # type: ignore[arg-type]
        four_units=whenever.TimeDelta(hours=4 * 24),
        area=whenever.TimeDelta(hours=14 * 24),
    ),
    "whenever_zoned_datetime": PointType(
        tuple(whenever.ZonedDateTime(2024, 1, day, tz="Europe/Amsterdam") for day in (1, 3, 5, 9)),  # type: ignore[arg-type]
        four_units=whenever.TimeDelta(hours=4 * 24),
        area=whenever.TimeDelta(hours=14 * 24),
    ),
}

ONLY_ORDERED = {
    "str": PointType(("a", "c", "e", "i")),
    "tuple": PointType(((1, 0), (1, 5), (2, 0), (3, 1))),
    "whenever_date": PointType(tuple(whenever.Date(2024, 1, day) for day in (1, 3, 5, 9))),  # type: ignore[arg-type]
}

ALL = MEASURABLE | ONLY_ORDERED


@pytest.fixture(params=list(ALL.values()), ids=list(ALL))
def any_type(request: pytest.FixtureRequest) -> PointType:
    return request.param


@pytest.fixture(params=list(MEASURABLE.values()), ids=list(MEASURABLE))
def measurable(request: pytest.FixtureRequest) -> PointType:
    return request.param


@pytest.fixture(params=list(ONLY_ORDERED.values()), ids=list(ONLY_ORDERED))
def only_ordered(request: pytest.FixtureRequest) -> PointType:
    return request.param


# With the points a < b < c < d, the handler in these tests projects to:
#
#   before a -> 0
#   [a, b)   -> 2
#   [b, c)   -> 3
#   [c, d)   -> 1
#   from d   -> 0
def _handler(point_type: PointType) -> tuple[IntervalHandler[Any], Interval[Any], Interval[Any]]:
    a, b, c, d = point_type.points
    first, second = Interval(a, c, 2), Interval(b, d, 1)
    return IntervalHandler([first, second]), first, second


def test_interval(any_type: PointType) -> None:
    a, b, c, d = any_type.points

    assert not Interval(a, c).is_degenerate
    assert Interval(a, a).is_degenerate
    assert overlaps(Interval(a, c), Interval(b, d))
    assert not overlaps(Interval(a, b), Interval(b, c))
    assert Interval(a, d).overlaps_with(Interval(b, b))
    assert contains(Interval(a, d), Interval(b, c))
    assert not Interval(a, c).contains(Interval(b, d))
    assert intersection(Interval(a, c), Interval(b, d)) == Interval(b, c)
    assert intersection(Interval(a, b), Interval(c, d)) is None
    assert sorted([Interval(b, d), Interval(a, c)]) == [Interval(a, c), Interval(b, d)]

    with pytest.raises(RuntimeError):
        Interval(b, a)


def test_projection_graph(any_type: PointType) -> None:
    a, b, c, d = any_type.points
    handler, _, _ = _handler(any_type)

    assert [node.time_point for node in handler.projection_graph] == [TIME_ZERO, a, b, c, d]
    assert [node.value for node in handler.projection_graph] == [0, 2, 3, 1, 0]


def test_value_at_time(any_type: PointType) -> None:
    a, b, c, d = any_type.points
    handler, _, _ = _handler(any_type)

    assert [handler.value_at_time(point) for point in (a, b, c, d)] == [2, 3, 1, 0]
    assert handler.node_at_time(c).time_point == c


def test_min_and_max_over(any_type: PointType) -> None:
    a, b, c, d = any_type.points
    handler, _, _ = _handler(any_type)

    assert handler.min_over(Interval(a, d)) == 1
    assert handler.max_over(Interval(a, d)) == 3
    assert handler.min_over(Interval(a, b)) == handler.max_over(Interval(a, b)) == 2
    assert handler.max_over(Interval(d, d)) == 0


def test_intervals_overlapping_with(any_type: PointType) -> None:
    a, b, c, d = any_type.points
    handler, first, second = _handler(any_type)

    assert handler.intervals_overlapping_with(Interval(a, b)) == [first]
    assert sorted(handler.intervals_overlapping_with(Interval(b, c))) == [first, second]
    assert handler.intervals_overlapping_with(Interval(d, d)) == []


def test_remove(any_type: PointType) -> None:
    a, b, c, d = any_type.points
    handler, first, second = _handler(any_type)

    handler.remove([first])

    assert handler.intervals == [second]
    assert [node.time_point for node in handler.projection_graph] == [TIME_ZERO, b, d]
    assert [handler.value_at_time(point) for point in (a, b, c, d)] == [0, 1, 1, 0]


def test_first_negative_point(any_type: PointType) -> None:
    a, b, c, d = any_type.points
    handler, _, _ = _handler(any_type)
    before = handler.first_negative_point

    handler.add([Interval(b, d, -5)])
    after = handler.first_negative_point

    assert before is None
    assert after is not None
    assert after.time_point == b


def test_clone(any_type: PointType) -> None:
    handler, first, _ = _handler(any_type)

    cloned = handler.clone()
    cloned.remove([first])

    assert cloned.intervals != handler.intervals
    assert handler.clone() == handler


def test_operators(any_type: PointType) -> None:
    a, b, c, d = any_type.points
    handler, _, _ = _handler(any_type)
    other = IntervalHandler([Interval(a, b, 5)])

    assert (handler + other).intervals == [Interval(a, b, 7), Interval(b, c, 3), Interval(c, d, 1)]
    assert (handler - other).intervals == [Interval(a, b, -3), Interval(b, c, 3), Interval(c, d, 1)]
    assert (handler * other).intervals == [Interval(a, b, 10), Interval(b, d, 0)]
    assert (other / handler).intervals == [Interval(a, b, 2.5), Interval(b, d, 0)]

    handler += other
    assert [handler.value_at_time(point) for point in (a, b, c, d)] == [7, 3, 1, 0]


def test_group_connected(any_type: PointType) -> None:
    a, b, c, d = any_type.points
    intervals = [Interval(c, d), Interval(a, b), Interval(a, a), Interval(b, c)]

    assert list(group_connected(intervals, key=lambda i: i)) == [[Interval(a, b), Interval(b, c), Interval(c, d)]]
    assert list(group_connected(intervals, key=lambda i: i, group_touching=False)) == [
        [Interval(a, b)],
        [Interval(b, c)],
        [Interval(c, d)],
    ]
    assert list(group_connected(sorted(intervals), key=lambda i: i, assume_sorted=True)) == [
        [Interval(a, b), Interval(b, c), Interval(c, d)]
    ]


def test_duration(measurable: PointType) -> None:
    a, b, c, d = measurable.points

    assert Interval(a, c).duration() == measurable.four_units
    assert Interval(a, a).duration() == Interval(d, d).duration()


def test_get_area(measurable: PointType) -> None:
    a, b, c, d = measurable.points
    handler, _, _ = _handler(measurable)

    # 2 over four units, plus 1 over six units.
    assert handler.get_area(Interval(a, d, 1)) == measurable.area
    assert handler.get_area(Interval(d, d, 1)) == Interval(a, a).duration()


def test_points_without_a_distance_have_no_duration_or_area(only_ordered: PointType) -> None:
    a, b, c, d = only_ordered.points
    handler, _, _ = _handler(only_ordered)

    with pytest.raises(TypeError):
        Interval(a, c).duration()

    with pytest.raises(TypeError):
        handler.get_area(Interval(a, d, 1))


def test_points_of_different_types_do_not_mix() -> None:
    with pytest.raises(TypeError):
        Interval(1, datetime(2024, 1, 1))

    handler = IntervalHandler([Interval(1, 5, 1)])

    with pytest.raises(TypeError):
        handler.add([Interval(datetime(2024, 1, 1), datetime(2024, 1, 2), 1)])  # type: ignore[arg-type]

    with pytest.raises(TypeError):
        handler.value_at_time(datetime(2024, 1, 1))  # type: ignore[arg-type]
