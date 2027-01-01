"""Turning a search result into catalogs Lightroom can merge.

The obvious way to build a catalog from a selection is to write one. That means
recreating develop settings, collections, stacks, previews and a hundred
columns whose meaning is Adobe's business -- and getting any of it wrong
produces a catalog that opens and is subtly wrong, which is the worst outcome
available.

So this goes the other way round. It **copies** the source catalog and removes
from the copy every photograph that was not selected. Whatever survives was
written by Lightroom itself and is therefore right by construction: develop
settings, keywords, collections, ratings, all of it. The original is opened
only to be copied, and never written to.

One reduced catalog comes out per source catalog. Lightroom's own *Import from
Another Catalog* merges them, which is a thing it does well and this tool has
no business reimplementing.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

import json
import os
import shutil
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Callable, NamedTuple, Optional, Sequence

from ..catalog.db import is_locked
from ..logging_setup import get_logger
from ..version import REVISION
from .relink import relink
from .store import Index

log = get_logger("metasearch.subset")

#: Columns that name a photograph. Found by inspection rather than listed,
#: because the list is 46 tables long in one catalog and a different length in
#: the next -- a hard-coded list would rot with the first Lightroom release.
IMAGE_COLUMNS = ("image", "photo")


class Reduced(NamedTuple):
    """One catalog that came out of the reduction."""

    source: Path
    target: Path
    kept: int
    removed: int
    bytes_before: int
    bytes_after: int
    #: What the ``.lrcat-data`` directory added, separately: it dwarfs the
    #: catalog and is the reason an export can be far larger than expected.
    data_bytes: int = 0
    #: Root folders repointed at where the photographs really are, as
    #: (was, now) pairs. Empty when the catalog was already right.
    relinked: tuple = ()
    #: Whether a copy was actually written. A library whose drive is in a
    #: cupboard, or that this export would have had to read out of its own
    #: target folder, is reported rather than dropped -- and *this* is what
    #: says so. It used to be an empty ``target``, which is a trap:
    #: ``Path("")`` is ``Path(".")``, which is truthy and exists, so every
    #: ``if str(result.target)`` let the skipped ones through. That is how a
    #: merge came to be handed the working directory and answered "unable to
    #: open database file".
    written: bool = True
    #: Why nothing was written, for an interface to say: ``"unreachable"`` or
    #: ``"inside_the_target"``. Empty when something was.
    skipped: str = ""


class SubsetError(Exception):
    """The reduction could not be carried out."""


#: The companion directory Lightroom Classic 11 and later keeps beside a
#: catalog. It holds a key-value store of blobs -- masking data among them --
#: and the catalog is not complete without it: Lightroom refuses the catalog
#: with "<name>.lrcat-data could not be opened".
DATA_DIRECTORY_SUFFIX = "-data"


def data_directory(catalog: Path) -> Path:
    return catalog.with_name(catalog.name + DATA_DIRECTORY_SUFFIX)


def _directory_size(directory: Path) -> int:
    total = 0
    for path in directory.rglob("*"):
        try:
            if path.is_file():
                total += path.stat().st_size
        except OSError:  # pragma: no cover - a file that vanished mid-walk
            continue
    return total


def _copy_with_journal(source: Path, target: Path, with_data: bool = True) -> int:
    """Copy the catalog, its write-ahead log and its data directory.

    Three things travel together and Lightroom needs all of them:

    * the ``.lrcat`` itself;
    * ``<name>.lrcat-wal``, because a catalog in WAL mode keeps recent commits
      there until they are checkpointed -- copy only the ``.lrcat`` and the copy
      silently lacks whatever was done last;
    * ``<name>.lrcat-data``, a *directory* of blobs that Lightroom Classic 11
      and later keeps beside the catalog. Leaving it behind is what produced
      "shootings.lrcat-data could not be opened" the first time a reduced
      catalog was carried to Lightroom.

    Returns how many bytes the data directory added, because it is routinely
    larger than the catalog -- 492 MB against 75 MB in the library this was
    found on -- and a person deserves to be told before it is copied.
    """
    shutil.copy2(str(source), str(target))
    for suffix in ("-wal", "-shm"):
        companion = source.with_name(source.name + suffix)
        if companion.exists():
            shutil.copy2(str(companion), str(target.with_name(target.name + suffix)))

    data = data_directory(source)
    if not with_data or not data.is_dir():
        return 0
    shutil.copytree(str(data), str(data_directory(target)))
    return _directory_size(data_directory(target))


def _tables_referring_to_images(db: sqlite3.Connection) -> list[tuple[str, str]]:
    found = []
    for (table,) in db.execute("select name from sqlite_master where type = 'table'").fetchall():
        for row in db.execute('pragma table_info("{t}")'.format(t=table)):
            if row[1] in IMAGE_COLUMNS:
                found.append((table, row[1]))
    return found


def _expand_to_masters(db: sqlite3.Connection, keep: set[int]) -> set[int]:
    """A virtual copy cannot live without the photograph it is a copy of."""
    complete = set(keep)
    for (master,) in db.execute(
        "select distinct masterImage from Adobe_images"
        " where masterImage is not null and id_local in ({m})".format(
            m=",".join(str(int(i)) for i in keep) or "null"
        )
    ):
        if master is not None:
            complete.add(int(master))
    return complete


def reduce_catalog(
    source: Path,
    target: Path,
    keep_ids: set[int],
    progress: Optional[Callable[[str], None]] = None,
    with_data: bool = True,
    repoint: bool = True,
) -> Reduced:
    """Copy *source* to *target* and remove everything but *keep_ids*."""
    source = Path(source)
    target = Path(target)
    if not source.exists():
        raise SubsetError("catalog not found: {p}".format(p=source))
    if target.exists():
        raise SubsetError("refusing to overwrite {p}".format(p=target))
    if data_directory(target).exists():
        raise SubsetError("refusing to overwrite {p}".format(p=data_directory(target)))
    if not keep_ids:
        raise SubsetError("nothing selected from {p}".format(p=source.name))

    target.parent.mkdir(parents=True, exist_ok=True)
    if progress:
        progress("copying {n}".format(n=source.name))
    data_bytes = _copy_with_journal(source, target, with_data=with_data)
    before = target.stat().st_size

    db = sqlite3.connect(str(target))
    try:
        # Fold the write-ahead log into the database proper, so what follows
        # sees everything Lightroom had committed and the result is one file.
        db.execute("pragma wal_checkpoint(truncate)")
        # The copy is ours alone, and the deletions are deliberately not in the
        # order any foreign key would like. Lightroom does not rely on SQLite
        # to enforce them.
        db.execute("pragma foreign_keys = off")

        total = int(db.execute("select count(*) from Adobe_images").fetchone()[0])
        keep = _expand_to_masters(db, keep_ids)

        db.execute("create temporary table _keep (id integer primary key)")
        db.executemany("insert or ignore into _keep (id) values (?)", [(int(i),) for i in keep])

        for table, column in _tables_referring_to_images(db):
            if progress:
                progress("thinning {t}".format(t=table))
            db.execute(
                'delete from "{t}" where "{c}" is not null'
                ' and "{c}" not in (select id from _keep)'.format(t=table, c=column)
            )

        db.execute("delete from Adobe_images where id_local not in (select id from _keep)")

        # File rows belong to photographs, so they go with them.
        db.execute(
            "delete from AgLibraryFile where id_local not in"
            " (select rootFile from Adobe_images where rootFile is not null)"
        )
        # Folders stay. Tidying them away cost two rounds of "Lightroom cannot
        # find the photographs": a catalog carries a row for the root folder
        # itself, with an empty pathFromRoot and no files in it, and the first
        # cut deleted it along with every other folder that had been emptied.
        # An empty folder in a reduced catalog is untidy; a folder tree missing
        # its root is broken, and nothing about the difference is visible from
        # here. Untidy wins.

        kept = int(db.execute("select count(*) from Adobe_images").fetchone()[0])

        # A catalog names its photographs by absolute path, and drives get
        # renamed. Carried faithfully into an export that is not a nuisance but
        # a dead end: Lightroom opens the copy and finds nothing.
        moved = relink(db, source) if repoint else []
        if moved and progress:
            for entry in moved:
                progress("pointing at {n}".format(n=entry.now))

        db.commit()
        if progress:
            progress("compacting")
        db.execute("vacuum")
        db.commit()
        # Leave one file behind, not three. Lightroom will make its own journal
        # when it opens the catalog.
        db.execute("pragma journal_mode = delete")
    except Exception as exc:  # noqa: BLE001 - the copy is worthless if this failed
        db.close()
        target.unlink(missing_ok=True)
        _discard(data_directory(target))
        raise SubsetError("could not reduce {n}: {e}".format(n=source.name, e=exc)) from exc
    finally:
        try:
            db.close()
        except Exception:  # noqa: BLE001 - already closed on the error path
            pass

    # The shared-memory file outlives the connection that made it. Left behind
    # it is harmless but untidy, and it makes the result look like three files
    # when it is one.
    for suffix in ("-wal", "-shm"):
        target.with_name(target.name + suffix).unlink(missing_ok=True)

    after = target.stat().st_size
    log.info("Reduced %s: %d of %d photographs kept", source.name, kept, total)
    return Reduced(
        source,
        target,
        kept,
        total - kept,
        before,
        after,
        data_bytes,
        tuple((entry.was, entry.now) for entry in moved),
    )


def selection_by_catalog(index: Index, photo_ids: list[int]) -> dict[int, set[int]]:
    """Group chosen index rows by the catalog they came from."""
    grouped: dict[int, set[int]] = {}
    marks = ",".join("?" for _ in photo_ids)
    for catalog_id, local_id in index.db.execute(
        "select catalog, local_id from photos where id in ({m})".format(m=marks),
        [int(i) for i in photo_ids],
    ):
        grouped.setdefault(int(catalog_id), set()).add(int(local_id))
    return grouped


#: Appended to every copy's name, so a reduced export cannot be mistaken for
#: the library it came from. They are otherwise identical in name, sit in a
#: folder of their own, and one of them is a whole photographic archive while
#: the other is fifty photographs.
DEFAULT_SUFFIX = "-Auswahl"


#: What an export leaves in its target folder to say the folder is an export.
#: Read by the scanner, which then walks past it: the copies in there are this
#: tool's own output, and indexing them makes every photograph in them turn up
#: a second time -- 83 lila photographs became 164, and then the export tried
#: to reduce its own copies back into the folder they were in.
#:
#: A file in the folder rather than a remembered list of paths: it travels
#: with the folder, survives the index being rebuilt, and can be read by
#: somebody wondering what the folder is. Deleting it makes the folder
#: ordinary again, which is the right way round.
EXPORT_MARKER = ".lr-companion-export"


def mark_as_export(directory: Path, libraries: Sequence[str] = ()) -> Path:
    """Write the marker that keeps a scan out of an export folder."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / EXPORT_MARKER
    payload = {
        "written_by": "LR-MetaSearch {r}".format(r=REVISION),
        "written_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "libraries": sorted(libraries),
        "note": (
            "This folder holds reduced copies made by LR-MetaSearch. It is left "
            "out of library scans because of this file. Delete the file and the "
            "folder is scanned like any other."
        ),
    }
    try:
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    except OSError as exc:  # pragma: no cover - a full or read-only disk
        log.warning("Could not mark %s as an export folder: %s", directory, exc)
    return path


