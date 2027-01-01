"""The list to work through before folder names become keywords.

Every row is one text out of the folder names: what it says, what it could
become, and why that is proposed. Nothing is ticked beforehand. A proposal is
worked out by comparing letters, and only somebody who was there knows whether
``Tim`` is a person or the museum called TIM.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

from typing import Dict, Mapping

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QStyleFactory,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from ..hints import LONG, Hint, hints_for
from ..words import key_of
from .i18n import tr

COLUMNS = ("names_col_text", "names_col_becomes", "names_col_why", "col_photos")
TEXT, BECOMES, WHY, PHOTOS = range(4)


class NamesDialog(QDialog):
    """Tick what should be corrected; type where the proposal is not right."""

    def __init__(
        self,
        texts: Mapping[str, int],
        existing: Mapping[str, int],
        chosen: Mapping[str, str],
        language: str = "en",
        parent=None,
    ):
        super().__init__(parent)
        self.language = language
        hints = {hint.text: hint for hint in hints_for(texts, existing)}
        kept = {key_of(text): better for text, better in chosen.items()}
        self.setWindowTitle(tr("names_title", language))
        self.resize(900, 560)
        column = QVBoxLayout(self)
        explain = QLabel(tr("names_explain", language))
        explain.setWordWrap(True)
        column.addWidget(explain)

        self.table = QTableWidget(len(texts), len(COLUMNS))
        self.table.setHorizontalHeaderLabels([tr(key, language) for key in COLUMNS])
        self.table.verticalHeader().setVisible(False)
        header = self.table.horizontalHeader()
        for position in (TEXT, BECOMES):
            header.setSectionResizeMode(position, QHeaderView.Stretch)
        for position in (WHY, PHOTOS):
            header.setSectionResizeMode(position, QHeaderView.ResizeToContents)
        # Fusion, for the tick boxes: see metasearch/gui/facets.py.
        self._plain_style = QStyleFactory.create("Fusion")
        if self._plain_style is not None:
            self.table.setStyle(self._plain_style)
        self._worth_it = set()
        # What is worth a look first, then the rest in the order of the folders.
        ordered = sorted(texts, key=lambda t: t not in hints and key_of(t) not in kept)
        for row, text in enumerate(ordered):
            hint, better = hints.get(text), kept.get(key_of(text))
            self._fill(row, text, texts[text], hint, better)
            if hint is not None or better is not None:
                self._worth_it.add(row)
        self.table.itemChanged.connect(self._changed)
        column.addWidget(self.table, 1)

        row = QHBoxLayout()
        self.all_check = QCheckBox(tr("names_show_all", language))
        self.all_check.toggled.connect(self._show_rows)
        row.addWidget(self.all_check)
        self.tick_button = QPushButton(tr("names_tick_all", language))
        self.tick_button.setAutoDefault(False)
        self.tick_button.clicked.connect(self._tick_proposals)
        row.addWidget(self.tick_button)
        row.addStretch(1)
        cancel = QPushButton(tr("cancel", language))
        cancel.setAutoDefault(False)
        cancel.clicked.connect(self.reject)
        row.addWidget(cancel)
        self.use_button = QPushButton(tr("names_use", language))
        self.use_button.setAutoDefault(False)
        self.use_button.clicked.connect(self.accept)
        row.addWidget(self.use_button)
        column.addLayout(row)
        self.all_check.setChecked(not self._worth_it)
        self._show_rows()

    def _fill(self, row: int, text: str, photos: int, hint: Hint, better) -> None:
        proposal = better if better is not None else (hint.proposal if hint else "")
        first = QTableWidgetItem(text)
        first.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsUserCheckable)
        first.setCheckState(Qt.Checked if better is not None else Qt.Unchecked)
        first.setToolTip(text)
        why = QTableWidgetItem(self._reason(hint))
        why.setToolTip(why.text())
        count = QTableWidgetItem(str(photos))
        count.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
        for cell in (why, count):
            cell.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
        for position, cell in enumerate((first, QTableWidgetItem(proposal), why, count)):
            self.table.setItem(row, position, cell)

    def _reason(self, hint: Hint) -> str:
        if hint is None:
            return ""
        key = "why_" + hint.why
        if hint.why == LONG and not hint.proposal:
            key = "why_long_open"
        return tr(key, self.language).format(n=hint.photos)

    def _show_rows(self, *_ignored) -> None:
        for row in range(self.table.rowCount()):
            hidden = row not in self._worth_it and not self.all_check.isChecked()
            self.table.setRowHidden(row, hidden)

    def _changed(self, item) -> None:
        """Typing something better says yes to it."""
        if item.column() == BECOMES:
            self.table.item(item.row(), TEXT).setCheckState(Qt.Checked)

    def _tick_proposals(self) -> None:
        for row in self._worth_it:
            if self.table.item(row, BECOMES).text().strip():
                self.table.item(row, TEXT).setCheckState(Qt.Checked)

    def answers(self) -> Dict[str, str]:
        """What every ticked text should become. Empty means no keyword."""
        found = {}
        for row in range(self.table.rowCount()):
            first = self.table.item(row, TEXT)
            better = self.table.item(row, BECOMES).text().strip()
            if first.checkState() == Qt.Checked and better != first.text():
                found[first.text()] = better
        return found
