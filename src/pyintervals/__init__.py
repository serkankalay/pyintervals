from __future__ import annotations

from ._typing import Measurable, Ordered
from .interval import Interval, contains, overlaps
from .interval_handler import IntervalHandler
from .itertools import HasInterval, group_connected
from .time_value_node import TimeValueNode

__version__ = __import__("importlib.metadata").metadata.version(__name__)

__all__ = [
    # document & pages
    "Interval",
    "overlaps",
    "contains",
    "IntervalHandler",
    "TimeValueNode",
    "HasInterval",
    "group_connected",
    "Ordered",
    "Measurable",
]
