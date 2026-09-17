"""Applying a plan to real, in-place catalogs -- and undoing it.

The only module in the suite allowed to write to a *live* ``.lrcat``. Exactly
one column changes per root folder
(``AgLibraryRootFolder.absolutePath``), and the same discipline
LR-FolderCraft uses for a whole folder tree applies here to a single value:
verified backup first, every action journalled before it is attempted, and
nothing committed until every candidate for a catalog has succeeded.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Dict, List, NamedTuple

from ..catalog.db import CatalogError, CatalogLockedError, is_locked, lock_file_for, open_catalog
from ..executor import ExecutionError, backup_catalog
from ..journal import Journal, build_journal_path, journal_header, read_journal
from ..logging_setup import get_logger
from . import LinkRepairError
from .plan import Candidate, LinkRepairPlan

log = get_logger("linkrepair.apply")


class Relinked(NamedTuple):
    catalog_path: str
    root_id: int
    was: str
    now: str


class LinkRepairResult(NamedTuple):
    relinked: List[Relinked]
    journal_paths: List[str]
    backup_paths: List[str]
    errors: List[str]


def _by_catalog(candidates: List[Candidate]) -> Dict[str, List[Candidate]]:
    grouped: Dict[str, List[Candidate]] = {}
    for candidate in candidates:
        grouped.setdefault(candidate.catalog_path, []).append(candidate)
    return grouped


def apply_plan(plan: LinkRepairPlan, journal_dir: Path) -> LinkRepairResult:
    """Repoint every proven candidate in *plan*, one catalog at a time.

    Only :attr:`LinkRepairPlan.actionable` candidates are touched -- anything
    the plan could not prove a new location for is left exactly as it was, in
    the catalog and in the result.
    """
    relinked: List[Relinked] = []
    journal_paths: List[str] = []
    backup_paths: List[str] = []
    errors: List[str] = []
    journal_dir = Path(journal_dir)

    for catalog_path, group in _by_catalog(plan.actionable).items():
        path = Path(catalog_path)
        try:
            if is_locked(path):
                raise CatalogLockedError(
                    "{c} is locked by Lightroom ({l}). Close Lightroom Classic "
                    "before running LR-LinkRepair.".format(c=path, l=lock_file_for(path).name)
                )
            backup = backup_catalog(path, journal_dir / "backups")
            journal_path = build_journal_path(journal_dir, path)
            with Journal(journal_path) as journal:
                summary = {"candidates": [dict(c._asdict()) for c in group]}
                journal.write("run-start", **journal_header(path, summary))
                journal.write("backup", source=str(path), target=str(backup))
                try:
                    with open_catalog(path, writable=True) as conn:
                        for candidate in group:
                            journal.write(
                                "relink-begin",
                                root_id=candidate.root_id,
                                was=candidate.was,
                                now=candidate.proposed,
                            )
                            conn.connection.execute(
                                "update AgLibraryRootFolder set absolutePath = ?"
                                " where id_local = ?",
                                (candidate.proposed, candidate.root_id),
                            )
                            journal.write("relink-done", root_id=candidate.root_id)
                        conn.connection.commit()
                        journal.write("catalog-commit")
                except Exception as exc:  # noqa: BLE001 - reraised after journalling
                    journal.write("run-end", status="failed", error=str(exc))
                    raise
                journal.write("run-end", status="success")
            for candidate in group:
                relinked.append(
                    Relinked(
                        catalog_path=str(path),
                        root_id=candidate.root_id,
                        was=candidate.was,
                        now=candidate.proposed or "",
                    )
                )
            journal_paths.append(str(journal_path))
            backup_paths.append(str(backup))
        except (CatalogError, ExecutionError) as exc:
            errors.append("{p}: {e}".format(p=path, e=exc))

    return LinkRepairResult(relinked, journal_paths, backup_paths, errors)


def undo(journal_path: str | Path) -> Path:
    """Restore a catalog to exactly what it was before an :func:`apply_plan` run.

    Restoring the whole file from its verified backup rather than reversing
    the recorded column values -- simpler, and just as correct since nothing
    else about the catalog was touched between backup and commit.
    """
    records = read_journal(journal_path)
    start = next((r for r in records if r.get("event") == "run-start"), None)
    backup = next((r for r in records if r.get("event") == "backup"), None)
    succeeded = any(r.get("event") == "run-end" and r.get("status") == "success" for r in records)
    if start is None or backup is None:
        raise LinkRepairError("journal is incomplete -- cannot undo")
    if not succeeded:
        raise LinkRepairError("this run did not complete successfully -- nothing to undo")
    catalog_path = Path(start["catalog"])
    backup_path = Path(backup["target"])
    if not backup_path.exists():
        raise LinkRepairError("backup {b} no longer exists".format(b=backup_path))
    if is_locked(catalog_path):
        raise CatalogLockedError(
            "{c} is locked by Lightroom. Close Lightroom Classic before undoing.".format(
                c=catalog_path
            )
        )
    shutil.copy2(str(backup_path), str(catalog_path))
    log.info("Restored %s from %s", catalog_path, backup_path)
    return catalog_path
