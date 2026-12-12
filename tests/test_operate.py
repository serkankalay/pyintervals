from __future__ import annotations

import operator
from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Any, Union

import pytest

from pyintervals import Interval, IntervalHandler

T_NOW = datetime(2025, 1, 1)

IN_PLACE_OPERAND_MAPPING = {
    operator.add: operator.iadd,
    operator.sub: operator.isub,
    operator.mul: operator.imul,
    operator.truediv: operator.itruediv,
}


@pytest.mark.parametrize(
    "operand, a, b, expected_error_type, expected",
    [
        pytest.param(
            operator.add,
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW + timedelta(days=3),
                        value=10,
                    )
                ]
            ),
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW + timedelta(days=3),
                        value=5,
                    )
                ]
            ),
            None,  # No error expected
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW + timedelta(days=3),
                        value=15,
                    ),
                ]
            ),
            id="adding two IntervalHandlers. They both have the exact same domain.",
        ),
        pytest.param(
            operator.add,
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW + timedelta(days=3),
                        value=10,
                    )
                ]
            ),
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=1),
                        T_NOW + timedelta(days=1),
                        value=5,
                    )
                ]
            ),
            None,  # No error expected
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW - timedelta(days=1),
                        value=10,
                    ),
                    Interval(
                        T_NOW - timedelta(days=1),
                        T_NOW + timedelta(days=1),
                        value=15,
                    ),
                    Interval(
                        T_NOW + timedelta(days=1),
                        T_NOW + timedelta(days=3),
                        value=10,
                    ),
                ]
            ),
            id="adding two IntervalHandlers. One is contained completely within the other.",
        ),
        pytest.param(
            operator.add,
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW + timedelta(days=3),
                        value=10,
                    )
                ]
            ),
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW + timedelta(days=1),
                        T_NOW + timedelta(days=5),
                        value=5,
                    )
                ]
            ),
            None,  # No error expected
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW + timedelta(days=1),
                        value=10,
                    ),
                    Interval(
                        T_NOW + timedelta(days=1),
                        T_NOW + timedelta(days=3),
                        value=15,
                    ),
                    Interval(
                        T_NOW + timedelta(days=3),
                        T_NOW + timedelta(days=5),
                        value=5,
                    ),
                ]
            ),
            id="adding two IntervalHandlers. One overlaps partially with the other.",
        ),
        pytest.param(
            operator.add,
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW + timedelta(days=3),
                        value=10,
                    )
                ]
            ),
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW + timedelta(days=3),
                        T_NOW + timedelta(days=5),
                        value=5,
                    )
                ]
            ),
            None,  # No error expected
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW + timedelta(days=3),
                        value=10,
                    ),
                    Interval(
                        T_NOW + timedelta(days=3),
                        T_NOW + timedelta(days=5),
                        value=5,
                    ),
                ]
            ),
            id="adding two IntervalHandlers. One is adjacent to the other.",
        ),
        pytest.param(
            operator.add,
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW + timedelta(days=3),
                        value=10,
                    )
                ]
            ),
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW + timedelta(days=5),
                        T_NOW + timedelta(days=10),
                        value=5,
                    )
                ]
            ),
            None,  # No error expected
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW + timedelta(days=3),
                        value=10,
                    ),
                    Interval(
                        T_NOW + timedelta(days=5),
                        T_NOW + timedelta(days=10),
                        value=5,
                    ),
                ]
            ),
            id="adding two IntervalHandlers. One is disjoint from the other.",
        ),
        pytest.param(
            operator.sub,
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW + timedelta(days=3),
                        value=10,
                    )
                ]
            ),
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW + timedelta(days=3),
                        value=5,
                    )
                ]
            ),
            None,  # No error expected
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW + timedelta(days=3),
                        value=5,
                    ),
                ]
            ),
            id="subtracting two IntervalHandlers. They both have the exact same domain.",
        ),
        pytest.param(
            operator.sub,
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW + timedelta(days=3),
                        value=10,
                    )
                ]
            ),
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=1),
                        T_NOW + timedelta(days=1),
                        value=5,
                    )
                ]
            ),
            None,  # No error expected
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW - timedelta(days=1),
                        value=10,
                    ),
                    Interval(
                        T_NOW - timedelta(days=1),
                        T_NOW + timedelta(days=1),
                        value=5,
                    ),
                    Interval(
                        T_NOW + timedelta(days=1),
                        T_NOW + timedelta(days=3),
                        value=10,
                    ),
                ]
            ),
            id="subtracting two IntervalHandlers. One is contained completely within the other.",
        ),
        pytest.param(
            operator.sub,
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW + timedelta(days=3),
                        value=10,
                    )
                ]
            ),
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW + timedelta(days=1),
                        T_NOW + timedelta(days=5),
                        value=5,
                    )
                ]
            ),
            None,  # No error expected
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW + timedelta(days=1),
                        value=10,
                    ),
                    Interval(
                        T_NOW + timedelta(days=1),
                        T_NOW + timedelta(days=3),
                        value=5,
                    ),
                    Interval(
                        T_NOW + timedelta(days=3),
                        T_NOW + timedelta(days=5),
                        value=-5,
                    ),
                ]
            ),
            id="subtracting two IntervalHandlers. One overlaps partially with the other.",
        ),
        pytest.param(
            operator.sub,
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW + timedelta(days=3),
                        value=10,
                    )
                ]
            ),
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW + timedelta(days=3),
                        T_NOW + timedelta(days=5),
                        value=5,
                    )
                ]
            ),
            None,  # No error expected
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW + timedelta(days=3),
                        value=10,
                    ),
                    Interval(
                        T_NOW + timedelta(days=3),
                        T_NOW + timedelta(days=5),
                        value=-5,
                    ),
                ]
            ),
            id="subtracting two IntervalHandlers. One is adjacent to the other.",
        ),
        pytest.param(
            operator.sub,
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW + timedelta(days=3),
                        value=10,
                    )
                ]
            ),
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW + timedelta(days=5),
                        T_NOW + timedelta(days=10),
                        value=5,
                    )
                ]
            ),
            None,  # No error expected
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW + timedelta(days=3),
                        value=10,
                    ),
                    Interval(
                        T_NOW + timedelta(days=5),
                        T_NOW + timedelta(days=10),
                        value=-5,
                    ),
                ]
            ),
            id="subtracting two IntervalHandlers. One is disjoint from the other.",
        ),
        pytest.param(
            operator.mul,
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW + timedelta(days=3),
                        value=10,
                    )
                ]
            ),
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW + timedelta(days=3),
                        value=5,
                    )
                ]
            ),
            None,  # No error expected
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW + timedelta(days=3),
                        value=50,
                    ),
                ]
            ),
            id="multiplying two IntervalHandlers. They both have the exact same domain.",
        ),
        pytest.param(
            operator.mul,
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW + timedelta(days=3),
                        value=10,
                    )
                ]
            ),
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=1),
                        T_NOW + timedelta(days=1),
                        value=5,
                    )
                ]
            ),
            None,  # No error expected
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW - timedelta(days=1),
                        value=0,
                    ),
                    Interval(
                        T_NOW - timedelta(days=1),
                        T_NOW + timedelta(days=1),
                        value=50,
                    ),
                    Interval(
                        T_NOW + timedelta(days=1),
                        T_NOW + timedelta(days=3),
                        value=0,
                    ),
                ]
            ),
            id="multiplying two IntervalHandlers. One is contained completely within the other.",
        ),
        pytest.param(
            operator.mul,
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW + timedelta(days=3),
                        value=10,
                    )
                ]
            ),
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW + timedelta(days=1),
                        T_NOW + timedelta(days=5),
                        value=5,
                    )
                ]
            ),
            None,  # No error expected
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW + timedelta(days=1),
                        value=0,
                    ),
                    Interval(
                        T_NOW + timedelta(days=1),
                        T_NOW + timedelta(days=3),
                        value=50,
                    ),
                    Interval(
                        T_NOW + timedelta(days=3),
                        T_NOW + timedelta(days=5),
                        value=0,
                    ),
                ]
            ),
            id="multiplying two IntervalHandlers. One overlaps partially with the other.",
        ),
        pytest.param(
            operator.mul,
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW + timedelta(days=3),
                        value=10,
                    )
                ]
            ),
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW + timedelta(days=3),
                        T_NOW + timedelta(days=5),
                        value=5,
                    )
                ]
            ),
            None,  # No error expected
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW + timedelta(days=5),
                        value=0,
                    ),
                ]
            ),
            id="multiplying two IntervalHandlers. One is adjacent to the other.",
        ),
        pytest.param(
            operator.mul,
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW + timedelta(days=3),
                        value=10,
                    )
                ]
            ),
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW + timedelta(days=5),
                        T_NOW + timedelta(days=10),
                        value=5,
                    )
                ]
            ),
            None,  # No error expected
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW + timedelta(days=3),
                        value=0,
                    ),
                    Interval(
                        T_NOW + timedelta(days=5),
                        T_NOW + timedelta(days=10),
                        value=0,
                    ),
                ]
            ),
            id="multiplying two IntervalHandlers. One is disjoint from the other.",
        ),
        pytest.param(
            operator.truediv,
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW + timedelta(days=3),
                        value=10,
                    )
                ]
            ),
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW + timedelta(days=3),
                        value=5,
                    )
                ]
            ),
            None,  # No error expected
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW + timedelta(days=3),
                        value=2,
                    ),
                ]
            ),
            id="dividing two IntervalHandlers. They both have the exact same domain.",
        ),
        pytest.param(
            operator.truediv,
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW + timedelta(days=3),
                        value=10,
                    )
                ]
            ),
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=1),
                        T_NOW + timedelta(days=1),
                        value=5,
                    )
                ]
            ),
            ZeroDivisionError,
            None,
            id="dividing two IntervalHandlers. One is contained completely within the other. "
            "Where the intervals don't overlap and where the value of the denominator is zero, "
            "there will be a zero division error.",
        ),
        pytest.param(
            operator.truediv,
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW + timedelta(days=3),
                        value=10,
                    )
                ]
            ),
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW + timedelta(days=1),
                        T_NOW + timedelta(days=5),
                        value=5,
                    )
                ]
            ),
            ZeroDivisionError,
            None,
            id="dividing two IntervalHandlers. One is contained completely within the other. "
            "Where the intervals don't overlap and where the value of the denominator is zero, "
            "there will be a zero division error.",
        ),
        pytest.param(
            operator.truediv,
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW + timedelta(days=3),
                        value=10,
                    )
                ]
            ),
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW + timedelta(days=3),
                        T_NOW + timedelta(days=5),
                        value=5,
                    )
                ]
            ),
            ZeroDivisionError,
            None,
            id="dividing two IntervalHandlers. One is contained completely within the other. "
            "Where the intervals don't overlap and where the value of the denominator is zero, "
            "there will be a zero division error.",
        ),
        pytest.param(
            operator.truediv,
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW + timedelta(days=3),
                        value=10,
                    )
                ]
            ),
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW + timedelta(days=5),
                        T_NOW + timedelta(days=10),
                        value=5,
                    )
                ]
            ),
            ZeroDivisionError,
            None,
            id="dividing two IntervalHandlers. One is contained completely within the other. "
            "Where the intervals don't overlap and where the value of the denominator is zero, "
            "there will be a zero division error.",
        ),
        pytest.param(
            operator.truediv,
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW + timedelta(days=3),
                        value=10,
                    )
                ]
            ),
            IntervalHandler(
                intervals=[
                    Interval(datetime.min, datetime.max, value=1),
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW + timedelta(days=3),
                        value=4,
                    ),
                ]
            ),
            None,  # No error expected,
            IntervalHandler(
                intervals=[
                    Interval(datetime.min, T_NOW - timedelta(days=3), value=0),
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW + timedelta(days=3),
                        value=2,
                    ),
                    Interval(T_NOW + timedelta(days=3), datetime.max, value=0),
                ]
            ),
            id="dividing two IntervalHandlers. They both have the exact same domain. "
            "To prevent `ZeroDivisionError`, a 'baseline' value of 1 "
            "is added to the denominating `IntervalHandler`.",
        ),
        pytest.param(
            operator.truediv,
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW + timedelta(days=3),
                        value=10,
                    )
                ]
            ),
            IntervalHandler(
                intervals=[
                    Interval(datetime.min, datetime.max, value=1),
                    Interval(
                        T_NOW - timedelta(days=1),
                        T_NOW + timedelta(days=1),
                        value=4,
                    ),
                ]
            ),
            None,  # No error expected,
            IntervalHandler(
                intervals=[
                    Interval(datetime.min, T_NOW - timedelta(days=3), value=0),
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW - timedelta(days=1),
                        value=10,
                    ),
                    Interval(
                        T_NOW - timedelta(days=1),
                        T_NOW + timedelta(days=1),
                        value=2,
                    ),
                    Interval(
                        T_NOW + timedelta(days=1),
                        T_NOW + timedelta(days=3),
                        value=10,
                    ),
                    Interval(T_NOW + timedelta(days=3), datetime.max, value=0),
                ]
            ),
            id="dividing two IntervalHandlers. They both have the exact same domain. "
            "To prevent `ZeroDivisionError`, a 'baseline' value of 1 "
            "is added to the denominating `IntervalHandler`.",
        ),
        pytest.param(
            operator.truediv,
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW + timedelta(days=3),
                        value=10,
                    )
                ]
            ),
            IntervalHandler(
                intervals=[
                    Interval(datetime.min, datetime.max, value=1),
                    Interval(
                        T_NOW + timedelta(days=1),
                        T_NOW + timedelta(days=5),
                        value=4,
                    ),
                ]
            ),
            None,  # No error expected,
            IntervalHandler(
                intervals=[
                    Interval(datetime.min, T_NOW - timedelta(days=3), value=0),
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW + timedelta(days=1),
                        value=10,
                    ),
                    Interval(
                        T_NOW + timedelta(days=1),
                        T_NOW + timedelta(days=3),
                        value=2,
                    ),
                    Interval(T_NOW + timedelta(days=3), datetime.max, value=0),
                ]
            ),
            id="dividing two IntervalHandlers. They both have the exact same domain. "
            "To prevent `ZeroDivisionError`, a 'baseline' value of 1 "
            "is added to the denominating `IntervalHandler`.",
        ),
        pytest.param(
            operator.truediv,
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW + timedelta(days=3),
                        value=10,
                    )
                ]
            ),
            IntervalHandler(
                intervals=[
                    Interval(datetime.min, datetime.max, value=1),
                    Interval(
                        T_NOW + timedelta(days=3),
                        T_NOW + timedelta(days=5),
                        value=4,
                    ),
                ]
            ),
            None,  # No error expected,
            IntervalHandler(
                intervals=[
                    Interval(datetime.min, T_NOW - timedelta(days=3), value=0),
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW + timedelta(days=3),
                        value=10,
                    ),
                    Interval(T_NOW + timedelta(days=3), datetime.max, value=0),
                ]
            ),
            id="dividing two IntervalHandlers. They both have the exact same domain. "
            "To prevent `ZeroDivisionError`, a 'baseline' value of 1 "
            "is added to the denominating `IntervalHandler`.",
        ),
        pytest.param(
            operator.truediv,
            IntervalHandler(
                intervals=[
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW + timedelta(days=3),
                        value=10,
                    )
                ]
            ),
            IntervalHandler(
                intervals=[
                    Interval(datetime.min, datetime.max, value=1),
                    Interval(
                        T_NOW + timedelta(days=5),
                        T_NOW + timedelta(days=10),
                        value=4,
                    ),
                ]
            ),
            None,  # No error expected,
            IntervalHandler(
                intervals=[
                    Interval(datetime.min, T_NOW - timedelta(days=3), value=0),
                    Interval(
                        T_NOW - timedelta(days=3),
                        T_NOW + timedelta(days=3),
                        value=10,
                    ),
                    Interval(T_NOW + timedelta(days=3), datetime.max, value=0),
                ]
            ),
            id="dividing two IntervalHandlers. They both have the exact same domain. "
            "To prevent `ZeroDivisionError`, a 'baseline' value of 1 "
            "is added to the denominating `IntervalHandler`.",
        ),
    ],
)
@pytest.mark.parametrize(
    "is_in_place",
    [
        pytest.param(False, id="Regular"),
        pytest.param(True, id="In-place"),
    ],
)
def test_operate(
    operand: Callable[[Any, Any], Any],
    a: IntervalHandler,
    b: IntervalHandler,
    expected_error_type: Union[type[Exception], None],
    is_in_place: bool,
    expected: Union[IntervalHandler, None],
) -> None:
    if is_in_place:
        in_place_operand = IN_PLACE_OPERAND_MAPPING[operand]
        if expected_error_type is not None:
            with pytest.raises(expected_error_type):
                in_place_operand(a, b)
        else:
            result = in_place_operand(a, b)
            assert result is a
            assert a == expected
    else:
        if expected_error_type is not None:
            with pytest.raises(expected_error_type):
                operand(a, b)
        else:
            result = operand(a, b)
            assert result == expected


