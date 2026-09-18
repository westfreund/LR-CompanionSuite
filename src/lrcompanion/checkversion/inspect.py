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
from pathlib import Path
from typing import Dict, List, NamedTuple, Sequence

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


def look_at(catalog: str | Path) -> Report:
    """Read one library where it lies, without opening it in Lightroom."""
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
        )
    except sqlite3.Error as error:
        log.warning("Could not read %s: %s", path, error)
        return Report(path, path.stem, "", Counts(), ("unreadable",), in_use=in_use)
    finally:
        if db is not None:
            db.close()
    return report._replace(notes=findings(report))


def look_over(roots: Sequence[str | Path]) -> List[Report]:
    """Every library below *roots*, each looked over. The standalone way in."""
    return [look_at(found) for found in find_catalogs(list(roots))]


def from_index(index: Index, live: bool = True) -> List[Report]:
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
