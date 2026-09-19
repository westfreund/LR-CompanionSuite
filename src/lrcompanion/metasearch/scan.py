"""Find catalogs, read them, and put what they hold into the index.

Reading only. No catalog is opened writable, no photograph is touched, and a
catalog Lightroom currently has open is reported and left alone rather than
read behind its back.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

import contextlib
import fnmatch
import hashlib
import logging
import os
from pathlib import Path
from typing import Callable, Iterator, NamedTuple, Optional, Sequence

from ..catalog.db import is_locked, open_catalog
from ..logging_setup import get_logger
from .edits import edit_aspects, mask_kinds
from .store import DETAIL, Index
from .subset import inside_export_folder, is_export_folder
from .volumes import describe, mount_point

log = get_logger("metasearch.scan")

#: AppleDouble companions and Lightroom's own working directories. Walking into
#: a previews bundle costs minutes and yields nothing.
SKIP_DIRECTORIES = {
    ".lrdata",
    ".lrprev",
    # Lightroom's blob store beside a catalog: routinely hundreds of megabytes
    # of files that are not catalogs, and walking it costs real time.
    ".lrcat-data",
    "Lightroom Catalog Previews.lrdata",
}

#: How many image UUIDs make up a catalog's fingerprint. A *sample* rather than
#: all of them on purpose: a catalog that has grown since the copy was taken
#: still has to match the copy. Taking all of them would have missed the pair of
#: FineArt catalogs that differ by two photographs out of 3,296.
#:
#: Drawn in *insertion* order, not UUID order. Sorting by UUID scatters new
#: photographs evenly through the sample, so whether a grown copy still matched
#: came down to luck -- it happened to work on the real catalogs and failed the
#: moment a test added one photograph to a library of three. The oldest
#: photographs are the ones a copy and its original still share.
FINGERPRINT_SAMPLE = 500

#: What every catalog has, in the order the index stores it.
PHOTO_COLUMNS = """i.id_local, i.id_global, rf.absolutePath, fo.pathFromRoot,
       f.baseName, f.extension, i.captureTime,
       cm.value, ln.value,
       e.isoSpeedRating, e.focalLength, e.aperture, e.shutterSpeed,
       i.fileWidth, i.fileHeight, i.fileFormat, i.rating, i.colorLabels,
       e.gpsLatitude, e.gpsLongitude, i.masterImage"""

PHOTO_FROM = """from Adobe_images i
join AgLibraryFile f on f.id_local = i.rootFile
join AgLibraryFolder fo on fo.id_local = f.folder
join AgLibraryRootFolder rf on rf.id_local = fo.rootFolder
left join AgHarvestedExifMetadata e on e.image = i.id_local
left join AgInternedExifCameraModel cm on cm.id_local = e.cameraModelRef
left join AgInternedExifLens ln on ln.id_local = e.lensRef"""

DEVELOP_JOIN = "left join Adobe_imageDevelopSettings ds on ds.image = i.id_local"

#: The columns that are not in every catalog, in the order they are read.
#:
#: A catalog last written by an older Lightroom has neither the AI-mask
#: columns nor, sometimes, the develop-settings table at all -- and referencing
#: them unconditionally failed the *whole* read rather than just that one
#: detail, which is worse than not knowing (r24.0.1, found on a real library).
#: So each one is asked for only where it exists and selected as ``null``
#: where it does not: the shape of a row stays the same either way, and the
#: index stores null, meaning "not known", rather than a confident zero.
OPTIONAL_COLUMNS = (
    ("masks", "ds.hasAIMasks"),
    ("masks", "ds.hasMasks"),
    # Not ``hasDevelopAdjustments``, which a real catalog of 51,496
    # photographs holds as null for every single row. Its neighbour carries
    # the answer: 1 where the photograph was developed, -1 where it was not,
    # cross-checked against masks, retouching and crops rather than assumed.
    ("edited", "ds.hasDevelopAdjustmentsEx"),
    # -1 rejected, 0 unflagged, 1 picked. Stored as a REAL.
    ("pick", "i.pick"),
    # What was done to it (r41.0.0, see ``edits.py``). The develop settings'
    # text only where Lightroom says there is a mask: the rest of a library's
    # editing history is not needed to learn that it has none.
    ("masks", "case when ds.hasMasks = 1 or ds.hasAIMasks = 1 then ds.text end"),
    ("retouch", "ds.hasRetouch"),
    ("grayscale", "ds.grayscale"),
    ("point_color", "ds.hasPointColor"),
    ("hdr", "ds.isHdrEditMode"),
    ("crop", "ds.croppedWidth"),
    ("crop", "ds.croppedHeight"),
    ("crop", "ds.fileWidth"),
    ("crop", "ds.fileHeight"),
)

KEYWORD_QUERY = """
select ki.image, ki.tag
from AgLibraryKeywordImage ki
"""

#: How Lightroom's own XMP export separates a keyword hierarchy, and therefore
#: how this index does.
KEYWORD_SEPARATOR = "|"


class Outcome(NamedTuple):
    """What became of one catalog during a scan."""

    path: Path
    state: str  # 'read' | 'copy' | 'locked' | 'failed' | 'empty'
    images: int = 0
    detail: str = ""


def _excluded(directory: Path, patterns: Sequence[str]) -> bool:
    """Does *directory* match one of the operator's own exclusions?

    Matched against the whole path and against the folder's own name, with
    shell wildcards, because both are how people describe a place they do not
    want looked at: ``/Volumes/Extreme Pro/_TEST`` and ``_*`` alike.
    """
    text = str(directory)
    name = directory.name
    for pattern in patterns:
        wanted = str(Path(pattern).expanduser()).rstrip("/")
        if not wanted:
            continue
        if text == wanted or text.startswith(wanted + os.sep):
            return True
        if fnmatch.fnmatch(text, wanted) or fnmatch.fnmatch(name, wanted):
            return True
    return False


def find_catalogs(roots: list[str | Path], exclude: Sequence[str] = ()) -> list[Path]:
    """Every ``.lrcat`` below *roots*, newest-looking name last.

    Two kinds of place are walked past. Lightroom's own working directories,
    which hold no catalogs and cost minutes; and folders this tool has written
    an export into, which hold *copies* of the libraries above them -- index
    those and every photograph is found twice, and the next export tries to
    reduce its own output. *exclude* adds the operator's own, by path or by
    shell pattern.
    """
    found: list[Path] = []
    for root in roots:
        base = Path(root).expanduser()
        if base.is_file() and base.suffix.lower() == ".lrcat":
            # Named outright, a copy inside an export folder is still one: it
            # would otherwise come in through the front door the walk below
            # keeps shut.
            if not inside_export_folder(base.parent):
                found.append(base.resolve())
            continue
        for directory, subdirectories, files in os.walk(str(base), followlinks=False):
            here = Path(directory)
            if is_export_folder(here) or _excluded(here, exclude):
                log.info("Walking past %s", here)
                subdirectories[:] = []
                continue
            subdirectories[:] = [
                d
                for d in subdirectories
                if not any(d.endswith(s) or d == s for s in SKIP_DIRECTORIES)
                and not _excluded(here / d, exclude)
            ]
            for name in files:
                # AppleDouble companions carry the same name with a "._" prefix
                # and are not databases.
                if name.startswith("._") or not name.lower().endswith(".lrcat"):
                    continue
                found.append(Path(directory) / name)
    return sorted(set(found))


def _where(path: Path) -> str:
    """Name the catalog by its folder too.

    Copies usually share the file name -- saying "a copy of FineArt.lrcat"
    when both are called that tells the reader nothing.
    """
    return "{d}/{n}".format(d=path.parent.name, n=path.name)


def _f_number(apex: Optional[float]) -> Optional[float]:
    """Lightroom stores aperture in APEX; people read f-numbers."""
    if apex is None:
        return None
    try:
        return round(2 ** (float(apex) / 2), 2)
    except (ValueError, OverflowError):  # pragma: no cover - corrupt value
        return None


def _seconds(apex: Optional[float]) -> Optional[float]:
    """Likewise the shutter speed: APEX in, seconds out."""
    if apex is None:
        return None
    try:
        return 2 ** (-float(apex))
    except (ValueError, OverflowError):  # pragma: no cover - corrupt value
        return None


def _sameness(capture, camera, base_name, width, height) -> Optional[str]:
    """The key two copies of the same photograph share.

    Capture time, camera, file name and pixel size together. Any one of them
    repeats across a library; all four together do not, unless the photograph
    really is the same one. Answerable from the catalog alone, so it works with
    the drive in a cupboard.
    """
    if not base_name:
        return None
    material = "|".join(
        [
            str(capture or "")[:19],
            str(camera or ""),
            str(base_name).lower(),
            str(int(width or 0)),
            str(int(height or 0)),
        ]
    )
    return hashlib.sha1(material.encode("utf-8")).hexdigest()


def sample(connection) -> list:
    """The UUIDs of this catalog's oldest photographs.

    Insertion order, not UUID order: photographs added after a copy was taken
    sort randomly among the others when ordered by UUID, so whether a grown
    copy was still recognisable came down to luck. The oldest photographs are
    what a copy and its original still have in common.
    """
    return [
        str(row[0])
        for row in connection.query(
            "select id_global from Adobe_images order by id_local limit ?",
            (FINGERPRINT_SAMPLE,),
        )
    ]


def fingerprint(uuids: list) -> str:
    """A short name for a sample, stored so a person can compare two rows."""
    if not uuids:
        return ""
    return hashlib.sha256("".join(uuids).encode("utf-8")).hexdigest()


def _columns(connection, table: str) -> set:
    """The column names of *table*, or nothing at all if it is not there."""
    present = connection.query(
        "select 1 from sqlite_master where type = 'table' and name = ?", (table,)
    )
    if not present:
        return set()
    return {row[1] for row in connection.query("pragma table_info({t})".format(t=table))}


def available(connection) -> dict:
    """Which of the optional columns this catalog actually has.

    Asked once per catalog rather than per photograph, and asked at all
    because the schema differs by Lightroom version: see ``OPTIONAL_COLUMNS``.
    """
    images = _columns(connection, "Adobe_images")
    develop = _columns(connection, "Adobe_imageDevelopSettings")
    return {
        "masks": {"hasAIMasks", "hasMasks"}.issubset(develop),
        "edited": "hasDevelopAdjustmentsEx" in develop,
        "pick": "pick" in images,
        "retouch": "hasRetouch" in develop,
        "grayscale": "grayscale" in develop,
        "point_color": "hasPointColor" in develop,
        "hdr": "isHdrEditMode" in develop,
        "crop": {"croppedWidth", "croppedHeight", "fileWidth", "fileHeight"}.issubset(develop),
        "develop_table": bool(develop),
    }


def photo_query(have: dict) -> str:
    """The read for this catalog: every column it has, ``null`` for the rest."""
    optional = ", ".join(
        expression if have.get(name) else "null" for name, expression in OPTIONAL_COLUMNS
    )
    return "select {c},\n       {o}\n{f}\n{j}".format(
        c=PHOTO_COLUMNS,
        o=optional,
        f=PHOTO_FROM,
        j=DEVELOP_JOIN if have.get("develop_table") else "",
    )


def keyword_paths(connection) -> dict:
    """Every keyword by id, as ``(name, full path)``.

    Lightroom keeps one row per keyword with a ``parent``, and one unnamed
    root above all of them -- which is a container, not a keyword, and so is
    left out of the path. The path is walked rather than read out of the
    ``genealogy`` column, which holds ids and would have to be resolved
    anyway.
    """
    rows = {}
    for row in connection.query("select id_local, name, parent from AgLibraryKeyword"):
        rows[int(row[0])] = (row[1], None if row[2] is None else int(row[2]))

    resolved: dict = {}

    def path_of(keyword_id: int, seen: frozenset = frozenset()) -> list:
        if keyword_id in resolved:
            return resolved[keyword_id]
        name, parent = rows.get(keyword_id, (None, None))
        if name is None:
            return []
        # A parent chain that loops would otherwise recurse for ever. It
        # cannot happen in a sound catalog, which is exactly why a corrupt one
        # must not take the whole scan down with it.
        above = (
            path_of(parent, seen | {keyword_id})
            if parent is not None and parent not in seen and parent != keyword_id
            else []
        )
        resolved[keyword_id] = above + [str(name)]
        return resolved[keyword_id]

    return {
        keyword_id: (str(name), KEYWORD_SEPARATOR.join(path_of(keyword_id)))
        for keyword_id, (name, _parent) in rows.items()
        if name is not None
    }


def _flag(value) -> Optional[int]:
    """Lightroom's pick flag as -1, 0 or 1; ``None`` where not known."""
    if value is None:
        return None
    try:
        return max(-1, min(1, int(round(float(value)))))
    except (TypeError, ValueError):  # pragma: no cover - a corrupt value
        return None


