"""Putting right the keywords a library has: renaming, and merging (O-53).

What Lightroom writes was read off a test library, compared table by table
before and after each step taken in Lightroom itself:

* **renaming** changes ``name`` and ``lc_name`` of the keyword's own row. Its
  ids, its place in the list and its assignments stay, and no photograph is
  touched for it;
* to a name that exists already, Lightroom **refuses** to rename. So merging
  is what somebody would do by hand: give the photographs the right keyword,
  take the wrong one off, delete it;
* **giving** a keyword makes rows with new ids and touches the photographs;
  **taking off** deletes the rows and lowers the two derived tables, and
  touches nothing;
* **deleting** an unused keyword is what :func:`.apply.undo` does since
  r48.0.0, and Lightroom opened the result without a word.

Not seen there, and therefore refused here rather than guessed at: keywords
that stand for a person, and merging one that has synonyms or keywords below
it. A smart collection keeps the *text* of a keyword in its rules; those are
only named, never changed.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, Mapping, NamedTuple, Optional, Sequence, Set, Tuple

from ..catalog.db import CatalogConnection, open_catalog
from ..executor import backup_catalog
from ..journal import Journal, build_journal_path, journal_header
from ..logging_setup import get_logger
from . import CheckFailed, KeywordCraftError
from . import apply as writing
from .apply import CORRECT, TOOL, Progress
from .review import BELOW
from .words import key_of

log = get_logger("keywordcraft.correct")

#: Lightroom separates keywords and their levels with these.
_FORBIDDEN = re.compile(r"[;|<>\x00-\x1f]")


class Target(NamedTuple):
    name: str
    tag: Optional[int]  # nothing where the keyword has yet to be made


class Change(NamedTuple):
    """One keyword, and what becomes of it."""

    tag: int
    old: str
    photos: int
    targets: Tuple[Target, ...]
    merge: bool  # otherwise the keyword keeps its row and gets another name

    @property
    def new(self) -> str:
        return ", ".join(target.name for target in self.targets)


class CorrectionPlan(NamedTuple):
    catalog: str
    wanted: Tuple[Tuple[int, str], ...]  # as asked for, to plan it again
    changes: Tuple[Change, ...]
    photographs: int
    #: Smart collections whose rules name one of these keywords.
    smart: Tuple[str, ...]


class CorrectionResult(NamedTuple):
    catalog: str
    pairs: Tuple[Tuple[str, str], ...]  # old and new, or the other way round for an undo
    photographs: int
    journal: str
    backup: str


class _Row(NamedTuple):
    tag: int
    name: str
    parent: Optional[int]
    person: bool


def _key(text: str) -> str:
    return " ".join(key_of(text).split())


def _error(english: str, german: str, **parts) -> KeywordCraftError:
    return KeywordCraftError(english.format(**parts), german.format(**parts))


# -- planning ----------------------------------------------------------------


def _rows(conn: CatalogConnection) -> Dict[int, _Row]:
    kind = "null"
    if writing._has_columns(conn, "AgLibraryKeyword", "keywordType"):
        kind = "keywordType"
    return {
        int(r[0]): _Row(
            int(r[0]), str(r[1]), None if r[2] is None else int(r[2]), str(r[3]) == "person"
        )
        for r in conn.query(
            "select id_local, name, parent, {k} from AgLibraryKeyword"
            " where name is not null".format(k=kind)
        )
    }


def _path(rows: Mapping[int, _Row], tag: int) -> str:
    names, seen = [], set()
    while tag in rows and tag not in seen:
        seen.add(tag)
        names.insert(0, rows[tag].name)
        tag = rows[tag].parent if rows[tag].parent is not None else -1
    return BELOW.join(names)


def _names_in(text: str) -> List[str]:
    names: Dict[str, str] = {}
    for part in text.split(","):
        name = " ".join(writing.composed(part).split())
        if name:
            names.setdefault(_key(name), name)
    return list(names.values())


def _hangs_on(conn: CatalogConnection, table: str, column: str, tag: int) -> bool:
    return writing._has_table(conn, table) and bool(
        conn.query("select 1 from {t} where {c} = ? limit 1".format(t=table, c=column), (tag,))
    )


def _refuse_person(conn: CatalogConnection, row: _Row) -> None:
    if row.person or _hangs_on(conn, "AgLibraryKeywordFace", "tag", row.tag):
        raise _error(
            "“{n}” stands for a person in Lightroom's face recognition; please change it there",
            "„{n}“ gehört zu einer Person in Lightrooms Gesichtserkennung; bitte dort ändern",
            n=row.name,
        )


def _plan_in(conn: CatalogConnection, wanted: Mapping[int, str]) -> CorrectionPlan:
    now = _rows(conn)
    if not wanted or any(tag not in now for tag in wanted):
        raise _error(
            "this keyword is no longer in the library",
            "dieses Stichwort gibt es in der Bibliothek nicht mehr",
        )
    photos = {
        tag: {
            int(r[0])
            for r in conn.query("select image from AgLibraryKeywordImage where tag = ?", (tag,))
        }
        for tag in wanted
    }
    # Two that are to become the same new word: the one used more often gets
    # the name, and the other is merged into it.
    order = sorted(wanted, key=lambda t: (-len(photos[t]), t))
    changes: List[Change] = []
    first = dict(now)  # as it is, while "now" follows the run
    meant = {(r.parent, _key(r.name)): r.tag for r in first.values()}
    meant.update({(-1, _key(_path(first, t))): t for t in first})
    for tag in order:
        row, text = now[tag], str(wanted[tag])
        _refuse_person(conn, row)
        by_path = {_key(_path(now, other)): other for other in now if other != tag}
        beside = {_key(r.name): r.tag for r in now.values() if r.parent == row.parent}
        beside_others = {
            _key(r.name): r.tag for r in now.values() if r.parent == row.parent and r.tag != tag
        }
        names = _names_in(text)
        if not names:
            raise _error(
                "“{n}” needs a new name. To delete a keyword, use Lightroom.",
                "„{n}“ braucht einen neuen Namen. Löschen geht in Lightroom.",
                n=row.name,
            )
        targets = []
        for name in names:
            found = by_path.get(_key(name)) if BELOW in name else beside_others.get(_key(name))
            if found is None and _FORBIDDEN.search(name):
                raise _error(
                    "“{n}” is neither an existing keyword nor allowed as a new one: ; | < > "
                    "cannot be used",
                    "„{n}“ gibt es nicht, und als neues Stichwort geht es nicht: ; | < > sind "
                    "nicht erlaubt",
                    n=name,
                )
            if found is None and len(names) > 1 and beside.get(_key(name)) == tag:
                raise _error(
                    "“{n}” cannot become itself and something else",
                    "„{n}“ kann nicht zugleich es selbst bleiben und etwas anderes werden",
                    n=row.name,
                )
            # Judged by the library as it is: what somebody saw when typing.
            asked = meant.get((-1 if BELOW in name else row.parent, _key(name)))
            if asked in wanted and asked != tag:
                raise _error(
                    "“{o}” is to go into “{n}”, which is being changed itself. Please do that "
                    "in two runs.",
                    "„{o}“ soll in „{n}“ aufgehen, das selbst geändert wird. Bitte in zwei "
                    "Läufen machen.",
                    o=row.name,
                    n=first[asked].name,
                )
            targets.append(Target(now[found].name if found is not None else name, found))
            if found is not None:
                _refuse_person(conn, now[found])
        merge = len(targets) > 1 or targets[0].tag is not None
        if merge:
            _refuse_loss(conn, row)
            del now[tag]
        else:
            if targets[0].name == row.name:
                raise _error(
                    "the keyword is called “{n}” already",
                    "das Stichwort heißt schon „{n}“",
                    n=row.name,
                )
            now[tag] = row._replace(name=targets[0].name)
        changes.append(Change(tag, row.name, len(photos[tag]), tuple(targets), merge))
    return CorrectionPlan(
        str(conn.path),
        tuple(sorted((int(t), str(text)) for t, text in wanted.items())),
        tuple(changes),
        len(set().union(*photos.values())),
        _smart_collections(conn, [change.old for change in changes]),
    )


def _refuse_loss(conn: CatalogConnection, row: _Row) -> None:
    """Merging removes the keyword; refuse where more than its name would go."""
    if _hangs_on(conn, "AgLibraryKeyword", "parent", row.tag):
        raise _error(
            "“{n}” has keywords below it and cannot be merged; please move them in Lightroom first",
            "unter „{n}“ hängen weitere Stichwörter, es lässt sich nicht zusammenführen; bitte "
            "zuerst in Lightroom umhängen",
            n=row.name,
        )
    if _hangs_on(conn, "AgLibraryKeywordSynonym", "keyword", row.tag):
        raise _error(
            "“{n}” has synonyms, which merging would lose; please do this in Lightroom",
            "„{n}“ hat Synonyme, die beim Zusammenführen verloren gingen; bitte in Lightroom "
            "erledigen",
            n=row.name,
        )


def _smart_collections(conn: CatalogConnection, names: Sequence[str]) -> Tuple[str, ...]:
    """Which smart collections have one of these words in their rules."""
    words = [re.compile(r"(?<!\w){n}(?!\w)".format(n=re.escape(key_of(n)))) for n in names]
    found: Set[str] = set()
    for content, collection in (
        ("AgLibraryCollectionContent", "AgLibraryCollection"),
        ("AgLibraryPublishedCollectionContent", "AgLibraryPublishedCollection"),
    ):
        if not (writing._has_table(conn, content) and writing._has_table(conn, collection)):
            continue
        for name, rules in conn.query(
            "select o.name, c.content from {c} c join {o} o on o.id_local = c.collection"
            " where c.content like '%keyword%'".format(c=content, o=collection)
        ):
            if any(word.search(key_of(rules)) for word in words):
                found.add(str(name or "?"))
    return tuple(sorted(found))


def plan_corrections(catalog: str | Path, wanted: Mapping[int, str]) -> CorrectionPlan:
    """What giving these keywords (by id) these names would do. Only looks.

    A comma makes several keywords out of one. The name of a keyword that is
    there already merges the two.
    """
    with open_catalog(catalog) as conn:
        return _plan_in(conn, wanted)


# -- doing it ----------------------------------------------------------------


class _Expected(NamedTuple):
    counts: writing._Expected
    names: Dict[int, str]  # the keywords of the run that are to be there
    gone: Tuple[int, ...]


def _assignments(conn: CatalogConnection, tag: int) -> List[Tuple[int, int]]:
    return [
        (int(r[0]), int(r[1]))
        for r in conn.query(
            "select id_local, image from AgLibraryKeywordImage where tag = ? order by id_local",
            (tag,),
        )
    ]


def _whole_row(conn: CatalogConnection, table: str, column: str, tag: int) -> Optional[dict]:
    if not writing._has_table(conn, table):
        return None
    row = conn.query_one("select * from {t} where {c} = ?".format(t=table, c=column), (tag,))
    return dict(row) if row is not None else None


def _insert(conn: CatalogConnection, table: str, row: Mapping[str, object]) -> None:
    conn.connection.execute(
        "insert into {t} ({c}) values ({m})".format(
            t=table, c=", ".join(row), m=", ".join("?" * len(row))
        ),
        tuple(row.values()),
    )


def _delete_keywords(conn: CatalogConnection, tags: Sequence[int]) -> None:
    db = conn.connection
    db.executemany("delete from AgLibraryKeyword where id_local = ?", [(t,) for t in tags])
    if writing._has_table(conn, "AgLibraryKeywordPopularity"):
        db.executemany(
            "delete from AgLibraryKeywordPopularity where tag = ?", [(float(t),) for t in tags]
        )


def _write(plan: CorrectionPlan, journal: Journal, progress: Progress) -> _Expected:
    with open_catalog(plan.catalog, writable=True) as conn:
        db = conn.connection
        try:
            db.execute("begin immediate")
            # Looked at a minute ago, and Lightroom may have been open since.
            if _plan_in(conn, dict(plan.wanted)) != plan:
                raise _error(
                    "the library has changed in the meantime -- please look at it again",
                    "die Bibliothek hat sich inzwischen geändert -- bitte noch einmal ansehen",
                )
            before, now = writing._counts(conn), writing.lightroom_time()
            names: Dict[int, str] = {}
            gone: List[int] = []
            made: Dict[Tuple[int, str], int] = {}
            added: List[Tuple[int, int, int]] = []
            removed = 0
            touched: Set[int] = set()
            for number, change in enumerate(plan.changes):
                writing.say(progress, "write", number / len(plan.changes))
                if not change.merge:
                    name = change.targets[0].name
                    journal.write("rename-keyword", tag=change.tag, old=change.old, new=name)
                    _set_name(conn, change.tag, name)
                    names[change.tag] = name
                    continue
                old = _assignments(conn, change.tag)
                row = _whole_row(conn, "AgLibraryKeyword", "id_local", change.tag)
                assert row is not None  # planned a moment ago, in this transaction
                new: List[Tuple[int, int, int]] = []
                for target in change.targets:
                    tag = target.tag
                    if tag is None:
                        tag = made.get((row["parent"], _key(target.name)))
                    if tag is None:
                        tag = writing.make_keyword(conn, target.name, now, int(row["parent"]))
                        made[(row["parent"], _key(target.name))] = tag
                        journal.write("keyword-made", name=target.name, tag=tag)
                    names[tag] = target.name
                    there = {image for _id, image in _assignments(conn, tag)}
                    lacking = sorted({image for _id, image in old} - there)
                    ids = conn.allocate_ids(len(lacking)) if lacking else []
                    rows = [(i, image, tag) for i, image in zip(ids, lacking)]
                    db.executemany(
                        "insert into AgLibraryKeywordImage (id_local, image, tag) values (?, ?, ?)",
                        rows,
                    )
                    if rows:
                        db.execute(
                            "update AgLibraryKeyword set lastApplied = ? where id_local = ?",
                            (now, tag),
                        )
                    new.extend(rows)
                # Before the commit, like everything in here: a journal without
                # a "catalog-commit" describes something that never happened.
                journal.write(
                    "merge-keyword",
                    tag=change.tag,
                    old=change.old,
                    new=change.new,
                    row=row,
                    liked=_whole_row(conn, "AgLibraryKeywordPopularity", "tag", change.tag),
                    removed=[list(pair) for pair in old],
                    added=[list(line) for line in new],
                )
                db.execute("delete from AgLibraryKeywordImage where tag = ?", (change.tag,))
                added.extend(new)
                removed += len(old)
                touched |= {image for _id, image, _tag in new}
                gone.append(change.tag)
            writing._touch(conn, touched, now)
            # Renaming changes no count, so only what photographs moved to or from.
            merged = {t.tag for c in plan.changes if c.merge for t in c.targets if t.tag}
            writing._recount(conn, set(gone) | merged | set(made.values()))
            _delete_keywords(conn, gone)
            db.commit()
        except BaseException:
            db.rollback()
            raise
        journal.write("catalog-commit")
        writing.checkpoint(conn)
    counts = (before[0] + len(added) - removed, before[1] + len(made) - len(gone), before[2])
    return _Expected(writing._Expected(*counts, tuple(added)), names, tuple(gone))


def _set_name(conn: CatalogConnection, tag: int, name: str) -> None:
    conn.connection.execute(
        "update AgLibraryKeyword set name = ?, lc_name = ? where id_local = ?",
        (name, name.lower(), tag),
    )


def _problem_after(catalog: Path, expected: _Expected) -> str:
    problem = writing._problem_after(catalog, expected.counts)
    if problem:
        return problem
    try:
        with open_catalog(catalog, writable=True) as conn:
            names = {tag: row.name for tag, row in _rows(conn).items()}
            loose = conn.scalar(
                "select count(*) from AgLibraryKeywordImage"
                " where tag not in (select id_local from AgLibraryKeyword)"
            )
    except Exception as error:  # noqa: BLE001 - any doubt puts the backup back
        return str(error)
    if any(names.get(tag) != name for tag, name in expected.names.items()):
        return "keyword names"
    if any(tag in names for tag in expected.gone):
        return "merged keywords"
    return "assignments without a keyword" if loose and expected.gone else ""


def _finish(catalog: Path, backup: Path, expected: _Expected, journal: Journal, end: str) -> None:
    """Check what was written, and put the backup back where it will not do."""
    problem = _problem_after(catalog, expected)
    if problem:
        writing.restore(backup, catalog)
        journal.write(end, status="restored", error=problem)
        raise CheckFailed(
            "the check afterwards failed ({p}); the catalog was put back from its backup".format(
                p=problem
            ),
            "die Prüfung danach schlug fehl ({p}); der Katalog wurde aus der Sicherung "
            "wiederhergestellt".format(p=problem),
        )
    writing.tidy(catalog)


def apply_corrections(
    plan: CorrectionPlan, runs_dir: str | Path, reference: str = "", progress: Progress = None
) -> CorrectionResult:
    """Write what *plan* says -- all of it or none of it."""
    catalog, runs_dir = Path(plan.catalog), Path(runs_dir)
    writing._refuse_if_blocked(catalog, runs_dir, reference)
    directory = writing.run_directory(runs_dir, catalog)
    writing.say(progress, "backup")
    backup = backup_catalog(catalog, directory, writing.watch_copy(progress))
    path = build_journal_path(directory, catalog)
    with Journal(path) as journal:
        summary = {
            "tool": TOOL,
            "kind": CORRECT,
            "corrected": len(plan.changes),
            "photographs": plan.photographs,
        }
        journal.write("run-start", **journal_header(catalog, summary))
        journal.write("backup", source=str(catalog), target=str(backup))
        try:
            writing.say(progress, "write")
            expected = _write(plan, journal, progress)
        except Exception as error:  # noqa: BLE001 - reraised after journalling
            journal.write("run-end", status="failed", error=str(error))
            raise
        writing.say(progress, "check")
        _finish(catalog, backup, expected, journal, "run-end")
        journal.write("run-end", status="success")
    log.info("Corrected %d keyword(s) of %s", len(plan.changes), catalog)
    return CorrectionResult(
        str(catalog),
        tuple((change.old, change.new) for change in plan.changes),
        plan.photographs,
        str(path),
        str(backup),
    )


# -- and back ----------------------------------------------------------------


def take_back_corrections(
    journal_path: str | Path, reference: str = "", progress: Progress = None
) -> CorrectionResult:
    """Give the keywords of one run their old names and photographs again.

    Work done in Lightroom since stays: a photograph that has lost the new
    keyword in the meantime does not get the old one back.
    """
    journal_path = Path(journal_path)
    start, records = writing.story(journal_path)
    if start is None or not writing._reached_the_catalog(records):
        raise _error(
            "this run never changed the catalog -- nothing to undo",
            "dieser Lauf hat den Katalog nie geändert -- es gibt nichts zurückzunehmen",
        )
    if writing.happened(records, "undo-commit"):
        raise _error(
            "this run has been taken back already", "dieser Lauf wurde schon zurückgenommen"
        )
    catalog = Path(start["catalog"])
    writing._refuse_if_blocked(catalog, journal_path.parent, reference)
    steps = [r for r in records if r.get("event") in ("rename-keyword", "merge-keyword")]
    with open_catalog(catalog) as conn:
        _refuse_changed_since(conn, steps)  # before a copy is made for nothing
    writing.say(progress, "backup")
    directory = writing.run_directory(journal_path.parent, catalog)
    backup = backup_catalog(catalog, directory, writing.watch_copy(progress))
    with Journal(journal_path) as journal:
        journal.write("undo-start", corrected=len(steps))
        journal.write("undo-backup", source=str(catalog), target=str(backup))
        try:
            writing.say(progress, "write")
            expected, photographs = _write_back(catalog, steps, records)
        except Exception as error:  # noqa: BLE001 - reraised after journalling
            journal.write("undo-end", status="failed", error=str(error))
            raise
        writing.say(progress, "check")
        _finish(catalog, backup, expected, journal, "undo-end")
        journal.write("undo-commit", corrected=len(steps))
        journal.write("undo-end", status="success")
    return CorrectionResult(
        str(catalog),
        tuple((str(r["new"]), str(r["old"])) for r in steps),
        photographs,
        str(journal_path),
        str(backup),
    )


def _refuse_changed_since(conn: CatalogConnection, steps: Sequence[dict]) -> None:
    """Refuse where an old name cannot come back, before anything is done."""
    now = _rows(conn)
    changed = []
    ours = {int(r["tag"]) for r in steps if r["event"] == "rename-keyword"}
    taken = {(r.parent, r.name.lower()) for r in now.values() if r.tag not in ours}
    for r in steps:
        tag = int(r["tag"])
        if r["event"] == "rename-keyword":
            good = tag in now and now[tag].name == r["new"]
            parent = now[tag].parent if good else None
        else:
            parent = r["row"]["parent"]
            good = tag not in now and bool(
                conn.query("select 1 from AgLibraryKeyword where id_local = ?", (parent,))
            )
        if not good or (parent, str(r["old"]).lower()) in taken:
            changed.append(str(r["old"]))
    if changed:
        raise _error(
            "changed again in Lightroom since, so the old keyword cannot come back: {n}. "
            "Nothing was changed.",
            "seitdem in Lightroom noch einmal geändert, deshalb kann das alte Stichwort nicht "
            "zurückkommen: {n}. Es wurde nichts geändert.",
            n=", ".join(changed),
        )


def _write_back(
    catalog: Path, steps: Sequence[dict], records: Sequence[dict]
) -> Tuple[_Expected, int]:
    with open_catalog(catalog, writable=True) as conn:
        db = conn.connection
        try:
            db.execute("begin immediate")
            _refuse_changed_since(conn, steps)
            before = writing._counts(conn)
            images = {int(r[0]) for r in conn.query("select id_local from Adobe_images")}
            names: Dict[int, str] = {}
            recount: Set[int] = set()
            put_back: List[Tuple[int, int, int]] = []
            taken_off = back = 0
            for r in reversed(steps):
                tag, old = int(r["tag"]), str(r["old"])
                names[tag] = old
                if r["event"] == "rename-keyword":
                    _set_name(conn, tag, old)
                    continue
                _insert(conn, "AgLibraryKeyword", r["row"])
                back += 1
                if r.get("liked"):
                    _insert(conn, "AgLibraryKeywordPopularity", r["liked"])
                given = [tuple(int(v) for v in line) for line in r["added"]]
                there = [
                    line
                    for line in given
                    if conn.query_one(
                        "select 1 from AgLibraryKeywordImage"
                        " where id_local = ? and image = ? and tag = ?",
                        line,
                    )
                ]
                # Taken off in Lightroom since: that was a decision, too.
                dropped = {line[1] for line in given} - {line[1] for line in there}
                db.executemany(
                    "delete from AgLibraryKeywordImage where id_local = ?",
                    [(line[0],) for line in there],
                )
                taken_off += len(there)
                rows = [
                    (int(number), int(image), tag)
                    for number, image in r["removed"]
                    if int(image) in images and int(image) not in dropped
                ]
                db.executemany(
                    "insert into AgLibraryKeywordImage (id_local, image, tag) values (?, ?, ?)",
                    rows,
                )
                put_back.extend(rows)
                recount |= {tag} | {line[2] for line in given}
            gone = []
            for r in records:
                if r.get("event") != "keyword-made":
                    continue
                tag = int(r["tag"])
                current = conn.scalar(
                    "select name from AgLibraryKeyword where id_local = ?", (tag,)
                )
                if current == r["name"] and not writing._in_use(conn, tag):
                    gone.append(tag)
            writing._touch(conn, {image for _id, image, _tag in put_back}, writing.lightroom_time())
            writing._recount(conn, recount)
            _delete_keywords(conn, gone)
            db.commit()
        except BaseException:
            db.rollback()
            raise
        writing.checkpoint(conn)
    counts = (before[0] - taken_off + len(put_back), before[1] + back - len(gone), before[2])
    expected = _Expected(writing._Expected(*counts, tuple(put_back)), names, tuple(gone))
    return expected, len({image for _id, image, _tag in put_back})


__all__ = [
    "Change",
    "CorrectionPlan",
    "CorrectionResult",
    "Target",
    "apply_corrections",
    "plan_corrections",
    "take_back_corrections",
]
