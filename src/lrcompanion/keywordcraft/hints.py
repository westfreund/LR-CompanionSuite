"""Keywords worth a second look before they go into a library.

A folder name is typed once, in a hurry, and nobody reads it again; a keyword
is what somebody searches by for years. So each text is compared with what the
library itself says: the keywords it has and the other folder names.

**Not with a dictionary.** The one macOS brings was tried on the folder names of
nine real libraries. It knew two slips and wanted to turn towns and people into
other words about twenty times. Names are what folders are made of.

Nothing here changes anything. A hint is a proposal with its reason, and
somebody says yes, no, or types something better.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

import re
from difflib import SequenceMatcher
from typing import Dict, List, Mapping, NamedTuple, Optional, Tuple

from .words import key_of

#: Why a keyword is pointed out.
SIMILAR, PARTS, LONG = "similar", "parts", "long"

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


def words_in(text: str) -> List[str]:
    return re.findall(r"[^\W_]+(?:['’][^\W\d_]+)?", text)


def stem(word: str) -> str:
    return re.sub(r"(?:['’]s|e[mnrs]|[ens])$", "", word)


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

    def __init__(self, existing: Mapping[str, int], texts: Mapping[str, int]):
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

    def better(self, word: str) -> Optional[str]:
        """A word that is used more and looks like this one misspelled."""
        key = key_of(word)
        if key in self.chosen:
            return None
        rivals = [
            other
            for other in self.weight
            if alike(key, other) and (other in self.chosen or self.weight[other] > self.weight[key])
        ]
        if not rivals:
            return None
        return max(rivals, key=lambda w: (w in self.chosen, self.weight[w], w))


def _respell(text: str, words: _Vocabulary) -> Tuple[str, int]:
    """*text* with each doubtful word replaced, and the weight behind it."""
    weight = 0
    for word in words_in(text):
        better = words.better(word)
        if better is not None:
            text = re.sub(
                r"(?<!\w){w}(?!\w)".format(w=re.escape(word)), words.spelled[better], text
            )
            weight = max(weight, words.weight[better])
    return text, weight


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


def hints_for(texts: Mapping[str, int], existing: Mapping[str, int]) -> List[Hint]:
    """What to look at among *texts*, given the keywords the library has.

    Both map a keyword to its number of photographs. A text that is a keyword
    of the library already is never questioned: somebody decided on it.
    """
    have = {key_of(text) for text in existing}
    fresh = {text: n for text, n in texts.items() if key_of(text) not in have}
    words = _Vocabulary(existing, fresh)
    # A name is a keyword that exists, or a short one these folders yield.
    names = {key_of(t): t for t in fresh if len(words_in(t)) <= 2}
    names.update({key_of(t): t for t in existing})
    found = []
    for text in fresh:
        spelled, weight = _respell(text, words)
        parts, whole = parts_of(spelled, names)
        if whole:
            found.append(Hint(text, PARTS, parts))
        elif is_long(text) and not weight:
            found.append(Hint(text, LONG, parts))
        elif spelled != text:
            found.append(Hint(text, SIMILAR, spelled, weight))
    return found


__all__ = ["LONG", "PARTS", "SIMILAR", "Hint", "hints_for", "library_names"]
