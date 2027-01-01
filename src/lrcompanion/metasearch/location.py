"""Where the index is kept, and how it gets somewhere else.

The index holds more than can be read in again: marks, groups and saved
searches live nowhere but there. So moving it is a *copy*, checked before
anything is switched over, and the file it was copied from is left where it
is. Nothing in this module deletes an index.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

import os
import sqlite3
import time
from contextlib import closing
from pathlib import Path
from typing import NamedTuple, Optional

from .. import preferences
from ..catalog.db import read_only
from ..logging_setup import get_logger
from . import INDEX_FILE, standard_index_path
from .store import INDEX_VERSION, Index, IndexError_

log = get_logger("metasearch.location")


class Contents(NamedTuple):
    """What an index file holds, told without changing it."""

    path: Path
    catalogs: int
    photos: int
    last_read: str


def inspect(path: Path) -> Contents:
    """Look into *path* without writing to it, or say why it is no index.

    Not ``Index.open``: that prepares whatever it is given, which would add
    our tables to any SQLite file somebody pointed at -- a Lightroom catalog
    is one.
    """
    path = Path(path).expanduser()
    if not path.is_file():
        raise IndexError_("no index at {p}".format(p=path))
    try:
        with closing(read_only(path)) as db:
            row = db.execute("select value from meta where key = 'version'").fetchone()
            catalogs, last = db.execute("select count(*), max(last_read) from catalogs").fetchone()
            photos = db.execute("select count(*) from photos").fetchone()[0]
    except sqlite3.Error as error:
        raise IndexError_("{p} is not a library index ({e})".format(p=path, e=error)) from error
    if row is None or int(row[0]) != INDEX_VERSION:
        raise IndexError_("{p} is not an index this revision can read".format(p=path))
    return Contents(path, int(catalogs), int(photos), str(last or ""))


def file_in(folder: Path) -> Path:
    """The name the index takes in *folder*."""
    return Path(folder).expanduser().absolute() / INDEX_FILE


def use(path: Path) -> Contents:
    """Keep the index at *path* from now on. The file has to be there already."""
    path = Path(path).expanduser().absolute()
    found = inspect(path)
    # Opened the way every later use will, *before* it is remembered: a drive
    # that can be read and not written would otherwise fail at the next scan.
    with Index.open(path, create=False) as index:
        index.db.execute("begin immediate")
        index.db.rollback()
    _remember(None if path == standard_index_path() else path)
    return found


def use_standard() -> Path:
    """Back to the place beside the profiles, whatever is or is not there."""
    _remember(None)
    return standard_index_path()


def _remember(path: Optional[Path]) -> None:
    preferences.set_index_file(path)
    if preferences.index_file() != path:
        raise IndexError_(
            "the new place could not be saved in {p}".format(p=preferences.preferences_path())
        )


def copy_to(source: Path, folder: Path, replace: bool = False) -> Contents:
    """Copy the index at *source* into *folder* and keep it there from now on.

    *source* stays where it is. An index already in *folder* is refused, or
    with *replace* set aside under a dated name -- never overwritten.
    """
    source = Path(source).expanduser().absolute()
    target = file_in(folder)
    if not target.parent.is_dir():
        raise IndexError_("there is no folder {p}".format(p=target.parent))
    if target.exists() and source.exists() and os.path.samefile(str(source), str(target)):
        raise IndexError_("the index is already at {p}".format(p=target))
    ours = inspect(source)
    if target.exists() and not replace:
        raise IndexError_("there is already a file at {p}".format(p=target))
    partial = target.with_name(target.name + ".partial")
    if partial.exists():
        partial.unlink()
    try:
        _snapshot(source, partial)
        copied = inspect(partial)
        if copied[1:] != ours[1:]:
            raise IndexError_("the copy does not hold what the index holds; nothing was changed")
        aside = _aside(target) if target.exists() else None
        if aside is not None:
            os.replace(str(target), str(aside))
            log.info("Set the index that was there aside as %s", aside)
        try:
            os.replace(str(partial), str(target))
        except OSError:
            if aside is not None:
                os.replace(str(aside), str(target))
            raise
    except (OSError, sqlite3.Error) as error:
        raise IndexError_("could not copy the index: {e}".format(e=error)) from error
    finally:
        if partial.exists():
            partial.unlink()
    log.info("Copied the index from %s to %s", source, target)
    return use(target)


def _aside(target: Path) -> Path:
    stem = "{s}-before-{t}".format(s=target.stem, t=time.strftime("%Y%m%d-%H%M%S"))
    aside = target.with_name(stem + target.suffix)
    number = 2
    while aside.exists():
        aside = target.with_name("{s}-{n}{x}".format(s=stem, n=number, x=target.suffix))
        number += 1
    return aside


def _snapshot(source: Path, target: Path) -> None:
    """A copy that is whole even while another window writes to the index."""
    with closing(read_only(source)) as db, closing(sqlite3.connect(str(target))) as copy:
        db.backup(copy)
        answer = copy.execute("pragma integrity_check").fetchone()[0]
    if answer != "ok":
        raise IndexError_("the copy is damaged ({a}); nothing was changed".format(a=answer))


def missing() -> Optional[Path]:
    """The chosen place, if the index is not there right now; else nothing."""
    chosen = preferences.index_file()
    if chosen is None or chosen.is_file():
        return None
    return chosen
