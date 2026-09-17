"""The list behind every "…" button: what this field holds, with numbers.

One dialog for every field, because they differ in nothing that matters: a
line to narrow the list with, the values with how many photographs carry each,
a box beside each one, and the count of what is ticked. What differs is only
which field it was opened for, and that is a parameter.

The numbers are taken under the criteria already set elsewhere in the window
(see :mod:`..facets`), so the list answers "what is still there", not "what
exists somewhere". A value already ticked is always shown, even at nothing --
otherwise ticking a value could make it disappear, and nobody could untick it.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

from typing import List, Optional, Sequence

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
)

from ...logging_setup import get_logger
from ..facets import Value
from .i18n import tr

log = get_logger("metasearch.gui.facets")


class FacetDialog(QDialog):
    """Pick values for one field from what the index actually holds."""

    def __init__(
        self,
        parent,
        title: str,
        values: Sequence[Value],
        chosen: Sequence[str] = (),
        language: str = "en",
    ):
        super().__init__(parent)
        self.language = language
        self.setWindowTitle(title)
        self.setModal(True)
        self.resize(460, 520)

        column = QVBoxLayout(self)

        self.filter_edit = QLineEdit()
        self.filter_edit.setPlaceholderText(tr("keyword_filter_hint", language))
        self.filter_edit.textChanged.connect(self._narrow)
        column.addWidget(self.filter_edit)

        self.list = QListWidget()
        self.list.setSelectionMode(QListWidget.NoSelection)
        self.list.itemChanged.connect(lambda _item: self._count_chosen())
        column.addWidget(self.list, 1)

        self.hint = QLabel(tr("counted_under", language))
        self.hint.setWordWrap(True)
        self.hint.setEnabled(False)
        column.addWidget(self.hint)

        buttons_row = QHBoxLayout()
        self.all_button = QPushButton(tr("pick_all", language))
        self.all_button.clicked.connect(lambda: self._set_all(True))
        self.none_button = QPushButton(tr("pick_none", language))
        self.none_button.clicked.connect(lambda: self._set_all(False))
        buttons_row.addWidget(self.all_button)
        buttons_row.addWidget(self.none_button)
        buttons_row.addStretch(1)
        self.chosen_label = QLabel()
        buttons_row.addWidget(self.chosen_label)
        column.addLayout(buttons_row)

        self.boxes = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.boxes.button(QDialogButtonBox.Ok).setText(tr("pick_ok", language))
        self.boxes.button(QDialogButtonBox.Cancel).setText(tr("close", language))
        self.boxes.accepted.connect(self.accept)
        self.boxes.rejected.connect(self.reject)
        column.addWidget(self.boxes)

        self._fill(values, chosen)

    # -- the list -------------------------------------------------------

    def _fill(self, values: Sequence[Value], chosen: Sequence[str]) -> None:
        already = {str(value) for value in chosen}
        self.list.blockSignals(True)
        for value in values:
            shown = value.label or tr("no_value", self.language)
            item = QListWidgetItem(
                "{v}   ({n})".format(v=shown, n=self._n(value.count))
                if value.count
                else "{v}   (0)".format(v=shown)
            )
            item.setData(Qt.UserRole, value.value)
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Checked if value.value in already else Qt.Unchecked)
            self.list.addItem(item)
        self.list.blockSignals(False)
        self._count_chosen()

    def _n(self, number: int) -> str:
        grouped = "{n:,}".format(n=int(number))
        return grouped.replace(",", ".") if self.language == "de" else grouped

    def _narrow(self, text: str) -> None:
        needle = text.strip().lower()
        for row in range(self.list.count()):
            item = self.list.item(row)
            hit = needle in item.text().lower()
            item.setHidden(bool(needle) and not hit)

    def _set_all(self, checked: bool) -> None:
        """Tick or untick what is *visible* -- what the filter line left.

        Ticking everything including the hidden rows would undo the narrowing
        the person just did, which is the opposite of what the button is for.
        """
        state = Qt.Checked if checked else Qt.Unchecked
        self.list.blockSignals(True)
        for row in range(self.list.count()):
            item = self.list.item(row)
            if not item.isHidden():
                item.setCheckState(state)
        self.list.blockSignals(False)
        self._count_chosen()

    def _count_chosen(self) -> None:
        self.chosen_label.setText(tr("picked", self.language).format(n=len(self.chosen())))

    def chosen(self) -> List[str]:
        """Every ticked value, hidden rows included: a filter line narrows the
        view, it does not undo a choice made before it was typed."""
        return [
            str(self.list.item(row).data(Qt.UserRole))
            for row in range(self.list.count())
            if self.list.item(row).checkState() == Qt.Checked
        ]


def pick(
    parent,
    field: str,
    title: str,
    values: Sequence[Value],
    chosen: Sequence[str] = (),
    language: str = "en",
) -> Optional[List[str]]:
    """Show the list for *field*; return what was ticked, or ``None`` if not accepted."""
    dialog = FacetDialog(parent, title, values, chosen, language)
    if dialog.exec() != QDialog.Accepted:
        log.debug("Value list for %s dismissed", field)
        return None
    return dialog.chosen()
