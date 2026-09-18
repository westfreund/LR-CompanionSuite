"""``lrcheck`` -- LR-CheckVersion, the fourth tool in the suite.

A command of its own, like the others: it answers a question none of them
does -- what state is every library in, and which are behind the version
Lightroom writes today.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

import argparse
import sys
from typing import Optional, Sequence

from ..cli import GLOBAL_FLAG_DEFAULTS, _add_global_flags
from ..logging_setup import setup_logging
from ..version import CHECKVERSION_NAME, REVISION, __build_date__
from .cli import add_subcommands, cmd_check


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="lrcheck",
        description=(
            "{n} {r} -- what state every Lightroom library is in, and which are "
            "behind the version Lightroom writes today. Reads only; the one "
            "action is to open a library so you can confirm its upgrade.".format(
                n=CHECKVERSION_NAME, r=REVISION
            )
        ),
    )
    parser.add_argument(
        "--version",
        action="version",
        version="{n} {r} - build {d}".format(n=CHECKVERSION_NAME, r=REVISION, d=__build_date__),
    )
    _add_global_flags(parser)
    inner = parser.add_subparsers(dest="check_command", metavar="COMMAND")
    add_subcommands(inner, _add_global_flags)
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    for flag, value in GLOBAL_FLAG_DEFAULTS.items():
        if not hasattr(args, flag):
            setattr(args, flag, value)
    if not getattr(args, "check_command", None):
        parser.print_help()
        return 2
    setup_logging(
        debug=args.debug,
        verbose=args.verbose,
        quiet=args.quiet,
        log_file=args.log_file,
        log_dir=args.log_dir,
        tag="lrcheck",
    )
    return cmd_check(args)


if __name__ == "__main__":  # pragma: no cover - module entry point
    sys.exit(main())
