"""Which photograph is missing which keyword. Nothing here writes anything.

A :class:`KeywordPlan` is a report, the way every plan in this suite is one: a
front end shows it, somebody looks at it, and only then may :mod:`.apply` be
called with it.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

import os
import shutil
import sqlite3
from dataclasses import replace
from pathlib import Path
from typing import Dict, Iterable, List, NamedTuple, Optional, Sequence, Set, Tuple

from ..catalog.db import CatalogConnection, CatalogError, has_pending_wal, open_catalog
from ..logging_setup import get_logger
from ..safety import (
    ERROR,
    OK,
    WARNING,
    Check,
    _check_catalog_writable,
    _check_id_counter_type,
    _check_lock,
)
from . import KeywordCraftError
from .words import TEXT, Options, Reading, key_of, read_path

log = get_logger("keywordcraft.plan")

#: The catalog version whose keyword tables were compared before and after
#: Lightroom itself wrote to them. An older catalog has to be opened in
#: Lightroom first -- which is also what Andreas asked for.
KEYWORDS_VERIFIED_AGAINST = "1504001"

ROOT_TAG = "AgLibraryKeyword_rootTagID"

#: What has to be there for a keyword to be written the way Lightroom does.
NEEDED_COLUMNS = {
    "AgLibraryKeyword": {
        "id_local",
        "id_global",
        "dateCreated",
        "genealogy",
        "includeOnExport",
        "includeParents",
        "includeSynonyms",
        "lastApplied",
        "lc_name",
        "name",
        "parent",
    },
    "AgLibraryKeywordImage": {"id_local", "image", "tag"},
}


class Folder(NamedTuple):
    """One folder of the library, as the picker shows it."""

    id: int
    root_id: int
    root: str  # the root folder's absolute path
    root_name: str
    path: str  # below the root, with a trailing slash; empty for the root
    photos: int  # photographs directly in it, virtual copies included

    @property
    def full_path(self) -> str:
        return self.root + self.path


class Addition(NamedTuple):
    """One keyword for the photographs of one folder that lack it."""

    folder_id: int
    text: str
    kind: str
    tag: Optional[int]  # the keyword's id, or nothing if it has to be made
    images: Tuple[int, ...]  # the photographs that lack it
    already: int  # how many in this folder carry it


class KeywordPlan(NamedTuple):
    """What a run would do -- nothing has happened yet."""

    catalog: str
    version: str
    options: Options
    folders: Tuple[Folder, ...]
    readings: Dict[int, Reading]
    additions: Tuple[Addition, ...]
    left_out: Tuple[str, ...] = ()  # keywords somebody unticked

    @property
    def wanted(self) -> Tuple[Addition, ...]:
        """What would be written: something is missing and nobody said no."""
        refused = {key_of(text) for text in self.left_out}
        return tuple(a for a in self.additions if a.images and key_of(a.text) not in refused)

    @property
    def assignments(self) -> int:
        return sum(len(a.images) for a in self.wanted)

    @property
    def photographs(self) -> int:
        return len({image for a in self.wanted for image in a.images})

    @property
    def new_keywords(self) -> Tuple[str, ...]:
        found: Dict[str, str] = {}
        for addition in self.wanted:
            if addition.tag is None:
                found.setdefault(key_of(addition.text), addition.text)
        return tuple(found.values())

    def without(self, texts: Iterable[str]) -> KeywordPlan:
        return self._replace(left_out=tuple(texts))


class Word(NamedTuple):
    """One keyword over all chosen folders: a row of the preview."""

    text: str
    kind: str
    missing: int
    already: int
    folders: int
    is_new: bool


def words_of(plan: KeywordPlan) -> List[Word]:
    """The plan seen by keyword rather than by folder, in order of meeting."""
    rows: Dict[str, Word] = {}
    for a in plan.additions:
        before = rows.get(key_of(a.text))
        if before is None:
            rows[key_of(a.text)] = Word(a.text, a.kind, len(a.images), a.already, 1, a.tag is None)
        else:
            rows[key_of(a.text)] = before._replace(
                missing=before.missing + len(a.images),
                already=before.already + a.already,
                folders=before.folders + 1,
            )
    return list(rows.values())


# -- reading the catalog -----------------------------------------------------


def read_folders(conn: CatalogConnection) -> List[Folder]:
    """Every folder of the library, the way Lightroom's folder panel has them."""
    rows = conn.query(
        "select f.id_local, r.id_local as root_id, r.absolutePath, r.name, f.pathFromRoot,"
        " (select count(*) from AgLibraryFile lf join Adobe_images i on i.rootFile = lf.id_local"
        "  where lf.folder = f.id_local) as photos"
        " from AgLibraryFolder f join AgLibraryRootFolder r on r.id_local = f.rootFolder"
        " order by r.absolutePath, f.pathFromRoot"
    )
    return [
        Folder(
            int(row["id_local"]),
            int(row["root_id"]),
            str(row["absolutePath"] or ""),
            str(row["name"] or ""),
            str(row["pathFromRoot"] or ""),
            int(row["photos"]),
        )
        for row in rows
    ]


