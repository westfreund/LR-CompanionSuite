"""Hanging the keywords on the photographs, and taking exactly them off again.

What has to be written was read off a real library rather than assumed: two of
Lightroom's own backups, with 51,165 keywords given to 10,027 photographs in
between, compared table by table. Lightroom

* makes a row in ``AgLibraryKeyword`` below the root keyword. ``genealogy``
  spells the way down in ids, **each with its number of digits in front**:
  keyword 94417 below 94387 is ``/594387/594417``. Times are seconds since
  1 January 2001, as real numbers;
* makes a row in ``AgLibraryKeywordImage`` per photograph, ids out of the one
  catalog-wide counter;
* raises ``touchCount`` and sets ``touchTime`` on the photograph;
* keeps two derived tables for its keyword suggestions: how often each keyword
  is used, and how often each pair is used together. Both agree with the
  assignments to the last row, in both catalogs looked at -- so they are
  counted afresh here for the keywords a run touches;
* changes **nothing** in ``Adobe_AdditionalMetadata``: of those 10,027
  photographs not one had its XMP block rewritten. Nor does it always raise the
  cloud-sync counter -- 1,221 of them kept theirs. Both are left alone here.

The keywords are therefore in the catalog, which is where Lightroom searches.
They reach the photographs' own files the way all others do: *Metadata > Save
Metadata to Files*, and that stays the photographer's decision.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

import shutil
import sqlite3
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Dict, Iterable, List, NamedTuple, Optional, Sequence, Set, Tuple

from ..catalog.db import CatalogConnection, has_pending_wal, is_locked, open_catalog
from ..executor import backup_catalog
from ..journal import JOURNAL_SUFFIX, Journal, build_journal_path, journal_header, read_journal
from ..logging_setup import get_logger
from . import CheckFailed, KeywordCraftError
from .plan import KeywordPlan, blocking, check_library, plan_in, root_tag
from .words import key_of

log = get_logger("keywordcraft.apply")

#: Where Lightroom's clock starts.
_EPOCH = datetime(2001, 1, 1, tzinfo=timezone.utc)

#: The journal marks its runs, so that an undo never acts on another tool's.
TOOL = "keywordcraft"

#: And those that renamed folders instead of adding keywords, see rename.py.
RENAME = "rename"

#: And those that renamed or merged keywords, see correct.py.
CORRECT = "correct"

#: Told which step is under way -- ``backup``, ``write`` or ``check`` -- and how
#: much of the whole run is done, from 0 to 1. A key rather than a sentence, so
#: that each front end can say it in its own language.
Progress = Optional[Callable[[str, float], None]]

#: Where each step begins. The copy is written once and read twice, which on a
#: large library is nearly all there is to wait for.
_BEGINS = {"backup": 0.0, "write": 0.7, "check": 0.85}


class KeywordResult(NamedTuple):
    assignments: int
    photographs: int
    new_keywords: Tuple[str, ...]
    journal: str
    backup: str


class UndoResult(NamedTuple):
    catalog: str
    removed: int
    #: Assignments of the run that were gone already -- taken off in Lightroom.
    gone_already: int
    keywords_removed: Tuple[str, ...]
    #: Keywords the run made that stay, because something else uses them now.
    keywords_kept: Tuple[str, ...]
    backup: str


class Run(NamedTuple):
    """One earlier run, as its journal tells it."""

    journal: str
    when: str
    catalog: str
    assignments: int
    photographs: int
    finished: bool
    undone: bool
    folders: int = 0  # renamed by it, where that is what the run did
    interrupted: bool = False  # cut short between disk and catalog
    corrected: int = 0  # keywords renamed or merged by it


def lightroom_time(moment: Optional[datetime] = None) -> float:
    return ((moment or datetime.now(timezone.utc)) - _EPOCH).total_seconds()


def genealogy_step(tag: int) -> str:
    return "/{n}{t}".format(n=len(str(tag)), t=tag)


def say(progress: Progress, step: str, share: float = 0.0) -> None:
    """Report that *share* of *step* is done, as a share of the whole run."""
    if not share:
        log.info("Step: %s", step)
    if progress is None:
        return
    begin = _BEGINS[step]
    end = min((b for b in _BEGINS.values() if b > begin), default=1.0)
    progress(step, begin + (end - begin) * min(share, 1.0))


def watch_copy(progress: Progress) -> Optional[Callable[[int, int], None]]:
    if progress is None:
        return None
    return lambda done, total: say(progress, "backup", done / total if total else 1.0)


def run_directory(runs_dir: Path, catalog: Path) -> Path:
    """A folder of its own for this run.

    Names carry the time to the second, and two runs in one second would share
    a journal -- and the second backup would replace the first.
    """
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    for attempt in range(1, 1000):
        name = "{c}-{s}".format(c=catalog.stem, s=stamp)
        directory = Path(runs_dir) / (name if attempt == 1 else "{n}-{a}".format(n=name, a=attempt))
        try:
            directory.mkdir(parents=True)
            return directory
        except FileExistsError:
            continue
    raise KeywordCraftError(
        "could not make a folder for this run in {d}".format(d=runs_dir),
        "in {d} ließ sich kein Ordner für diesen Lauf anlegen".format(d=runs_dir),
    )


def _refuse_if_blocked(catalog: Path, runs_dir: Path, reference: str) -> None:
    problems = blocking(check_library(catalog, runs_dir, reference))
    if problems:
        raise KeywordCraftError(
            " ".join(check.message_en for check in problems),
            " ".join(check.message_de for check in problems),
        )


def _has_table(conn: CatalogConnection, name: str) -> bool:
    return bool(conn.query("select 1 from sqlite_master where type='table' and name = ?", (name,)))


def _has_columns(conn: CatalogConnection, table: str, *columns: str) -> bool:
    present = {row[1] for row in conn.query("pragma table_info({t})".format(t=table))}
    return set(columns) <= present


def _in_pieces(items: Sequence, size: int = 500) -> Iterable[Sequence]:
    for start in range(0, len(items), size):
        yield items[start : start + size]


# -- writing -----------------------------------------------------------------


def composed(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def make_keyword(
    conn: CatalogConnection, text: str, now: float, parent: Optional[int] = None
) -> int:
    root = parent if parent is not None else root_tag(conn)
    above = conn.scalar("select genealogy from AgLibraryKeyword where id_local = ?", (root,))
    tag = conn.allocate_ids(1)[0]
    conn.connection.execute(
        "insert into AgLibraryKeyword (id_local, id_global, dateCreated, genealogy,"
        " includeOnExport, includeParents, includeSynonyms, lastApplied, lc_name, name, parent)"
        " values (?, ?, ?, ?, 1, 1, 1, ?, ?, ?, ?)",
        (
            tag,
            conn.new_id_global(),
            now,
            str(above or genealogy_step(root)) + genealogy_step(tag),
            now,
            text.lower(),
            text,
            root,
        ),
    )
    if _has_columns(conn, "AgLibraryKeyword", "imageCountCache"):
        # The column's default is -1; what Lightroom itself leaves is nothing.
        conn.connection.execute(
            "update AgLibraryKeyword set imageCountCache = null where id_local = ?", (tag,)
        )
    return tag


def _touch(conn: CatalogConnection, images: Iterable[int], now: float) -> None:
    if not _has_columns(conn, "Adobe_images", "touchCount", "touchTime"):
        return
    conn.connection.executemany(
        "update Adobe_images set touchCount = coalesce(touchCount, 0) + 1, touchTime = ?"
        " where id_local = ?",
        [(now, image) for image in sorted(images)],
    )


def _recount(conn: CatalogConnection, tags: Set[int]) -> None:
    """Bring the two tables behind Lightroom's suggestions in line again."""
    ordered = sorted(tags)
    if _has_table(conn, "AgLibraryKeywordPopularity"):
        for tag in ordered:
            used = float(
                conn.scalar("select count(*) from AgLibraryKeywordImage where tag = ?", (tag,))
            )
            row = conn.query_one(
                "select id_local, occurrences, popularity from AgLibraryKeywordPopularity"
                " where tag = ?",
                (float(tag),),
            )
            if row is None:
                conn.connection.execute(
                    "insert into AgLibraryKeywordPopularity (id_local, occurrences, popularity,"
                    " tag) values (?, ?, ?, ?)",
                    (conn.allocate_ids(1)[0], used, used, float(tag)),
                )
            else:
                # Popularity fades with time in Lightroom and only ranks its
                # suggestions; it moves by what was added or taken away.
                liked = max(0.0, float(row["popularity"]) + used - float(row["occurrences"]))
                conn.connection.execute(
                    "update AgLibraryKeywordPopularity set occurrences = ?, popularity = ?"
                    " where id_local = ?",
                    (used, liked, row["id_local"]),
                )
    if _has_table(conn, "AgLibraryKeywordCooccurrence"):
        db = conn.connection
        db.execute("create temp table if not exists lrkc_tags (tag integer primary key)")
        db.execute("delete from lrkc_tags")
        db.executemany("insert into lrkc_tags values (?)", [(tag,) for tag in ordered])
        for column in ("tag1", "tag2"):
            db.execute(
                "delete from AgLibraryKeywordCooccurrence"
                " where {c} in (select cast(tag as real) from lrkc_tags)".format(c=column)
            )
        db.execute(
            "insert into AgLibraryKeywordCooccurrence (tag1, tag2, value)"
            " select cast(a.tag as real), cast(b.tag as real), cast(count(*) as real)"
            " from AgLibraryKeywordImage a join AgLibraryKeywordImage b"
            " on a.image = b.image and a.tag <> b.tag"
            " where a.tag in (select tag from lrkc_tags) or b.tag in (select tag from lrkc_tags)"
            " group by a.tag, b.tag"
        )


