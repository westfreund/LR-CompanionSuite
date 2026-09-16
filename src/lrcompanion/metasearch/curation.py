"""Marking, naming a filter, and grouping photographs.

Three things a person decides about a photograph that Lightroom's own catalog
does not record for this purpose: a curation label ("pick", "reject", a colour
of one's own), a filter kept under a name so it can be run again, and a free
group that need not be a Lightroom stack or collection.

All of it lives in the index's own tables (see ``store.SCHEMA``). Nothing here
opens a catalog, and nothing here is written back to Lightroom -- exactly the
same promise ``query.py`` makes, for the same reason.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

import json
from datetime import datetime
from typing import Iterable, NamedTuple

from .query import Filter
from .store import Index

#: Fields of ``Filter`` that are stored as JSON arrays rather than scalars.
_TUPLE_FIELDS = ("keywords", "any_keywords", "marks")


class CurationError(Exception):
    """A request against marks, filter sets or groups could not be carried out."""


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _ids(photo_ids: Iterable[int]) -> list[int]:
    return [int(i) for i in photo_ids]


# -- marks --------------------------------------------------------------------


def mark(index: Index, photo_ids: Iterable[int], label: str) -> int:
    """Attach *label* to every id in *photo_ids*. Returns how many were new."""
    label = label.strip()
    if not label:
        raise CurationError("a label cannot be empty")
    ids = _ids(photo_ids)
    before = index.db.total_changes
    index.db.executemany(
        "insert or ignore into marks (photo, label, created) values (?, ?, ?)",
        [(i, label, _now()) for i in ids],
    )
    return index.db.total_changes - before


def unmark(index: Index, photo_ids: Iterable[int], label: str) -> int:
    """Remove *label* from every id in *photo_ids*. Returns how many were removed."""
    ids = _ids(photo_ids)
    if not ids:
        return 0
    placeholders = ", ".join("?" for _ in ids)
    cursor = index.db.execute(
        "delete from marks where label = ? and photo in ({m})".format(m=placeholders),
        [label] + ids,
    )
    return cursor.rowcount if cursor.rowcount is not None else 0


def marks_of(index: Index, photo_id: int) -> tuple[str, ...]:
    """Every label attached to one photograph, alphabetically."""
    rows = index.db.execute(
        "select label from marks where photo = ? order by label", (int(photo_id),)
    ).fetchall()
    return tuple(row[0] for row in rows)


def labels(index: Index) -> list[tuple[str, int]]:
    """Every label in use, with how many photographs carry it, most used first."""
    rows = index.db.execute(
        "select label, count(*) n from marks group by label order by n desc, label"
    ).fetchall()
    return [(row[0], row[1]) for row in rows]


# -- filter sets ----------------------------------------------------------------


class SavedFilter(NamedTuple):
    """A search kept under a name, so it can be run again without retyping it."""

    id: int
    name: str
    filter: Filter
    created: str
    updated: str


def _encode(criteria: Filter) -> str:
    return json.dumps(criteria._asdict())


def _decode(name: str, text: str) -> Filter:
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:  # pragma: no cover - the index wrote this itself
        raise CurationError("filter set {n!r} is corrupt".format(n=name)) from exc
    for field_name in _TUPLE_FIELDS:
        if field_name in data:
            data[field_name] = tuple(data[field_name])
    return Filter(**data)


def save_filter_set(
    index: Index, name: str, criteria: Filter, overwrite: bool = False
) -> SavedFilter:
    """Keep *criteria* under *name*. Refuses to replace one unless told to."""
    name = name.strip()
    if not name:
        raise CurationError("a filter set needs a name")
    existing = index.db.execute(
        "select id, created from filter_sets where name = ?", (name,)
    ).fetchone()
    when = _now()
    if existing is not None:
        if not overwrite:
            raise CurationError(
                "a filter set named {n!r} already exists -- pass overwrite=True to replace"
                " it".format(n=name)
            )
        index.db.execute(
            "update filter_sets set filter = ?, updated = ? where id = ?",
            (_encode(criteria), when, existing[0]),
        )
        return SavedFilter(int(existing[0]), name, criteria, existing[1], when)
    cursor = index.db.execute(
        "insert into filter_sets (name, filter, created, updated) values (?, ?, ?, ?)",
        (name, _encode(criteria), when, when),
    )
    return SavedFilter(int(cursor.lastrowid), name, criteria, when, when)


def load_filter_set(index: Index, name: str) -> SavedFilter:
    row = index.db.execute(
        "select id, name, filter, created, updated from filter_sets where name = ?", (name,)
    ).fetchone()
    if row is None:
        raise CurationError("no filter set named {n!r}".format(n=name))
    return SavedFilter(int(row[0]), row[1], _decode(row[1], row[2]), row[3], row[4])


def list_filter_sets(index: Index) -> list[SavedFilter]:
    rows = index.db.execute(
        "select id, name, filter, created, updated from filter_sets order by name"
    ).fetchall()
    return [SavedFilter(int(r[0]), r[1], _decode(r[1], r[2]), r[3], r[4]) for r in rows]


def delete_filter_set(index: Index, name: str) -> None:
    cursor = index.db.execute("delete from filter_sets where name = ?", (name,))
    if not cursor.rowcount:
        raise CurationError("no filter set named {n!r}".format(n=name))


# -- groups -----------------------------------------------------------------------


class Group(NamedTuple):
    """A free grouping of photographs, independent of any Lightroom stack."""

    id: int
    name: str
    photos: int
    created: str


def _group_id(index: Index, name: str) -> int:
    row = index.db.execute("select id from groups where name = ?", (name,)).fetchone()
    if row is None:
        raise CurationError("no group named {n!r}".format(n=name))
    return int(row[0])


def create_group(index: Index, name: str) -> Group:
    name = name.strip()
    if not name:
        raise CurationError("a group needs a name")
    if index.db.execute("select 1 from groups where name = ?", (name,)).fetchone():
        raise CurationError("a group named {n!r} already exists".format(n=name))
    when = _now()
    cursor = index.db.execute("insert into groups (name, created) values (?, ?)", (name, when))
    return Group(int(cursor.lastrowid), name, 0, when)


def add_to_group(index: Index, name: str, photo_ids: Iterable[int]) -> int:
    """Add photos to *name*, creating the group first if it does not exist yet."""
    row = index.db.execute("select id, created from groups where name = ?", (name,)).fetchone()
    if row is None:
        group_id = create_group(index, name).id
    else:
        group_id = int(row[0])
    ids = _ids(photo_ids)
    before = index.db.total_changes
    index.db.executemany(
        "insert or ignore into group_photos (group_id, photo) values (?, ?)",
        [(group_id, i) for i in ids],
    )
    return index.db.total_changes - before


def remove_from_group(index: Index, name: str, photo_ids: Iterable[int]) -> int:
    group_id = _group_id(index, name)
    ids = _ids(photo_ids)
    if not ids:
        return 0
    placeholders = ", ".join("?" for _ in ids)
    cursor = index.db.execute(
        "delete from group_photos where group_id = ? and photo in ({m})".format(m=placeholders),
        [group_id] + ids,
    )
    return cursor.rowcount if cursor.rowcount is not None else 0


def list_groups(index: Index) -> list[Group]:
    rows = index.db.execute(
        "select g.id, g.name, g.created, count(gp.photo)"
        " from groups g left join group_photos gp on gp.group_id = g.id"
        " group by g.id order by g.name"
    ).fetchall()
    return [Group(int(r[0]), r[1], int(r[3]), r[2]) for r in rows]


def group_members(index: Index, name: str) -> list[int]:
    group_id = _group_id(index, name)
    rows = index.db.execute(
        "select photo from group_photos where group_id = ? order by photo", (group_id,)
    ).fetchall()
    return [int(r[0]) for r in rows]


def delete_group(index: Index, name: str) -> None:
    cursor = index.db.execute("delete from groups where name = ?", (name,))
    if not cursor.rowcount:
        raise CurationError("no group named {n!r}".format(n=name))