def folders_of(catalog: str | Path) -> List[Folder]:
    with open_catalog(catalog) as conn:
        return read_folders(conn)


def keywords_of(catalog: str | Path) -> Dict[str, int]:
    """Every keyword of the library and how many photographs carry it."""
    found: Dict[str, int] = {}
    with open_catalog(catalog) as conn:
        for row in conn.query(
            "select k.name, count(i.id_local) as photos from AgLibraryKeyword k"
            " left join AgLibraryKeywordImage i on i.tag = k.id_local"
            " where k.name is not null group by k.id_local"
        ):
            found[str(row["name"])] = found.get(str(row["name"]), 0) + int(row["photos"])
    return found


def texts_in(folders: Iterable[Folder], options: Options) -> Dict[str, int]:
    """What the folders' names say as text, before anybody corrected it."""
    plain = replace(options, renames=())
    found: Dict[str, int] = {}
    for folder in folders:
        for fact in read_path(folder.root, folder.path, plain).facts if folder.photos else ():
            if fact.kind == TEXT:
                found[fact.text] = found.get(fact.text, 0) + folder.photos
    return found


def choose(folders: Sequence[Folder], wanted: Sequence[str]) -> List[Folder]:
    """The folders *wanted* names, each with everything below it.

    A path may be given the way the preview prints it (below the root) or in
    full. A name that matches nothing is an error rather than an empty run:
    a typing mistake must not read as "there was nothing to do".
    """
    chosen: Dict[int, Folder] = {}
    for text in wanted:
        asked = key_of(str(text).replace("\\", "/")).strip("/")
        hits = []
        for folder in folders:
            below = key_of(folder.path.replace("\\", "/")).strip("/")
            full = key_of(folder.full_path.replace("\\", "/")).strip("/")
            if any(p == asked or p.startswith(asked + "/") for p in (below, full)):
                hits.append(folder)
        if not asked or not hits:
            raise KeywordCraftError(
                "no folder called {f} in this library".format(f=text),
                "in dieser Bibliothek gibt es keinen Ordner {f}".format(f=text),
            )
        chosen.update((folder.id, folder) for folder in hits)
    return [folder for folder in folders if folder.id in chosen]


def _existing_keywords(conn: CatalogConnection) -> Tuple[Dict[int, str], Dict[str, int]]:
    """Every keyword by id, and the one to use for each name.

    A keyword that already exists is used wherever it hangs in the hierarchy --
    making a second ``November`` beside ``Months > November`` would be exactly
    the mess this tool should not cause. Where several share a name and none of
    them is at the top, there is no telling which is meant (the city, or the
    person?), so none is chosen and a new one goes to the top level.
    """
    root = root_tag(conn)
    names: Dict[int, str] = {}
    at_top: Dict[str, int] = {}
    elsewhere: Dict[str, List[int]] = {}
    for row in conn.query("select id_local, name, parent from AgLibraryKeyword"):
        if row["name"] is None:
            continue
        tag, name = int(row["id_local"]), key_of(row["name"])
        names[tag] = name
        if row["parent"] is not None and int(row["parent"]) == root:
            at_top.setdefault(name, tag)
        else:
            elsewhere.setdefault(name, []).append(tag)
    usable = {name: tags[0] for name, tags in elsewhere.items() if len(tags) == 1}
    usable.update(at_top)
    return names, usable


def root_tag(conn: CatalogConnection) -> int:
    """The nameless keyword every other one hangs below."""
    value = conn.variable(ROOT_TAG)
    if value is None:
        raise KeywordCraftError(
            "this catalog does not say where its keyword list begins",
            "dieser Katalog sagt nicht, wo seine Stichwortliste beginnt",
        )
    return int(float(value))


