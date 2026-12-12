from __future__ import annotations

import itertools
import math
import operator
from collections.abc import Callable, Collection, Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Self
from zoneinfo import ZoneInfo

import more_itertools
from sortedcontainers import SortedList

from .constants import TIME_ZERO, NegativeInfinity
from .interval import Interval
from .search import weak_predecessor
from .time_value_node import TimeValueNode, _simplify


def _to_new_node(
    active_node: TimeValueNode | None,
    time_point: datetime,
) -> TimeValueNode | None:
    if active_node is None:
        return TimeValueNode(time_point)

    return TimeValueNode.copy(active_node, time_point) if active_node.time_point < time_point else None


def _active_node_at_time(nodes: SortedList[TimeValueNode], when: datetime) -> TimeValueNode:
    if node := weak_predecessor(nodes, TimeValueNode(when)):
        return node
    else:
        raise RuntimeError("Could not find active node at time.")


def _make_range(nodes: SortedList[TimeValueNode], new_interval: Interval) -> None:
    for t in {new_interval.start, new_interval.end}:
        if new_node := _to_new_node(
            active_node=_active_node_at_time(nodes, t),
            time_point=t,
        ):
            nodes.add(new_node)


def _operate(
    a: IntervalHandler,
    b: IntervalHandler,
    operand: Callable[[float, float], float],
) -> IntervalHandler:
    """Applies ``operand`` to the values of ``a`` and ``b`` over time.

    The result only has intervals where ``a`` or ``b`` has one: a gap in both stays a gap.
    Consecutive results with the same value are merged into a single interval.

    Only call this function through the methods bound to `IntervalHandler`.
    """
    if not isinstance(b, IntervalHandler):
        raise TypeError(f"unsupported operand type(s) for {operand.__name__}: '{type(a)}' and '{type(b)}'")
    # The node at `TIME_ZERO` is left out: no interval can start there, so nothing is covered before the first change.
    change_times = sorted(
        {
            n.time_point
            for n in itertools.chain(a.projection_graph, b.projection_graph)
            if not isinstance(n.time_point, NegativeInfinity)
        }
    )

    intervals: list[Interval] = []
    for start, end in more_itertools.pairwise(change_times):
        node_a, node_b = a.node_at_time(start), b.node_at_time(start)
        if not (_covers_time(node_a) or _covers_time(node_b)):
            continue

        value = operand(node_a.value, node_b.value)
        if intervals and intervals[-1].end == start and intervals[-1].value == value:
            intervals[-1] = Interval(start=intervals[-1].start, end=end, value=value)
        else:
            intervals.append(Interval(start=start, end=end, value=value))

    return IntervalHandler(intervals=intervals, tz=a._tz)


def _covers_time(node: TimeValueNode) -> bool:
    """Whether at least one interval spans the time following the node. Degenerate intervals span no time."""
    return any(not interval.is_degenerate for interval in node.intervals)


def _relevant_nodes(
    nodes: SortedList[TimeValueNode],
    interval: Interval,
) -> list[TimeValueNode]:
    if interval.is_degenerate:
        return [_active_node_at_time(nodes, interval.start)]
    else:
        return [
            n
            for n in nodes.islice(start=nodes.index(_active_node_at_time(nodes, interval.start)))
            if n.time_point <= interval.end
        ]


def _time_of(node: TimeValueNode) -> datetime:
    if isinstance(node.time_point, NegativeInfinity):  # pragma: no cover
        raise RuntimeError("The node at the beginning of time has no time.")
    return node.time_point


def _area_during_interval(handler: IntervalHandler, during: Interval) -> timedelta:
    first_node_in_interval = handler.node_at_time(during.start).copy(during.start)
    last_node_in_interval = handler.node_at_time(during.end).copy(during.end)

    relevant_nodes = itertools.chain(
        [first_node_in_interval],
        # ↓ Everything except the first node, since it's not ↓
        # ↓ necessarily part of the interval ↓
        _relevant_nodes(handler.projection_graph, during)[1:],
        [last_node_in_interval],
    )

    return sum(
        (
            during.value * start.value * (_time_of(end) - _time_of(start))
            for start, end in more_itertools.pairwise(relevant_nodes)
        ),
        start=timedelta(0),
    )


