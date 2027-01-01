"""The index file itself: what it holds and how to put things in it.

One SQLite file, three layers -- drives, the catalogs on them, and the photos
in those. It is a *snapshot*: every catalog row carries the moment it was read,
because an index that cannot say how old it is claims a currency it does not
have.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Iterable, NamedTuple, Optional

from ..logging_setup import get_logger
from ..preferences import index_file
from . import default_index_path
from .volumes import Volume

log = get_logger("metasearch.store")

#: Bumped when a column changes meaning. An older file is refused rather than
#: misread -- the alternative is answers that are quietly wrong. *Adding* a
#: column does not bump it: the migration below adds it, the old rows say
#: "not known" rather than something wrong, and an index built while the
#: drives were attached keeps working.
INDEX_VERSION = 1

#: How much a scan reads. Raised whenever a revision starts reading something
#: new out of a catalog, and written onto every catalog row it reads, so the
#: index can tell a library read today from one read before the new columns
#: existed.
#:
#: 1 -- up to r28.0.0.
#: 2 -- r29.0.0: the flag, whether the photograph was edited, and the whole
#:      keyword hierarchy rather than the leaf name alone.
#: 3 -- r41.0.0: which kinds of mask a photograph carries, and which other
#:      edits -- retouching, a crop, black and white. See ``edits.py``.
DETAIL = 3

SCHEMA = """
create table if not exists meta (
    key   text primary key,
    value text
);

create table if not exists volumes (
    identity     text primary key,
    kind         text not null,          -- 'uuid' or 'fingerprint'
    label        text,
    mount        text,
    filesystem   text,
    total_bytes  integer,
    last_seen    text,
    is_backup    integer default 0       -- set by the operator, never guessed
);

create table if not exists catalogs (
    id             integer primary key,
    volume         text not null references volumes(identity),
    relative_path  text not null,        -- below the mount point, so it survives remounting
    full_path      text not null,        -- as seen when last read, for the human
    name           text not null,
    fingerprint    text,                 -- identifies a copy of the same catalog
    images         integer default 0,
    keywords       integer default 0,
    schema_version text,
    last_read      text,
    -- How much this catalog was read for. Raised whenever a revision starts
    -- reading something new, so an index built while the drives were attached
    -- keeps working and can *say* what it does not know, instead of being
    -- thrown away over two columns. See ``scan.DETAIL``.
    detail         integer default 1,
    superseded_by  integer references catalogs(id),
    note           text,
    unique (volume, relative_path)
);

create table if not exists photos (
    id            integer primary key,
    catalog       integer not null references catalogs(id) on delete cascade,
    local_id      integer not null,      -- Adobe_images.id_local, to address it later
    uuid          text,                  -- Adobe_images.id_global
    folder        text,
    base_name     text,
    extension     text,
    capture_time  text,
    camera        text,
    lens          text,
    iso           integer,
    focal_length  real,
    aperture      real,                  -- f-number, already converted from APEX
    shutter       real,                  -- seconds, already converted from APEX
    width         integer,
    height        integer,
    file_format   text,
    rating        integer,
    color_label   text,
    latitude      real,
    longitude     real,
    is_copy       integer default 0,     -- a virtual copy
    sameness      text,                  -- the key two identical photographs share
    has_ai_masks  integer default 0,     -- Adobe_imageDevelopSettings.hasAIMasks
    has_masks     integer default 0,     -- Adobe_imageDevelopSettings.hasMasks (any kind)
    -- Null in all three of these means *not known*, not "no": a catalog read
    -- by a revision before r29.0.0, or one whose Lightroom did not keep the
    -- column. Counting an unknown as a zero would report every photograph in
    -- an older index as unflagged and untouched, which is a lie told
    -- confidently. ``catalogs.detail`` says which is the case.
    pick          integer,               -- -1 rejected, 0 unflagged, 1 picked
    edited        integer,               -- 1 edited, 0 untouched
    -- Sets written ",a,b,", ',' for read-and-found-none, null for not known
    -- (read before r41.0.0). See ``edits.py``.
    mask_kinds    text,
    edit_aspects  text
);

