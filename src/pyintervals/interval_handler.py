from __future__ import annotations

import itertools
import math
import operator
from collections.abc import Callable, Collection, Iterable
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Self, overload

import more_itertools
from sortedcontainers import SortedList

from ._typing import Measurable, Ordered
from .constants import TIME_ZERO, NegativeInfinity
from .interval import Interval, _Spans
from .search import weak_predecessor
from .time_value_node import TimeValueNode, _simplify


def _to_new_node[T: Ordered](
    active_node: TimeValueNode[T] | None,
    time_point: T,
) -> TimeValueNode[T] | None:
    if active_node is None:
        return TimeValueNode(time_point)

    return TimeValueNode.copy(active_node, time_point) if active_node.time_point < time_point else None


def _active_node_at_time[T: Ordered](nodes: SortedList[TimeValueNode[T]], when: T) -> TimeValueNode[T]:
    if node := weak_predecessor(nodes, TimeValueNode(when)):
        return node
    else:
        raise RuntimeError("Could not find active node at time.")


def _make_range[T: Ordered](nodes: SortedList[TimeValueNode[T]], new_interval: Interval[T]) -> None:
    for t in {new_interval.start, new_interval.end}:
        if new_node := _to_new_node(
            active_node=_active_node_at_time(nodes, t),
            time_point=t,
        ):
            nodes.add(new_node)


def _operate[T: Ordered](
    a: IntervalHandler[T],
    b: IntervalHandler[T],
    operand: Callable[[float, float], float],
) -> IntervalHandler[T]:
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

    intervals: list[Interval[T]] = []
    for start, end in more_itertools.pairwise(change_times):
        node_a, node_b = a.node_at_time(start), b.node_at_time(start)
        if not (_covers_time(node_a) or _covers_time(node_b)):
            continue

        value = operand(node_a.value, node_b.value)
        if intervals and intervals[-1].end == start and intervals[-1].value == value:
            intervals[-1] = Interval(start=intervals[-1].start, end=end, value=value)
        else:
            intervals.append(Interval(start=start, end=end, value=value))

    return IntervalHandler(intervals=intervals)


def _covers_time(node: TimeValueNode[Any]) -> bool:
    """Whether at least one interval spans the time following the node. Degenerate intervals span no time."""
    return any(not interval.is_degenerate for interval in node.intervals)


def _relevant_nodes[T: Ordered](
    nodes: SortedList[TimeValueNode[T]],
    interval: Interval[T],
) -> list[TimeValueNode[T]]:
    if interval.is_degenerate:
        return [_active_node_at_time(nodes, interval.start)]
    else:
        return [
            n
            for n in nodes.islice(start=nodes.index(_active_node_at_time(nodes, interval.start)))
            if n.time_point <= interval.end
        ]


def _time_of[T: Ordered](node: TimeValueNode[T]) -> T:
    if isinstance(node.time_point, NegativeInfinity):  # pragma: no cover
        raise RuntimeError("The node at the beginning of time has no time.")
    return node.time_point


def _area_during_interval(handler: IntervalHandler[Any], during: Interval[Any]) -> Any:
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
        # A point minus itself is the zero of whatever the difference of two points is.
        start=during.start - during.start,
    )


