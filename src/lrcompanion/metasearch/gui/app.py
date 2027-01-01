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
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from ...gui import theme
from ...gui.menus import Reveal
from ...gui.theme import ColourMenu, mark_ink
from ...logging_setup import get_logger, setup_logging
from ...preferences import language as preferred_language
from ...preferences import set_language as remember_language
from ...resources import logo_for
from ...version import METASEARCH_NAME, REVISION, SUITE_NAME, __build_date__
from .. import default_index_path, location, standard_index_path
from ..edits import EDIT_ASPECTS, MASK_KINDS
from ..facets import values as facet_values
from ..merge import merged_file_name
from ..query import Filter, cameras, lenses
from ..scan import known_catalogs
from ..store import DETAIL, Index, IndexError_
from ..subset import DEFAULT_SUFFIX
from .facets import pick as pick_values
from .i18n import TEXT, tr
from .profiles import PROFILE_SUFFIX, ProfileError, SearchProfile
from .profiles import delete_profile as delete_search_profile
from .profiles import export_profile as export_search_profile
from .profiles import import_profile as import_search_profile
from .profiles import list_profiles as list_search_profiles
from .profiles import load_profile as load_search_profile
from .profiles import save_profile as save_search_profile
from .workers import (
    DiscardWorker,
    DriveWorker,
    DuplicateWorker,
    ExportWorker,
    LocationWorker,
    MergeWorker,
    RefreshWorker,
    ScanWorker,
    SearchWorker,
)

log = get_logger("metasearch.gui")