def is_export_folder(directory: Path) -> bool:
    return (Path(directory) / EXPORT_MARKER).is_file()


#: Where the reduced copies go, inside the export folder. The folder itself
#: then holds what somebody opens -- the merged catalog -- and the copies it
#: was made from sit one level down, out of the way. Asked for by Andreas once
#: a merged catalog, its data folder, its mask list and four copies with four
#: data folders of their own were all side by side in one directory.
COPIES_FOLDER = "Auswahl-Bibliotheken"


def inside_export_folder(path: Path) -> bool:
    """Is *path* in an export folder, or anywhere below one?

    The marker sits in the export folder and the copies one level below it, so
    asking the copy's own folder is no longer enough. Walks up to the drive's
    root and no further.
    """
    here = Path(path)
    for folder in [here] + list(here.parents):
        if is_export_folder(folder):
            return True
        if os.path.ismount(str(folder)):
            break
    return False


#: Where a library that was not copied says its copy went. Never ``Path("")``:
#: that is ``Path(".")``, which is truthy and exists, and it took a merge
#: being handed the working directory to notice.
NOWHERE = Path("/dev/null/nowhere")


def _inside(path: Path, directory: Path) -> bool:
    """Is *path* in *directory*, or below it? Resolved, so symlinks agree."""
    try:
        here = path.resolve()
        there = directory.resolve()
    except OSError:  # pragma: no cover - a path that cannot be resolved
        here, there = path.absolute(), directory.absolute()
    return there == here or there in here.parents


