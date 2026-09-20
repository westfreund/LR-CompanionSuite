"""The colour schemes the suite can be dressed in.

Colours are *data*, so they live here in the core rather than in a window:
:mod:`lrcompanion.gui.theme` turns a scheme into a Qt palette, the command
lines can name one without importing Qt at all, and a test can check the
contrast of every scheme without opening a window. The rule that no core
module knows about a user interface holds -- nothing here imports Qt.

Each scheme is seven colours and a name. Seven is enough because Qt derives
the rest, and few enough that a new scheme is a readable five lines rather
than a screenful nobody checks:

``window``
    The furniture: the area behind everything, and what buttons are cut from.
``base``
    Where something is entered or listed -- fields, tables, the log pane.
``text`` / ``muted``
    The writing on both of those, and the writing that matters less: units,
    counts, the explanation under a field.
``accent`` / ``on_accent``
    What is chosen, ticked, in progress or being pointed at, and the writing
    that sits on top of it.
``border``
    The lines between panes: visible enough to separate, quiet enough not to
    draw a grid over the photographs.

The dark schemes sit near Lightroom's own grey on purpose. The suite is used
beside Lightroom, often on the same screen, and a bright window next to a dark
one is a lamp in the corner of your eye while you are judging an exposure.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional, Tuple

#: The scheme used when nobody has chosen one. Dark, because the suite stands
#: beside Lightroom, and turquoise because Andreas asked for it.
DEFAULT = "teal-dark"

#: The name that means *change nothing*: whatever the operating system draws.
#: Kept as a scheme rather than as a missing setting so that "the system look"
#: is something you can choose back, not only something you have not left yet.
SYSTEM = "system"


@dataclass(frozen=True)
class Scheme:
    """One way of colouring the suite."""

    key: str
    label: Tuple[str, str]  # (English, German)
    dark: bool
    window: str
    base: str
    text: str
    muted: str
    accent: str
    on_accent: str
    border: str

    def named(self, language: str = "en") -> str:
        return self.label[1] if language == "de" else self.label[0]


def _scheme(key: str, label: Tuple[str, str], dark: bool, inks: str) -> Scheme:
    """One row of the table below.

    The seven colours are written as one space-separated string so that a
    scheme stays a glance rather than eleven lines: window, base, text,
    muted, accent, on_accent, border, in that order.
    """
    window, base, text, muted, accent, on_accent, border = inks.split()
    return Scheme(key, label, dark, window, base, text, muted, accent, on_accent, border)


#: Every scheme, in the order they are offered. The system look comes first
#: because it is the one that was there before any of this.
#:
#:                window   base     text     muted    accent   on_accent border
# A table of colours reads as a table, so the formatter is asked to leave it:
# fmt: off
SCHEMES: Dict[str, Scheme] = {
    scheme.key: scheme
    for scheme in (
        _scheme(SYSTEM, ("System colours", "Systemfarben"), False, "- - - - - - -"),
        _scheme(
            "teal-dark", ("Turquoise, dark", "Türkis, dunkel"), True,
            "#2c3133 #222628 #e7eded #93a1a3 #2bb3a8 #07211f #3d4446",
        ),
        _scheme(
            "teal-light", ("Turquoise, light", "Türkis, hell"), False,
            "#eef5f4 #ffffff #1b2b2b #5d7373 #0d8078 #ffffff #ccdedc",
        ),
        _scheme(
            "slate-dark", ("Slate, dark", "Schiefer, dunkel"), True,
            "#2b2e33 #212429 #e6e8ec #98a0ac #5b8fd6 #07152b #3c4048",
        ),
        _scheme(
            "amber-dark", ("Amber, dark", "Bernstein, dunkel"), True,
            "#312e2a #262320 #eeeae3 #a79d8f #d39a35 #241703 #474139",
        ),
        _scheme(
            "lilac-dark", ("Lilac, dark", "Lila, dunkel"), True,
            "#2f2c35 #252229 #eae7f0 #9f99ad #9b7ad6 #150a26 #443f4e",
        ),
        _scheme(
            "paper", ("Paper, light", "Papier, hell"), False,
            "#f4f2ee #ffffff #24211c #6d675d #8a6a3a #ffffff #ddd8cf",
        ),
    )
}
# fmt: on

#: The order they are offered in, which is the order they are written above.
ORDER = tuple(SCHEMES)


def names() -> Tuple[str, ...]:
    """Every scheme key, in the order they should be offered."""
    return ORDER


def scheme(key: Optional[str] = None) -> Scheme:
    """The scheme *key* names, or the default when it names nothing.

    An unknown name is not an error: a preferences file written by a later
    revision, or edited by hand, must not stop the suite from starting.
    """
    return SCHEMES.get(str(key or ""), SCHEMES[DEFAULT])


def label(key: str, language: str = "en") -> str:
    """What to call *key* in *language*."""
    return scheme(key).named(language)