def _same(first: KeywordPlan, second: KeywordPlan) -> bool:
    def essence(plan: KeywordPlan) -> List[tuple]:
        return [(a.folder_id, key_of(a.text), a.tag, a.images) for a in plan.wanted]

    return essence(first) == essence(second)


def apply_plan(
    plan: KeywordPlan,
    runs_dir: str | Path,
    reference: str = "",
    progress: Progress = None,
) -> KeywordResult:
    """Write what *plan* says -- all of it or none of it."""
    if not plan.wanted:
        raise KeywordCraftError(
            "nothing is missing, so there is nothing to write",
            "es fehlt nichts, also gibt es nichts zu schreiben",
        )
    catalog, runs_dir = Path(plan.catalog), Path(runs_dir)
    _refuse_if_blocked(catalog, runs_dir, reference)

    directory = run_directory(runs_dir, catalog)
    say(progress, "backup")
    backup = backup_catalog(catalog, directory, watch_copy(progress))
    journal_path = build_journal_path(directory, catalog)
    with Journal(journal_path) as journal:
        summary = {
            "tool": TOOL,
            "assignments": plan.assignments,
            "photographs": plan.photographs,
            "new_keywords": list(plan.new_keywords),
            "folders": [folder.full_path for folder in plan.folders],
        }
        journal.write("run-start", **journal_header(catalog, summary))
        journal.write("backup", source=str(catalog), target=str(backup))
        try:
            say(progress, "write")
            expected = _write(plan, journal, progress)
        except Exception as error:  # noqa: BLE001 - reraised after journalling
            # Nothing reached the catalog: it was one transaction.
            journal.write("run-end", status="failed", error=str(error))
            raise
        say(progress, "check")
        problem = _problem_after(catalog, expected)
        if problem:
            restore(backup, catalog)
            journal.write("run-end", status="restored", error=problem)
            raise CheckFailed(
                "the check after writing failed ({p}); the catalog was put back from its "
                "backup".format(p=problem),
                "die Prüfung nach dem Schreiben schlug fehl ({p}); der Katalog wurde aus der "
                "Sicherung wiederhergestellt".format(p=problem),
            )
        tidy(catalog)
        journal.write("run-end", status="success")
    log.info("Wrote %d assignment(s) to %s", plan.assignments, catalog)
    return KeywordResult(
        plan.assignments, plan.photographs, plan.new_keywords, str(journal_path), str(backup)
    )


