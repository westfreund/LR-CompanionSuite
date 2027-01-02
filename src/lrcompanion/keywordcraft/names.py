"""The corrections somebody made, kept for the next run.

Without this, the same folder name would have to be put right every time --
and would go in wrong the one time nobody looked.

They lie **beside the library**, as ``<library>.lrkey.json``: whoever attaches
the drive to another computer has them there too, and can read and edit them.
Where that folder cannot be written to, they go into the suite's own
configuration instead, which is also where r51.0.0 kept them.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable, Mapping, NamedTuple, Optional, Tuple

from ..config import config_dir
from ..logging_setup import get_logger
from .words import key_of, words_in

log = get_logger("keywordcraft.names")

SUFFIX = ".lrkey.json"
FILE_NAME = "keywordcraft-names.json"


class Followed(NamedTuple):
    """A decision that was changed because a keyword in it was corrected.

    Kept so that taking the correction back can restore it: from the decision
    alone nobody can tell a word that was put in from one that stood there.
    """

    text: str
    was: str
    now: str
    pairs: Tuple[Tuple[str, str], ...]  # the corrections, old and new


class Names(NamedTuple):
    """What one library's names become."""

    #: The keyword for the library itself. Empty: its file name.
    library: str = ""
    #: Text of a folder name to what it should be; empty for no keyword.
    texts: Mapping[str, str] = {}
    #: Keywords of the library somebody looked at and called right, by path.
    confirmed: Tuple[str, ...] = ()
    #: Single words out of folder names somebody called right.
    words: Tuple[str, ...] = ()
    followed: Tuple[Followed, ...] = ()

    @property
    def right(self) -> Tuple[str, ...]:
        """Every word that is not to be questioned again."""
        return self.words + tuple(w for path in self.confirmed for w in words_in(path))

    @property
    def renames(self) -> Tuple[Tuple[str, str], ...]:
        return tuple(sorted(self.texts.items()))


def beside(catalog: str | Path) -> Path:
    """Where a library's corrections lie."""
    catalog = Path(catalog)
    return catalog.with_name(catalog.stem + SUFFIX)


def _fallback() -> Path:
    return config_dir() / FILE_NAME


def _read(path: Path) -> Optional[dict]:
    """The file's contents; nothing where there is no file, or no sense in it."""
    try:
        found = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as error:
        log.warning("Could not read %s: %s", path, error)
        return None
    return found if isinstance(found, dict) else None


def _write(path: Path, content: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(path.name + ".partial")
    partial.write_text(
        json.dumps(content, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    partial.replace(path)


def _followed(kept: object) -> Tuple[Followed, ...]:
    """Edited by hand, an entry may be anything: what makes no sense is left out."""
    found = []
    for entry in kept if isinstance(kept, list) else ():
        try:
            pairs = tuple((str(old), str(new)) for old, new in entry["pairs"])
            found.append(Followed(str(entry["text"]), str(entry["was"]), str(entry["now"]), pairs))
        except (KeyError, TypeError, ValueError):
            continue
    return tuple(found)


def _names(kept: object) -> Names:
    if not isinstance(kept, dict):
        return Names()
    texts = kept.get("texts")
    texts = texts if isinstance(texts, dict) else {}

    def listed(key: str) -> Tuple[str, ...]:
        value = kept.get(key)
        return tuple(str(entry) for entry in value) if isinstance(value, list) else ()

    return Names(
        str(kept.get("library") or ""),
        {str(k): str(v) for k, v in texts.items()},
        listed("confirmed"),
        listed("words"),
        _followed(kept.get("followed")),
    )


def load(catalog: str | Path) -> Names:
    catalog = Path(catalog)
    elsewhere = _read(_fallback()) or {}
    # Under its full path only while the library's own folder was closed to us,
    # so it is the newer one; under the bare name it is what r51.0.0 left.
    for kept in (elsewhere.get(str(catalog)), _read(beside(catalog)), elsewhere.get(catalog.stem)):
        if kept is not None:
            return _names(kept)
    return Names()


def follow(
    names: Names, catalog: str | Path, pairs: Iterable[Tuple[str, str]], texts: Iterable[str]
) -> Names:
    """*names*, after keywords of the library went from old to new.

    The folders still say the old word, and the next run would bring it back.
    So it is remembered like a correction somebody typed. What somebody did
    decide about a text stays, except for the corrected keyword in it: until
    r56.0.1 such a decision brought the old word back.
    """
    pairs = list(pairs)
    decided, library, followed = dict(names.texts), names.library, list(names.followed)
    known = {key_of(text) for text in decided}
    for text, was in names.texts.items():
        now, used = _with_corrections(was, pairs)
        if used:
            decided[text] = now
            followed.append(Followed(text, was, now, used))
    for old, new in pairs:
        for text in texts:
            if key_of(text) == key_of(old) and key_of(text) not in known and text != new:
                decided[text] = new
        if key_of(library or Path(catalog).stem) == key_of(old) and "," not in new:
            library = new
    return names._replace(library=library, texts=decided, followed=tuple(followed))


def _with_corrections(
    decision: str, pairs: Iterable[Tuple[str, str]]
) -> Tuple[str, Tuple[Tuple[str, str], ...]]:
    """A decision with the corrected keywords in it, and which those were."""
    better = {key_of(old): (old, new) for old, new in pairs}
    parts, used = [], []
    for part in decision.split(","):
        hit = better.get(key_of(part).strip())
        if hit is not None:
            used.append(hit)
        parts += hit[1].split(",") if hit is not None else [part]
    # The better word may have stood there already.
    unique = {key_of(part).strip(): part.strip() for part in reversed(parts) if part.strip()}
    return ", ".join(reversed(list(unique.values()))), tuple(used)


def unfollow(names: Names, pairs: Iterable[Tuple[str, str]]) -> Names:
    """The same back again; *pairs* are new and old, as an undo reports them."""
    undone = {(key_of(old), new) for new, old in pairs}
    texts, followed = dict(names.texts), list(names.followed)
    for entry in reversed(names.followed):
        if any((key_of(old), new) in undone for old, new in entry.pairs):
            followed.remove(entry)
            # Decided otherwise since then: that stands.
            if texts.get(entry.text) == entry.now:
                texts[entry.text] = entry.was
    return names._replace(
        texts={t: new for t, new in texts.items() if (key_of(t), new) not in undone},
        followed=tuple(followed),
    )


def save(catalog: str | Path, names: Names) -> Path:
    """Keep *names*, and say where they went."""
    catalog, target = Path(catalog), beside(catalog)
    content = {
        "library": names.library,
        "texts": dict(names.texts),
        "confirmed": sorted(names.confirmed),
        "words": sorted(names.words),
        "followed": [entry._asdict() for entry in names.followed],
    }
    elsewhere = _read(_fallback()) or {}
    try:
        if target.exists() and _read(target) is None:
            # Edited by hand and a comma short: not ours to throw away.
            target.replace(target.with_name(target.name + ".unreadable"))
        _write(target, content)
    except OSError as error:
        log.warning("Could not write %s: %s", target, error)
        target, elsewhere[str(catalog)] = _fallback(), content
        _write(target, elsewhere)
        return target
    if elsewhere.pop(str(catalog), None) is not None:
        _write(_fallback(), elsewhere)
    return target


__all__ = ["Names", "beside", "load", "save"]
