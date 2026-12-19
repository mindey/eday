eday
====

``eday`` represents UTC instants as floating-point days since
``1970-01-01T00:00:00Z``.  The value is a ``float`` subclass, so date
arithmetic remains compact while conversion helpers stay attached to the value.

Installation
------------

.. code:: console

   pip install eday

The compact callable-module interface is preserved:

.. code:: python

   import datetime
   import eday

   epoch = eday(0)
   launch = eday("2026-12-19T12:00:00+02:00")
   tomorrow = launch + 1

   assert isinstance(epoch, float)
   assert eday.now().to_date().tzinfo is datetime.timezone.utc
   assert eday.from_jd(2440587.5) == 0
   assert eday.to_jd(0) == 2440587.5

``eday`` is still a normal Python package despite being callable.  The explicit
class is also available as ``eday.Eday``.

Inputs
------

``eday(value)`` accepts:

* numbers and objects convertible to ``float``;
* ``datetime.datetime`` and ``datetime.date`` objects;
* ISO date/time strings, with naïve values interpreted as UTC;
* extended Gregorian years outside Python's ``datetime`` range;
* unrestricted time expressions such as ``"25:50"`` or ``"-0:05"``.

.. code:: python

   eday("1970-01-01")                 # 0.0 <1970-01-01T00:00:00+00:00>
   eday("1969-12-31T17:00:00-07:00") # 0.0 <1970-01-01T00:00:00+00:00>
   eday("25:50")                      # 1.0763888888888888 <...>
   eday("-4713-11-24T12:00:00Z")     # -2440587.5 <-4713-...>

Naïve datetimes and naïve ISO strings are deliberately interpreted as UTC,
not as the host machine's local timezone.

Conversions
-----------

.. code:: python

   value = eday("2024-10-04T12:15:00Z")

   value.to_date()    # timezone-aware datetime, for years 1 through 9999
   value.to_jd()      # astronomical Julian day
   value.isoformat()  # also works with extended years
   value.format()     # grouped decimal-day notation: 20,000 T 5:10:41.666...

Command line
------------

Both the installed ``eday`` command and ``python -m eday`` are available.
Without a value they print the current epoch day.

.. code:: console

   $ python -m eday 0 --date
   1970-01-01T00:00:00+00:00

   $ eday 2024-10-04 --jd
   2460587.5

   $ eday -2440587.5 --repr
   -2440587.5 <-4713-11-24T12:00:00.000000+00:00>

Precision and range
-------------------

An epoch day is stored as a binary ``float``.  Precision therefore decreases
as values move farther from zero.  ``to_date()`` is limited by Python's
``datetime`` range, while ``isoformat()`` and Julian-day conversion support a
wider proleptic Gregorian range through ``juliandate``.

License
-------

MIT.  See ``LICENSE``.
