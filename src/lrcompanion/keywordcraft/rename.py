"""Putting a folder's name right, on the disk and in the catalog together.

What Lightroom itself does was read off two of its own backups of a real
library, between which six folders holding 766 photographs had been renamed in
Lightroom: the folder keeps its row and its ids, ``pathFromRoot`` changes, and
**nothing else does** -- not one photograph was touched for it.

Two places that have to agree are the whole difficulty. If one stays behind,
Lightroom no longer finds the photographs. So:

* the directory is renamed while the catalog's transaction is open, and the
  transaction is committed last. Any error puts the directories back;
* every step is in the journal before it is taken, so that a run cut short by a
  power failure can still be told from one that finished, and put right;
* the name is **read back from the disk** and that spelling goes into the
  catalog. An exFAT drive hands back ``ü`` as two characters where the internal
  disk keeps one, and Lightroom's catalogs follow their disk in both cases.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

import os
import re
import sqlite3
import unicodedata
from pathlib import Path
from typing import Dict, Iterable, List, Mapping, NamedTuple, Optional, Sequence, Tuple

from ..catalog.db import CatalogConnection, open_catalog, read_only
from ..executor import backup_catalog
from ..journal import Journal, build_journal_path, journal_header
from ..logging_setup import get_logger
from . import CheckFailed, KeywordCraftError
from . import apply as writing
from .apply import CORRECT, RENAME, TOOL, Progress, composed
from .correct import take_back_corrections
from .hints import DICTIONARY, SIMILAR, hints_for, replaced
from .plan import Folder, blocking, check_library, libraries_in_the_index, read_folders, texts_in
from .spelling import SILENT, Spelling
from .words import Options, key_of, words_in

log = get_logger("keywordcraft.rename")

#: Checks that only matter to somebody writing keywords.
ONLY_FOR_KEYWORDS = frozenset({"keyword-list", "keyword-tables", "id-counter-type"})

#: What a folder name may not contain. Windows is the strictest, and a photo
#: drive is carried from one computer to another.
_FORBIDDEN = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


class Step(NamedTuple):
    """One directory getting one new name."""

    folder: int
    root: str
    old: str  # below the root, trailing slash, as it is when the step's turn comes
    new: str


class RenamePlan(NamedTuple):
    catalog: str
    steps: Tuple[Step, ...]
    #: Photographs in these folders and everything below them.
    photographs: int
    #: Every folder whose path changes: id to path before and after.
    paths: Tuple[Tuple[int, str, str], ...]


class RenameResult(NamedTuple):
    catalog: str
    folders: int
    photographs: int
    journal: str
    backup: str


class Shared(NamedTuple):
    """Other libraries with photographs in the same folders."""

    using: Tuple[str, ...]
    unread: Tuple[str, ...]  # could not be asked


def last_name(path: str) -> str:
    return path.rstrip("/").rpartition("/")[2]


def _above(path: str) -> str:
    head = path.rstrip("/").rpartition("/")[0]
    return head + "/" if head else ""


def _checked_name(name: str) -> str:
    name = composed(str(name)).strip()
    bad = (
        not name
        or _FORBIDDEN.search(name)
        or name.startswith(".")
        or name.endswith(".")
        or len(unicodedata.normalize("NFD", name).encode("utf-8")) > 255
    )
    if bad:
        raise KeywordCraftError(
            "“{n}” cannot be a folder name. Not allowed are an empty name, a dot at either "
            'end, and < > : " / \\ | ? *'.format(n=name),
            "„{n}“ geht nicht als Ordnername. Nicht erlaubt sind ein leerer Name, ein Punkt am "
            'Anfang oder Ende und < > : " / \\ | ? *'.format(n=name),
        )
    return name


# -- planning ----------------------------------------------------------------


def _plan_in(conn: CatalogConnection, wanted: Mapping[int, str]) -> RenamePlan:
    folders = {folder.id: folder for folder in read_folders(conn)}
    now = {number: folder.path for number, folder in folders.items()}
    unknown = [number for number in wanted if number not in folders]
    if unknown or not wanted:
        raise KeywordCraftError(
            "this folder is no longer in the library",
            "diesen Ordner gibt es in der Bibliothek nicht mehr",
        )
    steps = []
    # The deepest first, so that no step moves the ground under a later one.
    for number in sorted(wanted, key=lambda n: (-folders[n].path.count("/"), folders[n].path)):
        folder, old = folders[number], now[number]
        if not old:
            raise KeywordCraftError(
                "{p} is where the library begins and cannot be renamed here".format(p=folder.root),
                "{p} ist der Stammordner und lässt sich hier nicht umbenennen".format(
                    p=folder.root
                ),
            )
        name = _checked_name(wanted[number])
        if name == composed(last_name(old)):
            raise KeywordCraftError(
                "the folder is called “{n}” already".format(n=name),
                "der Ordner heißt schon „{n}“".format(n=name),
            )
        new = _above(old) + name + "/"
        below = [n for n, p in now.items() if _same_root(folders, n, number) and p.startswith(old)]
        for other, path in now.items():
            taken = key_of(path).startswith(key_of(new))
            if taken and other not in below and _same_root(folders, other, number):
                raise _taken(name)
        for other in below:
            now[other] = new + now[other][len(old) :]
        steps.append(Step(number, folder.root, old, new))
    changed = [n for n in sorted(now) if now[n] != folders[n].path]
    return RenamePlan(
        str(conn.path),
        tuple(steps),
        sum(folders[n].photos for n in changed),
        tuple((n, folders[n].path, now[n]) for n in changed),
    )


def _same_root(folders: Mapping[int, Folder], first: int, second: int) -> bool:
    return folders[first].root_id == folders[second].root_id


def _taken(name: str) -> KeywordCraftError:
    return KeywordCraftError(
        "there is a folder called “{n}” there already. Folders are not merged.".format(n=name),
        "dort gibt es schon einen Ordner „{n}“. Ordner werden nicht zusammengelegt.".format(n=name),
    )


def _refuse_by_disk(conn: CatalogConnection, plan: RenamePlan) -> None:
    """Everything about the directories that speaks against the plan."""
    roots = [str(r[0] or "") for r in conn.query("select absolutePath from AgLibraryRootFolder")]
    library = key_of(str(Path(plan.catalog).resolve()))
    for step in plan.steps:
        old, new = step.root + step.old, step.root + step.new
        if not os.path.isdir(old):
            raise KeywordCraftError(
                "the folder is not on the disk: {p}. Is the drive attached?".format(p=old),
                "der Ordner ist nicht auf der Platte: {p}. Ist das Laufwerk angeschlossen?".format(
                    p=old
                ),
            )
        if os.path.lexists(new) and not os.path.samefile(old, new):
            raise _taken(last_name(step.new))
        inside = key_of(str(Path(old).resolve())).rstrip("/") + "/"
        if library.replace("\\", "/").startswith(inside.replace("\\", "/")):
            raise KeywordCraftError(
                "the library file itself lies in {p}".format(p=old),
                "die Bibliotheksdatei selbst liegt in {p}".format(p=old),
            )
        if any(key_of(root).startswith(key_of(old)) for root in roots):
            raise KeywordCraftError(
                "{p} holds another root folder of this library; please rename it in "
                "Lightroom".format(p=old),
                "in {p} liegt ein weiterer Stammordner dieser Bibliothek; bitte in Lightroom "
                "umbenennen".format(p=old),
            )


def plan_renames(catalog: str | Path, wanted: Mapping[int, str]) -> RenamePlan:
    """What giving these folders (by id) these names would do. Only looks."""
    with open_catalog(catalog) as conn:
        plan = _plan_in(conn, wanted)
        _refuse_by_disk(conn, plan)
        return plan


def used_elsewhere(plan: RenamePlan, libraries: Optional[Iterable[tuple]] = None) -> Shared:
    """Which other libraries the index knows look into these folders too.

    Their photographs would be missing afterwards, until somebody points
    Lightroom at the new name there as well.
    """
    if libraries is None:
        libraries = libraries_in_the_index()
    places = tuple(key_of(step.root + step.old) for step in plan.steps)
    using, unread = [], []
    for name, path in libraries:
        try:
            if os.path.samefile(path, plan.catalog):
                continue
            db = read_only(path)
            try:
                rows = db.execute(
                    "select r.absolutePath || f.pathFromRoot from AgLibraryFolder f"
                    " join AgLibraryRootFolder r on r.id_local = f.rootFolder"
                ).fetchall()
            finally:
                db.close()
        except (OSError, sqlite3.Error) as error:
            log.warning("Could not ask %s: %s", path, error)
            unread.append(name)
            continue
        if any(key_of(row[0]).startswith(places) for row in rows):
            using.append(name)
    return Shared(tuple(using), tuple(unread))


def proposals(
    folders: Sequence[Folder],
    options: Options,
    existing: Mapping[str, int],
    decided: Mapping[str, str],
    spelling: Spelling = SILENT,
) -> Dict[int, str]:
    """Better names for folders, by id: slips, and what was corrected before.

    Only spelling. That ``A mit B`` makes two keywords is no reason to rename
    the folder. What the dictionary says comes last, and also of a word that is
    a keyword already: a folder is not right because the keyword is as wrong.
    """
    better = {
        hint.text: hint.proposal
        for hint in hints_for(texts_in(folders, options), existing)
        if hint.why in (SIMILAR, DICTIONARY)
    }
    chosen = {text: new for text, new in decided.items() if new and "," not in new}
    better.update(chosen)
    settled = {key_of(word) for new in chosen.values() for word in words_in(new)}
    found = {}
    for folder in folders:
        name = proposed = composed(last_name(folder.path))
        for text, new in better.items():
            proposed = replaced(proposed, composed(text), new)
        for word in words_in(proposed):
            if spelling.guess(word) and key_of(word) not in settled:
                proposed = replaced(proposed, word, spelling.guess(word))
        if proposed != name:
            found[folder.id] = proposed
    return found


# -- doing it ----------------------------------------------------------------


def _name_on_disk(parent: str, name: str) -> Optional[str]:
    """*name* as the disk spells it, or nothing where it is not there.

    Compared with case: asked for ``hafen``, a drive that ignores case would
    say yes to ``Hafen``.
    """
    try:
        return next((n for n in os.listdir(parent) if composed(n) == composed(name)), None)
    except OSError:
        return None


def _there(root: str, path: str) -> bool:
    return _name_on_disk(root + _above(path), last_name(path)) is not None


def _put_back(done: Sequence[Step], journal: Journal) -> List[str]:
    """Give directories their old names again; says which ones would not."""
    stuck = []
    for step in reversed(done):
        try:
            if _there(step.root, step.new):
                os.rename(step.root + step.new, step.root + step.old)
            journal.write("folder-put-back", folder=step.folder, old=step.old)
        except OSError as error:
            log.error("Could not rename %s back: %s", step.root + step.new, error)
            stuck.append(step.root + step.new)
    return stuck


def _stuck(stuck: Sequence[str], journal: Journal) -> CheckFailed:
    return CheckFailed(
        "something went wrong, and these folders could not be given their old names back: "
        "{f}. Journal: {j}".format(f=", ".join(stuck), j=journal.path),
        "etwas ging schief, und diese Ordner konnten ihren alten Namen nicht zurückbekommen: "
        "{f}. Protokoll: {j}".format(f=", ".join(stuck), j=journal.path),
    )


def _files_found(conn: CatalogConnection, paths: Iterable[Tuple[int, str]], root_of) -> int:
    """How many of the photographs' files are where the catalog says."""
    found = 0
    for number, path in paths:
        try:
            there = {key_of(name) for name in os.listdir(root_of[number] + path)}
        except OSError:
            continue
        rows = conn.query("select idx_filename from AgLibraryFile where folder = ?", (number,))
        found += sum(key_of(row[0]) in there for row in rows)
    return found


