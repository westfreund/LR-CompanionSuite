"""Every earlier run on a library, and taking back the ones somebody ticks.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

from typing import Callable, List, Sequence

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QStyleFactory,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from ..apply import Run, details
from .i18n import tr

WHEN, WHAT, STATE = range(3)


def told(run: Run, language: str) -> str:
    """One line on what a run did."""
    if run.corrected:
        return tr("history_corrected", language).format(n=run.corrected, p=run.photographs)
    return tr("history_renamed" if run.folders else "history_added", language).format(
        n=run.folders, a=run.assignments, p=run.photographs
    )


class HistoryDialog(QDialog):
    """The log, newest first. What can be taken back has a tick box."""

    def __init__(
        self, runs: Sequence[Run], allowed: Callable[[Run], bool], language: str, parent=None
    ):
        """*allowed* says whether a run could be taken back right now."""
        super().__init__(parent)
        self.runs, self.language = list(runs), language
        self.setWindowTitle(tr("history_title", language))
        self.resize(820, 520)
        column = QVBoxLayout(self)
        explain = QLabel(tr("history_explain", language))
        explain.setWordWrap(True)
        column.addWidget(explain)

        heads = ("history_when", "history_what", "history_state")
        self.table = QTableWidget(len(self.runs), len(heads))
        self.table.setHorizontalHeaderLabels([tr(key, language) for key in heads])
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        header = self.table.horizontalHeader()
        header.setHighlightSections(False)
        header.setSectionResizeMode(WHAT, QHeaderView.Stretch)
        header.setSectionResizeMode(STATE, QHeaderView.ResizeToContents)
        # Fusion, for the tick boxes: see metasearch/gui/facets.py.
        self._plain_style = QStyleFactory.create("Fusion")
        if self._plain_style is not None:
            self.table.setStyle(self._plain_style)
        for number, run in enumerate(self.runs):
            self._fill(number, run, allowed(run))
        # Room for the tick box: what Qt measures for the contents leaves out
        # the one the style sheet draws, and the time of day was cut off.
        self.table.resizeColumnToContents(WHEN)
        self.table.setColumnWidth(WHEN, self.table.columnWidth(WHEN) + 36)
        self.table.itemChanged.connect(self._count)
        self.table.currentCellChanged.connect(self._show_details)
        column.addWidget(self.table, 3)

        self.details_view = QPlainTextEdit()
        self.details_view.setReadOnly(True)
        column.addWidget(self.details_view, 2)

        line = QHBoxLayout()
        line.addStretch(1)
        close = QPushButton(tr("history_close", language))
        close.setAutoDefault(False)
        close.clicked.connect(self.reject)
        line.addWidget(close)
        self.undo_button = QPushButton()
        self.undo_button.setAutoDefault(False)
        self.undo_button.clicked.connect(self.accept)
        line.addWidget(self.undo_button)
        column.addLayout(line)
        self._count()
        if self.runs:
            self.table.setCurrentCell(0, WHAT)

    def _fill(self, number: int, run: Run, allowed: bool) -> None:
        open_still = run.finished and not run.undone
        if run.undone:
            state = "history_undone"
        elif run.interrupted:
            state = "history_cut"
        elif not run.finished:
            state = "history_nothing"
        else:
            state = "history_done" if allowed else "history_locked"
        what = told(run, self.language)
        cells = (run.when[:16].replace("T", " "), what, tr(state, self.language))
        for position, text in enumerate(cells):
            cell = QTableWidgetItem(text)
            cell.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            if position == WHEN and open_still and allowed:
                cell.setFlags(cell.flags() | Qt.ItemIsUserCheckable)
                cell.setCheckState(Qt.Unchecked)
            self.table.setItem(number, position, cell)

    def _show_details(self, row: int, *_ignored) -> None:
        if not 0 <= row < len(self.runs):
            return
        try:
            done = details(self.runs[row].journal)
        except (OSError, KeyError, ValueError) as error:
            self.details_view.setPlainText(str(error))
            return
        lines = ["{o}  →  {n}".format(o=old, n=new) for old, new in done.renamed]
        for name, count, new in done.keywords:
            key = "history_keyword_new" if new else "history_keyword"
            lines.append(tr(key, self.language).format(k=name, n=count))
        if done.folders:
            lines += ["", tr("history_folders", self.language), *done.folders]
        self.details_view.setPlainText("\n".join(lines))

    def chosen(self) -> List[Run]:
        return [
            run
            for number, run in enumerate(self.runs)
            if self.table.item(number, WHEN).checkState() == Qt.Checked
        ]

    def _count(self, *_ignored) -> None:
        number = len(self.chosen())
        self.undo_button.setText(tr("history_undo", self.language).format(n=number))
        self.undo_button.setEnabled(bool(number))


__all__ = ["HistoryDialog", "told"]
