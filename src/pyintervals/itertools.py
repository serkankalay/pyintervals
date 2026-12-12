from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Protocol, cast, overload

from ._typing import Ordered
from .interval import Interval
from .interval_handler import IntervalHandler


class HasInterval[P: Ordered = datetime](Protocol):
    @property
    def interval(self) -> Interval[P]: ...


def _by_interval_attribute[P: Ordered](item: HasInterval[P]) -> Interval[P]:
    return item.interval


def _sweep[T, P: Ordered](
    items: Iterable[T], key: Callable[[T], Interval[P]], group_touching: bool
) -> Iterator[list[T]]:
    """Streams groups of connected items out of ``items``, which must be ordered by ``start``."""
    group: list[T] = []
    group_end: P | None = None
    previous_start: P | None = None

    for item in items:
        interval = key(item)
        if interval.is_degenerate:
            continue

        if previous_start is not None and interval.start < previous_start:
            raise ValueError("Items must be ordered by start when `assume_sorted=True`.")
        previous_start = interval.start

        starts_new_group = group_end is not None and (
            interval.start > group_end if group_touching else interval.start >= group_end
        )

        if starts_new_group:
            yield group
            group = []
            group_end = None

        group.append(item)
        group_end = interval.end if group_end is None else max(group_end, interval.end)

    if group:
        yield group


@dataclass(frozen=True, order=True)
class _OwnedInterval[P: Ordered, T](Interval[P]):
    """An interval that remembers the item it was made for, so the handler's nodes lead back to the items."""

    owner: T = field(kw_only=True, compare=False, repr=False)


def _via_handler[T, P: Ordered](
    items: Iterable[T], key: Callable[[T], Interval[P]], group_touching: bool
) -> Iterator[list[T]]:
    """Groups connected items out of ``items`` in any order, by walking an ``IntervalHandler``'s graph."""
    intervals: list[_OwnedInterval[P, T]] = []
    for item in items:
        interval = key(item)
        if not interval.is_degenerate:
            # The handler sums values, so a value of 1 makes a node's value the number of active items.
            intervals.append(_OwnedInterval(interval.start, interval.end, value=1, owner=item))

    if not intervals:
        return

    handler = IntervalHandler(intervals)

    group: list[T] = []
    group_end: P | None = None
    for node in handler.projection_graph:
        if node.value > 0:
            current_intervals = node.starting_intervals
            new_group_end = max(interval.end for interval in current_intervals) if current_intervals else None
            if group_touching:
                # `starting_intervals` has one entry per item starting here, in input order.
                if group_end is None or (new_group_end is not None and new_group_end > group_end):
                    group_end = new_group_end
                group.extend(cast("_OwnedInterval[P, T]", i).owner for i in current_intervals)
            else:
                if group_end is None or group_end > node.time_point:
                    group.extend(cast("_OwnedInterval[P, T]", i).owner for i in current_intervals)
                else:
                    yield group
                    group = list(cast("_OwnedInterval[P, T]", i).owner for i in current_intervals)

                if group_end is None or (new_group_end is not None and new_group_end > group_end):
                    group_end = new_group_end
        elif group:
            yield group
            group = []
            group_end = None


@overload
def group_connected[T: HasInterval[Any]](
    of: Iterable[T], *, assume_sorted: bool = False, group_touching: bool = True
) -> Iterator[list[T]]: ...


@overload
def group_connected[T, P: Ordered](
    of: Iterable[T], *, key: Callable[[T], Interval[P]], assume_sorted: bool = False, group_touching: bool = True
) -> Iterator[list[T]]: ...


def group_connected[T](
    of: Iterable[T],
    *,
    key: Callable[[T], Interval[Any]] | None = None,
    assume_sorted: bool = False,
    group_touching: bool = True,
) -> Iterator[list[T]]:
    """Groups connected items together, yielding each group as a list of the original items.

    Items are connected when their intervals overlap or, by default, *touch*: ``[a, b)`` and
    ``[b, c)`` belong to the same group, while a gap of any positive length separates groups.
    Groups are yielded in start order, and items within a group are ordered by ``start`` with
    ties kept in input order.

    Degenerate intervals (``start == end``) carry no timespan, so they are dropped and never yielded.

    Args:
        of: The items to group.
        key: Returns the interval of an item. Defaults to reading the item's ``interval`` attribute.
        assume_sorted: Declares that ``of`` is ordered by ``start``, which lets groups be streamed
            lazily. A violation raises ``ValueError`` once it is encountered.
        group_touching: Whether items that merely touch are connected. When ``False``, only
            overlapping items are, so ``[a, b)`` and ``[b, c)`` end up in separate groups unless
            another item overlaps both.
    """
    # Without `key`, the overloads guarantee `T` has an `interval` attribute.
    resolved_key = key if key is not None else cast(Callable[[T], Interval[Any]], _by_interval_attribute)

    return _sweep(of, resolved_key, group_touching) if assume_sorted else _via_handler(of, resolved_key, group_touching)