def _day(n: int) -> datetime:
    return T_NOW + timedelta(days=n)


def test_result_only_covers_what_the_operands_cover() -> None:
    a = IntervalHandler([Interval(_day(1), _day(5), 2), Interval(_day(8), _day(10), 4)])
    b = IntervalHandler([Interval(_day(3), _day(7), 1)])

    # Nothing before day 1, nothing in the gap between day 7 and day 8, nothing after day 10.
    assert (a + b).intervals == [
        Interval(_day(1), _day(3), 2),
        Interval(_day(3), _day(5), 3),
        Interval(_day(5), _day(7), 1),
        Interval(_day(8), _day(10), 4),
    ]


def test_result_keeps_zero_where_an_operand_covers() -> None:
    a = IntervalHandler([Interval(_day(1), _day(5), 2), Interval(_day(8), _day(10), 4)])

    assert (a - a).intervals == [Interval(_day(1), _day(5), 0), Interval(_day(8), _day(10), 0)]


def test_result_merges_consecutive_intervals_with_the_same_value() -> None:
    a = IntervalHandler([Interval(_day(1), _day(3), 2), Interval(_day(3), _day(5), 1)])
    b = IntervalHandler([Interval(_day(3), _day(5), 1), Interval(_day(4), _day(4), 7)])

    # 2 until day 3 and 1 + 1 afterwards. The degenerate interval at day 4 does not split the result.
    assert (a + b).intervals == [Interval(_day(1), _day(5), 2)]