class _Expected(NamedTuple):
    """What the catalog has to hold once the run is over."""

    assignments: int
    keywords: int
    images: int
    rows: Tuple[Tuple[int, int, int], ...]


def _counts(conn: CatalogConnection) -> Tuple[int, int, int]:
    return tuple(  # type: ignore[return-value]
        int(conn.scalar("select count(*) from {t}".format(t=table)))
        for table in ("AgLibraryKeywordImage", "AgLibraryKeyword", "Adobe_images")
    )


def _write(plan: KeywordPlan, journal: Journal, progress: Progress = None) -> _Expected:
    with open_catalog(plan.catalog, writable=True) as conn:
        db = conn.connection
        try:
            db.execute("begin immediate")
            # Looked at a minute ago, and Lightroom may have been open since.
            if not _same(plan, plan_in(conn, plan.folders, plan.options, plan.left_out)):
                raise KeywordCraftError(
                    "the library has changed since the preview -- please look at it again",
                    "die Bibliothek hat sich seit der Vorschau geändert -- bitte noch einmal "
                    "ansehen",
                )
            before = _counts(conn)
            now = lightroom_time()
            tags: Dict[str, int] = {}
            written: List[Tuple[int, int, int]] = []
            for number, addition in enumerate(plan.wanted):
                say(progress, "write", number / len(plan.wanted))
                name = key_of(addition.text)
                tag = addition.tag if addition.tag is not None else tags.get(name)
                if tag is None:
                    journal.write("keyword-begin", name=addition.text)
                    tag = make_keyword(conn, addition.text, now)
                    journal.write("keyword-made", name=addition.text, tag=tag)
                tags[name] = tag
                ids = conn.allocate_ids(len(addition.images))
                rows = [(row, image, tag) for row, image in zip(ids, addition.images)]
                journal.write(
                    "assign-begin",
                    name=addition.text,
                    tag=tag,
                    rows=[[row, image] for row, image, _tag in rows],
                )
                db.executemany(
                    "insert into AgLibraryKeywordImage (id_local, image, tag) values (?, ?, ?)",
                    rows,
                )
                db.execute(
                    "update AgLibraryKeyword set lastApplied = ? where id_local = ?", (now, tag)
                )
                written.extend(rows)
            _touch(conn, {image for _row, image, _tag in written}, now)
            _recount(conn, set(tags.values()))
            db.commit()
        except BaseException:
            db.rollback()
            raise
        journal.write("catalog-commit")
        checkpoint(conn)
    return _Expected(
        before[0] + len(written), before[1] + len(plan.new_keywords), before[2], tuple(written)
    )


