from __future__ import annotations

import datetime as dt
import math
import os
import subprocess
import sys
import types

import pytest

import eday


def test_package_is_callable_without_ceasing_to_be_a_module() -> None:
    assert isinstance(eday, types.ModuleType)
    assert callable(eday)
    assert eday.__path__
    assert eday.Eday is type(eday(0))
    assert eday(0) == 0.0


def test_epoch_and_iso_conversions() -> None:
    assert eday.from_date("1970-01-01") == 0
    assert eday.from_date("1970-01-02") == 1
    assert eday.from_date("1969-12-31T17:00:00-07:00") == 0
    assert eday.from_date(dt.date(1970, 1, 2)) == 1
    assert eday.from_date(dt.datetime(1970, 1, 2)) == 1
    assert eday.to_date(0) == dt.datetime(1970, 1, 1, tzinfo=dt.timezone.utc)


def test_naive_strings_do_not_depend_on_process_timezone() -> None:
    if not hasattr(__import__("time"), "tzset"):
        pytest.skip("time.tzset is unavailable")

    code = "import time, eday; time.tzset(); print(float(eday.from_date('1970-01-01T00:00:00')))"
    values = []
    for timezone in ("UTC", "Europe/Vilnius", "America/New_York", "Asia/Tokyo"):
        env = os.environ.copy()
        env["TZ"] = timezone
        result = subprocess.run(
            [sys.executable, "-c", code],
            check=True,
            capture_output=True,
            text=True,
            env=env,
        )
        values.append(float(result.stdout))
    assert values == [0.0, 0.0, 0.0, 0.0]


def test_unrestricted_time_expressions() -> None:
    assert eday("25:50") == pytest.approx(1.0763888888888888)
    assert eday("-0:05") == pytest.approx(-5 / (24 * 60))
    assert eday("100.5:100.15:100.125") == pytest.approx(
        (100.5 * 3600 + 100.15 * 60 + 100.125) / 86400
    )


def test_julian_day_roundtrip() -> None:
    assert eday.from_jd(2440587.5) == 0
    assert eday.to_jd(0) == 2440587.5
    assert eday.from_jd(2459580.5) == 18993
    assert eday(18993).to_jd() == 2459580.5


def test_extended_years_and_fraction_scaling() -> None:
    value = eday("-4713-11-24T12:00:00Z")
    assert value == pytest.approx(-2440587.5)
    assert value.isoformat().startswith("-4713-11-24T12:00:00")

    start = eday("10000-01-01T00:00:00Z")
    fractional = eday("10000-01-01T00:00:00.123Z")
    assert (fractional - start) * 86400 == pytest.approx(0.123, abs=5e-5)
    assert fractional.isoformat().startswith("10000-01-01T00:00:00.12")


def test_invalid_extended_dates_are_rejected() -> None:
    for text in ("10000-13-01", "10000-02-30", "10000-01-01T24:00"):
        with pytest.raises(ValueError):
            eday(text)


def test_arithmetic_preserves_type() -> None:
    value = eday(1)
    assert isinstance(value + 2, eday.Eday)
    assert isinstance(2 + value, eday.Eday)
    assert isinstance(value - 2, eday.Eday)
    assert isinstance(2 - value, eday.Eday)
    assert value + dt.timedelta(hours=12) == 1.5
    assert value - dt.timedelta(hours=12) == 0.5


def test_repr_and_decimal_time_formatting() -> None:
    assert repr(eday("2022-02-17")) == "19040.0 <2022-02-17T00:00:00+00:00>"
    assert eday(20000.123456789).format() == "20,000 T 1:23:45.6789"
    assert eday(-0.5).format() == "-0 T 5:00:00"
    assert eday(-0.00001).format() == "-0 T 0:00:01"
    assert repr(eday(math.inf)) == "inf"


def test_datetime_boundaries() -> None:
    assert eday(eday.MIN_DATETIME).to_date() == dt.datetime.min.replace(tzinfo=dt.timezone.utc)
    final_datetime = eday("9999-12-31T23:59:59.999999Z").to_date()
    assert final_datetime.year == 9999
    assert final_datetime < dt.datetime.max.replace(tzinfo=dt.timezone.utc)
    with pytest.raises(ValueError):
        eday("10000-01-01").to_date()


def test_now_is_current_utc_epoch_day() -> None:
    before = dt.datetime.now(dt.timezone.utc)
    value = eday.now()
    after = dt.datetime.now(dt.timezone.utc)
    assert isinstance(value, eday.Eday)
    assert before <= value.to_date() <= after


def test_cli_and_module_execution() -> None:
    command = [sys.executable, "-m", "eday", "0", "--date"]
    result = subprocess.run(command, check=True, capture_output=True, text=True)
    assert result.stdout.strip() == "1970-01-01T00:00:00+00:00"

    result = subprocess.run(
        [sys.executable, "-m", "eday"],
        check=True,
        capture_output=True,
        text=True,
    )
    assert float(result.stdout.strip()) > 20_000


def test_unsupported_values_report_the_source_type() -> None:
    with pytest.raises(TypeError, match="object"):
        eday(object())
