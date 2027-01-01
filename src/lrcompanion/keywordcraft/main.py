"""``lrkey`` -- LR-KeywordCraft, the fifth tool in the suite.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

import argparse
import sys
from typing import Optional, Sequence

from ..cli import GLOBAL_FLAG_DEFAULTS, _add_global_flags
from ..logging_setup import setup_logging
from ..version import KEYWORDCRAFT_NAME, REVISION, __build_date__
from .cli import add_subcommands, cmd_key


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="lrkey",
        description=(
            "{n} {r} -- what the folder names already say, as keywords on the "
            "photographs. Only ever adds, backs up first, and every run can be "
            "taken back.".format(n=KEYWORDCRAFT_NAME, r=REVISION)
        ),
    )
    parser.add_argument(
        "--version",
        action="version",
        version="{n} {r} - build {d}".format(n=KEYWORDCRAFT_NAME, r=REVISION, d=__build_date__),
    )
    _add_global_flags(parser)
    inner = parser.add_subparsers(dest="key_command", metavar="COMMAND")
    add_subcommands(inner, _add_global_flags)
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    for flag, value in GLOBAL_FLAG_DEFAULTS.items():
        if not hasattr(args, flag):
            setattr(args, flag, value)
    if not getattr(args, "key_command", None):
        parser.print_help()
        return 2
    setup_logging(
        debug=args.debug,
        verbose=args.verbose,
        quiet=args.quiet,
        log_file=args.log_file,
        log_dir=args.log_dir,
        tag="lrkey",
    )
    return cmd_key(args)


if __name__ == "__main__":  # pragma: no cover - module entry point
    sys.exit(main())