create table if not exists photo_keywords (
    photo   integer not null references photos(id) on delete cascade,
    keyword text not null,
    -- The whole hierarchy, "Nature|Animals|Bird", separated the way
    -- Lightroom's own XMP export separates it. Null where not known.
    path    text
);

create table if not exists catalog_sample (
    catalog integer not null references catalogs(id) on delete cascade,
    uuid    text not null
);

-- Curation: the index's own opinion about its own photographs, kept apart from
-- anything read out of a catalog. None of this is written back to Lightroom.

create table if not exists marks (
    photo   integer not null references photos(id) on delete cascade,
    label   text not null,      -- freely named, e.g. 'pick', 'reject', a colour
    created text not null,
    primary key (photo, label)
);

create table if not exists filter_sets (
    id      integer primary key,
    name    text not null unique,
    filter  text not null,      -- a query.Filter, serialised as JSON
    created text not null,
    updated text not null
);

create table if not exists groups (
    id      integer primary key,
    name    text not null unique,
    created text not null
);

-- Curation waiting to be re-attached. A photograph's row id is the index's
-- own and changes whenever its catalog is read again; Lightroom's id_global
-- does not. So before a catalog is forgotten, what was marked and grouped is
-- written down by that stable id, and re-attached once the photographs come
-- back. Until r30.0.0 re-reading a library silently deleted every mark and
-- group membership in it -- the rows simply cascaded away with the photos.
create table if not exists curation_stash (
    uuid    text not null,
    kind    text not null,      -- 'mark' or 'group'
    value   text not null,      -- the label, or the group's id
    created text not null,
    primary key (uuid, kind, value)
);

create table if not exists group_photos (
    group_id integer not null references groups(id) on delete cascade,
    photo    integer not null references photos(id) on delete cascade,
    primary key (group_id, photo)
);

"""

#: Made after the migration below, never with the tables.
#:
#: An index names a column, and a column added by a later revision does not
#: exist yet in a file written by an earlier one -- so creating the two in one
#: script fails on exactly the files the migration is there to rescue.
INDEXES = """
create index if not exists sample_by_uuid    on catalog_sample(uuid);
create index if not exists sample_by_catalog on catalog_sample(catalog);
create index if not exists photos_by_catalog  on photos(catalog);
create index if not exists photos_by_sameness on photos(sameness);
create index if not exists photos_by_name     on photos(base_name);
create index if not exists photos_by_capture  on photos(capture_time);
create index if not exists photos_by_camera   on photos(camera);
create index if not exists keywords_by_name   on photo_keywords(keyword);
create index if not exists keywords_by_path   on photo_keywords(path);
create index if not exists photos_by_pick     on photos(pick);
create index if not exists keywords_by_photo  on photo_keywords(photo);
create index if not exists marks_by_photo     on marks(photo);
create index if not exists marks_by_label     on marks(label);
create index if not exists group_photos_by_group on group_photos(group_id);
create index if not exists group_photos_by_photo on group_photos(photo);
"""


class IndexError_(Exception):
    """The index file cannot be used as it is."""


class CatalogRow(NamedTuple):
    id: int
    volume: str
    full_path: str
    name: str
    fingerprint: str
    images: int
    keywords: int
    last_read: str
    superseded_by: Optional[int]
    volume_label: str
    volume_kind: str
    detail: int = 1


class VolumeRow(NamedTuple):
    identity: str
    kind: str
    label: str
    mount: str
    last_seen: str
    is_backup: bool


def now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _not_there(target: Path) -> str:
    if target != index_file():
        return "no index at {p}".format(p=target)
    return (
        "the index is kept at {p}, which is not there right now; attach its drive, "
        "or choose another place (lrms location)".format(p=target)
    )


def _is_a_catalog(connection: sqlite3.Connection) -> bool:
    """Whether this is Lightroom's file. Preparing it would write into it."""
    return bool(
        connection.execute(
            "select 1 from sqlite_master where type = 'table' and name = 'Adobe_images'"
        ).fetchone()
    )


