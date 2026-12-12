📐 pyintervals
===============================

.. image:: https://img.shields.io/pypi/v/pyintervals.svg?style=flat-square&color=blue
   :target: https://pypi.python.org/pypi/pyintervals

.. image:: https://img.shields.io/pypi/pyversions/pyintervals.svg?style=flat-square
   :target: https://pypi.python.org/pypi/pyintervals

.. image:: https://img.shields.io/pypi/l/pyintervals.svg?style=flat-square&color=blue
   :target: https://pypi.python.org/pypi/pyintervals

.. image:: https://img.shields.io/badge/mypy-strict-forestgreen?style=flat-square
   :target: https://mypy.readthedocs.io/en/stable/command_line.html#cmdoption-mypy-strict

.. image:: https://img.shields.io/badge/coverage-99%25-forestgreen?style=flat-square
   :target: https://github.com/serkankalay/pyintervals

.. image::  https://img.shields.io/github/actions/workflow/status/serkankalay/pyintervals/tests.yml?branch=master&style=flat-square
   :target: https://github.com/serkankalay/pyintervals

**Execute efficient interval operations in Python.**

*(Currently in active development. Leave a* ⭐️ *on GitHub if you're interested how this develops!)*

Why?
--------

Inspired by a discussion and initial implementation in a professional project
and a library I've been using in one of my previous jobs, **pyintervals** is born.

Intervals pop up frequently in programming, specifically in domains where you
have an activity or a proxy for it.

- Suppose you are implementing a single machine scheduling algorithm.
  In order to schedule an operation, you need to make sure that the machine is available
  during your desired time of operation.
- Or you are implementing a booking system and need to check
  that the hotel has at least 1 room with desired number of beds for the dates selected.
  For such cases, you need to control some information overlapping with an interval.

As the examples suggest, intervals are mostly about date and time, and that is what the
examples below use. However, **pyintervals** works with any type that can be put in order,
such as ``int``, ``float`` or the types of `whenever <https://github.com/ariebovenberg/whenever>`_.
See `Other types of points`_.

How?
--------

Declare ``Interval`` objects with **pyintervals** and check whether they ``overlap`` with each other or
one ``contains`` the other.

.. code-block:: python

  from pyintervals import Interval, overlaps, contains
  from datetime import datetime

  my_first_interval = Interval(start=datetime(2017,5,20,12,15),end=datetime(2024,10,10,19,0))
  my_second_interval = Interval(start=datetime(2024,10,6,7,21),end=datetime(2024,10,10,19,0))

  overlaps(my_first_interval, my_second_interval)
  >>> True

  my_first_interval.overlaps_with(my_second_interval)
  >>> True

  contains(my_first_interval, my_second_interval)
  >>> True

  my_first_interval.contains(my_second_interval)
  >>> True

  my_third_interval=Interval(start=datetime(1988,5,21,10,45),end=datetime(1989,6,20,1,30))
  overlaps(my_first_interval,my_third_interval)
  >>> False

  contains(my_first_interval,my_third_interval)
  >>> False

**pyintervals** also supports `degenerate` intervals, which have their ``start`` equal to their ``end``.

.. code-block:: python

  my_degenerate_interval = Interval(start=datetime(2024,10,10,9,0), end=datetime(2024,10,10,9,0))

  overlaps(my_first_interval, my_degenerate_interval)
  >>> True

  my_same_degenerate_interval = Interval(start=datetime(2024,10,10,9,0), end=datetime(2024,10,10,9,0))

  overlaps(my_degenerate_interval, my_same_degenerate_interval)
  >>> True

Grouping connected items
~~~~~~~~~~~~~~~~~~~~~~~~

Often you do not need a single interval but the *clusters* of items that belong together.
Suppose a hotel wants to know which bookings form a continuous block of occupancy, so that
the cleaning crew can be scheduled once per block. ``group_connected`` does exactly that:
it takes your items and yields lists of the items that are connected.

Items are connected when their intervals overlap *or touch*. A booking ending at 12:00 and
another starting at 12:00 belong to the same group, whereas a gap of any length separates groups.

.. code-block:: python

  from dataclasses import dataclass
  from pyintervals import Interval, group_connected

  @dataclass
  class Booking:
      guest: str
      interval: Interval  # Items expose their interval with this attribute

  bookings = [
      Booking("Ada", Interval(start=datetime(2025,7,21,9,0), end=datetime(2025,7,21,11,0))),
      Booking("Bob", Interval(start=datetime(2025,7,21,10,0), end=datetime(2025,7,21,12,0))),
      Booking("Cem", Interval(start=datetime(2025,7,21,12,0), end=datetime(2025,7,21,13,0))),
      Booking("Dan", Interval(start=datetime(2025,7,21,15,0), end=datetime(2025,7,21,16,0))),
  ]

  [[booking.guest for booking in group] for group in group_connected(bookings)]
  >>> [['Ada', 'Bob', 'Cem'], ['Dan']]

Ada and Bob overlap, and Cem starts right when Bob leaves, so the three form one group.
Dan comes after a gap and stands alone.

If your items do not have an ``interval`` attribute, tell ``group_connected`` how to find it with ``key``.
Items can be given in any order; groups are yielded in start order and items within a group are
ordered by ``start``, with ties kept in input order.

.. code-block:: python

  group_connected(reversed(bookings), key=lambda booking: booking.interval)

If your items are already ordered by ``start``, pass ``assume_sorted=True`` to stream the groups lazily.
A violation of the order raises a ``ValueError`` as soon as it is encountered.

Degenerate intervals have no timespan, so they are dropped and never appear in a group.

What else?
-----------

Interval concept also leads to `aggregate value over time`. Let's dive with an example:

Let there be a beautiful and exclusive patisserie and you heard it from a foodie friend.
She/he suggested you to go there as soon as possible.
You checked your agenda and seems you have an empty spot at your calendar starting at 12:30.
The place is open between 9:00-12:00 and 13:00 - 16:00 daily.

If you want to programmatically check whether the shop is open at a given time **T**, then
you need to iterate over `all (in the worst case)` the time intervals the patisserie is open
for the time you are curious about, 12:30 in this case. This will take `O(n)` time.

Linear time is nice but can we not improve it? Well, with **pyintervals**, you can!
What we essentially are curious about is the status of that beautiful store at a given time.
**pyintervals** allows you to fetch this value in `O(log n)` time.

.. code-block:: python

  # Add open times with value 1
  mon_interval_1 = Interval(start=datetime(2025,7,21,9,00),end=datetime(2025,7,21,12,0), value=1)
  mon_interval_2 = Interval(start=datetime(2025,7,21,13,00),end=datetime(2025,7,21,16,0), value=1)
  tue_interval_1 = Interval(start=datetime(2025,7,22,9,00),end=datetime(2025,7,22,12,0), value=1)
  tue_interval_2 = Interval(start=datetime(2025,7,22,13,00),end=datetime(2025,7,22,16,0), value=1)

  capacity = IntervalHandler()
  capacity.add(
      [
          mon_interval_1,
          mon_interval_2,
          tue_interval_1,
          tue_interval_2,
      ]
  )

  # Check the capacity, which indicates open when value is positive
  capacity.value_at_time(datetime(2025,7,21,9,30))
  >>> 1  # Open

  capacity.value_at_time(datetime(2025,7,21,12,30))
  >>> 0  # Closed

  capacity.value_at_time(datetime(2025,7,22,13,00))
  >>> 1  # Open

  capacity.value_at_time(datetime(2025,7,22,16,00))
  >>> 0  # Closed

  capacity.value_at_time(datetime(2025,7,22,15,59))
  >>> 1  # Open

Minimum and maximum value over a timespan
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Knowing the status at a single moment is often not enough. You do not want to arrive at the
patisserie only to be shown the door halfway through your cake, so the question becomes:
is the shop open during my *whole* visit? ``min_over`` and ``max_over`` answer this by returning
the lowest and the highest value the handler takes over a given interval.

.. code-block:: python

  # A visit from 13:30 to 15:00
  afternoon_visit = Interval(start=datetime(2025,7,21,13,30), end=datetime(2025,7,21,15,0))

  capacity.min_over(afternoon_visit)
  >>> 1  # Open during the whole visit

  # A visit from 11:30 to 13:30, running into the lunch break
  lunch_visit = Interval(start=datetime(2025,7,21,11,30), end=datetime(2025,7,21,13,30))

  capacity.min_over(lunch_visit)
  >>> 0  # Closed at some point during the visit

  capacity.max_over(lunch_visit)
  >>> 1  # Open at some point during the visit

The given interval is treated as ``[start, end)``, so a value that only begins at its ``end`` is not
taken into account. For a degenerate interval, both return the value at that moment,
just like ``value_at_time``.

Intervals overlapping with a timespan
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Sometimes the value is not what you are after, but the intervals behind it.
``intervals_overlapping_with`` returns the intervals of the handler that overlap with a given
timespan, following the same rules as ``overlaps``.

.. code-block:: python

  capacity.intervals_overlapping_with(lunch_visit)
  >>> [mon_interval_1, mon_interval_2]

  # Nothing overlaps with the lunch break itself
  lunch_break = Interval(start=datetime(2025,7,21,12,0), end=datetime(2025,7,21,13,0))

  capacity.intervals_overlapping_with(lunch_break)
  >>> []

Combining handlers
~~~~~~~~~~~~~~~~~~

The patisserie has 10 seats and takes reservations. How many seats are free at a given time?
Keep the seats in one handler, the reservations in another and subtract one from the other.
Handlers support ``+``, ``-``, ``*`` and ``/``, each applied to their values over time.

.. code-block:: python

  seats = IntervalHandler(
      [
          Interval(start=datetime(2025,7,21,9,0), end=datetime(2025,7,21,12,0), value=10),
          Interval(start=datetime(2025,7,21,13,0), end=datetime(2025,7,21,16,0), value=10),
      ]
  )
  reserved = IntervalHandler(
      [
          Interval(start=datetime(2025,7,21,10,0), end=datetime(2025,7,21,11,0), value=4),
          Interval(start=datetime(2025,7,21,13,0), end=datetime(2025,7,21,14,0), value=6),
      ]
  )

  free_seats = seats - reserved

  free_seats.value_at_time(datetime(2025,7,21,10,30))
  >>> 6

  [(i.start.strftime("%H:%M"), i.end.strftime("%H:%M"), i.value) for i in free_seats.intervals]
  >>> [('09:00', '10:00', 10), ('10:00', '11:00', 6), ('11:00', '12:00', 10), ('13:00', '14:00', 4), ('14:00', '16:00', 10)]

The result is a new handler that only has intervals where at least one of the two handlers has one.
Neither has anything during the lunch break, so the result has nothing there either.
Consecutive intervals with the same value are merged into one.

The in-place versions, ``+=``, ``-=``, ``*=`` and ``/=``, update the handler on the left instead.
Its intervals are replaced by the intervals of the result.

.. code-block:: python

  seats -= reserved

  seats.value_at_time(datetime(2025,7,21,13,30))
  >>> 4

Division raises a ``ZeroDivisionError`` when the handler on the right is 0 at a time where
the handler on the left has an interval. ``reserved / seats`` works, as there are seats whenever
there is a reservation, while ``seats / reserved`` does not.

Other types of points
~~~~~~~~~~~~~~~~~~~~~

The start and the end of an interval do not have to be a ``datetime``. Anything that can be put
in order with ``<`` and ``<=`` will do, as long as all points of a handler are of the same type.

.. code-block:: python

  # Positions on a shelf, in centimeters
  shelf = IntervalHandler([Interval(start=0, end=40, value=1), Interval(start=25, end=90, value=1)])

  shelf.value_at_time(30)
  >>> 2

  # Exact moments in time, with whenever
  from whenever import Instant

  call = Interval(start=Instant.from_utc(2025,7,21,9), end=Instant.from_utc(2025,7,21,9,45))

``duration`` and ``get_area`` need a bit more: the points have to support ``-`` as well.
What you get back is whatever the difference of two points is.

.. code-block:: python

  Interval(start=0, end=40).duration()
  >>> 40

  call.duration()
  >>> TimeDelta("PT45m")

  # Words can be put in order, but there is no distance between them
  Interval(start="apple", end="cherry").overlaps_with(Interval(start="banana", end="date"))
  >>> True

  Interval(start="apple", end="cherry").duration()
  >>> TypeError: unsupported operand type(s) for -: 'str' and 'str'

The types follow the points for a type checker, too: ``Interval(0, 40)`` is an ``Interval[int]`` and
a handler of those is an ``IntervalHandler[int]``. Without a parameter, ``Interval`` and ``IntervalHandler``
stand for ``Interval[datetime]`` and ``IntervalHandler[datetime]``. An empty handler of another type needs
to be told so, as there is nothing to tell the type from: ``IntervalHandler[int]()``.

See roadmap_ for the list of available and upcoming features.

When?
---------

Start with **pyintervals** right away with

.. code-block:: bash

  pip install pyintervals

.. _roadmap:

Roadmap
---------
**pyintervals** is in active development and not feature complete yet. Please see below
for completed and planned features.

Features:

✅ = implemented, 🚧 = planned, ❌ = not planned

- Fundamentals:
    - ✅ Overlap controls
    - ✅ Contain controls
    - ✅ Grouping connected objects with intervals
- Interval Handler:
    - ✅ Own intervals with associated values
    - ✅ Provide value projection graph
    - ✅ Query value over time
    - ✅ Query min/max value over time
    - ✅ Access intervals overlapping with a specific timespan
    - ✅ Combine handlers with arithmetic operators
- Single-level Pegging:
    - 🚧 Introduce object association to Intervals
    - 🚧 Single level pegging with first-in-first-out
    - 🚧 Enable callback for pegging quantity
    - 🚧 Enable callback for pegging matching
- Support other comparable types
    - ✅ Define comparable protocol and generics
    - ✅ Adapt Interval and Interval Handler concepts

Acknowledgements
----------------

Following resources and people have inspired **pyintervals**:

- `Always use [closed, open) intervals <https://fhur.me/posts/always-use-closed-open-intervals>`_
- `Arie Bovenberg <https://github.com/ariebovenberg>`_
- `pdfje (for initial setup of this project) <https://github.com/ariebovenberg/pdfje>`_
- `Sam de Wringer <https://github.com/samdewr>`_
- Tim Lamballais-Tessensohn
