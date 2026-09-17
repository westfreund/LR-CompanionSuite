"""Background work for the LR-LinkRepair window.

Opening even one catalog can take a moment on a slow drive, and computing a
plan opens every catalog on it. Each long job runs on a worker thread and
reports back through Qt signals, the same way LR-FolderCraft's and
LR-MetaSearch's windows already do.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

import traceback

from PySide6.QtCore import QObject, Signal

from ...logging_setup import get_logger
from ...metasearch.store import Index
from ..apply import apply_plan
from ..plan import build_plan

log = get_logger("linkrepair.gui.workers")


class DrivesWorker(QObject):
    """Reads every known drive from the index."""

    finished = Signal(object)  # list[VolumeRow]
    failed = Signal(str)

    def __init__(self, index_path: str):
        super().__init__()
        self.index_path = index_path

    def run(self) -> None:
        try:
            with Index.open(self.index_path or None, create=False) as index:
                volumes = index.volumes()
            self.finished.emit(volumes)
        except Exception as exc:  # noqa: BLE001 - reported in the window
            log.error("Reading drives failed: %s", traceback.format_exc())
            self.failed.emit(str(exc))


class PlanWorker(QObject):
    """Builds a plan for one drive."""

    finished = Signal(object)  # LinkRepairPlan
    failed = Signal(str)

    def __init__(self, index_path: str, drive: str):
        super().__init__()
        self.index_path = index_path
        self.drive = drive

    def run(self) -> None:
        try:
            with Index.open(self.index_path or None, create=False) as index:
                plan = build_plan(index, self.drive)
            self.finished.emit(plan)
        except Exception as exc:  # noqa: BLE001 - reported in the window
            log.error("Planning failed: %s", traceback.format_exc())
            self.failed.emit(str(exc))


class ApplyWorker(QObject):
    """Repoints every proven candidate in a plan."""

    finished = Signal(object)  # LinkRepairResult
    failed = Signal(str)

    def __init__(self, plan, journal_dir: str):
        super().__init__()
        self.plan = plan
        self.journal_dir = journal_dir

    def run(self) -> None:
        try:
            result = apply_plan(self.plan, self.journal_dir)
            self.finished.emit(result)
        except Exception as exc:  # noqa: BLE001 - reported in the window
            log.error("Applying failed: %s", traceback.format_exc())
            self.failed.emit(str(exc))
