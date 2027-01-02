"""Keywords worth a second look before they go into a library.

A folder name is typed once, in a hurry, and nobody reads it again; a keyword
is what somebody searches by for years. So each text is compared with what the
library itself says: the keywords it has and the other folder names.

**A dictionary comes second.** Names are what folders are made of, and a
dictionary wants to turn towns and people into other words. So it is heard only
where the library says nothing, and where the library would propose a word the
dictionary does not know for one that it does: a slip somebody made often is
still a slip. See :mod:`.spelling`.

Nothing here changes anything. A hint is a proposal with its reason, and
somebody says yes, no, or types something better.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

import re
from difflib import SequenceMatcher
from typing import Dict, List, Mapping, NamedTuple, Optional, Tuple

from .spelling import SILENT, Spelling
from .words import key_of, stem, words_in

#: Why a keyword is pointed out.
SIMILAR, PARTS, LONG = "similar", "parts", "long"
#: The dictionary has a word like it; or the library has one, which the
#: dictionary does not know while it does know this one.
DICTIONARY, DISPUTED = "dictionary", "disputed"

#: How alike two words have to be to count as one misspelled. Below this,
#: ``Landau`` and ``Lindau`` would meet; above it, ``Stokholm`` and
#: ``Stockholm`` would not.
ALIKE = 0.84

#: Shorter words are all alike: ``Rom`` and ``Ulm``, ``Jena`` and ``Gera``.
SHORTEST = 5

#: From here on a keyword is a sentence.
LONG_WORDS, LONG_LETTERS = 5, 40

#: What may stand between two names without meaning anything by itself.
FILLERS = frozenset(
    "a am an and at auf aus bei beim bis by das dem den der des die for from im in ins mit "
    "nach of on the to und uns unter vom von vor with zu zum zur".split()
)


class Hint(NamedTuple):
    """One keyword, what it might better be called, and why."""

    text: str
    why: str
    #: Commas separate several keywords. Empty where only a person can say.
    proposal: str
    #: How many photographs the better spelling has already, where that is why.
    photos: int = 0
    #: The words in it that are in question, for somebody to call them right.
    words: Tuple[str, ...] = ()
    #: The library's own spelling, where that is the doubtful one.
    other: str = ""


class _Better(NamedTuple):
    word: str
    photos: int
    why: str


def alike(first: str, second: str) -> bool:
    if first == second or min(len(first), len(second)) < SHORTEST:
        return False
    if any(c.isdigit() for c in first + second) or first[0] != second[0]:
        return False
    if stem(first) == stem(second):
        return False  # "Botanischer" and "Botanischen": grammar, not a slip
    # Cheap bounds first: a large keyword list makes this comparison very often.
    matcher = SequenceMatcher(None, first, second)
    if matcher.real_quick_ratio() < ALIKE or matcher.quick_ratio() < ALIKE:
        return False
    return matcher.ratio() >= ALIKE


class _Vocabulary:
    """Every word the library uses, with the photographs behind it."""

    def __init__(self, existing: Mapping[str, int], texts: Mapping[str, int], spelling: Spelling):
        self.spelling = spelling
        self.weight: Dict[str, int] = {}
        self.spelled: Dict[str, str] = {}
        #: Words that stand in a keyword of the library: somebody chose them.
        self.chosen = {key_of(w) for text in existing for w in words_in(text)}
        for source in (existing, texts):
            for text, photos in source.items():
                for word in words_in(text):
                    key = key_of(word)
                    self.weight[key] = self.weight.get(key, 0) + photos
                    self.spelled.setdefault(key, word)

    def better(self, word: str) -> Optional[_Better]:
        """A word that is used more and looks like this one misspelled.

        Failing that, what the dictionary offers.
        """
        key, spelling = key_of(word), self.spelling
        if key in spelling.right:
            return None
        guess, disputed = spelling.guess(key), None
        if key not in self.chosen:
            rivals = [
                other
                for other in self.weight
                if alike(key, other)
                and (other in self.chosen or self.weight[other] > self.weight[key])
            ]
            # Of two words the dictionary has never heard of, usage decides.
            open_ = spelling.doubted(key) and not guess
            kept = [w for w in rivals if open_ or not spelling.doubted(w)]
            if rivals:
                best = max(kept or rivals, key=lambda w: (w in self.chosen, self.weight[w], w))
                found = _Better(self.spelled[best], self.weight[best], SIMILAR)
                if kept:
                    return found
                disputed = found._replace(why=DISPUTED)
        return _Better(guess, 0, DICTIONARY) if guess else disputed


def replaced(text: str, word: str, better: str) -> str:
    """*text* with *word* written otherwise, and nothing that merely contains it."""
    alone = r"(?<!\w){w}(?!\w)".format(w=re.escape(word))
    return re.sub(alone, lambda _match: better, text)


def _respell(text: str, words: _Vocabulary) -> Tuple[str, List[Tuple[str, _Better]]]:
    """*text* with each doubtful word replaced, and why."""
    found = []
    for word in words_in(text):
        better = words.better(word)
        if better is not None:
            found.append((word, better))
            if better.why != DISPUTED:
                text = replaced(text, word, better.word)
    return text, found


def parts_of(text: str, names: Mapping[str, str]) -> Tuple[str, bool]:
    """The names found in *text*, and whether only fillers lie between them."""
    tokens, found, at, whole = words_in(text), [], 0, True
    while at < len(tokens):
        for size in range(len(tokens) - at, 0, -1):
            piece = key_of(" ".join(tokens[at : at + size]))
            if piece in names and size < len(tokens):
                found.append(names[piece])
                at += size
                break
        else:
            whole = whole and key_of(tokens[at]) in FILLERS
            at += 1
    unique = list(dict.fromkeys(found))
    return (", ".join(unique), whole) if len(unique) > 1 else ("", False)


def is_long(text: str) -> bool:
    return len(words_in(text)) >= LONG_WORDS or len(text) > LONG_LETTERS


def library_names(library: str, existing: Mapping[str, int]) -> List[str]:
    """Keywords that could stand for a library, its file name first.

    ``Fujifilm`` for ``Fujifilm X100VI``: what the library has already and what
    shares a word with its name, the most used one first.
    """
    own = {key_of(word) for word in words_in(library) if len(word) > 2 and not word.isdigit()}
    fitting = [
        (photos, text)
        for text, photos in existing.items()
        if key_of(text) != key_of(library) and own & {key_of(word) for word in words_in(text)}
    ]
    return [library] + [text for _photos, text in sorted(fitting, key=lambda f: (-f[0], f[1]))[:5]]


def hints_for(
    texts: Mapping[str, int], existing: Mapping[str, int], spelling: Spelling = SILENT
) -> List[Hint]:
    """What to look at among *texts*, given the keywords the library has.

    Both map a keyword to its number of photographs. A text that is a keyword
    of the library already is never questioned here: a folder read otherwise
    would only make a second keyword beside it. Its spelling is a matter for
    :mod:`.review`.
    """
    have = {key_of(text) for text in existing}
    fresh = {text: n for text, n in texts.items() if key_of(text) not in have}
    words = _Vocabulary(existing, fresh, spelling)
    # A name is a keyword that exists, or a short one these folders yield.
    names = {key_of(t): t for t in fresh if len(words_in(t)) <= 2}
    names.update({key_of(t): t for t in existing})
    found = []
    for text in fresh:
        spelled, respelled = _respell(text, words)
        asked = tuple(word for word, _better in respelled)
        by_why = {better.why: better for _word, better in respelled}
        weight = max((better.photos for _word, better in respelled), default=0)
        parts, whole = parts_of(spelled, names)
        if whole:
            found.append(Hint(text, PARTS, parts, words=asked))
        elif spelled != text:
            why = SIMILAR if SIMILAR in by_why else DICTIONARY
            found.append(Hint(text, why, spelled, weight, asked))
        elif is_long(text):
            found.append(Hint(text, LONG, parts))
        elif DISPUTED in by_why:
            # Proposing the text itself: an empty proposal would mean no keyword.
            found.append(Hint(text, DISPUTED, text, weight, asked, by_why[DISPUTED].word))
    return found


__all__ = [
    "DICTIONARY",
    "DISPUTED",
    "LONG",
    "PARTS",
    "SIMILAR",
    "Hint",
    "hints_for",
    "library_names",
]