def _edited(value) -> Optional[int]:
    """``hasDevelopAdjustmentsEx``: 1 developed, -1 not. ``None`` where absent."""
    if value is None:
        return None
    try:
        return 1 if float(value) > 0 else 0
    except (TypeError, ValueError):  # pragma: no cover - a corrupt value
        return None


def _rows(connection) -> Iterator[tuple]:
    """Every photograph in the catalog, shaped for the index."""
    names = keyword_paths(connection)
    keywords: dict = {}
    for image, tag in connection.query(KEYWORD_QUERY):
        if int(tag) in names:
            keywords.setdefault(image, []).append(names[int(tag)])

    have = available(connection)

    for row in connection.query(photo_query(have)):
        (
            local_id,
            uuid,
            absolute,
            relative,
            base_name,
            extension,
            capture,
            camera,
            lens,
            iso,
            focal,
            aperture,
            shutter,
            width,
            height,
            file_format,
            rating,
            colour,
            latitude,
            longitude,
            master,
            ai_masks,
            any_masks,
            developed,
            flag,
            mask_text,
            retouch,
            grayscale,
            point_color,
            hdr,
            cropped_width,
            cropped_height,
            file_width,
            file_height,
        ) = row
        folder = "{a}{r}".format(a=absolute or "", r=relative or "")
        is_copy = 1 if master is not None else 0
        yield (
            local_id,
            uuid,
            folder,
            base_name,
            extension,
            capture,
            camera,
            lens,
            int(iso) if iso is not None else None,
            float(focal) if focal is not None else None,
            _f_number(aperture),
            _seconds(shutter),
            int(width) if width is not None else None,
            int(height) if height is not None else None,
            file_format,
            int(rating) if rating is not None else None,
            colour or None,
            latitude,
            longitude,
            is_copy,
            # A virtual copy shares its file with its master; counting it as a
            # duplicate would report every edited photograph as one.
            None if is_copy else _sameness(capture, camera, base_name, width, height),
            1 if ai_masks else 0,
            1 if any_masks else 0,
            _flag(flag),
            _edited(developed),
            mask_kinds(mask_text, any_masks, ai_masks) if have.get("masks") else None,
            edit_aspects(
                retouch,
                grayscale,
                point_color,
                hdr,
                cropped_width,
                cropped_height,
                file_width,
                file_height,
            )
            if have.get("develop_table")
            else None,
            keywords.get(local_id, []),
        )


