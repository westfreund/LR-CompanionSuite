"""The right-click menu every list of libraries and folders shares.

Andreas, 20 September 2026: wherever a library is shown, a right click should
open it; wherever a folder is shown, a right click should open a window there.
Both were already possible -- by reading a path out of a table and typing it
somewhere else, which is the kind of thing an interface exists to save.

One module, because there are seven such tables across four windows and the
wording has to be the same in all of them. The strings live here rather than in
each window's own table: they say what the *system* does, not what the tool
does, and three copies of "Show in Finder" would have drifted apart.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QMenu, QMessageBox

from ..logging_setup import get_logger
from ..reveal import RevealError, file_manager, open_with_system, show_in_file_manager

log = get_logger("gui.menus")

TEXT = {
    "open_library": ("Open in Lightroom", "In Lightroom öffnen"),
    "show_library": ("Show the library in {f}", "Die Bibliothek im {f} zeigen"),
    "show_folder": ("Show the folder in {f}", "Den Ordner im {f} zeigen"),
    "show_file": ("Show the photograph in {f}", "Das Foto im {f} zeigen"),
    "copy_path": ("Copy the path", "Pfad kopieren"),
    "gone": (
        "Not there any more:\n{p}\n\nIts drive may be in a cupboard.",
        "Nicht mehr vorhanden:\n{p}\n\nVielleicht liegt das Laufwerk im Schrank.",
    ),
    "failed": ("The system could not open it:\n{e}", "Das System konnte es nicht öffnen:\n{e}"),
}


def tr(key: str, language: str = "en") -> str:
    english, german = TEXT[key]
    return german if language == "de" else english


class Reveal:
    """The right-click menu for one table, and what its entries do.

    *rows* is asked for the row under the pointer and answers with a library, a
    folder, a file -- whichever that table knows. A table of libraries gives a
    library; the search results give all three.
    """

    def __init__(self, table, rows, language: str = "en", parent=None):
        self.table = table
        self.rows = rows
        self.language = language
        self.parent = parent or table
        table.setContextMenuPolicy(Qt.CustomContextMenu)
        table.customContextMenuRequested.connect(self._asked)

    def _asked(self, position) -> None:
        found = self.rows(position) or {}
        library = _path(found.get("library"))
        folder = _path(found.get("folder"))
        file_name = _path(found.get("file"))
        if not (library or folder or file_name):
            return
        menu = QMenu(self.parent)
        manager = file_manager(self.language)
        if library:
            menu.addAction(tr("open_library", self.language), lambda: self._open(library))
            menu.addAction(
                tr("show_library", self.language).format(f=manager),
                lambda: self._show(library),
            )
        if file_name:
            menu.addAction(
                tr("show_file", self.language).format(f=manager), lambda: self._show(file_name)
            )
        elif folder:
            menu.addAction(
                tr("show_folder", self.language).format(f=manager), lambda: self._show(folder)
            )
        wanted = library or file_name or folder
        menu.addSeparator()
        menu.addAction(tr("copy_path", self.language), lambda: _copy(wanted))
        menu.exec(self.table.viewport().mapToGlobal(position))

    # -- what the entries do ---------------------------------------------

    def _open(self, path: Path) -> None:
        if self._missing(path):
            return
        try:
            open_with_system(path)
        except RevealError as error:
            self._failed(error)

    def _show(self, path: Path) -> None:
        if self._missing(path):
            return
        try:
            show_in_file_manager(path)
        except RevealError as error:
            self._failed(error)

    def _missing(self, path: Path) -> bool:
        """A path whose drive is not attached is the ordinary case here."""
        if path.exists():
            return False
        QMessageBox.information(self.parent, "", tr("gone", self.language).format(p=path))
        return True

    def _failed(self, error) -> None:
        log.info("Could not reveal: %s", error)
        QMessageBox.warning(self.parent, "", tr("failed", self.language).format(e=error))


def _path(value) -> Optional[Path]:
    text = str(value or "").strip()
    return Path(text).expanduser() if text else None


def _copy(path: Optional[Path]) -> None:
    if path is None:  # pragma: no cover - the menu is not built without one
        return
    clipboard = QApplication.clipboard()
    if clipboard is not None:
        clipboard.setText(str(path))