class _Done(NamedTuple):
    steps: Tuple[Step, ...]  # with the spelling the disk gave them
    paths: Dict[int, str]  # every folder of the library, as it has to be now
    files: int


def _write(
    plan: RenamePlan, wanted: Mapping[int, str], journal: Journal, prefix: str, progress: Progress
) -> _Done:
    with open_catalog(plan.catalog, writable=True) as conn:
        db, done = conn.connection, []
        try:
            db.execute("begin immediate")
            # Looked at a minute ago, and Lightroom may have been open since.
            if _plan_in(conn, wanted) != plan:
                raise KeywordCraftError(
                    "the library has changed in the meantime -- please look at it again",
                    "die Bibliothek hat sich inzwischen geändert -- bitte noch einmal ansehen",
                )
            _refuse_by_disk(conn, plan)
            folders = {folder.id: folder for folder in read_folders(conn)}
            paths = {number: folder.path for number, folder in folders.items()}
            root_of = {number: folder.root for number, folder in folders.items()}
            files = _files_found(conn, [(n, old) for n, old, _new in plan.paths], root_of)
            for number, step in enumerate(plan.steps):
                writing.say(progress, "write", number / len(plan.steps))
                journal.write(
                    prefix + "folder-begin",
                    folder=step.folder,
                    root=step.root,
                    old=step.old,
                    new=step.new,
                )
                os.rename(step.root + step.old, step.root + step.new)
                done.append(step)
                spelled = _name_on_disk(step.root + _above(step.new), last_name(step.new))
                if spelled is None:
                    raise KeywordCraftError(
                        "the disk did not take the name {n}".format(n=last_name(step.new)),
                        "die Platte hat den Namen {n} nicht angenommen".format(
                            n=last_name(step.new)
                        ),
                    )
                actual = _above(step.new) + spelled + "/"
                for other, path in paths.items():
                    if root_of[other] == step.root and path.startswith(step.old):
                        paths[other] = actual + path[len(step.old) :]
                journal.write(prefix + "folder-done", folder=step.folder, new=actual)
            db.executemany(
                "update AgLibraryFolder set pathFromRoot = ? where id_local = ?",
                [(paths[n], n) for n in paths if paths[n] != folders[n].path],
            )
            db.commit()
        except BaseException:
            db.rollback()
            stuck = _put_back(done, journal)
            if stuck:
                raise _stuck(stuck, journal) from None
            raise
        journal.write(prefix + "catalog-commit")
        writing.checkpoint(conn)
    return _Done(tuple(done), paths, files)


