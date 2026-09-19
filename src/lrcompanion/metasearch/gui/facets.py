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

from PySide6.QtCore import QEvent, Qt
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QStyleFactory,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
)

from ...logging_setup import get_logger
from ..facets import KEYWORD_SEPARATOR, Value
from .i18n import tr

log = get_logger("metasearch.gui.facets")


def _checkable(flags):
    """Flags for a row that shows a tick box the *dialog* toggles.

    The check state is still drawn -- that follows from the row having one --
    but without ``ItemIsUserCheckable`` Qt leaves the toggling to
    :meth:`FacetDialog._toggle`, so one click is one toggle wherever it lands.
    """
    return (flags | Qt.ItemIsEnabled) & ~Qt.ItemIsUserCheckable


class FacetDialog(QDialog):
    """Pick values for one field from what the index actually holds."""

    def __init__(
        self,
        parent,
        title: str,
        values: Sequence[Value],
        chosen: Sequence[str] = (),
        language: str = "en",
        hierarchical: bool = False,
    ):
        super().__init__(parent)
        self.language = language
        #: A keyword hierarchy is the one field whose values contain each
        #: other, so it is the one field shown as a tree rather than a list.
        self.hierarchical = hierarchical
        self.setWindowTitle(title)
        self.setModal(True)
        self.resize(460, 520)

        column = QVBoxLayout(self)

        self.filter_edit = QLineEdit()
        self.filter_edit.setPlaceholderText(tr("keyword_filter_hint", language))
        self.filter_edit.textChanged.connect(self._narrow)
        column.addWidget(self.filter_edit)

        self.list = None
        self.tree = None
        # A click anywhere on a row ticks it. Qt only toggles an item when the
        # click lands on the indicator itself, which in the macOS style is a
        # box of a dozen pixels at the far left -- click the text, as anybody
        # does, and nothing happens. Andreas could only choose "all" or
        # "none". So the rows are not left for Qt to toggle at all (see
        # ``_checkable``): the dialog toggles them itself, once per click,
        # which also rules out Qt and this code both toggling and cancelling
        # each other out.
        if hierarchical:
            self.tree = QTreeWidget()
            self.tree.setHeaderHidden(True)
            self.tree.setSelectionMode(QTreeWidget.SingleSelection)
            self.tree.itemChanged.connect(lambda _item, _c: self._count_chosen())
            self.tree.itemClicked.connect(lambda item, _c: self._toggle(item))
            column.addWidget(self.tree, 1)
        else:
            self.list = QListWidget()
            self.list.setSelectionMode(QListWidget.SingleSelection)
            self.list.itemChanged.connect(lambda _item: self._count_chosen())
            self.list.itemClicked.connect(self._toggle)
            column.addWidget(self.list, 1)
        # Drawn in Qt's own Fusion style rather than the macOS one. On the
        # macOS style of Qt 6.10 an item view draws its tick box for the first
        # row and for no other -- checked or not -- so every list offered one
        # box and a column of bare values, which is what Andreas reported three
        # times over: "only one checkbox", "only all or nothing", "the boxes
        # are not shown". Fusion takes its colours from the application's
        # palette, so it follows light and dark mode like everything else.
        # The style object is kept: Qt does not own a style set on a widget.
        self._plain_style = QStyleFactory.create("Fusion")
        view = self.tree or self.list
        if self._plain_style is not None:
            view.setStyle(self._plain_style)
        if self.list is not None:
            self.list.setSpacing(1)

        # And the space bar, for somebody moving through the list by keyboard.
        # An event filter rather than a shortcut: a shortcut needs its window
        # to be the active one, and a key the list receives is the list's.
        (self.tree or self.list).installEventFilter(self)

        self.hint = QLabel(tr("branch_included" if hierarchical else "counted_under", language))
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
        if self.tree is not None:
            self._fill_tree(values, chosen)
            return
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
            item.setFlags(_checkable(item.flags()))
            item.setCheckState(Qt.Checked if value.value in already else Qt.Unchecked)
            self.list.addItem(item)
        self.list.blockSignals(False)
        self._count_chosen()

    def _fill_tree(self, values: Sequence[Value], chosen: Sequence[str]) -> None:
        """The paths as the tree they describe, parents made where needed.

        Every level is offered, including one nothing was filed under
        directly: a branch nobody can choose is a list with extra
        punctuation. Ticking a branch does not tick what is below it, because
        the search already means "here or anywhere below".
        """
        already = {str(value) for value in chosen}
        counts = {value.value: value.count for value in values}
        self.tree.blockSignals(True)
        nodes: dict = {}
        for path in sorted(counts, key=lambda p: (p.count(KEYWORD_SEPARATOR), p.lower())):
            parts = path.split(KEYWORD_SEPARATOR)
            parent_path = KEYWORD_SEPARATOR.join(parts[:-1])
            parent = nodes.get(parent_path)
            item = QTreeWidgetItem(parent) if parent is not None else QTreeWidgetItem(self.tree)
            item.setText(0, "{n}   ({c})".format(n=parts[-1], c=self._n(counts[path])))
            item.setData(0, Qt.UserRole, path)
            item.setFlags(_checkable(item.flags()))
            item.setCheckState(0, Qt.Checked if path in already else Qt.Unchecked)
            nodes[path] = item
        self.tree.expandAll()
        self.tree.blockSignals(False)
        self._count_chosen()

    def _nodes(self) -> list:
        """Every item in the tree, parents before children."""
        found = []
        stack = [self.tree.topLevelItem(i) for i in range(self.tree.topLevelItemCount())]
        while stack:
            item = stack.pop()
            found.append(item)
            stack += [item.child(i) for i in range(item.childCount())]
        return found

    def _n(self, number: int) -> str:
        grouped = "{n:,}".format(n=int(number))
        return grouped.replace(",", ".") if self.language == "de" else grouped

    def _narrow(self, text: str) -> None:
        needle = text.strip().lower()
        if self.tree is not None:
            # A branch stays visible when anything below it matches, or
            # narrowing would hide the path to what was found.
            for item in reversed(self._nodes()):
                hit = needle in item.text(0).lower()
                below = any(not item.child(i).isHidden() for i in range(item.childCount()))
                item.setHidden(bool(needle) and not hit and not below)
            return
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
        if self.tree is not None:
            self.tree.blockSignals(True)
            for item in self._nodes():
                if not item.isHidden():
                    item.setCheckState(0, state)
            self.tree.blockSignals(False)
            self._count_chosen()
            return
        self.list.blockSignals(True)
        for row in range(self.list.count()):
            item = self.list.item(row)
            if not item.isHidden():
                item.setCheckState(state)
        self.list.blockSignals(False)
        self._count_chosen()

    def _toggle(self, item) -> None:
        """Tick an unticked row, untick a ticked one."""
        if item is None:
            return
        if self.tree is not None:
            ticked = item.checkState(0) == Qt.Checked
            item.setCheckState(0, Qt.Unchecked if ticked else Qt.Checked)
        else:
            ticked = item.checkState() == Qt.Checked
            item.setCheckState(Qt.Unchecked if ticked else Qt.Checked)

    def _toggle_current(self) -> None:
        view = self.tree if self.tree is not None else self.list
        self._toggle(view.currentItem())

    def eventFilter(self, watched, event) -> bool:  # noqa: N802 - Qt naming
        if (
            watched is (self.tree or self.list)
            and event.type() == QEvent.KeyPress
            and event.key() == Qt.Key_Space
        ):
            self._toggle_current()
            return True
        return super().eventFilter(watched, event)

    def _count_chosen(self) -> None:
        self.chosen_label.setText(tr("picked", self.language).format(n=len(self.chosen())))

    def chosen(self) -> List[str]:
        """Every ticked value, hidden rows included: a filter line narrows the
        view, it does not undo a choice made before it was typed."""
        if self.tree is not None:
            return [
                str(item.data(0, Qt.UserRole))
                for item in self._nodes()
                if item.checkState(0) == Qt.Checked
            ]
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
    hierarchical: bool = False,
) -> Optional[List[str]]:
    """Show the list for *field*; return what was ticked, or ``None`` if not accepted."""
    dialog = FacetDialog(parent, title, values, chosen, language, hierarchical)
    if dialog.exec() != QDialog.Accepted:
        log.debug("Value list for %s dismissed", field)
        return None
    return dialog.chosen()
