"""Asking the index questions.

Everything here reads. The point of the index is that these answers come back
with the drives in a cupboard, so nothing in this module may touch a catalog or
a photograph.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

from typing import NamedTuple, Optional

from .store import Index


class Filter(NamedTuple):
    """What to look for. Every field left empty means "do not care"."""

    keywords: tuple[str, ...] = ()  # every one of them must be present
    any_keywords: tuple[str, ...] = ()  # at least one of them
    text: str = ""  # file name or folder contains this
    camera: str = ""
    lens: str = ""
    catalog: str = ""
    extension: str = ""
    since: str = ""  # capture date, inclusive, "YYYY-MM-DD"
    until: str = ""
    min_rating: int = 0
    min_iso: int = 0
    max_iso: int = 0
    min_focal_length: float = 0.0  # mm
    max_focal_length: float = 0.0
    with_gps: bool = False
    include_copies: bool = False  # virtual copies alongside originals
    only_copies: bool = False  # virtual copies instead of originals
    include_superseded: bool = False  # photographs in catalogs known to be copies
    marks: tuple[str, ...] = ()  # every one of these curation labels must be present
    has_ai_masks: bool = False  # Select Sky/Subject, Denoise and the like
    has_masks: bool = False  # any local adjustment mask, AI-based or not

    # -- chosen from a list of what the index holds, rather than typed
    #
    # The fields above match loosely -- ``camera`` is a "contains", because
    # somebody typing it cannot know how Lightroom spelled the model. These
    # match exactly, because their values were *picked* from the index's own
    # answer (see ``facets.py``) and an exact match is then the honest one.
    # Within one field the values are alternatives; between fields they all
    # have to hold.
    cameras: tuple[str, ...] = ()
    lenses: tuple[str, ...] = ()
    catalogs: tuple[str, ...] = ()  # by name, where ``catalog`` is a contains
    volumes: tuple[str, ...] = ()  # drive labels
    extensions: tuple[str, ...] = ()
    formats: tuple[str, ...] = ()
    folders: tuple[str, ...] = ()  # whole folder paths
    folder_parts: tuple[str, ...] = ()  # one segment of a path, at any depth
    name_parts: tuple[str, ...] = ()  # a run of letters in the file name
    years: tuple[str, ...] = ()  # capture year, "2024"
    months: tuple[str, ...] = ()  # capture month, "2024-07"
    colors: tuple[str, ...] = ()  # Lightroom's colour label, "" for none
    ratings: tuple[int, ...] = ()  # exactly these star counts, 0 included
    iso_bands: tuple[str, ...] = ()  # "800-1600": at least 800, below 1600
    focal_bands: tuple[str, ...] = ()
    aperture_bands: tuple[str, ...] = ()

    # -- what Lightroom decided about the photograph (r29.0.0)
    #
    # Named rather than numbered -- "rejected", not -1 -- so that a saved
    # filter, a profile and a command line all say what they mean. A
    # photograph whose catalog was read before r29.0.0 knows none of this and
    # matches none of these, rather than passing as unflagged.
    picks: tuple[str, ...] = ()  # 'picked' | 'unflagged' | 'rejected'
    edits: tuple[str, ...] = ()  # 'edited' | 'untouched'
    keyword_paths: tuple[str, ...] = ()  # 'Nature|Animals', and everything below it

    # -- what was done to the photograph (r41.0.0), see ``edits.py``
    #
    # Alternatives within a field, like every list: "sky" and "subject" finds
    # a photograph with either. "none" among the mask kinds finds the ones
    # read and found to have no mask at all -- the ones a merge cannot lose
    # anything from.
    mask_kinds: tuple[str, ...] = ()  # 'ai_sky' | 'ai_subject' | ... | 'brush' | 'none'
    edit_aspects: tuple[str, ...] = ()  # 'retouch' | 'cropped' | 'grayscale' | ...

    limit: int = 0

    @property
    def is_empty(self) -> bool:
        return not any(
            [
                self.keywords,
                self.any_keywords,
                self.text,
                self.camera,
                self.lens,
                self.catalog,
                self.extension,
                self.since,
                self.until,
                self.min_rating,
                self.min_iso,
                self.max_iso,
                self.min_focal_length,
                self.max_focal_length,
                self.with_gps,
                self.only_copies,
                self.marks,
                self.has_ai_masks,
                self.has_masks,
                self.cameras,
                self.lenses,
                self.catalogs,
                self.volumes,
                self.extensions,
                self.formats,
                self.folders,
                self.folder_parts,
                self.name_parts,
                self.years,
                self.months,
                self.colors,
                self.ratings,
                self.iso_bands,
                self.focal_bands,
                self.aperture_bands,
                self.picks,
                self.edits,
                self.keyword_paths,
                self.mask_kinds,
                self.edit_aspects,
            ]
        )


class Hit(NamedTuple):
    photo_id: int
    catalog: str
    catalog_path: str
    volume: str
    reachable: bool
    folder: str
    file_name: str
    capture_time: str
    camera: str
    rating: int
    keywords: str


#: Every field of :class:`Filter` that holds several values rather than one.
#: Derived from the defaults rather than listed by hand, because the list was
#: written out twice before -- in ``curation.py`` and in the window's profiles
#: -- and a field added to only one of them comes back from JSON as a list,
#: which then fails an ``in`` test in a way nobody traces to its cause.
TUPLE_FIELDS = tuple(
    name for name, default in Filter._field_defaults.items() if isinstance(default, tuple)
)


def restore(data: dict) -> Filter:
    """A filter read back from JSON, with its lists turned into tuples again.

    JSON has no tuples. Anything that stores a filter -- a saved set in the
    index, a profile beside it -- has to put them back, and doing it here means
    doing it once.
    """
    known = {name: value for name, value in data.items() if name in Filter._fields}
    for name in TUPLE_FIELDS:
        if name in known:
            known[name] = tuple(known[name] or ())
    return Filter(**known)


#: Lightroom's flag, as it is stored and as it is spoken of.
PICKS = {"rejected": -1, "unflagged": 0, "picked": 1}

#: Whether the photograph was developed. See ``scan.OPTIONAL_COLUMNS`` for why
#: this is not the column whose name suggests it.
EDITS = {"untouched": 0, "edited": 1}


def _marks(values) -> str:
    return ", ".join("?" for _ in values)


def _literally(text: str) -> str:
    """*text* as it should appear inside a ``like`` pattern.

    ``_`` and ``%`` are wildcards, and folder names are full of underscores --
    ``LR_Master`` unescaped also matches ``LRxMaster``. Every caller of this
    pairs it with ``escape '\\'``.
    """
    for character in ("\\", "%", "_"):
        text = text.replace(character, "\\" + character)
    return text


def _band(value: str) -> tuple[float, Optional[float]]:
    """``"800-1600"`` as the half-open range it stands for; ``"25600-"`` is open.

    Half-open rather than inclusive so that neighbouring bands cannot both
    miss a value between them: an aperture of f/1.41 is not 1.4, and a band
    table written in nominal f-numbers would drop it.
    """
    low, _, high = value.partition("-")
    return float(low or 0), (float(high) if high.strip() else None)


def _banded(column: str, chosen, clauses: list, params: list) -> None:
    alternatives = []
    for band in chosen:
        low, high = _band(str(band))
        if high is None:
            alternatives.append("{c} >= ?".format(c=column))
            params.append(low)
        else:
            alternatives.append("({c} >= ? and {c} < ?)".format(c=column))
            params += [low, high]
    if alternatives:
        clauses.append("(" + " or ".join(alternatives) + ")")


def _any_like(column: str, chosen, pattern: str, clauses: list, params: list) -> None:
    alternatives = []
    for value in chosen:
        alternatives.append("{c} like ? escape '\\'".format(c=column))
        params.append(pattern.format(v=_literally(str(value))))
    if alternatives:
        clauses.append("(" + " or ".join(alternatives) + ")")


def conditions(criteria: Filter) -> tuple[str, list]:
    """The ``where`` clause *criteria* stands for, and its parameters.

    Public because the facet counts in :mod:`.facets` have to be taken under
    exactly the same conditions as the search itself -- a list of values that
    counted differently from the search it feeds would be worse than no list.
    The three tables it names (``p``, ``c``, ``v``) every caller must join.
    """
    clauses: list[str] = []
    params: list = []

    if not criteria.include_superseded:
        clauses.append("c.superseded_by is null")
    if criteria.only_copies:
        clauses.append("p.is_copy = 1")
    elif not criteria.include_copies:
        clauses.append("p.is_copy = 0")
    if criteria.text:
        clauses.append("(p.base_name like ? or p.folder like ?)")
        params += ["%{t}%".format(t=criteria.text)] * 2
    if criteria.camera:
        clauses.append("p.camera like ?")
        params.append("%{t}%".format(t=criteria.camera))
    if criteria.lens:
        clauses.append("p.lens like ?")
        params.append("%{t}%".format(t=criteria.lens))
    if criteria.catalog:
        clauses.append("c.name like ?")
        params.append("%{t}%".format(t=criteria.catalog))
    if criteria.extension:
        clauses.append("lower(p.extension) = ?")
        params.append(criteria.extension.lower().lstrip("."))
    if criteria.since:
        clauses.append("p.capture_time >= ?")
        params.append(criteria.since)
    if criteria.until:
        # Inclusive of the whole day named.
        clauses.append("p.capture_time <= ?")
        params.append(criteria.until + "T23:59:59")
    if criteria.min_rating:
        clauses.append("coalesce(p.rating, 0) >= ?")
        params.append(criteria.min_rating)
    if criteria.min_iso:
        clauses.append("p.iso >= ?")
        params.append(criteria.min_iso)
    if criteria.max_iso:
        clauses.append("p.iso <= ?")
        params.append(criteria.max_iso)
    if criteria.min_focal_length:
        clauses.append("p.focal_length >= ?")
        params.append(criteria.min_focal_length)
    if criteria.max_focal_length:
        clauses.append("p.focal_length <= ?")
        params.append(criteria.max_focal_length)
    if criteria.with_gps:
        clauses.append("p.latitude is not null")
    for keyword in criteria.keywords:
        clauses.append(
            "exists (select 1 from photo_keywords k where k.photo = p.id and k.keyword like ?)"
        )
        params.append(keyword)
    if criteria.any_keywords:
        placeholders = ", ".join("?" for _ in criteria.any_keywords)
        clauses.append(
            "exists (select 1 from photo_keywords k where k.photo = p.id"
            " and k.keyword in ({m}))".format(m=placeholders)
        )
        params += list(criteria.any_keywords)
    for label in criteria.marks:
        clauses.append("exists (select 1 from marks m where m.photo = p.id and m.label = ?)")
        params.append(label)
    if criteria.has_ai_masks:
        clauses.append("p.has_ai_masks = 1")
    if criteria.has_masks:
        clauses.append("p.has_masks = 1")

    # Values picked from a list: exact, and alternatives to one another.
    for column, chosen in (
        ("p.camera", criteria.cameras),
        ("p.lens", criteria.lenses),
        ("c.name", criteria.catalogs),
        ("v.label", criteria.volumes),
        ("p.file_format", criteria.formats),
        ("p.folder", criteria.folders),
    ):
        if chosen:
            clauses.append("{c} in ({m})".format(c=column, m=_marks(chosen)))
            params += [str(value) for value in chosen]
    if criteria.extensions:
        clauses.append("lower(p.extension) in ({m})".format(m=_marks(criteria.extensions)))
        params += [str(value).lower().lstrip(".") for value in criteria.extensions]
    if criteria.colors:
        clauses.append("coalesce(p.color_label, '') in ({m})".format(m=_marks(criteria.colors)))
        params += [str(value) for value in criteria.colors]
    if criteria.ratings:
        clauses.append("coalesce(p.rating, 0) in ({m})".format(m=_marks(criteria.ratings)))
        params += [int(value) for value in criteria.ratings]
    if criteria.years:
        clauses.append(
            "substr(coalesce(p.capture_time, ''), 1, 4) in ({m})".format(m=_marks(criteria.years))
        )
        params += [str(value) for value in criteria.years]
    if criteria.months:
        clauses.append(
            "substr(coalesce(p.capture_time, ''), 1, 7) in ({m})".format(m=_marks(criteria.months))
        )
        params += [str(value) for value in criteria.months]
    # A path segment is a whole name between two separators, not a substring:
    # asking for "RAW" must not also answer with "RAW-Archiv". Every folder in
    # the index starts and ends with a separator, so the pattern is symmetric.
    _any_like("p.folder", criteria.folder_parts, "%/{v}/%", clauses, params)
    _any_like("p.base_name", criteria.name_parts, "%{v}%", clauses, params)
    # A photograph read before r29.0.0 has null here, and null matches no
    # ``in`` -- which is right: not knowing a flag is not the same as knowing
    # there is none.
    for column, chosen, meanings in (
        ("p.pick", criteria.picks, PICKS),
        ("p.edited", criteria.edits, EDITS),
    ):
        known = [meanings[str(value)] for value in chosen if str(value) in meanings]
        if known:
            clauses.append("{c} in ({m})".format(c=column, m=_marks(known)))
            params += known
    # A mask kind or an edit is one member of a set stored as ",a,b,", so an
    # exact member is ",a," and never the start of a longer name. A
    # photograph read before r41.0.0 holds null and matches none of these.
    for column, chosen in (
        ("p.mask_kinds", criteria.mask_kinds),
        ("p.edit_aspects", criteria.edit_aspects),
    ):
        either = []
        for value in chosen:
            if column == "p.mask_kinds" and str(value) == "none":
                either.append("{c} = ','".format(c=column))
            else:
                either.append("{c} like ? escape '\\'".format(c=column))
                params.append("%," + _literally(str(value)) + ",%")
        if either:
            clauses.append("(" + " or ".join(either) + ")")
    # A keyword path stands for itself and for everything below it: choosing
    # "Nature" finds the bird filed under Nature > Animals > Bird, which is the
    # only reading that makes a hierarchy worth having.
    if criteria.keyword_paths:
        alternatives = []
        for path in criteria.keyword_paths:
            alternatives.append("(k.path = ? or k.path like ? escape '\\')")
            params += [str(path), "{p}|%".format(p=_literally(str(path)))]
        clauses.append(
            "exists (select 1 from photo_keywords k where k.photo = p.id and ({a}))".format(
                a=" or ".join(alternatives)
            )
        )
    _banded("p.iso", criteria.iso_bands, clauses, params)
    _banded("p.focal_length", criteria.focal_bands, clauses, params)
    _banded("p.aperture", criteria.aperture_bands, clauses, params)

    return (" where " + " and ".join(clauses) if clauses else ""), params


#: The old spelling, kept because this module used it everywhere.
_where = conditions


SELECT = """
select p.id, c.name, c.full_path, v.label, v.mount, p.folder,
       p.base_name || '.' || coalesce(p.extension, ''), coalesce(p.capture_time, ''),
       coalesce(p.camera, ''), coalesce(p.rating, 0),
       (select group_concat(k.keyword, ', ') from photo_keywords k where k.photo = p.id)
