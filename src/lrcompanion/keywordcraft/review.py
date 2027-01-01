"""The keywords a library has already, each with a colour and a reason (O-53).

Only reads. Red is very probably a mistake, yellow deserves a look, green is
everything else. **Green does not mean right**: what is compared here is how
words are written and how often they are used. Whether ``Beach`` fits the
pictures it hangs on is for somebody who can see them.

The comparison is the one of :mod:`.hints`, with one difference. There a
keyword of the library counts as decided; here those keywords are what is being
looked at, so the spelling used far more often is taken for the right one --
and where neither clearly is, nobody is called wrong.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

import csv
import re
from pathlib import Path
from typing import Collection, Dict, List, Mapping, NamedTuple, Optional, Sequence, Set, Tuple

from ..catalog.db import open_catalog
from .hints import alike, is_long, parts_of, stem, words_in
from .words import key_of

RED, YELLOW, GREEN = "red", "yellow", "green"
LEVELS = (RED, YELLOW, GREEN)

#: Why a keyword is pointed out, the gravest first.
TWICE, SPELLING, FORM, ELSEWHERE, PARTS, LONG, UNUSED, ONCE = (
    "twice",
    "spelling",
    "form",
    "elsewhere",
    "parts",
    "long",
    "unused",
    "once",
)

#: How many times as often the other spelling has to be used before this one is
#: called a mistake rather than merely similar.
CLEARLY = 3

#: What stands between two levels of the keyword list in a path.
BELOW = " > "

_DATE = re.compile(r"[\d\s.:/_-]+")


class Keyword(NamedTuple):
    """One keyword as the library has it."""

    id: int
    name: str
    above: Tuple[str, ...]  # the names it hangs below, outermost first
    photos: int
    children: int
    person: bool = False

    @property
    def path(self) -> str:
        return BELOW.join((*self.above, self.name))


class Reason(NamedTuple):
    why: str
    other: str = ""  # the keyword it is compared with, or what it consists of
    photos: int = 0  # how many carry that one


class Verdict(NamedTuple):
    keyword: Keyword
    judged: str  # the level the comparison arrived at
    reasons: Tuple[Reason, ...]
    #: What it might better be called; commas separate several. Often empty.
    proposal: str = ""
    confirmed: bool = False  # somebody said it is right

    @property
    def level(self) -> str:
        return GREEN if self.confirmed else self.judged


def read_keywords(catalog: str | Path) -> List[Keyword]:
    """Every keyword, with its place in the list and its photographs."""
    with open_catalog(catalog) as conn:
        columns = {row[1] for row in conn.query("pragma table_info(AgLibraryKeyword)")}
        if not {"id_local", "name", "parent"} <= columns:
            return []
        kind = "keywordType" if "keywordType" in columns else "null"
        rows = conn.query(
            "select id_local, name, parent, {k} as kind from AgLibraryKeyword".format(k=kind)
        )
        photos = {
            int(row[0]): int(row[1])
            for row in conn.query(
                "select tag, count(distinct image) from AgLibraryKeywordImage group by tag"
            )
        }
    by_id = {int(row["id_local"]): row for row in rows}
    children: Dict[int, int] = {}
    for row in rows:
        if row["parent"] is not None:
            children[int(row["parent"])] = children.get(int(row["parent"]), 0) + 1

    def above(row) -> Tuple[str, ...]:
        names: List[str] = []
        seen: Set[int] = set()
        while row["parent"] is not None and int(row["parent"]) in by_id:
            number = int(row["parent"])
            if number in seen:
                break  # a list that bites its own tail must not hang the page
            seen.add(number)
            row = by_id[number]
            if row["name"] is not None:
                names.insert(0, str(row["name"]))
        return tuple(names)

    found = [
        Keyword(
            number,
            str(row["name"]),
            above(row),
            photos.get(number, 0),
            children.get(number, 0),
            row["kind"] == "person",
        )
        for number, row in by_id.items()
        if row["name"] is not None  # the nameless one everything hangs below
    ]
    return sorted(found, key=lambda k: key_of(k.path))


def _spelling(
    keyword: Keyword,
    weight: Mapping[str, int],
    spelled: Mapping[str, str],
    by_letter: Mapping[str, Sequence[str]],
) -> Tuple[Optional[Reason], str]:
    """Whether a word in it looks like another one that is used more."""
    proposal, found = keyword.name, None
    for word in words_in(keyword.name):
        own = weight[key_of(word)]
        key = key_of(word)
        # Words that begin differently are never alike, so only these compare.
        rivals = [w for w in by_letter[key[0]] if weight[w] >= own and alike(key, w)]
        if not rivals:
            continue
        other = max(rivals, key=lambda w: (weight[w], w))
        if found is None or weight[other] > found.photos:
            found = Reason(SPELLING, spelled[other], weight[other])
        if weight[other] >= CLEARLY * max(own, 1):
            alone = r"(?<!\w){w}(?!\w)".format(w=re.escape(word))
            proposal = re.sub(alone, lambda _m, new=spelled[other]: new, proposal)
    return found, proposal if proposal != keyword.name else ""


def review(keywords: Sequence[Keyword], confirmed: Collection[str] = ()) -> List[Verdict]:
    """A colour and the reasons for every keyword, the gravest first."""
    by_name: Dict[str, List[Keyword]] = {}
    by_form: Dict[str, List[Keyword]] = {}
    weight: Dict[str, int] = {}
    spelled: Dict[str, str] = {}
    for keyword in sorted(keywords, key=lambda k: -k.photos):
        by_name.setdefault(key_of(keyword.name).strip(), []).append(keyword)
        by_form.setdefault(_form(keyword.name), []).append(keyword)
        for word in words_in(keyword.name):
            weight[key_of(word)] = weight.get(key_of(word), 0) + keyword.photos
            spelled.setdefault(key_of(word), word)
    by_letter: Dict[str, List[str]] = {}
    for word in weight:
        by_letter.setdefault(word[0], []).append(word)
    names = {key_of(k.name): k.name for k in keywords}

    found = []
    for keyword in keywords:
        reasons: List[Reason] = []
        level, proposal = GREEN, ""
        for other in by_name[key_of(keyword.name).strip()]:
            if other.id == keyword.id:
                continue
            same_place = key_of(BELOW.join(other.above)) == key_of(BELOW.join(keyword.above))
            reasons.append(Reason(TWICE if same_place else ELSEWHERE, other.path, other.photos))
            level = RED if same_place or level == RED else YELLOW
        if not _DATE.fullmatch(keyword.name):
            spelling, better = _spelling(keyword, weight, spelled, by_letter)
            if spelling is not None:
                reasons.append(spelling)
                proposal = better
                level = RED if better or level == RED else YELLOW
            others = [
                k
                for k in by_form[_form(keyword.name)]
                if key_of(k.name).strip() != key_of(keyword.name).strip()
            ]
            if others:
                reasons.append(Reason(FORM, others[0].name, others[0].photos))
            parts, whole = parts_of(keyword.name, names)
            if "," in keyword.name or whole:
                reasons.append(Reason(PARTS, parts))
                proposal = proposal or parts
            elif is_long(keyword.name):
                reasons.append(Reason(LONG))
        if not keyword.photos and not keyword.children:
            reasons.append(Reason(UNUSED))
        elif keyword.photos == 1:
            reasons.append(Reason(ONCE))
        if reasons and level == GREEN:
            level = YELLOW
        found.append(Verdict(keyword, level, tuple(reasons), proposal))
    return settle(found, confirmed)


def settle(verdicts: Sequence[Verdict], confirmed: Collection[str]) -> List[Verdict]:
    """The same, with these keywords (by path) called right by a person."""
    paths = {key_of(path) for path in confirmed}
    return sorted(
        (v._replace(confirmed=key_of(v.keyword.path) in paths) for v in verdicts),
        key=lambda v: (LEVELS.index(v.level), -v.keyword.photos, key_of(v.keyword.path)),
    )


def _form(name: str) -> str:
    """The same for ``Portrait`` and ``Portraits``; short words stay as they are."""
    words = [key_of(w) for w in words_in(name)]
    return " ".join(stem(w) if len(w) > 4 else w for w in words) or key_of(name)


def count_levels(verdicts: Sequence[Verdict]) -> Dict[str, int]:
    counts = dict.fromkeys(LEVELS, 0)
    for verdict in verdicts:
        counts[verdict.level] += 1
    return counts


#: What a level is called, for a list on paper as much as on the screen.
LEVEL_TEXT = {
    RED: ("mistake?", "Fehler?"),
    YELLOW: ("please look", "bitte ansehen"),
    GREEN: ("nothing found", "unauffällig"),
}

WHY_TEXT = {
    TWICE: ("there twice: {o} ({n} photos)", "doppelt vorhanden: {o} ({n} Fotos)"),
    SPELLING: ("spelled nearly like {o} ({n} photos)", "fast geschrieben wie {o} ({n} Fotos)"),
    FORM: ("another form of {o} ({n} photos)", "andere Form von {o} ({n} Fotos)"),
    ELSEWHERE: ("also as {o} ({n} photos)", "gibt es auch als {o} ({n} Fotos)"),
    PARTS: ("several names in one", "mehrere Namen in einem"),
    LONG: ("very long", "sehr lang"),
    UNUSED: ("on no photo", "an keinem Foto"),
    ONCE: ("on one photo only", "nur an einem Foto"),
}


def explain(verdict: Verdict, language: str = "en") -> str:
    """The reasons as one line; for green, why it is."""
    german = language == "de"
    told = "; ".join(
        WHY_TEXT[reason.why][german].format(o=reason.other, n=reason.photos)
        for reason in verdict.reasons
    )
    if not verdict.confirmed:
        return told
    return ("bestätigt" if german else "confirmed") + (" ({t})".format(t=told) if told else "")


def write_csv(path: str | Path, verdicts: Sequence[Verdict], language: str = "en") -> None:
    """The list as a file a spreadsheet opens, umlauts and all."""
    german = language == "de"
    heads = (
        ("Keyword", "Below", "Photos", "Assessment", "Why", "Proposal"),
        ("Stichwort", "Unter", "Fotos", "Bewertung", "Warum", "Vorschlag"),
    )[german]
    with Path(path).open("w", encoding="utf-8-sig", newline="") as handle:
        # A German spreadsheet splits at semicolons, and only there.
        writer = csv.writer(handle, delimiter=";" if german else ",")
        writer.writerow(heads)
        for v in verdicts:
            row = (
                v.keyword.name,
                BELOW.join(v.keyword.above),
                v.keyword.photos,
                LEVEL_TEXT[v.level][german],
                explain(v, language),
                v.proposal,
            )
            # A cell that begins like a formula would be run as one.
            writer.writerow(
                "'" + c if isinstance(c, str) and c[:1] in ("=", "+", "-", "@") else c for c in row
            )


__all__ = [
    "GREEN",
    "LEVELS",
    "LEVEL_TEXT",
    "RED",
    "YELLOW",
    "Keyword",
    "Reason",
    "Verdict",
    "count_levels",
    "explain",
    "read_keywords",
    "review",
    "settle",
    "write_csv",
]
