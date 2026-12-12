from __future__ import annotations

from typing import Final, final


@final
class NegativeInfinity:
    """A point that sorts before every other value, whatever the type of that value.

    The projection graph of an ``IntervalHandler`` always starts with a node at this point, so that
    every other point has a predecessor. It is never the start or the end of an ``Interval``.
    There is only one instance of it: ``TIME_ZERO``.
    """

    __slots__ = ()
    __instance: NegativeInfinity | None = None

    def __new__(cls) -> NegativeInfinity:
        if cls.__instance is None:
            cls.__instance = super().__new__(cls)
        return cls.__instance

    def __lt__(self, other: object) -> bool:
        return other is not self

    def __le__(self, other: object) -> bool:
        return True

    def __gt__(self, other: object) -> bool:
        return False

    def __ge__(self, other: object) -> bool:
        return other is self

    def __eq__(self, other: object) -> bool:
        return other is self

    def __hash__(self) -> int:
        return hash(NegativeInfinity)

    def __repr__(self) -> str:
        return "-inf"

    def __reduce__(self) -> str:
        # Copying and unpickling give back the one and only instance.
        return "TIME_ZERO"


TIME_ZERO: Final = NegativeInfinity()
