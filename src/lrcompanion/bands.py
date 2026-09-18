"""Ranges a photographer thinks in: ISO stops, focal lengths, apertures.

Here rather than in either tool, because both want them and they have to agree.
LR-MetaSearch offers them as a list to search by; LR-FolderCraft builds folders
out of them. A library sorted into ``ISO 800-1599`` and then searched for
``800-1599`` should find exactly that folder, and two tables drifting apart
would be a bug nobody could see from either side.

Every band is **half-open**: at least *low*, below *high*. Neighbouring bands
can then never both miss a value between them -- an aperture of f/1.41 is not
f/1.4, and a table written in nominal f-numbers drops it.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

from typing import NamedTuple, Optional, Sequence, Tuple


class Band(NamedTuple):
    """One step of a measured field: at least *low*, below *high*."""

    low: float
    high: Optional[float]
    label: str

    @property
    def value(self) -> str:
        """How the band is written down in a filter, e.g. ``800-1600``."""
        return "{lo:g}-{hi}".format(
            lo=self.low, hi="" if self.high is None else "{h:g}".format(h=self.high)
        )

    def holds(self, measurement: float) -> bool:
        return measurement >= self.low and (self.high is None or measurement < self.high)


def steps(edges: Sequence[float], names: Sequence[str]) -> Tuple[Band, ...]:
    highs = list(edges[1:]) + [None]
    return tuple(Band(low, high, name) for low, high, name in zip(edges, highs, names))


#: ISO in the doubling steps a photographer thinks in. Half-open, so an
#: intermediate setting -- ISO 320 is a real thing, ISO 250 too -- lands in the
#: step below its nominal neighbour rather than nowhere at all.
ISO_BANDS = steps(
    (0, 50, 100, 200, 400, 800, 1600, 3200, 6400, 12800, 25600),
    (
        "1–49",
        "50–99",
        "100–199",
        "200–399",
        "400–799",
        "800–1599",
        "1600–3199",
        "3200–6399",
        "6400–12799",
        "12800–25599",
        "25600+",
    ),
)

#: Focal length in the ranges that describe a way of seeing rather than a lens:
#: ultra-wide, wide, standard, short and long tele.
FOCAL_BANDS = steps(
    (0, 14, 24, 35, 50, 85, 135, 200, 300, 500),
    (
        "–13",
        "14–23",
        "24–34",
        "35–49",
        "50–84",
        "85–134",
        "135–199",
        "200–299",
        "300–499",
        "500+",
    ),
)

#: Aperture by whole stop, the edges set half-way between two of them.
#: Lightroom keeps APEX values, so f/1.4 comes back as 1.41 and f/5.6 as 5.66
#: -- a table written in nominal f-numbers would let every one of them fall
#: through.
APERTURE_BANDS = steps(
    (0, 1.2, 1.7, 2.4, 3.4, 4.8, 6.7, 9.5, 13.5, 19.0),
    (
        "f/1.0 and faster",
        "f/1.4",
        "f/2",
        "f/2.8",
        "f/4",
        "f/5.6",
        "f/8",
        "f/11",
        "f/16",
        "f/22 and smaller",
    ),
)


def band_for(measurement: Optional[float], bands: Sequence[Band]) -> Optional[Band]:
    """Which band *measurement* falls into, or nothing where it is not known."""
    if measurement is None:
        return None
    try:
        value = float(measurement)
    except (TypeError, ValueError):  # pragma: no cover - a corrupt column
        return None
    for band in bands:
        if band.holds(value):
            return band
    return None  # pragma: no cover - the last band is open-ended


#: What a folder is called for a band, where the label's own spelling is not
#: usable as one. The en dash reads well in a list and is a nuisance in a path.
def folder_label(band: Optional[Band], unknown: str) -> str:
    """A band as a folder name: plain, ASCII-friendly, and sortable."""
    if band is None:
        return unknown
    if band.high is None:
        return "{lo:g}+".format(lo=band.low)
    return "{lo:g}-{hi:g}".format(lo=band.low, hi=band.high - 1)