class Planned(NamedTuple):
    """One catalog an export would write, before anything is written."""

    source: Path
    target: Path
    #: Photograph ids from that library, so :func:`build` needs no second pass.
    keep_ids: set
    #: False when nothing will be written for this library: named, so an
    #: interface can say which one will be missing rather than leaving a
    #: silent gap. ``why`` says which of the two reasons it was.
    reachable: bool
    why: str = ""


def planned(
    index: Index,
    photo_ids: list[int],
    target_directory: str | Path,
    suffix: str = DEFAULT_SUFFIX,
) -> list[Planned]:
    """What :func:`build` would write, worked out without writing anything.

    Its own function so that "what will this be called?" is asked rather than
    guessed a second time. An interface that wants to warn about a file it is
    about to overwrite has to know the names, and a second naming rule beside
    this one would agree on the day it was written and not much longer.
    """
    directory = Path(target_directory).expanduser()
    grouped = selection_by_catalog(index, photo_ids)
    if not grouped:
        raise SubsetError("the selection is empty")

    out: list[Planned] = []
    used: set[str] = set()
    for catalog_id, local_ids in grouped.items():
        row = index.db.execute(
            "select full_path, name from catalogs where id = ?", (catalog_id,)
        ).fetchone()
        if row is None:  # pragma: no cover - the index would have to be corrupt
            continue
        source = Path(row[0])
        if not source.exists():
            out.append(Planned(source, NOWHERE, local_ids, False, "unreachable"))
            continue
        if _inside(source, directory):
            # A library that lives in the folder this export writes into is
            # this export's own output from last time. Reducing it would put
            # a copy of a copy beside the original -- and with "Replace" the
            # run would delete the very file it was about to read, which is
            # what handed a merge the working directory.
            out.append(Planned(source, NOWHERE, local_ids, False, "inside_the_target"))
            continue
        # Two libraries may be called the same thing; the file names must not
        # collide in the target directory. The counter is not called `suffix`:
        # it was, and the parameter of that name then applied to the first
        # catalog and to no other, which came out as "bottom_up2.lrcat".
        stem = "{n}{s}".format(n=row[1], s=suffix or "")
        candidate = stem
        attempt = 2
        while candidate in used:
            candidate = "{s}-{n}".format(s=stem, n=attempt)
            attempt += 1
        used.add(candidate)
        out.append(
            Planned(
                source,
                directory / COPIES_FOLDER / "{c}.lrcat".format(c=candidate),
                local_ids,
                True,
            )
        )
    return out


