"""``lrcs`` -- open the suite's launcher.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

import argparse
import sys
from typing import Optional, Sequence

from .. import colours
from ..preferences import (
    colour_scheme,
    language,
    preferences_path,
    set_colour_scheme,
    set_language,
)
from ..version import REVISION, SUITE_NAME, __build_date__
from . import TOOLS


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="lrcs",
        description="{n} {r} -- open the launcher, which offers every tool in the suite.".format(
            n=SUITE_NAME, r=REVISION
        ),
    )
    parser.add_argument(
        "--version",
        action="version",
        version="{n} {r} - build {d}".format(n=SUITE_NAME, r=REVISION, d=__build_date__),
    )
    parser.add_argument("--lang", choices=["en", "de"], default=None, help="for this run only")
    parser.add_argument(
        "--set-language",
        choices=["en", "de"],
        default=None,
        help="remember this language for every tool in the suite, then stop",
    )
    parser.add_argument(
        "--colours",
        "--colors",
        dest="colours",
        choices=list(colours.names()),
        default=None,
        help="remember these colours for every window in the suite, then stop",
    )
    parser.add_argument(
        "--list", action="store_true", help="name the tools instead of opening the window"
    )
    args = parser.parse_args(argv)

    if args.set_language:
        set_language(args.set_language)
        print(
            "Die Suite spricht jetzt Deutsch."
            if args.set_language == "de"
            else "The suite now speaks English."
        )
        print("  {p}".format(p=preferences_path()))
        return 0

    if args.colours:
        set_colour_scheme(args.colours)
        spoken = "de" if args.lang == "de" else "en"
        print(
            "Die Suite wird jetzt in {n} gezeichnet.".format(n=colours.label(args.colours, "de"))
            if spoken == "de"
            else "The suite is now drawn in {n}.".format(n=colours.label(args.colours, "en"))
        )
        print("  {p}".format(p=preferences_path()))
        return 0

    if args.list:
        # The colours are named here as well as offered in every window: a
        # setting you can only reach by opening a window is one you cannot put
        # back if a window is left in a colour you cannot read.
        print("  language: {l}, colours: {c}\n".format(l=language(), c=colour_scheme()))
        for tool in TOOLS:
            print("  {n:<20} {c}".format(n=tool.name, c=tool.command))
        return 0

    try:
        from .launcher import run
    except ImportError:
        print(
            "The launcher needs the graphical extra:\n"
            "  pip install 'lr-companion-suite[gui]'\n\n"
            "Without it the tools are still there on the command line:"
        )
        for tool in TOOLS:
            print("  {n:<20} {c}".format(n=tool.name, c=tool.command))
        return 1

    # The launcher reads the stored preference itself; only an explicit
    # ``--lang`` has to be handed on.
    return run(["lrcs"] + (["--lang={c}".format(c=args.lang)] if args.lang else []))


if __name__ == "__main__":  # pragma: no cover - module entry point
    sys.exit(main())
