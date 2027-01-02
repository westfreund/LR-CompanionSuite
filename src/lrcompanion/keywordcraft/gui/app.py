"""The LR-KeywordCraft window.

One page: the library on top, its folders on the left, and on the right the
keywords their names yield. The preview follows every tick by itself -- there
is no "compute" button, because a preview somebody has to ask for is a preview
that is one tick out of date.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Dict, List, Optional

from PySide6.QtCore import QEvent, Qt, QTimer
from PySide6.QtGui import QAction, QColor, QGuiApplication, QIcon, QImage, QPainter, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QSplitter,
    QStyleFactory,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ...catalog.db import has_pending_wal, is_locked
from ...gui import theme
from ...gui.menus import Reveal, open_library
from ...gui.theme import ColourMenu, mark_ink
from ...gui.workers import run_in_thread, wait_for_threads
from ...logging_setup import get_logger, setup_logging
from ...preferences import language as preferred_language
from ...preferences import set_language as remember_language
from ...resources import logo_for
from ...version import KEYWORDCRAFT_NAME, REVISION, SUITE_NAME, __build_date__
from .. import CheckFailed, KeywordCraftError, names
from ..correct import CorrectionResult
from ..hints import hints_for, library_names
from ..plan import Folder, KeywordPlan, texts_in, words_of
from ..rename import ONLY_FOR_KEYWORDS, RenameResult, last_name, proposals
from ..review import RED, count_levels
from ..words import KINDS, Options, key_of, read_path
from .history import HistoryDialog, told
from .i18n import tr
from .keywords import KeywordsPage
from .lamp import TrafficLight
from .names import CorrectDialog, FoldersDialog, NamesDialog
from .notice import Notice
from .workers import (
    ApplyWorker,
    CorrectCheckWorker,
    CorrectWorker,
    LibrariesWorker,
    OpenWorker,
    PlanWorker,
    RenameCheckWorker,
    RenameWorker,
    UndoWorker,
)

log = get_logger("keywordcraft.gui")

FOLDER_COLUMNS = ("col_folder", "col_photos", "col_date")
WORD_COLUMNS = ("col_keyword", "col_kind", "col_missing", "col_there", "col_state")

#: Long enough to gather the ticks one click on a parent folder sets off.
PREVIEW_DELAY_MS = 200

#: How often to look whether a library that could not be used is free again.
LOOK_AGAIN_MS = 2000


class KeywordCraftWindow(QMainWindow):
    """Folder names to keywords, for one library at a time."""

    def __init__(self, language: str = "en", index_path: str = "", catalog: str = ""):
        super().__init__()
        self.language = language
        self.index_path = index_path
        self.threads: list = []
        self.reference = ""
        self.opened = None
        #: The library file as it was when last read, and the folders ticked
        #: before Lightroom had it: a library in use is not read at all.
        self._seen: tuple = ()
        #: Why the library could not be read at all, if it was not.
        self.unread = ""
        self._kept: set = set()
        self.plan: Optional[KeywordPlan] = None
        #: Keywords somebody unticked. Kept by name, so that they stay
        #: unticked while folders and options are being tried out.
        self.refused: Dict[str, str] = {}
        #: What somebody corrected in this library's names, also earlier on.
        self.names = names.Names()
        self.busy = False
        #: The run under way, and how the last one ended: lamp, text, figures.
        self.runner = None
        self.verdict = ("", "outcome_none", {})
        self._said = ""
        self._number = 0
        self._build()
        self._retranslate()
        self.resize(1120, 760)
        self.setWindowIcon(self._icon())
        self._load_libraries(catalog)

    # -- the mark ------------------------------------------------------------

    def _icon(self) -> QIcon:
        icon = QIcon()
        for size in (16, 24, 32, 64, 128, 256):
            icon.addPixmap(self._tinted(size))
        return icon

    def _tinted(self, size: int) -> QPixmap:
        from PySide6.QtCore import QByteArray, QRectF
        from PySide6.QtSvg import QSvgRenderer

        colour = mark_ink(self)
        text = logo_for(size, "keywordcraft").read_text(encoding="utf-8")
        text = text.replace("currentColor", colour.name(QColor.HexRgb))
        renderer = QSvgRenderer(QByteArray(text.encode("utf-8")))
        image = QImage(size, size, QImage.Format_ARGB32)
        image.fill(Qt.transparent)
        painter = QPainter(image)
        painter.setRenderHint(QPainter.Antialiasing, True)
        renderer.render(painter, QRectF(0, 0, size, size))
        painter.end()
        return QPixmap.fromImage(image)

    def changeEvent(self, event) -> None:  # noqa: N802 - Qt naming
        """Re-tint the mark when the colours change under it."""
        super().changeEvent(event)
        if event.type() in (QEvent.PaletteChange, QEvent.ApplicationPaletteChange):
            self._recolour()
        elif event.type() == QEvent.ActivationChange and self.isActiveWindow():
            self._look_again()

    def _look_again(self) -> None:
        """Back at this window: has Lightroom opened or closed the library?

        "Ready" was true when it was written. Nobody should have to remember
        a button to make it true again.
        """
        if self.busy or (self.opened is None and not self.unread):
            return
        if _state_of(self.catalog) != self._seen:
            self._open_library()

    def _recolour(self) -> None:
        if hasattr(self, "mark"):
            self.mark.setPixmap(self._tinted(44))
            self.notice.repaint_sign()
        self.setWindowIcon(self._icon())

    # -- construction --------------------------------------------------------

    def _masthead(self) -> QWidget:
        holder = QWidget()
        row = QHBoxLayout(holder)
        row.setContentsMargins(0, 0, 0, 6)
        self.mark = QLabel()
        self.mark.setPixmap(self._tinted(44))
        row.addWidget(self.mark)
        column = QVBoxLayout()
        name_row = QHBoxLayout()
        name_row.setSpacing(8)
        title = QLabel("<b>{n}</b>".format(n=KEYWORDCRAFT_NAME))
        title.setTextFormat(Qt.RichText)
        name_row.addWidget(title)
        self.revision_label = QLabel(REVISION)
        self.revision_label.setEnabled(False)
        self.revision_label.setToolTip(
            "{s} {r} - build {d}".format(s=SUITE_NAME, r=REVISION, d=__build_date__)
        )
        name_row.addWidget(self.revision_label)
        name_row.addStretch(1)
        column.addLayout(name_row)
        self.purpose_label = QLabel()
        self.purpose_label.setWordWrap(True)
        column.addWidget(self.purpose_label)
        row.addLayout(column, 1)
        return holder

    def _library_row(self) -> QWidget:
        holder = QWidget()
        row = QHBoxLayout(holder)
        row.setContentsMargins(0, 0, 0, 0)
        self.library_label = QLabel()
        row.addWidget(self.library_label)
        self.library_combo = QComboBox()
        self.library_combo.setMinimumWidth(320)
        self.library_combo.currentIndexChanged.connect(self._library_chosen)
        row.addWidget(self.library_combo, 1)
        self.browse_button = QPushButton()
        self.browse_button.clicked.connect(self.do_browse)
        row.addWidget(self.browse_button)
        self.recheck_button = QPushButton()
        self.recheck_button.clicked.connect(self._open_library)
        row.addWidget(self.recheck_button)
        self.lightroom_button = QPushButton()
        self.lightroom_button.clicked.connect(self.do_open_in_lightroom)
        row.addWidget(self.lightroom_button)
        return holder

    def _options_box(self) -> QGroupBox:
        self.what_box = QGroupBox()
        column = QVBoxLayout(self.what_box)
        first, second = QHBoxLayout(), QHBoxLayout()
        self.kind_checks: Dict[str, QCheckBox] = {}
        for kind in KINDS:
            check = QCheckBox()
            check.setChecked(True)
            check.toggled.connect(self._ask_for_preview)
            self.kind_checks[kind] = check
            first.addWidget(check)
        self.library_box = QComboBox()
        self.library_box.setEditable(True)
        self.library_box.setInsertPolicy(QComboBox.NoInsert)
        self.library_box.setCompleter(None)  # what is typed is what is meant
        self.library_box.setMinimumWidth(160)
        self.library_edit = self.library_box.lineEdit()
        self.library_edit.textChanged.connect(self._ask_for_preview)
        first.addWidget(self.library_box, 1)
        self.split_check, self.parents_check = QCheckBox(), QCheckBox()
        for check in (self.split_check, self.parents_check):
            check.setChecked(True)
            check.toggled.connect(self._ask_for_preview)
            second.addWidget(check)
        second.addStretch(1)
        column.addLayout(first)
        column.addLayout(second)
        return self.what_box

    def _folder_side(self) -> QWidget:
        holder = QWidget()
        column = QVBoxLayout(holder)
        column.setContentsMargins(0, 0, 0, 0)
        self.tree = QTreeWidget()
        self.tree.setColumnCount(len(FOLDER_COLUMNS))
        header = self.tree.header()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        for position in (1, 2):
            header.setSectionResizeMode(position, QHeaderView.ResizeToContents)
        # Fusion draws the tick boxes: on the macOS style of Qt 6.10 only the
        # first row of an item view gets one (see metasearch/gui/facets.py).
        self._plain_style = QStyleFactory.create("Fusion")
        if self._plain_style is not None:
            self.tree.setStyle(self._plain_style)
        self.tree.itemChanged.connect(self._folder_ticked)
        Reveal(self.tree, self._folder_at, self.language, self)
        column.addWidget(self.tree, 1)
        row = QHBoxLayout()
        self.all_button, self.none_button = QPushButton(), QPushButton()
        self.all_button.clicked.connect(lambda: self._tick_all(Qt.Checked))
        self.none_button.clicked.connect(lambda: self._tick_all(Qt.Unchecked))
        row.addWidget(self.all_button)
        row.addWidget(self.none_button)
        self.rename_button = QPushButton()
        self.rename_button.clicked.connect(self.do_rename)
        row.addWidget(self.rename_button)
        row.addStretch(1)
        column.addLayout(row)
        return holder

    def _word_side(self) -> QWidget:
        holder = QWidget()
        column = QVBoxLayout(holder)
        column.setContentsMargins(0, 0, 0, 0)
        column.addWidget(self._options_box())
        self.table = QTableWidget(0, len(WORD_COLUMNS))
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.verticalHeader().setVisible(False)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        for position in range(1, len(WORD_COLUMNS)):
            header.setSectionResizeMode(position, QHeaderView.ResizeToContents)
        if self._plain_style is not None:
            self.table.setStyle(self._plain_style)
        self.table.itemChanged.connect(self._word_ticked)
        column.addWidget(self.table, 1)
        row = QHBoxLayout()
        self.names_button = QPushButton()
        self.names_button.clicked.connect(self.do_names)
        row.addWidget(self.names_button)
        row.addStretch(1)
        column.addLayout(row)
        return holder

    def _build(self) -> None:
        central = QWidget()
        outer = QVBoxLayout(central)
        outer.addWidget(self._masthead())
        self.explain_label = QLabel()
        self.explain_label.setWordWrap(True)
        self.explain_label.setEnabled(False)  # muted: help, not a status
        outer.addWidget(self._library_row())
        self.notice = Notice()
        self.state_label = self.notice.label
        outer.addWidget(self.notice)

        adding_page = QWidget()
        adding = QVBoxLayout(adding_page)
        adding.addWidget(self.explain_label)
        self.splitter = QSplitter(Qt.Horizontal)
        self.splitter.addWidget(self._folder_side())
        self.splitter.addWidget(self._word_side())
        self.splitter.setStretchFactor(0, 5)
        self.splitter.setStretchFactor(1, 6)
        self.splitter.setChildrenCollapsible(False)
        adding.addWidget(self.splitter, 1)

        row = QHBoxLayout()
        self.summary_label = QLabel()
        self.summary_label.setWordWrap(True)
        row.addWidget(self.summary_label, 1)
        self.apply_button = QPushButton()
        self.apply_button.clicked.connect(self.do_apply)
        row.addWidget(self.apply_button)
        adding.addLayout(row)

        self.keywords_page = KeywordsPage(self.language)
        self.keywords_page.confirmed_changed.connect(self._keywords_confirmed)
        self.keywords_page.failed.connect(self._page_failed)
        self.keywords_page.correct_wanted.connect(self.do_correct)
        self.tabs = QTabWidget()
        self.tabs.addTab(adding_page, "")
        self.tabs.addTab(self.keywords_page, "")
        outer.addWidget(self.tabs, 1)

        # Below both pages: how a run goes matters to either.
        row = QHBoxLayout()
        self.lamp = TrafficLight()
        row.addWidget(self.lamp)
        self.verdict_label = QLabel()
        self.verdict_label.setWordWrap(True)
        row.addWidget(self.verdict_label, 1)
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setFixedWidth(220)
        row.addWidget(self.progress)
        self.history_button = QPushButton()
        self.history_button.clicked.connect(self.do_history)
        row.addWidget(self.history_button)
        self.undo_button = QPushButton()
        self.undo_button.clicked.connect(self.do_undo)
        row.addWidget(self.undo_button)
        outer.addLayout(row)

        self.log_view = QPlainTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setMaximumHeight(96)
        outer.addWidget(self.log_view)
        self.setCentralWidget(central)

        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setInterval(PREVIEW_DELAY_MS)
        self.timer.timeout.connect(self._preview)
        #: Runs only while the library cannot be used.
        self.waiting = QTimer(self)
        self.waiting.setInterval(LOOK_AGAIN_MS)
        self.waiting.timeout.connect(self._look_again)

        self.statusBar().showMessage(
            "{s} · {n} {r} - build {d}".format(
                s=SUITE_NAME, n=KEYWORDCRAFT_NAME, r=REVISION, d=__build_date__
            )
        )
        self.actions_menu = self.menuBar().addMenu("")
        self.language_action = QAction(self)
        self.language_action.triggered.connect(self.toggle_language)
        self.about_action = QAction(self)
        self.about_action.triggered.connect(self.show_about)
        self.actions_menu.addAction(self.language_action)
        self.colour_menu = ColourMenu(self, self.language, self._recolour)
        self.actions_menu.addMenu(self.colour_menu)
        self.actions_menu.addAction(self.about_action)

    def _retranslate(self) -> None:
        language = self.language
        self.setWindowTitle(KEYWORDCRAFT_NAME)
        for widget, key in (
            (self.purpose_label, "purpose"),
            (self.explain_label, "explain"),
            (self.library_label, "library"),
            (self.browse_button, "browse"),
            (self.recheck_button, "recheck"),
            (self.lightroom_button, "lightroom"),
            (self.all_button, "all_folders"),
            (self.none_button, "no_folders"),
            (self.split_check, "opt_split"),
            (self.parents_check, "opt_parents"),
            (self.apply_button, "apply"),
            (self.undo_button, "undo"),
            (self.history_button, "history"),
            (self.rename_button, "rename"),
            (self.language_action, "language"),
            (self.about_action, "about"),
        ):
            widget.setText(tr(key, language))
        self.recheck_button.setToolTip(tr("recheck_tip", language))
        self.lightroom_button.setToolTip(tr("lightroom_tip", language))
        self.split_check.setToolTip(tr("opt_split_tip", language))
        self.parents_check.setToolTip(tr("opt_parents_tip", language))
        self.history_button.setToolTip(tr("history_tip", language))
        self.rename_button.setToolTip(tr("rename_tip", language))
        self.names_button.setToolTip(tr("names_tip", language))
        self.library_box.setToolTip(tr("opt_library_tip", language))
        self.what_box.setTitle(tr("what", language))
        for kind, check in self.kind_checks.items():
            check.setText(tr("opt_" + kind, language))
        self.tree.setHeaderLabels([tr(key, language) for key in FOLDER_COLUMNS])
        self.table.setHorizontalHeaderLabels([tr(key, language) for key in WORD_COLUMNS])
        if self.library_combo.count():
            self.library_combo.setItemText(0, tr("choose_library", language))
        self.actions_menu.setTitle(tr("menu_actions", language))
        self.colour_menu.retranslate(language)
        self.keywords_page.retranslate(language)
        self._show_tabs()
        self._show_verdict()
        self._show_state()
        self._show_dates()
        self._show_words()

    def toggle_language(self) -> None:
        self.language = "de" if self.language == "en" else "en"
        remember_language(self.language)
        self._retranslate()
        # The month is written in the window's language, so the preview moves
        # along with it.
        self._ask_for_preview()

    def show_about(self) -> None:
        QMessageBox.information(
            self,
            KEYWORDCRAFT_NAME,
            "{n} {r}\nbuild {d}\n\n{p}".format(
                n=KEYWORDCRAFT_NAME,
                r=REVISION,
                d=__build_date__,
                p=tr("purpose", self.language),
            ),
        )

    # -- small things --------------------------------------------------------

    def _log(self, message: str) -> None:
        self.log_view.appendPlainText(message)

    def _start(self, worker) -> None:
        worker.language = self.language
        run_in_thread(worker, self.threads)

    def _failed(self, message: str) -> None:
        self.busy = False
        self._log(tr("failed", self.language).format(e=message))
        self._show_state()
        self._show_words()

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt naming
        self.timer.stop()
        self.waiting.stop()
        wait_for_threads(self.threads)
        super().closeEvent(event)

    def _number_text(self, value: int) -> str:
        text = "{v:,}".format(v=value)
        return text.replace(",", ".") if self.language == "de" else text

    # -- the library ---------------------------------------------------------

    def _load_libraries(self, catalog: str = "") -> None:
        self.library_combo.blockSignals(True)
        self.library_combo.clear()
        self.library_combo.addItem(tr("choose_library", self.language), "")
        self.library_combo.blockSignals(False)
        worker = LibrariesWorker(self.index_path)
        worker.finished.connect(self._libraries_loaded)
        worker.failed.connect(self._failed)
        self._start(worker)
        if catalog:
            self.choose_library(catalog)

    def _libraries_loaded(self, result) -> None:
        libraries, self.reference = result
        known = {self.library_combo.itemData(n) for n in range(self.library_combo.count())}
        self.library_combo.blockSignals(True)
        for name, path in libraries:
            if path not in known:
                self._add_library(name, path)
        self.library_combo.blockSignals(False)
        if self.opened is not None:
            # Opened before it was known how new the other libraries are.
            self._open_library()

    def _add_library(self, name: str, path: str) -> int:
        self.library_combo.addItem(name, path)
        position = self.library_combo.count() - 1
        self.library_combo.setItemData(position, path, Qt.ToolTipRole)
        return position

    def choose_library(self, path: str) -> None:
        """Select the library at *path*, adding it to the list if need be."""
        position = self.library_combo.findData(path)
        if position < 0:
            self.library_combo.blockSignals(True)
            position = self._add_library(Path(path).stem, path)
            self.library_combo.blockSignals(False)
        if position == self.library_combo.currentIndex():
            self._open_library()
        else:
            self.library_combo.setCurrentIndex(position)

    def do_browse(self) -> None:
        path, _filter = QFileDialog.getOpenFileName(
            self,
            tr("browse_title", self.language),
            str(Path(self.catalog).parent) if self.catalog else "",
            tr("browse_filter", self.language),
        )
        if path:
            self.choose_library(path)

    def do_open_in_lightroom(self) -> None:
        if self.catalog and not self.busy:
            open_library(self, self.catalog, self.language)

    @property
    def catalog(self) -> str:
        return str(self.library_combo.currentData() or "")

    def _library_chosen(self, _index: int) -> None:
        self.refused.clear()
        self._kept.clear()
        # A green lamp belongs to the library it was earned on.
        self.progress.setValue(0)
        self._judge("", "outcome_none")
        self.names = names.load(self.catalog) if self.catalog else names.Names()
        self._offer_library_names({})
        self._forget()
        self._open_library()

    def _forget(self) -> None:
        self.opened, self.plan, self.unread = None, None, ""
        self._show_keywords()
        self._number += 1  # a preview still on its way belongs to the old library
        self.timer.stop()
        self.tree.clear()
        self._show_state()
        self._show_words()

    def _open_library(self) -> None:
        if not self.catalog or self.busy:
            return
        self._seen = _state_of(self.catalog)
        worker = OpenWorker(self.catalog, self.reference)
        worker.finished.connect(self._library_opened)
        worker.failed.connect(lambda message: self._unreadable(worker.catalog, message))
        if not self.notice.warning:
            self.notice.say(tr("reading", self.language))
        self._start(worker)

    def _unreadable(self, catalog: str, message: str) -> None:
        if catalog != self.catalog:
            return
        self.opened, self.unread = None, message
        self.tree.clear()
        self._show_keywords()
        self._failed(message)

    def _library_opened(self, opened) -> None:
        if opened.catalog != self.catalog:
            return  # another one was chosen in the meantime
        ticked = set(self.ticked_folders()) or self._kept
        self._kept = ticked if not opened.folders else set()
        self.opened, self.unread = opened, ""
        self._offer_library_names(opened.words, self.library_edit.text())
        self._fill_tree(opened.folders, ticked)
        self._show_keywords()
        if opened.last_run is not None and opened.last_run.interrupted:
            self._log(tr("interrupted", self.language))
        self._show_state()
        self._ask_for_preview()

    def _show_state(self) -> None:
        language, headline = self.language, ""
        if self.unread:
            there = Path(self.catalog).is_file()
            headline = tr("stop_unreadable" if there else "stop_gone", language)
            text = self.unread if there else tr("stop_gone_text", language)
        elif self.opened is None:
            text = tr("reading" if self.catalog else "no_library", language)
        elif self.opened.stopping:
            headline, text = self._obstacle()
        else:
            text = tr("ready", language).format(v=self._version())
            hints = [c.message(language) for c in self.opened.checks if c.level == "warning"]
            text = "\n".join([text] + ["    " + hint for hint in hints])
        if headline:
            self.notice.warn(headline, text)
            self.waiting.start()
        else:
            self.notice.say(text)
            self.waiting.stop()
        self._enable()

    def _obstacle(self) -> tuple:
        """What keeps the library from being used: a headline, and what to do."""
        language, stopping = self.language, self.opened.stopping
        found = {check.name for check in stopping}
        if "lightroom-closed" in found:
            # Its changes on the way are part of that, and no second problem.
            return tr("stop_lightroom", language), tr("stop_lightroom_text", language)
        if not Path(self.catalog).is_file():
            return tr("stop_gone", language), tr("stop_gone_text", language)
        key = "stop_unclean" if "changes-in-catalog" in found else "not_ready"
        return tr(key, language), "\n".join(check.message(language) for check in stopping)

    def _version(self) -> str:
        return self.plan.version if self.plan is not None else self.opened.reference

    def _enable(self) -> None:
        free = self.opened is not None and not self.opened.stopping and not self.busy
        self.apply_button.setEnabled(bool(free and self.plan is not None and self._wanted()))
        movable = self._may_rename()
        last = self.opened.last_run if self.opened is not None else None
        self.undo_button.setEnabled(last is not None and self._may_take_back(last))
        # Reading the log is possible while Lightroom has the library.
        self.history_button.setEnabled(
            self.opened is not None and bool(self.opened.runs) and not self.busy
        )
        self.rename_button.setEnabled(movable)
        self.keywords_page.correct_button.setEnabled(bool(free and self.opened.verdicts))
        self.lightroom_button.setEnabled(bool(self.catalog) and not self.busy)
        for widget in (
            self.library_combo,
            self.browse_button,
            self.recheck_button,
            self.tree,
            self.table,
            self.what_box,
            self.all_button,
            self.none_button,
        ):
            widget.setEnabled(not self.busy)
        self._show_names_count()

    def _show_keywords(self) -> None:
        """The second page: what the library has already."""
        if self.opened is None:
            self.keywords_page.show_verdicts([], empty="reading" if self.catalog else "kw_choose")
        else:
            # Not read at all while Lightroom has it, so not "there are none".
            empty = "kw_none" if self.opened.folders else "kw_locked"
            self.keywords_page.show_verdicts(
                self.opened.verdicts, self.names.confirmed, Path(self.catalog).stem, empty
            )
        self._show_tabs()

    def _show_tabs(self) -> None:
        red = count_levels(self.keywords_page.verdicts)[RED]
        key = "page_keywords_count" if red else "page_keywords"
        self.tabs.setTabText(0, tr("page_add", self.language))
        self.tabs.setTabText(1, tr(key, self.language).format(n=red))

    def _keywords_confirmed(self, paths: list) -> None:
        self._keep(self.names._replace(confirmed=tuple(paths)))
        self._show_tabs()

    def _page_failed(self, message: str) -> None:
        self._log(tr("failed", self.language).format(e=message))

    def _may_rename(self) -> bool:
        """A library without a keyword list can still have its folders renamed."""
        if self.opened is None or self.busy or not self.opened.folders:
            return False
        return all(check.name in ONLY_FOR_KEYWORDS for check in self.opened.stopping)

    def _may_take_back(self, run) -> bool:
        if run.folders:
            return self._may_rename()
        return self.opened is not None and not self.opened.stopping and not self.busy

    def _offer_library_names(self, existing: Dict[str, int], text: Optional[str] = None) -> None:
        """What could stand for the library, without touching what stands there."""
        own = Path(self.catalog).stem if self.catalog else ""
        text = (self.names.library or own) if text is None else text
        for widget in (self.library_box, self.library_edit):
            widget.blockSignals(True)
        self.library_box.clear()
        if own:
            self.library_box.addItems(library_names(own, existing))
        self.library_edit.setText(text)
        for widget in (self.library_box, self.library_edit):
            widget.blockSignals(False)

    # -- the folders ---------------------------------------------------------

    def _fill_tree(self, folders: List[Folder], ticked=frozenset()) -> None:
        """The folders as a tree, with one tick box each and a count."""
        self.tree.blockSignals(True)
        self.tree.clear()
        items: Dict[tuple, QTreeWidgetItem] = {}
        for folder in folders:
            above, name = None, folder.root_name or folder.root
            if folder.path:
                parts = folder.path.strip("/").split("/")
                name = parts[-1]
                for depth in range(len(parts) - 1, -1, -1):
                    above = items.get((folder.root_id, "/".join(parts[:depth])))
                    if above is not None:
                        name = "/".join(parts[depth:])
                        break
            item = QTreeWidgetItem([name, "", ""])
            item.setData(0, Qt.UserRole, folder)
            item.setToolTip(0, folder.full_path)
            item.setTextAlignment(1, Qt.AlignRight | Qt.AlignVCenter)
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable | Qt.ItemIsAutoTristate)
            if above is None:
                self.tree.addTopLevelItem(item)
            else:
                above.addChild(item)
            items[(folder.root_id, folder.path.strip("/"))] = item
        for item in items.values():
            if not item.childCount():
                chosen = item.data(0, Qt.UserRole).id in ticked
                item.setCheckState(0, Qt.Checked if chosen else Qt.Unchecked)
        # One level open: enough to see the days of a library sorted by year.
        self.tree.expandToDepth(1 if self.tree.topLevelItemCount() < 4 else 0)
        self.tree.blockSignals(False)
        self._show_dates()

    def _items(self) -> List[QTreeWidgetItem]:
        found, waiting = (
            [],
            [self.tree.topLevelItem(n) for n in range(self.tree.topLevelItemCount())],
        )
        while waiting:
            item = waiting.pop(0)
            found.append(item)
            waiting = [item.child(n) for n in range(item.childCount())] + waiting
        return found

    def _show_dates(self) -> None:
        """What the names say about the time, before anything is ticked."""
        options = self.options()
        self.tree.blockSignals(True)
        for item in self._items():
            folder = item.data(0, Qt.UserRole)
            item.setText(1, self._number_text(folder.photos) if folder.photos else "")
            dated = read_path(folder.root, folder.path, options).dated
            shown = tr("dated_" + (dated or "none"), self.language) if folder.photos else ""
            item.setText(2, shown)
        self.tree.blockSignals(False)

    def ticked_folders(self) -> List[int]:
        """The folders to read. A half ticked parent stands for its children."""
        return [
            item.data(0, Qt.UserRole).id
            for item in self._items()
            if item.checkState(0) == Qt.Checked
        ]

    def _tick_all(self, state) -> None:
        self.tree.blockSignals(True)
        for item in self._items():
            if not item.childCount():
                item.setCheckState(0, state)
        self.tree.blockSignals(False)
        self.tree.viewport().update()
        self._ask_for_preview()

    def _folder_ticked(self, _item, column: int) -> None:
        if column == 0:
            self._ask_for_preview()

    def _folder_at(self, position) -> dict:
        item = self.tree.itemAt(position)
        if item is None:
            return {}
        return {
            "library": self.catalog,
            "folder": item.data(0, Qt.UserRole).full_path,
            "busy": self.busy,
        }

    # -- the preview ---------------------------------------------------------

    def options(self) -> Options:
        return Options(
            kinds=frozenset(k for k, check in self.kind_checks.items() if check.isChecked()),
            library=self.library_edit.text().strip(),
            split=self.split_check.isChecked(),
            parents=self.parents_check.isChecked(),
            month_language=self.language,
            renames=self.names.renames,
        )

    def _ask_for_preview(self, *_ignored) -> None:
        self.library_edit.setEnabled(self.kind_checks["library"].isChecked())
        if self.opened is None or self.busy:
            return
        # What is on the screen no longer matches the ticks, so it must not be
        # possible to write it.
        self.plan = None
        self._number += 1
        self._enable()
        self.timer.start()

    def _preview(self) -> None:
        folders = self.ticked_folders()
        self._remember_library()
        if self.opened is None or not folders:
            self._show_words()
            return
        worker = PlanWorker(self._number, self.catalog, folders, self.options())
        worker.finished.connect(self._planned)
        worker.failed.connect(self._failed)
        self._start(worker)

    def _remember_library(self) -> None:
        text = self.library_edit.text().strip()
        text = "" if self.catalog and text == Path(self.catalog).stem else text
        if self.catalog and text != self.names.library:
            self._keep(self.names._replace(library=text))

    def _keep(self, kept: names.Names) -> None:
        self.names = kept
        try:
            names.save(self.catalog, kept)
        except OSError as error:
            self._log(tr("failed", self.language).format(e=error))

    def texts(self) -> Dict[str, int]:
        """The texts of the ticked folders, as the folders spell them."""
        return texts_in(self.plan.folders, self.options()) if self.plan is not None else {}

    def do_names(self) -> None:
        """Go through the texts before they become keywords."""
        texts = self.texts()
        if not texts or self.busy:
            return
        spelling = self.opened.spelling.knowing(self.names.right)
        dialog = NamesDialog(
            texts, self.opened.words, self.names.texts, self.language, self, spelling
        )
        dialog.words_right.connect(self._words_right)
        if not self.show_names(dialog):
            return
        # Only what was on the list is decided anew; other folders keep theirs.
        shown = {key_of(text) for text in texts}
        kept = {t: better for t, better in self.names.texts.items() if key_of(t) not in shown}
        self._keep(self.names._replace(texts={**kept, **dialog.answers()}))
        self._ask_for_preview()

    def _words_right(self, words: list) -> None:
        known = {key_of(word) for word in self.names.words}
        new = tuple(word for word in words if key_of(word) not in known)
        self._keep(self.names._replace(words=self.names.words + new))
        self._show_names_count()

    def show_names(self, dialog) -> bool:
        """Its own small method, so that a headless test can answer the list."""
        return dialog.exec() == NamesDialog.Accepted

    def _show_names_count(self) -> None:
        open_hints = 0
        texts = self.texts()
        if texts:
            done = {key_of(text) for text in self.names.texts}
            spelling = self.opened.spelling.knowing(self.names.right)
            hints = hints_for(texts, self.opened.words, spelling)
            open_hints = sum(key_of(hint.text) not in done for hint in hints)
        text = tr("names_count" if open_hints else "names", self.language).format(n=open_hints)
        self.names_button.setText(text)
        self.names_button.setEnabled(bool(texts) and not self.busy)

    def _planned(self, result) -> None:
        number, plan = result
        if number != self._number:
            return  # a newer preview is on its way
        self.plan = plan
        self._show_words()

    def _wanted(self) -> tuple:
        return self.plan.without(self.refused.values()).wanted if self.plan is not None else ()

    def _show_words(self) -> None:
        language = self.language
        rows = words_of(self.plan) if self.plan is not None else []
        self.table.blockSignals(True)
        self.table.setRowCount(len(rows))
        for row, word in enumerate(rows):
            if not word.missing:
                state = "state_complete"
            else:
                state = "state_new" if word.is_new else "state_known"
            values = (
                word.text,
                tr("kind_" + word.kind, language),
                self._number_text(word.missing),
                self._number_text(word.already),
                tr(state, language),
            )
            for column, value in enumerate(values):
                cell = QTableWidgetItem(value)
                if column in (2, 3):
                    cell.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                if column == 0:
                    cell.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsUserCheckable)
                    refused = key_of(word.text) in self.refused
                    cell.setCheckState(Qt.Unchecked if refused else Qt.Checked)
                elif not word.missing:
                    cell.setFlags(Qt.ItemIsSelectable)
                self.table.setItem(row, column, cell)
        self.table.blockSignals(False)
        self._show_names_count()
        self._show_summary()

    def _word_ticked(self, item) -> None:
        if item.column() != 0:
            return
        if item.checkState() == Qt.Checked:
            self.refused.pop(key_of(item.text()), None)
        else:
            self.refused[key_of(item.text())] = item.text()
        self._show_summary()

    def _show_summary(self) -> None:
        language = self.language
        if self.busy:
            text = tr("working", language)
        elif self.plan is None:
            waiting = "summary_wait" if self.ticked_folders() else "summary_none"
            text = tr(waiting, language) if self.opened and self.opened.folders else ""
        else:
            plan = self.plan.without(self.refused.values())
            text = tr("summary" if plan.wanted else "summary_done", language).format(
                a=self._number_text(plan.assignments),
                p=self._number_text(plan.photographs),
                k=self._number_text(len(plan.new_keywords)),
            )
        self.summary_label.setText(text)
        self._enable()

    # -- writing, and taking back --------------------------------------------

    def ask(self, title: str, text: str, yes: str) -> bool:
        """A question whose buttons say what they do.

        Its own small method so that a headless test can answer it.
        """
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Question)
        box.setWindowTitle(KEYWORDCRAFT_NAME)
        box.setText(title)
        box.setInformativeText(text)
        go = box.addButton(yes, QMessageBox.AcceptRole)
        stop = box.addButton(tr("cancel", self.language), QMessageBox.RejectRole)
        box.setDefaultButton(stop)
        box.setEscapeButton(stop)
        box.exec()
        return box.clickedButton() is go

    def _begin(self, worker, finished) -> None:
        self.busy = True
        self.runner, self._said = worker, ""
        self.progress.setValue(0)
        self._judge("", "outcome_running")
        worker.said.connect(self._step)
        worker.finished.connect(finished)
        worker.failed.connect(self._run_failed)
        self._show_summary()
        self._start(worker)

    def _step(self, step: str, share: float) -> None:
        self.progress.setValue(int(share * 100))
        if step != self._said:
            self._said = step
            self._log(tr("step_" + step, self.language))

    def _judge(self, lamp: str, text: str, **figures) -> None:
        """Say how the run stands: a lamp, and the same thing in words."""
        self.verdict = (lamp, text, figures)
        self._show_verdict()

    def _show_verdict(self) -> None:
        lamp, text, figures = self.verdict
        said = tr(text, self.language).format(
            **{key: self._number_text(value) for key, value in figures.items()}
        )
        self.lamp.show_lamp(lamp)
        self.lamp.setToolTip(said)
        self.lamp.setAccessibleName(said)
        self.verdict_label.setText(said)

    def _run_failed(self, message: str) -> None:
        self._failed(message)
        if self.runner.refused:
            self._judge("warning", "outcome_refused")
        else:
            self._judge("error", "outcome_failed")
        # Lightroom may have been opened in between: look again.
        self._open_library()

    def do_apply(self) -> None:
        if self.plan is None or not self._wanted():
            return
        language, plan = self.language, self.plan.without(self.refused.values())
        text = tr("confirm", language).format(
            a=self._number_text(plan.assignments),
            p=self._number_text(plan.photographs),
            l=Path(self.catalog).stem,
        )
        if self.ask(tr("confirm_title", language), text, tr("confirm_yes", language)):
            self._begin(ApplyWorker(plan, self.reference), self._applied)

    def _applied(self, result) -> None:
        self.busy = False
        self.plan = None  # it described the library as it was
        self._show_summary()
        self._log(
            tr("applied", self.language).format(
                a=self._number_text(result.assignments),
                p=self._number_text(result.photographs),
                b=result.backup,
            )
        )
        self._log(tr("applied_next", self.language))
        self.progress.setValue(100)
        self._judge("ok", "outcome_applied", a=result.assignments, p=result.photographs)
        self._open_library()

    def do_undo(self) -> None:
        run = self.opened.last_run if self.opened is not None else None
        if run is None:
            return
        key = "undo_rename_confirm" if run.folders else "undo_confirm"
        text = tr("undo_correct_confirm" if run.corrected else key, self.language).format(
            w=run.when[:16].replace("T", " "),
            a=self._number_text(run.assignments),
            n=self._number_text(run.folders or run.corrected),
            l=Path(run.catalog).stem,
        )
        if self.ask(tr("undo_title", self.language), text, tr("undo_yes", self.language)):
            self._begin(UndoWorker([run.journal], self.reference), self._taken_back)

    def do_history(self) -> None:
        """Every run on this library; take back the ones somebody ticks."""
        if self.opened is None or self.busy:
            return
        dialog = HistoryDialog(self.opened.runs, self._may_take_back, self.language, self)
        chosen = dialog.chosen() if self.show_names(dialog) else []
        if not chosen:
            return
        lines = [
            "{w}  {t}".format(w=run.when[:16].replace("T", " "), t=told(run, self.language))
            for run in chosen
        ]
        if len(lines) > 12:
            lines[12:] = [tr("rename_more", self.language).format(n=len(lines) - 12)]
        text = tr("history_confirm", self.language).format(s="\n".join(lines))
        title = tr("history_confirm_title", self.language)
        if self.ask(title, text, tr("undo_yes", self.language)):
            journals = [run.journal for run in chosen]
            self._begin(UndoWorker(journals, self.reference), self._taken_back)

    def _taken_back(self, taken) -> None:
        for result in taken.results:
            if isinstance(result, RenameResult):
                self._renamed_back(result)
            elif isinstance(result, CorrectionResult):
                self._keep(names.unfollow(self.names, result.pairs))
                self._run_over("outcome_corrected_back", n=len(result.pairs))
            else:
                self._undone(result)
        if taken.error is not None:
            error = taken.error
            plain = isinstance(error, KeywordCraftError)
            message = error.message(self.language) if plain else str(error)
            self._log(tr("failed", self.language).format(e=message))
            lamp = "warning" if plain and not isinstance(error, CheckFailed) else "error"
            self._judge(lamp, "outcome_history_part", n=len(taken.results), m=taken.asked)
        elif taken.asked > 1:
            self._judge("ok", "outcome_history", n=taken.asked)
        self._open_library()

    # -- the folders' own names ----------------------------------------------

    def do_rename(self) -> None:
        """Choose folders and names, have them checked, and ask."""
        if not self._may_rename():
            return
        item = self.tree.currentItem()
        folders = self.opened.folders
        spelling = self.opened.spelling.knowing(self.names.right)
        dialog = FoldersDialog(
            folders,
            proposals(folders, self.options(), self.opened.words, self.names.texts, spelling),
            item.data(0, Qt.UserRole).id if item is not None and item.isSelected() else None,
            self.language,
            self,
            spelling,
        )
        dialog.words_right.connect(self._words_right)
        wanted = dialog.answers() if self.show_names(dialog) else {}
        if not wanted:
            return
        self.busy = True
        self._show_summary()
        worker = RenameCheckWorker(self.catalog, wanted, self.index_path)
        self.runner = worker
        worker.finished.connect(self._rename_checked)
        worker.failed.connect(self._run_failed)
        self._start(worker)

    def _rename_checked(self, result) -> None:
        self.busy = False
        self._show_summary()
        language, (plan, shared) = self.language, result
        lines = [
            "{o} → {n}".format(o=last_name(step.old), n=last_name(step.new)) for step in plan.steps
        ]
        if len(lines) > 12:
            lines[12:] = [tr("rename_more", language).format(n=len(lines) - 12)]
        for key, libraries in (("rename_shared", shared.using), ("rename_unread", shared.unread)):
            if libraries:
                lines += ["", tr(key, language).format(l=", ".join(libraries))]
        text = tr("rename_confirm", language).format(
            s="\n".join(lines),
            p=self._number_text(plan.photographs),
            l=Path(self.catalog).stem,
        )
        if self.ask(tr("rename_confirm_title", language), text, tr("rename_yes", language)):
            self._begin(RenameWorker(plan, self.reference), self._renamed)

    def _renamed(self, result) -> None:
        self._log(tr("renamed", self.language).format(n=result.folders, b=result.backup))
        self._run_over("outcome_renamed", n=result.folders)
        self._open_library()

    def _renamed_back(self, result) -> None:
        self._run_over("outcome_renamed_back", n=result.folders)

    def _run_over(self, outcome: str, **figures) -> None:
        self.busy = False
        self.plan = None  # it read the old names
        self._show_summary()
        self.progress.setValue(100)
        self._judge("ok", outcome, **figures)

    # -- the keywords that are there -----------------------------------------

    def do_correct(self) -> None:
        """Choose keywords and better names, have them checked, and ask."""
        if self.opened is None or self.opened.stopping or self.busy:
            return
        page = self.keywords_page
        selected = {v.keyword.id for v in page.selected()}
        dialog = CorrectDialog(page.verdicts, selected, self.language, self)
        wanted = dialog.answers() if self.show_names(dialog) else {}
        if not wanted:
            return
        self.busy = True
        self._show_summary()
        worker = CorrectCheckWorker(self.catalog, wanted)
        self.runner = worker
        worker.finished.connect(self._correct_checked)
        worker.failed.connect(self._run_failed)
        self._start(worker)

    def _correct_checked(self, plan) -> None:
        self.busy = False
        self._show_summary()
        language = self.language
        lines = [
            tr("correct_merge" if change.merge else "correct_rename", language).format(
                o=change.old, n=change.new, p=self._number_text(change.photos)
            )
            for change in plan.changes
        ]
        if len(lines) > 12:
            lines[12:] = [tr("rename_more", language).format(n=len(lines) - 12)]
        if plan.smart:
            lines += ["", tr("correct_smart", language).format(l=", ".join(plan.smart))]
        text = tr("correct_confirm", language).format(s="\n".join(lines), l=Path(self.catalog).stem)
        if self.ask(tr("correct_confirm_title", language), text, tr("correct_yes", language)):
            self._begin(CorrectWorker(plan, self.reference), self._corrected)

    def _corrected(self, result) -> None:
        self._log(tr("corrected", self.language).format(n=len(result.pairs), b=result.backup))
        before = self.names
        texts = texts_in(self.opened.folders, self.options())
        after = names.follow(before, self.catalog, result.pairs, texts)
        if after != before:
            self._keep(after)
            self._offer_library_names(self.opened.words)
            new = [
                "{o} → {n}".format(o=old, n=better)
                for old, better in after.texts.items()
                if before.texts.get(old) != better
            ]
            if new:
                self._log(tr("corrected_folders", self.language).format(s="; ".join(new)))
        self._run_over("outcome_corrected", n=len(result.pairs), p=result.photographs)
        self._open_library()

    def _undone(self, result) -> None:
        self.busy = False
        self.plan = None  # it described the library as it was
        self._show_summary()
        self._log(
            tr("undone", self.language).format(
                n=self._number_text(result.removed), k=len(result.keywords_removed)
            )
        )
        if result.gone_already:
            self._log(
                tr("undone_gone", self.language).format(n=self._number_text(result.gone_already))
            )
        if result.keywords_kept:
            self._log(tr("undone_kept", self.language).format(k=", ".join(result.keywords_kept)))
        self.progress.setValue(100)
        self._judge("ok", "outcome_undone", n=result.removed)


def _state_of(catalog: str) -> tuple:
    """Enough about the library file to tell that it is not as it was."""
    path = Path(catalog)
    try:
        return is_locked(path), has_pending_wal(path), path.stat().st_mtime_ns
    except OSError:
        return ()


def run(argv=None, language: str = "", index_path: str = "", catalog: str = "") -> int:
    setup_logging(tag="lrkey")
    arguments = list(argv if argv is not None else sys.argv)
    application = QApplication.instance() or QApplication(arguments)
    theme.apply(application)
    window = KeywordCraftWindow(
        language=preferred_language(language), index_path=index_path, catalog=catalog
    )
    # On the application, not only the window: that is what the macOS Dock and
    # the Windows task bar read.
    application.setWindowIcon(window.windowIcon())
    window.show()
    if QGuiApplication.instance() is application:
        return application.exec()
    return 0
