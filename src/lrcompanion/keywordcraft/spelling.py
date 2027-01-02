"""What a dictionary says about the words of a library.

The comparison in :mod:`.hints` and :mod:`.review` needs something right to
compare with. A slip that stands alone goes unseen, and one that is used more
often than the right spelling becomes the model for it. The dictionary fills
that gap, and only that one.

**It is a witness, not a judge.** Towns and people are not in it: of 249 words
out of two real libraries it doubted 70, and about one in ten of those was a
slip. So a word is called into question only where the dictionary offers one
that is written nearly the same and begins with the same letter; the rest is
merely *unknown*, and is said to somebody who asks. Whoever knows better says
so once: see ``Names.right``.

The one asked is the spell checker of macOS, through ``osascript``, which
needs no further package and no network. Elsewhere, or when it does not
answer, there is no dictionary and everything works as it did without one.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

import json
import subprocess
import sys
import unicodedata
from difflib import SequenceMatcher
from typing import Collection, Dict, FrozenSet, Iterable, List, Mapping, NamedTuple, Sequence

from ..logging_setup import get_logger
from .words import key_of, stem, words_in

log = get_logger("keywordcraft.spelling")

#: A word is known when any of these knows it.
LANGUAGES = ("de", "en")

#: Shorter words are not asked about, and below the second no proposal is made:
#: they resemble far too many others, and short ones are mostly names.
SHORTEST, SHORTEST_GUESSED = 5, 6

#: How alike the dictionary's word has to be. ``Madrit`` and ``Madrid`` are at
#: 0.833.
NEAR = 0.83

#: A dictionary that hangs must not keep a library from opening.
SECONDS = 30

_SCRIPT = """
ObjC.import('AppKit');
const CHECK = 'checkSpellingOfStringStartingAtLanguageWrapInSpellDocumentWithTagWordCount';
function run() {
  const input = $.NSFileHandle.fileHandleWithStandardInput.readDataToEndOfFile;
  const asked = JSON.parse($.NSString.alloc.initWithDataEncoding(input, 4).js);
  const checker = $.NSSpellChecker.sharedSpellChecker;
  const there = ObjC.deepUnwrap(checker.availableLanguages);
  const languages = asked.languages.filter(l => there.includes(l));
  const found = {};
  if (!languages.length) return JSON.stringify(found);
  for (const word of asked.words) {
    const text = $(word);
    const wrong = l => checker[CHECK](text, 0, l, false, 0, null).length > 0;
    if (!languages.every(wrong)) continue;
    found[word] = [];
    for (const l of languages) {
      const guesses = checker.guessesForWordRangeInStringLanguageInSpellDocumentWithTag(
        $.NSMakeRange(0, text.length), text, l, 0);
      if (!guesses.isNil()) found[word].push(...ObjC.deepUnwrap(guesses));
    }
  }
  return JSON.stringify(found);
}
"""


class Spelling(NamedTuple):
    """The words in doubt, and what somebody has said about them."""

    #: Doubted word, by key, to the better one; empty where there is none.
    doubts: Mapping[str, str] = {}
    #: Keys of the words a person called right. Nothing questions those.
    right: FrozenSet[str] = frozenset()

    def doubted(self, word: str) -> bool:
        key = key_of(word)
        return key in self.doubts and key not in self.right

    def guess(self, word: str) -> str:
        """The word it may have been meant to be, or nothing."""
        return self.doubts[key_of(word)] if self.doubted(word) else ""

    def unknown_in(self, text: str) -> List[str]:
        """The words nobody knows, and for which there is no proposal either."""
        return [w for w in words_in(text) if self.doubted(w) and not self.guess(w)]

    def knowing(self, right: Iterable[str]) -> Spelling:
        return self._replace(right=frozenset(key_of(word) for word in right))


#: No dictionary at all.
SILENT = Spelling()


def _nearest(word: str, guesses: Sequence[str]) -> str:
    """The guess that could be *word* misspelled; the dictionary has many."""
    key, best, share = key_of(word), "", NEAR
    if len(key) < SHORTEST_GUESSED:
        return ""
    for guess in guesses:
        other = key_of(guess)
        if words_in(guess) != [guess] or other[0] != key[0]:
            continue
        if stem(other) == stem(key):
            continue  # another ending, not another word
        ratio = SequenceMatcher(None, key, other).ratio()
        if ratio > share:
            best, share = unicodedata.normalize("NFC", guess), ratio
    return best


def ask_macos(words: Sequence[str]) -> Dict[str, List[str]]:
    """Every word macOS does not know, and what it offers instead."""
    if sys.platform != "darwin":
        return {}
    try:
        done = subprocess.run(
            ["/usr/bin/osascript", "-l", "JavaScript", "-e", _SCRIPT],
            input=json.dumps({"languages": LANGUAGES, "words": list(words)}).encode("utf-8"),
            capture_output=True,
            timeout=SECONDS,
            check=True,
        )
        return json.loads(done.stdout.decode("utf-8"))
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        log.warning("No dictionary: %s", error)
        return {}


def look_up(texts: Iterable[str], right: Collection[str] = ()) -> Spelling:
    """Ask the dictionary once about every word in *texts*."""
    words: Dict[str, str] = {}
    for text in texts:
        for word in words_in(unicodedata.normalize("NFC", text)):
            # Without figures, and without "Anna's": that is a name.
            if len(word) >= SHORTEST and word.isalpha():
                words.setdefault(key_of(word), word)
    found = ask_macos(list(words.values())) if words else {}
    doubts = {}
    for word, guesses in found.items():
        if any(key_of(guess) == key_of(word) for guess in guesses):
            continue  # only the capitals are in doubt, and those do not matter here
        doubts[key_of(word)] = _nearest(word, guesses)
    return Spelling(doubts).knowing(right)


__all__ = ["SILENT", "Spelling", "look_up"]
