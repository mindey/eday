"""Core epoch-day type and conversion routines."""

from __future__ import annotations

import datetime as dt
import math
import re
from decimal import Decimal
from numbers import Real
from typing import Any, TypeVar

import juliandate as jd

SECONDS_IN_DAY = 86_400.0
JDAYS_ATZERO = 2_440_587.5
UTC = dt.timezone.utc
_EPOCH = dt.datetime(1970, 1, 1, tzinfo=UTC)
MIN_DATETIME = -719_162.0
_DATETIME_UPPER_EXCLUSIVE = 2_932_897.0
MAX_DATETIME = math.nextafter(_DATETIME_UPPER_EXCLUSIVE, -math.inf)

_E = TypeVar("_E", bound="Eday")

_TIME_EXPRESSION = re.compile(
    r"^(?P<sign>[+-]?)(?P<hours>\d+(?:\.\d+)?)"
    r":(?P<minutes>[+-]?\d+(?:\.\d+)?)"
    r"(?::(?P<seconds>[+-]?\d+(?:\.\d+)?))?$"
)
_EXTENDED_ISO = re.compile(
    r"^(?P<year>[+-]?\d+)"
    r"(?:-(?P<month>\d{2})"
    r"(?:-(?P<day>\d{2})"
    r"(?:[T ](?P<hour>\d{2}):(?P<minute>\d{2})"
    r"(?::(?P<second>\d{2})(?:\.(?P<fraction>\d+))?)?"
    r"(?P<timezone>Z|[+-]\d{2}:\d{2})?"
    r")?"
    r")?"
    r")?$"
)


def _datetime_to_days(value: dt.datetime) -> float:
    """Convert a datetime to epoch days, interpreting naïve values as UTC.

    The day and sub-day components are combined explicitly. Near the upper
    datetime boundary, binary-float rounding can otherwise turn the final
    microseconds of year 9999 into the first instant of year 10000.
    """
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    delta = value - _EPOCH
    fraction = (delta.seconds + delta.microseconds / 1_000_000.0) / SECONDS_IN_DAY
    result = float(delta.days) + fraction
    upper_day = float(delta.days + 1)
    # A datetime's sub-day component is strictly below one day. On runtimes
    # where the final microsecond rounds upward, preserve that invariant.
    if result >= upper_day:
        return math.nextafter(upper_day, -math.inf)
    return result


def _parse_time_expression(value: str) -> float | None:
    match = _TIME_EXPRESSION.fullmatch(value)
    if match is None:
        return None

    sign = -1.0 if match.group("sign") == "-" else 1.0
    hours = float(match.group("hours"))
    minutes = float(match.group("minutes"))
    seconds = float(match.group("seconds") or 0.0)
    return sign * (hours * 3_600.0 + minutes * 60.0 + seconds) / SECONDS_IN_DAY


def _is_gregorian_leap_year(year: int) -> bool:
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def _days_in_month(year: int, month: int) -> int:
    if month == 2:
        return 29 if _is_gregorian_leap_year(year) else 28
    if month in {4, 6, 9, 11}:
        return 30
    return 31


def _timezone_offset_days(value: str | None) -> float:
    if value in {None, "Z"}:
        return 0.0
    sign = 1 if value[0] == "+" else -1
    hours, minutes = (int(part) for part in value[1:].split(":"))
    if hours > 23 or minutes > 59:
        raise ValueError(f"Invalid UTC offset: {value}")
    return sign * (hours * 60 + minutes) / (24.0 * 60.0)


def _parse_extended_iso(value: str) -> float | None:
    match = _EXTENDED_ISO.fullmatch(value)
    if match is None:
        return None

    year = int(match.group("year"))
    month = int(match.group("month") or 1)
    day = int(match.group("day") or 1)
    hour = int(match.group("hour") or 0)
    minute = int(match.group("minute") or 0)
    second = int(match.group("second") or 0)
    fraction = match.group("fraction") or ""

    if not 1 <= month <= 12:
        raise ValueError(f"Invalid month in date string: {value}")
    if not 1 <= day <= _days_in_month(year, month):
        raise ValueError(f"Invalid day in date string: {value}")
    if hour > 23 or minute > 59 or second > 59:
        raise ValueError(f"Invalid time in date string: {value}")

    microsecond = int((fraction + "000000")[:6]) if fraction else 0
    offset = _timezone_offset_days(match.group("timezone"))
    return (
        jd.from_gregorian(year, month, day, hour, minute, second, microsecond)
        - offset
        - JDAYS_ATZERO
    )


def _parse_date_text(value: str) -> float:
    text = value.strip()
    if not text:
        raise ValueError("Date string cannot be empty")

    interval = _parse_time_expression(text)
    if interval is not None:
        return interval

    # Python 3.10 and earlier do not accept the ISO ``Z`` suffix here.
    iso_text = text[:-1] + "+00:00" if text.endswith("Z") else text
    try:
        parsed = dt.datetime.fromisoformat(iso_text)
    except ValueError:
        parsed = None

    if parsed is not None:
        return _datetime_to_days(parsed)

    extended = _parse_extended_iso(text)
    if extended is not None:
        return extended

    raise ValueError(f"Unable to parse date string: {value}")


def _format_year(year: int) -> str:
    if year < 0:
        return f"-{abs(year):04d}"
    return f"{year:04d}"


