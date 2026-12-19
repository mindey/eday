"""Callable package interface for epoch-day arithmetic.

The module deliberately remains callable for compatibility::

    import eday
    instant = eday("2026-12-19T12:00:00Z")

Unlike older releases, the real module object is retained, so normal package
features—including ``python -m eday``—continue to work.
"""

from __future__ import annotations

import datetime as _datetime
import sys as _sys
from numbers import Real as _Real
from types import ModuleType as _ModuleType
from typing import Any as _Any

from .core import (
    JDAYS_ATZERO,
    MAX_DATETIME,
    MIN_DATETIME,
    SECONDS_IN_DAY,
    UTC,
    Eday,
)

__version__ = "1.2.0.dev0"


def now() -> Eday:
    """Return the current UTC time as an :class:`Eday`."""
    return Eday.now()


def from_date(value: str | _datetime.date | _datetime.datetime) -> Eday:
    """Convert a date-like value to an :class:`Eday`."""
    return Eday.from_date(value)


def from_jd(value: _Real) -> Eday:
    """Convert an astronomical Julian day to an :class:`Eday`."""
    return Eday.from_jd(value)


def to_date(value: _Any) -> _datetime.datetime:
    """Convert an epoch-day-compatible value to a UTC datetime."""
    return Eday(value).to_date()


def to_jd(value: _Any) -> float:
    """Convert an epoch-day-compatible value to a Julian day."""
    return Eday(value).to_jd()


class _CallableEdayModule(_ModuleType):
    def __call__(self, value: _Any) -> Eday:
        return Eday(value)


_module = _sys.modules[__name__]
if not isinstance(_module, _CallableEdayModule):
    _module.__class__ = _CallableEdayModule

__all__ = [
    "JDAYS_ATZERO",
    "MAX_DATETIME",
    "MIN_DATETIME",
    "SECONDS_IN_DAY",
    "UTC",
    "Eday",
    "from_date",
    "from_jd",
    "now",
    "to_date",
    "to_jd",
]