def checkpoint(conn: CatalogConnection) -> None:
    """Fold the write-ahead log into the catalog, so that the file is whole."""
    try:
        conn.connection.execute("pragma wal_checkpoint(truncate)").fetchall()
    except sqlite3.Error as error:  # pragma: no cover - closing does it as well
        log.warning("Checkpoint failed: %s", error)


def _problem_after(catalog: Path, expected: _Expected) -> str:
    """What is wrong with the catalog as it now is, or nothing."""
    try:
        # Writable, though nothing is written: a read-only connection to a
        # catalog in WAL mode leaves an empty log behind when it closes, and
        # on exFAT it would not look at a log at all.
        with open_catalog(catalog, writable=True) as conn:
            if not conn.integrity_ok():
                return "integrity check"
            if _counts(conn) != (expected.assignments, expected.keywords, expected.images):
                return "row counts"
            if conn.entity_id_counter_type() == "text":
                return "id counter"
            counter = conn.peek_entity_id_counter()
            for piece in _in_pieces(expected.rows):
                marks = ",".join("?" * len(piece))
                found = {
                    tuple(row)
                    for row in conn.query(
                        "select id_local, image, tag from AgLibraryKeywordImage"
                        " where id_local in ({m})".format(m=marks),
                        tuple(row[0] for row in piece),
                    )
                }
                if found != set(piece):
                    return "assignments"
            if any(row[0] >= counter for row in expected.rows):
                return "id counter"
    except Exception as error:  # noqa: BLE001 - any doubt puts the backup back
        return str(error)
    return ""


def tidy(catalog: Path) -> None:
    """Take away the empty log this run leaves beside the catalog.

    On exFAT, SQLite does not remove it when it closes. It holds nothing, and
    it would look like a library that was not closed cleanly. One that does
    hold something is never touched, nor is anything once Lightroom is there.
    """
    if has_pending_wal(catalog) or is_locked(catalog):
        return
    for suffix in ("-wal", "-shm"):
        try:
            catalog.with_name(catalog.name + suffix).unlink(missing_ok=True)
        except OSError as error:  # pragma: no cover - depends on the filesystem
            log.info("Could not remove an empty log: %s", error)


def restore(backup: str | Path, catalog: Path) -> None:
    """Put the backup back, without a log of the failed run beside it."""
    for suffix in ("-wal", "-shm"):
        # Ours, not Lightroom's: a run does not begin while one of its own is
        # there, so whatever is beside the catalog now came from this run.
        side = catalog.with_name(catalog.name + suffix)
        if side.exists():
            side.unlink()
    shutil.copy2(str(backup), str(catalog))
    log.warning("Restored %s from %s", catalog, backup)


# -- earlier runs, and taking one back ----------------------------------------


