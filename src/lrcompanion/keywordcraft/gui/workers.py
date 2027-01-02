"""Background work for the LR-KeywordCraft window.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

import traceback
from pathlib import Path
from typing import NamedTuple

from PySide6.QtCore import QObject, Signal

from ...logging_setup import get_logger
from .. import CheckFailed, KeywordCraftError, default_runs_dir
from ..apply import apply_plan, runs
from ..correct import apply_corrections, plan_corrections
from ..names import load
from ..plan import (
    blocking,
    build_plan,
    check_library,
    folders_of,
    keywords_of,
    libraries_in_the_index,
    newest_version,
    reference_from_index,
)
from ..rename import apply_renames, plan_renames, take_back_all, used_elsewhere
from ..review import read_keywords, review
from ..spelling import SILENT, Spelling, look_up

log = get_logger("keywordcraft.gui.workers")


class Opened(NamedTuple):
    """A library as the window needs it: its folders, and whether it is free."""

    catalog: str
    folders: list
    checks: list
    stopping: list
    reference: str
    runs: list  # every earlier run on it, the newest first
    words: dict  # its keywords, and how many photographs carry each
    verdicts: list  # the same keywords one by one, each with its colour
    spelling: Spelling = SILENT  # what the dictionary says about all its words

    @property
    def last_run(self):
        """The newest run that can be taken back, or nothing."""
        return next((run for run in self.runs if run.finished and not run.undone), None)


class _Worker(QObject):
    """Runs :meth:`work` and reports how it went."""

    language = "en"  # the window says which, when it starts one

    #: After a failure: whether it was a plain refusal, the library untouched.
    refused = False

    finished = Signal(object)
    failed = Signal(str)

    def run(self) -> None:
        try:
            result = self.work()
        except KeywordCraftError as exc:
            log.error("%s: %s", type(self).__name__, exc)
            self.refused = not isinstance(exc, CheckFailed)
            self.failed.emit(exc.message(self.language))
            return
        except Exception as exc:  # noqa: BLE001 - reported in the window
            log.error("%s failed: %s", type(self).__name__, traceback.format_exc())
            self.failed.emit(str(exc))
            return
        self.finished.emit(result)

    def work(self):  # pragma: no cover - always overridden
        raise NotImplementedError


class LibrariesWorker(_Worker):
    """The libraries to choose from, and the version they should have."""

    def __init__(self, index_path: str = ""):
        super().__init__()
        self.index_path = index_path

    def work(self):
        return libraries_in_the_index(self.index_path), reference_from_index(self.index_path)


class OpenWorker(_Worker):
    def __init__(self, catalog: str, reference: str = ""):
        super().__init__()
        self.catalog = catalog
        self.reference = reference or newest_version()

    def work(self) -> Opened:
        checks = check_library(self.catalog, default_runs_dir(), self.reference)
        stopping = blocking(checks)
        # A library Lightroom has open is not even read: what it says just
        # now may be half of what it will say in a moment.
        busy = any(c.name in ("lightroom-closed", "catalog-writable") for c in stopping)
        folders = [] if busy else folders_of(self.catalog)
        catalog = str(Path(self.catalog).expanduser().resolve())
        keywords, kept = [] if busy else read_keywords(self.catalog), load(self.catalog)
        # Asked once and here: it takes a second the window should not stand still.
        words = [k.name for k in keywords] + [folder.path for folder in folders]
        spelling = look_up(words, kept.right)
        return Opened(
            self.catalog,
            folders,
            checks,
            stopping,
            self.reference,
            runs(default_runs_dir(), catalog),
            {} if busy or not folders else keywords_of(self.catalog),
            review(keywords, spelling=spelling),
            spelling,
        )


class PlanWorker(_Worker):
    def __init__(self, number: int, catalog: str, folder_ids, options):
        super().__init__()
        self.number = number
        self.catalog, self.folder_ids, self.options = catalog, list(folder_ids), options

    def work(self):
        return self.number, build_plan(self.catalog, self.folder_ids, self.options)


class ApplyWorker(_Worker):
    said = Signal(str, float)

    def __init__(self, plan, reference: str):
        super().__init__()
        self.plan, self.reference = plan, reference

    def work(self):
        return apply_plan(self.plan, default_runs_dir(), self.reference, self.said.emit)


class RenameCheckWorker(_Worker):
    """Whether these folders can be renamed, and who else looks into them."""

    def __init__(self, catalog: str, wanted, index_path: str = ""):
        super().__init__()
        self.catalog, self.wanted, self.index_path = catalog, dict(wanted), index_path

    def work(self):
        plan = plan_renames(self.catalog, self.wanted)
        return plan, used_elsewhere(plan, libraries_in_the_index(self.index_path))


class CorrectCheckWorker(_Worker):
    """What these new names would do to the keywords of the library."""

    def __init__(self, catalog: str, wanted):
        super().__init__()
        self.catalog, self.wanted = catalog, dict(wanted)

    def work(self):
        return plan_corrections(self.catalog, self.wanted)


class CorrectWorker(_Worker):
    said = Signal(str, float)

    def __init__(self, plan, reference: str):
        super().__init__()
        self.plan, self.reference = plan, reference

    def work(self):
        return apply_corrections(self.plan, default_runs_dir(), self.reference, self.said.emit)


class RenameWorker(_Worker):
    said = Signal(str, float)

    def __init__(self, plan, reference: str):
        super().__init__()
        self.plan, self.reference = plan, reference

    def work(self):
        return apply_renames(self.plan, default_runs_dir(), self.reference, self.said.emit)


class UndoWorker(_Worker):
    said = Signal(str, float)

    def __init__(self, journals, reference: str):
        super().__init__()
        self.journals, self.reference = list(journals), reference

    def work(self):
        taken = take_back_all(self.journals, self.reference, self.said.emit)
        if taken.error is not None and not taken.results:
            raise taken.error  # nothing was done: an ordinary refusal
        return taken
