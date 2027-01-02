"""The page with the keywords a library has already, in traffic-light colours.

It changes nothing in the library itself: *Correct…* is the window's. What
somebody says is right goes into the file beside it, where the corrections of
names lie as well.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

from pathlib import Path
from typing import Collection, List, Sequence

from PySide6.QtCore import QEvent, QRectF, Qt, Signal
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ...gui.theme import level_ink
from ..review import (
    BELOW,
    GREEN,
    LEVEL_TEXT,
    LEVELS,
    RED,
    YELLOW,
    Verdict,
    count_levels,
    explain,
    settle,
    write_csv,
)
from ..words import key_of
from .i18n import tr

COLUMNS = ("kw_level", "kw_name", "kw_below", "kw_photos", "kw_why", "kw_proposal")
LEVEL, NAME, BELOW_COLUMN, PHOTOS, WHY, PROPOSAL = range(6)

INKS = {RED: "error", YELLOW: "warning", GREEN: "ok"}

#: What the box above the list offers: a text, and the levels it lets through.
SHOWN = (
    ("kw_show_all", LEVELS),
    ("kw_show_open", (RED, YELLOW)),
    ("kw_show_red", (RED,)),
    ("kw_show_yellow", (YELLOW,)),
    ("kw_show_green", (GREEN,)),
    ("kw_show_unknown", LEVELS),  # and of those, what the dictionary does not know
)
UNKNOWN = len(SHOWN) - 1


def _open(verdict: Verdict) -> bool:
    """Whether there is anything to say yes to."""
    return verdict.level != GREEN or bool(verdict.unknown and not verdict.confirmed)


class _Cell(QTableWidgetItem):
    """Sorts by what it stands for, not by the letters of a number."""

    def __init__(self, text: str, order):
        super().__init__(text)
        self.order = order
        self.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
        self.setToolTip(text)

    def __lt__(self, other) -> bool:
        return self.order < other.order


class KeywordsPage(QWidget):
    #: The paths of every keyword somebody has called right.
    confirmed_changed = Signal(list)
    #: What could not be saved.
    failed = Signal(str)
    #: Somebody wants to correct keywords.
    correct_wanted = Signal()

    def __init__(self, language: str = "en", parent=None):
        super().__init__(parent)
        self.language = language
        self.verdicts: List[Verdict] = []
        self.library, self._empty = "", "kw_choose"
        column = QVBoxLayout(self)
        self.explain_label = QLabel()
        self.explain_label.setWordWrap(True)
        column.addWidget(self.explain_label)

        row = QHBoxLayout()
        self.search_edit = QLineEdit()
        self.search_edit.setClearButtonEnabled(True)
        self.search_edit.textChanged.connect(self._filter)
        row.addWidget(self.search_edit, 2)
        self.level_box = QComboBox()
        self.level_box.addItems([""] * len(SHOWN))
        self.level_box.currentIndexChanged.connect(self._filter)
        row.addWidget(self.level_box, 1)
        column.addLayout(row)

        self.table = QTableWidget(0, len(COLUMNS))
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.table.itemSelectionChanged.connect(self._enable)
        header = self.table.horizontalHeader()
        header.setHighlightSections(False)
        for position in (LEVEL, BELOW_COLUMN, PHOTOS, PROPOSAL):
            header.setSectionResizeMode(position, QHeaderView.ResizeToContents)
        for position in (NAME, WHY):
            header.setSectionResizeMode(position, QHeaderView.Stretch)
        column.addWidget(self.table, 1)

        row = QHBoxLayout()
        self.count_label = QLabel()
        row.addWidget(self.count_label, 1)
        self.confirm_button, self.save_button = QPushButton(), QPushButton()
        self.correct_button = QPushButton()
        self.correct_button.clicked.connect(self.correct_wanted)
        self.correct_button.setEnabled(False)  # until the window allows it
        self.confirm_button.clicked.connect(self.do_confirm)
        self.save_button.clicked.connect(self.do_save)
        row.addWidget(self.confirm_button)
        row.addWidget(self.save_button)
        row.addWidget(self.correct_button)
        column.addLayout(row)
        self.retranslate(language)

    def retranslate(self, language: str) -> None:
        self.language = language
        self.explain_label.setText(tr("kw_explain", language))
        self.search_edit.setPlaceholderText(tr("kw_search", language))
        for number, (key, _levels) in enumerate(SHOWN):
            self.level_box.setItemText(number, tr(key, language))
        self.table.setHorizontalHeaderLabels([tr(key, language) for key in COLUMNS])
        self.save_button.setText(tr("kw_save", language))
        self.correct_button.setText(tr("correct", language))
        self.correct_button.setToolTip(tr("correct_tip", language))
        self.confirm_button.setToolTip(tr("kw_confirm_tip", language))
        self._fill()

    def show_verdicts(
        self,
        verdicts: Sequence[Verdict],
        confirmed: Collection[str] = (),
        library: str = "",
        empty: str = "kw_none",
    ) -> None:
        """Show a library's keywords; *empty* is the text for when there are none."""
        self.verdicts = settle(verdicts, confirmed)
        self.library, self._empty = library, empty
        self._fill()

    # -- the list ------------------------------------------------------------

    def _icon(self, level: str) -> QIcon:
        pixmap = QPixmap(32, 32)
        pixmap.setDevicePixelRatio(2)
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setPen(Qt.NoPen)
        painter.setBrush(level_ink(INKS[level], self))
        painter.drawEllipse(QRectF(2, 2, 12, 12))
        painter.end()
        icon = QIcon(pixmap)
        # Otherwise a selected row tints the lamp, and yellow turns brown.
        icon.addPixmap(pixmap, QIcon.Selected)
        return icon

    def _fill(self) -> None:
        table, german = self.table, self.language == "de"
        # Kept over a change of language or of what is confirmed.
        chosen = {v.keyword.id for v in self.selected()}
        order, way = (
            table.horizontalHeader().sortIndicatorSection(),
            table.horizontalHeader().sortIndicatorOrder(),
        )
        icons = {level: self._icon(level) for level in LEVELS}
        table.blockSignals(True)
        table.setSortingEnabled(False)
        table.clearSelection()
        table.setRowCount(len(self.verdicts))
        for number, verdict in enumerate(self.verdicts):
            keyword = verdict.keyword
            below, why = BELOW.join(keyword.above), explain(verdict, self.language)
            cells = (
                _Cell(LEVEL_TEXT[verdict.level][german], (number,)),
                _Cell(keyword.name, key_of(keyword.name)),
                _Cell(below, key_of(below)),
                _Cell(self._number(keyword.photos), keyword.photos),
                _Cell(why, (not why, key_of(why))),
                _Cell(verdict.proposal, (not verdict.proposal, key_of(verdict.proposal))),
            )
            cells[LEVEL].setIcon(icons[verdict.level])
            cells[LEVEL].setData(Qt.UserRole, number)
            cells[PHOTOS].setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            for position, cell in enumerate(cells):
                table.setItem(number, position, cell)
        table.setColumnHidden(BELOW_COLUMN, not any(v.keyword.above for v in self.verdicts))
        table.setSortingEnabled(True)
        if 0 <= order < len(COLUMNS) and self.verdicts:
            table.sortByColumn(order, way)
        else:
            table.sortByColumn(LEVEL, Qt.AscendingOrder)
        mode = table.selectionMode()
        table.setSelectionMode(QAbstractItemView.MultiSelection)
        for row in range(table.rowCount()):
            if self._verdict(row).keyword.id in chosen:
                table.selectRow(row)
        table.setSelectionMode(mode)
        table.blockSignals(False)
        self._filter()

    def _verdict(self, row: int) -> Verdict:
        return self.verdicts[self.table.item(row, LEVEL).data(Qt.UserRole)]

    def _number(self, value: int) -> str:
        text = "{v:,}".format(v=value)
        return text.replace(",", ".") if self.language == "de" else text

    def _filter(self, *_ignored) -> None:
        wanted = key_of(self.search_edit.text()).strip()
        picked = max(self.level_box.currentIndex(), 0)
        levels = SHOWN[picked][1]
        for row in range(self.table.rowCount()):
            verdict = self._verdict(row)
            fits = wanted in key_of(verdict.keyword.path) or wanted in key_of(verdict.proposal)
            fits = fits and (picked != UNKNOWN or (verdict.unknown and not verdict.confirmed))
            self.table.setRowHidden(row, not fits or verdict.level not in levels)
        self._enable()

    def _shown(self) -> List[Verdict]:
        """What is on the screen, in the order it is there."""
        rows = range(self.table.rowCount())
        return [self._verdict(row) for row in rows if not self.table.isRowHidden(row)]

    def selected(self) -> List[Verdict]:
        rows = sorted({index.row() for index in self.table.selectedIndexes()})
        return [self._verdict(row) for row in rows if not self.table.isRowHidden(row)]

    def _enable(self) -> None:
        if not self.verdicts:
            self.count_label.setText(tr(self._empty, self.language))
        else:
            counts = count_levels(self.verdicts)
            self.count_label.setText(
                tr("kw_count", self.language).format(
                    n=self._number(len(self.verdicts)),
                    r=self._number(counts[RED]),
                    y=self._number(counts[YELLOW]),
                    g=self._number(counts[GREEN]),
                )
            )
        chosen = self.selected()
        back = bool(chosen) and all(v.confirmed for v in chosen)
        self.confirm_button.setText(tr("kw_unconfirm" if back else "kw_confirm", self.language))
        # Green already and by itself: there is nothing to say yes to.
        self.confirm_button.setEnabled(back or any(_open(v) for v in chosen))
        self.save_button.setEnabled(bool(self._shown()))

    # -- what can be done with it --------------------------------------------

    def do_confirm(self) -> None:
        """Say that the selected ones are right, or take that back."""
        chosen = self.selected()
        back = all(v.confirmed for v in chosen)
        paths = {v.keyword.path for v in self.verdicts if v.confirmed}
        picked = {v.keyword.path for v in chosen if back or _open(v)}
        paths = paths - picked if back else paths | picked
        self.verdicts = settle(self.verdicts, paths)
        self._fill()
        self.confirmed_changed.emit(sorted(paths))

    def where(self, proposed: str) -> str:
        """Its own small method, so that a headless test can answer it."""
        path, _filter = QFileDialog.getSaveFileName(
            self, tr("kw_save", self.language), proposed, "CSV (*.csv)"
        )
        return path

    def do_save(self) -> None:
        name = tr("kw_file", self.language).format(l=self.library)
        path = self.where(str(Path.home() / name))
        if not path:
            return
        try:
            write_csv(path, self._shown(), self.language)
        except OSError as error:
            self.failed.emit(str(error))

    def changeEvent(self, event) -> None:  # noqa: N802 - Qt naming
        super().changeEvent(event)
        if event.type() == QEvent.PaletteChange and self.verdicts:
            for row in range(self.table.rowCount()):
                item = self.table.item(row, LEVEL)
                item.setIcon(self._icon(self._verdict(row).level))


__all__ = ["KeywordsPage"]