def in_the_way(targets: Sequence[Path]) -> list[Path]:
    """Which of *targets* already exist -- catalog file or blob directory.

    The directory counts: a ``.lrcat`` that was deleted by hand leaves its
    ``.lrcat-data`` behind, and the export refuses on that alone. Somebody who
    is told "nothing is in the way" and then sees it refuse has been told the
    wrong thing.
    """
    there = []
    for target in targets:
        if Path(target) == NOWHERE:
            continue
        if Path(target).exists() or data_directory(Path(target)).exists():
            there.append(Path(target))
    return there


#: What Lightroom puts beside a catalog it has opened, after the catalog's own
#: name: small pictures, and an index of them. It draws them again from the
#: photographs, so they are large rather than precious -- but they are its.
PREVIEW_SUFFIXES = (" Previews.lrdata", " Smart Previews.lrdata", " Helper.lrdata")


def previews_of(target: Path) -> list[Path]:
    """Lightroom's preview folders for one catalog, where there are any."""
    target = Path(target)
    found = []
    for suffix in PREVIEW_SUFFIXES:
        if suffix.startswith(" Smart") and (
            target.with_name(target.stem + " Smart" + target.suffix).exists()
        ):
            # "A Smart Previews.lrdata" is also what the previews of a
            # catalog called "A Smart" are named. Not ours to guess about.
            continue
        store = target.with_name(target.stem + suffix)
        if store.is_dir() and not store.is_symlink():
            found.append(store)
    return found


def previews_beside(targets: Sequence[Path]) -> tuple[list[Path], int]:
    """Every preview folder of *targets*, and how many bytes they hold."""
    stores = [store for target in targets for store in previews_of(target)]
    return stores, sum(_directory_size(store) for store in stores)


def open_in_lightroom(targets: Sequence[Path]) -> list[Path]:
    """Which of *targets* carry Lightroom's lock file and must stay put."""
    return [Path(target) for target in targets if is_locked(Path(target))]