def _problem_after(plan: RenamePlan, done: _Done) -> str:
    """Whether disk and catalog say the same, or what is wrong."""
    try:
        with open_catalog(plan.catalog, writable=True) as conn:
            if not conn.integrity_ok():
                return "integrity check"
            folders = {folder.id: folder for folder in read_folders(conn)}
            if {n: folder.path for n, folder in folders.items()} != done.paths:
                return "folder paths"
            if not all(_there(step.root, done.paths[step.folder]) for step in plan.steps):
                return "folders on the disk"
            root_of = {n: folder.root for n, folder in folders.items()}
            now = [(n, done.paths[n]) for n, _old, _new in plan.paths]
            if _files_found(conn, now, root_of) != done.files:
                return "files in the folders"
    except Exception as error:  # noqa: BLE001 - any doubt puts everything back
        return str(error)
    return ""


def _refuse_if_blocked(catalog: Path, runs_dir: Path, reference: str) -> None:
    problems = [
        check
        for check in blocking(check_library(catalog, runs_dir, reference))
        if check.name not in ONLY_FOR_KEYWORDS
    ]
    if problems:
        raise KeywordCraftError(
            " ".join(check.message_en for check in problems),
            " ".join(check.message_de for check in problems),
        )


def _carry_out(
    plan: RenamePlan,
    wanted: Mapping[int, str],
    backup: Path,
    journal: Journal,
    prefix: str,
    progress: Progress,
) -> None:
    catalog, end = Path(plan.catalog), prefix + ("end" if prefix else "run-end")
    try:
        writing.say(progress, "write")
        done = _write(plan, wanted, journal, prefix, progress)
    except Exception as error:
        status = "stuck" if isinstance(error, CheckFailed) else "failed"
        journal.write(end, status=status, error=str(error))
        raise
    writing.say(progress, "check")
    problem = _problem_after(plan, done)
    if problem:
        stuck = _put_back(done.steps, journal)
        if stuck:
            journal.write(end, status="stuck", error=problem)
            raise _stuck(stuck, journal)
        writing.restore(backup, catalog)
        journal.write(end, status="restored", error=problem)
        raise CheckFailed(
            "the check afterwards failed ({p}); folders and catalog are as they were".format(
                p=problem
            ),
            "die Prüfung danach schlug fehl ({p}); Ordner und Katalog sind wieder wie zuvor".format(
                p=problem
            ),
        )
    writing.tidy(catalog)


