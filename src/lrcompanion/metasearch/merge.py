"""Putting several reduced catalogs into one, so Lightroom has one to open.

The export (see :mod:`.subset`) makes one reduced catalog per source library,
because reducing is *subtraction*: whatever survives was written by Lightroom
itself and is right by construction. Merging is the opposite -- rows from one
catalog transplanted into another -- and it is the riskiest thing in this
project. It is offered as a last, optional step for exactly that reason, and it
only ever touches copies the export made itself.

Two things make it survivable.

**Every id moves.** A Lightroom catalog allocates every ``id_local`` from one
catalog-wide counter, ``Adobe_entityIDCounter``, so ids are unique across all
137 tables rather than per table. Each source is therefore shifted into its own
disjoint, high range -- *including* the one that becomes the base. Nothing is
left at its original value.

That is the whole safety argument. The catalog declares **no foreign keys at
all** (0 of 137 tables in a real library), and which columns are references
cannot be worked out from the values either: 88 integer columns hold nothing
but numbers that are also valid ids, and they include ``rating``,
``fileHeight``, ``dateYear`` and ``isoSpeedRating``, none of which point at
anything. A reference column therefore has to be *named*, and a named list can
be incomplete. With every id shifted, a column this module has not been told
about keeps a low value that now exists nowhere -- so the mistake shows up as a
link that leads nowhere, never as a link that leads somewhere wrong. A
photograph missing a keyword is a nuisance; a photograph carrying somebody
else's keyword is a lie.

**The result is checked against the trusted path.** Reducing one catalog to
A ∪ B and merging the reductions of A and B must produce the same library.
``tests/test_merge.py`` asserts exactly that, table by table, which is what
turns the named list from a guess into something measured.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

import shutil
import sqlite3
from pathlib import Path
from typing import Callable, Dict, List, NamedTuple, Optional, Sequence, Tuple

from ..catalog.db import read_only
from ..logging_setup import get_logger
from .subset import DATA_DIRECTORY_SUFFIX, data_directory, remove_tree

log = get_logger("metasearch.merge")


class MergeError(Exception):
    """The catalogs could not be merged, and nothing was handed over."""


class MaskLossRefused(MergeError):
    """Several sources keep masking data, and only one store can come along.

    Its own class rather than a message an interface has to recognise by its
    words: this is the one refusal a person can overturn, by saying that the
    loss is acceptable. An interface that cannot tell it apart can only
    report it -- which is exactly what the window did, in a log pane, under a
    line saying the export had finished.
    """

    def __init__(
        self,
        message: str,
        carrying: Sequence[Path],
        keeping: Path,
        left_behind: Sequence[MaskedPhoto] = (),
    ):
        super().__init__(message)
        #: The sources, the one whose store would survive first.
        self.carrying = tuple(carrying)
        #: The one whose masks would survive.
        self.keeping = keeping
        #: Every photograph that would lose its masking data, by name.
        self.left_behind = tuple(left_behind)


class Merged(NamedTuple):
    """What came out of a merge."""

    target: Path
    sources: Tuple[Path, ...]
    photographs: int
    #: Per source, how many photographs it contributed.
    contributed: Tuple[Tuple[str, int], ...]
    #: Rows that were folded together because two catalogs held the same
    #: thing -- a root folder, a folder below it, a keyword. Without this a
    #: merged catalog shows the same folder twice, or loses the links to it.
    folded: int
    data_bytes: int = 0
    #: Which library's masking store came along, by name. Empty where none did.
    masks_from: str = ""
    #: Every photograph whose masking data did **not** come across, because it
    #: lives in a library whose store had to stay behind. Named rather than
    #: counted: these are the photographs to look at in Lightroom afterwards.
    masks_left_behind: Tuple[MaskedPhoto, ...] = ()
    #: Where that list was written, so it outlives the window it was shown in.
    masks_report: Optional[Path] = None


class MaskedPhoto(NamedTuple):
    """One photograph that carries masking data, and where it came from."""

    library: str
    file_name: str
    folder: str
    #: Lightroom's own two flags. ``ai`` is the one that needs the blob store:
    #: a subject or sky selection has raster data beside the catalog. ``any``
    #: covers brush, gradient and radial masks too, which live in the
    #: develop settings and travel with the row.
    ai: bool
    any_masks: bool
    capture_time: str = ""

    @property
    def needs_the_store(self) -> bool:
        return self.ai


#: The columns that hold an ``id_local`` of another row.
#:
#: Named, because nothing in the catalog says so: there are no foreign keys,
#: and the values cannot be told apart from ordinary small numbers. Gathered by
#: reading the schema of a real library and confirmed by the equivalence test
#: -- a column missing from here shows up there as a table whose contents
#: differ from the trusted reduction.
#:
#: Anything not listed keeps its old value, which after the shift belongs to no
#: row at all. That is deliberate: see the module docstring.
REFERENCE_COLUMNS = frozenset(
    {
        "image",
        "photo",
        "rootFile",
        "folder",
        "rootFolder",
        "parent",
        "parentId",
        "tag",
        "tag1",
        "tag2",
        "collection",
        "containingCollection",
        "containingFolder",
        "masterImage",
        "stackParent",
        "stack",
        "primaryImage",
        "face",
        "cluster",
        "keyword",
        "import",
        "importId",
        "developSettings",
        "collectionImage",
        "additionalInfoSet",
        "cameraModelRef",
        "cameraSNRef",
        "lensRef",
        "cityRef",
        "countryRef",
        "creatorRef",
        "isoCountryCodeRef",
        "locationRef",
        "stateRef",
        "sourceImage",
        "previousImage",
        "publishedCollection",
        "publishedTo",
        "remoteCollection",
    }
)

#: Tables that describe the catalog rather than what is in it. Transplanting
#: them would give the result two of everything -- two identity plates, two id
#: counters -- so the base catalog's own copy is kept and the others dropped.
CATALOG_WIDE_TABLES = frozenset(
    {
        "Adobe_variablesTable",
        "Adobe_namedIdentityPlate",
    }
)

#: Where each source's ids are moved to. Wide enough that no library comes
#: near it -- a real catalog's counter stood at 7.2 million -- and far enough
#: apart that two sources can never meet.
RANGE_SIZE = 1_000_000_000
RANGE_BASE = 1_000_000_000


def _tables(db: sqlite3.Connection, prefix: str = "main") -> List[str]:
    return [
        row[0]
        for row in db.execute(
            "select name from {p}.sqlite_master where type = 'table'"
            " and name not like 'sqlite_%'".format(p=prefix)
        )
    ]


def _columns(db: sqlite3.Connection, table: str, prefix: str = "main") -> List[str]:
    return [row[1] for row in db.execute('pragma {p}.table_info("{t}")'.format(p=prefix, t=table))]


def shiftable(columns: Sequence[str]) -> List[str]:
    """Which of *columns* hold an id and therefore have to move."""
    return [name for name in columns if name == "id_local" or name in REFERENCE_COLUMNS]


def shift(db: sqlite3.Connection, offset: int, prefix: str = "main") -> int:
    """Move every id in this database by *offset*. Returns how many columns moved.

    Done in descending order so a row never lands on an id another row in the
    same table still holds -- an ``UPDATE`` that collides with itself fails on
    the primary key, and it would fail halfway through.
    """
    moved = 0
    for table in _tables(db, prefix):
        columns = shiftable(_columns(db, table, prefix))
        if not columns:
            continue
        # Only where the value really is an integer. A name can be wrong in
        # both directions, and this is the direction that destroys data:
        # ``AgSpecialSourceContent.owningModule`` is named like a reference and
        # holds ``com.adobe.ag.library.filter``. SQLite adds a number to text
        # by calling the text zero, so every row would have come out as the
        # offset itself -- silently, but for a unique index that happened to
        # catch it on one table of the four holding that column.
        assignments = ", ".join(
            '"{c}" = case when typeof("{c}") = \'integer\' then "{c}" + {o} else "{c}" end'.format(
                c=name, o=int(offset)
            )
            for name in columns
        )
        where = " or ".join("typeof(\"{c}\") = 'integer'".format(c=name) for name in columns)
        db.execute(
            'update "{p}"."{t}" set {a} where {w}'.format(p=prefix, t=table, a=assignments, w=where)
        )
        moved += len(columns)
    return moved


def _root_folders(db: sqlite3.Connection, prefix: str = "main") -> Dict[str, int]:
    return {
        str(row[1]): int(row[0])
        for row in db.execute(
            'select id_local, absolutePath from "{p}".AgLibraryRootFolder'.format(p=prefix)
        )
    }


#: Lightroom interns repeated strings -- camera models, lenses, serial
#: numbers, IPTC places -- into small tables of ``(id_local, searchIndex,
#: value)`` and refers to them by id. They carry **no unique index**, confirmed
#: on a real catalog, so nothing stops two of them meaning "EF 50mm" after a
#: merge. Their natural key is the value itself, which is what they are for.
INTERNED_PREFIXES = ("AgInternedExif", "AgInternedIptc")

#: How large a table may be before the whole-row comparison is skipped. That
#: comparison joins on every column and has no index to help it, which on a
#: real library cost 77 seconds -- nearly all of it in two tables of face data
#: and keyword co-occurrences. Those hold derived data that the reduction
#: already leaves orphaned in the trusted path too, so duplicating it costs a
#: little space and nothing else. What the limit protects is what a person
#: actually sees: collections, import sessions, interned camera and lens
#: names, all of which are small.
WHOLE_ROW_LIMIT = 5_000


def _natural_keys(db: sqlite3.Connection, table: str, prefix: str) -> List[List[str]]:
    """Keys that identify a row even where the schema does not say so.

    Two: an interned string is its value, and -- generally -- **a row that
    agrees with another in every column but its own id is the same row**.

    The second one carries most of the weight. Nine tables of a real catalog
    are not thinned by the reduction at all, because nothing in them names a
    photograph: the collections, the import sessions, the face clusters, the
    keyword co-occurrences. Each reduced copy therefore holds the library's
    whole set of them, and a merge without this rule produces exactly two of
    everything -- 32 collections where there are 16.

    It is safe precisely because the ids have already moved. A row that still
    matches another in every remaining column, references included, is the
    same row; one that refers to a different photograph differs in that column
    and is left alone.
    """
    columns = _columns(db, table, prefix)
    keys = []
    if table.startswith(INTERNED_PREFIXES) and "value" in columns:
        keys.append(["value"])
    # A collection is the same collection in both libraries even though each
    # one counted a different number of photographs into it -- and Lightroom's
    # built-in smart collections ("Fünf Sterne", "Letzter Monat") are in every
    # catalog there is. Folding on the whole row keeps both, and the merged
    # catalog shows each of them twice, which is the first thing a person
    # notices.
    #
    # Not ``genealogy``: it spells the hierarchy out in ids (``/211/213``
    # against ``/210/212`` for the same collection in two catalogs), so it can
    # never match across them. What identifies one is its name, what made it,
    # and what it hangs under -- and the last of those folds first, which is
    # why the loop around this runs to a fixed point.
    if "imageCount" in columns:
        # Both keys, not the first that fits: the parent-aware one folds a
        # collection whose set has already folded, and the other one catches
        # the rest. Lightroom's built-ins hang under a group node that never
        # folds on its own, so without the second key nothing does.
        #
        # It means two collections with the same name and the same creator
        # are treated as one. That is what somebody merging two libraries
        # that both contain "Fünf Sterne" is asking for.
        for identifying in (["name", "creationId", "parent"], ["name", "creationId"]):
            if set(identifying) <= set(columns):
                keys.append(identifying)
    return keys


def _whole_row_key(db: sqlite3.Connection, table: str, prefix: str) -> List[List[str]]:
    """The last resort: a row that agrees with another in every column but its
    own id is the same row.

    Kept apart from the keys above because it is the expensive one -- it joins
    on every column with no index to help -- and because it only ever finds
    anything on the first pass. The cheap keys have to run in every round: a
    collection folds only once its parent has, and its parent folds only once
    *its* parent has.
    """
    rows = db.execute('select count(*) from "{p}"."{t}"'.format(p=prefix, t=table)).fetchone()[0]
    if not rows or rows > WHOLE_ROW_LIMIT:
        return []
    rest = [
        name
        for name in columns_of(db, table, prefix)
        if name != "id_local" and not _holds_blobs(db, table, name, prefix)
    ]
    return [rest] if rest else []


def columns_of(db: sqlite3.Connection, table: str, prefix: str = "main") -> List[str]:
    return _columns(db, table, prefix)


def _holds_blobs(db: sqlite3.Connection, table: str, column: str, prefix: str) -> bool:
    row = db.execute(
        'select 1 from "{p}"."{t}" where typeof("{c}") = \'blob\' limit 1'.format(
            p=prefix, t=table, c=column
        )
    ).fetchone()
    return row is not None


def _unique_keys(db: sqlite3.Connection, table: str, prefix: str) -> List[List[str]]:
    """The unique indexes on *table*, as lists of column names.

    These are what makes a naive merge wrong. Two libraries on one drive name
    the same root folder and the same folders below it, and Lightroom puts a
    unique index on both -- so an ``insert or ignore`` silently drops the
    incoming row and every reference to it is left pointing at nothing.
    """
    keys = []
    for row in db.execute('pragma "{p}".index_list("{t}")'.format(p=prefix, t=table)):
        if not row[2]:  # not unique
            continue
        columns = [
            entry[2]
            for entry in db.execute('pragma "{p}".index_info("{n}")'.format(p=prefix, n=row[1]))
        ]
        if columns and all(column for column in columns):
            keys.append(list(columns))
    return keys


def _fold_duplicates(db: sqlite3.Connection, prefix: str) -> int:
    """Merge rows the base already has, instead of dropping them.

    A row in the incoming catalog whose unique key matches one in the base --
    the same root folder, the same folder below it, the same keyword -- is not
    a second thing. Its id is rewritten to the base's id everywhere it is
    referred to, and the duplicate row is dropped.

    Repeated to a fixed point, because folding a root folder makes the folders
    below it collide in turn, and folding those makes their files collide.
    Every id in a catalog is unique across all tables, which is what lets one
    flat mapping stand for all of it.
    """
    base_tables = set(_tables(db, "main"))
    folded = 0
    for round_number in range(12):
        mapping: Dict[int, int] = {}
        for table in _tables(db, prefix):
            if table not in base_tables or table in CATALOG_WIDE_TABLES:
                continue
            if not db.execute(
                'select 1 from "{p}"."{t}" limit 1'.format(p=prefix, t=table)
            ).fetchone():
                continue
            here = set(_columns(db, table, "main"))
            if "id_local" not in _columns(db, table, prefix):
                # Folding means rewriting references to a row's id. A table
                # without one holds no rows anything can refer to, so there is
                # nothing to fold -- and a real catalog has such tables.
                continue
            # The whole-row comparison is the expensive one -- it joins big
            # tables on every column -- and it only ever finds anything on the
            # first pass, because what it folds does not depend on the folds
            # before it. Repeating it cost 100 seconds on a real library where
            # one pass costs two.
            keys = _unique_keys(db, table, prefix) + _natural_keys(db, table, prefix)
            if round_number == 0:
                keys = keys + _whole_row_key(db, table, prefix)
            for key in keys:
                if not set(key) <= here or "id_local" in key:
                    continue
                on = " and ".join('m."{c}" is i."{c}"'.format(c=c) for c in key)
                for incoming, existing in db.execute(
                    'select i.id_local, m.id_local from "{p}"."{t}" i'
                    ' join main."{t}" m on {on}'.format(p=prefix, t=table, on=on)
                ).fetchall():
                    if incoming is not None and existing is not None and incoming != existing:
                        mapping[int(incoming)] = int(existing)
        if not mapping:
            break
        _apply_mapping(db, prefix, mapping)
        folded += len(mapping)
    return folded


def _apply_mapping(db: sqlite3.Connection, prefix: str, mapping: Dict[int, int]) -> None:
    """Rewrite every reference to a folded row, then drop the duplicates."""
    db.execute("drop table if exists temp._fold")
    db.execute("create temporary table _fold (old integer primary key, new integer not null)")
    db.executemany(
        "insert or replace into temp._fold (old, new) values (?, ?)",
        [(int(old), int(new)) for old, new in mapping.items()],
    )
    for table in _tables(db, prefix):
        # Most of a catalog's 137 tables are empty in a reduced copy, and each
        # statement below is a scan. Asking first turned a two-minute merge
        # into a five-second one.
        if not db.execute('select 1 from "{p}"."{t}" limit 1'.format(p=prefix, t=table)).fetchone():
            continue
        for column in _columns(db, table, prefix):
            if column == "id_local" or column not in REFERENCE_COLUMNS:
                continue
            _rewrite(db, prefix, table, column)
        if "id_local" in _columns(db, table, prefix):
            db.execute(
                'delete from "{p}"."{t}" where id_local in (select old from temp._fold)'.format(
                    p=prefix, t=table
                )
            )
    db.execute("drop table temp._fold")


def _rewrite(db: sqlite3.Connection, prefix: str, table: str, column: str) -> None:
    """Point one reference column at the folded row, duplicates and all.

    Two collections that become one take their bookkeeping with them -- one
    change counter per collection, one sort order per album -- and a table
    with a UNIQUE index on that column then has two rows where one is allowed.
    ``UNIQUE constraint failed: AgLibraryCollectionChangeCounter.collection``,
    which is where Andreas's four libraries stopped.

    The extra row is dropped, and only ever where the index would have refused
    it anyway: the column has to be a unique key of its own, and one row per
    value survives. Anything else is re-raised -- a constraint this does not
    understand is not one to paper over.
    """
    update = (
        'update "{p}"."{t}" set "{c}" ='
        ' coalesce((select new from temp._fold where old = "{c}"), "{c}")'
        ' where "{c}" in (select old from temp._fold)'.format(p=prefix, t=table, c=column)
    )
    try:
        db.execute(update)
        return
    except sqlite3.IntegrityError as error:
        if [column] not in _unique_keys(db, table, prefix):
            raise
        log.info("Folding %s.%s: %s", table, column, error)
    db.execute(
        'delete from "{p}"."{t}" where rowid not in ('
        ' select min(rowid) from "{p}"."{t}"'
        ' group by coalesce((select new from temp._fold where old = "{c}"), "{c}"))'.format(
            p=prefix, t=table, c=column
        )
    )
    db.execute(update)


def _copy_rows(db: sqlite3.Connection, prefix: str, progress=None) -> None:
    """Insert every row of the attached catalog into the base."""
    base_tables = set(_tables(db, "main"))
    for table in _tables(db, prefix):
        if table not in base_tables or table in CATALOG_WIDE_TABLES:
            continue
        columns = [c for c in _columns(db, table, prefix) if c in set(_columns(db, table, "main"))]
        if not columns:
            continue
        if progress:
            progress("merging {t}".format(t=table))
        names = ", ".join('"{c}"'.format(c=c) for c in columns)
        db.execute(
            'insert or ignore into main."{t}" ({n}) select {n} from "{p}"."{t}"'.format(
                t=table, n=names, p=prefix
            )
        )


def _counter(db: sqlite3.Connection) -> float:
    row = db.execute(
        "select value from main.Adobe_variablesTable where name = 'Adobe_entityIDCounter'"
    ).fetchone()
    return float(row[0]) if row else 0.0


def _set_counter(db: sqlite3.Connection, value: int) -> None:
    """Advance the catalog's id counter past everything now in it.

    Stored as a REAL. Writing it as TEXT is what made Lightroom repair a
    migrated catalog over and over in r1.0.5, so the type is forced here and
    checked afterwards.

    Written rather than only updated. An UPDATE that matches no row succeeds
    and changes nothing, and a catalog without the row then came out with a
    counter of zero -- caught by :func:`verify`, but only after the whole
    merge had run.
    """
    import uuid as _uuid

    there = db.execute(
        "select count(*) from main.Adobe_variablesTable where name = 'Adobe_entityIDCounter'"
    ).fetchone()[0]
    if not there:
        log.warning("The merged catalog had no id counter; writing one")
        db.execute(
            "insert into main.Adobe_variablesTable (id_local, id_global, name, value)"
            " values (?, ?, 'Adobe_entityIDCounter', cast(0 as real))",
            (int(value), str(_uuid.uuid4()).upper()),
        )
        # The row it just wrote is itself an id, so what "above everything in
        # it" means has changed. Ask again rather than add one and hope.
        value = highest_id(db) + 1
    db.execute(
        "update main.Adobe_variablesTable set value = cast(? as real)"
        " where name = 'Adobe_entityIDCounter'",
        (float(value),),
    )
    kind = db.execute(
        "select typeof(value) from main.Adobe_variablesTable where name = 'Adobe_entityIDCounter'"
    ).fetchone()
    if kind and kind[0] != "real":  # pragma: no cover - defended, never seen
        raise MergeError("the id counter came out as {k}, not real".format(k=kind[0]))


def highest_id(db: sqlite3.Connection, prefix: str = "main") -> int:
    highest = 0
    for table in _tables(db, prefix):
        if "id_local" not in _columns(db, table, prefix):
            continue
        row = db.execute(
            'select max(id_local) from "{p}"."{t}"'.format(p=prefix, t=table)
        ).fetchone()
        if row and row[0] is not None:
            highest = max(highest, int(row[0]))
    return highest


def verify(target: Path, expected_photographs: int) -> None:
    """Refuse to hand over a catalog that cannot be shown to be sound."""
    db = sqlite3.connect(str(target))
    try:
        integrity = db.execute("pragma integrity_check").fetchone()[0]
        if integrity != "ok":
            raise MergeError(
                "the merged catalog fails its integrity check: {i}".format(i=integrity)
            )
        photographs = int(db.execute("select count(*) from Adobe_images").fetchone()[0])
        if photographs != expected_photographs:
            raise MergeError(
                "the merged catalog holds {h} photographs, not the {e} that went in".format(
                    h=photographs, e=expected_photographs
                )
            )
        # Every photograph must still reach a file, a folder and a root folder.
        # This is the check that a missed reference column trips: after the
        # shift its value belongs to no row, so the join finds nothing.
        orphans = int(
            db.execute(
                "select count(*) from Adobe_images i"
                " left join AgLibraryFile f on f.id_local = i.rootFile"
                " left join AgLibraryFolder fo on fo.id_local = f.folder"
                " left join AgLibraryRootFolder rf on rf.id_local = fo.rootFolder"
                " where i.rootFile is not null and"
                " (f.id_local is null or fo.id_local is null or rf.id_local is null)"
            ).fetchone()[0]
        )
        if orphans:
            raise MergeError(
                "{n} photograph(s) in the merged catalog reach no file on disk".format(n=orphans)
            )
        counter = _counter(db)
        top = highest_id(db)
        if counter <= top:
            raise MergeError(
                "the id counter ({c:.0f}) is not above the highest id ({t})".format(
                    c=counter, t=top
                )
            )
    finally:
        db.close()


def schema_version(catalog: Path) -> str:
    """What Lightroom version last wrote this catalog, as the catalog says.

    ``Adobe_DBVersion``, which a real collection shows in two spellings --
    ``18.0.0`` from one Lightroom and ``1504001`` from another -- so it is
    compared as the string it is rather than parsed into numbers that would
    have to mean the same thing.
    """
    db = read_only(catalog)
    try:
        row = db.execute(
            "select value from Adobe_variablesTable where name = 'Adobe_DBVersion'"
        ).fetchone()
        return str(row[0]) if row and row[0] is not None else ""
    except sqlite3.Error:  # pragma: no cover - a catalog that cannot be read
        return ""
    finally:
        db.close()


def _same_schema(sources: Sequence[Path]) -> None:
    """Refuse to merge catalogs Lightroom has not brought to the same version.

    Andreas raised this before it could bite: his own nine libraries stand at
    **three** different versions, because Lightroom upgrades a catalog when it
    first opens it and a library not opened since is left where it was.

    Transplanting rows between two such catalogs does not fail loudly. The
    columns are matched by name, so whatever the newer schema has and the
    older one does not is simply dropped -- quietly, and only for the
    photographs that came from the wrong side. Refusing is the only honest
    answer, and the remedy is one a person can act on: open the older library
    in Lightroom once, which upgrades it, then read it in again.
    """
    versions = {}
    for source in sources:
        versions.setdefault(schema_version(source), []).append(source.name)
    if len(versions) > 1:
        described = "; ".join(
            "{v}: {n}".format(v=version or "unknown", n=", ".join(sorted(names)))
            for version, names in sorted(versions.items())
        )
        raise MergeError(
            "these catalogs were written by different Lightroom versions and cannot be "
            "merged ({d}). Open the older one(s) in Lightroom once -- that upgrades "
            "them -- then read them in again.".format(d=described)
        )


def merge(
    sources: Sequence[Path],
    target: Path,
    progress: Optional[Callable[[str], None]] = None,
    with_data: bool = True,
    accept_mask_loss: bool = False,
) -> Merged:
    """Put every catalog in *sources* into one new catalog at *target*.

    The sources are the export's own reduced copies and are **only read**:
    each one is copied to a scratch file beside the target before its ids are
    shifted, because shifting and folding are writes and they used to be made
    into the source itself. Nothing is handed over that does not pass
    :func:`verify`.
    """
    paths = [Path(p) for p in sources]
    if not paths:
        raise MergeError("nothing to merge")
    for source in paths:
        if not source.exists():
            raise MergeError("catalog not found: {p}".format(p=source))
    _same_schema(paths)
    # The library whose masking data survives goes first, because only one
    # store can come along (see ``_copy_mask_store``). Largest first, so the
    # opt-out below loses as little as it can.
    left_behind: List[MaskedPhoto] = []
    if with_data:
        paths, masked = _store_to_keep(paths)
        # What is actually lost: the masked photographs of every library whose
        # store stays behind. Not "libraries that have a store" -- a library
        # can keep five gigabytes for photographs that are not in this export
        # at all, and lose nothing by staying behind.
        for source in paths[1:]:
            left_behind.extend(masked[str(source)])
        losing_ai = [photo for photo in left_behind if photo.ai]
        if losing_ai and not accept_mask_loss:
            libraries = sorted({photo.library for photo in losing_ai})
            raise MaskLossRefused(
                "{n} photograph(s) in {c} carry AI masking data that cannot come "
                "along: only one library's store can, and that is {k}'s. Merging "
                "anyway hands over a catalog that opens and whose masks for those "
                "photographs are gone. Say so deliberately to accept it -- the list "
                "of photographs is written beside the result -- or export and merge "
                "in groups with masks in only one library each.".format(
                    n=len(losing_ai),
                    c=", ".join(libraries),
                    k=paths[0].stem,
                ),
                paths,
                paths[0],
                tuple(left_behind),
            )
    target = Path(target)
    if target.exists():
        raise MergeError("refusing to overwrite {p}".format(p=target))
    if data_directory(target).exists():
        raise MergeError("refusing to overwrite {p}".format(p=data_directory(target)))

    target.parent.mkdir(parents=True, exist_ok=True)
    if progress:
        progress("starting from {n}".format(n=paths[0].name))
    shutil.copy2(str(paths[0]), str(target))

    contributed: List[Tuple[str, int]] = []
    folded = 0
    db = sqlite3.connect(str(target))
    # Autocommit. Python's sqlite3 opens a transaction of its own on the first
    # UPDATE, and a write to a database attached *after* that transaction
    # began comes back as "database incoming is locked" -- while VACUUM refuses
    # to run inside one at all. Both are managed here rather than worked
    # around: every statement stands on its own, and a failure deletes the
    # half-built catalog.
    db.isolation_level = None
    try:
        db.execute("pragma foreign_keys = off")
        db.execute("pragma wal_checkpoint(truncate)")

        # The base moves too. Leaving it where it is would mean a reference
        # this module does not know about still points at a real row -- at the
        # wrong one -- instead of at nothing. See the module docstring.
        shift(db, RANGE_BASE)
        contributed.append((paths[0].name, _photographs(db)))

        for number, source in enumerate(paths[1:], start=1):
            if progress:
                progress("adding {n}".format(n=source.name))
            prefix = "incoming"
            # A scratch copy, not the source itself. Shifting and folding are
            # writes, and they were being made *into the catalog being read*:
            # a merge left its sources with shifted ids and one of them
            # without its id counter, so running it a second time built a
            # catalog that failed its own verification. The copies are small
            # -- the catalog only, never the blob store beside it.
            scratch = target.with_name("{t}.incoming-{n}.lrcat".format(t=target.stem, n=number))
            scratch.unlink(missing_ok=True)
            shutil.copy2(str(source), str(scratch))
            db.execute("attach database ? as {p}".format(p=prefix), (str(scratch),))
            try:
                shift(db, RANGE_BASE + number * RANGE_SIZE, prefix)
                folded += _fold_duplicates(db, prefix)
                added = _photographs(db, prefix)
                _copy_rows(db, prefix, progress)
                contributed.append((source.name, added))
            finally:
                db.execute("detach database {p}".format(p=prefix))
                for leftover in ("", "-wal", "-shm"):
                    scratch.with_name(scratch.name + leftover).unlink(missing_ok=True)

        _set_counter(db, highest_id(db) + 1)
        db.commit()
        if progress:
            progress("compacting")
        db.execute("vacuum")
        db.commit()
        db.execute("pragma journal_mode = delete")
    except Exception as exc:  # noqa: BLE001 - a half-merged catalog helps nobody
        db.close()
        target.unlink(missing_ok=True)
        _discard(data_directory(target))
        if isinstance(exc, MergeError):
            raise
        raise MergeError("could not merge: {e}".format(e=exc)) from exc
    finally:
        try:
            db.close()
        except Exception:  # noqa: BLE001 - already closed on the error path
            pass
    for suffix in ("-wal", "-shm"):
        target.with_name(target.name + suffix).unlink(missing_ok=True)

    total = sum(count for _name, count in contributed)
    try:
        verify(target, total)
    except MergeError:
        # Never hand over a catalog that cannot be shown to be sound.
        target.unlink(missing_ok=True)
        _discard(data_directory(target))
        raise

    data_bytes = _copy_mask_store(paths[0], target) if with_data else 0
    report = write_mask_report(target, left_behind, paths[0].stem) if left_behind else None
    log.info("Merged %d catalogs into %s: %d photographs", len(paths), target, total)
    return Merged(
        target,
        tuple(paths),
        total,
        tuple(contributed),
        folded,
        data_bytes,
        paths[0].stem if data_bytes else "",
        tuple(left_behind),
        report,
    )


#: What the list of photographs whose masks stayed behind is called. Beside
#: the merged catalog, because that is where somebody will be looking.
MASK_REPORT_SUFFIX = "-masks-left-behind.csv"


def write_mask_report(
    target: Path, left_behind: Sequence[MaskedPhoto], keeping: str = ""
) -> Optional[Path]:
    """Write down which photographs lost their masking data, and where they are.

    A list in a log pane is gone the moment the window closes, and this is a
    list somebody works through in Lightroom afterwards -- so it goes in a file
    beside the catalog it belongs to. CSV, because the next thing anybody does
    with it is sort it.

    ``kind`` tells the two apart: an AI mask keeps its raster data beside the
    catalog and is genuinely gone, while a brush, gradient or radial mask lives
    in the develop settings and came across with the row. Both are listed,
    because a photograph with both is worth looking at either way, and a
    photograph is not the place to be economical with the truth.
    """
    target = Path(target)
    if not left_behind:
        return None
    path = target.with_name(target.stem + MASK_REPORT_SUFFIX)
    lines = ["library,file,folder,kind,capture_time"]
    for photo in sorted(left_behind, key=lambda p: (p.library, p.folder, p.file_name)):
        kind = (
            "AI mask (recompute in Lightroom: Update AI Settings)"
            if photo.ai
            else "local adjustment (kept)"
        )
        row = (photo.library, photo.file_name, photo.folder, kind, photo.capture_time)
        lines.append(",".join('"{v}"'.format(v=str(value).replace('"', '""')) for value in row))
    lines.append("")
    lines.append(
        '"# The masking store of {k} came along; these photographs are from the others."'.format(
            k=keeping or "one library"
        )
    )
    try:
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    except OSError as exc:  # pragma: no cover - a full or read-only disk
        log.warning("Could not write %s: %s", path, exc)
        return None
    log.info("Wrote %s: %d photograph(s) whose masks stayed behind", path, len(left_behind))
    return path


def _photographs(db: sqlite3.Connection, prefix: str = "main") -> int:
    return int(db.execute('select count(*) from "{p}".Adobe_images'.format(p=prefix)).fetchone()[0])


#: What actually holds a mask inside a ``.lrcat-data`` store. The rest of it
#: -- CURRENT, LOCK, LOG, MANIFEST, OPTIONS, the .sst index files -- is
#: RocksDB's own bookkeeping, and a library that has never had a mask still
#: has all of that. A real one measured 36 files and not one blob.
MASK_BLOB_SUFFIX = ".blob"


def mask_store_size(catalog: Path) -> int:
    """How many bytes of actual masking data sit beside *catalog*.

    Blobs only: a store with none of them carries nothing, however many
    housekeeping files it has, and must not stand in the way of a merge.
    """
    directory = data_directory(catalog)
    if not directory.is_dir():
        return 0
    total = 0
    for item in directory.rglob("*" + MASK_BLOB_SUFFIX):
        try:
            if item.is_file():
                total += item.stat().st_size
        except OSError:  # pragma: no cover - a file that vanished mid-walk
            continue
    return total


def _discard(directory: Path) -> None:
    """Remove a half-written store while another error is on its way up.

    Never raises: the caller is already reporting something worse. Goes
    through :func:`subset.remove_tree`, which survives macOS removing an
    ``._X`` companion out from under a directory walk on exFAT.
    """
    try:
        remove_tree(directory)
    except Exception:  # noqa: BLE001 - the report on its way up matters more
        log.warning("Could not clean up %s", directory)


def merged_file_name(name: str) -> str:
    """What a merged catalog is called, given what somebody typed.

    Here rather than in each caller: three of them appended ``.lrcat`` on
    their own, and a window that warns about a file it is going to overwrite
    has to arrive at exactly the same name as the code that writes it.
    """
    name = name.strip()
    return name if name.lower().endswith(".lrcat") else name + ".lrcat"


def with_masks(sources: Sequence[Path]) -> List[Path]:
    """Which of *sources* carry a ``.lrcat-data`` store of their own."""
    return [source for source in sources if mask_store_size(source) > 0]


def masked_photographs(catalog: Path) -> List[MaskedPhoto]:
    """Every photograph in *catalog* that carries masking data.

    Asked of the catalog rather than of the store, because the store cannot
    say which photograph a blob belongs to and the catalog can. The two flags
    are Lightroom's own: ``hasAIMasks`` for a subject or sky selection, whose
    raster data sits beside the catalog, and ``hasMasks`` for any local
    adjustment at all -- a brush stroke lives in the develop settings and
    travels with the row, so it is reported but not lost.

    An older schema that has neither column answers "none", which is honest:
    a library Lightroom never wrote AI masks into has none to lose.
    """
    catalog = Path(catalog)
    if not catalog.is_file():
        return []
    db = None
    try:
        db = read_only(catalog)
        columns = {row[1] for row in db.execute("pragma table_info(Adobe_imageDevelopSettings)")}
        if "hasAIMasks" not in columns and "hasMasks" not in columns:
            return []
        ai = "coalesce(d.hasAIMasks, 0)" if "hasAIMasks" in columns else "0"
        any_masks = "coalesce(d.hasMasks, 0)" if "hasMasks" in columns else "0"
        rows = db.execute(
            "select f.idx_filename, rf.absolutePath || fo.pathFromRoot, {a}, {m}, i.captureTime"
            " from Adobe_imageDevelopSettings d"
            " join Adobe_images i on i.id_local = d.image"
            " join AgLibraryFile f on f.id_local = i.rootFile"
            " join AgLibraryFolder fo on fo.id_local = f.folder"
            " join AgLibraryRootFolder rf on rf.id_local = fo.rootFolder"
            " where {a} = 1 or {m} = 1"
            " order by 2, 1".format(a=ai, m=any_masks)
        ).fetchall()
    except sqlite3.Error as error:
        log.warning("Could not ask %s about its masks: %s", catalog.name, error)
        return []
    finally:
        if db is not None:
            db.close()
    stem = catalog.stem
    return [
        MaskedPhoto(stem, str(r[0] or ""), str(r[1] or ""), bool(r[2]), bool(r[3]), str(r[4] or ""))
        for r in rows
    ]


def _store_to_keep(sources: Sequence[Path]) -> Tuple[List[Path], Dict[str, List[MaskedPhoto]]]:
    """Order the sources so the most masking data survives, and say what will not.

    The first cut kept the **largest** store, which sounds right and was not:
    in Andreas's own export the largest belonged to a library whose fourteen
    selected photographs had no masks at all, while the one library with
    masked photographs in the selection had its store dropped. What matters is
    how many of the photographs *being merged* carry masks, not how much data
    the library keeps for the thousands that are staying behind.
    """
    masked = {str(source): masked_photographs(source) for source in sources}

    def rank(source: Path) -> tuple:
        # A store that is not there cannot be carried, whatever it holds.
        return (
            1 if mask_store_size(source) else 0,
            sum(1 for photo in masked[str(source)] if photo.ai),
            len(masked[str(source)]),
            mask_store_size(source),
        )

    return sorted(sources, key=rank, reverse=True), masked


def _copy_mask_store(base: Path, target: Path) -> int:
    """Carry **one** catalog's masking data across, whole.

    Two of them cannot be combined, and this is not a limitation of the code.
    ``.lrcat-data`` is a RocksDB store: ``CURRENT`` names a ``MANIFEST`` which
    lists the ``.sst`` and ``.blob`` files that belong to the database.
    Copying another store's files in beside them adds nothing, because that
    manifest has never heard of them -- and the two stores' file names collide
    anyway (``CURRENT``, ``IDENTITY``, ``LOCK``, ``LOG`` are in both).

    The first attempt here did copy file by file, skipping names already
    taken. It would have produced a catalog that opens, shows every
    photograph, and has quietly lost every AI mask from the second library
    onwards -- found because Andreas asked for a test with AI-edited
    photographs in it.
    """
    origin = data_directory(base)
    if not origin.is_dir():
        return 0
    destination = data_directory(target)
    shutil.copytree(str(origin), str(destination), dirs_exist_ok=True)
    return mask_store_size(target)


__all__ = [
    "DATA_DIRECTORY_SUFFIX",
    "MaskLossRefused",
    "MergeError",
    "Merged",
    "REFERENCE_COLUMNS",
    "mask_store_size",
    "MaskedPhoto",
    "masked_photographs",
    "merge",
    "merged_file_name",
    "write_mask_report",
    "schema_version",
    "shift",
    "shiftable",
    "verify",
    "with_masks",
]
