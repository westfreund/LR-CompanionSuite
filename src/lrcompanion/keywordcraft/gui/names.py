"""The two lists to work through: texts that become keywords, and folders.

Every row says what something is called, what it could be called, and why that
is proposed. Nothing is ticked beforehand. A proposal is worked out by comparing
letters, and only somebody who was there knows whether ``Tim`` is a person or
the museum called TIM.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

from typing import Collection, Dict, List, Mapping, NamedTuple, Optional, Sequence, Tuple

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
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

from ..hints import DICTIONARY, LONG, Hint, hints_for
from ..plan import Folder
from ..rename import composed, last_name
from ..review import DICTIONARY as IN_DICTIONARY
from ..review import GREEN, Verdict, explain
from ..spelling import SILENT, Spelling
from ..words import key_of, words_in
from .i18n import tr

TEXT, BECOMES, WHY, PHOTOS = range(4)


class Row(NamedTuple):
    """One line of a list."""

    key: object  # what the answer is filed under
    shown: str
    becomes: str
    why: str
    photos: int
    ticked: bool = False
    worth_it: bool = True  # shown without being asked for
    tip: str = ""
    doubtful: Tuple[str, ...] = ()  # the words somebody can call right
    plain: str = ""  # what it is called now, for when they do
    guessed: bool = False  # the proposal is the dictionary's, nothing proves it


class WorkList(QDialog):
    """Tick what should be changed; type where the proposal is not right."""

    #: Words somebody has called right.
    words_right = Signal(list)

    def __init__(self, rows: Sequence[Row], language: str, words: Sequence[str], parent=None):
        """*words* are the keys of title, explanation, first column and button."""
        super().__init__(parent)
        self.language, self.rows = language, list(rows)
        title, explanation, first_column, use = words
        self.setWindowTitle(tr(title, language))
        self.resize(900, 560)
        column = QVBoxLayout(self)
        explain = QLabel(tr(explanation, language))
        explain.setWordWrap(True)
        column.addWidget(explain)

        columns = (first_column, "names_col_becomes", "names_col_why", "col_photos")
        self.table = QTableWidget(len(self.rows), len(columns))
        self.table.setHorizontalHeaderLabels([tr(key, language) for key in columns])
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        header = self.table.horizontalHeader()
        for position in (TEXT, BECOMES):
            header.setSectionResizeMode(position, QHeaderView.Stretch)
        for position in (WHY, PHOTOS):
            header.setSectionResizeMode(position, QHeaderView.ResizeToContents)
        # Fusion, for the tick boxes: see metasearch/gui/facets.py.
        self._plain_style = QStyleFactory.create("Fusion")
        if self._plain_style is not None:
            self.table.setStyle(self._plain_style)
        for number, row in enumerate(self.rows):
            self._fill(number, row)
        self.table.itemChanged.connect(self._changed)
        column.addWidget(self.table, 1)

        line = QHBoxLayout()
        self.all_check = QCheckBox(tr("names_show_all", language))
        self.all_check.toggled.connect(self._show_rows)
        line.addWidget(self.all_check)
        # A dictionary turns towns into other words: those are ticked one by one.
        tick = "names_tick_proven" if any(r.guessed for r in self.rows) else "names_tick_all"
        self.tick_button = QPushButton(tr(tick, language))
        self.tick_button.setEnabled(any(r.worth_it and not r.guessed for r in self.rows))
        self.tick_button.setAutoDefault(False)
        self.tick_button.clicked.connect(self._tick_proposals)
        line.addWidget(self.tick_button)
        self.right_button = QPushButton(tr("kw_confirm", language))
        self.right_button.setToolTip(tr("names_right_tip", language))
        self.right_button.setAutoDefault(False)
        self.right_button.clicked.connect(self._say_right)
        self.right_button.setVisible(any(row.doubtful for row in self.rows))
        line.addWidget(self.right_button)
        self.table.itemSelectionChanged.connect(self._selected)
        self._selected()
        line.addStretch(1)
        cancel = QPushButton(tr("cancel", language))
        cancel.setAutoDefault(False)
        cancel.clicked.connect(self.reject)
        line.addWidget(cancel)
        self.use_button = QPushButton(tr(use, language))
        self.use_button.setAutoDefault(False)
        self.use_button.clicked.connect(self.accept)
        line.addWidget(self.use_button)
        column.addLayout(line)
        self.all_check.setChecked(not any(row.worth_it for row in self.rows))
        self._show_rows()

    def _fill(self, number: int, row: Row) -> None:
        first = QTableWidgetItem(row.shown)
        first.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsUserCheckable)
        first.setCheckState(Qt.Checked if row.ticked else Qt.Unchecked)
        first.setToolTip(row.tip or row.shown)
        why = QTableWidgetItem(row.why)
        why.setToolTip(row.why)
        count = QTableWidgetItem(str(row.photos))
        count.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
        for cell in (why, count):
            cell.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
        for position, cell in enumerate((first, QTableWidgetItem(row.becomes), why, count)):
            self.table.setItem(number, position, cell)

    def _show_rows(self, *_ignored) -> None:
        for number, row in enumerate(self.rows):
            self.table.setRowHidden(number, not row.worth_it and not self.all_check.isChecked())

    def _changed(self, item) -> None:
        """Typing something better says yes to it."""
        if item.column() == BECOMES:
            self.table.item(item.row(), TEXT).setCheckState(Qt.Checked)

    def _doubtful(self) -> List[int]:
        rows = sorted({index.row() for index in self.table.selectedIndexes()})
        return [r for r in rows if self.rows[r].doubtful and not self.table.isRowHidden(r)]

    def _selected(self) -> None:
        self.right_button.setEnabled(bool(self._doubtful()))

    def _say_right(self) -> None:
        """Takes the proposal off these rows; kept at once, whatever Cancel does."""
        chosen = self._doubtful()
        said = {key_of(word): word for r in chosen for word in self.rows[r].doubtful}
        for number, row in enumerate(self.rows):
            # The same word may stand in other rows; settled there only if it
            # was the whole question.
            if not row.doubtful or any(key_of(w) not in said for w in row.doubtful):
                continue
            row = self.rows[number] = row._replace(doubtful=(), why=tr("why_right", self.language))
            self.table.item(number, BECOMES).setText(row.plain)
            self.table.item(number, TEXT).setCheckState(Qt.Unchecked)
            self.table.item(number, WHY).setText(row.why)
        self._selected()
        self.words_right.emit(sorted(said.values()))

    def _tick_proposals(self) -> None:
        for number, row in enumerate(self.rows):
            if row.guessed or not row.worth_it:
                continue
            if self.table.item(number, BECOMES).text().strip():
                self.table.item(number, TEXT).setCheckState(Qt.Checked)

    def _ticked(self) -> Dict[object, str]:
        return {
            row.key: self.table.item(number, BECOMES).text().strip()
            for number, row in enumerate(self.rows)
            if self.table.item(number, TEXT).checkState() == Qt.Checked
        }


class NamesDialog(WorkList):
    """The texts out of the folder names, before they become keywords."""

    def __init__(
        self,
        texts: Mapping[str, int],
        existing: Mapping[str, int],
        chosen: Mapping[str, str],
        language: str = "en",
        parent=None,
        spelling: Spelling = SILENT,
    ):
        hints = {hint.text: hint for hint in hints_for(texts, existing, spelling)}
        kept = {key_of(text): better for text, better in chosen.items()}
        rows = []
        for text, photos in texts.items():
            hint, better = hints.get(text), kept.get(key_of(text))
            proposal = better if better is not None else (hint.proposal if hint else "")
            known = hint is not None or better is not None
            why = _reason(hint, language)
            unknown = tuple(spelling.unknown_in(text))
            if not why and unknown:
                why = tr("why_unknown", language).format(w=", ".join(unknown))
            # A decision somebody made is not taken back by a word being right.
            doubtful = (hint.words if hint else ()) or unknown if better is None else ()
            ticked = better is not None
            guessed = hint is not None and any(spelling.guess(word) for word in hint.words)
            rows.append(
                Row(
                    text,
                    text,
                    proposal,
                    why,
                    photos,
                    ticked,
                    known,
                    doubtful=doubtful,
                    plain=text,
                    guessed=guessed and better is None,
                )
            )
        # What is worth a look first, then the rest in the order of the folders.
        rows.sort(key=lambda row: not row.worth_it)
        words = ("names_title", "names_explain", "names_col_text", "names_use")
        super().__init__(rows, language, words, parent)

    def answers(self) -> Dict[str, str]:
        """What every ticked text should become. Empty means no keyword."""
        return {text: better for text, better in self._ticked().items() if better != text}


def _reason(hint: Optional[Hint], language: str) -> str:
    if hint is None:
        return ""
    key = "why_long_open" if hint.why == LONG and not hint.proposal else "why_" + hint.why
    return tr(key, language).format(n=hint.photos, o=hint.other)


class CorrectDialog(WorkList):
    """The keywords the library has, to be renamed or merged."""

    def __init__(
        self,
        verdicts: Sequence[Verdict],
        selected: Collection[int] = (),
        language: str = "en",
        parent=None,
    ):
        """*selected* are the ids of those marked on the page; they come first."""
        self.now = {v.keyword.id: v.keyword.name for v in verdicts}
        rows = [
            Row(
                v.keyword.id,
                v.keyword.path,
                (v.proposal if v.level != GREEN else "") or v.keyword.name,
                explain(v, language),
                v.keyword.photos,
                worth_it=v.keyword.id in selected if selected else bool(v.proposal),
                guessed=any(reason.why == IN_DICTIONARY for reason in v.reasons),
            )
            for v in verdicts
        ]
        rows.sort(key=lambda row: not row.worth_it)
        words = ("correct_title", "correct_explain", "correct_col", "rename_use")
        super().__init__(rows, language, words, parent)

    def _tick_proposals(self) -> None:
        for number, row in enumerate(self.rows):
            if row.guessed or not row.worth_it:
                continue
            if self.table.item(number, BECOMES).text() != self.now[row.key]:
                self.table.item(number, TEXT).setCheckState(Qt.Checked)

    def answers(self) -> Dict[int, str]:
        """What every ticked keyword is to become, by id."""
        return {tag: text for tag, text in self._ticked().items() if text != self.now[tag]}


class FoldersDialog(WorkList):
    """The folders themselves, to be renamed on the disk and in the library."""

    def __init__(
        self,
        folders: Sequence[Folder],
        proposed: Mapping[int, str],
        current: Optional[int] = None,
        language: str = "en",
        parent=None,
        spelling: Spelling = SILENT,
    ):
        """*current* is the folder somebody had selected; it comes first."""
        rows: List[Row] = []
        for folder in folders:
            if not folder.path:
                continue  # where the library begins: Lightroom's to move
            better, now = proposed.get(folder.id, ""), last_name(folder.path)
            there = {key_of(word) for word in words_in(better)}
            guessed = tuple(
                w for w in words_in(composed(now)) if key_of(spelling.guess(w) or "-") in there
            )
            unknown = tuple(spelling.unknown_in(composed(now)))
            if better:
                why = tr("why_" + DICTIONARY if guessed else "why_folder", language)
            elif unknown:
                why = tr("why_unknown", language).format(w=", ".join(unknown))
            else:
                why = tr("why_selected", language) if folder.id == current else ""
            photos = sum(
                f.photos
                for f in folders
                if f.root_id == folder.root_id and f.path.startswith(folder.path)
            )
            known = bool(better) or folder.id == current
            # What is not proposed starts from the name as it is: a name is
            # corrected more often than it is made up anew.
            becomes = better or now
            rows.append(
                Row(
                    folder.id,
                    folder.path,
                    becomes,
                    why,
                    photos,
                    worth_it=known,
                    tip=folder.full_path,
                    doubtful=guessed if better else unknown,
                    plain=now,
                    guessed=bool(guessed),
                )
            )
        rows.sort(key=lambda row: (row.key != current, not row.worth_it))
        words = ("rename_title", "rename_explain", "rename_col", "rename_use")
        super().__init__(rows, language, words, parent)

    def answers(self) -> Dict[int, str]:
        """The new name of every ticked folder, by id; unchanged ones left out."""
        now = {row.key: composed(last_name(row.shown)) for row in self.rows}
        return {n: name for n, name in self._ticked().items() if composed(name) != now[n]}