@contextlib.contextmanager
def _without_schema_warnings():
    """Keep one warning out of a read-only scan.

    Opening a catalog whose schema was not explicitly verified says "check the
    result in Lightroom", which is sound advice when something is about to be
    written and nonsense when nothing is. The version is recorded per catalog
    in the index instead, where a reader can act on it.
    """
    from ..logging_setup import get_logger as _named

    logger = _named("catalog.db")
    previous = logger.level
    logger.setLevel(logging.ERROR)
    try:
        yield
    finally:
        logger.setLevel(previous)


def known_catalogs(index: Index, only_stale: bool = False) -> tuple:
    """Every library the index already knows, split into reachable and not.

    The index records where each catalog was when it was read, so refreshing
    what is already known needs no folder to be chosen again -- which is the
    difference between "read this drive in" and "bring the index up to date".
    """
    here: list = []
    gone: list = []
    for catalog in index.catalogs():
        if only_stale and int(catalog.detail or 1) >= DETAIL:
            continue
        path = Path(catalog.full_path)
        (here if path.is_file() else gone).append(catalog)
    return here, gone


def exports_in_the_index(index: Index, exclude: Sequence[str] = ()) -> list:
    """Libraries the index holds that are this tool's own export output.

    A folder only started saying "I am an export" in r37.0.0, and an index
    read before that has the copies in it -- which is how 83 photographs
    became 164. Found by asking the folder, not by the file's name: a suffix
    is configurable and may be empty.
    """
    found = []
    for catalog in index.catalogs(include_superseded=True):
        directory = Path(catalog.full_path).parent
        if inside_export_folder(directory) or _excluded(directory, exclude):
            found.append(catalog)
    return found


