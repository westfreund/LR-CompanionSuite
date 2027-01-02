"""What a path states, as keywords. No catalog and no interface in here.

``2026-11/2026-11-20 Bilderschule`` in the library ``Fujifilm`` states five
things: a text, a day, a year, a month and the library. This module is the
whole of that reading, kept free of SQLite so that every odd folder name
somebody meets can become a one-line test.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from datetime import date
from typing import FrozenSet, List, NamedTuple, Optional, Sequence, Tuple

from ..rules import MONTH_NAMES, MONTH_SHORT

#: The kinds of fact a path can state, in the order they are shown.
TEXT, DATE, YEAR, MONTH, LIBRARY = "text", "date", "year", "month", "library"
KINDS = (TEXT, DATE, YEAR, MONTH, LIBRARY)

#: How a day is written. One form for a whole run, whatever the folder uses:
#: the same day spelled two ways is two keywords, and a search finds half.
DATE_STYLES = {"iso": "%Y-%m-%d", "dots": "%Y.%m.%d", "german": "%d.%m.%Y"}

#: Folders that say how a photograph is *stored*, not what is on it. Compared
#: without upper and lower case. A name beginning with an underscore counts as
#: one of these too: that is how people push a working folder to the top.
STORAGE_FOLDERS = (
    "aufnahmen",
    "bilder",
    "dng",
    "export",
    "exporte",
    "exports",
    "fotos",
    "heic",
    "images",
    "jpeg",
    "jpg",
    "originale",
    "originals",
    "photos",
    "photoshop",
    "pictures",
    "png",
    "psd",
    "raw",
    "raws",
    "tif",
    "tiff",
    "video",
    "videos",
)


@dataclass(frozen=True)
class Options:
    """What should become a keyword, and how it is written."""

    kinds: FrozenSet[str] = frozenset(KINDS)
    #: The keyword for the library. Empty means none, whatever *kinds* says.
    library: str = ""
    #: ``A - B`` becomes two keywords rather than one.
    split: bool = True
    #: Whether the folders above count as well, not only the innermost one.
    parents: bool = True
    date_style: str = "iso"
    month_language: str = "de"
    #: Further folder names to treat like ``RAW``.
    storage: Tuple[str, ...] = ()
    #: ``(text, better)`` for texts somebody corrected. Commas in *better* make
    #: several keywords of it, and an empty one makes none.
    renames: Tuple[Tuple[str, str], ...] = ()


class Fact(NamedTuple):
    """One keyword a path states, and which part of it says so."""

    text: str
    kind: str


class Reading(NamedTuple):
    """Everything one path states."""

    facts: Tuple[Fact, ...]
    #: ``day``, ``range``, ``month``, ``year`` or nothing. Shown in the
    #: preview, because "no date found" is a thing to notice before a run.
    dated: str


def key_of(text: str) -> str:
    """What makes two keywords the same one: composed, and without case.

    Folder names typed on a Mac can reach the catalog decomposed, with the two
    dots of a ``ü`` as a character of their own. It looks identical and
    compares as different -- three folders of the first real collection this
    met are stored that way.
    """
    return unicodedata.normalize("NFC", str(text or "")).lower()


def words_in(text: str) -> List[str]:
    """The single words of a text, without what stands between them."""
    return re.findall(r"[^\W_]+(?:['’][^\W\d_]+)?", text)


def stem(word: str) -> str:
    """A word without its ending, so that grammar is not taken for a slip."""
    return re.sub(r"(?:['’]s|e[mnrs]|[ens])$", "", word)


class _When(NamedTuple):
    year: Optional[int]
    month: Optional[int]
    day: Optional[int]
    is_range: bool = False


_DAY = re.compile(r"(\d{4})([-._ ]?)(\d{2})\2(\d{2})(?!\d)")
_DAY_GERMAN = re.compile(r"(\d{1,2})\.(\d{1,2})\.(\d{4})(?!\d)")
_MONTH = re.compile(r"(\d{4})[-._](\d{2})(?![\d]|[-._]\d)")
_WEEK = re.compile(r"(\d{4})-?W\d{2}(?!\w)", re.IGNORECASE)
_YEAR = re.compile(r"((?:19|20)\d{2})(?!\w|[-._]\d|\s*[-–]\s*\d)")

#: ``2025-10-19...26``, ``2025-10-19-26``, ``2025-10-19 bis 2025-11-02``.
#: A hyphen only counts when it touches both dates: ``2026-09-07 - 12 Freunde``
#: is a day and a text, not twelve days.
_RANGE = re.compile(
    r"(?:\s*(?:\.{2,}|…|–|bis\b|to\b)\s*|-)"
    r"(?:(?:(?P<y>\d{4})[-._])?(?P<m>\d{2})[-._])?(?P<d>\d{2})(?!\d|\w)",
    re.IGNORECASE,
)


def _valid(year: int, month: int, day: int) -> bool:
    try:
        date(year, month, day)
    except ValueError:
        return False
    return 1800 <= year <= 2200


def _month_number(word: str) -> Optional[int]:
    wanted = key_of(word)
    for names in (MONTH_NAMES, MONTH_SHORT):
        for spelled in names.values():
            for number, name in enumerate(spelled, start=1):
                if key_of(name) == wanted:
                    return number
    return None


def _range_after(rest: str, start: date) -> Tuple[Optional[_When], str]:
    match = _RANGE.match(rest)
    if match is None:
        return None, rest
    year = int(match.group("y") or start.year)
    month = int(match.group("m") or start.month)
    day = int(match.group("d"))
    if not _valid(year, month, day) or date(year, month, day) <= start:
        return None, rest
    # Only what is true of every day in between is kept.
    same_year = year == start.year
    when = _When(
        start.year if same_year else None,
        start.month if same_year and month == start.month else None,
        None,
        True,
    )
    return when, rest[match.end() :]


def _leading_date(name: str) -> Tuple[Optional[_When], str]:
    """The date a folder name begins with, and what follows it."""
    for pattern, order in ((_DAY, (1, 3, 4)), (_DAY_GERMAN, (3, 2, 1))):
        match = pattern.match(name)
        if match is None:
            continue
        year, month, day = (int(match.group(n)) for n in order)
        if not _valid(year, month, day):
            continue
        rest = name[match.end() :]
        spanning, after = _range_after(rest, date(year, month, day))
        return (spanning, after) if spanning else (_When(year, month, day), rest)
    match = _MONTH.match(name)
    if match and 1 <= int(match.group(2)) <= 12:
        return _When(int(match.group(1)), int(match.group(2)), None), name[match.end() :]
    match = _WEEK.match(name)
    if match:
        # A week can span two months, so it says nothing about the month.
        return _When(int(match.group(1)), None, None), name[match.end() :]
    match = _YEAR.match(name)
    if match:
        return _When(int(match.group(1)), None, None), name[match.end() :]
    return None, name


def _month_folder(name: str, known: _When) -> Optional[_When]:
    """``11``, ``November``, ``11 November`` or ``November 2026`` -- or not."""
    match = re.fullmatch(r"(?:(\d{1,2})[-_. ]+)?([^\W\d_]+)\.?(?:[-_. ]+(\d{4}))?", name)
    if match:
        number = _month_number(match.group(2))
        if number is not None:
            year = int(match.group(3)) if match.group(3) else known.year
            return _When(year, number, None)
    if re.fullmatch(r"\d{1,2}", name):
        number = int(name)
        if known.year and known.month is None and 1 <= number <= 12:
            return _When(known.year, number, None)
        if known.year and known.month and known.day is None:
            if _valid(known.year, known.month, number):
                return _When(known.year, known.month, number)
    return None


def _is_storage(name: str, options: Options) -> bool:
    plain = key_of(name)
    return (
        name.startswith("_")
        or plain in STORAGE_FOLDERS
        or plain in {key_of(extra) for extra in options.storage}
    )


#: What Lightroom itself reads as the end of one keyword or as a level in the
#: hierarchy. A keyword holding one of these could not be typed in Lightroom.
_SEPARATORS = re.compile(r"[,;|<>]+")


def _texts(rest: str, options: Options) -> List[str]:
    """The keywords in what is left of a folder name once the date is gone."""
    pieces: List[str] = []
    for part in _SEPARATORS.split(rest):
        pieces.extend(re.split(r"\s+[-–—]\s+", part) if options.split else [part])
    found = []
    for piece in pieces:
        text = re.sub(r"\s+", " ", piece).strip(" \t-–—_.:/")
        # Something without a single letter -- "(2)", "3" -- is a counter.
        if any(character.isalpha() for character in text):
            found.append(text)
    return found


def _renamed(texts: Sequence[str], options: Options) -> List[str]:
    better = {key_of(text): wanted for text, wanted in options.renames}
    found: List[str] = []
    for text in texts:
        wanted = better.get(key_of(text))
        found.extend([text] if wanted is None else _texts(wanted, NO_SPLIT))
    return found


def _segments(root: str, path_from_root: str, options: Options) -> List[str]:
    """The folder names to read, outermost first.

    The root folder's own name is left out: it is the library's folder or a
    place on a drive, and the library has a keyword of its own. Unless it
    begins with a date -- a shooting added to Lightroom on its own is a root
    folder, and then its name is the only one there is.
    """
    names = [part for part in re.split(r"[\\/]+", path_from_root) if part]
    top = [part for part in re.split(r"[\\/]+", root) if part]
    if top:
        name = unicodedata.normalize("NFC", top[-1])
        when, _rest = _leading_date(name)
        if when is not None:
            names.insert(0, top[-1])
    names = [unicodedata.normalize("NFC", name).strip() for name in names]
    return names if options.parents else names[-1:]


def read_path(root: str, path_from_root: str, options: Options) -> Reading:
    """Everything the folder *path_from_root* below *root* states."""
    known = _When(None, None, None)
    texts: List[str] = []
    for name in _segments(root, path_from_root, options):
        if _is_storage(name, options):
            continue
        as_month = _month_folder(name, known)
        if as_month is not None:
            known = as_month
            continue
        when, rest = _leading_date(name)
        if when is not None:
            # The innermost date wins whole. Mixing the day of one folder with
            # the month of another would invent a date neither of them states.
            less_exact = when.month is None and not when.is_range
            if not (less_exact and when.year == known.year):
                known = when
        texts.extend(_texts(rest, options))

    facts: List[Fact] = [Fact(text, TEXT) for text in _renamed(texts, options)]
    if known.year and known.month and known.day:
        style = DATE_STYLES.get(options.date_style, DATE_STYLES["iso"])
        facts.append(Fact(date(known.year, known.month, known.day).strftime(style), DATE))
    if known.year:
        facts.append(Fact(str(known.year), YEAR))
    if known.month:
        months = MONTH_NAMES.get(options.month_language, MONTH_NAMES["en"])
        facts.append(Fact(months[known.month - 1], MONTH))
    facts.extend(Fact(text, LIBRARY) for text in _texts(options.library, NO_SPLIT))

    if known.is_range:
        dated = "range"
    elif known.day:
        dated = "day"
    elif known.month:
        dated = "month"
    else:
        dated = "year" if known.year else ""
    return Reading(_once(facts, options.kinds), dated)


#: The library's keyword is what somebody typed into a field; a hyphen in it
#: belongs there.
NO_SPLIT = Options(split=False)


def _once(facts: Sequence[Fact], kinds: FrozenSet[str]) -> Tuple[Fact, ...]:
    """Each keyword a single time, the first mention of it winning."""
    seen = set()
    kept = []
    for fact in facts:
        if fact.kind not in kinds or key_of(fact.text) in seen:
            continue
        seen.add(key_of(fact.text))
        kept.append(fact)
    return tuple(kept)


__all__ = [
    "DATE",
    "DATE_STYLES",
    "KINDS",
    "LIBRARY",
    "MONTH",
    "STORAGE_FOLDERS",
    "TEXT",
    "YEAR",
    "Fact",
    "Options",
    "Reading",
    "key_of",
    "read_path",
]