def apply_renames(
    plan: RenamePlan, runs_dir: str | Path, reference: str = "", progress: Progress = None
) -> RenameResult:
    """Rename on the disk and in the catalog -- both, or neither."""
    catalog, runs_dir = Path(plan.catalog), Path(runs_dir)
    _refuse_if_blocked(catalog, runs_dir, reference)
    wanted = {step.folder: last_name(step.new) for step in plan.steps}
    directory = writing.run_directory(runs_dir, catalog)
    writing.say(progress, "backup")
    backup = backup_catalog(catalog, directory, writing.watch_copy(progress))
    path = build_journal_path(directory, catalog)
    with Journal(path) as journal:
        summary = {
            "tool": TOOL,
            "kind": RENAME,
            "folders": len(plan.steps),
            "photographs": plan.photographs,
        }
        journal.write("run-start", **journal_header(catalog, summary))
        journal.write("backup", source=str(catalog), target=str(backup))
        _carry_out(plan, wanted, backup, journal, "", progress)
        journal.write("run-end", status="success")
    log.info("Renamed %d folder(s) of %s", len(plan.steps), catalog)
    return RenameResult(str(catalog), len(plan.steps), plan.photographs, str(path), str(backup))


# -- and back ----------------------------------------------------------------


def _steps_of(records: Sequence[dict], event: str) -> List[Step]:
    return [
        Step(int(r["folder"]), str(r["root"]), str(r["old"]), str(r["new"]))
        for r in records
        if r.get("event") == event
    ]


