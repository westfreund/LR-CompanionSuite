"""Which values a field actually holds, and how often.

A search is easier to assemble from a list of what is there than from an empty
field to type into. Nobody remembers whether the camera was recorded as
``NIKON Z 8`` or ``Nikon Z8``, and a keyword mistyped by one letter finds
nothing while explaining nothing -- the empty result looks exactly like the
answer "you own no such photograph".

Every list here is counted **under the criteria already set**, with one
deliberate exception: the field's own selection is left out of its own count.
Counting it in would answer "how many of the cameras you already chose are the
cameras you already chose", and every other camera would read as zero. Leaving
it out means each number says what would happen if that one value were the
choice -- so a number beside a value is a promise that it leads somewhere.

Everything here reads, and nothing here knows about a user interface.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

import re
from typing import Iterable, List, NamedTuple, Optional, Sequence, Tuple

from ..bands import APERTURE_BANDS, FOCAL_BANDS, ISO_BANDS, Band
from .edits import EDIT_ASPECTS, MASK_KINDS, members
from .query import EDITS, PICKS, Filter, conditions
from .store import Index


class Value(NamedTuple):
    """One value a field holds, ready to be offered for choosing."""

    #: What goes into the filter. Exactly what the index stores, never prettied
    #: up: a value that has been made readable can no longer be searched with.
    value: str
    #: What a person reads. The same as ``value`` unless it needs saying
    #: differently -- a band is stored as ``800-1600`` and read as ``800–1599``.
    #: Empty when the value itself is empty (no colour label, no keyword), so
    #: that whoever shows it can name that in their own language.
    label: str
    count: int


BANDS = {
    "iso_bands": ISO_BANDS,
    "focal_bands": FOCAL_BANDS,
    "aperture_bands": APERTURE_BANDS,
}

#: How a keyword hierarchy is written down, in the index and here. The same
#: separator Lightroom's own XMP export uses.
KEYWORD_SEPARATOR = "|"

#: What counts as a part of a file name: a run of letters, two or more. The
#: digits are what makes each name unique and are therefore the one thing
#: nobody wants to pick from a list -- ``DSC_4711`` offers ``DSC``, and that is
#: what "everything the camera numbered" is called.
_WORDS = re.compile(r"[^\W\d_]{2,}", re.UNICODE)


#: The fields whose stored value is a number and whose *meaning* is a word.
#: The list offers the word, and the filter carries the word, so that a saved
#: search reads as what it is rather than as ``pick = -1``.
CODED = {
    "picks": {number: name for name, number in PICKS.items()},
    "edits": {number: name for name, number in EDITS.items()},
}

#: The order they are worth showing in, which is not alphabetical.
CODED_ORDER = {
    "picks": ("picked", "unflagged", "rejected"),
    "edits": ("edited", "untouched"),
    "mask_kinds": MASK_KINDS,
    "edit_aspects": EDIT_ASPECTS,
}


class Facet(NamedTuple):
    """One field that can be offered as a list of its own values."""

    name: str
    #: The field of :class:`~.query.Filter` a choice from this list fills in.
    fills: str
    #: What to group by. Empty when the values are not a column but are worked
    #: out from one -- the parts of a path, the words in a file name.
    expression: str = ""
    #: A table to join beyond the three every query has. Keywords and marks
    #: live one row per photograph *and* value, so they cannot be columns.
    join: str = ""
    #: The column the derived values are worked out from.
    derive_from: str = ""
    #: ``segments`` for a path, ``words`` for a file name.
    derive: str = ""
    #: Sort by the value rather than by how common it is. Right for a year, a
    #: star count, a band -- wrong for a camera, where the common one belongs
    #: at the top.
    ordered: bool = False
    #: Whether "no value at all" is one of the answers. It is for a colour
    #: label and for a star rating, where "none" is a perfectly good thing to
    #: search for; it is not for a camera, where it only means "not recorded".
    keeps_empty: bool = False


#: The other criteria that describe the *same* field as a list, and so have to
#: be left out while that list is counted -- exactly like the list's own
#: selection.
#:
#: The star list ignored the stars ticked in it but not the "at least N stars"
#: box beside it, so with that box on five it offered one checkbox: 5. Every
#: other value had been counted away by a criterion about the very thing the
#: list is for. A camera typed into its box is the same case, and so are the
#: ISO and focal-length ranges typed as numbers beside their band lists.
SAME_FIELD = {
    "ratings": ("min_rating",),
    "iso_bands": ("min_iso", "max_iso"),
    "focal_bands": ("min_focal_length", "max_focal_length"),
    "cameras": ("camera",),
    "lenses": ("lens",),
    "catalogs": ("catalog",),
    "extensions": ("extension",),
}

FACETS = {
    facet.name: facet
    for facet in (
        Facet(
            "keyword", "any_keywords", "k.keyword", join="join photo_keywords k on k.photo = p.id"
        ),
        Facet("mark", "marks", "m.label", join="join marks m on m.photo = p.id"),
        Facet("camera", "cameras", "p.camera"),
        Facet("lens", "lenses", "p.lens"),
        Facet("catalog", "catalogs", "c.name"),
        Facet("volume", "volumes", "v.label"),
        Facet("extension", "extensions", "lower(p.extension)"),
        Facet("format", "formats", "p.file_format"),
        Facet("folder", "folders", "p.folder"),
        Facet("folder_part", "folder_parts", derive_from="p.folder", derive="segments"),
        Facet("name_part", "name_parts", derive_from="p.base_name", derive="words"),
        Facet("year", "years", "substr(coalesce(p.capture_time, ''), 1, 4)", ordered=True),
        Facet("month", "months", "substr(coalesce(p.capture_time, ''), 1, 7)", ordered=True),
        Facet("rating", "ratings", "coalesce(p.rating, 0)", ordered=True, keeps_empty=True),
        Facet("color", "colors", "coalesce(p.color_label, '')", ordered=True, keeps_empty=True),
        Facet(
            "keyword_path",
            "keyword_paths",
            "k.path",
            join="join photo_keywords k on k.photo = p.id",
            derive="paths",
            ordered=True,
        ),
        Facet("pick", "picks", "p.pick", ordered=True),
        Facet("edited", "edits", "p.edited", ordered=True),
        # What was done to it (r41.0.0). Each photograph holds a *set*, so
        # these are counted member by member: a photograph with a sky and a
        # brush mask counts once under each.
        Facet("mask", "mask_kinds", derive_from="p.mask_kinds", derive="set", ordered=True),
        Facet("edit", "edit_aspects", derive_from="p.edit_aspects", derive="set", ordered=True),
        Facet("iso", "iso_bands", derive_from="p.iso", ordered=True),
        Facet("focal_length", "focal_bands", derive_from="p.focal_length", ordered=True),
        Facet("aperture", "aperture_bands", derive_from="p.aperture", ordered=True),
    )
}

#: The order they are offered in: the ones read off the photograph first, then
#: where it is kept, then when it was taken, then what was decided about it.
FIELDS = tuple(FACETS)


class UnknownField(KeyError):
    """No such field can be offered as a list."""


def facet(field: str) -> Facet:
    try:
        return FACETS[field]
    except KeyError:
        raise UnknownField(
            "no such field: {f!r}; try one of {k}".format(f=field, k=", ".join(FIELDS))
        ) from None


# -- reading the index ------------------------------------------------------

_FROM = (
    " from photos p join catalogs c on c.id = p.catalog join volumes  v on v.identity = c.volume"
)


def _tally(index: Index, expression: str, join: str, criteria: Filter) -> List[Tuple]:
    """``expression`` and how many photographs it holds for, under *criteria*."""
    clause, params = conditions(criteria)
    sql = "select {e}, count(*)".format(e=expression) + _FROM
    if join:
        sql += " " + join
    sql += clause + " group by 1"
    return [(row[0], int(row[1])) for row in index.db.execute(sql, params)]


def _segments(paths: Iterable[Tuple]) -> dict:
    """Every name between two separators, counted once per photograph.

    A path repeats its parent in every child, so ``2024`` is counted for all
    the day folders below it -- which is the number wanted: how many
    photographs are somewhere below a folder of that name.
    """
    totals: dict = {}
    for path, number in paths:
        seen = set()
        for part in str(path or "").split("/"):
            if part and part not in seen:
                seen.add(part)
                totals[part] = totals.get(part, 0) + number
    return totals


def _words(names: Iterable[Tuple]) -> dict:
    """The runs of letters in a file name, counted once per photograph.

    Grouped without regard to case, and shown in the spelling that is most
    common: ``DSC`` and ``dsc`` are one way of naming files, not two.
    """
    totals: dict = {}
    spellings: dict = {}
    for name, number in names:
        for word in {match.group(0) for match in _WORDS.finditer(str(name or ""))}:
            key = word.lower()
            totals[key] = totals.get(key, 0) + number
            spellings.setdefault(key, {})
            spellings[key][word] = spellings[key].get(word, 0) + number
    return {
        key: (max(spellings[key].items(), key=lambda pair: pair[1])[0], total)
        for key, total in totals.items()
    }


def _pairs(index: Index, expression: str, join: str, criteria: Filter) -> List[Tuple]:
    """One row per photograph and value, where a count per value is not enough."""
    clause, params = conditions(criteria)
    sql = "select p.id, {e}".format(e=expression) + _FROM
    if join:
        sql += " " + join
    sql += clause
    return [(row[0], row[1]) for row in index.db.execute(sql, params)]


def _prefixes(rows: Iterable[Tuple]) -> dict:
    """Every keyword path and every path above it, with how many photographs.

    A parent counts every photograph filed anywhere below it, which is what
    choosing it in a search will find. Counted over photographs rather than
    summed over children on purpose: a photograph carrying both
    ``Nature|Animals|Bird`` and ``Nature|Plants|Oak`` is *one* photograph under
    ``Nature``, and adding the two children up would say two.
    """
    seen: dict = {}
    for photo, path in rows:
        parts = [part for part in str(path or "").split(KEYWORD_SEPARATOR) if part]
        for depth in range(1, len(parts) + 1):
            seen.setdefault(KEYWORD_SEPARATOR.join(parts[:depth]), set()).add(photo)
    return {prefix: len(photos) for prefix, photos in seen.items()}


def _nested(index: Index) -> bool:
    """Whether any keyword in the index sits below another one.

    Asked because a flat hierarchy -- which is what most libraries have, the
    one this was built against included -- can be counted far more cheaply,
    and both ways give the same numbers when there is nothing nested.
    """
    row = index.db.execute(
        "select 1 from photo_keywords where path like ? escape '\\' limit 1",
        ("%{s}%".format(s=KEYWORD_SEPARATOR),),
    ).fetchone()
    return row is not None


def _bands(rows: Iterable[Tuple], bands: Sequence[Band]) -> List[Value]:
    totals = {band.value: 0 for band in bands}
    for raw, number in rows:
        if raw is None:
            continue
        try:
            measurement = float(raw)
        except (TypeError, ValueError):  # pragma: no cover - a corrupt column
            continue
        for band in bands:
            if measurement >= band.low and (band.high is None or measurement < band.high):
                totals[band.value] += number
                break
    return [Value(band.value, band.label, totals[band.value]) for band in bands]


# -- the answer -------------------------------------------------------------


def selection(criteria: Filter, field: str) -> tuple:
    """What is currently chosen in *field*, as strings."""
    return tuple(str(value) for value in getattr(criteria, facet(field).fills))


def choose(criteria: Filter, field: str, chosen: Iterable) -> Filter:
    """*criteria* with *field* set to exactly *chosen*."""
    fills = facet(field).fills
    values: tuple
    if fills == "ratings":
        values = tuple(int(value) for value in chosen)
    else:
        values = tuple(str(value) for value in chosen)
    return criteria._replace(**{fills: values})


def values(
    index: Index,
    field: str,
    criteria: Optional[Filter] = None,
    like: str = "",
    limit: int = 0,
) -> List[Value]:
    """Every value *field* holds under *criteria*, with how many photographs.

    The field's own selection is ignored while counting -- see the module
    docstring -- but whatever is selected is always in the answer, even where
    the rest of the criteria have left it at nothing. A value that vanished
    from the list the moment it was ticked could not be unticked.
    """
    wanted = facet(field)
    criteria = criteria or Filter()
    chosen = selection(criteria, field)
    # Its own selection out -- and every other criterion about the same field
    # -- and no limit: a limit belongs to a result list, not to the counting
    # behind it.
    without = choose(criteria, field, ())._replace(limit=0)
    defaults = Filter()
    without = without._replace(
        **{name: getattr(defaults, name) for name in SAME_FIELD.get(wanted.fills, ())}
    )

    if wanted.name in ("iso", "focal_length", "aperture"):
        found = _bands(
            _tally(index, wanted.derive_from, wanted.join, without),
            BANDS[wanted.fills],
        )
    elif wanted.derive == "paths":
        if _nested(index):
            counted = _prefixes(_pairs(index, wanted.expression, wanted.join, without))
        else:
            # Nothing is nested, so every path is its own only prefix and the
            # grouped count already *is* the answer. Worth the branch: on a
            # real library of 245,887 keyword assignments this is 20 ms where
            # pulling every pair into Python to reach the same numbers is 390.
            counted = {
                str(path): number
                for path, number in _tally(index, wanted.expression, wanted.join, without)
                if path
            }
        found = [Value(path, path, number) for path, number in counted.items()]
    elif wanted.derive == "segments":
        found = [
            Value(part, part, number)
            for part, number in _segments(_tally(index, wanted.derive_from, "", without)).items()
        ]
    elif wanted.derive == "set":
        counted = {}
        for stored, number in _tally(index, wanted.derive_from, "", without):
            # Null is "not known": a library read before r41.0.0.
            if stored is None:
                continue
            names = members(stored)
            if not names and wanted.fills == "mask_kinds":
                names = ["none"]
            for name in names:
                counted[name] = counted.get(name, 0) + number
        found = [Value(name, name, number) for name, number in counted.items()]
    elif wanted.derive == "words":
        found = [
            Value(spelling, spelling, number)
            for spelling, number in _words(_tally(index, wanted.derive_from, "", without)).values()
        ]
    elif wanted.fills in CODED:
        meanings = CODED[wanted.fills]
        counted: dict = {}
        for raw, number in _tally(index, wanted.expression, wanted.join, without):
            # Null is "not known" -- a catalog read before this revision --
            # and belongs in no answer here. ``Index.read_before`` is what
            # tells somebody that, rather than a value they cannot search for.
            if raw is None:
                continue
            name = meanings.get(int(raw))
            if name:
                counted[name] = counted.get(name, 0) + number
        found = [Value(name, name, counted[name]) for name in counted]
    else:
        found = [
            Value(str(raw if raw is not None else ""), str(raw if raw is not None else ""), number)
            for raw, number in _tally(index, wanted.expression, wanted.join, without)
        ]

    if not wanted.keeps_empty:
        found = [value for value in found if value.value]
    else:
        found = [value._replace(label="" if not value.value else value.label) for value in found]
    # A band table is fixed, so it answers for every step whether or not the
    # library has one. Steps nothing falls into are dropped for the same reason
    # every other list holds only what is there: a value offered for choosing
    # has to lead somewhere.
    found = [value for value in found if value.count]

    present = {value.value for value in found}
    found += [Value(value, value, 0) for value in chosen if value not in present]

    if like:
        needle = like.strip().lower()
        found = [
            value
            for value in found
            if needle in value.value.lower() or needle in value.label.lower()
        ]

    if wanted.ordered:
        found.sort(key=_ordering(wanted))
    else:
        found.sort(key=lambda value: (-value.count, value.label.lower()))
    return found[:limit] if limit else found


def _ordering(wanted: Facet):
    """Sort a ranged field by its bands, a coded one by meaning, else by value."""
    if wanted.fills in BANDS:
        order = {band.value: position for position, band in enumerate(BANDS[wanted.fills])}
        return lambda value: order.get(value.value, len(order))
    if wanted.fills in CODED_ORDER:
        order = {name: position for position, name in enumerate(CODED_ORDER[wanted.fills])}
        return lambda value: order.get(value.value, len(order))
    return lambda value: (value.value == "", value.value)