class Index:
    """An open index file."""

    def __init__(self, path: Path, connection: sqlite3.Connection):
        self.path = path
        self.db = connection
        self.db.row_factory = sqlite3.Row

    # -- lifecycle ------------------------------------------------------

    @classmethod
    def open(cls, path: Optional[str | Path] = None, create: bool = True) -> Index:
        target = Path(path).expanduser() if path else default_index_path()
        if not target.exists() and not create:
            raise IndexError_(_not_there(target))
        if not target.exists() and target == index_file():
            # Somebody chose this place and the index was there when they did.
            # A fresh one would look like a library index that forgot
            # everything, marks and groups included.
            raise IndexError_(_not_there(target))
        target.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(str(target))
        connection.execute("pragma foreign_keys = on")
        if _is_a_catalog(connection):
            connection.close()
            raise IndexError_("{p} is a Lightroom catalog, not a library index".format(p=target))
        index = cls(target, connection)
        index._prepare()
        return index

    def _prepare(self) -> None:
        self.db.executescript(SCHEMA)
        self._migrate_columns()
        self.db.executescript(INDEXES)
        row = self.db.execute("select value from meta where key = 'version'").fetchone()
        if row is None:
            self.db.execute(
                "insert into meta (key, value) values ('version', ?)", (str(INDEX_VERSION),)
            )
            self.db.commit()
            return
        if int(row[0]) != INDEX_VERSION:
            raise IndexError_(
                "the index at {p} was written by another revision (version {v}); "
                "delete it and scan again".format(p=self.path, v=row[0])
            )

    def _migrate_columns(self) -> None:
        """Add columns a schema change introduced, to an index file already on disk.

        ``CREATE TABLE IF NOT EXISTS`` only ever helps a *new* table -- a
        ``photos`` table from before r22.0.0 exists already and is left
        untouched by it, so the two AI-mask columns have to be added by hand.
        """
        existing = {row[1] for row in self.db.execute("pragma table_info(photos)")}
        for column in ("has_ai_masks", "has_masks"):
            if column not in existing:
                self.db.execute(
                    "alter table photos add column {c} integer default 0".format(c=column)
                )
        # Added in r29.0.0. No default: an existing row's flag is unknown until
        # its catalog is read again, and null is how the index says so.
        for column in ("pick", "edited"):
            if column not in existing:
                self.db.execute("alter table photos add column {c} integer".format(c=column))
        # Added in r41.0.0, likewise without a default: null until read again.
        for column in ("mask_kinds", "edit_aspects"):
            if column not in existing:
                self.db.execute("alter table photos add column {c} text".format(c=column))
        keyword_columns = {row[1] for row in self.db.execute("pragma table_info(photo_keywords)")}
        if "path" not in keyword_columns:
            self.db.execute("alter table photo_keywords add column path text")
        catalog_columns = {row[1] for row in self.db.execute("pragma table_info(catalogs)")}
        if "detail" not in catalog_columns:
            # Default 1, not the current level: every catalog already in the
            # file was read before any of this existed.
            self.db.execute("alter table catalogs add column detail integer default 1")
        volume_columns = {row[1] for row in self.db.execute("pragma table_info(volumes)")}
        if "is_backup" not in volume_columns:
            self.db.execute("alter table volumes add column is_backup integer default 0")

    def close(self) -> None:
        self.db.commit()
        self.db.close()

    def __enter__(self) -> Index:
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    # -- writing --------------------------------------------------------

    def remember_volume(self, volume: Volume) -> None:
        self.db.execute(
            "insert into volumes (identity, kind, label, mount, filesystem, total_bytes, last_seen)"
            " values (?, ?, ?, ?, ?, ?, ?)"
            " on conflict(identity) do update set"
            "   label = excluded.label, mount = excluded.mount,"
            "   filesystem = excluded.filesystem, total_bytes = excluded.total_bytes,"
            "   last_seen = excluded.last_seen",
            (
                volume.identity,
                volume.kind,
                volume.label,
                volume.mount,
                volume.filesystem,
                volume.total_bytes,
                now(),
            ),
        )

    # -- curation across a re-read ---------------------------------------

    def stash_curation(self, where: str = "", params: tuple = ()) -> int:
        """Write down what is marked and grouped, by the photographs' own UUIDs.

        *where* narrows it to one catalog; without it, everything. Returns how
        many pieces of curation were put aside. Called before photographs are
        deleted -- on re-reading a library, or on emptying the index -- because
        ``marks`` and ``group_photos`` hang on the index's own row ids, which
        do not survive either.
        """
        clause = " where " + where if where else ""
        kept = 0
        for kind, sql in (
            (
                "mark",
                "select p.uuid, m.label, m.created from marks m join photos p on p.id = m.photo",
            ),
            (
                "group",
                "select p.uuid, gp.group_id, '' from group_photos gp"
                " join photos p on p.id = gp.photo",
            ),
        ):
            for row in self.db.execute(sql + clause, params).fetchall():
                if not row[0]:
                    continue
                self.db.execute(
                    "insert or replace into curation_stash (uuid, kind, value, created)"
                    " values (?, ?, ?, ?)",
                    (str(row[0]), kind, str(row[1]), str(row[2] or now())),
                )
                kept += 1
        return kept

    def apply_stash(self) -> int:
        """Re-attach every stashed mark and group membership it can place.

        What cannot be placed stays where it is: a library that failed to read
        today may read tomorrow, and throwing its owner's marks away in the
        meantime would be the one irreversible thing in a read-only tool.
        """
        rows = self.db.execute(
            "select s.uuid, s.kind, s.value, s.created, p.id from curation_stash s"
            " join photos p on p.uuid = s.uuid"
        ).fetchall()
        restored = 0
        for uuid, kind, value, created, photo in rows:
            if kind == "mark":
                self.db.execute(
                    "insert or ignore into marks (photo, label, created) values (?, ?, ?)",
                    (int(photo), value, created),
                )
            else:
                self.db.execute(
                    "insert or ignore into group_photos (group_id, photo) values (?, ?)",
                    (int(value), int(photo)),
                )
            self.db.execute(
                "delete from curation_stash where uuid = ? and kind = ? and value = ?",
                (uuid, kind, value),
            )
            restored += 1
        return restored

    def stashed(self) -> int:
        """How much curation is waiting for its photographs to come back."""
        return int(self.db.execute("select count(*) from curation_stash").fetchone()[0])

    def clear(self, keep_curation: bool = True) -> None:
        """Empty the index of everything it read out of a catalog.

        Groups and saved filter sets are kept either way -- they are names
        somebody chose, not something read out of a library -- and *what is in*
        a group survives only when *keep_curation* is set, by way of the stash.
        """
        if keep_curation:
            self.stash_curation()
        self.db.execute("delete from photo_keywords")
        self.db.execute("delete from photos")
        self.db.execute("delete from catalog_sample")
        self.db.execute("delete from catalogs")
        self.db.execute("delete from volumes")
        if not keep_curation:
            self.db.execute("delete from curation_stash")
            self.db.execute("delete from group_photos")
            self.db.execute("delete from groups")
            self.db.execute("delete from filter_sets")
        self.db.commit()

    def forget_catalog(self, volume: str, relative_path: str) -> None:
        """Drop what was previously known about this catalog, before re-reading."""
        row = self.db.execute(
            "select id from catalogs where volume = ? and relative_path = ?",
            (volume, relative_path),
        ).fetchone()
        if row is None:
            return
        self.forget_catalog_by_id(int(row[0]))

    def forget_catalog_by_id(self, catalog_id: int) -> None:
        """The same, for a caller holding a row rather than a pair of strings.

        A :class:`CatalogRow` carries the id and not the relative path, so
        every interface that lists libraries had to go back to the database to
        take one away. Marks and groups are stashed first, keyed by the
        photograph's own UUID, so reading the library in again brings them
        back.
        """
        self.stash_curation("p.catalog = ?", (catalog_id,))
        self.db.execute(
            "delete from photo_keywords where photo in (select id from photos where catalog = ?)",
            (catalog_id,),
        )
        self.db.execute("delete from photos where catalog = ?", (catalog_id,))
        self.db.execute("delete from catalog_sample where catalog = ?", (catalog_id,))
        # A library recorded as a copy of this one is no longer a copy of
        # anything the index holds; leaving the reference behind would hide it.
        self.db.execute(
            "update catalogs set superseded_by = null where superseded_by = ?", (catalog_id,)
        )
        self.db.execute("delete from catalogs where id = ?", (catalog_id,))

    def add_catalog(
        self,
        volume: str,
        relative_path: str,
        full_path: str,
        name: str,
        fingerprint: str,
        images: int,
        keywords: int,
        schema_version: str,
        note: str = "",
        detail: int = 1,
    ) -> int:
        cursor = self.db.execute(
            "insert into catalogs (volume, relative_path, full_path, name, fingerprint,"
            " images, keywords, schema_version, last_read, note, detail)"
            " values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                volume,
                relative_path,
                full_path,
                name,
                fingerprint,
                images,
                keywords,
                schema_version,
                now(),
                note,
                int(detail),
            ),
        )
        return int(cursor.lastrowid)

    def add_photos(self, catalog_id: int, rows: Iterable[tuple]) -> int:
        """Insert photo rows; returns how many landed.

        Takes an iterable so a catalog with fifty thousand photographs is
        streamed rather than assembled in memory first.
        """
        cursor = self.db.cursor()
        count = 0
        for row in rows:
            cursor.execute(
                "insert into photos (catalog, local_id, uuid, folder, base_name, extension,"
                " capture_time, camera, lens, iso, focal_length, aperture, shutter,"
                " width, height, file_format, rating, color_label, latitude, longitude,"
                " is_copy, sameness, has_ai_masks, has_masks, pick, edited,"
                " mask_kinds, edit_aspects)"
                " values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (catalog_id,) + row[:27],
            )
            # Read once and held: the next insert moves lastrowid on to the
            # keyword row, and every keyword after the first would then be
            # hung on a photo id that does not exist.
            photo_id = cursor.lastrowid
            for keyword, path in row[27]:
                cursor.execute(
                    "insert into photo_keywords (photo, keyword, path) values (?, ?, ?)",
                    (photo_id, keyword, path),
                )
            count += 1
        return count

    def remember_sample(self, catalog_id: int, uuids: list) -> None:
        """Keep a sample of this catalog's photo UUIDs, to recognise copies."""
        self.db.executemany(
            "insert into catalog_sample (catalog, uuid) values (?, ?)",
            [(catalog_id, str(u)) for u in uuids],
        )

    def find_twin(self, uuids: list, threshold: float = 0.9) -> Optional[int]:
        """A catalog already in the index that shares most of these photographs.

        Overlap rather than equality. A copy and its original drift apart -- two
        real catalogs differed by two photographs out of 3,296 and were plainly
        the same library -- so asking whether the samples are *identical* gets
        the answer wrong exactly when it matters. It also cannot work at all for
        a catalog with fewer photographs than the sample size, where every
        addition changes the sample.
        """
        if not uuids:
            return None
        marks = ",".join("?" for _ in uuids)
        rows = self.db.execute(
            "select cs.catalog, count(*) shared,"
            " (select count(*) from catalog_sample x where x.catalog = cs.catalog) size"
            " from catalog_sample cs where cs.uuid in ({m})"
            " group by cs.catalog order by shared desc".format(m=marks),
            [str(u) for u in uuids],
        ).fetchall()
        for catalog_id, shared, size in rows:
            smaller = min(len(uuids), int(size)) or 1
            if shared / smaller >= threshold:
                return int(catalog_id)
        return None

    def find_twin_excluding(self, uuids: list, catalog_id: int) -> Optional[int]:
        """A twin other than the catalog just written, which matches itself."""
        marks = ",".join("?" for _ in uuids)
        if not uuids:
            return None
        rows = self.db.execute(
            "select cs.catalog, count(*) shared,"
            " (select count(*) from catalog_sample x where x.catalog = cs.catalog) size"
            " from catalog_sample cs where cs.uuid in ({m}) and cs.catalog <> ?"
            " and cs.catalog in (select id from catalogs where superseded_by is null)"
            " group by cs.catalog order by shared desc".format(m=marks),
            [str(u) for u in uuids] + [int(catalog_id)],
        ).fetchall()
        for other, shared, size in rows:
            smaller = min(len(uuids), int(size)) or 1
            if shared / smaller >= 0.9:
                return int(other)
        return None

    def describe_catalog(self, catalog_id: int) -> dict:
        row = self.db.execute(
            "select name, full_path, images from catalogs where id = ?", (catalog_id,)
        ).fetchone()
        return {"name": row[0], "full_path": row[1], "images": int(row[2] or 0)}

    def mark_superseded(self, catalog_id: int, by: int, note: str) -> None:
        self.db.execute(
            "update catalogs set superseded_by = ?, note = ? where id = ?", (by, note, catalog_id)
        )

    # -- reading --------------------------------------------------------

    def volumes(self) -> list[VolumeRow]:
        """Every drive the index has ever seen, in label order."""
        rows = self.db.execute(
            "select identity, kind, label, mount, last_seen, is_backup from volumes order by label"
        ).fetchall()
        return [VolumeRow(row[0], row[1], row[2], row[3], row[4], bool(row[5])) for row in rows]

    def mark_backup(self, identity: str, is_backup: bool = True) -> None:
        """Record that *identity* is (or is not) a backup target.

        Never inferred from a drive's name or contents -- LR-LinkRepair's whole
        safety rests on this being a deliberate, operator-made statement, not a
        guess. See O-34: a backup catalog pointing at its source drive is
        correct and must be left alone.
        """
        cursor = self.db.execute(
            "update volumes set is_backup = ? where identity = ?", (1 if is_backup else 0, identity)
        )
        if cursor.rowcount == 0:
            raise IndexError_("no known drive with identity {i}".format(i=identity))

    def catalogs(self, include_superseded: bool = False) -> list[CatalogRow]:
        where = "" if include_superseded else " where c.superseded_by is null"
        rows = self.db.execute(
            "select c.id, c.volume, c.full_path, c.name, c.fingerprint, c.images,"
            " c.keywords, c.last_read, c.superseded_by, v.label, v.kind,"
            " coalesce(c.detail, 1)"
            " from catalogs c join volumes v on v.identity = c.volume" + where + " order by c.name"
        ).fetchall()
        return [CatalogRow(*row) for row in rows]

    def read_before(self, detail: int) -> list[CatalogRow]:
        """Every current catalog read for less than *detail*.

        What lets an interface say "this library was read before flags were
        known" instead of counting its photographs as unflagged. An index is
        built while the drives are attached, which is the whole point of it;
        throwing one away because a later revision reads two more columns
        would be the wrong trade.
        """
        return [row for row in self.catalogs() if int(row.detail or 1) < detail]

    def counts(self) -> dict:
        one = self.db.execute(
            "select (select count(*) from volumes),"
            " (select count(*) from catalogs where superseded_by is null),"
            " (select count(*) from catalogs where superseded_by is not null),"
            " (select count(*) from photos),"
            " (select count(distinct keyword) from photo_keywords),"
            " (select count(*) from photos where has_ai_masks = 1),"
            " (select count(*) from photos where pick = 1),"
            " (select count(*) from photos where pick = -1),"
            " (select count(*) from photos where edited = 1),"
            " (select count(*) from catalogs where superseded_by is null"
            "  and coalesce(detail, 1) < ?)",
            (DETAIL,),
        ).fetchone()
        return {
            "volumes": one[0],
            "catalogs": one[1],
            "copies": one[2],
            "photos": one[3],
            "keywords": one[4],
            "ai_masks": one[5],
            "picked": one[6],
            "rejected": one[7],
            "edited": one[8],
            "read_before": one[9],
        }
