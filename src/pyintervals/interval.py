from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from functools import cached_property
from typing import Protocol

from ._typing import Measurable, Ordered
from .constants import NegativeInfinity


class _Spans[P](Protocol):
    """Anything that starts and ends at a point. An ``Interval`` is one.

    ``Interval`` itself cannot be covariant in the type of its points, as it is a dataclass.
    This protocol can, which lets ``duration`` and ``get_area`` tell the distance from the points.
    """

    @property
    def start(self) -> P: ...

    @property
    def end(self) -> P: ...


@dataclass(frozen=True, order=True)
class Interval[T: Ordered = datetime]:
    start: T
    end: T
    value: float = field(default=0)

    def __post_init__(self) -> None:
        if self.start > self.end:
            raise RuntimeError(f"Invalid interval: {self.end=} is earlier than {self.start=}")

    @cached_property
    def is_degenerate(self) -> bool:
        return self.start == self.end

    def duration[D](self: _Spans[Measurable[D]]) -> D:
        return self.end - self.start

    def overlaps_with(self, other: Interval[T]) -> bool:
        return overlaps(self, other)

    def contains(self, other: Interval[T]) -> bool:
        return contains(self, other)


def _get_ordered[T: Ordered](interval: Interval[T], other: Interval[T]) -> tuple[Interval[T], Interval[T]]:
    return (interval, other) if interval.start <= other.start else (other, interval)


def contains_point[T: Ordered](interval: Interval[T], point: T | NegativeInfinity) -> bool:
    if interval.is_degenerate:
        return interval.start == point
    else:
        return interval.start <= point < interval.end


def overlaps[T: Ordered](interval: Interval[T], other: Interval[T]) -> bool:
    # If both are degenerate, then we should check
    # whether they're at the exact same time.
    if interval.is_degenerate and other.is_degenerate:
        return contains_point(interval, other.start)

    # If only 1 is degenerate, then we check that
    # the point is included in the other.
    if interval.is_degenerate:
        return contains_point(other, interval.start)

    if other.is_degenerate:
        return contains_point(interval, other.start)

    # We have 2 non-degenerate intervals. We take them in order
    # and check whether they're exclusive.
    first, second = _get_ordered(interval, other)
    return second.start < first.end


def contains[T: Ordered](interval: Interval[T], other: Interval[T]) -> bool:
    # If the other interval is degenerate, then we can check with overlaps.
    if other.is_degenerate:
        return overlaps(interval, other)

    # We have at least one non-degenerate interval.
    return interval.start <= other.start and interval.end >= other.end


def intersection[T: Ordered](interval: Interval[T], other_interval: Interval[T]) -> Interval[T] | None:
    if overlaps(interval, other_interval):
        return Interval(
            max([interval.start, other_interval.start]),
            min([interval.end, other_interval.end]),
        )
    else:
        return None