def _extended_isoformat(value: float) -> str:
    try:
        year, month, day, hour, minute, second, microsecond = jd.to_gregorian(value + JDAYS_ATZERO)
    except (ValueError, OverflowError) as exc:
        raise ValueError("Epoch day is outside juliandate's supported range") from exc

    # juliandate rounds the sub-second component and can occasionally return
    # exactly one million microseconds. Carry it into the next second.
    if microsecond >= 1_000_000:
        second += microsecond // 1_000_000
        microsecond %= 1_000_000
    if second >= 60:
        minute += second // 60
        second %= 60
    if minute >= 60:
        hour += minute // 60
        minute %= 60
    if hour >= 24:
        days_to_carry, hour = divmod(hour, 24)
        for _ in range(days_to_carry):
            day += 1
            if day > _days_in_month(year, month):
                day = 1
                month += 1
                if month > 12:
                    month = 1
                    year += 1

    return (
        f"{_format_year(year)}-{month:02d}-{day:02d}T"
        f"{hour:02d}:{minute:02d}:{second:02d}.{microsecond:06d}+00:00"
    )


class Eday(float):
    """A UTC instant represented as days since 1970-01-01T00:00:00Z.

    ``Eday`` is a :class:`float` subclass, so ordinary numeric comparison and
    arithmetic remain available. Addition and subtraction preserve the type.
    """

    def __new__(cls: type[_E], value: Any) -> _E:
        if isinstance(value, str):
            day = _parse_date_text(value)
        elif isinstance(value, dt.datetime):
            day = _datetime_to_days(value)
        elif isinstance(value, dt.date):
            day = _datetime_to_days(dt.datetime.combine(value, dt.time(), UTC))
        else:
            try:
                day = float(value)
            except (TypeError, ValueError, OverflowError) as exc:
                raise TypeError(
                    f"Unsupported type for Eday creation: {type(value).__name__}"
                ) from exc
        return float.__new__(cls, day)

    @classmethod
    def now(cls: type[_E]) -> _E:
        """Return the current UTC time as an epoch day."""
        return cls(dt.datetime.now(UTC))

    @classmethod
    def from_date(cls: type[_E], value: str | dt.date | dt.datetime) -> _E:
        """Convert a date, datetime, ISO string, or time expression."""
        return cls(value)

    @classmethod
    def from_jd(cls: type[_E], value: Real) -> _E:
        """Convert an astronomical Julian day to an epoch day."""
        return cls(float(value) - JDAYS_ATZERO)

    def to_date(self) -> dt.datetime:
        """Convert to a timezone-aware UTC datetime.

        Python's datetime range is years 1 through 9999. Use :meth:`isoformat`
        for values outside that range.
        """
        if not math.isfinite(self):
            raise ValueError("A non-finite epoch day has no datetime representation")
        try:
            return _EPOCH + dt.timedelta(days=float(self))
        except OverflowError as exc:
            raise ValueError("Epoch day is outside datetime's supported range") from exc

    def to_jd(self) -> float:
        """Convert to an astronomical Julian day."""
        return float(self) + JDAYS_ATZERO

    def isoformat(self) -> str:
        """Return a UTC ISO-like representation, including extended years."""
        if not math.isfinite(self):
            raise ValueError("A non-finite epoch day has no date representation")
        if MIN_DATETIME <= self <= MAX_DATETIME:
            try:
                return self.to_date().isoformat()
            except ValueError:
                pass
        return _extended_isoformat(float(self))

    def format(self) -> str:
        """Format the decimal day as ``day T d:dd:dd[.digits]``.

        This preserves the package's decimal-time notation; the digits after
        the decimal point are grouped rather than converted to sexagesimal
        clock time.
        """
        if not math.isfinite(self):
            return str(float(self))

        fixed = format(Decimal(repr(float(self))), "f")
        sign = "-" if fixed.startswith("-") else ""
        unsigned = fixed.lstrip("+-")
        whole, _, fraction = unsigned.partition(".")
        fraction = fraction.rstrip("0")
        padded = fraction.ljust(5, "0")
        decimal_time = f"{padded[0]}:{padded[1:3]}:{padded[3:5]}"
        if len(fraction) > 5:
            decimal_time += f".{fraction[5:]}"
        return f"{sign}{int(whole):,} T {decimal_time}"

    def __repr__(self) -> str:
        numeric = repr(float(self))
        if not math.isfinite(self):
            return numeric
        try:
            return f"{numeric} <{self.isoformat()}>"
        except ValueError:
            return numeric

    @staticmethod
    def _coerce_operand(other: object) -> float | object:
        if isinstance(other, dt.timedelta):
            return other.total_seconds() / SECONDS_IN_DAY
        if isinstance(other, Real):
            return float(other)
        return NotImplemented

    def __add__(self: _E, other: object) -> _E:
        value = self._coerce_operand(other)
        if value is NotImplemented:
            return NotImplemented
        return type(self)(float(self) + value)

    def __radd__(self: _E, other: object) -> _E:
        return self.__add__(other)

    def __sub__(self: _E, other: object) -> _E:
        value = self._coerce_operand(other)
        if value is NotImplemented:
            return NotImplemented
        return type(self)(float(self) - value)

    def __rsub__(self: _E, other: object) -> _E:
        value = self._coerce_operand(other)
        if value is NotImplemented:
            return NotImplemented
        return type(self)(value - float(self))