def plan_in(
    conn: CatalogConnection,
    folders: Sequence[Folder],
    options: Options,
    left_out: Iterable[str] = (),
) -> KeywordPlan:
    """The plan for *folders*, over a connection that is already open.

    Separate from :func:`build_plan` because a run works it out a second time
    inside its own transaction, to be sure that what it writes is what was
    looked at.
    """
    names, usable = _existing_keywords(conn)
    additions: List[Addition] = []
    readings: Dict[int, Reading] = {}
    for folder in folders:
        reading = read_path(folder.root, folder.path, options)
        readings[folder.id] = reading
        if not folder.photos or not reading.facts:
            continue
        carried: Dict[int, Set[str]] = {
            int(row[0]): set()
            for row in conn.query(
                "select i.id_local from Adobe_images i join AgLibraryFile lf"
                " on lf.id_local = i.rootFile where lf.folder = ? order by i.id_local",
                (folder.id,),
            )
        }
        for row in conn.query(
            "select ki.image, ki.tag from AgLibraryKeywordImage ki"
            " join Adobe_images i on i.id_local = ki.image"
            " join AgLibraryFile lf on lf.id_local = i.rootFile where lf.folder = ?",
            (folder.id,),
        ):
            name = names.get(int(row[1]))
            if name is not None:
                carried[int(row[0])].add(name)
        for fact in reading.facts:
            wanted = key_of(fact.text)
            missing = tuple(image for image, has in carried.items() if wanted not in has)
            additions.append(
                Addition(
                    folder.id,
                    fact.text,
                    fact.kind,
                    usable.get(wanted),
                    missing,
                    len(carried) - len(missing),
                )
            )
    return KeywordPlan(
        catalog=str(conn.path),
        version=catalog_version(conn),
        options=options,
        folders=tuple(folders),
        readings=readings,
        additions=tuple(additions),
        left_out=tuple(left_out),
    )


def build_plan(
    catalog: str | Path,
    folder_ids: Iterable[int],
    options: Options,
    left_out: Iterable[str] = (),
) -> KeywordPlan:
    """What would be added to the photographs in these folders."""
    wanted = {int(number) for number in folder_ids}
    with open_catalog(catalog) as conn:
        _need_keyword_tables(conn)
        folders = [folder for folder in read_folders(conn) if folder.id in wanted]
        return plan_in(conn, folders, options, left_out)


# -- may this library be written to? -----------------------------------------


def catalog_version(conn: CatalogConnection) -> str:
    """The number Lightroom compares to decide whether to upgrade."""
    return str(conn.variable("Adobe_DBVersion") or "")


def _as_number(version: str) -> Tuple[int, ...]:
    try:
        return tuple(int(part) for part in version.split("."))
    except ValueError:
        return (0,)


def newest_version(versions: Iterable[str] = ()) -> str:
    """The version Lightroom writes today, as far as can be told.

    The newest among the libraries the index knows -- opening any of them in an
    updated Lightroom raises it -- and never less than what the keyword tables
    were checked against.
    """
    return max([KEYWORDS_VERIFIED_AGAINST, *[v for v in versions if v]], key=_as_number)


def _missing_columns(conn: CatalogConnection) -> List[str]:
    missing = []
    for table, needed in NEEDED_COLUMNS.items():
        present = {row[1] for row in conn.query("pragma table_info({t})".format(t=table))}
        missing.extend("{t}.{c}".format(t=table, c=c) for c in sorted(needed - present))
    return missing


def _need_keyword_tables(conn: CatalogConnection) -> None:
    missing = _missing_columns(conn)
    if missing:
        raise KeywordCraftError(
            "this catalog keeps its keywords differently, missing: " + ", ".join(missing),
            "dieser Katalog führt seine Stichwörter anders, es fehlt: " + ", ".join(missing),
        )


def _check_pending(catalog: Path) -> Check:
    """Stricter than the folder tool's check, because the backup is one file.

    A catalog that was not closed cleanly keeps its latest changes beside it.
    Copying the ``.lrcat`` alone would make a backup that lacks them and calls
    itself verified.
    """
    journal = catalog.with_name(catalog.name + "-journal")
    interrupted = journal.is_file() and journal.stat().st_size > 0
    if interrupted or has_pending_wal(catalog):
        side = journal if interrupted else catalog.with_name(catalog.name + "-wal")
        return Check(
            "changes-in-catalog",
            ERROR,
            "{n} still holds changes that are not in the catalog yet. Open the library "
            "once in Lightroom and close it normally. Do not delete the file.".format(n=side.name),
            "In {n} stehen noch Änderungen, die nicht im Katalog angekommen sind. Die "
            "Bibliothek einmal in Lightroom öffnen und normal schließen. Die Datei "
            "nicht löschen.".format(n=side.name),
        )
    return Check(
        "changes-in-catalog",
        OK,
        "The library was closed cleanly.",
        "Die Bibliothek wurde sauber geschlossen.",
    )


