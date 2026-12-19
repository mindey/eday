"""Command-line interface for :mod:`eday`."""

from __future__ import annotations

import argparse
import re
from collections.abc import Sequence

from .core import Eday

_NUMBER = re.compile(r"^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$")


def _value(text: str | None) -> Eday:
    if text is None:
        return Eday.now()
    if _NUMBER.fullmatch(text.strip()):
        return Eday(float(text))
    return Eday(text)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="eday",
        description="Convert dates and epoch-day values.",
    )
    parser.add_argument("value", nargs="?", help="date/time text or numeric epoch day")
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--date", action="store_true", help="print a UTC ISO date")
    output.add_argument("--jd", action="store_true", help="print a Julian day")
    output.add_argument(
        "--decimal-time",
        action="store_true",
        help="print grouped decimal-day notation",
    )
    output.add_argument("--repr", dest="as_repr", action="store_true", help="print value and date")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    value = _value(args.value)
    if args.date:
        print(value.isoformat())
    elif args.jd:
        print(repr(value.to_jd()))
    elif args.decimal_time:
        print(value.format())
    elif args.as_repr:
        print(repr(value))
    else:
        print(repr(float(value)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