def test_result_does_not_merge_over_a_gap() -> None:
    a = IntervalHandler([Interval(_day(1), _day(3), 2), Interval(_day(5), _day(7), 2)])

    assert (a + IntervalHandler()).intervals == [Interval(_day(1), _day(3), 2), Interval(_day(5), _day(7), 2)]


@pytest.mark.parametrize("operand", list(IN_PLACE_OPERAND_MAPPING), ids=lambda o: o.__name__)
def test_result_of_handlers_without_timespan_is_empty(operand: Callable[[Any, Any], Any]) -> None:
    only_degenerate = IntervalHandler([Interval(_day(1), _day(1), 5)])

    assert operand(IntervalHandler(), IntervalHandler()).intervals == []
    assert operand(only_degenerate, IntervalHandler()).intervals == []


def test_division_works_where_the_denominator_covers_the_numerator() -> None:
    a = IntervalHandler([Interval(_day(1), _day(5), 10)])
    b = IntervalHandler([Interval(_day(0), _day(3), 5), Interval(_day(3), _day(6), 2)])

    assert (a / b).intervals == [
        Interval(_day(0), _day(1), 0),
        Interval(_day(1), _day(3), 2),
        Interval(_day(3), _day(5), 5),
        Interval(_day(5), _day(6), 0),
    ]


def test_in_place_statement_keeps_the_handler() -> None:
    a = IntervalHandler([Interval(_day(1), _day(5), 2)])
    original = a

    a += IntervalHandler([Interval(_day(3), _day(7), 1)])
    assert a is original
    assert a.value_at_time(_day(4)) == 3

    a -= IntervalHandler([Interval(_day(3), _day(7), 1)])
    a *= IntervalHandler([Interval(_day(1), _day(7), 3)])
    a /= IntervalHandler([Interval(_day(1), _day(7), 2)])
    assert a is original
    assert a.intervals == [Interval(_day(1), _day(5), 3), Interval(_day(5), _day(7), 0)]


@pytest.mark.parametrize(
    "operand", [*IN_PLACE_OPERAND_MAPPING, *IN_PLACE_OPERAND_MAPPING.values()], ids=lambda o: o.__name__
)
def test_operating_with_something_else_than_a_handler_is_not_supported(operand: Callable[[Any, Any], Any]) -> None:
    handler = IntervalHandler([Interval(_day(1), _day(5), 2)])

    with pytest.raises(TypeError, match="unsupported operand"):
        operand(handler, 1)

    assert handler.intervals == [Interval(_day(1), _day(5), 2)]
