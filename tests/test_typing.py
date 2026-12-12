"""What a type checker makes of the generic types. The assertions are for mypy: at runtime they do nothing."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import assert_type

import whenever
from sortedcontainers import SortedList

from pyintervals import HasInterval, Interval, IntervalHandler, Measurable, Ordered, TimeValueNode, group_connected
from pyintervals.constants import NegativeInfinity
from pyintervals.interval import intersection

NOW = datetime(2024, 1, 1)
LATER = datetime(2024, 1, 2)
INSTANT = whenever.Instant.from_utc(2024, 1, 1)
LATER_INSTANT = whenever.Instant.from_utc(2024, 1, 2)


def test_types_without_parameters_are_about_datetime() -> None:
    def duration(interval: Interval) -> timedelta:
        return interval.duration()

    def area(handler: IntervalHandler, during: Interval) -> timedelta:
        return handler.get_area(during)

    def time_point(node: TimeValueNode) -> datetime | NegativeInfinity:
        return node.time_point

    def interval_of(item: HasInterval) -> Interval[datetime]:
        return item.interval

    assert_type(IntervalHandler(), IntervalHandler[datetime])
    assert duration(Interval(NOW, LATER)) == timedelta(days=1)
    assert area(IntervalHandler([Interval(NOW, LATER, 2)]), Interval(NOW, LATER, 1)) == timedelta(days=2)
    assert time_point(TimeValueNode(NOW)) == NOW


def test_interval_takes_the_type_of_its_points() -> None:
    assert_type(Interval(NOW, LATER), Interval[datetime])
    assert_type(Interval(1, 5), Interval[int])
    assert_type(Interval(1.5, 5.5), Interval[float])
    assert_type(Interval("a", "b"), Interval[str])
    assert_type(Interval(INSTANT, LATER_INSTANT), Interval[whenever.Instant])
    assert_type(intersection(Interval(1, 5), Interval(2, 8)), Interval[int] | None)


def test_duration_is_the_distance_between_the_points() -> None:
    assert_type(Interval(NOW, LATER).duration(), timedelta)
    assert_type(Interval(1, 5).duration(), int)
    assert_type(Interval(1.5, 5.5).duration(), float)
    assert_type(Interval(INSTANT, LATER_INSTANT).duration(), whenever.TimeDelta)


def test_handler_takes_the_type_of_its_intervals() -> None:
    handler = IntervalHandler([Interval(1, 5, 2)])

    assert_type(handler, IntervalHandler[int])
    assert_type(handler.intervals, list[Interval[int]])
    assert_type(handler.projection_graph, SortedList[TimeValueNode[int]])
    assert_type(handler.node_at_time(3), TimeValueNode[int])
    assert_type(handler.node_at_time(3).time_point, int | NegativeInfinity)
    assert_type(handler.first_negative_point, TimeValueNode[int] | None)
    assert_type(handler.intervals_overlapping_with(Interval(1, 2)), list[Interval[int]])
    assert_type(handler.clone(), IntervalHandler[int])
    assert_type(handler + handler, IntervalHandler[int])
    assert_type(handler / handler, IntervalHandler[int])

    empty: IntervalHandler[int] = IntervalHandler()
    empty.add([Interval(1, 5)])
    assert_type(empty, IntervalHandler[int])


def test_area_is_a_distance_multiplied_with_a_value() -> None:
    assert_type(IntervalHandler([Interval(NOW, LATER)]).get_area(Interval(NOW, LATER)), timedelta)
    assert_type(IntervalHandler([Interval(1, 5)]).get_area(Interval(1, 5)), float)
    assert_type(IntervalHandler([Interval(1.5, 5.5)]).get_area(Interval(1.5, 5.5)), float)
    assert_type(
        IntervalHandler([Interval(INSTANT, LATER_INSTANT)]).get_area(Interval(INSTANT, LATER_INSTANT)),
        whenever.TimeDelta,
    )


def test_group_connected_keeps_the_type_of_the_items() -> None:
    assert_type(list(group_connected([Interval(1, 2)], key=lambda i: i)), list[list[Interval[int]]])


def test_protocols() -> None:
    def is_ordered(point: Ordered) -> None: ...

    def distance[D](point: Measurable[D]) -> D:
        return point - point

    is_ordered(1)
    is_ordered("a")
    is_ordered(NOW)
    is_ordered(INSTANT)
    is_ordered((1, 2))
    assert_type(distance(1), int)
    assert_type(distance(NOW), timedelta)
    assert_type(distance(INSTANT), whenever.TimeDelta)


def test_what_a_type_checker_rejects() -> None:
    """Each line below is an error for mypy. An ignore that is not needed is an error as well."""
    handler = IntervalHandler([Interval(1, 5)])

    def rejected() -> None:
        Interval(object(), object())  # type: ignore[type-var]
        Interval("a", "b").duration()  # type: ignore[misc]
        Interval(1, 5).overlaps_with(Interval(NOW, LATER))  # type: ignore[arg-type]
        handler.value_at_time(NOW)  # type: ignore[arg-type]
        handler.add([Interval(NOW, LATER)])  # type: ignore[arg-type]
        handler.min_over(Interval(NOW, LATER))  # type: ignore[arg-type]
        handler + IntervalHandler([Interval(NOW, LATER)])  # type: ignore[arg-type]
        IntervalHandler([Interval("a", "b")]).get_area(Interval("a", "b"))  # type: ignore[arg-type]

    assert callable(rejected)
