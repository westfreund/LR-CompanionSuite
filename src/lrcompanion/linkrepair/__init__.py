"""LR-LinkRepair: mending catalog links that lead nowhere (O-34).

A catalog remembers where its photographs are as an absolute path
(``AgLibraryRootFolder.absolutePath``). Rename or replace a drive, or move the
library, and that path leads nowhere -- Lightroom reports every photograph in
it as missing. By hand this is *Find Missing Folder*, once per root folder,
repeated across every library on a drive.

This tool automates exactly that, and nothing more:

* it only ever proposes a new path once **samples of the catalog's own
  photographs are proven to be there** (see ``metasearch.relink``);
* it never touches a drive marked as a backup target -- a backup catalog
  correctly points at its source, and bending that would be a mistake, not a
  repair (see O-34's own findings);
* exactly one column changes per root folder, and the change is reversible: a
  verified byte-for-byte backup of the catalog is made first, and every action
  is journalled before it is attempted.

It reads the same index LR-MetaSearch already builds -- the list of drives and
the libraries on them -- but it is the only tool in the suite allowed to write
to a *live* catalog, which is why its own write path (:mod:`.apply`) exists
apart from both LR-FolderCraft's executor and LR-MetaSearch's read-only rule.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

from pathlib import Path

from ..config import config_dir

#: Where backups and journals of a relink run live unless told otherwise --
#: beside the profiles and the LR-MetaSearch index, for the same reason: it
#: spans drives and libraries, so it cannot belong to one of them.
JOURNAL_DIRECTORY = "linkrepair-runs"


def default_journal_dir() -> Path:
    return config_dir() / JOURNAL_DIRECTORY


class LinkRepairError(RuntimeError):
    """Raised for any problem specific to planning or applying a relink."""