def story(journal: Path) -> Tuple[Optional[dict], List[dict]]:
    records = read_journal(journal)
    start = next((r for r in records if r.get("event") == "run-start"), None)
    if start is None or (start.get("plan") or {}).get("tool") != TOOL:
        return None, records
    return start, records


def happened(records: Sequence[dict], event: str, status: str = "") -> bool:
    return any(
        r.get("event") == event and (not status or r.get("status") == status) for r in records
    )


def _reached_the_catalog(records: Sequence[dict]) -> bool:
    return happened(records, "catalog-commit") and not happened(records, "run-end", "restored")


def runs(runs_dir: str | Path, catalog: str | Path = "") -> List[Run]:
    """Every run recorded in *runs_dir*, the newest first."""
    found = []
    for journal in Path(runs_dir).glob("*/*" + JOURNAL_SUFFIX):
        if journal.name.startswith("._"):
            continue
        try:
            start, records = story(journal)
        except (OSError, UnicodeDecodeError) as error:
            log.warning("Could not read %s: %s", journal, error)
            continue
        if start is None:
            continue
        if catalog and Path(start["catalog"]) != Path(catalog):
            continue
        summary = start["plan"]
        renaming = summary.get("kind") == RENAME
        # No end at all means the power went, or the program did.
        cut = renaming and happened(records, "folder-begin") and not happened(records, "run-end")
        cut = cut or happened(records, "run-end", "stuck")
        found.append(
            Run(
                str(journal),
                str(start.get("ts") or ""),
                str(start["catalog"]),
                int(summary.get("assignments") or 0),
                int(summary.get("photographs") or 0),
                _reached_the_catalog(records) or cut,
                happened(records, "undo-commit"),
                int(summary.get("folders") or 0) if renaming else 0,
                cut,
                int(summary.get("corrected") or 0),
            )
        )
    return sorted(found, key=lambda run: (run.when, run.journal), reverse=True)


class Details(NamedTuple):
    """What one run did, for somebody deciding whether to take it back."""

    folders: Tuple[str, ...]  # whose photographs got keywords
    keywords: Tuple[Tuple[str, int, bool], ...]  # name, photographs, made by the run
    renamed: Tuple[Tuple[str, str], ...]  # folders or keywords, old and new


def details(journal: str | Path) -> Details:
    start, records = story(Path(journal))
    made = {r["name"] for r in records if r.get("event") == "keyword-made"}
    counts: Dict[str, int] = {}
    for r in records:
        if r.get("event") == "assign-begin":
            counts[str(r["name"])] = counts.get(str(r["name"]), 0) + len(r["rows"])
    folders = ((start or {}).get("plan") or {}).get("folders")
    return Details(
        tuple(str(f) for f in folders) if isinstance(folders, list) else (),
        tuple((name, count, name in made) for name, count in counts.items()),
        tuple(
            (str(r["old"]), str(r["new"]))
            for r in records
            if r.get("event") in ("folder-begin", "rename-keyword", "merge-keyword")
        ),
    )


