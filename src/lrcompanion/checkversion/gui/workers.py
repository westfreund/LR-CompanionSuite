"""Background work for the LR-CheckVersion window.

Reading forty catalogs off a drive takes time, and a window that freezes looks
broken. Only the reading runs on a thread: handing a library to Lightroom must
not, because what follows it is a dialog the operator answers.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

import traceback

from PySide6.QtCore import QObject, Signal

from ...logging_setup import get_logger
from ...metasearch.store import Index
from ..inspect import from_index, look_over

log = get_logger("checkversion.gui.workers")


class LookWorker(QObject):
    """Reads the state of every library, from the index or from a drive."""

    finished = Signal(object)
    failed = Signal(str)

    def __init__(self, index_path: str = "", roots=None):
        super().__init__()
        self.index_path = index_path
        self.roots = list(roots or [])

    def run(self) -> None:
        try:
            if self.roots:
                reports = look_over(self.roots)
            else:
                with Index.open(self.index_path or None, create=False) as index:
                    reports = from_index(index)
            self.finished.emit(reports)
        except Exception as exc:  # noqa: BLE001 - reported in the window
            log.error("Looking over the libraries failed: %s", traceback.format_exc())
            self.failed.emit(str(exc))