from photos p
join catalogs c on c.id = p.catalog
join volumes  v on v.identity = c.volume
"""


def _run(index: Index, sql: str, params: list) -> list[Hit]:
    """Turn rows from :data:`SELECT` into :class:`Hit` objects.

    Shared by :func:`search` and :func:`by_ids`, so a criterion-based search
    and a lookup of rows already known -- a saved group, say -- agree on what
    a hit looks like.
    """
    import os

    hits = []
    # Whether the photographs can be reached, judged by the folder they are in
    # rather than by the drive the *catalog* sits on. Those are not the same
    # place: a catalog can name a volume that was renamed years ago, and then
    # its own drive being attached says nothing at all. Cached per folder,
    # because a search returns many photographs from few folders.
    reachable: dict[str, bool] = {}
    for row in index.db.execute(sql, params):
        folder = row[5] or ""
        if folder not in reachable:
            reachable[folder] = bool(folder) and os.path.isdir(folder)
        hits.append(
            Hit(
                row[0],
                row[1],
                row[2],
                row[3],
                reachable[folder],
                row[5],
                row[6],
                row[7],
                row[8],
                row[9],
                row[10] or "",
            )
        )
    return hits


def search(index: Index, criteria: Filter) -> list[Hit]:
    """Every photograph matching *criteria*, newest capture first."""
    clause, params = _where(criteria)
    sql = SELECT + clause + " order by p.capture_time desc, p.base_name"
    if criteria.limit:
        sql += " limit ?"
        params.append(criteria.limit)
    return _run(index, sql, params)


def by_ids(index: Index, photo_ids: list[int]) -> list[Hit]:
    """The photographs named by *photo_ids*, in the order given.

    For showing rows already chosen -- a saved group, a set of marked photos --
    rather than searched for again.
    """
    ids = [int(i) for i in photo_ids]
    if not ids:
        return []
    placeholders = ", ".join("?" for _ in ids)
    sql = SELECT + " where p.id in ({m})".format(m=placeholders)
    by_id = {hit.photo_id: hit for hit in _run(index, sql, ids)}
    return [by_id[i] for i in ids if i in by_id]


def count(index: Index, criteria: Filter) -> int:
    clause, params = _where(criteria)
    sql = (
        "select count(*) from photos p join catalogs c on c.id = p.catalog"
        " join volumes v on v.identity = c.volume" + clause
    )
    return int(index.db.execute(sql, params).fetchone()[0])


def keywords(index: Index, like: str = "", limit: int = 0) -> list[tuple[str, int]]:
    """Every keyword in the index with how many photographs carry it."""
    sql = (
        "select k.keyword, count(*) n from photo_keywords k"
        " join photos p on p.id = k.photo"
        " join catalogs c on c.id = p.catalog and c.superseded_by is null"
    )
    params: list = []
    if like:
        sql += " where k.keyword like ?"
        params.append("%{t}%".format(t=like))
    sql += " group by k.keyword order by n desc, k.keyword"
    if limit:
        sql += " limit ?"
        params.append(limit)
    return [(row[0], row[1]) for row in index.db.execute(sql, params)]


def cameras(index: Index) -> list[tuple[str, int]]:
    return [
        (row[0], row[1])
        for row in index.db.execute(
            "select p.camera, count(*) n from photos p"
            " join catalogs c on c.id = p.catalog and c.superseded_by is null"
            " where p.camera is not null group by 1 order by n desc"
        )
    ]


def lenses(index: Index) -> list[tuple[str, int]]:
    """Every lens in the index with how many photographs used it."""
    return [
        (row[0], row[1])
        for row in index.db.execute(
            "select p.lens, count(*) n from photos p"
            " join catalogs c on c.id = p.catalog and c.superseded_by is null"
            " where p.lens is not null group by 1 order by n desc"
        )
    ]


def where_is(index: Index, file_name: str) -> list[Hit]:
    """Find one file by name, wherever it is -- the everyday question."""
    return search(index, Filter(text=file_name, include_superseded=True, limit=200))


def volume_of(index: Index, photo_id: int) -> Optional[str]:
    row = index.db.execute(
        "select v.label from photos p join catalogs c on c.id = p.catalog"
        " join volumes v on v.identity = c.volume where p.id = ?",
        (photo_id,),
    ).fetchone()
    return row[0] if row else None