def _discard(directory: Path) -> None:
    """Remove a half-written store while another error is on its way up.

    Never raises: the caller is already reporting something worse, and losing
    that report to a failure in the tidying up would be the wrong trade.
    """
    try:
        remove_tree(directory)
    except (OSError, SubsetError):  # pragma: no cover - the drive would have to go
        log.warning("Could not clean up %s", directory)


def _vanished(_func, _path, exc_info) -> None:
    """Let ``rmtree`` carry on when an entry is gone before it gets there.

    macOS keeps a file's metadata in an ``._X`` companion beside ``X`` on
    exFAT -- which is what a photography drive is formatted as -- and the
    kernel removes the companion with its partner. ``shutil.rmtree`` lists the
    directory once and then deletes entry by entry, so a companion it listed
    can be gone by the time it reaches it: ``FileNotFoundError: '._meta'``,
    which is what Andreas got when he answered "Replace".

    Anything else is re-raised. A directory that will not go is not the same
    as one that has already gone, and :func:`remove_tree` checks afterwards.
    """
    error = exc_info[1]
    if not isinstance(error, FileNotFoundError):
        raise error


def remove_tree(directory: Path) -> None:
    """Delete a directory, tolerating entries that disappear under us.

    Two passes: the race above can also leave a *real* entry unvisited, since
    ``rmtree`` skips the rest of a directory it could not finish. Whether it
    worked is then asked of the filesystem rather than assumed, because
    "deleted, mostly" is the state that produced a half a mask store.
    """
    directory = Path(directory)
    for _attempt in (1, 2):
        if not directory.exists():
            return
        shutil.rmtree(str(directory), onerror=_vanished)
    if directory.exists():
        raise SubsetError("could not remove {p}".format(p=directory))


def clear_the_way(target: Path, previews: bool = False) -> None:
    """Remove one catalog this export is about to write, and nothing else.

    Only the four names that belong to it: the catalog, its blob directory and
    the two journal companions. Never a pattern, never a sweep of the folder --
    what is in an export directory besides is somebody else's.

    With *previews* Lightroom's preview folders for that catalog go as well.
    They go first: if one cannot be removed, the catalog is still whole.
    """
    target = Path(target)
    if open_in_lightroom([target]):
        raise SubsetError(
            "{p} is open in Lightroom (there is a .lock file beside it); "
            "it was not replaced".format(p=target)
        )
    for store in previews_of(target) if previews else ():
        remove_tree(store)
    remove_tree(data_directory(target))
    for companion in ("-wal", "-shm"):
        target.with_name(target.name + companion).unlink(missing_ok=True)
    target.unlink(missing_ok=True)
    log.info("Cleared %s to make room for the export", target)


def build(
    index: Index,
    photo_ids: list[int],
    target_directory: str | Path,
    progress: Optional[Callable[[str], None]] = None,
    with_data: bool = True,
    repoint: bool = True,
    suffix: str = DEFAULT_SUFFIX,
    overwrite: bool = False,
    previews: bool = False,
) -> list[Reduced]:
    """Reduce every catalog the selection touches, into *target_directory*.

    *previews* goes with *overwrite*: Lightroom's preview folders of a
    replaced catalog are removed too, instead of being left where they are.
    """
    results = []
    steps = planned(index, photo_ids, target_directory, suffix)
    if overwrite:
        # All of them before any of them: finding the third one open after two
        # were replaced would leave half an export.
        busy = open_in_lightroom([step.target for step in steps if step.reachable])
        if busy:
            raise SubsetError(
                "open in Lightroom, so nothing was replaced: {n}".format(
                    n=", ".join(path.name for path in busy)
                )
            )
    # Marked before the first copy, not after the last: a run that is
    # interrupted half way still leaves a folder a scan will walk past.
    mark_as_export(
        Path(target_directory).expanduser(),
        [step.source.stem for step in steps if step.reachable],
    )
    for step in steps:
        if not step.reachable:
            log.warning("Skipping %s: %s", step.source, step.why or "unreachable")
            results.append(
                Reduced(
                    step.source,
                    NOWHERE,
                    0,
                    0,
                    0,
                    0,
                    written=False,
                    skipped=step.why or "unreachable",
                )
            )
            continue
        if overwrite:
            clear_the_way(step.target, previews=previews)
        results.append(
            reduce_catalog(
                step.source,
                step.target,
                step.keep_ids,
                progress,
                with_data=with_data,
                repoint=repoint,
            )
        )
    return results
