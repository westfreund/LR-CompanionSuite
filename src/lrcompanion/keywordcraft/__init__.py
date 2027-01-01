"""LR-KeywordCraft: keywords out of the folder name (O-50).

Somebody who keeps photographs in folders called ``2026-11-20 Bilderschule``
has already written down when and what -- but on the folder, where a search for
keywords never looks. This tool reads the path of every photograph in the
folders somebody picks, works out which facts it states, and hangs the missing
ones on the photographs as keywords.

What it will and will not do:

* it only ever **adds**. A keyword that is there stays as it is, whoever put
  it there, and nothing is renamed, merged or removed;
* it writes into a *live* catalog, so the whole chain applies: Lightroom
  closed, the catalog on the version Lightroom writes today, a verified backup,
  a journal written before each step, one transaction, a check afterwards;
* taking a run back removes exactly what that run added and leaves everything
  done in Lightroom since then alone -- it does not put an old file back.

Which tables have to be written was not guessed. Lightroom's own backups of a
real library, from before and after 51,165 keywords had been given to 10,027
photographs that were already in it, were compared table by table; the result
is described in :mod:`.apply`.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

from pathlib import Path

from ..config import config_dir

#: Every run gets a folder of its own in here, holding its journal and the
#: backup that belongs to it. Beside the index and the profiles rather than
#: beside the catalog: the drive a library is on may be the thing that fails.
RUNS_DIRECTORY = "keywordcraft-runs"


def default_runs_dir() -> Path:
    return config_dir() / RUNS_DIRECTORY


class KeywordCraftError(RuntimeError):
    """Raised for any problem specific to planning, writing or undoing.

    Carries both languages: these are read by the person in front of the
    window, often at the one moment something did not go as expected.
    """

    def __init__(self, english: str, german: str = ""):
        super().__init__(english)
        self.german = german or english

    def message(self, language: str = "en") -> str:
        return self.german if language == "de" else str(self)


class CheckFailed(KeywordCraftError):
    """The library did not pass the check after writing, and was put back.

    A class of its own, because every other :class:`KeywordCraftError` is a
    refusal with the library untouched -- and a window should not show the two
    alike.
    """


__all__ = ["CheckFailed", "KeywordCraftError", "default_runs_dir"]