def _settle(steps: Sequence[Step], names: Mapping[int, str], journal: Journal) -> None:
    """Finish off a run that was cut short between disk and catalog.

    The catalog is changed all at once or not at all, so one look at it says
    which way the directories have to go.
    """
    for step in reversed(steps):
        if names.get(step.folder) != composed(last_name(step.old)):
            return  # the catalog took the new names: nothing was left half done
        if _there(step.root, step.new) and not _there(step.root, step.old):
            if _put_back([step], journal):
                raise _stuck([step.root + step.new], journal)


def take_back_renames(
    journal_path: str | Path, reference: str = "", progress: Progress = None
) -> RenameResult:
    """Give the folders of one run their old names again.

    Like the undo for keywords, this leaves alone what was done in Lightroom
    since: folders that were added below move along, and a folder that has been
    renamed once more is not touched.
    """
    journal_path = Path(journal_path)
    start, records = writing.story(journal_path)
    steps = _steps_of(records, "folder-begin")
    if start is None or not steps or writing.happened(records, "run-end", "restored"):
        raise KeywordCraftError(
            "this run renamed nothing -- nothing to undo",
            "dieser Lauf hat nichts umbenannt -- es gibt nichts zurückzunehmen",
        )
    if writing.happened(records, "undo-commit"):
        raise KeywordCraftError(
            "this run has been taken back already", "dieser Lauf wurde schon zurückgenommen"
        )
    catalog = Path(start["catalog"])
    _refuse_if_blocked(catalog, journal_path.parent, reference)

    def names() -> Dict[int, str]:
        with open_catalog(catalog) as conn:
            return {f.id: composed(last_name(f.path)) for f in read_folders(conn)}

    with Journal(journal_path) as journal:
        # An undo that was itself cut short is the later half-done thing.
        _settle(_steps_of(records, "undo-folder-begin"), names(), journal)
        called = names()
        _settle(steps, called, journal)
        if all(called.get(s.folder) == composed(last_name(s.old)) for s in steps):
            journal.write("undo-commit", folders=len(steps))
            return RenameResult(str(catalog), len(steps), 0, str(journal_path), "")
        changed = [s for s in steps if called.get(s.folder) != composed(last_name(s.new))]
        if changed:
            raise KeywordCraftError(
                "renamed again or removed since: {f}. Nothing was changed.".format(
                    f=", ".join(last_name(s.new) for s in changed)
                ),
                "seitdem noch einmal umbenannt oder entfernt: {f}. Es wurde nichts "
                "geändert.".format(f=", ".join(last_name(s.new) for s in changed)),
            )
        wanted = {step.folder: last_name(step.old) for step in steps}
        plan = plan_renames(catalog, wanted)
        writing.say(progress, "backup")
        directory = writing.run_directory(journal_path.parent, catalog)
        backup = backup_catalog(catalog, directory, writing.watch_copy(progress))
        journal.write("undo-start", folders=len(steps))
        journal.write("undo-backup", source=str(catalog), target=str(backup))
        _carry_out(plan, wanted, backup, journal, "undo-", progress)
        journal.write("undo-commit", folders=len(steps))
        journal.write("undo-end", status="success")
    return RenameResult(str(catalog), len(steps), plan.photographs, str(journal_path), str(backup))