def undo(
    journal_path: str | Path,
    reference: str = "",
    progress: Progress = None,
) -> UndoResult:
    """Take off exactly what one run put on.

    Deliberately not by copying the backup back: by the time somebody wants
    this, they may have worked in Lightroom for an evening, and the old file
    would take that evening with it. Each assignment is removed only where the
    very row the run wrote is still there.
    """
    journal_path = Path(journal_path)
    if not journal_path.is_file():
        raise KeywordCraftError(
            "no journal at {p}".format(p=journal_path),
            "kein Protokoll unter {p}".format(p=journal_path),
        )
    start, records = story(journal_path)
    if start is None:
        raise KeywordCraftError(
            "this is not the journal of an LR-KeywordCraft run",
            "das ist nicht das Protokoll eines Laufs von LR-KeywordCraft",
        )
    if start["plan"].get("kind") == RENAME:
        raise KeywordCraftError(
            "this run renamed folders; it added no keywords",
            "dieser Lauf hat Ordner umbenannt und keine Stichwörter ergänzt",
        )
    if start["plan"].get("kind") == CORRECT:
        raise KeywordCraftError(
            "this run corrected keywords; it added none",
            "dieser Lauf hat Stichwörter berichtigt und keine ergänzt",
        )
    if not _reached_the_catalog(records):
        raise KeywordCraftError(
            "this run never changed the catalog -- nothing to undo",
            "dieser Lauf hat den Katalog nie geändert -- es gibt nichts zurückzunehmen",
        )
    if happened(records, "undo-commit"):
        raise KeywordCraftError(
            "this run has been taken back already",
            "dieser Lauf wurde schon zurückgenommen",
        )

    catalog = Path(start["catalog"])
    _refuse_if_blocked(catalog, journal_path.parent, reference)
    rows = [
        (int(row), int(image), int(r["tag"]))
        for r in records
        if r.get("event") == "assign-begin"
        for row, image in r["rows"]
    ]
    made = [(int(r["tag"]), str(r["name"])) for r in records if r.get("event") == "keyword-made"]

    say(progress, "backup")
    directory = run_directory(journal_path.parent, catalog)
    backup = backup_catalog(catalog, directory, watch_copy(progress))
    with Journal(journal_path) as journal:
        journal.write("undo-start", assignments=len(rows))
        journal.write("undo-backup", source=str(catalog), target=str(backup))
        try:
            say(progress, "write")
            removed, dropped, kept, expected = _take_back(catalog, rows, made, journal)
        except Exception as error:  # noqa: BLE001 - reraised after journalling
            journal.write("undo-end", status="failed", error=str(error))
            raise
        say(progress, "check")
        problem = _problem_after(catalog, expected)
        if problem:
            restore(backup, catalog)
            journal.write("undo-end", status="restored", error=problem)
            raise CheckFailed(
                "the check after undoing failed ({p}); the catalog was put back as it was".format(
                    p=problem
                ),
                "die Prüfung nach dem Zurücknehmen schlug fehl ({p}); der Katalog ist wieder "
                "wie zuvor".format(p=problem),
            )
        tidy(catalog)
        journal.write("undo-commit", removed=removed)
        journal.write("undo-end", status="success")
    return UndoResult(
        str(catalog), removed, len(rows) - removed, tuple(dropped), tuple(kept), str(backup)
    )


def _take_back(
    catalog: Path, rows: Sequence[Tuple[int, int, int]], made: Sequence[tuple], journal: Journal
) -> Tuple[int, List[str], List[str], _Expected]:
    with open_catalog(catalog, writable=True) as conn:
        db = conn.connection
        try:
            db.execute("begin immediate")
            before = _counts(conn)
            there = [
                row
                for row in rows
                if conn.query_one(
                    "select 1 from AgLibraryKeywordImage"
                    " where id_local = ? and image = ? and tag = ?",
                    row,
                )
            ]
            journal.write("undo-rows", rows=[row[0] for row in there])
            db.executemany(
                "delete from AgLibraryKeywordImage where id_local = ? and image = ? and tag = ?",
                there,
            )
            dropped, kept = [], []
            for tag, name in made:
                current = conn.scalar(
                    "select name from AgLibraryKeyword where id_local = ?", (tag,)
                )
                if current is None:
                    continue  # deleted in Lightroom in the meantime
                if current != name or _in_use(conn, tag):
                    kept.append(str(current))
                    continue
                journal.write("undo-keyword", tag=tag, name=name)
                db.execute("delete from AgLibraryKeyword where id_local = ?", (tag,))
                dropped.append((tag, name))
            _touch(conn, {image for _row, image, _tag in there}, lightroom_time())
            gone = {tag for tag, _name in dropped}
            _recount(conn, {tag for _row, _image, tag in there} | gone)
            if _has_table(conn, "AgLibraryKeywordPopularity"):
                db.executemany(
                    "delete from AgLibraryKeywordPopularity where tag = ?",
                    [(float(tag),) for tag in gone],
                )
            db.commit()
        except BaseException:
            db.rollback()
            raise
        checkpoint(conn)
    expected = _Expected(before[0] - len(there), before[1] - len(dropped), before[2], ())
    return len(there), [name for _tag, name in dropped], kept, expected


def _in_use(conn: CatalogConnection, tag: int) -> bool:
    """Whether anything hangs on a keyword besides what the run put there."""
    for table, column in (
        ("AgLibraryKeywordImage", "tag"),
        ("AgLibraryKeyword", "parent"),
        ("AgLibraryKeywordSynonym", "keyword"),
        ("AgLibraryKeywordFace", "tag"),
    ):
        if _has_table(conn, table) and conn.query_one(
            "select 1 from {t} where {c} = ? limit 1".format(t=table, c=column), (tag,)
        ):
            return True
    return False


__all__ = ["Details", "KeywordResult", "Run", "UndoResult", "apply_plan", "details", "runs", "undo"]