def _check_version(version: str, reference: str) -> Check:
    if _as_number(version) < _as_number(reference):
        return Check(
            "current-version",
            ERROR,
            "The library is at version {v}; Lightroom writes {r} today. Open it once in "
            "Lightroom and confirm the upgrade.".format(v=version or "?", r=reference),
            "Die Bibliothek hat den Stand {v}, Lightroom schreibt heute {r}. Einmal in "
            "Lightroom öffnen und das Aktualisieren bestätigen.".format(
                v=version or "?", r=reference
            ),
        )
    if version != KEYWORDS_VERIFIED_AGAINST:
        return Check(
            "current-version",
            WARNING,
            "Version {v} is newer than the one this was checked against ({k}). Try it on a "
            "copy first.".format(v=version, k=KEYWORDS_VERIFIED_AGAINST),
            "Stand {v} ist neuer als der geprüfte ({k}). Bitte zuerst an einer Kopie "
            "ausprobieren.".format(v=version, k=KEYWORDS_VERIFIED_AGAINST),
        )
    return Check(
        "current-version",
        OK,
        "The library is on Lightroom's current version ({v}).".format(v=version),
        "Die Bibliothek ist auf Lightrooms aktuellem Stand ({v}).".format(v=version),
    )


def _check_space(catalog: Path, runs_dir: Path) -> Check:
    """Room for the backup, with as much again to spare."""
    place = Path(runs_dir)
    while not place.exists() and place != place.parent:
        place = place.parent
    try:
        needed, free = catalog.stat().st_size * 2, shutil.disk_usage(str(place)).free
    except OSError as error:
        return Check("room-for-backup", ERROR, str(error), str(error))
    if free < needed:
        return Check(
            "room-for-backup",
            ERROR,
            "Not enough room for the backup in {p}.".format(p=place),
            "Nicht genug Platz für die Sicherung in {p}.".format(p=place),
        )
    return Check(
        "room-for-backup",
        OK,
        "There is room for the backup.",
        "Für die Sicherung ist Platz.",
    )


def check_library(catalog: str | Path, runs_dir: Path, reference: str = "") -> List[Check]:
    """Everything that has to be true before a run, each with its answer."""
    path = Path(catalog).expanduser()
    checks = [_check_catalog_writable(path)]
    if checks[0].failed:
        return checks
    checks += [_check_lock(path), _check_pending(path)]
    if any(check.failed for check in checks):
        # Not opened while Lightroom has it, nor while it is half written.
        return checks
    try:
        with open_catalog(path) as conn:
            version, missing = catalog_version(conn), _missing_columns(conn)
            has_root = conn.variable(ROOT_TAG) is not None
    except (CatalogError, sqlite3.Error) as error:
        return checks + [Check("readable", ERROR, str(error), str(error))]
    checks.append(_check_version(version, reference or newest_version()))
    if not missing and not has_root:
        checks.append(
            Check(
                "keyword-list",
                ERROR,
                "This library has no keywords yet. Give any photograph one in Lightroom, "
                "close Lightroom and check again.",
                "Diese Bibliothek hat noch keine Stichwörter. Bitte in Lightroom einem Foto "
                "irgendeines geben, Lightroom schließen und erneut prüfen.",
            )
        )
    if missing:
        what = ", ".join(missing)
        checks.append(
            Check(
                "keyword-tables",
                ERROR,
                "This catalog keeps its keywords differently ({w}).".format(w=what),
                "Dieser Katalog führt seine Stichwörter anders ({w}).".format(w=what),
            )
        )
    checks += [_check_id_counter_type(path), _check_space(path, runs_dir)]
    return checks


def blocking(checks: Iterable[Check]) -> List[Check]:
    """The checks that stand in the way of writing.

    The id counter check only warns in the folder tool. Here it stops the run:
    this tool takes new ids from that very counter.
    """
    return [c for c in checks if c.failed or (c.name == "id-counter-type" and c.level != OK)]


def libraries_in_the_index(index_path: str = "") -> List[Tuple[str, str]]:
    """Name and path of every library LR-MetaSearch knows and can reach."""
    from ..metasearch.store import Index, IndexError_

    try:
        with Index.open(index_path or None, create=False) as index:
            rows = index.catalogs()
    except IndexError_:
        return []
    return [(row.name, row.full_path) for row in rows if os.path.isfile(row.full_path)]


def reference_from_index(index_path: str = "") -> str:
    """The newest version among the libraries the index can reach."""
    from ..catalog.db import read_only

    versions = []
    for _name, path in libraries_in_the_index(index_path):
        try:
            db = read_only(path)
            try:
                row = db.execute(
                    "select value from Adobe_variablesTable where name = 'Adobe_DBVersion'"
                ).fetchone()
            finally:
                db.close()
        except sqlite3.Error:
            continue
        if row and row[0] is not None:
            versions.append(str(row[0]))
    return newest_version(versions)


__all__ = [
    "Addition",
    "Folder",
    "KeywordPlan",
    "Word",
    "blocking",
    "build_plan",
    "check_library",
    "choose",
    "folders_of",
    "libraries_in_the_index",
    "newest_version",
    "read_folders",
    "reference_from_index",
    "words_of",
]
