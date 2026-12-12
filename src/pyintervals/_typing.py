from __future__ import annotations

from typing import Protocol, Self


class Ordered(Protocol):
    """A point that can be put in order with other points of its own type, such as an ``int`` or a ``datetime``.

    This is all an ``Interval`` and an ``IntervalHandler`` need from the type of their points.
    """

    def __lt__(self, other: Self, /) -> bool: ...

    def __le__(self, other: Self, /) -> bool: ...


class Measurable[D](Ordered, Protocol):
    """An ordered point that can be subtracted from another one, which gives the distance ``D`` between the two.

    This is what ``Interval.duration`` and ``IntervalHandler.get_area`` need on top of the order.
    For a ``datetime`` the distance is a ``timedelta``, for an ``int`` it is an ``int``.
    """

    def __sub__(self, other: Self, /) -> D: ...
