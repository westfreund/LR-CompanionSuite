"""The LR-CheckVersion window.

One page: where to look, what was found, and what is in the library that is
selected. The only action is the one at the bottom, and it hands a library to
Lightroom rather than doing anything to it.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import List, Optional

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QColor, QGuiApplication, QIcon, QImage, QPainter, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ...gui import theme
from ...gui.menus import Reveal
from ...gui.theme import ColourMenu, mark_ink
from ...logging_setup import get_logger, setup_logging
from ...metasearch.store import Index
from ...preferences import language as preferred_language
from ...preferences import set_language as remember_language
from ...resources import logo_for
from ...version import CHECKVERSION_NAME, REVISION, SUITE_NAME, __build_date__
from .. import CheckVersionError
from ..inspect import (
    HEALTH_CHECKS,
    Report,
    behind,
    findings,
    from_index,
    look_over,
    open_in_lightroom,
    reference_version,
    totals,
)
from .i18n import tr

log = get_logger("checkversion.gui")

COLUMNS = ("col_name", "col_version", "col_photos", "col_folders", "col_drive", "col_notes")


class CheckVersionWindow(QMainWindow):
    """What state every library is in."""

    def __init__(self, language: str = "en", index_path: str = ""):
        super().__init__()
        self.language = language
        self.index_path = index_path
        self.reports: List[Report] = []
        self.reference = ""
        self._build()
        self._retranslate()
        self.resize(980, 720)
        self.setWindowIcon(self._icon())

    # -- construction ---------------------------------------------------

    def _icon(self) -> QIcon:
        icon = QIcon()
        for size in (16, 24, 32, 64, 128, 256):
            icon.addPixmap(self._tinted(size))
        return icon

    def _tinted(self, size: int) -> QPixmap:
        from PySide6.QtCore import QByteArray, QRectF
        from PySide6.QtSvg import QSvgRenderer

        colour = mark_ink(self)
        text = logo_for(size, "checkversion").read_text(encoding="utf-8")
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
        title = QLabel("<b>{n}</b>".format(n=CHECKVERSION_NAME))
        title.setTextFormat(Qt.RichText)
        name_row = QHBoxLayout()
        name_row.setContentsMargins(0, 0, 0, 0)
        name_row.setSpacing(8)
        name_row.addWidget(title)
        self.revision_label = QLabel(REVISION)
        self.revision_label.setEnabled(False)
        name_row.addWidget(self.revision_label)
        name_row.addStretch(1)
        column.addLayout(name_row)
        self.purpose_label = QLabel()
        self.purpose_label.setWordWrap(True)
        column.addWidget(self.purpose_label)
        row.addLayout(column, 1)
        return holder

    def _build(self) -> None:
        central = QWidget()
        outer = QVBoxLayout(central)
        outer.addWidget(self._masthead())

        source_row = QHBoxLayout()
        self.source_label = QLabel()
        self.source_combo = QComboBox()
        self.source_combo.currentIndexChanged.connect(self._source_changed)
        self.folder_edit = QLineEdit()
        self.folder_edit.setEnabled(False)
        self.browse_button = QPushButton()
        self.browse_button.setEnabled(False)
        self.browse_button.clicked.connect(self.pick_folder)
        self.look_button = QPushButton()
        self.look_button.clicked.connect(self.do_look)
        # O-18: asked for rather than always done, because one of the checks
        # goes to the disk and a drive full of libraries would make it wait.
        self.health_check = QCheckBox()
        source_row.addWidget(self.source_label)
        source_row.addWidget(self.source_combo)
        source_row.addWidget(self.folder_edit, 1)
        source_row.addWidget(self.browse_button)
        source_row.addWidget(self.health_check)
        source_row.addWidget(self.look_button)
        outer.addLayout(source_row)

        self.summary_label = QLabel()
        self.summary_label.setWordWrap(True)
        outer.addWidget(self.summary_label)

        self.table = QTableWidget(0, len(COLUMNS))
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        # Right-click a library to open it, or to see where it lies (r43.0.0).
        # Every row already carries its path, for the statistics below.
        Reveal(self.table, self._library_at, self.language, self)
        self.table.setSelectionMode(QTableWidget.SingleSelection)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.itemSelectionChanged.connect(self._show_statistics)
        header = self.table.horizontalHeader()
        for index in range(len(COLUMNS)):
            header.setSectionResizeMode(index, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(len(COLUMNS) - 1, QHeaderView.Stretch)
        outer.addWidget(self.table, 1)

        self.statistics_title = QLabel()
        outer.addWidget(self.statistics_title)
        self.statistics_label = QLabel()
        self.statistics_label.setWordWrap(True)
        self.statistics_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        outer.addWidget(self.statistics_label)

        actions = QHBoxLayout()
        self.upgrade_button = QPushButton()
        self.upgrade_button.clicked.connect(self.do_upgrade)
        actions.addWidget(self.upgrade_button)
        actions.addStretch(1)
        outer.addLayout(actions)

        self.setCentralWidget(central)
        self.statusBar().showMessage(
            "{s} · {n} {r} - build {d}".format(
                s=SUITE_NAME, n=CHECKVERSION_NAME, r=REVISION, d=__build_date__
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

    # -- language -------------------------------------------------------

    def _retranslate(self) -> None:
        language = self.language
        self.setWindowTitle("{s} · {t}".format(s=SUITE_NAME, t=tr("window_title", language)))
        self.purpose_label.setText(tr("purpose", language))
        self.source_label.setText(tr("source", language))
        current = self.source_combo.currentIndex()
        self.source_combo.blockSignals(True)
        self.source_combo.clear()
        self.source_combo.addItem(tr("source_index", language))
        self.source_combo.addItem(tr("source_folder", language))
        self.source_combo.setCurrentIndex(max(current, 0))
        self.source_combo.blockSignals(False)
        self.browse_button.setText(tr("browse", language))
        self.look_button.setText(tr("look", language))
        self.health_check.setText(tr("health", language))
        self.health_check.setToolTip(tr("health_hint", language))
        self.statistics_title.setText("<b>{t}</b>".format(t=tr("statistics", language)))
        self.upgrade_button.setText(tr("upgrade", language))
        self.table.setHorizontalHeaderLabels([tr(key, language) for key in COLUMNS])
        self.actions_menu.setTitle(tr("menu_actions", language))
        self.language_action.setText(tr("language", language))
        self.colour_menu.retranslate(language)
        self.about_action.setText(tr("about", language))
        if self.reports:
            self._fill()
        else:
            self.statistics_label.setText(tr("pick_a_library", language))

    def toggle_language(self) -> None:
        self.language = "de" if self.language == "en" else "en"
        remember_language(self.language)
        self._retranslate()

    def show_about(self) -> None:
        QMessageBox.information(
            self,
            CHECKVERSION_NAME,
            "{s}\n{n} {r}\nbuild {d}\n\n{p}".format(
                s=SUITE_NAME,
                n=CHECKVERSION_NAME,
                r=REVISION,
                d=__build_date__,
                p=tr("purpose", self.language),
            ),
        )

    # -- looking --------------------------------------------------------

    def _source_changed(self) -> None:
        by_folder = self.source_combo.currentIndex() == 1
        self.folder_edit.setEnabled(by_folder)
        self.browse_button.setEnabled(by_folder)

    def pick_folder(self) -> None:
        directory = QFileDialog.getExistingDirectory(
            self, tr("source_folder", self.language), str(Path.home())
        )
        if directory:
            self.folder_edit.setText(directory)

    def do_look(self) -> None:
        self.statusBar().showMessage(tr("working", self.language))
        QApplication.processEvents()
        try:
            if self.source_combo.currentIndex() == 1:
                where = self.folder_edit.text().strip()
                if not where:
                    self.pick_folder()
                    where = self.folder_edit.text().strip()
                    if not where:
                        return
                self.reports = look_over([where], health=self.health_check.isChecked())
            else:
                with Index.open(self.index_path or None, create=False) as index:
                    self.reports = from_index(index, health=self.health_check.isChecked())
        except Exception as exc:  # noqa: BLE001 - shown in the window
            log.info("Nothing to look at: %s", exc)
            self.reports = []
            QMessageBox.information(self, CHECKVERSION_NAME, tr("no_index", self.language))
        finally:
            self.statusBar().showMessage(
                "{s} · {n} {r} - build {d}".format(
                    s=SUITE_NAME, n=CHECKVERSION_NAME, r=REVISION, d=__build_date__
                )
            )
        if not self.reports:
            self.summary_label.setText(tr("nothing_found", self.language))
            self.table.setRowCount(0)
            return
        self.reference = reference_version(self.reports)
        self._fill()

    def _fill(self) -> None:
        language = self.language
        summary = totals(self.reports)
        self.summary_label.setText(
            tr("summary", language).format(
                n=summary["libraries"],
                p=self._n(summary["photographs"]),
                f=self._n(summary["folders"]),
                b=summary["behind"],
            )
            + "  "
            + tr("reference", language).format(v=self.reference or "?")
        )
        stale = [r for r in self.reports if "index_behind" in findings(r, self.reference)]
        if stale:
            self.summary_label.setText(
                self.summary_label.text()
                + "\n"
                + tr("index_behind_hint", language).format(n=len(stale))
            )
        ordered = sorted(self.reports, key=lambda r: (r.version, r.name))
        self.table.setRowCount(len(ordered))
        for row, report in enumerate(ordered):
            notes = ", ".join(
                tr("note_{n}".format(n=note), language) for note in findings(report, self.reference)
            )
            for column, value in enumerate(
                [
                    report.name,
                    report.version or "?",
                    self._n(report.counts.photographs),
                    self._n(report.counts.folders),
                    report.drive,
                    notes,
                ]
            ):
                item = QTableWidgetItem(str(value))
                item.setData(Qt.UserRole, str(report.path))
                self.table.setItem(row, column, item)
        self.table.resizeColumnsToContents()
        if ordered:
            self.table.selectRow(0)
        # Looking again with the same row selected changes no selection, so
        # nothing below would be redrawn -- and the panel would still say the
        # health was not checked when it just had been.
        self._show_statistics()

    def _library_at(self, position) -> dict:
        item = self.table.itemAt(position)
        if item is None:
            return {}
        first = self.table.item(item.row(), 0)
        path = first.data(Qt.UserRole) if first is not None else None
        return {"library": path, "folder": str(Path(str(path)).parent)} if path else {}

    def _selected(self) -> Optional[Report]:
        rows = {item.row() for item in self.table.selectedItems()}
        if not rows:
            return None
        item = self.table.item(sorted(rows)[0], 0)
        if item is None:
            return None
        wanted = str(item.data(Qt.UserRole))
        for report in self.reports:
            if str(report.path) == wanted:
                return report
        return None

    def _show_statistics(self) -> None:
        report = self._selected()
        if report is None:
            self.statistics_label.setText(tr("pick_a_library", self.language))
            return
        counts = report.counts
        lines = []
        if counts.knows_flags:
            lines.append(
                tr("stat_flags", self.language).format(
                    p=self._n(counts.picked),
                    r=self._n(counts.rejected),
                    u=self._n(counts.unflagged),
                    e=self._n(counts.edited),
                )
            )
        else:
            lines.append(tr("stat_flags_unknown", self.language))
        lines.append(
            tr("stat_stars", self.language).format(s="  ".join(self._n(n) for n in counts.stars))
        )
        lines.append(
            tr("stat_colours", self.language).format(
                c=", ".join(
                    "{n} {c}".format(n=name, c=self._n(count)) for name, count in counts.colours
                )
                or tr("stat_none", self.language)
            )
        )
        if counts.virtual_copies:
            lines.append(tr("stat_copies", self.language).format(n=self._n(counts.virtual_copies)))
        if report.mask_bytes:
            lines.append(tr("stat_masks", self.language).format(m=report.mask_bytes / 1e6))
        lines.append("")
        lines.append(tr("health_title", self.language) + ": " + self._say_health(report))
        self.statistics_label.setText("\n".join(lines))

    def _say_health(self, report: Report) -> str:
        """The O-18 findings for one library, or why there are none to show."""
        if report.health is None:
            return tr("health_off", self.language)
        said = [
            tr("health_{n}".format(n=name), self.language).format(
                n=self._n(getattr(report.health, name))
            )
            for name in HEALTH_CHECKS
            if getattr(report.health, name)
        ]
        return "\n  ".join([""] + said).strip() if said else tr("health_sound", self.language)

    def _n(self, number: int) -> str:
        grouped = "{n:,}".format(n=int(number))
        return grouped.replace(",", ".") if self.language == "de" else grouped

    # -- the one action -------------------------------------------------

    def do_upgrade(self) -> None:
        """Hand each outdated library to Lightroom, one at a time.

        Deliberately a loop of confirmations rather than one button that does
        everything: Lightroom asks its own question for each catalog, and that
        question is the operator's to answer.
        """
        older = behind(self.reports, self.reference)
        if not older:
            QMessageBox.information(self, CHECKVERSION_NAME, tr("upgrade_none", self.language))
            return
        listed = "\n".join(
            "  {n}  ({v})".format(n=report.name, v=report.version) for report in older
        )
        answer = QMessageBox.question(
            self,
            CHECKVERSION_NAME,
            tr("upgrade_confirm", self.language).format(
                n=len(older), v=self.reference, list=listed
            ),
            QMessageBox.Yes | QMessageBox.Cancel,
            QMessageBox.Cancel,
        )
        if answer != QMessageBox.Yes:
            return
        for number, report in enumerate(older, start=1):
            try:
                open_in_lightroom(report.path)
            except CheckVersionError as exc:
                QMessageBox.warning(self, CHECKVERSION_NAME, str(exc))
                continue
            if number == len(older):
                break
            carry_on = QMessageBox.question(
                self,
                CHECKVERSION_NAME,
                tr("upgrade_next", self.language).format(
                    n=report.name, done=number, total=len(older)
                ),
                QMessageBox.Yes | QMessageBox.Cancel,
                QMessageBox.Yes,
            )
            if carry_on != QMessageBox.Yes:
                QMessageBox.information(
                    self, CHECKVERSION_NAME, tr("upgrade_stopped", self.language)
                )
                return
        QMessageBox.information(self, CHECKVERSION_NAME, tr("upgrade_done", self.language))


def run(argv: Optional[list] = None, language: str = "", index_path: str = "") -> int:
    setup_logging(tag="lrcheck")
    application = QApplication.instance() or QApplication(list(argv or sys.argv))
    theme.apply(application)
    window = CheckVersionWindow(language=preferred_language(language), index_path=index_path)
    # Set on the application, not only the window: that is what the macOS Dock
    # and the Windows task bar read.
    application.setWindowIcon(window.windowIcon())
    window.show()
    if QGuiApplication.instance() is application:
        return application.exec()
    return 0  # pragma: no cover - already inside another event loop
