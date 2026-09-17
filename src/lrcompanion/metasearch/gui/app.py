"""The LR-MetaSearch window.

Built on what the folder tool's window had to learn the hard way: one tab per
step rather than one long scrolling column, the log outside the tabs because an
error behind a tab is an error nobody sees, and the buttons in the order the
work is done.

Nothing here writes to a catalog. The one command that writes anything at all
is the export, and it writes into copies it made itself.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import List, Optional

from PySide6.QtCore import Qt
from PySide6.QtGui import (
    QAction,
    QColor,
    QDoubleValidator,
    QFont,
    QGuiApplication,
    QIcon,
    QImage,
    QIntValidator,
    QPainter,
    QPixmap,
)
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QCompleter,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from ...logging_setup import get_logger, setup_logging
from ...resources import logo_for
from ...version import METASEARCH_NAME, REVISION, SUITE_NAME, __build_date__
from .. import default_index_path
from ..query import Filter, cameras, lenses
from ..query import keywords as list_keywords
from ..store import Index, IndexError_
from .i18n import tr
from .profiles import ProfileError, SearchProfile
from .profiles import delete_profile as delete_search_profile
from .profiles import list_profiles as list_search_profiles
from .profiles import load_profile as load_search_profile
from .profiles import save_profile as save_search_profile
from .workers import DuplicateWorker, ExportWorker, ScanWorker, SearchWorker

log = get_logger("metasearch.gui")

#: How many hits the table shows. The count above it is the real total; drawing
#: fifty thousand rows helps nobody and takes seconds.
RESULT_LIMIT = 500


def _split(text: str) -> tuple:
    return tuple(part.strip() for part in text.split(",") if part.strip())


def _to_int(text: str) -> int:
    try:
        return int(text.strip())
    except ValueError:
        return 0


def _to_float(text: str) -> float:
    try:
        return float(text.strip().replace(",", "."))
    except ValueError:
        return 0.0


class MetaSearchWindow(QMainWindow):
    """Searching across libraries, in four steps."""

    RESULT_COLUMNS = 8

    def __init__(self, language: str = "en", index_path: str = ""):
        super().__init__()
        self.language = language
        self.index_path = index_path
        self.threads: list = []
        self.hits: list = []
        self.total = 0
        #: Folders remembered for this session -- what a saved profile keeps,
        #: and what "scan everything again" scans, as opposed to the one-off
        #: folder the Libraries tab's own button asks for each time.
        self.scan_roots: List[str] = []
        self._build()
        self._retranslate()
        self.resize(1080, 780)
        self.setWindowIcon(self._icon())
        self._refresh_profiles()
        self._refresh_libraries()

    # -- construction ---------------------------------------------------

    def _icon(self) -> QIcon:
        icon = QIcon()
        for size in (16, 24, 32, 64, 128, 256):
            icon.addPixmap(self._tinted(size))
        return icon

    def _tinted(self, size: int) -> QPixmap:
        """The mark in the current text colour, so it reads in either theme."""
        from PySide6.QtCore import QByteArray, QRectF
        from PySide6.QtSvg import QSvgRenderer

        colour = self.palette().windowText().color()
        text = logo_for(size, "metasearch").read_text(encoding="utf-8")
        text = text.replace("currentColor", colour.name(QColor.HexRgb))
        renderer = QSvgRenderer(QByteArray(text.encode("utf-8")))
        image = QImage(size, size, QImage.Format_ARGB32)
        image.fill(Qt.transparent)
        painter = QPainter(image)
        painter.setRenderHint(QPainter.Antialiasing, True)
        renderer.render(painter, QRectF(0, 0, size, size))
        painter.end()
        return QPixmap.fromImage(image)

    def _masthead(self) -> QWidget:
        holder = QWidget()
        row = QHBoxLayout(holder)
        row.setContentsMargins(0, 0, 0, 6)
        self.mark = QLabel()
        self.mark.setPixmap(self._tinted(44))
        row.addWidget(self.mark)
        column = QVBoxLayout()
        title = QLabel("<b>{n}</b>".format(n=METASEARCH_NAME))
        title.setTextFormat(Qt.RichText)
        self.purpose_label = QLabel()
        self.purpose_label.setWordWrap(True)
        column.addWidget(title)
        column.addWidget(self.purpose_label)
        row.addLayout(column, 1)
        return holder

    def _build(self) -> None:
        central = QWidget()
        outer = QVBoxLayout(central)
        outer.addWidget(self._masthead())

        self.tabs = QTabWidget()
        self.tab_pages = [
            ("tab_settings", "tab_settings_hint", self._settings_page()),
            ("tab_libraries", "tab_libraries_hint", self._libraries_page()),
            ("tab_search", "tab_search_hint", self._search_page()),
            ("tab_duplicates", "tab_duplicates_hint", self._duplicates_page()),
            ("tab_export", "tab_export_hint", self._export_page()),
        ]
        for _key, _hint, page in self.tab_pages:
            self.tabs.addTab(page, "")

        self.log_view = QPlainTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setFont(QFont("Menlo", 11))
        self.log_view.setMinimumHeight(60)

        self.splitter = QSplitter(Qt.Vertical)
        self.splitter.addWidget(self.tabs)
        self.splitter.addWidget(self.log_view)
        self.splitter.setStretchFactor(0, 5)
        self.splitter.setStretchFactor(1, 1)
        self.splitter.setSizes([600, 120])
        outer.addWidget(self.splitter, 1)
        outer.addWidget(self._actions())

        self.setCentralWidget(central)
        self.statusBar().showMessage(
            "{s} · {n} {r} - build {d}".format(
                s=SUITE_NAME, n=METASEARCH_NAME, r=REVISION, d=__build_date__
            )
        )
        self._build_menu()

    def _build_menu(self) -> None:
        self.actions_menu = self.menuBar().addMenu("")
        self.language_action = QAction(self)
        self.language_action.triggered.connect(self.toggle_language)
        self.about_action = QAction(self)
        self.about_action.triggered.connect(self.show_about)
        self.actions_menu.addAction(self.language_action)
        self.actions_menu.addAction(self.about_action)

    # -- the five tabs ----------------------------------------------------

    def _settings_page(self) -> QWidget:
        """Load first, before anything else: a named bundle of the rest.

        What a profile remembers: which folders to scan, the search criteria,
        where an export goes and how duplicates are looked for. Nothing here
        touches the index by itself -- it only fills in the other tabs.
        """
        page = QWidget()
        column = QVBoxLayout(page)
        column.setContentsMargins(0, 0, 0, 0)

        self.settings_intro = QLabel()
        self.settings_intro.setWordWrap(True)
        column.addWidget(self.settings_intro)

        picker_row = QHBoxLayout()
        self.profile_label = QLabel()
        picker_row.addWidget(self.profile_label)
        self.profile_combo = QComboBox()
        self.profile_combo.setMinimumWidth(220)
        picker_row.addWidget(self.profile_combo, 1)
        self.profile_load_button = QPushButton()
        self.profile_load_button.clicked.connect(self.load_profile)
        picker_row.addWidget(self.profile_load_button)
        self.profile_save_button = QPushButton()
        self.profile_save_button.clicked.connect(self.save_profile)
        picker_row.addWidget(self.profile_save_button)
        self.profile_delete_button = QPushButton()
        self.profile_delete_button.clicked.connect(self.delete_profile)
        picker_row.addWidget(self.profile_delete_button)
        column.addLayout(picker_row)

        self.roots_group = QGroupBox()
        roots_column = QVBoxLayout(self.roots_group)
        self.roots_list = QListWidget()
        self.roots_list.setSelectionMode(QListWidget.ExtendedSelection)
        roots_column.addWidget(self.roots_list, 1)
        roots_actions = QHBoxLayout()
        self.add_root_button = QPushButton()
        self.add_root_button.clicked.connect(self.add_scan_root)
        roots_actions.addWidget(self.add_root_button)
        self.remove_root_button = QPushButton()
        self.remove_root_button.clicked.connect(self.remove_selected_roots)
        roots_actions.addWidget(self.remove_root_button)
        roots_actions.addStretch(1)
        self.scan_all_roots_button = QPushButton()
        self.scan_all_roots_button.clicked.connect(self.scan_all_roots)
        roots_actions.addWidget(self.scan_all_roots_button)
        roots_column.addLayout(roots_actions)
        column.addWidget(self.roots_group, 1)
        return page

    def _search_page(self) -> QWidget:
        page = QWidget()
        column = QVBoxLayout(page)
        column.setContentsMargins(0, 0, 0, 0)

        self.criteria_group = QGroupBox()
        criteria_row = QHBoxLayout(self.criteria_group)

        left_form = QFormLayout()
        right_form = QFormLayout()

        self.keywords_edit = QLineEdit()
        self.any_keywords_edit = QLineEdit()
        self.text_edit = QLineEdit()
        self.camera_edit = QLineEdit()
        self.lens_edit = QLineEdit()
        self.catalog_edit = QLineEdit()
        self.extension_edit = QLineEdit()
        self.since_edit = QLineEdit()
        self.until_edit = QLineEdit()
        self.rating_combo = QComboBox()
        self.gps_check = QCheckBox()
        self.copies_combo = QComboBox()

        # Live suggestions from the index itself, not a fixed list: what counts
        # as "a camera" is whatever the libraries actually contain.
        self.camera_completer = QCompleter([])
        self.camera_completer.setCaseSensitivity(Qt.CaseInsensitive)
        self.camera_completer.setFilterMode(Qt.MatchContains)
        self.camera_edit.setCompleter(self.camera_completer)
        self.lens_completer = QCompleter([])
        self.lens_completer.setCaseSensitivity(Qt.CaseInsensitive)
        self.lens_completer.setFilterMode(Qt.MatchContains)
        self.lens_edit.setCompleter(self.lens_completer)
        self.catalog_completer = QCompleter([])
        self.catalog_completer.setCaseSensitivity(Qt.CaseInsensitive)
        self.catalog_completer.setFilterMode(Qt.MatchContains)
        self.catalog_edit.setCompleter(self.catalog_completer)

        self.iso_min_edit = QLineEdit()
        self.iso_max_edit = QLineEdit()
        for edit in (self.iso_min_edit, self.iso_max_edit):
            edit.setValidator(QIntValidator(0, 999999, edit))
            edit.setMaximumWidth(70)
            edit.returnPressed.connect(self.do_search)
        self.focal_min_edit = QLineEdit()
        self.focal_max_edit = QLineEdit()
        for edit in (self.focal_min_edit, self.focal_max_edit):
            edit.setValidator(QDoubleValidator(0.0, 9999.0, 1, edit))
            edit.setMaximumWidth(70)
            edit.returnPressed.connect(self.do_search)

        self.keyword_labels = {}
        for key, widget in (
            ("keywords", self.keywords_edit),
            ("any_keywords", self.any_keywords_edit),
            ("text", self.text_edit),
            ("camera", self.camera_edit),
            ("lens", self.lens_edit),
            ("catalog", self.catalog_edit),
            ("extension", self.extension_edit),
        ):
            label = QLabel()
            self.keyword_labels[key] = label
            left_form.addRow(label, widget)
            widget.returnPressed.connect(self.do_search)

        for key, widget in (
            ("since", self.since_edit),
            ("until", self.until_edit),
            ("min_rating", self.rating_combo),
            ("iso", self._range_row(self.iso_min_edit, self.iso_max_edit)),
            ("focal_length", self._range_row(self.focal_min_edit, self.focal_max_edit)),
        ):
            label = QLabel()
            self.keyword_labels[key] = label
            right_form.addRow(label, widget)
            if isinstance(widget, QLineEdit):
                widget.returnPressed.connect(self.do_search)
        right_form.addRow("", self.gps_check)
        copies_label = QLabel()
        self.keyword_labels["copies_mode"] = copies_label
        right_form.addRow(copies_label, self.copies_combo)

        criteria_row.addLayout(left_form, 1)
        criteria_row.addLayout(right_form, 1)
        criteria_row.addWidget(self._keyword_picker(), 1)

        area = QScrollArea()
        area.setWidget(self.criteria_group)
        area.setWidgetResizable(True)
        area.setFrameShape(QScrollArea.NoFrame)
        area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        # Two columns plus the keyword panel instead of one long list: the same
        # criteria in roughly half the height, leaving the result table -- the
        # thing being looked at, not the form asking about it -- the room.
        area.setMaximumHeight(230)
        column.addWidget(area)

        self.hits_label = QLabel()
        self.hits_label.setWordWrap(True)
        column.addWidget(self.hits_label)

        self.result_table = QTableWidget(0, self.RESULT_COLUMNS)
        self.result_table.verticalHeader().setVisible(False)
        self.result_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.result_table.setEditTriggers(QTableWidget.NoEditTriggers)
        header = self.result_table.horizontalHeader()
        for index in range(self.RESULT_COLUMNS):
            header.setSectionResizeMode(index, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(6, QHeaderView.Stretch)
        column.addWidget(self.result_table, 1)
        return page

    @staticmethod
    def _range_row(low: QLineEdit, high: QLineEdit) -> QWidget:
        """A "from – to" pair in one form row, either side optional."""
        holder = QWidget()
        row = QHBoxLayout(holder)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(low)
        row.addWidget(QLabel("–"))
        row.addWidget(high)
        row.addStretch(1)
        return holder

    def _keyword_picker(self) -> QWidget:
        """Every keyword the index actually has, so a search is built from tags

        that are known to exist rather than typed and hoped for.
        """
        self.keyword_picker_group = QGroupBox()
        layout = QVBoxLayout(self.keyword_picker_group)
        self.keyword_filter_edit = QLineEdit()
        self.keyword_filter_edit.textChanged.connect(self._filter_keyword_list)
        layout.addWidget(self.keyword_filter_edit)
        self.keyword_list = QListWidget()
        self.keyword_list.setSelectionMode(QListWidget.NoSelection)
        layout.addWidget(self.keyword_list, 1)
        self.insert_keywords_button = QPushButton()
        self.insert_keywords_button.clicked.connect(self._insert_checked_keywords)
        layout.addWidget(self.insert_keywords_button)
        return self.keyword_picker_group

    def _filter_keyword_list(self, text: str) -> None:
        needle = text.strip().lower()
        for row in range(self.keyword_list.count()):
            item = self.keyword_list.item(row)
            word = str(item.data(Qt.UserRole) or "")
            item.setHidden(bool(needle) and needle not in word.lower())

    def _insert_checked_keywords(self) -> None:
        """Checked tags join 'any of them' -- refining by picking several,

        not by typing them exactly. 'all of them' stays a field to type into,
        for the rarer case of requiring every one of a handful of tags.
        """
        chosen = [
            str(self.keyword_list.item(row).data(Qt.UserRole))
            for row in range(self.keyword_list.count())
            if self.keyword_list.item(row).checkState() == Qt.Checked
        ]
        if not chosen:
            return
        existing = list(_split(self.any_keywords_edit.text()))
        merged = list(dict.fromkeys(existing + chosen))
        self.any_keywords_edit.setText(", ".join(merged))
        for row in range(self.keyword_list.count()):
            self.keyword_list.item(row).setCheckState(Qt.Unchecked)

    def _libraries_page(self) -> QWidget:
        page = QWidget()
        column = QVBoxLayout(page)
        column.setContentsMargins(0, 0, 0, 0)

        row = QHBoxLayout()
        self.scan_button = QPushButton()
        self.scan_button.clicked.connect(self.do_scan)
        self.copies_toggle = QCheckBox()
        self.copies_toggle.stateChanged.connect(self._refresh_libraries)
        row.addWidget(self.scan_button)
        row.addWidget(self.copies_toggle)
        row.addStretch(1)
        self.index_label = QLabel()
        self.index_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        row.addWidget(self.index_label)
        column.addLayout(row)

        self.drives_group = QGroupBox()
        drives = QVBoxLayout(self.drives_group)
        self.drive_table = QTableWidget(0, 4)
        self.drive_table.verticalHeader().setVisible(False)
        self.drive_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.drive_table.setMaximumHeight(160)
        drives.addWidget(self.drive_table)
        column.addWidget(self.drives_group)

        self.libraries_group = QGroupBox()
        libraries = QVBoxLayout(self.libraries_group)
        self.library_table = QTableWidget(0, 5)
        self.library_table.verticalHeader().setVisible(False)
        self.library_table.setEditTriggers(QTableWidget.NoEditTriggers)
        libraries.addWidget(self.library_table)
        column.addWidget(self.libraries_group, 1)
        return page

    def _duplicates_page(self) -> QWidget:
        page = QWidget()
        column = QVBoxLayout(page)
        column.setContentsMargins(0, 0, 0, 0)
        row = QHBoxLayout()
        self.duplicates_button = QPushButton()
        self.duplicates_button.clicked.connect(self.do_duplicates)
        self.across_check = QCheckBox()
        self.near_check = QCheckBox()
        row.addWidget(self.duplicates_button)
        row.addWidget(self.across_check)
        row.addWidget(self.near_check)
        row.addStretch(1)
        column.addLayout(row)

        self.duplicate_summary = QLabel()
        self.duplicate_summary.setWordWrap(True)
        column.addWidget(self.duplicate_summary)

        self.duplicate_view = QPlainTextEdit()
        self.duplicate_view.setReadOnly(True)
        self.duplicate_view.setFont(QFont("Menlo", 11))
        column.addWidget(self.duplicate_view, 1)

        self.similarity_note = QLabel()
        self.similarity_note.setWordWrap(True)
        column.addWidget(self.similarity_note)
        return page

    def _export_page(self) -> QWidget:
        page = QWidget()
        column = QVBoxLayout(page)
        column.setContentsMargins(0, 0, 0, 0)
        self.export_intro = QLabel()
        self.export_intro.setWordWrap(True)
        column.addWidget(self.export_intro)

        row = QHBoxLayout()
        self.export_label = QLabel()
        self.export_edit = QLineEdit()
        self.export_browse = QPushButton()
        self.export_browse.clicked.connect(self.pick_export_folder)
        row.addWidget(self.export_label)
        row.addWidget(self.export_edit, 1)
        row.addWidget(self.export_browse)
        column.addLayout(row)

        self.with_data_check = QCheckBox()
        self.with_data_check.setChecked(True)
        column.addWidget(self.with_data_check)
        self.with_data_hint = QLabel()
        self.with_data_hint.setWordWrap(True)
        self.with_data_hint.setEnabled(False)
        column.addWidget(self.with_data_hint)

        self.export_button = QPushButton()
        self.export_button.clicked.connect(self.do_export)
        column.addWidget(self.export_button, 0, Qt.AlignLeft)

        self.export_view = QPlainTextEdit()
        self.export_view.setReadOnly(True)
        self.export_view.setFont(QFont("Menlo", 11))
        column.addWidget(self.export_view, 1)
        return page

    def _actions(self) -> QWidget:
        holder = QWidget()
        row = QHBoxLayout(holder)
        self.search_button = QPushButton()
        self.search_button.clicked.connect(self.do_search)
        self.clear_button = QPushButton()
        self.clear_button.clicked.connect(self.clear_criteria)
        divider = QFrame()
        divider.setFrameShape(QFrame.NoFrame)
        divider.setFixedWidth(1)
        divider.setMinimumHeight(22)
        divider.setStyleSheet("background: palette(mid);")
        self.progress = QProgressBar()
        self.progress.setValue(0)
        self.status_label = QLabel()
        row.addWidget(self.search_button)
        row.addWidget(self.clear_button)
        row.addSpacing(10)
        row.addWidget(divider)
        row.addSpacing(10)
        row.addWidget(self.progress, 1)
        row.addWidget(self.status_label)
        return holder

    # -- language -------------------------------------------------------

    def _retranslate(self) -> None:
        language = self.language
        self.setWindowTitle("{s} · {t}".format(s=SUITE_NAME, t=tr("window_title", language)))
        self.purpose_label.setText(tr("purpose", language))
        for index, (key, hint, _page) in enumerate(self.tab_pages):
            self.tabs.setTabText(index, tr(key, language).replace("&", "&&"))
            self.tabs.setTabToolTip(index, tr(hint, language))
        self.settings_intro.setText(tr("settings_intro", language))
        self.profile_label.setText(tr("profile_label", language))
        self.profile_load_button.setText(tr("profile_load", language))
        self.profile_save_button.setText(tr("profile_save", language))
        self.profile_delete_button.setText(tr("profile_delete", language))
        self.roots_group.setTitle(tr("roots_group", language))
        self.add_root_button.setText(tr("add_root", language))
        self.remove_root_button.setText(tr("remove_root", language))
        self.scan_all_roots_button.setText(tr("scan_all_roots", language))
        self.criteria_group.setTitle(tr("criteria", language))
        for key, label in self.keyword_labels.items():
            label.setText(tr(key, language))
        self.keywords_edit.setPlaceholderText(tr("keywords_hint", language))
        self.any_keywords_edit.setPlaceholderText(tr("keywords_hint", language))
        self.since_edit.setPlaceholderText("JJJJ-MM-TT" if language == "de" else "YYYY-MM-DD")
        self.until_edit.setPlaceholderText("JJJJ-MM-TT" if language == "de" else "YYYY-MM-DD")
        self.gps_check.setText(tr("with_gps", language))
        self.keyword_picker_group.setTitle(tr("keyword_picker", language))
        self.keyword_filter_edit.setPlaceholderText(tr("keyword_filter_hint", language))
        self.insert_keywords_button.setText(tr("insert_keywords", language))

        current = self.rating_combo.currentIndex()
        self.rating_combo.blockSignals(True)
        self.rating_combo.clear()
        self.rating_combo.addItem(tr("no_stars", language))
        for stars in range(1, 6):
            self.rating_combo.addItem(tr("stars", language).format(n=stars))
        self.rating_combo.setCurrentIndex(max(current, 0))
        self.rating_combo.blockSignals(False)

        current_copies = self.copies_combo.currentIndex()
        self.copies_combo.blockSignals(True)
        self.copies_combo.clear()
        self.copies_combo.addItem(tr("copies_originals", language))
        self.copies_combo.addItem(tr("copies_include", language))
        self.copies_combo.addItem(tr("copies_only", language))
        self.copies_combo.setCurrentIndex(max(current_copies, 0))
        self.copies_combo.blockSignals(False)

        self.scan_button.setText(tr("scan", language))
        self.copies_toggle.setText(tr("show_copies", language))
        self.drives_group.setTitle(tr("drives", language))
        self.libraries_group.setTitle(tr("libraries", language))
        self.drive_table.setHorizontalHeaderLabels(
            [
                tr("col_drive", language),
                tr("col_certain", language),
                tr("col_drive_id", language),
                tr("col_state", language),
            ]
        )
        self.library_table.setHorizontalHeaderLabels(
            [
                tr("col_catalog", language),
                tr("col_photos", language),
                tr("col_drive", language),
                tr("col_read", language),
                tr("col_state", language),
            ]
        )
        self.result_table.setHorizontalHeaderLabels(
            [
                "",
                tr("col_file", language),
                tr("col_catalog", language),
                tr("col_captured", language),
                tr("col_camera", language),
                tr("col_rating", language),
                tr("col_keywords", language),
                tr("col_drive", language),
            ]
        )
        self.duplicates_button.setText(tr("find_duplicates", language))
        self.across_check.setText(tr("across_only", language))
        self.near_check.setText(tr("near_instead", language))
        self.similarity_note.setText(tr("no_similarity", language))
        self.export_intro.setText(tr("export_intro", language))
        self.export_label.setText(tr("export_target", language))
        self.export_browse.setText(tr("browse", language))
        self.export_button.setText(tr("export", language))
        self.with_data_check.setText(tr("with_data", language))
        self.with_data_hint.setText(tr("with_data_hint", language))
        self.search_button.setText(tr("search", language))
        self.clear_button.setText(tr("clear", language))
        self.status_label.setText(tr("ready", language))
        self.actions_menu.setTitle(tr("menu_actions", language))
        self.language_action.setText(tr("language", language))
        self.about_action.setText(tr("about", language))
        self.index_label.setText(
            "{l}: {p}".format(
                l=tr("index_file", language), p=self.index_path or default_index_path()
            )
        )

    def toggle_language(self) -> None:
        self.language = "de" if self.language == "en" else "en"
        self._retranslate()
        self._refresh_libraries()

    def show_about(self) -> None:
        QMessageBox.information(
            self,
            METASEARCH_NAME,
            "{s}\n{n} {r}\nbuild {d}\n\n{p}".format(
                s=SUITE_NAME,
                n=METASEARCH_NAME,
                r=REVISION,
                d=__build_date__,
                p=tr("purpose", self.language),
            ),
        )

    # -- doing things ---------------------------------------------------

    def say(self, message: str) -> None:
        self.log_view.appendPlainText(message)

    def _busy(self, busy: bool, message: str = "") -> None:
        for button in (
            self.search_button,
            self.scan_button,
            self.duplicates_button,
            self.export_button,
            self.scan_all_roots_button,
        ):
            button.setEnabled(not busy)
        self.progress.setRange(0, 0 if busy else 100)
        if not busy:
            self.progress.setValue(0)
        self.status_label.setText(message or tr("ready" if not busy else "working", self.language))

    def current_filter(self) -> Filter:
        return Filter(
            keywords=_split(self.keywords_edit.text()),
            any_keywords=_split(self.any_keywords_edit.text()),
            text=self.text_edit.text().strip(),
            camera=self.camera_edit.text().strip(),
            lens=self.lens_edit.text().strip(),
            catalog=self.catalog_edit.text().strip(),
            extension=self.extension_edit.text().strip(),
            since=self.since_edit.text().strip(),
            until=self.until_edit.text().strip(),
            min_rating=self.rating_combo.currentIndex(),
            min_iso=_to_int(self.iso_min_edit.text()),
            max_iso=_to_int(self.iso_max_edit.text()),
            min_focal_length=_to_float(self.focal_min_edit.text()),
            max_focal_length=_to_float(self.focal_max_edit.text()),
            with_gps=self.gps_check.isChecked(),
            include_copies=self.copies_combo.currentIndex() >= 1,
            only_copies=self.copies_combo.currentIndex() == 2,
        )

    def clear_criteria(self) -> None:
        for widget in (
            self.keywords_edit,
            self.any_keywords_edit,
            self.text_edit,
            self.camera_edit,
            self.lens_edit,
            self.catalog_edit,
            self.extension_edit,
            self.since_edit,
            self.until_edit,
            self.iso_min_edit,
            self.iso_max_edit,
            self.focal_min_edit,
            self.focal_max_edit,
        ):
            widget.clear()
        self.rating_combo.setCurrentIndex(0)
        self.gps_check.setChecked(False)
        self.copies_combo.setCurrentIndex(0)
        self.keyword_filter_edit.clear()
        for row in range(self.keyword_list.count()):
            self.keyword_list.item(row).setCheckState(Qt.Unchecked)
        self.result_table.setRowCount(0)
        self.hits_label.clear()
        self.hits = []
        self.total = 0

    def do_search(self) -> None:
        criteria = self.current_filter()
        if criteria.is_empty:
            QMessageBox.information(self, METASEARCH_NAME, tr("give_a_criterion", self.language))
            return
        self._busy(True, tr("working", self.language))
        worker = SearchWorker(criteria, self.index_path, RESULT_LIMIT)
        worker.finished.connect(self._search_done)
        worker.failed.connect(self._failed)
        self._start(worker)

    def _search_done(self, hits, total: int) -> None:
        self.hits = list(hits)
        self.total = int(total)
        self._busy(False)
        self._fill_results()

    def _fill_results(self) -> None:
        language = self.language
        table = self.result_table
        table.setRowCount(len(self.hits))
        for row, hit in enumerate(self.hits):
            table.setItem(row, 0, QTableWidgetItem("" if hit.reachable else "!"))
            table.setItem(row, 1, QTableWidgetItem(hit.file_name))
            table.setItem(row, 2, QTableWidgetItem(hit.catalog))
            table.setItem(row, 3, QTableWidgetItem(hit.capture_time[:16].replace("T", " ")))
            table.setItem(row, 4, QTableWidgetItem(hit.camera))
            table.setItem(row, 5, QTableWidgetItem("★" * int(hit.rating or 0)))
            table.setItem(row, 6, QTableWidgetItem(hit.keywords))
            table.setItem(row, 7, QTableWidgetItem(hit.volume))
            item = table.item(row, 0)
            if item is not None and not hit.reachable:
                item.setToolTip(tr("not_attached", language))
        if not self.hits:
            self.hits_label.setText(tr("no_hits", language))
            return
        text = tr("hits", language).format(n=self._n(self.total), s=len(self.hits))
        if any(not hit.reachable for hit in self.hits):
            text += "   " + tr("not_attached", language)
        self.hits_label.setText(text)

    def _n(self, number: int) -> str:
        grouped = "{n:,}".format(n=int(number))
        return grouped.replace(",", ".") if self.language == "de" else grouped

    def do_scan(self) -> None:
        directory = QFileDialog.getExistingDirectory(
            self, tr("scan_where", self.language), str(Path.home())
        )
        if not directory:
            return
        self._remember_root(directory)
        self._busy(True, tr("working", self.language))
        worker = ScanWorker([directory], self.index_path)
        worker.progress.connect(self._scan_progress)
        worker.finished.connect(self._scan_done)
        worker.failed.connect(self._failed)
        self._start(worker)

    def _scan_progress(self, number: int, total: int, name: str) -> None:
        self.status_label.setText(tr("scan_running", self.language).format(n=name))
        self.progress.setRange(0, total)
        self.progress.setValue(number)

    def _scan_done(self, outcomes, counts) -> None:
        self._busy(False)
        states: dict = {}
        for outcome in outcomes:
            states[outcome.state] = states.get(outcome.state, 0) + 1
            if outcome.state in ("failed", "locked"):
                self.say(
                    "{s}: {n} — {d}".format(s=outcome.state, n=outcome.path.name, d=outcome.detail)
                )
        self.say(
            tr("scan_done", self.language).format(
                r=states.get("read", 0),
                c=states.get("copy", 0),
                p=self._n(counts["photos"]),
            )
        )
        self._refresh_libraries()

    # -- settings: profiles and remembered library roots -----------------

    def _remember_root(self, directory: str) -> None:
        if directory not in self.scan_roots:
            self.scan_roots.append(directory)
            self._refresh_roots_list()

    def _refresh_roots_list(self) -> None:
        self.roots_list.clear()
        self.roots_list.addItems(self.scan_roots)

    def add_scan_root(self) -> None:
        directory = QFileDialog.getExistingDirectory(
            self, tr("scan_where", self.language), str(Path.home())
        )
        if directory:
            self._remember_root(directory)

    def remove_selected_roots(self) -> None:
        chosen = {item.text() for item in self.roots_list.selectedItems()}
        if not chosen:
            return
        self.scan_roots = [root for root in self.scan_roots if root not in chosen]
        self._refresh_roots_list()

    def scan_all_roots(self) -> None:
        if not self.scan_roots:
            QMessageBox.information(self, METASEARCH_NAME, tr("no_roots_yet", self.language))
            return
        self._busy(True, tr("working", self.language))
        worker = ScanWorker(list(self.scan_roots), self.index_path)
        worker.progress.connect(self._scan_progress)
        worker.finished.connect(self._scan_done)
        worker.failed.connect(self._failed)
        self._start(worker)

    def _refresh_profiles(self) -> None:
        current = self.profile_combo.currentText()
        self.profile_combo.blockSignals(True)
        self.profile_combo.clear()
        self.profile_combo.addItems(list_search_profiles())
        index = self.profile_combo.findText(current)
        self.profile_combo.setCurrentIndex(max(index, 0))
        self.profile_combo.blockSignals(False)

    def _apply_filter(self, criteria: Filter) -> None:
        self.keywords_edit.setText(", ".join(criteria.keywords))
        self.any_keywords_edit.setText(", ".join(criteria.any_keywords))
        self.text_edit.setText(criteria.text)
        self.camera_edit.setText(criteria.camera)
        self.lens_edit.setText(criteria.lens)
        self.catalog_edit.setText(criteria.catalog)
        self.extension_edit.setText(criteria.extension)
        self.since_edit.setText(criteria.since)
        self.until_edit.setText(criteria.until)
        self.rating_combo.setCurrentIndex(criteria.min_rating)
        self.iso_min_edit.setText(str(criteria.min_iso) if criteria.min_iso else "")
        self.iso_max_edit.setText(str(criteria.max_iso) if criteria.max_iso else "")
        self.focal_min_edit.setText(
            str(criteria.min_focal_length) if criteria.min_focal_length else ""
        )
        self.focal_max_edit.setText(
            str(criteria.max_focal_length) if criteria.max_focal_length else ""
        )
        self.gps_check.setChecked(criteria.with_gps)
        copies_index = 2 if criteria.only_copies else int(criteria.include_copies)
        self.copies_combo.setCurrentIndex(copies_index)

    def load_profile(self) -> None:
        name = self.profile_combo.currentText().strip()
        if not name:
            QMessageBox.information(self, METASEARCH_NAME, tr("no_profile_selected", self.language))
            return
        try:
            profile = load_search_profile(name)
        except ProfileError as exc:
            self.say(str(exc))
            return
        self.scan_roots = list(profile.scan_roots)
        self._refresh_roots_list()
        self._apply_filter(profile.filter)
        self.export_edit.setText(profile.export_target)
        self.with_data_check.setChecked(profile.export_with_data)
        self.across_check.setChecked(profile.duplicates_across_only)
        self.near_check.setChecked(profile.duplicates_near)
        self.copies_toggle.setChecked(profile.show_copies)
        self.say(tr("profile_loaded", self.language).format(n=name))

    def save_profile(self) -> None:
        name, ok = QInputDialog.getText(
            self,
            METASEARCH_NAME,
            tr("profile_name_prompt", self.language),
            text=self.profile_combo.currentText(),
        )
        name = name.strip()
        if not ok or not name:
            return
        profile = SearchProfile(
            name=name,
            scan_roots=list(self.scan_roots),
            filter=self.current_filter(),
            export_target=self.export_edit.text().strip(),
            export_with_data=self.with_data_check.isChecked(),
            duplicates_across_only=self.across_check.isChecked(),
            duplicates_near=self.near_check.isChecked(),
            show_copies=self.copies_toggle.isChecked(),
        )
        try:
            save_search_profile(profile)
        except ProfileError as exc:
            self.say(str(exc))
            return
        self._refresh_profiles()
        self.profile_combo.setCurrentText(name)
        self.say(tr("profile_saved", self.language).format(n=name))

    def delete_profile(self) -> None:
        name = self.profile_combo.currentText().strip()
        if not name:
            QMessageBox.information(self, METASEARCH_NAME, tr("no_profile_selected", self.language))
            return
        answer = QMessageBox.question(
            self, METASEARCH_NAME, tr("profile_delete_confirm", self.language).format(n=name)
        )
        if answer != QMessageBox.Yes:
            return
        delete_search_profile(name)
        self._refresh_profiles()
        self.say(tr("profile_deleted", self.language).format(n=name))

    def _refresh_libraries(self) -> None:
        try:
            with Index.open(self.index_path or None, create=False) as index:
                volumes = index.db.execute(
                    "select label, kind, identity, mount from volumes order by label"
                ).fetchall()
                catalogs = index.catalogs(include_superseded=self.copies_toggle.isChecked())
                self._refresh_completions(index)
        except (IndexError_, Exception) as exc:  # noqa: BLE001 - shown in the window
            log.info("No index to show yet: %s", exc)
            self.drive_table.setRowCount(0)
            self.library_table.setRowCount(0)
            self.keyword_list.clear()
            self.camera_completer.model().setStringList([])
            self.lens_completer.model().setStringList([])
            self.catalog_completer.model().setStringList([])
            self.say(tr("index_empty", self.language))
            return

        language = self.language
        self.drive_table.setRowCount(len(volumes))
        for row, volume in enumerate(volumes):
            mount = volume[3] or ""
            attached = bool(mount) and os.path.ismount(mount)
            for column, value in enumerate(
                [
                    volume[0] or "",
                    tr("certain" if volume[1] == "uuid" else "guessed", language),
                    volume[2] or "",
                    tr("attached" if attached else "detached", language),
                ]
            ):
                self.drive_table.setItem(row, column, QTableWidgetItem(value))
        self.drive_table.resizeColumnsToContents()

        self.library_table.setRowCount(len(catalogs))
        for row, catalog in enumerate(catalogs):
            for column, value in enumerate(
                [
                    catalog.name,
                    self._n(catalog.images),
                    catalog.volume_label,
                    catalog.last_read[:16].replace("T", "  "),
                    tr(
                        "state_copy" if catalog.superseded_by is not None else "state_current",
                        language,
                    ),
                ]
            ):
                self.library_table.setItem(row, column, QTableWidgetItem(str(value)))
        self.library_table.resizeColumnsToContents()

    def _refresh_completions(self, index: Index) -> None:
        """What the criteria fields can suggest, read fresh from the index.

        Called from inside :meth:`_refresh_libraries`'s own connection rather
        than opening a second one -- these are cheap, indexed aggregate
        queries, the same kind that method already runs synchronously.
        """
        current = self.keyword_filter_edit.text() if hasattr(self, "keyword_filter_edit") else ""
        self.keyword_list.clear()
        for word, n in list_keywords(index):
            item = QListWidgetItem("{w} ({n})".format(w=word, n=self._n(n)))
            item.setData(Qt.UserRole, word)
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Unchecked)
            self.keyword_list.addItem(item)
        self._filter_keyword_list(current)
        self.camera_completer.model().setStringList([name for name, _n in cameras(index)])
        self.lens_completer.model().setStringList([name for name, _n in lenses(index)])
        self.catalog_completer.model().setStringList(
            [c.name for c in index.catalogs(include_superseded=True)]
        )

    def do_duplicates(self) -> None:
        self._busy(True, tr("working", self.language))
        worker = DuplicateWorker(
            self.index_path, self.across_check.isChecked(), self.near_check.isChecked(), 60
        )
        worker.finished.connect(self._duplicates_done)
        worker.failed.connect(self._failed)
        self._start(worker)

    def _duplicates_done(self, groups, totals) -> None:
        self._busy(False)
        self.duplicate_summary.setText(
            tr("dup_summary", self.language).format(
                g=self._n(totals["groups"]),
                s=self._n(totals["surplus"]),
                a=self._n(totals["across_catalogs"]),
            )
            + "   "
            + tr("dup_note", self.language)
        )
        lines = []
        for group in groups:
            lines.append("{f}  ({n}x)".format(f=group.members[0].file_name, n=len(group.members)))
            for member in group.members:
                lines.append("      {c:<24} {f}".format(c=member.catalog[:24], f=member.folder))
        self.duplicate_view.setPlainText("\n".join(lines))

    def pick_export_folder(self) -> None:
        directory = QFileDialog.getExistingDirectory(
            self, tr("export_target", self.language), str(Path.home())
        )
        if directory:
            self.export_edit.setText(directory)

    def do_export(self) -> None:
        if not self.hits:
            QMessageBox.information(self, METASEARCH_NAME, tr("export_nothing", self.language))
            return
        target = self.export_edit.text().strip()
        if not target:
            self.pick_export_folder()
            target = self.export_edit.text().strip()
            if not target:
                return
        path = Path(target).expanduser()
        if path.exists() and any(path.iterdir()):
            QMessageBox.warning(
                self,
                METASEARCH_NAME,
                tr("export_not_empty", self.language).format(p=path),
            )
            return
        libraries = {hit.catalog for hit in self.hits}
        answer = QMessageBox.question(
            self,
            METASEARCH_NAME,
            tr("export_confirm", self.language).format(
                n=self._n(self.total), c=len(libraries), p=path
            ),
            QMessageBox.Yes | QMessageBox.Cancel,
            QMessageBox.Cancel,
        )
        if answer != QMessageBox.Yes:
            return
        # The table shows at most RESULT_LIMIT rows; the export takes the whole
        # result, which is what the confirmation counted.
        self._busy(True, tr("working", self.language))
        worker = ExportWorker(
            self._all_matching_ids(),
            str(path),
            self.index_path,
            with_data=self.with_data_check.isChecked(),
        )
        worker.progress.connect(self.export_view.appendPlainText)
        worker.finished.connect(self._export_done)
        worker.failed.connect(self._failed)
        self._start(worker)

    def _all_matching_ids(self) -> List[int]:
        from ..query import search

        with Index.open(self.index_path or None, create=False) as index:
            return [hit.photo_id for hit in search(index, self.current_filter())]

    def _export_done(self, results) -> None:
        self._busy(False)
        for result in results:
            if not str(result.target):
                continue
            for was, now in result.relinked:
                self.export_view.appendPlainText("{w}  ->  {n}".format(w=was, n=now))
            self.export_view.appendPlainText(
                "{n}: {k} / {t}".format(
                    n=result.target.name, k=result.kept, t=result.kept + result.removed
                )
            )
        self.export_view.appendPlainText(tr("export_done", self.language))
        self.say(tr("export_done", self.language))

    def _failed(self, message: str) -> None:
        self._busy(False)
        self.say(message)
        QMessageBox.warning(self, METASEARCH_NAME, message)

    def _start(self, worker) -> None:
        from ...gui.workers import run_in_thread

        run_in_thread(worker, self.threads)

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt naming
        from ...gui.workers import wait_for_threads

        wait_for_threads(self.threads)
        super().closeEvent(event)


def run(argv: Optional[list] = None) -> int:
    """Open the window on its own."""
    setup_logging(tag="lrms-gui")
    application = QApplication.instance() or QApplication(list(argv or sys.argv))
    language = "de" if "--lang=de" in (argv or sys.argv) else "en"
    window = MetaSearchWindow(language=language)
    # Set on the application, not only the window: that is what the macOS Dock
    # and the Windows task bar read.
    application.setWindowIcon(window.windowIcon())
    window.show()
    if QGuiApplication.instance() is application:
        return application.exec()
    return 0  # pragma: no cover - already inside another event loop
