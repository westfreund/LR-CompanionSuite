"""The LR-LinkRepair window.

One page, not a wizard: choose a drive, see what its libraries would be
repointed to, apply what was proven. There is deliberately no way to select
a target without seeing the drive's own backup mark first -- the whole
point of O-34 is that a backup drive is left alone unless the operator says
otherwise.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

import sys
from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QColor, QGuiApplication, QIcon, QImage, QPainter, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ...gui import theme
from ...gui.menus import Reveal
from ...gui.theme import ColourMenu, mark_ink
from ...gui.workers import run_in_thread, wait_for_threads
from ...logging_setup import get_logger, setup_logging
from ...preferences import language as preferred_language
from ...preferences import set_language as remember_language
from ...resources import logo_for
from ...version import LINKREPAIR_NAME, REVISION, SUITE_NAME, __build_date__
from .. import default_journal_dir
from ..plan import LinkRepairPlan
from .i18n import tr
from .workers import ApplyWorker, DrivesWorker, PlanWorker

log = get_logger("linkrepair.gui")

COLUMNS = ("col_catalog", "col_was", "col_proposed", "col_proof", "col_status")


class LinkRepairWindow(QMainWindow):
    """Mending links, one drive at a time."""

    def __init__(self, language: str = "en", index_path: str = ""):
        super().__init__()
        self.language = language
        self.index_path = index_path
        self.threads: list = []
        self.volumes: list = []
        self.plan: Optional[LinkRepairPlan] = None
        self._build()
        self._retranslate()
        self.resize(820, 560)
        self.setWindowIcon(self._icon())
        self._load_drives()

    # -- construction -----------------------------------------------------

    def _icon(self) -> QIcon:
        icon = QIcon()
        for size in (16, 24, 32, 64, 128, 256):
            icon.addPixmap(self._tinted(size))
        return icon

    def _tinted(self, size: int) -> QPixmap:
        from PySide6.QtCore import QByteArray, QRectF
        from PySide6.QtSvg import QSvgRenderer

        colour = mark_ink(self)
        text = logo_for(size, "linkrepair").read_text(encoding="utf-8")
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
        title = QLabel("<b>{n}</b>".format(n=LINKREPAIR_NAME))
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

    def _drive_row(self) -> QWidget:
        holder = QWidget()
        row = QHBoxLayout(holder)
        row.setContentsMargins(0, 0, 0, 0)
        self.drive_label = QLabel()
        row.addWidget(self.drive_label)
        self.drive_combo = QComboBox()
        self.drive_combo.setMinimumWidth(280)
        self.drive_combo.currentIndexChanged.connect(self._drive_selected)
        row.addWidget(self.drive_combo, 1)
        self.backup_check = QCheckBox()
        self.backup_check.toggled.connect(self._backup_toggled)
        row.addWidget(self.backup_check)
        self.refresh_button = QPushButton()
        self.refresh_button.clicked.connect(self._load_drives)
        row.addWidget(self.refresh_button)
        return holder

    def _candidate_at(self, position) -> dict:
        """The catalog on this row, and where its photographs are said to be."""
        item = self.table.itemAt(position)
        candidates = self.plan.candidates if self.plan else ()
        if item is None or item.row() >= len(candidates):
            return {}
        candidate = candidates[item.row()]
        return {"library": candidate.catalog_path, "folder": candidate.proposed or candidate.was}

    def _table(self) -> QTableWidget:
        table = QTableWidget(0, len(COLUMNS))
        table.setEditTriggers(QTableWidget.NoEditTriggers)
        table.setSelectionBehavior(QTableWidget.SelectRows)
        # The catalog whose link is broken, and the folder it should point at
        # -- both a right click away (r43.0.0).
        Reveal(table, self._candidate_at, self.language, self)
        table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        return table

    def _actions(self) -> QWidget:
        holder = QWidget()
        row = QHBoxLayout(holder)
        row.setContentsMargins(0, 0, 0, 0)
        self.plan_button = QPushButton()
        self.plan_button.clicked.connect(self._compute_plan)
        row.addWidget(self.plan_button)
        self.apply_button = QPushButton()
        self.apply_button.setEnabled(False)
        self.apply_button.clicked.connect(self._apply)
        row.addWidget(self.apply_button)
        row.addStretch(1)
        return holder

    def _build(self) -> None:
        central = QWidget()
        outer = QVBoxLayout(central)
        outer.addWidget(self._masthead())

        self.explain_label = QLabel()
        self.explain_label.setWordWrap(True)
        self.explain_label.setEnabled(False)  # muted, it is help text not a status
        outer.addWidget(self.explain_label)

        outer.addWidget(self._drive_row())

        self.table = self._table()
        outer.addWidget(self.table, 1)
        outer.addWidget(self._actions())

        self.log_view = QPlainTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setMaximumHeight(120)
        outer.addWidget(self.log_view)

        self.setCentralWidget(central)
        self.statusBar().showMessage(
            "{s} · {n} {r} - build {d}".format(
                s=SUITE_NAME, n=LINKREPAIR_NAME, r=REVISION, d=__build_date__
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
        self.setWindowTitle(LINKREPAIR_NAME)
        self.purpose_label.setText(tr("purpose", language))
        self.explain_label.setText(tr("explain", language))
        self.drive_label.setText(tr("drive_label", language))
        self.backup_check.setText(tr("backup_check", language))
        self.refresh_button.setText(tr("refresh", language))
        self.plan_button.setText(tr("plan_button", language))
        self.apply_button.setText(tr("apply_button", language))
        self.table.setHorizontalHeaderLabels([tr(key, language) for key in COLUMNS])
        proof_column = COLUMNS.index("col_proof")
        self.table.horizontalHeaderItem(proof_column).setToolTip(tr("col_proof_tip", language))
        self.actions_menu.setTitle(tr("menu_actions", language))
        self.language_action.setText(tr("language", language))
        self.colour_menu.retranslate(language)
        self.about_action.setText(tr("about", language))

    def toggle_language(self) -> None:
        self.language = "de" if self.language == "en" else "en"
        remember_language(self.language)
        self._retranslate()

    def show_about(self) -> None:
        QMessageBox.information(
            self,
            LINKREPAIR_NAME,
            "{n} {r}\nbuild {d}\n\n{p}".format(
                n=LINKREPAIR_NAME, r=REVISION, d=__build_date__, p=tr("purpose", self.language)
            ),
        )

    # -- logging ------------------------------------------------------------

    def _log(self, message: str) -> None:
        self.log_view.appendPlainText(message)

    def _start(self, worker) -> None:
        run_in_thread(worker, self.threads)

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt naming
        wait_for_threads(self.threads)
        super().closeEvent(event)

    # -- drives ---------------------------------------------------------

    def _load_drives(self) -> None:
        worker = DrivesWorker(self.index_path)
        worker.finished.connect(self._drives_loaded)
        worker.failed.connect(self._log)
        self._start(worker)

    def _drives_loaded(self, volumes) -> None:
        self.volumes = list(volumes)
        self.drive_combo.blockSignals(True)
        self.drive_combo.clear()
        for volume in self.volumes:
            mark = (
                " [{b}]".format(b=tr("backup_check", self.language).split(" ")[0])
                if volume.is_backup
                else ""
            )
            self.drive_combo.addItem("{l}{m}".format(l=volume.label or volume.identity, m=mark))
        self.drive_combo.blockSignals(False)
        if not self.volumes:
            self._log(tr("no_drives", self.language))
        else:
            self._drive_selected(0)

    def _current_volume(self):
        index = self.drive_combo.currentIndex()
        if 0 <= index < len(self.volumes):
            return self.volumes[index]
        return None

    def _drive_selected(self, _index: int) -> None:
        volume = self._current_volume()
        self.backup_check.blockSignals(True)
        self.backup_check.setChecked(bool(volume and volume.is_backup))
        self.backup_check.blockSignals(False)

    def _backup_toggled(self, checked: bool) -> None:
        volume = self._current_volume()
        if volume is None:
            return
        from ...metasearch.store import Index

        with Index.open(self.index_path or None, create=False) as index:
            index.mark_backup(volume.identity, is_backup=checked)
            index.db.commit()
        self.volumes[self.drive_combo.currentIndex()] = volume._replace(is_backup=checked)

    # -- plan / apply -----------------------------------------------------

    def _compute_plan(self) -> None:
        volume = self._current_volume()
        if volume is None:
            return
        self.plan = None
        self.apply_button.setEnabled(False)
        self.table.setRowCount(0)
        worker = PlanWorker(self.index_path, volume.identity)
        worker.finished.connect(self._plan_ready)
        worker.failed.connect(self._log)
        self._start(worker)

    def _plan_ready(self, plan: LinkRepairPlan) -> None:
        self.plan = plan
        for warning in plan.warnings:
            self._log("! {w}".format(w=warning))
        if not plan.candidates:
            self._log(tr("nothing_to_plan", self.language))
        self.table.setRowCount(len(plan.candidates))
        for row, candidate in enumerate(plan.candidates):
            proof = (
                tr("proof_matched", self.language).format(n=candidate.checked)
                if candidate.proven
                else tr("proof_none", self.language)
            )
            values = (
                candidate.catalog_name,
                candidate.was,
                candidate.proposed or "",
                proof,
                tr("status_proven" if candidate.proven else "status_unproven", self.language),
            )
            for column, value in enumerate(values):
                cell = QTableWidgetItem(value)
                if column == 0:
                    cell.setData(Qt.UserRole, candidate.catalog_path)
                    cell.setToolTip(candidate.catalog_path)
                self.table.setItem(row, column, cell)
        self.apply_button.setEnabled(bool(plan.actionable))

    def _apply(self) -> None:
        if not self.plan or not self.plan.actionable:
            return
        answer = QMessageBox.question(
            self,
            LINKREPAIR_NAME,
            tr("confirm_apply", self.language).format(n=len(self.plan.actionable)),
        )
        if answer != QMessageBox.Yes:
            return
        self.apply_button.setEnabled(False)
        worker = ApplyWorker(self.plan, str(default_journal_dir()))
        worker.finished.connect(self._applied)
        worker.failed.connect(self._log)
        self._start(worker)

    def _applied(self, result) -> None:
        for relinked in result.relinked:
            self._log(
                "  {c}  root {r} -> {n}".format(
                    c=relinked.catalog_path, r=relinked.root_id, n=relinked.now
                )
            )
        for error in result.errors:
            self._log("! {e}".format(e=error))
        self._log(
            tr("apply_done", self.language).format(
                n=len(result.relinked), p=str(default_journal_dir())
            )
        )
        self._compute_plan()


def run(argv=None, language: str = "", index_path: str = "") -> int:
    setup_logging(tag="lrlink")
    arguments = list(argv if argv is not None else sys.argv)
    application = QApplication.instance() or QApplication(arguments)
    theme.apply(application)
    window = LinkRepairWindow(language=preferred_language(language), index_path=index_path)
    # Set on the application, not only the window: that is what the macOS Dock
    # and the Windows task bar read.
    application.setWindowIcon(window.windowIcon())
    window.show()
    if QGuiApplication.instance() is application:
        return application.exec()
    return 0