@dataclass
class IntervalHandler:
    __intervals: list[Interval]
    __projection_graph: SortedList[TimeValueNode]
    _tz: ZoneInfo | timezone | None
    __first_negative: TimeValueNode | None = None

    def __init__(
        self,
        intervals: Iterable[Interval] = [],
        tz: ZoneInfo | timezone | None = None,
    ):
        self._initialize(tz)
        self.add(intervals)

    def _initialize(self, tz: ZoneInfo | timezone | None) -> None:
        self.__intervals = list()
        self.__projection_graph = SortedList([TimeValueNode(time_point=TIME_ZERO)])
        self._tz = tz

    @property
    def intervals(self) -> list[Interval]:
        return list(self.__intervals)

    def __add__(self, other: IntervalHandler) -> IntervalHandler:
        return _operate(self, other, operand=operator.add)

    def __iadd__(self, other: IntervalHandler) -> Self:
        simplified = _operate(self, other, operand=operator.add)
        self._initialize(tz=self._tz)
        self.add(intervals=simplified.intervals)
        return self

    def __sub__(self, other: IntervalHandler) -> IntervalHandler:
        return _operate(self, other, operand=operator.sub)

    def __isub__(self, other: IntervalHandler) -> Self:
        simplified = _operate(self, other, operand=operator.sub)
        self._initialize(tz=self._tz)
        self.add(intervals=simplified.intervals)
        return self

    def __mul__(self, other: IntervalHandler) -> IntervalHandler:
        return _operate(self, other, operand=operator.mul)

    def __imul__(self, other: IntervalHandler) -> Self:
        simplified = _operate(self, other, operand=operator.mul)
        self._initialize(tz=self._tz)
        self.add(intervals=simplified.intervals)
        return self

    def __truediv__(self, other: IntervalHandler) -> IntervalHandler:
        return _operate(self, other, operand=operator.truediv)

    def __itruediv__(self, other: IntervalHandler) -> Self:
        simplified = _operate(self, other, operand=operator.truediv)
        self._initialize(tz=self._tz)
        self.add(intervals=simplified.intervals)
        return self

    def add(self, intervals: Iterable[Interval]) -> None:
        """Adds without simplifying the intervals."""
        self.__intervals.extend(intervals)
        for interval in intervals:
            _make_range(self.__projection_graph, interval)
            for node in _relevant_nodes(self.__projection_graph, interval):
                node._add_interval(interval)
                self._try_refresh_first_negative_point(node)

    def remove(self, intervals: Collection[Interval]) -> None:
        """Removes without simplifying the intervals."""
        self.__intervals = [i for i in self.__intervals if i not in intervals]

        for interval in intervals:
            for node in _relevant_nodes(self.__projection_graph, interval):
                node._remove_interval(interval)
                self._try_refresh_first_negative_point(node)

        self.__projection_graph = SortedList(_simplify(self.__projection_graph))
        if self.__first_negative is None:
            self.__first_negative = next((n for n in self.__projection_graph if n.value < 0), None)

    def clone(self) -> IntervalHandler:
        cloned = IntervalHandler(tz=self._tz)
        cloned.__intervals = list(self.__intervals)
        cloned.__projection_graph = SortedList(TimeValueNode.clone(given=node) for node in self.__projection_graph)
        cloned.__first_negative = (
            None
            if self.__first_negative is None
            else cloned.__projection_graph[self.__projection_graph.index(self.__first_negative)]
        )
        return cloned

    def _try_refresh_first_negative_point(self, node: TimeValueNode) -> None:
        if node.value < 0:
            if self.__first_negative is None or node.time_point < self.__first_negative.time_point:
                self.__first_negative = node

        if self.__first_negative and self.__first_negative.value >= 0:
            self.__first_negative = None

    @property
    def projection_graph(self) -> SortedList[TimeValueNode]:
        return SortedList(self.__projection_graph)

    def node_at_time(self, when: datetime) -> TimeValueNode:
        return _active_node_at_time(self.__projection_graph, when)

    def value_at_time(self, when: datetime) -> float:
        return _active_node_at_time(self.__projection_graph, when).value

    def get_area(self, during: Interval) -> timedelta:
        return _area_during_interval(self, during)

    @property
    def first_negative_point(self) -> TimeValueNode | None:
        return self.__first_negative

    def _fetch_value_over(self, interval: Interval, fn: Callable[[float, float], float], start: float) -> float:
        current = start
        for node in _relevant_nodes(self.__projection_graph, interval):
            if node.time_point >= interval.end:
                break
            current = fn(current, node.value)
        return current

    def min_over(self, interval: Interval) -> float:
        if interval.is_degenerate:
            return self.value_at_time(interval.start)
        return self._fetch_value_over(interval, min, math.inf)

    def max_over(self, interval: Interval) -> float:
        if interval.is_degenerate:
            return self.value_at_time(interval.start)
        return self._fetch_value_over(interval, max, -math.inf)

    def intervals_overlapping_with(self, timespan: Interval) -> list[Interval]:
        intervals: list[Interval] = []
        for i, node in enumerate(_relevant_nodes(self.__projection_graph, timespan)):
            if i == 0:
                intervals.extend(
                    filter(lambda iv: not iv.is_degenerate or node.time_point == timespan.start, node.intervals)
                )
            elif node.time_point < timespan.end:
                intervals.extend(node.starting_intervals)
        return intervals