def _note(key: str, language: str) -> str:
    """A finding in words, or nothing where this window has no words for it.

    Asked of the table of strings rather than of a list kept beside it. The
    list was kept beside it, a finding was added, and the column simply left
    it out -- the same way the launcher's chain of keys left a whole tool out.
    """
    return tr("note_{k}".format(k=key), language) if "note_{k}".format(k=key) in TEXT else ""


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
        #: Settled once, here: the table of hits carries photo ids, and those
        #: mean something only in the index they came from. Another window
        #: choosing another place must not change what this one is asking.
        self.index_path = index_path or str(default_index_path())
        #: Named on the command line, for this start only.
        self.index_named = bool(index_path)
        self.threads: list = []
        self.hits: list = []
        self.total = 0
        #: Folders remembered for this session -- what a saved profile keeps,
        #: and what "scan everything again" scans, as opposed to the one-off
        #: folder the Libraries tab's own button asks for each time.
        self.scan_roots: List[str] = []
        #: Folders inside those roots that a scan walks past.
        self.scan_excludes: List[str] = []
        self._build()
        self._retranslate()
        # Tall enough for every criterion and a result table worth the name;
        # 780 left the table ninety pixels once the Masks / Edits row came in.
        self.resize(1080, 860)
        self.setWindowIcon(self._icon())
        self._refresh_profiles()
        self._refresh_libraries()
        # A drive that came back somewhere else is found again without anybody
        # pressing anything; a drive nobody has read in yet is only mentioned.
        self.do_check_drives(offer=False)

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

        colour = mark_ink(self)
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

    def changeEvent(self, event) -> None:  # noqa: N802 - Qt naming
        """Re-tint the mark when the colours change under it.

        Qt sends this to every widget when the application palette changes --
        which happens both when a colour scheme is chosen and when the system
        switches between light and dark -- so the one handler covers both.
        """
        from PySide6.QtCore import QEvent

        super().changeEvent(event)
        if event.type() in (QEvent.PaletteChange, QEvent.ApplicationPaletteChange):
            self._recolour()

    def _recolour(self) -> None:
        """Put right the two things a palette cannot reach by itself."""
        if hasattr(self, "mark"):
            self.mark.setPixmap(self._tinted(44))
        self.setWindowIcon(self._icon())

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
        name_row = QHBoxLayout()
        name_row.setContentsMargins(0, 0, 0, 0)
        name_row.setSpacing(8)
        name_row.addWidget(title)
        self.revision_label = QLabel(REVISION)
        self.revision_label.setEnabled(False)
        self.revision_label.setToolTip(
            "{s} {r} - build {d}".format(s=SUITE_NAME, r=REVISION, d=__build_date__)
        )
        name_row.addWidget(self.revision_label)
        name_row.addStretch(1)
        column.addLayout(name_row)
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
            # Third, not last: what state the libraries are in is worth knowing
            # *before* searching them and long before exporting, because a
            # library that is behind cannot be merged with one that is not.
            ("tab_checkversion", "tab_checkversion_hint", self._checkversion_page()),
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
        # How to get AI masks back in Lightroom, reachable any time -- not
        # only in the moment after a merge, when somebody may have closed the
        # window before reading it.
        self.recompute_action = QAction(self)
        self.recompute_action.triggered.connect(lambda: self.show_recompute_guide())
        self.actions_menu.addAction(self.language_action)
        self.colour_menu = ColourMenu(self, self.language, self._recolour)
        self.actions_menu.addMenu(self.colour_menu)
        self.actions_menu.addAction(self.recompute_action)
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
        self.profile_combo.currentIndexChanged.connect(self._profile_selection_changed)
        picker_row.addWidget(self.profile_combo, 1)
        # Making one is its own action. A name asked for by "Save" leaves the
        # reader to work out that typing an unused name is how a profile comes
        # into being -- which is how somebody ends up not knowing how to start
        # a second one at all. The folder window learnt this in r19.1.0; this
        # one had not.
        self.profile_new_button = QPushButton()
        self.profile_new_button.clicked.connect(self.new_profile)
        picker_row.addWidget(self.profile_new_button)
        self.profile_load_button = QPushButton()
        self.profile_load_button.clicked.connect(self.load_profile)
        picker_row.addWidget(self.profile_load_button)
        self.profile_save_button = QPushButton()
        self.profile_save_button.clicked.connect(self.save_profile)
        picker_row.addWidget(self.profile_save_button)
        self.profile_delete_button = QPushButton()
        self.profile_delete_button.clicked.connect(self.delete_profile)
        picker_row.addWidget(self.profile_delete_button)
        # Handing a profile on: a profile is a file, but not in a folder
        # anybody should have to go and find (O-19).
        self.profile_export_button = QPushButton()
        self.profile_export_button.clicked.connect(self.export_profile)
        picker_row.addWidget(self.profile_export_button)
        self.profile_import_button = QPushButton()
        self.profile_import_button.clicked.connect(self.import_profile)
        picker_row.addWidget(self.profile_import_button)
        column.addLayout(picker_row)

        self.roots_group = QGroupBox()
        roots_column = QVBoxLayout(self.roots_group)
        self.roots_list = QListWidget()
        self.roots_list.setSelectionMode(QListWidget.ExtendedSelection)
        Reveal(self.roots_list, self._root_at, self.language, self)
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

        # Folders inside those roots that a scan walks past. An export folder
        # says so itself and needs no entry here; this is for the ones nobody
        # can be expected to explain to a machine.
        self.excludes_group = QGroupBox()
        excludes_column = QVBoxLayout(self.excludes_group)
        self.excludes_hint = QLabel()
        self.excludes_hint.setWordWrap(True)
        excludes_column.addWidget(self.excludes_hint)
        self.excludes_list = QListWidget()
        self.excludes_list.setSelectionMode(QListWidget.ExtendedSelection)
        excludes_column.addWidget(self.excludes_list, 1)
        excludes_actions = QHBoxLayout()
        self.add_exclude_button = QPushButton()
        self.add_exclude_button.clicked.connect(self.add_scan_exclude)
        excludes_actions.addWidget(self.add_exclude_button)
        self.add_exclude_pattern_button = QPushButton()
        self.add_exclude_pattern_button.clicked.connect(self.add_scan_exclude_pattern)
        excludes_actions.addWidget(self.add_exclude_pattern_button)
        self.remove_exclude_button = QPushButton()
        self.remove_exclude_button.clicked.connect(self.remove_selected_excludes)
        excludes_actions.addWidget(self.remove_exclude_button)
        excludes_actions.addStretch(1)
        excludes_column.addLayout(excludes_actions)
        column.addWidget(self.excludes_group)
        return page

    #: The fields whose typed text is a "contains", because somebody typing a
    #: camera or a library name cannot know how it was spelled. Every other
    #: field's text is read as exact values, comma separated -- there is
    #: nothing to guess about a year or a file extension.
    CONTAINS = ("camera", "lens", "catalog")

    #: Which string names each field in the window. The facet's own name is an
    #: identifier, not a heading.
    FIELD_LABELS = {
        "keyword": "any_keywords",
        "camera": "camera",
        "lens": "lens",
        "extension": "extension",
        "format": "format",
        "folder_part": "folder_part",
        "name_part": "name_part",
        "catalog": "catalog",
        "volume": "volume",
        "year": "year",
        "month": "month",
        "rating": "ratings",
        "color": "color",
        "keyword_path": "keyword_path",
        "pick": "pick",
        "edited": "edited",
        "mask": "mask_kinds",
        "edit": "edit_aspects",
        "iso": "iso",
        "focal_length": "focal_length",
        "aperture": "aperture",
    }

    def _fit_criteria(self) -> None:
        """Make the criteria area exactly as tall as the form in it.

        Asked again once the window is shown: before that the style and the
        fonts are not settled, and the form measured 358 pixels where it
        needed 373 -- fifteen pixels of scroll bar, and the last row cut.
        """
        needed = self.criteria_group.sizeHint().height() + 2
        self.criteria_area.setMinimumHeight(min(needed, 560))
        self.criteria_area.setMaximumHeight(needed)

    def showEvent(self, event) -> None:  # noqa: N802 - Qt naming
        super().showEvent(event)
        self._fit_criteria()

    def _search_page(self) -> QWidget:
        page = QWidget()
        column = QVBoxLayout(page)
        column.setContentsMargins(0, 0, 0, 0)

        # What a "…" button put into a box, per field. Typing into a box by
        # hand clears its entry here, and that is what lets one box mean two
        # things without ambiguity: values picked from a list match exactly,
        # because they came from the index itself; text typed by a person is a
        # "contains", because a person cannot know the spelling.
        self.picked: dict = {}
        #: The "…" button of each field, so the language switch can reach them.
        self.pick_buttons: dict = {}
        #: The ranged fields, which have no box to type into -- see ``_band_row``.
        self.bands: dict = {"iso": (), "focal_length": (), "aperture": ()}

        self.criteria_group = QGroupBox()
        criteria_row = QHBoxLayout(self.criteria_group)

        left_form = QFormLayout()
        right_form = QFormLayout()

        self.keywords_edit = QLineEdit()
        self.any_keywords_edit = QLineEdit()
        self.text_edit = QLineEdit()
        self.camera_edit = QLineEdit()
        self.lens_edit = QLineEdit()
        self.extension_edit = QLineEdit()
        self.format_edit = QLineEdit()
        self.folder_part_edit = QLineEdit()
        self.name_part_edit = QLineEdit()
        self.catalog_edit = QLineEdit()
        self.volume_edit = QLineEdit()
        self.since_edit = QLineEdit()
        self.until_edit = QLineEdit()
        self.year_edit = QLineEdit()
        self.month_edit = QLineEdit()
        self.ratings_edit = QLineEdit()
        self.color_edit = QLineEdit()
        self.keyword_path_edit = QLineEdit()
        self.pick_edit = QLineEdit()
        self.edited_edit = QLineEdit()
        # Which masks, which other edits (r41.0.0). Chosen from the list only:
        # "Himmel" typed by hand would mean nothing to a search that keeps
        # ``ai_sky``, so the box shows the choice and does not take text.
        self.mask_edit = QLineEdit()
        self.mask_edit.setReadOnly(True)
        self.edit_aspect_edit = QLineEdit()
        self.edit_aspect_edit.setReadOnly(True)
        self.rating_combo = QComboBox()
        self.gps_check = QCheckBox()
        self.copies_combo = QComboBox()

        # Live suggestions from the index itself, not a fixed list: what counts
        # as "a camera" is whatever the libraries actually contain. Kept beside
        # the value lists rather than replaced by them, because these three are
        # the fields where a part of the name is a reasonable thing to type.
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
        self.focal_min_edit = QLineEdit()
        self.focal_max_edit = QLineEdit()
        for edit in (self.focal_min_edit, self.focal_max_edit):
            edit.setValidator(QDoubleValidator(0.0, 9999.0, 1, edit))
            edit.setMaximumWidth(70)

        self.keyword_labels = {}
        for key, widget in (
            ("keywords", self.keywords_edit),
            ("any_keywords", self._pickable("keyword", self.any_keywords_edit)),
            ("keyword_path", self._pickable("keyword_path", self.keyword_path_edit)),
            ("text", self.text_edit),
            ("folder_part", self._pickable("folder_part", self.folder_part_edit)),
            ("name_part", self._pickable("name_part", self.name_part_edit)),
            ("camera", self._pickable("camera", self.camera_edit)),
            ("lens", self._pickable("lens", self.lens_edit)),
            (
                "extension_format",
                self._pair("extension", self.extension_edit, "format", self.format_edit),
            ),
            ("pick_edited", self._pair("pick", self.pick_edit, "edited", self.edited_edit)),
            (
                "masks_edits",
                self._pair("mask", self.mask_edit, "edit", self.edit_aspect_edit),
            ),
        ):
            label = QLabel()
            self.keyword_labels[key] = label
            left_form.addRow(label, widget)

        for key, widget in (
            (
                "catalog_volume",
                self._pair("catalog", self.catalog_edit, "volume", self.volume_edit),
            ),
            ("since", self.since_edit),
            ("until", self.until_edit),
            ("year_month", self._pair("year", self.year_edit, "month", self.month_edit)),
            ("min_rating", self.rating_combo),
            ("rating_color", self._pair("rating", self.ratings_edit, "color", self.color_edit)),
            ("iso", self._range_row(self.iso_min_edit, self.iso_max_edit)),
            ("focal_length", self._range_row(self.focal_min_edit, self.focal_max_edit)),
            ("bands", self._band_row()),
        ):
            label = QLabel()
            self.keyword_labels[key] = label
            right_form.addRow(label, widget)
        right_form.addRow("", self.gps_check)
        copies_label = QLabel()
        self.keyword_labels["copies_mode"] = copies_label
        right_form.addRow(copies_label, self.copies_combo)

        # One place, so that no box is connected twice and none is forgotten.
        for edit in self._criteria_edits():
            edit.returnPressed.connect(self.do_search)

        criteria_row.addLayout(left_form, 1)
        criteria_row.addLayout(right_form, 1)

        area = QScrollArea()
        area.setWidget(self.criteria_group)
        area.setWidgetResizable(True)
        area.setFrameShape(QScrollArea.NoFrame)
        area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        # Two columns instead of one long list: the same criteria in roughly
        # half the height, leaving the result table -- the thing being looked
        # at, not the form asking about it -- the room.
        #
        # As tall as the form itself, asked of the form. It was a number --
        # 230, then 330 in r28.0.0 -- and every number went stale the moment a
        # row was added: in r41.0.0 the new Masks / Edits row, the one Andreas
        # had asked for, sat below the visible edge, and so did the copies box
        # beside it. A criterion nobody scrolls to is a criterion nobody knows
        # about.
        self.criteria_area = area
        self._fit_criteria()
        column.addWidget(area)

        self.hits_label = QLabel()
        self.hits_label.setWordWrap(True)
        column.addWidget(self.hits_label)

        self.result_table = QTableWidget(0, self.RESULT_COLUMNS)
        self.result_table.verticalHeader().setVisible(False)
        self.result_table.setSelectionBehavior(QTableWidget.SelectRows)
        Reveal(self.result_table, self._hit_at, self.language, self)
        self.result_table.setEditTriggers(QTableWidget.NoEditTriggers)
        header = self.result_table.horizontalHeader()
        for index in range(self.RESULT_COLUMNS):
            header.setSectionResizeMode(index, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(6, QHeaderView.Stretch)
        column.addWidget(self.result_table, 1)
        return page

    def _criteria_edits(self) -> tuple:
        """Every box on the search tab, for clearing them and for Enter."""
        return (
            self.keywords_edit,
            self.any_keywords_edit,
            self.text_edit,
            self.folder_part_edit,
            self.name_part_edit,
            self.camera_edit,
            self.lens_edit,
            self.extension_edit,
            self.format_edit,
            self.catalog_edit,
            self.volume_edit,
            self.since_edit,
            self.until_edit,
            self.year_edit,
            self.month_edit,
            self.ratings_edit,
            self.color_edit,
            self.keyword_path_edit,
            self.pick_edit,
            self.edited_edit,
            self.mask_edit,
            self.edit_aspect_edit,
            self.iso_min_edit,
            self.iso_max_edit,
            self.focal_min_edit,
            self.focal_max_edit,
        )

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

    def _pickable(self, field: str, edit: QLineEdit) -> QWidget:
        """A box with the button that fills it from the index's own values."""
        holder = QWidget()
        row = QHBoxLayout(holder)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(4)
        row.addWidget(edit, 1)
        button = QPushButton("…")
        button.setMaximumWidth(30)
        button.clicked.connect(lambda _checked=False, f=field, e=edit: self._pick(f, e))
        self.pick_buttons[field] = button
        row.addWidget(button)
        # Typed into by hand, so whatever a list put there is no longer what
        # this box means. Only ``textEdited`` says "a person did this";
        # ``textChanged`` also fires when the window fills the box itself.
        edit.textEdited.connect(lambda _text, f=field: self.picked.pop(f, None))
        return holder

    def _pair(self, first: str, first_edit: QLineEdit, second: str, second_edit: QLineEdit):
        """Two small fields sharing one form row, each with its own list."""
        holder = QWidget()
        row = QHBoxLayout(holder)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)
        row.addWidget(self._pickable(first, first_edit), 1)
        row.addWidget(self._pickable(second, second_edit), 1)
        return holder

    def _band_row(self) -> QWidget:
        """The three measured fields, which are picked in steps, not typed.

        ISO, focal length and aperture have no sensible list of single values
        -- a library holds hundreds of focal lengths and nobody searches for
        exactly 47 mm. They are offered as the steps a photographer thinks in,
        each with how many photographs fall inside it.
        """
        holder = QWidget()
        row = QHBoxLayout(holder)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(6)
        self.band_buttons = {}
        for field in ("iso", "focal_length", "aperture"):
            button = QPushButton()
            button.clicked.connect(lambda _checked=False, f=field: self._pick_band(f))
            self.band_buttons[field] = button
            row.addWidget(button)
        row.addStretch(1)
        return holder

    # -- choosing from what the index holds ------------------------------

    def _selected(self, field: str, edit: QLineEdit) -> tuple:
        """What is currently chosen in *field*: picked from a list, or typed.

        Text typed into one of the ``CONTAINS`` fields is *not* a selection --
        it is a fragment to match, and offering it back as a ticked value would
        claim the index holds a camera called "nikon".
        """
        if self.picked.get(field):
            return tuple(self.picked[field])
        return () if field in self.CONTAINS else _split(edit.text())

    def _offer(self, field: str):
        """The values *field* holds under everything else currently set.

        Opened and closed around the one question: the index is a file, other
        windows read it too, and holding it open across a modal dialog is the
        way to be the reason somebody else's scan fails.
        """
        criteria = self.current_filter()._replace(limit=0)
        with Index.open(self.index_path or None, create=False) as index:
            return facet_values(index, field, criteria)

    #: The two fields whose values are words with a meaning rather than names:
    #: they come out of the index in English and are shown translated, while
    #: the filter keeps the word itself.
    SPOKEN = {
        "picked": "flag_picked",
        "unflagged": "flag_unflagged",
        "rejected": "flag_rejected",
        "edited": "state_edited",
        "untouched": "state_untouched",
        **{kind: "mask_" + kind for kind in MASK_KINDS},
        **{aspect: "aspect_" + aspect for aspect in EDIT_ASPECTS},
    }

    def _spoken(self, value: str) -> str:
        """One stored value as the reader says it: "Himmel", not ``ai_sky``."""
        key = self.SPOKEN.get(str(value))
        return tr(key, self.language) if key else str(value)

    def _readable(self, values):
        """The offered values with their labels in the reader's language."""
        return [
            value._replace(label=tr(self.SPOKEN[value.value], self.language))
            if value.value in self.SPOKEN
            else value
            for value in values
        ]

    def _warn_if_partly_read(self, field: str) -> None:
        """Say so where a list cannot see every library.

        A library read before r29.0.0 knows no flag and no edit state. Its
        photographs are simply absent from these two lists, and an absence
        that explains itself is worth the extra line.
        """
        if field not in ("pick", "edited", "keyword_path", "mask", "edit"):
            return
        try:
            with Index.open(self.index_path or None, create=False) as index:
                stale = index.read_before(DETAIL)
        except Exception as exc:  # noqa: BLE001 - nothing to warn about yet
            log.debug("Cannot tell how much was read: %s", exc)
            return
        if stale:
            self.say(tr("read_before", self.language).format(n=len(stale)))

    def _pick(self, field: str, edit: QLineEdit) -> None:
        try:
            offered = self._offer(field)
        except Exception as exc:  # noqa: BLE001 - shown in the window
            log.info("No values to offer for %s: %s", field, exc)
            self.say(tr("no_index_yet", self.language))
            return
        self._warn_if_partly_read(field)
        chosen = pick_values(
            self,
            field,
            tr(self.FIELD_LABELS[field], self.language),
            self._readable(offered),
            self._selected(field, edit),
            self.language,
            hierarchical=field == "keyword_path",
        )
        if chosen is None:
            return
        self.picked[field] = tuple(chosen)
        edit.setText(", ".join(self._spoken(value) for value in chosen))
        edit.setToolTip(edit.text())

    def _pick_band(self, field: str) -> None:
        try:
            offered = self._offer(field)
        except Exception as exc:  # noqa: BLE001 - shown in the window
            log.info("No ranges to offer for %s: %s", field, exc)
            self.say(tr("no_index_yet", self.language))
            return
        chosen = pick_values(
            self,
            field,
            tr(self.FIELD_LABELS[field], self.language),
            offered,
            self.bands.get(field, ()),
            self.language,
        )
        if chosen is None:
            return
        self.bands[field] = tuple(chosen)
        self._retranslate_bands()

    def _retranslate_bands(self) -> None:
        """Each range button says its field, and how many steps are ticked."""
        for field, button in self.band_buttons.items():
            name = tr(self.FIELD_LABELS[field], self.language)
            number = len(self.bands.get(field, ()))
            button.setText(
                "{n} ({c})".format(n=name, c=number) if number else "{n} …".format(n=name)
            )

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
        column.addLayout(row)

        # Seen since r39.0.0, changed since r46.0.0 (O-42). On a row of its
        # own, and free to be cut off: a path is as long as somebody's folders
        # are deep, and must not decide how wide the window has to be.
        row = QHBoxLayout()
        self.index_label = QLabel()
        self.index_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.index_label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        row.addWidget(self.index_label, 1)
        self.index_place_button = QPushButton()
        self.index_place_button.clicked.connect(self.change_index_place)
        row.addWidget(self.index_place_button)
        self.index_standard_button = QPushButton()
        self.index_standard_button.clicked.connect(self.index_to_standard_place)
        row.addWidget(self.index_standard_button)
        column.addLayout(row)

        # Keeping the index current, which needs no folder to be chosen: the
        # index already records where every library was. The two that throw
        # something away sit apart from the two that do not, and both ask
        # first.
        upkeep = QHBoxLayout()
        self.refresh_all_button = QPushButton()
        self.refresh_all_button.clicked.connect(lambda: self.do_refresh(False))
        self.refresh_stale_button = QPushButton()
        self.refresh_stale_button.clicked.connect(lambda: self.do_refresh(True))
        upkeep.addWidget(self.refresh_all_button)
        upkeep.addWidget(self.refresh_stale_button)
        upkeep.addSpacing(16)
        divider = QFrame()
        divider.setFrameShape(QFrame.VLine)
        divider.setFrameShadow(QFrame.Sunken)
        upkeep.addWidget(divider)
        upkeep.addSpacing(16)
        self.rebuild_button = QPushButton()
        self.rebuild_button.clicked.connect(self.do_rebuild)
        self.discard_button = QPushButton()
        self.discard_button.clicked.connect(self.do_discard)
        upkeep.addWidget(self.rebuild_button)
        upkeep.addWidget(self.discard_button)
        upkeep.addStretch(1)
        column.addLayout(upkeep)

        self.drives_group = QGroupBox()
        drives = QVBoxLayout(self.drives_group)
        self.drive_table = QTableWidget(0, 4)
        self.drive_table.verticalHeader().setVisible(False)
        self.drive_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.drive_table.setMaximumHeight(160)
        drives.addWidget(self.drive_table)
        drive_actions = QHBoxLayout()
        self.check_drives_button = QPushButton()
        self.check_drives_button.clicked.connect(self.do_check_drives)
        drive_actions.addWidget(self.check_drives_button)
        self.drives_note = QLabel()
        self.drives_note.setWordWrap(True)
        drive_actions.addWidget(self.drives_note, 1)
        drives.addLayout(drive_actions)
        column.addWidget(self.drives_group)

        self.libraries_group = QGroupBox()
        libraries = QVBoxLayout(self.libraries_group)
        self.library_table = QTableWidget(0, 6)
        self.library_table.verticalHeader().setVisible(False)
        self.library_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.library_table.setSelectionBehavior(QTableWidget.SelectRows)
        # Right-click a library to open it, or to see where it is (r43.0.0).
        Reveal(
            self.library_table,
            lambda where: self._library_at(where, self.library_table),
            self.language,
            self,
        )
        libraries.addWidget(self.library_table)
        library_actions = QHBoxLayout()
        # An index that can take a library in but not let it go turns every
        # mistake into a permanent one -- and the copies an export leaves
        # behind were exactly that, until the folder learnt to say what it is.
        self.forget_button = QPushButton()
        self.forget_button.clicked.connect(self.forget_libraries)
        library_actions.addWidget(self.forget_button)
        self.forget_exports_button = QPushButton()
        self.forget_exports_button.clicked.connect(self.forget_export_libraries)
        library_actions.addWidget(self.forget_exports_button)
        library_actions.addStretch(1)
        libraries.addLayout(library_actions)
        column.addWidget(self.libraries_group, 1)
        return page

    def _library_at(self, position, table) -> dict:
        """The library under the pointer in *table*.

        Both tables keep the catalog's path on the row's first item, so the
        answer is the same question asked twice -- but of the table that was
        clicked, which has to be handed in. The first cut asked
        ``self.sender()``, which answers about signals connected to *this
        window*; the menu's signal is connected to the menu, so it named no
        table at all and the search fell back to guessing between the two.
        """
        item = table.itemAt(position)
        if item is None:
            return {}
        first = table.item(item.row(), 0)
        path = first.data(Qt.UserRole) if first is not None else None
        if not path:
            return {}
        return {"library": path, "folder": str(Path(str(path)).parent)}

    def _hit_at(self, position) -> dict:
        """The photograph under the pointer: its library, folder and file."""
        item = self.result_table.itemAt(position)
        if item is None or item.row() >= len(self.hits):
            return {}
        hit = self.hits[item.row()]
        return {
            "library": hit.catalog_path,
            "folder": hit.folder,
            "file": str(Path(hit.folder) / hit.file_name) if hit.folder else "",
        }

    def _root_at(self, position) -> dict:
        item = self.roots_list.itemAt(position)
        return {"folder": item.text()} if item is not None else {}

    def _selected_libraries(self) -> List[str]:
        rows = sorted({item.row() for item in self.library_table.selectedItems()})
        names = []
        for row in rows:
            item = self.library_table.item(row, 0)
            if item is not None:
                names.append(item.text())
        return names

    def forget_libraries(self) -> None:
        """Drop the chosen libraries from the index. The files are not touched."""
        from ..scan import forget

        names = self._selected_libraries()
        if not names:
            QMessageBox.information(self, METASEARCH_NAME, tr("pick_a_library", self.language))
            return
        answer = QMessageBox.question(
            self,
            METASEARCH_NAME,
            tr("forget_confirm", self.language).format(n=len(names), l="\n  ".join(names)),
            QMessageBox.Yes | QMessageBox.Cancel,
            QMessageBox.Cancel,
        )
        if answer != QMessageBox.Yes:
            return
        with Index.open(self.index_path or None, create=False) as index:
            chosen = [c for c in index.catalogs(include_superseded=True) if c.name in names]
            gone = forget(index, chosen)
        self._refresh_libraries()
        self.say(tr("forget_done", self.language).format(n=gone))

    def forget_export_libraries(self) -> None:
        """Drop every library the index holds that is this tool's own output."""
        from ..scan import exports_in_the_index, forget

        with Index.open(self.index_path or None, create=False) as index:
            found = exports_in_the_index(index, self.scan_excludes)
            if not found:
                QMessageBox.information(
                    self, METASEARCH_NAME, tr("forget_no_exports", self.language)
                )
                return
            names = "\n  ".join(c.name for c in found)
            answer = QMessageBox.question(
                self,
                METASEARCH_NAME,
                tr("forget_exports_confirm", self.language).format(n=len(found), l=names),
                QMessageBox.Yes | QMessageBox.Cancel,
                QMessageBox.Cancel,
            )
            if answer != QMessageBox.Yes:
                return
            gone = forget(index, found)
        self._refresh_libraries()
        self.say(tr("forget_done", self.language).format(n=gone))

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

        suffix_row = QHBoxLayout()
        self.suffix_label = QLabel()
        self.suffix_edit = QLineEdit(DEFAULT_SUFFIX)
        self.suffix_edit.setMaximumWidth(180)
        suffix_row.addWidget(self.suffix_label)
        suffix_row.addWidget(self.suffix_edit)
        suffix_row.addStretch(1)
        column.addLayout(suffix_row)
        self.suffix_hint = QLabel()
        self.suffix_hint.setWordWrap(True)
        self.suffix_hint.setEnabled(False)
        column.addWidget(self.suffix_hint)

        self.with_data_check = QCheckBox()
        self.with_data_check.setChecked(True)
        column.addWidget(self.with_data_check)
        self.with_data_hint = QLabel()
        self.with_data_hint.setWordWrap(True)
        self.with_data_hint.setEnabled(False)
        column.addWidget(self.with_data_hint)

        # The last step, and the only optional one: one catalog instead of
        # several to import by hand.
        self.merge_check = QCheckBox()
        self.merge_check.stateChanged.connect(self._merge_toggled)
        column.addWidget(self.merge_check)
        merge_row = QHBoxLayout()
        self.merged_name_label = QLabel()
        self.merged_name_edit = QLineEdit()
        self.merged_name_edit.setEnabled(False)
        merge_row.addWidget(self.merged_name_label)
        merge_row.addWidget(self.merged_name_edit, 1)
        column.addLayout(merge_row)
        self.merge_hint = QLabel()
        self.merge_hint.setWordWrap(True)
        self.merge_hint.setEnabled(False)
        column.addWidget(self.merge_hint)

        self.export_button = QPushButton()
        self.export_button.clicked.connect(self.do_export)
        column.addWidget(self.export_button, 0, Qt.AlignLeft)

        self.export_view = QPlainTextEdit()
        self.export_view.setReadOnly(True)
        self.export_view.setFont(QFont("Menlo", 11))
        column.addWidget(self.export_view, 1)
        return page

    def _checkversion_page(self) -> QWidget:
        """What state the indexed libraries are in (O-41).

        From the index, always: inside this window it is already open and
        already knows every library. The separate LR-CheckVersion window is
        the one that reads a drive it has never seen.
        """
        page = QWidget()
        column = QVBoxLayout(page)
        column.setContentsMargins(0, 0, 0, 0)
        self.cv_intro = QLabel()
        self.cv_intro.setWordWrap(True)
        column.addWidget(self.cv_intro)

        row = QHBoxLayout()
        self.cv_look_button = QPushButton()
        self.cv_look_button.clicked.connect(self.do_checkversion)
        self.cv_upgrade_button = QPushButton()
        self.cv_upgrade_button.clicked.connect(self.do_checkversion_upgrade)
        self.cv_upgrade_button.setEnabled(False)
        # The list is read from the catalogs themselves, so an upgrade shows up
        # at once -- but the *index* still holds the old version until it is
        # read again, and that is what this does, without leaving the tab.
        self.cv_reread_button = QPushButton()
        self.cv_reread_button.clicked.connect(self.do_checkversion_reread)
        self.cv_reread_button.setEnabled(False)
        # O-18: asked for rather than always done. One of the checks goes to
        # the disk, and a cupboard full of libraries would make it wait.
        self.cv_health_check = QCheckBox()
        row.addWidget(self.cv_look_button)
        row.addWidget(self.cv_upgrade_button)
        row.addWidget(self.cv_reread_button)
        row.addWidget(self.cv_health_check)
        row.addStretch(1)
        column.addLayout(row)

        self.cv_summary = QLabel()
        self.cv_summary.setWordWrap(True)
        column.addWidget(self.cv_summary)

        self.cv_health = QLabel()
        self.cv_health.setWordWrap(True)
        self.cv_health.setTextInteractionFlags(Qt.TextSelectableByMouse)
        column.addWidget(self.cv_health)

        self.cv_table = QTableWidget(0, 6)
        self.cv_table.verticalHeader().setVisible(False)
        self.cv_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.cv_table.setSelectionBehavior(QTableWidget.SelectRows)
        Reveal(
            self.cv_table,
            lambda where: self._library_at(where, self.cv_table),
            self.language,
            self,
        )
        header = self.cv_table.horizontalHeader()
        for index in range(6):
            header.setSectionResizeMode(index, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(5, QHeaderView.Stretch)
        column.addWidget(self.cv_table, 1)
        self.cv_reports: list = []
        self.cv_reference = ""
        return page

    def do_checkversion(self) -> None:
        from ...checkversion.inspect import from_index, reference_version

        try:
            with Index.open(self.index_path or None, create=False) as index:
                self.cv_reports = from_index(index, health=self.cv_health_check.isChecked())
        except Exception as exc:  # noqa: BLE001 - shown in the window
            log.info("Nothing to check: %s", exc)
            self.say(self._why_no_index())
            return
        self.cv_reference = reference_version(self.cv_reports)
        self._fill_checkversion()

    def _fill_checkversion(self) -> None:
        from ...checkversion.inspect import behind, findings, totals

        language = self.language
        summary = totals(self.cv_reports)
        older = behind(self.cv_reports, self.cv_reference)
        stale = [r for r in self.cv_reports if "index_behind" in findings(r, self.cv_reference)]
        self.cv_upgrade_button.setEnabled(bool(older))
        self.cv_reread_button.setEnabled(bool(stale))
        said = (
            tr("cv_summary", language).format(
                n=summary["libraries"],
                p=self._n(summary["photographs"]),
                b=len(older),
                v=self.cv_reference or "?",
            )
            if older
            else tr("cv_all_current", language).format(v=self.cv_reference or "?")
        )
        if stale:
            said += "  " + tr("cv_index_behind", language).format(n=len(stale))
        self.cv_summary.setText(said)
        ordered = sorted(self.cv_reports, key=lambda r: (r.version, r.name))
        self.cv_table.setRowCount(len(ordered))
        for row, report in enumerate(ordered):
            notes = ", ".join(
                said
                for said in (_note(note, language) for note in findings(report, self.cv_reference))
                if said
            )
            for col, value in enumerate(
                [
                    report.name,
                    report.version or "?",
                    self._n(report.counts.photographs),
                    self._n(report.counts.folders),
                    report.drive,
                    notes,
                ]
            ):
                cell = QTableWidgetItem(str(value))
                if col == 0:
                    cell.setData(Qt.UserRole, str(report.path))
                    cell.setToolTip(str(report.path))
                self.cv_table.setItem(row, col, cell)
        self.cv_table.resizeColumnsToContents()
        self.cv_health.setText(self._say_health(ordered))

    def _say_health(self, reports) -> str:
        """The O-18 findings, added up across every library that was checked.

        One line per kind rather than per library: the tab is about the state
        of a collection, and which library a missing file sits in is a question
        the table above already answers by name.
        """
        from ...checkversion.inspect import HEALTH_CHECKS

        checked = [r for r in reports if r.health is not None]
        if not checked:
            return ""
        language = self.language
        said = [
            tr("cv_health_{n}".format(n=name), language).format(
                n=self._n(sum(getattr(r.health, name) for r in checked))
            )
            for name in HEALTH_CHECKS
            if any(getattr(r.health, name) for r in checked)
        ]
        if not said:
            return tr("cv_health_sound", language).format(n=len(checked))
        return tr("cv_health_title", language) + "  " + " · ".join(said)

    def do_checkversion_reread(self) -> None:
        """Read the libraries into the index again, then look once more.

        The check reads the catalogs, so it is right the moment Lightroom has
        upgraded one. Everything else in this window reads the *index*, which
        is not -- and the gap between the two is exactly what the button is
        for.
        """
        self._recheck_after_refresh = True
        self.do_refresh(False)

    def do_checkversion_upgrade(self) -> None:
        """Hand the outdated libraries to Lightroom, one at a time.

        The same walk the LR-CheckVersion window offers, so that somebody who
        found the problem here does not have to go and open another program to
        act on it.
        """
        from ...checkversion.gui.app import CheckVersionWindow

        window = CheckVersionWindow(language=self.language, index_path=self.index_path)
        window.reports = list(self.cv_reports)
        window.reference = self.cv_reference
        window.do_upgrade()
        window.close()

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
        self.profile_new_button.setText(tr("profile_new", language))
        self.profile_load_button.setText(tr("profile_load", language))
        self.profile_save_button.setText(tr("profile_save", language))
        self.profile_delete_button.setText(tr("profile_delete", language))
        # The placeholder row carries a translated label of its own.
        self._refresh_profiles()
        self.profile_export_button.setText(tr("profile_export", language))
        self.profile_import_button.setText(tr("profile_import", language))
        self.roots_group.setTitle(tr("roots_group", language))
        self.excludes_group.setTitle(tr("excludes_group", language))
        self.excludes_hint.setText(tr("excludes_hint", language))
        self.add_exclude_button.setText(tr("exclude_add", language))
        self.add_exclude_pattern_button.setText(tr("exclude_add_pattern", language))
        self.remove_exclude_button.setText(tr("exclude_remove", language))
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
        for field, edit in (
            ("extension", self.extension_edit),
            ("format", self.format_edit),
            ("catalog", self.catalog_edit),
            ("volume", self.volume_edit),
            ("year", self.year_edit),
            ("month", self.month_edit),
            ("rating", self.ratings_edit),
            ("color", self.color_edit),
            ("pick", self.pick_edit),
            ("edited", self.edited_edit),
            ("mask", self.mask_edit),
            ("edit", self.edit_aspect_edit),
        ):
            # Two fields share one row, so each says which half it is.
            edit.setPlaceholderText(tr(self.FIELD_LABELS[field], language))
        for button in self.pick_buttons.values():
            button.setToolTip(tr("pick_from_list", language))
        self._retranslate_bands()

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
        for button, key in (
            (self.refresh_all_button, "refresh_all"),
            (self.refresh_stale_button, "refresh_stale"),
            (self.rebuild_button, "rebuild"),
            (self.discard_button, "discard"),
        ):
            button.setText(tr(key, language))
            button.setToolTip(tr("{k}_hint".format(k=key), language))
        self.drives_group.setTitle(tr("drives", language))
        self.check_drives_button.setText(tr("check_drives", language))
        self.libraries_group.setTitle(tr("libraries", language))
        self.forget_button.setText(tr("forget_selected", language))
        self.forget_exports_button.setText(tr("forget_exports", language))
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
                tr("col_detail", language),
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
        self.cv_intro.setText(tr("checkversion_intro", language))
        self.cv_look_button.setText(tr("cv_look", language))
        self.cv_upgrade_button.setText(tr("cv_upgrade", language))
        self.cv_reread_button.setText(tr("cv_reread", language))
        self.cv_health_check.setText(tr("cv_health", language))
        self.cv_health_check.setToolTip(tr("cv_health_hint", language))
        self.cv_table.setHorizontalHeaderLabels(
            [
                tr("col_catalog", language),
                tr("col_version", language),
                tr("col_photos", language),
                tr("col_folders", language),
                tr("col_drive", language),
                tr("col_worth_knowing", language),
            ]
        )
        if self.cv_reports:
            self._fill_checkversion()
        self.export_intro.setText(tr("export_intro", language))
        self.export_label.setText(tr("export_target", language))
        self.export_browse.setText(tr("browse", language))
        self.export_button.setText(tr("export", language))
        self.with_data_check.setText(tr("with_data", language))
        self.with_data_hint.setText(tr("with_data_hint", language))
        self.suffix_label.setText(tr("export_suffix", language))
        self.suffix_hint.setText(tr("export_suffix_hint", language))
        self.merge_check.setText(tr("merge_into_one", language))
        self.merged_name_label.setText(tr("merged_name", language))
        self.merge_hint.setText(tr("merge_hint", language))
        self.search_button.setText(tr("search", language))
        self.clear_button.setText(tr("clear", language))
        self.status_label.setText(tr("ready", language))
        self.actions_menu.setTitle(tr("menu_actions", language))
        self.language_action.setText(tr("language", language))
        self.colour_menu.retranslate(language)
        self.about_action.setText(tr("about", language))
        self.recompute_action.setText(tr("recompute_menu", language))
        self._show_index_place()

    def toggle_language(self) -> None:
        self.language = "de" if self.language == "en" else "en"
        # Remembered for the whole suite, not just this window: switching the
        # language in every tool at every start is a chore, not a setting.
        remember_language(self.language)
        self._retranslate()
        self._fit_criteria()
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
            self.refresh_all_button,
            self.refresh_stale_button,
            self.rebuild_button,
            self.discard_button,
        ):
            button.setEnabled(not busy)
        for button in (self.index_place_button, self.index_standard_button):
            button.setEnabled(not busy and not self.index_named)
        self.progress.setRange(0, 0 if busy else 100)
        if not busy:
            self.progress.setValue(0)
        self.status_label.setText(message or tr("ready" if not busy else "working", self.language))

    def _typed(self, field: str, edit: QLineEdit) -> str:
        """What was typed into *field*, or nothing where a list filled it in."""
        return "" if self.picked.get(field) else edit.text().strip()

    def current_filter(self) -> Filter:
        return Filter(
            keywords=_split(self.keywords_edit.text()),
            any_keywords=self._selected("keyword", self.any_keywords_edit),
            text=self.text_edit.text().strip(),
            # Typed: a fragment of a name. Picked: the name itself. Both cannot
            # be set at once -- typing clears what was picked.
            camera=self._typed("camera", self.camera_edit),
            lens=self._typed("lens", self.lens_edit),
            catalog=self._typed("catalog", self.catalog_edit),
            cameras=self._selected("camera", self.camera_edit),
            lenses=self._selected("lens", self.lens_edit),
            catalogs=self._selected("catalog", self.catalog_edit),
            volumes=self._selected("volume", self.volume_edit),
            extensions=self._selected("extension", self.extension_edit),
            formats=self._selected("format", self.format_edit),
            folder_parts=self._selected("folder_part", self.folder_part_edit),
            name_parts=self._selected("name_part", self.name_part_edit),
            years=self._selected("year", self.year_edit),
            months=self._selected("month", self.month_edit),
            colors=self._selected("color", self.color_edit),
            keyword_paths=self._selected("keyword_path", self.keyword_path_edit),
            picks=self._selected("pick", self.pick_edit),
            edits=self._selected("edited", self.edited_edit),
            mask_kinds=self._selected("mask", self.mask_edit),
            edit_aspects=self._selected("edit", self.edit_aspect_edit),
            ratings=tuple(
                int(value)
                for value in self._selected("rating", self.ratings_edit)
                if str(value).strip().isdigit()
            ),
            iso_bands=tuple(self.bands.get("iso", ())),
            focal_bands=tuple(self.bands.get("focal_length", ())),
            aperture_bands=tuple(self.bands.get("aperture", ())),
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
        for widget in self._criteria_edits():
            widget.clear()
            widget.setToolTip("")
        self.picked.clear()
        for field in self.bands:
            self.bands[field] = ()
        self._retranslate_bands()
        self.rating_combo.setCurrentIndex(0)
        self.gps_check.setChecked(False)
        self.copies_combo.setCurrentIndex(0)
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

    def do_refresh(self, only_stale: bool) -> None:
        """Read every known library again -- or only the ones left behind."""
        try:
            with Index.open(self.index_path or None, create=False) as index:
                here, _gone = known_catalogs(index, only_stale=only_stale)
        except Exception as exc:  # noqa: BLE001 - shown in the window
            log.info("Nothing to refresh: %s", exc)
            self.say(self._why_no_index())
            return
        if not here:
            self.say(
                tr("refresh_nothing_stale" if only_stale else "refresh_nothing", self.language)
            )
            return
        self._busy(True, tr("working", self.language))
        self._start_refresh(RefreshWorker(self.index_path, only_stale=only_stale))

    def do_rebuild(self) -> None:
        try:
            with Index.open(self.index_path or None, create=False) as index:
                here, _gone = known_catalogs(index)
        except Exception as exc:  # noqa: BLE001 - shown in the window
            log.info("Nothing to rebuild: %s", exc)
            self.say(self._why_no_index())
            return
        if not here:
            self.say(tr("refresh_nothing", self.language))
            return
        answer = QMessageBox.question(
            self,
            METASEARCH_NAME,
            tr("rebuild_confirm", self.language).format(n=len(here)),
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if answer != QMessageBox.Yes:
            return
        self._busy(True, tr("working", self.language))
        self._start_refresh(RefreshWorker(self.index_path, rebuild=True))

    def do_discard(self) -> None:
        """Empty the index entirely. The one thing here that cannot be undone."""
        try:
            with Index.open(self.index_path or None, create=False) as index:
                counts = index.counts()
        except Exception as exc:  # noqa: BLE001 - shown in the window
            log.info("Nothing to discard: %s", exc)
            self.say(self._why_no_index())
            return
        answer = QMessageBox.question(
            self,
            METASEARCH_NAME,
            tr("discard_confirm", self.language).format(
                p=self._n(counts["photos"]), c=counts["catalogs"]
            ),
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if answer != QMessageBox.Yes:
            return
        self._busy(True, tr("working", self.language))
        worker = DiscardWorker(self.index_path)
        worker.finished.connect(self._refresh_done)
        worker.failed.connect(self._failed)
        self._start(worker)

    def _start_refresh(self, worker) -> None:
        worker.progress.connect(self._scan_progress)
        worker.finished.connect(self._refresh_done)
        worker.failed.connect(self._failed)
        self._start(worker)

    def _refresh_done(self, outcomes, counts, unreachable) -> None:
        self._busy(False)
        read = sum(1 for outcome in outcomes if outcome.state in ("read", "copy"))
        if not outcomes and not unreachable:
            self.say(tr("discard_done", self.language))
        else:
            self.say(
                tr("refresh_done", self.language).format(
                    r=read, s=len(unreachable), p=self._n(counts["photos"])
                )
            )
        if unreachable:
            # Named rather than counted: which drive to plug in is the useful
            # part, and an index that quietly drops a library is worse than
            # one that says it could not reach it.
            self.say(
                tr("refresh_unreachable", self.language).format(
                    n=", ".join(catalog.name for catalog in unreachable)
                )
            )
        for outcome in outcomes:
            if outcome.state in ("failed", "locked"):
                self.say(
                    "{s}: {n} — {d}".format(s=outcome.state, n=outcome.path.name, d=outcome.detail)
                )
        self._refresh_libraries()
        if getattr(self, "_recheck_after_refresh", False):
            self._recheck_after_refresh = False
            self.do_checkversion()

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
        self.excludes_list.clear()
        self.excludes_list.addItems(self.scan_excludes)

    def add_scan_exclude(self) -> None:
        directory = QFileDialog.getExistingDirectory(
            self, tr("exclude_where", self.language), str(Path.home())
        )
        if directory and directory not in self.scan_excludes:
            self.scan_excludes.append(directory)
            self._refresh_roots_list()

    def add_scan_exclude_pattern(self) -> None:
        text, accepted = QInputDialog.getText(
            self, METASEARCH_NAME, tr("exclude_pattern_prompt", self.language)
        )
        text = text.strip()
        if accepted and text and text not in self.scan_excludes:
            self.scan_excludes.append(text)
            self._refresh_roots_list()

    def remove_selected_excludes(self) -> None:
        chosen = {item.text() for item in self.excludes_list.selectedItems()}
        if not chosen:
            return
        self.scan_excludes = [e for e in self.scan_excludes if e not in chosen]
        self._refresh_roots_list()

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
        worker = ScanWorker(
            list(self.scan_roots), self.index_path, exclude=list(self.scan_excludes)
        )
        worker.progress.connect(self._scan_progress)
        worker.finished.connect(self._scan_done)
        worker.failed.connect(self._failed)
        self._start(worker)

    def _refresh_profiles(self, select: str = "") -> None:
        """Re-read the profile folder, keeping the selection where possible.

        The first row is a placeholder, so "no profile chosen" is a state the
        window can be in and say something about -- rather than the first
        profile in the list quietly standing in for a choice nobody made.
        """
        current = select or self.current_profile()
        self.profile_combo.blockSignals(True)
        self.profile_combo.clear()
        self.profile_combo.addItem(tr("profile_none", self.language))
        self.profile_combo.addItems(list_search_profiles())
        index = self.profile_combo.findText(current) if current else -1
        self.profile_combo.setCurrentIndex(index if index > 0 else 0)
        self.profile_combo.blockSignals(False)
        self._profile_selection_changed()

    def _restore(self, field: str, edit: QLineEdit, values, typed: str = "") -> None:
        """Put one field back as a saved filter had it.

        *values* were picked from a list and go back as a selection; *typed* is
        what somebody wrote and goes back as text. A saved filter cannot hold
        both, because the window cannot produce both.
        """
        self.picked.pop(field, None)
        if values:
            self.picked[field] = tuple(str(value) for value in values)
            edit.setText(", ".join(self._spoken(value) for value in self.picked[field]))
            edit.setToolTip(edit.text())
        else:
            edit.setText(typed)
            edit.setToolTip("")

    def _apply_filter(self, criteria: Filter) -> None:
        self.keywords_edit.setText(", ".join(criteria.keywords))
        self._restore("keyword", self.any_keywords_edit, criteria.any_keywords)
        self.text_edit.setText(criteria.text)
        self._restore("camera", self.camera_edit, criteria.cameras, criteria.camera)
        self._restore("lens", self.lens_edit, criteria.lenses, criteria.lens)
        self._restore("catalog", self.catalog_edit, criteria.catalogs, criteria.catalog)
        self._restore("volume", self.volume_edit, criteria.volumes)
        self._restore("extension", self.extension_edit, criteria.extensions, criteria.extension)
        self._restore("format", self.format_edit, criteria.formats)
        self._restore("folder_part", self.folder_part_edit, criteria.folder_parts)
        self._restore("name_part", self.name_part_edit, criteria.name_parts)
        self._restore("year", self.year_edit, criteria.years)
        self._restore("month", self.month_edit, criteria.months)
        self._restore("color", self.color_edit, criteria.colors)
        self._restore("keyword_path", self.keyword_path_edit, criteria.keyword_paths)
        self._restore("pick", self.pick_edit, criteria.picks)
        self._restore("edited", self.edited_edit, criteria.edits)
        self._restore("mask", self.mask_edit, criteria.mask_kinds)
        self._restore("edit", self.edit_aspect_edit, criteria.edit_aspects)
        self._restore("rating", self.ratings_edit, criteria.ratings)
        self.bands["iso"] = tuple(criteria.iso_bands)
        self.bands["focal_length"] = tuple(criteria.focal_bands)
        self.bands["aperture"] = tuple(criteria.aperture_bands)
        self._retranslate_bands()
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
        name = self.current_profile()
        if not name:
            QMessageBox.information(self, METASEARCH_NAME, tr("no_profile_selected", self.language))
            return
        try:
            profile = load_search_profile(name)
        except ProfileError as exc:
            self.say(str(exc))
            return
        self.scan_roots = list(profile.scan_roots)
        self.scan_excludes = list(profile.scan_excludes)
        self._refresh_roots_list()
        self._apply_filter(profile.filter)
        self.export_edit.setText(profile.export_target)
        self.with_data_check.setChecked(profile.export_with_data)
        self.suffix_edit.setText(profile.export_suffix)
        self.merge_check.setChecked(profile.export_merge)
        self.merged_name_edit.setText(profile.export_merged_name)
        self._merge_toggled()
        self.across_check.setChecked(profile.duplicates_across_only)
        self.near_check.setChecked(profile.duplicates_near)
        self.copies_toggle.setChecked(profile.show_copies)
        self.say(tr("profile_loaded", self.language).format(n=name))

    def _profile_selection_changed(self) -> None:
        """Everything but New needs a profile to act on."""
        chosen = bool(self.current_profile())
        for button in (
            self.profile_load_button,
            self.profile_save_button,
            self.profile_delete_button,
            self.profile_export_button,
        ):
            button.setEnabled(chosen)

    def current_profile(self) -> str:
        """The selected profile, or "" while the placeholder row is showing."""
        if self.profile_combo.currentIndex() <= 0:
            return ""
        return self.profile_combo.currentText().strip()

    def new_profile(self) -> None:
        """Put everything now set on screen under a new name.

        Which folders to scan, what to walk past, the search criteria, how the
        export is named and whether it ends in one catalog -- all of it. That
        is what makes a second profile over the same libraries worth having:
        the library folders are typed once and the searches differ.
        """
        name, accepted = QInputDialog.getText(
            self, METASEARCH_NAME, tr("profile_new_prompt", self.language)
        )
        name = name.strip()
        if not accepted or not name:
            return
        if name in list_search_profiles():
            answer = QMessageBox.question(
                self,
                METASEARCH_NAME,
                tr("profile_overwrite", self.language).format(n=name),
                QMessageBox.Yes | QMessageBox.Cancel,
                QMessageBox.Cancel,
            )
            if answer != QMessageBox.Yes:
                return
        self._write_profile(name)

    def save_profile(self) -> None:
        """Put what is on screen back into the profile that is chosen."""
        name = self.current_profile()
        if not name:
            QMessageBox.information(self, METASEARCH_NAME, tr("profile_pick_first", self.language))
            return
        self._write_profile(name)

    def _as_profile(self, name: str = "") -> SearchProfile:
        """Everything now set on screen, as a profile would hold it."""
        return SearchProfile(
            name=name,
            scan_roots=list(self.scan_roots),
            scan_excludes=list(self.scan_excludes),
            filter=self.current_filter(),
            export_target=self.export_edit.text().strip(),
            export_with_data=self.with_data_check.isChecked(),
            export_suffix=self.suffix_edit.text().strip(),
            export_merge=self.merge_check.isChecked(),
            export_merged_name=self.merged_name_edit.text().strip(),
            duplicates_across_only=self.across_check.isChecked(),
            duplicates_near=self.near_check.isChecked(),
            show_copies=self.copies_toggle.isChecked(),
        )

    def _write_profile(self, name: str) -> None:
        profile = self._as_profile(name)
        try:
            save_search_profile(profile)
        except ProfileError as exc:
            self.say(str(exc))
            return
        self._refresh_profiles(name)
        self.say(tr("profile_saved", self.language).format(n=name))

    def delete_profile(self) -> None:
        name = self.current_profile()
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

    def export_profile(self) -> None:
        """Write the selected profile to a file somebody else can be given."""
        name = self.current_profile()
        if not name:
            QMessageBox.information(self, METASEARCH_NAME, tr("no_profile_selected", self.language))
            return
        suggested = str(Path.home() / "{n}{s}".format(n=name, s=PROFILE_SUFFIX))
        chosen, _ = QFileDialog.getSaveFileName(
            self, tr("profile_export", self.language), suggested, tr("profile_files", self.language)
        )
        if not chosen:
            return
        try:
            written = export_search_profile(name, Path(chosen), overwrite=True)
        except ProfileError as exc:
            self.say(str(exc))
            return
        self.say(tr("profile_exported", self.language).format(n=name, p=written))

    def import_profile(self) -> None:
        """Take in a profile somebody handed over, asking before it replaces one."""
        chosen, _ = QFileDialog.getOpenFileName(
            self,
            tr("profile_import", self.language),
            str(Path.home()),
            tr("profile_files", self.language),
        )
        if not chosen:
            return
        try:
            written = import_search_profile(Path(chosen))
        except ProfileError as exc:
            if "already saved" not in str(exc):
                self.say(str(exc))
                return
            answer = QMessageBox.question(
                self, METASEARCH_NAME, tr("profile_replace_confirm", self.language)
            )
            if answer != QMessageBox.Yes:
                return
            try:
                written = import_search_profile(Path(chosen), overwrite=True)
            except ProfileError as second:
                self.say(str(second))
                return
        self._refresh_profiles()
        self.say(tr("profile_imported", self.language).format(p=written))

    def do_check_drives(self, mend_moved: bool = True, offer: bool = True) -> None:
        """Ask which drives are attached, and mend the ones that moved.

        Mending is not a decision anybody needs to be asked about: it only
        rewrites where a catalog *file* is, only from the drive's own id and
        the path stored below its mount point, and only where the file is
        really there. Reading a drive in for the first time is a decision, so
        that one is offered rather than done.
        """
        self._offer_new_drives = offer
        worker = DriveWorker(self.index_path, mend_moved=mend_moved)
        worker.finished.connect(self._drives_checked)
        worker.failed.connect(lambda message: log.info("Drives: %s", message))
        self._start(worker)

    def _drives_checked(self, found, mended: int) -> None:
        language = self.language
        said = []
        if mended:
            said.append(tr("drives_mended", language).format(n=mended))
            self._refresh_libraries()
        if found.unknown:
            said.append(
                tr("drives_new", language).format(
                    l=", ".join(volume.label for volume in found.unknown)
                )
            )
        if found.absent:
            said.append(tr("drives_absent", language).format(n=len(found.absent)))
        self.drives_note.setText("  ".join(said))
        self._drives_found = found
        # Mending happens by itself; reading a drive in for the first time is
        # a decision, and one nobody wants a dialog about the moment a window
        # opens. So the offer is made when the button was pressed, and only
        # reported in the line beside it otherwise.
        if not found.unknown or not getattr(self, "_offer_new_drives", False):
            return
        answer = QMessageBox.question(
            self,
            METASEARCH_NAME,
            tr("drives_read_in", language).format(
                l="\n  ".join("{v.label}  ({v.mount})".format(v=volume) for volume in found.unknown)
            ),
            QMessageBox.Yes | QMessageBox.Cancel,
            QMessageBox.Cancel,
        )
        if answer != QMessageBox.Yes:
            return
        for volume in found.unknown:
            self._remember_root(volume.mount)
        self.tabs.setCurrentIndex(0)

    # -- where the index is kept (O-42) ----------------------------------

    def _show_index_place(self) -> None:
        language = self.language
        self.index_label.setText("{l}: {p}".format(l=tr("index_file", language), p=self.index_path))
        self.index_label.setToolTip(self.index_path)
        self.index_place_button.setText(tr("index_place", language))
        self.index_standard_button.setText(tr("index_standard", language))
        hint = "index_place_named" if self.index_named else "index_place_hint"
        self.index_place_button.setToolTip(tr(hint, language))
        self.index_standard_button.setToolTip(
            tr("index_standard_hint", language).format(p=standard_index_path())
        )
        self.index_place_button.setEnabled(not self.index_named)
        self.index_standard_button.setEnabled(not self.index_named)
        self.index_standard_button.setVisible(Path(self.index_path) != standard_index_path())

    def _why_no_index(self) -> str:
        """An index on a drive in the cupboard is not an empty one."""
        if location.missing() == Path(self.index_path):
            return tr("index_not_there", self.language).format(p=self.index_path)
        return tr("index_empty", self.language)

    def change_index_place(self) -> None:
        folder = QFileDialog.getExistingDirectory(
            self, tr("index_place_pick", self.language), str(Path(self.index_path).parent)
        )
        if folder:
            self._index_into(Path(folder))

    def index_to_standard_place(self) -> None:
        self._index_into(standard_index_path().parent)

    def _index_into(self, folder: Path) -> None:
        """Keep the index in *folder*: the one already there, or a copy of ours."""
        target = location.file_in(folder)
        if target == Path(self.index_path):
            self.say(tr("index_same_place", self.language).format(p=target))
            return
        ours = theirs = None
        try:
            ours = location.inspect(Path(self.index_path))
        except IndexError_ as exc:
            log.info("No index to take along: %s", exc)
        if target.exists():
            try:
                theirs = location.inspect(target)
            except IndexError_ as exc:
                self._failed(str(exc))
                return
        if ours is None and theirs is None:
            if target == standard_index_path():
                # Nothing at either end: the way out for a place that is gone
                # for good, and what a first scan then fills.
                location.use_standard()
                self._index_moved(target)
                return
            self._failed(tr("index_nothing_to_copy", self.language).format(p=self.index_path))
            return
        choice = self._ask_about_index(target, ours, theirs)
        if choice == "use":
            try:
                location.use(target)
            except Exception as exc:  # noqa: BLE001 - shown in the window
                self._failed(str(exc))
                return
            self._index_moved(target)
        elif choice == "copy":
            self._busy(True, tr("working", self.language))
            worker = LocationWorker(self.index_path, str(folder), replace=theirs is not None)
            worker.finished.connect(self._index_copied)
            worker.failed.connect(self._failed)
            self._start(worker)

    def _contents(self, found) -> str:
        return tr("index_holds", self.language).format(
            c=found.catalogs,
            p=self._n(found.photos),
            d=found.last_read[:16].replace("T", " ") or "–",
        )

    def _ask_about_index(self, target: Path, ours, theirs) -> str:
        """``copy``, ``use`` or nothing. Its own method, as it is modal."""
        language = self.language
        box = QMessageBox(self)
        box.setWindowTitle(METASEARCH_NAME)
        box.setIcon(QMessageBox.Question)
        copy = use = None
        if theirs is None:
            box.setText(tr("index_copy_ask", language).format(p=target))
            box.setInformativeText(tr("index_copy_detail", language).format(o=self.index_path))
        else:
            box.setText(tr("index_found_ask", language).format(p=target))
            lines = [tr("index_there", language).format(w=self._contents(theirs))]
            if ours is not None:
                lines.append(tr("index_ours", language).format(w=self._contents(ours)))
                lines.append(tr("index_aside", language))
            box.setInformativeText("\n\n".join(lines))
            use = box.addButton(tr("index_use_it", language), QMessageBox.AcceptRole)
        if ours is not None:
            copy = box.addButton(
                tr("index_copy_here" if theirs is None else "index_copy_over", language),
                QMessageBox.AcceptRole,
            )
        cancel = box.addButton(tr("cancel", language), QMessageBox.RejectRole)
        box.setDefaultButton(cancel)
        box.exec()
        clicked = box.clickedButton()
        if use is not None and clicked is use:
            return "use"
        return "copy" if copy is not None and clicked is copy else ""

    def _index_copied(self, found) -> None:
        self._busy(False)
        self._index_moved(found.path)

    def _index_moved(self, target: Path) -> None:
        """Everything on screen came out of the other index; take it down."""
        before = Path(self.index_path)
        self.index_path = str(target)
        self.hits = []
        self.total = 0
        self.result_table.setRowCount(0)
        self.hits_label.clear()
        self.duplicate_summary.clear()
        self.duplicate_view.clear()
        self.cv_reports = []
        self.cv_table.setRowCount(0)
        self.cv_summary.clear()
        self.cv_upgrade_button.setEnabled(False)
        self.cv_reread_button.setEnabled(False)
        self._show_index_place()
        self.say(tr("index_moved", self.language).format(p=target))
        if before.is_file():
            self.say(tr("index_left", self.language).format(p=before))
        self._refresh_libraries()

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
            self.camera_completer.model().setStringList([])
            self.lens_completer.model().setStringList([])
            self.catalog_completer.model().setStringList([])
            self.say(self._why_no_index())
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
                    # What this library was read for. A number would mean
                    # nothing to a reader; what it is missing does.
                    tr(
                        "detail_current" if int(catalog.detail or 1) >= DETAIL else "detail_old",
                        language,
                    ),
                ]
            ):
                cell = QTableWidgetItem(str(value))
                if column == 0:
                    # Where the library is, carried on the row rather than
                    # looked up again: the right-click menu needs a path.
                    cell.setData(Qt.UserRole, catalog.full_path)
                    cell.setToolTip(catalog.full_path)
                self.library_table.setItem(row, column, cell)
        self.library_table.resizeColumnsToContents()

    def _refresh_completions(self, index: Index) -> None:
        """What the criteria fields can suggest, read fresh from the index.

        Called from inside :meth:`_refresh_libraries`'s own connection rather
        than opening a second one -- these are cheap, indexed aggregate
        queries, the same kind that method already runs synchronously.
        """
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
        # The table shows at most RESULT_LIMIT rows; the export takes the whole
        # result, which is what the confirmation counts and what decides the
        # file names below.
        photo_ids = self._all_matching_ids()
        decided = self._make_room(photo_ids)
        if decided is None:
            return
        path, overwrite, previews = decided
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
        self._busy(True, tr("working", self.language))
        worker = ExportWorker(
            photo_ids,
            str(path),
            self.index_path,
            with_data=self.with_data_check.isChecked(),
            suffix=self.suffix_edit.text().strip(),
            merged_name=(
                self.merged_name_edit.text().strip() if self.merge_check.isChecked() else ""
            ),
            overwrite=overwrite,
            previews=previews,
        )
        worker.progress.connect(self.export_view.appendPlainText)
        worker.finished.connect(self._export_done)
        worker.failed.connect(self._failed)
        self._start(worker)

    def _would_write(self, photo_ids, path: Path) -> List[Path]:
        """Every file this export would create, asked of the export itself.

        Not worked out again here: a second naming rule beside the one in
        ``subset.planned`` would agree on the day it was written and not much
        longer, and this one exists to warn about names.
        """
        from ..subset import planned

        with Index.open(self.index_path or None, create=False) as index:
            steps = planned(index, photo_ids, path, self.suffix_edit.text().strip())
        targets = [step.target for step in steps if step.reachable]
        if self.merge_check.isChecked() and self.merged_name_edit.text().strip():
            targets.append(path / merged_file_name(self.merged_name_edit.text().strip()))
        return targets

    def _make_room(self, photo_ids):
        """Settle where the export goes before a single file is written.

        A folder that merely holds *something* is no longer refused -- only a
        name this export would actually take. Where one is taken, the choice is
        the operator's: replace it, put the export somewhere else, or call the
        copies something else. Returning ``None`` means they chose none of
        those; otherwise the folder, whether to replace, and whether
        Lightroom's preview folders go along with what is replaced.
        """
        from ..subset import in_the_way

        while True:
            path = Path(self.export_edit.text().strip()).expanduser()
            clashing = in_the_way(self._would_write(photo_ids, path))
            if not clashing:
                return path, False, False
            choice = self._ask_about_clashes(path, clashing)
            if choice in ("overwrite", "overwrite_previews"):
                return path, True, choice == "overwrite_previews"
            if choice == "folder":
                before = self.export_edit.text()
                self.pick_export_folder()
                if self.export_edit.text() == before:
                    return None
                continue
            if choice == "rename":
                if not self._rename_for_export(clashing):
                    return None
                continue
            return None

    def _ask_about_clashes(self, path: Path, clashing: List[Path]) -> str:
        from ..subset import open_in_lightroom, previews_beside

        def names(paths) -> str:
            shown = "\n".join("    " + name.name for name in paths[:8])
            return shown + ("\n    …" if len(paths) > 8 else "")

        language = self.language
        listed = names(clashing)
        # Lightroom's own folders beside them (O-44): named, and kept unless
        # somebody says otherwise.
        stores, size = previews_beside(clashing)
        busy = open_in_lightroom(clashing)
        if stores and not busy:
            listed += "\n\n" + tr("export_previews", language) + "\n" + names(stores)
        hint = tr("export_clash_hint", language)
        if busy:
            hint = tr("export_clash_open", language).format(n=", ".join(p.name for p in busy))
        box = QMessageBox(self)
        box.setWindowTitle(METASEARCH_NAME)
        box.setIcon(QMessageBox.Warning)
        box.setText(tr("export_clash", self.language).format(n=len(clashing), p=path))
        box.setInformativeText(listed + "\n\n" + hint)
        also = None
        if stores and not busy:
            also = QCheckBox(
                tr("export_previews_too", language).format(
                    n=len(stores), m=self._n(max(1, round(size / 1e6)))
                )
            )
            box.setCheckBox(also)
        overwrite = box.addButton(
            tr("export_overwrite", self.language), QMessageBox.DestructiveRole
        )
        # A catalog Lightroom has open may not be taken from under it.
        overwrite.setEnabled(not busy)
        folder = box.addButton(tr("export_other_folder", self.language), QMessageBox.ActionRole)
        rename = box.addButton(tr("export_other_name", self.language), QMessageBox.ActionRole)
        cancel = box.addButton(tr("cancel", language), QMessageBox.RejectRole)
        box.setDefaultButton(cancel)
        box.exec()
        pressed = box.clickedButton()
        if pressed is overwrite and not busy:
            return "overwrite_previews" if also is not None and also.isChecked() else "overwrite"
        if pressed is folder:
            return "folder"
        if pressed is rename:
            return "rename"
        return "cancel"

    def _rename_for_export(self, clashing: List[Path]) -> bool:
        """Ask for another suffix, another merged name, or both.

        Whichever is in the way: the suffix is what renames every copy, the
        merged name only the last catalog. Asking for the one that is not the
        problem would be a question with no useful answer.
        """
        merged = ""
        if self.merge_check.isChecked() and self.merged_name_edit.text().strip():
            merged = merged_file_name(self.merged_name_edit.text().strip())
        copies_clash = any(name.name != merged for name in clashing)
        merged_clashes = any(name.name == merged for name in clashing)

        if copies_clash:
            text, accepted = QInputDialog.getText(
                self,
                METASEARCH_NAME,
                tr("export_suffix_prompt", self.language),
                text=self.suffix_edit.text().strip(),
            )
            if not accepted:
                return False
            self.suffix_edit.setText(text.strip())
        if merged_clashes:
            text, accepted = QInputDialog.getText(
                self,
                METASEARCH_NAME,
                tr("merged_name_prompt", self.language),
                text=self.merged_name_edit.text().strip(),
            )
            if not accepted:
                return False
            self.merged_name_edit.setText(text.strip())
        return True

    def _all_matching_ids(self) -> List[int]:
        from ..query import search

        with Index.open(self.index_path or None, create=False) as index:
            return [hit.photo_id for hit in search(index, self.current_filter())]

    def _merge_toggled(self) -> None:
        wanted = self.merge_check.isChecked()
        self.merged_name_edit.setEnabled(wanted)
        if wanted and not self.merged_name_edit.text().strip():
            self.merged_name_edit.setText(tr("merged_default_name", self.language))

    def _export_done(self, outcome) -> None:
        results, merged, unmerged = outcome
        self._busy(False)
        for result in results:
            if not result.written:
                self.export_view.appendPlainText(
                    tr("export_skipped", self.language).format(
                        n=result.source.name, w=tr("skip_" + result.skipped, self.language)
                    )
                )
                continue
            for was, now in result.relinked:
                self.export_view.appendPlainText("{w}  ->  {n}".format(w=was, n=now))
            self.export_view.appendPlainText(
                "{n}: {k} / {t}".format(
                    n=result.target.name, k=result.kept, t=result.kept + result.removed
                )
            )
        if merged is not None:
            self._merge_done(merged)
            return
        if unmerged is None:
            self.export_view.appendPlainText(tr("export_done", self.language))
            self.say(tr("export_done", self.language))
            self.offer_to_save_settings()
            return
        self._merge_skipped(unmerged)

    def offer_to_save_settings(self) -> None:
        """After an export that worked, offer to keep the way it was set up.

        Asked for by Andreas on 20 September 2026: an export is where a way of
        working proves itself, and that is the moment to be able to keep it.
        Only asked when there is something to keep -- nothing is offered when
        the chosen profile already says exactly this, which would be a
        question with one sensible answer and no effect.
        """
        chosen = self.current_profile()
        if chosen:
            try:
                stored = load_search_profile(chosen)
            except ProfileError:
                stored = None
            if stored is not None and stored.to_dict() == self._as_profile(chosen).to_dict():
                return
        question = (
            tr("save_settings_into", self.language).format(n=chosen)
            if chosen
            else tr("save_settings_new", self.language)
        )
        answer = QMessageBox.question(
            self,
            METASEARCH_NAME,
            question,
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes,
        )
        if answer != QMessageBox.Yes:
            return
        if chosen:
            self._write_profile(chosen)
        else:
            self.new_profile()

    def _merge_skipped(self, unmerged) -> None:
        """Say that the step somebody ticked did not happen, and why.

        It used to end on "export finished" with the reason buried in the log
        pane above -- which is how a merge that had refused to lose four
        libraries' masking data looked like a merge that had simply not run.
        """
        language = self.language
        headline = tr("merge_not_done", language)
        self.export_view.appendPlainText("")
        self.export_view.appendPlainText(headline)
        if unmerged.reason == "one":
            said = tr("merge_only_one", language)
        elif unmerged.reason == "masks":
            said = tr("merge_masks_refused", language).format(
                n=len(unmerged.losing), k=unmerged.keeping
            )
            for photo in unmerged.losing[:20]:
                self.export_view.appendPlainText(
                    "    {f:<32} {l}".format(f=photo.file_name[:32], l=photo.library)
                )
        else:
            said = unmerged.message
        self.export_view.appendPlainText(said)
        self.say(headline + " " + said)
        if unmerged.reason != "masks":
            QMessageBox.information(self, METASEARCH_NAME, headline + "\n\n" + said)
            return
        answer = QMessageBox.question(
            self,
            METASEARCH_NAME,
            tr("merge_masks_question", language).format(
                n=len(unmerged.losing),
                k=unmerged.keeping,
                t=unmerged.target.name,
                m=unmerged.keeping_bytes / 1e6,
            ),
            QMessageBox.Yes | QMessageBox.Cancel,
            QMessageBox.Cancel,
        )
        if answer != QMessageBox.Yes:
            self.export_view.appendPlainText(tr("merge_masks_declined", language))
            return
        self._busy(True, tr("working", language))
        worker = MergeWorker(
            unmerged.sources,
            unmerged.target,
            with_data=self.with_data_check.isChecked(),
            accept_mask_loss=True,
        )
        worker.progress.connect(self.export_view.appendPlainText)
        worker.finished.connect(self._merge_finished)
        worker.failed.connect(self._failed)
        self._start(worker)

    def _merge_finished(self, merged) -> None:
        self._busy(False)
        self._merge_done(merged)

    def _merge_done(self, merged) -> None:
        self.export_view.appendPlainText("")
        self.export_view.appendPlainText(
            tr("merge_done", self.language).format(
                n=self._n(merged.photographs), t=merged.target.name
            )
        )
        for name, contributed in merged.contributed:
            self.export_view.appendPlainText(
                "    {n:<38} {c}".format(n=name[:38], c=self._n(contributed))
            )
        if merged.data_bytes:
            self.export_view.appendPlainText(
                tr("merge_masks", self.language).format(
                    m=merged.data_bytes / 1e6, s=merged.sources[0].name
                )
            )
        if merged.masks_left_behind:
            lost = [photo for photo in merged.masks_left_behind if photo.ai]
            self.export_view.appendPlainText("")
            self.export_view.appendPlainText(
                tr("masks_left_behind", self.language).format(
                    n=len(lost), o=len(merged.masks_left_behind) - len(lost)
                )
            )
            for photo in merged.masks_left_behind[:20]:
                self.export_view.appendPlainText(
                    "    {m} {f:<30} {l}".format(
                        m="!" if photo.ai else " ", f=photo.file_name[:30], l=photo.library
                    )
                )
            if len(merged.masks_left_behind) > 20:
                self.export_view.appendPlainText("    …")
            if merged.masks_report is not None:
                self.export_view.appendPlainText(
                    tr("masks_report", self.language).format(p=merged.masks_report.name)
                )
        self.export_view.appendPlainText(tr("merge_open_it", self.language))
        self.say(
            tr("merge_done", self.language).format(
                n=self._n(merged.photographs), t=merged.target.name
            )
        )
        # The masks that did not come along are not gone: Lightroom computes
        # them again on request, which Andreas confirmed on the merged catalog.
        # Said here, where it is needed, rather than left to be found.
        lost = [photo for photo in merged.masks_left_behind if photo.ai]
        if lost:
            self.show_recompute_guide(merged, len(lost))
        self.offer_to_save_settings()

    def show_recompute_guide(self, merged=None, count: int = 0) -> None:
        """How to have Lightroom compute AI masks again, step by step."""
        language = self.language
        if merged is not None:
            lead = tr("recompute_after_merge", language).format(
                n=self._n(count), t=merged.target.name
            )
            if merged.masks_report is not None:
                lead += "\n\n" + tr("recompute_list", language).format(p=merged.masks_report.name)
        else:
            lead = tr("recompute_general", language)
        box = QMessageBox(self)
        box.setWindowTitle(tr("recompute_title", language))
        box.setIcon(QMessageBox.Information)
        box.setText(lead)
        box.setInformativeText(tr("recompute_steps", language))
        box.setStandardButtons(QMessageBox.Ok)
        box.exec()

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


def run(argv: Optional[list] = None, index_path: str = "") -> int:
    """Open the window on its own."""
    setup_logging(tag="lrms-gui")
    application = QApplication.instance() or QApplication(list(argv or sys.argv))
    theme.apply(application)
    # The stored preference, unless this start said otherwise. The window's
    # own default stays English so that a test constructing one is not at the
    # mercy of the machine it runs on.
    asked = "de" if "--lang=de" in (argv or sys.argv) else None
    window = MetaSearchWindow(language=preferred_language(asked), index_path=index_path)
    # Set on the application, not only the window: that is what the macOS Dock
    # and the Windows task bar read.
    application.setWindowIcon(window.windowIcon())
    window.show()
    if QGuiApplication.instance() is application:
        return application.exec()
    return 0  # pragma: no cover - already inside another event loop