@dataclass
class IntervalHandler[T: Ordered = datetime]:
    __intervals: list[Interval[T]]
    __projection_graph: SortedList[TimeValueNode[T]]
    __first_negative: TimeValueNode[T] | None = None

    def __init__(self, intervals: Iterable[Interval[T]] = []):
        self._initialize()
        self.add(intervals)

    def _initialize(self) -> None:
        self.__intervals = list()
        self.__projection_graph = SortedList([TimeValueNode(time_point=TIME_ZERO)])

    @property
    def intervals(self) -> list[Interval[T]]:
        return list(self.__intervals)

    def __add__(self, other: IntervalHandler[T]) -> IntervalHandler[T]:
        return _operate(self, other, operand=operator.add)

    def __iadd__(self, other: IntervalHandler[T]) -> Self:
        simplified = _operate(self, other, operand=operator.add)
        self._initialize()
        self.add(intervals=simplified.intervals)
        return self

    def __sub__(self, other: IntervalHandler[T]) -> IntervalHandler[T]:
        return _operate(self, other, operand=operator.sub)

    def __isub__(self, other: IntervalHandler[T]) -> Self:
        simplified = _operate(self, other, operand=operator.sub)
        self._initialize()
        self.add(intervals=simplified.intervals)
        return self

    def __mul__(self, other: IntervalHandler[T]) -> IntervalHandler[T]:
        return _operate(self, other, operand=operator.mul)

    def __imul__(self, other: IntervalHandler[T]) -> Self:
        simplified = _operate(self, other, operand=operator.mul)
        self._initialize()
        self.add(intervals=simplified.intervals)
        return self

    def __truediv__(self, other: IntervalHandler[T]) -> IntervalHandler[T]:
        return _operate(self, other, operand=operator.truediv)

    def __itruediv__(self, other: IntervalHandler[T]) -> Self:
        simplified = _operate(self, other, operand=operator.truediv)
        self._initialize()
        self.add(intervals=simplified.intervals)
        return self

    def add(self, intervals: Iterable[Interval[T]]) -> None:
        """Adds without simplifying the intervals."""
        self.__intervals.extend(intervals)
        for interval in intervals:
            _make_range(self.__projection_graph, interval)
            for node in _relevant_nodes(self.__projection_graph, interval):
                node._add_interval(interval)
                self._try_refresh_first_negative_point(node)

    def remove(self, intervals: Collection[Interval[T]]) -> None:
        """Removes without simplifying the intervals."""
        self.__intervals = [i for i in self.__intervals if i not in intervals]

        for interval in intervals:
            for node in _relevant_nodes(self.__projection_graph, interval):
                node._remove_interval(interval)
                self._try_refresh_first_negative_point(node)

        self.__projection_graph = SortedList(_simplify(self.__projection_graph))
        if self.__first_negative is None:
            self.__first_negative = next((n for n in self.__projection_graph if n.value < 0), None)

    def clone(self) -> IntervalHandler[T]:
        cloned = IntervalHandler[T]()
        cloned.__intervals = list(self.__intervals)
        cloned.__projection_graph = SortedList(TimeValueNode.clone(given=node) for node in self.__projection_graph)
        cloned.__first_negative = (
            None
            if self.__first_negative is None
            else cloned.__projection_graph[self.__projection_graph.index(self.__first_negative)]
        )
        return cloned

    def _try_refresh_first_negative_point(self, node: TimeValueNode[T]) -> None:
        if node.value < 0:
            if self.__first_negative is None or node.time_point < self.__first_negative.time_point:
                self.__first_negative = node

        if self.__first_negative and self.__first_negative.value >= 0:
            self.__first_negative = None

    @property
    def projection_graph(self) -> SortedList[TimeValueNode[T]]:
        return SortedList(self.__projection_graph)

    def node_at_time(self, when: T) -> TimeValueNode[T]:
        return _active_node_at_time(self.__projection_graph, when)

    def value_at_time(self, when: T) -> float:
        return _active_node_at_time(self.__projection_graph, when).value

    @overload
    def get_area(self: IntervalHandler[int], during: Interval[int]) -> float: ...

    @overload
    def get_area[D](self, during: _Spans[Measurable[D]]) -> D: ...

    def get_area(self, during: Any) -> Any:
        """The value of the handler, summed up over ``during`` and multiplied with the value of ``during``.

        The points have to be `Measurable`. The result is a distance between two points multiplied with a value:
        a ``timedelta`` for ``datetime`` points, a ``float`` for ``int`` and ``float`` points.
        """
        return _area_during_interval(self, during)

    @property
    def first_negative_point(self) -> TimeValueNode[T] | None:
        return self.__first_negative

    def _fetch_value_over(self, interval: Interval[T], fn: Callable[[float, float], float], start: float) -> float:
        current = start
        for node in _relevant_nodes(self.__projection_graph, interval):
            if node.time_point >= interval.end:
                break
            current = fn(current, node.value)
        return current

    def min_over(self, interval: Interval[T]) -> float:
        if interval.is_degenerate:
            return self.value_at_time(interval.start)
        return self._fetch_value_over(interval, min, math.inf)

    def max_over(self, interval: Interval[T]) -> float:
        if interval.is_degenerate:
            return self.value_at_time(interval.start)
        return self._fetch_value_over(interval, max, -math.inf)

    def intervals_overlapping_with(self, timespan: Interval[T]) -> list[Interval[T]]:
        intervals: list[Interval[T]] = []
        for i, node in enumerate(_relevant_nodes(self.__projection_graph, timespan)):
            if i == 0:
                intervals.extend(
                    filter(lambda iv: not iv.is_degenerate or node.time_point == timespan.start, node.intervals)
                )
            elif node.time_point < timespan.end:
                intervals.extend(node.starting_intervals)
        return intervals
