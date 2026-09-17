"""``lrlink`` -- LR-LinkRepair, the third tool in the suite.

A command of its own, like ``lrms``: it answers a different question than
either LR-FolderCraft (reorganising a tree) or LR-MetaSearch (searching,
read-only), and a reader looking for one should not have to wade through the
other two's flags to find it.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

import argparse
import sys
from typing import Optional, Sequence

from ..cli import GLOBAL_FLAG_DEFAULTS, _add_global_flags
from ..logging_setup import setup_logging
from ..version import LINKREPAIR_NAME, REVISION, __build_date__
from .cli import add_subcommands, cmd_link


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="lrlink",
        description=(
            "{n} {r} -- mend catalog links that lead nowhere, across every "
            "library a drive holds. Never without proof, never on a drive "
            "marked as a backup.".format(n=LINKREPAIR_NAME, r=REVISION)
        ),
    )
    parser.add_argument(
        "--version",
        action="version",
        version="{n} {r} - build {d}".format(n=LINKREPAIR_NAME, r=REVISION, d=__build_date__),
    )
    _add_global_flags(parser)
    inner = parser.add_subparsers(dest="link_command", metavar="COMMAND")
    add_subcommands(inner, _add_global_flags)
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    for flag, value in GLOBAL_FLAG_DEFAULTS.items():
        if not hasattr(args, flag):
            setattr(args, flag, value)
    if not getattr(args, "link_command", None):
        parser.print_help()
        return 2
    setup_logging(
        debug=args.debug,
        verbose=args.verbose,
        quiet=args.quiet,
        log_file=args.log_file,
        log_dir=args.log_dir,
        tag="lrlink",
    )
    return cmd_link(args)


if __name__ == "__main__":  # pragma: no cover - module entry point
    sys.exit(main())
