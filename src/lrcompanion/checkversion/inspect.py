"""Looking a library over: its version, its state, and what is in it.

Everything here reads. A catalog is opened read-only, and the one question
that cannot be answered that way -- whether Lightroom currently has it open --
is answered by looking for the lock file beside it rather than by trying.

Two sources, because the two ways into this tool know different things. From
LR-MetaSearch the index already holds every library, its drive and its
statistics, so nothing needs opening at all. Pointed at a drive, the catalogs
are read where they lie, which is slower and finds libraries the index has
never seen.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

import os
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, NamedTuple, Optional, Sequence

from ..logging_setup import get_logger
from ..metasearch.merge import mask_store_size
from ..metasearch.scan import find_catalogs
from ..metasearch.store import Index
from ..metasearch.subset import data_directory
from . import CheckVersionError

log = get_logger("checkversion.inspect")


class Counts(NamedTuple):
    """What is in a library, in the terms a photographer thinks in."""

    photographs: int = 0
    folders: int = 0
    virtual_copies: int = 0
    picked: int = 0
    rejected: int = 0
    unflagged: int = 0
    #: Star ratings 0 to 5, in that order.
    stars: tuple = (0, 0, 0, 0, 0, 0)
    #: Colour labels by the name Lightroom stores, commonest first.
    colours: tuple = ()
    edited: int = 0
    #: Empty where the library was read before a revision that knew about
    #: flags and edits -- not zero, which would be a confident wrong answer.
    knows_flags: bool = True


class Report(NamedTuple):
    """One library, looked over."""

    path: Path
    name: str
    version: str
    counts: Counts
    #: Findings worth a person's attention, worst first. See :func:`findings`.
    notes: tuple = ()
    #: Bytes of masking data beside it, and whether it is reachable at all.
    mask_bytes: int = 0
    reachable: bool = True
    #: Lightroom has it open right now, so nothing here is more than a guess.
    in_use: bool = False
    #: Changes Lightroom has not folded into the catalog file yet.
    unwritten_changes: bool = False
    drive: str = ""
    #: The health checks of O-18, where they were asked for.
    health: Optional[Health] = None
    #: What the index has written down, where that differs from the file. The
    #: index is a snapshot, and a catalog Lightroom upgraded since is the one
    #: case where the snapshot is visibly wrong rather than merely old.
    recorded_version: str = ""


def _version(db: sqlite3.Connection) -> str:
    row = db.execute(
        "select value from Adobe_variablesTable where name = 'Adobe_DBVersion'"
    ).fetchone()
    return str(row[0]) if row and row[0] is not None else ""


def _open_read_only(catalog: Path) -> sqlite3.Connection:
    """A catalog, opened so that nothing can be written to it.

    ``immutable=1`` rather than ``mode=ro`` because most photo drives are
    exFAT, where SQLite's read-only mode wants POSIX advisory locking that the
    filesystem does not have and fails with "unable to open database file".
    Safe here precisely because the alternative -- Lightroom writing while this
    reads -- is what the lock file beside the catalog is checked for.
    """
    import urllib.request

    return sqlite3.connect(
        "file:" + urllib.request.pathname2url(str(catalog)) + "?immutable=1", uri=True
    )


def is_in_use(catalog: Path) -> bool:
    """Whether Lightroom holds this catalog open."""
    return catalog.with_name(catalog.name + ".lock").exists()


def has_unwritten_changes(catalog: Path) -> bool:
    """Whether a write-ahead log beside it still holds committed work.

    A catalog in WAL mode keeps recent commits in ``<name>.lrcat-wal`` until
    they are checkpointed. Copy only the ``.lrcat`` and the copy silently lacks
    whatever was done last -- which is why this is worth saying out loud before
    anybody copies or exports.
    """
    wal = catalog.with_name(catalog.name + "-wal")
    try:
        return wal.is_file() and wal.stat().st_size > 0
    except OSError:  # pragma: no cover - depends on the filesystem
        return False


def _counts_from_catalog(db: sqlite3.Connection) -> Counts:
    def scalar(sql: str, default: int = 0) -> int:
        try:
            row = db.execute(sql).fetchone()
            return int(row[0]) if row and row[0] is not None else default
        except sqlite3.Error:  # pragma: no cover - an older or odder schema
            return default

    stars = tuple(
        scalar(
            "select count(*) from Adobe_images where masterImage is null and "
            + ("coalesce(rating, 0) = 0" if n == 0 else "rating = {n}".format(n=n))
        )
        for n in range(6)
    )
    colours: List[tuple] = []
    try:
        colours = [
            (str(row[0]), int(row[1]))
            for row in db.execute(
                "select colorLabels, count(*) from Adobe_images"
                " where masterImage is null and colorLabels is not null"
                " and colorLabels <> '' group by 1 order by 2 desc"
            )
        ]
    except sqlite3.Error:  # pragma: no cover - an older schema
        colours = []

    edited = scalar(
        "select count(*) from Adobe_imageDevelopSettings where hasDevelopAdjustmentsEx = 1"
    )
    return Counts(
        photographs=scalar("select count(*) from Adobe_images where masterImage is null"),
        folders=scalar("select count(*) from AgLibraryFolder"),
        virtual_copies=scalar("select count(*) from Adobe_images where masterImage is not null"),
        picked=scalar("select count(*) from Adobe_images where pick = 1"),
        rejected=scalar("select count(*) from Adobe_images where pick = -1"),
        unflagged=scalar("select count(*) from Adobe_images where pick = 0"),
        stars=stars,
        colours=tuple(colours),
        edited=edited,
    )


class Health(NamedTuple):
    """What is wrong with a library, as far as reading it can tell (O-18).

    Counts rather than lists: a person wants to know whether there is a
    problem and how big it is. Which photographs, exactly, is a question for
    LR-MetaSearch, which is built for asking it.
    """

    #: Photographs whose file is not where the catalog says it is. Mending
    #: that is LR-LinkRepair's business; knowing is this one's.
    missing_files: int = 0
    #: Root folders that are not there at all: a drive in a cupboard, or one
    #: that has been renamed. Every photograph below such a root is left out
    #: of *missing_files*, because "plug the drive in" is a different answer.
    offline_roots: int = 0
    #: The same file name twice inside one folder. Lightroom allows it through
    #: case differences on a case-insensitive filesystem, and it is the thing
    #: that bites when a tree is reorganised.
    duplicate_names: int = 0
    #: Folders holding no photographs. Untidy rather than broken -- a reduced
    #: export leaves them on purpose (see subset.py) -- so it is reported and
    #: not called a fault.
    empty_folders: int = 0
    #: Photographs whose folder is gone from the catalog, which is broken.
    orphan_photographs: int = 0
    #: Capture times in the future, which are a camera clock nobody set.
    future_dates: int = 0
    #: Photographs with no capture time at all: they cannot be sorted by date.
    without_date: int = 0
    #: How many of the checks could be run. A schema without a table is not a
    #: clean bill of health.
    checked: int = 0

    @property
    def sound(self) -> bool:
        return not any(
            (
                self.missing_files,
                self.offline_roots,
                self.duplicate_names,
                self.orphan_photographs,
                self.future_dates,
            )
        )


#: The O-18 checks, worst first, as the one list every interface reads its
#: order from. Three surfaces have already drifted out of step with a
#: hand-kept list in this project; this one is asked, not remembered.
HEALTH_CHECKS = (
    "offline_roots",
    "missing_files",
    "orphan_photographs",
    "duplicate_names",
    "future_dates",
    "without_date",
    "empty_folders",
)


def _health(db: sqlite3.Connection) -> Health:
    """Read the health checks that a catalog can answer about itself."""

    def scalar(sql: str) -> Optional[int]:
        try:
            row = db.execute(sql).fetchone()
            return int(row[0]) if row and row[0] is not None else 0
        except sqlite3.Error:  # an older schema: not knowing is not zero
            return None

    tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
    answers = {
        "duplicate_names": scalar(
            "select count(*) from (select folder, lc_idx_filename from AgLibraryFile"
            " group by folder, lc_idx_filename having count(*) > 1)"
        ),
        "empty_folders": scalar(
            "select count(*) from AgLibraryFolder fo where not exists"
            " (select 1 from AgLibraryFile f where f.folder = fo.id_local)"
        ),
        "orphan_photographs": scalar(
            "select count(*) from AgLibraryFile f left join AgLibraryFolder fo"
            " on fo.id_local = f.folder where fo.id_local is null"
        ),
        "future_dates": scalar(
            "select count(*) from Adobe_images where masterImage is null"
            " and captureTime > '{d}'".format(d=tomorrow)
        ),
        "without_date": scalar(
            "select count(*) from Adobe_images where masterImage is null"
            " and (captureTime is null or captureTime = '')"
        ),
    }
    known = {name: value for name, value in answers.items() if value is not None}
    return Health(checked=len(known), **known)


def offline_roots(db: sqlite3.Connection) -> int:
    """Root folders that are not there at all -- a drive in a cupboard.

    Told apart from missing files on purpose. An unplugged drive makes every
    photograph on it unreachable, and reporting fourteen thousand *missing*
    files when the answer is "plug the drive in" would be true and useless.
    """
    absent = 0
    for row in db.execute("select absolutePath from AgLibraryRootFolder"):
        path = str(row[0] or "")
        if path and not os.path.isdir(path):
            absent += 1
    return absent


def missing_files(db: sqlite3.Connection, limit: int = 0) -> int:
    """How many photographs are not where the catalog says they are.

    The only check that touches the filesystem, and therefore the slow one: it
    asks the disk once per folder, not once per photograph, because a folder
    that is gone takes every photograph in it with it.

    Folders under a root that is not there at all are left out and counted by
    :func:`offline_roots` instead: they are a drive that is not plugged in, not
    photographs that have been lost.
    """
    gone = 0
    for row in db.execute(
        "select rf.absolutePath, fo.pathFromRoot, count(*) from AgLibraryFile f"
        " join AgLibraryFolder fo on fo.id_local = f.folder"
        " join AgLibraryRootFolder rf on rf.id_local = fo.rootFolder"
        " group by 1, 2"
    ):
        root, below, held = str(row[0] or ""), str(row[1] or ""), int(row[2])
        if not root or not os.path.isdir(root):
            continue
        if not os.path.isdir(root + below):
            gone += held
            if limit and gone >= limit:
                break
    return gone


def look_at(catalog: str | Path, health: bool = False) -> Report:
    """Read one library where it lies, without opening it in Lightroom.

    *health* adds the checks of O-18, including the one that asks the
    filesystem whether the photographs are still there -- which is why it is
    asked for rather than always done.
    """
    path = Path(catalog).expanduser()
    if not path.is_file():
        return Report(path, path.stem, "", Counts(), ("unreachable",), reachable=False)
    in_use = is_in_use(path)
    db = None
    try:
        # `connect` is lazy: a file that is not a database raises at the first
        # query, not here. Both have to be inside the same guard, or one
        # unreadable file takes a whole drive's report down with it -- and a
        # photo drive is full of them, because macOS leaves an AppleDouble
        # companion beside every file on exFAT.
        db = _open_read_only(path)
        report = Report(
            path=path,
            name=path.stem,
            version=_version(db),
            counts=_counts_from_catalog(db),
            mask_bytes=mask_store_size(path),
            in_use=in_use,
            unwritten_changes=has_unwritten_changes(path),
            health=(
                _health(db)._replace(
                    missing_files=missing_files(db), offline_roots=offline_roots(db)
                )
                if health
                else None
            ),
        )
    except sqlite3.Error as error:
        log.warning("Could not read %s: %s", path, error)
        return Report(path, path.stem, "", Counts(), ("unreadable",), in_use=in_use)
    finally:
        if db is not None:
            db.close()
    return report._replace(notes=findings(report))


def look_over(roots: Sequence[str | Path], health: bool = False) -> List[Report]:
    """Every library below *roots*, each looked over. The standalone way in."""
    return [look_at(found, health=health) for found in find_catalogs(list(roots))]


def health_of(catalog: str | Path) -> Optional[Health]:
    """The O-18 checks for one library, or nothing where it cannot be read.

    Split out of :func:`look_at` so the index path can ask for them too: the
    index knows the counts already, but health lives in the catalog file and
    nowhere else.
    """
    path = Path(catalog).expanduser()
    if not path.is_file():
        return None
    db = None
    try:
        db = _open_read_only(path)
        return _health(db)._replace(
            missing_files=missing_files(db), offline_roots=offline_roots(db)
        )
    except sqlite3.Error as error:
        log.warning("Could not check the health of %s: %s", path, error)
        return None
    finally:
        if db is not None:
            db.close()


def from_index(index: Index, live: bool = True, health: bool = False) -> List[Report]:
    """Every library the index knows, with its version read from the file.

    The index says *where* each library is, what is in it and which drive it
    sits on -- that is what makes an answer possible with the drives in a
    cupboard. But the version is the one thing that changes without this
    program's knowledge: Lightroom upgrades a catalog in place the first time
    it opens it, and the index then says 1500000 about a file that says
    1504001. So where the file can be reached, the version comes from the
    file, and a difference is reported as ``index_behind`` -- which is a
    reason to read the library in again, and would otherwise look like the
    upgrade not having worked.

    *live* switches that off for the case where nothing but the index matters.
    """
    reports = []
    for catalog in index.catalogs():
        path = Path(catalog.full_path)
        stars = tuple(
            int(
                index.db.execute(
                    "select count(*) from photos where catalog = ? and is_copy = 0 and "
                    + ("coalesce(rating, 0) = 0" if n == 0 else "rating = {n}".format(n=n)),
                    (catalog.id,),
                ).fetchone()[0]
            )
            for n in range(6)
        )
        colours = tuple(
            (str(row[0]), int(row[1]))
            for row in index.db.execute(
                "select color_label, count(*) from photos where catalog = ?"
                " and is_copy = 0 and color_label is not null and color_label <> ''"
                " group by 1 order by 2 desc",
                (catalog.id,),
            )
        )
        one = index.db.execute(
            "select count(*), count(distinct folder), sum(is_copy),"
            " sum(pick = 1), sum(pick = -1), sum(pick = 0), sum(edited = 1),"
            " sum(pick is null)"
            " from photos where catalog = ?",
            (catalog.id,),
        ).fetchone()
        counts = Counts(
            photographs=int(one[0] or 0) - int(one[2] or 0),
            folders=int(one[1] or 0),
            virtual_copies=int(one[2] or 0),
            picked=int(one[3] or 0),
            rejected=int(one[4] or 0),
            unflagged=int(one[5] or 0),
            stars=stars,
            colours=colours,
            edited=int(one[6] or 0),
            # Read before r29.0.0 knew about flags: the zeros above are
            # absences, not answers, and an interface must be able to say so.
            knows_flags=not int(one[7] or 0),
        )
        recorded = str(
            index.db.execute(
                "select schema_version from catalogs where id = ?", (catalog.id,)
            ).fetchone()[0]
            or ""
        )
        version = recorded
        if live and path.is_file():
            current = _version_of(path)
            if current:
                version = current
        report = Report(
            path=path,
            name=catalog.name,
            version=version,
            recorded_version=recorded,
            counts=counts,
            mask_bytes=mask_store_size(path) if path.exists() else 0,
            reachable=path.is_file(),
            in_use=is_in_use(path) if path.exists() else False,
            unwritten_changes=has_unwritten_changes(path) if path.exists() else False,
            drive=catalog.volume_label or "",
        )
        if health:
            report = report._replace(health=health_of(path))
        reports.append(report._replace(notes=findings(report)))
    return reports


#: What each note means, in one line, so an interface can say it without
#: having to know what the tool knows. Ordered worst first.
NOTES = (
    "unreachable",
    "unreadable",
    "in_use",
    "unwritten_changes",
    "behind",
    "index_behind",
    "flags_unknown",
    "masks",
    "unsound",
)


def _version_of(catalog: Path) -> str:
    """The version the file itself carries, or nothing if it cannot be read."""
    db = None
    try:
        db = _open_read_only(catalog)
        return _version(db)
    except sqlite3.Error:
        return ""
    finally:
        if db is not None:
            db.close()


def findings(report: Report, reference: str = "") -> tuple:
    """What is worth saying about this library, worst first."""
    found = []
    if not report.reachable:
        found.append("unreachable")
    if not report.version and report.reachable:
        found.append("unreadable")
    if report.in_use:
        found.append("in_use")
    if report.unwritten_changes:
        found.append("unwritten_changes")
    if reference and report.version and report.version != reference:
        found.append("behind")
    if report.recorded_version and report.recorded_version != report.version:
        found.append("index_behind")
    if not report.counts.knows_flags:
        found.append("flags_unknown")
    if report.mask_bytes:
        found.append("masks")
    if report.health is not None and not report.health.sound:
        found.append("unsound")
    return tuple(found)


def reference_version(reports: Sequence[Report]) -> str:
    """The newest version among these libraries: what Lightroom writes today.

    Derived rather than asked for. A library Lightroom has opened recently
    carries the version it writes, so the highest one present is the target --
    and opening any library raises it by itself when Lightroom is updated.
    """
    versions = [report.version for report in reports if report.version]
    if not versions:
        return ""

    def as_number(value: str) -> tuple:
        # "1504001" and "18.0.0" have both been seen in the wild. Compare as
        # numbers where that works and as text where it does not, rather than
        # pretending one shape is the only one.
        parts = value.replace("-", ".").split(".")
        try:
            return (1, tuple(int(part) for part in parts))
        except ValueError:  # pragma: no cover - an unexpected spelling
            return (0, value)

    return max(versions, key=as_number)


def behind(reports: Sequence[Report], reference: str = "") -> List[Report]:
    """The libraries that are not at *reference*, oldest version first."""
    target = reference or reference_version(reports)
    if not target:
        return []
    older = [r for r in reports if r.version and r.version != target and r.reachable]
    return sorted(older, key=lambda r: r.version)


def totals(reports: Sequence[Report]) -> Dict[str, int]:
    """One line over all of them, for a heading."""
    return {
        "libraries": len(reports),
        "photographs": sum(r.counts.photographs for r in reports),
        "folders": sum(r.counts.folders for r in reports),
        "picked": sum(r.counts.picked for r in reports),
        "rejected": sum(r.counts.rejected for r in reports),
        "edited": sum(r.counts.edited for r in reports),
        "behind": len(behind(reports)),
        "unreachable": sum(1 for r in reports if not r.reachable),
    }


def open_in_lightroom(catalog: str | Path) -> bool:
    """Hand a library to Lightroom, and stop there.

    This is the whole of what this tool does to a catalog, and it is done by
    the operating system: Lightroom is asked to open the file, and *the person*
    answers the upgrade dialog. Clicking it from code would mean finding a
    button by position, which breaks on the next Lightroom release, breaks
    silently, and breaks against a real library.
    """
    path = Path(catalog).expanduser()
    if not path.is_file():
        raise CheckVersionError("no catalog at {p}".format(p=path))
    import subprocess
    import sys

    if sys.platform == "darwin":
        command = ["open", str(path)]
    elif os.name == "nt":  # pragma: no cover - not exercised on this machine
        command = ["cmd", "/c", "start", "", str(path)]
    else:  # pragma: no cover - Lightroom does not run on Linux
        command = ["xdg-open", str(path)]
    log.info("Handing %s to Lightroom", path)
    try:
        subprocess.run(command, check=True)
    except (OSError, subprocess.CalledProcessError) as error:
        raise CheckVersionError("could not open {p}: {e}".format(p=path, e=error)) from error
    return True


__all__ = [
    "Counts",
    "Report",
    "behind",
    "data_directory",
    "findings",
    "from_index",
    "is_in_use",
    "look_at",
    "look_over",
    "open_in_lightroom",
    "reference_version",
    "totals",
]