def forget(index: Index, catalogs: Sequence) -> int:
    """Drop these libraries from the index. Their files are not touched."""
    for catalog in catalogs:
        index.forget_catalog_by_id(catalog.id)
    index.db.commit()
    return len(catalogs)


def refresh(
    index: Index,
    only_stale: bool = False,
    progress: Optional[Callable[[int, int, str], None]] = None,
    include_locked: bool = False,
) -> tuple:
    """Read every library the index already knows, again.

    Returns the outcomes and the catalogs that could not be reached -- a drive
    in a cupboard is not a failure, and dropping a library from the index
    because its drive is unplugged would destroy the one thing the index is
    for.
    """
    here, gone = known_catalogs(index, only_stale=only_stale)
    # A library sitting in an export folder is a copy this tool made. Reading
    # it again would put every photograph in the index twice over.
    here = [c for c in here if not inside_export_folder(Path(c.full_path).parent)]
    outcomes = scan([c.full_path for c in here], index, progress, include_locked) if here else []
    return outcomes, gone


def scan(
    roots: list[str | Path],
    index: Index,
    progress: Optional[Callable[[int, int, str], None]] = None,
    include_locked: bool = False,
    exclude: Sequence[str] = (),
) -> list[Outcome]:
    """Read every catalog below *roots* into *index*.

    Returns one :class:`Outcome` per catalog found, including the ones that
    were skipped -- a scan that silently omits a library is worse than one that
    fails, because the gap is invisible afterwards.
    """
    catalogs = find_catalogs(roots, exclude)
    outcomes: list[Outcome] = []

    for number, path in enumerate(catalogs, start=1):
        if progress:
            progress(number, len(catalogs), path.name)

        if is_locked(path) and not include_locked:
            outcomes.append(Outcome(path, "locked", 0, "Lightroom has this catalog open"))
            continue

        volume = describe(path)
        try:
            relative = str(path.relative_to(mount_point(path)))
        except ValueError:  # pragma: no cover - path not below its own mount
            relative = str(path)

        try:
            # allow_unsupported: the index reads a handful of long-stable
            # tables, so an older or newer schema is no reason to refuse.
            with (
                _without_schema_warnings(),
                open_catalog(path, writable=False, allow_unsupported=True) as connection,
            ):
                uuids = sample(connection)
                mark = fingerprint(uuids)
                images = int(connection.scalar("select count(*) from Adobe_images") or 0)
                keyword_count = int(
                    connection.scalar(
                        "select count(*) from AgLibraryKeyword where name is not null"
                    )
                    or 0
                )
                version = str(connection.variable("Adobe_DBVersion") or "")

                if not images:
                    outcomes.append(Outcome(path, "empty", 0, "no photographs"))
                    continue

                index.remember_volume(volume)
                index.forget_catalog(volume.identity, relative)
                catalog_id = index.add_catalog(
                    volume.identity,
                    relative,
                    str(path),
                    path.stem,
                    mark,
                    images,
                    keyword_count,
                    version,
                    detail=DETAIL,
                )
                index.add_photos(catalog_id, _rows(connection))
                # Stored before the twin is looked for, so that a later scan
                # can recognise a copy of this catalog too -- not only the ones
                # that happen to be found in the same run.
                index.remember_sample(catalog_id, uuids)
                index.db.commit()
        except Exception as exc:  # noqa: BLE001 - one bad catalog must not stop the scan
            # Undo the half-written catalog, or the index would list a library
            # it never managed to read and report it as holding no photographs.
            index.db.rollback()
            log.warning("Could not read %s: %s", path, exc)
            outcomes.append(Outcome(path, "failed", 0, str(exc)))
            continue

        twin = index.find_twin_excluding(uuids, catalog_id)
        if twin is not None:
            other = index.describe_catalog(twin)
            # The one with more photographs is the later state of the two. The
            # other is recorded as a copy, never deleted: which one is the
            # valid one is a person's decision, not this program's.
            if images > other["images"]:
                index.mark_superseded(twin, catalog_id, "a copy of {n}".format(n=_where(path)))
                outcomes.append(Outcome(path, "read", images))
                for position, older in enumerate(outcomes):
                    if str(older.path) == other["full_path"] and older.state == "read":
                        outcomes[position] = Outcome(
                            older.path,
                            "copy",
                            other["images"],
                            "copy of {n}".format(n=_where(path)),
                        )
            else:
                where = Path(other["full_path"])
                index.mark_superseded(catalog_id, twin, "a copy of {n}".format(n=_where(where)))
                outcomes.append(
                    Outcome(path, "copy", images, "copy of {n}".format(n=_where(where)))
                )
            index.db.commit()
            continue

        outcomes.append(Outcome(path, "read", images))

    # Marks and group memberships the re-read displaced, put back on the
    # photographs they belong to. Anything whose library could not be read
    # today stays in the stash rather than being thrown away.
    restored = index.apply_stash()
    if restored:
        log.info("Re-attached %d piece(s) of curation after the scan", restored)
    index.db.commit()

    return outcomes