def take_back(journal_path: str | Path, reference: str = "", progress: Progress = None):
    """Undo a run of any kind; the journal says which it was."""
    path = Path(journal_path)
    start = writing.story(path)[0] if path.is_file() else None
    if start is not None and start["plan"].get("kind") == RENAME:
        return take_back_renames(path, reference, progress)
    if start is not None and start["plan"].get("kind") == CORRECT:
        return take_back_corrections(path, reference, progress)
    return writing.undo(path, reference, progress)


class TakenBack(NamedTuple):
    """How far taking back several runs got."""

    results: Tuple[object, ...]  # one per run taken back, the newest first
    asked: int
    error: Optional[Exception]  # what stopped it, if anything did


def take_back_all(
    journals: Iterable[str | Path], reference: str = "", progress: Progress = None
) -> TakenBack:
    """Undo several runs, always the newest first.

    A later run may rest on an earlier one: a folder renamed twice, a keyword
    one run made and the next one used. It stops at the first that cannot be
    taken back. Each run is an undo of its own with its own backup, so those
    before it stand.
    """

    def when(path: Path) -> tuple:
        start = writing.story(path)[0] if path.is_file() else None
        return (str((start or {}).get("ts") or ""), str(path))

    ordered = sorted({Path(journal) for journal in journals}, key=when, reverse=True)
    results: List[object] = []
    for number, path in enumerate(ordered):

        def part(step: str, share: float, number: int = number) -> None:
            if progress is not None:
                progress(step, (number + share) / len(ordered))

        try:
            results.append(take_back(path, reference, part))
        except Exception as error:  # noqa: BLE001 - handed on, with what was done before it
            log.error("Stopped at %s: %s", path, error)
            return TakenBack(tuple(results), len(ordered), error)
    return TakenBack(tuple(results), len(ordered), None)


__all__ = [
    "ONLY_FOR_KEYWORDS",
    "RenamePlan",
    "RenameResult",
    "Shared",
    "Step",
    "apply_renames",
    "plan_renames",
    "proposals",
    "TakenBack",
    "take_back",
    "take_back_all",
    "take_back_renames",
    "used_elsewhere",
]
