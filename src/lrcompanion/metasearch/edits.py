"""What was done to a photograph: which masks, and which other edits.

Read out of ``Adobe_imageDevelopSettings``, where Lightroom already keeps it
in plain text and plain columns -- nothing in ``.lrcat-data`` is opened (see
O-36). Every value offered here was checked against Andreas's own nine
libraries on 19 September 2026 before it was believed: Lightroom names a mask
it makes itself ("Motiv 1", "Himmel 1", "Hintergrund 1"), and those default
names line up one to one with the entry's ``What`` and ``MaskSubType`` --
twenty-two subject masks, forty-four skies, eleven backgrounds, six people,
three vegetation, thirty-seven objects. The names are not used to decide anything: a person can
rename a mask. They were only the evidence for what the numbers mean.

A photograph can carry several kinds at once, so the index keeps each as a
set, written ``,sky,brush,`` -- commas at both ends, so that asking for
``,sky,`` can never also find ``,skyline,``. A photograph read and found to
have none is ``,``; one read before r41.0.0 is null, which means "not known"
and matches nothing, as everywhere else in the index.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

import re
from typing import Iterable, Optional

#: Every mask kind, in the order it is worth showing: the AI ones first,
#: because they are the ones that live beside the catalog and the ones a
#: merge can lose (O-40).
MASK_KINDS = (
    "ai_subject",
    "ai_sky",
    "ai_background",
    "ai_people",
    "ai_object",
    "ai_landscape",
    "ai_other",
    "brush",
    "linear",
    "radial",
    "other",
    "none",
)

#: The AI kinds, whose raster data sits in ``.lrcat-data`` rather than in the
#: catalog. Everything else is geometry inside the develop settings and
#: travels with the row.
AI_KINDS = frozenset(kind for kind in MASK_KINDS if kind.startswith("ai_"))

#: Other things done to a photograph, beside its masks.
EDIT_ASPECTS = ("retouch", "cropped", "grayscale", "point_color", "hdr")

#: ``MaskSubCategoryID`` for an AI selection made through a category rather
#: than a single button. Only the ones seen in a real library are named; any
#: other lands in ``ai_other`` until it has been seen too.
_PEOPLE_CATEGORIES = frozenset({4, 20036})
_BACKGROUND_CATEGORIES = frozenset({22})
_SKY_CATEGORIES = frozenset({50006})

_ENTRY = re.compile(r'What\s*=\s*"Mask/([A-Za-z]+)"')
_SUBTYPE = re.compile(r"MaskSubType\s*=\s*(\d+)")
_CATEGORY = re.compile(r"MaskSubCategoryID\s*=\s*(\d+)")


def _kind(what: str, block: str) -> Optional[str]:
    """One mask entry, as one of :data:`MASK_KINDS`, or nothing to report.

    ``Aggregate`` is a container around other entries and ``Ellipse`` is the
    shape of a healing spot, not a mask -- both are left to what they hold or
    to the retouch flag.
    """
    if what == "Image":
        subtypes = _SUBTYPE.findall(block)
        sub = int(subtypes[-1]) if subtypes else -1
        if sub == 1:
            return "ai_subject"
        if sub == 2:
            return "ai_sky"
        categories = _CATEGORY.findall(block)
        if sub == 0 and not categories:
            # "Select Object": a subtype of 0 with no category. Named "Objekt"
            # by Lightroom thirty-seven times in Andreas's libraries, and the
            # same numbers where a mask carries no name at all.
            return "ai_object"
        cat = int(categories[-1]) if categories else -1
        if cat in _SKY_CATEGORIES:
            return "ai_sky"
        if cat in _BACKGROUND_CATEGORIES:
            return "ai_background"
        if cat in _PEOPLE_CATEGORIES:
            return "ai_people"
        if 50000 <= cat < 51000:
            return "ai_landscape"
        return "ai_other"
    if what == "Paint":
        return "brush"
    if what == "Gradient":
        return "linear"
    if what == "CircularGradient":
        return "radial"
    if what in ("Aggregate", "Ellipse"):
        return None
    return "other"


def mask_kinds(text: Optional[str], has_masks, has_ai_masks) -> Optional[str]:
    """The masks on one photograph, as the set the index stores.

    *text* is the develop settings, read only where Lightroom says there is a
    mask at all -- reading it for every photograph would read a library's
    whole editing history to learn that most of it has none.
    """
    if has_masks is None and has_ai_masks is None:
        return None
    if not has_masks and not has_ai_masks:
        return ","
    found = set()
    text = text or ""
    # Lightroom writes an entry's fields in alphabetical order, so
    # ``MaskSubType`` and ``MaskSubCategoryID`` come *before* ``What`` -- the
    # first cut read after it and filed all eighty-five of Andreas's AI masks
    # under "other". What belongs to an entry is therefore what lies between
    # the previous entry's ``What`` and this one's.
    previous_end = 0
    for entry in _ENTRY.finditer(text):
        kind = _kind(entry.group(1), text[previous_end : entry.start()])
        previous_end = entry.end()
        if kind:
            found.add(kind)
    # Lightroom's own flag wins where the text says nothing it recognises: an
    # AI mask of a kind no library here has used yet is still an AI mask.
    if has_ai_masks and not (found & AI_KINDS):
        found.add("ai_other")
    if not found:
        found.add("other")
    return _as_set(found, MASK_KINDS)


def edit_aspects(
    retouch, grayscale, point_color, hdr, cropped_width, cropped_height, file_width, file_height
) -> Optional[str]:
    """The other edits on one photograph, as the set the index stores.

    ``hasRetouch`` is not a boolean in a real catalog: it is null where there
    is none and a string of flags such as ``00101`` where there is, so any
    ``1`` in it counts. A crop is read from the dimensions, with a pixel of
    slack for rounding, because Lightroom keeps no flag for it.
    """
    known = (retouch, grayscale, point_color, hdr, cropped_width, file_width)
    if all(value is None for value in known):
        return None
    found = set()
    if retouch is not None and "1" in str(retouch):
        found.add("retouch")
    if _truthy(grayscale):
        found.add("grayscale")
    if _truthy(point_color):
        found.add("point_color")
    if _truthy(hdr):
        found.add("hdr")
    try:
        if cropped_width and file_width and cropped_height and file_height:
            if (
                float(cropped_width) < float(file_width) - 1
                or float(cropped_height) < float(file_height) - 1
            ):
                found.add("cropped")
    except (TypeError, ValueError):  # pragma: no cover - a corrupt dimension
        pass
    return _as_set(found, EDIT_ASPECTS)


def _truthy(value) -> bool:
    try:
        return bool(value) and float(value) > 0
    except (TypeError, ValueError):
        return False


def _as_set(found: Iterable[str], order: tuple) -> str:
    """``,a,b,`` in the canonical order, or ``,`` for an empty set."""
    chosen = [name for name in order if name in set(found)]
    return "," + ",".join(chosen) + "," if chosen else ","


def members(stored: Optional[str]) -> list:
    """The names in a stored set; ``["none"]`` for masks read and found empty."""
    if stored is None:
        return []
    return [name for name in stored.split(",") if name]
