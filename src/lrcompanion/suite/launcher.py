"""The launcher window: one tile per tool.

Deliberately plain. Its whole job is to say what the suite contains and get out
of the way -- and to have somewhere obvious to put the next tool, which is the
reason it exists at all rather than two separate commands.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

import sys
from typing import Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QAction, QColor, QGuiApplication, QIcon, QImage, QPainter, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ..gui import theme
from ..gui.theme import ColourMenu, mark_ink
from ..logging_setup import get_logger, setup_logging
from ..preferences import language as preferred_language
from ..preferences import set_language as remember_language
from ..resources import logo_for
from ..version import REVISION, SUITE_NAME, __build_date__
from . import TOOLS
from .i18n import tr

log = get_logger("suite.launcher")

#: How many tiles fit across before wrapping. Two reads comfortably at the
#: window's opening size and leaves the grid room to grow downwards.
COLUMNS = 2


def tinted(family: str, size: int, colour: QColor) -> QPixmap:
    """A cut of the mark in *colour*, so it reads in either theme."""
    from PySide6.QtCore import QByteArray, QRectF
    from PySide6.QtSvg import QSvgRenderer

    text = logo_for(size, family).read_text(encoding="utf-8")
    text = text.replace("currentColor", colour.name(QColor.HexRgb))
    renderer = QSvgRenderer(QByteArray(text.encode("utf-8")))
    image = QImage(size, size, QImage.Format_ARGB32)
    image.fill(Qt.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.Antialiasing, True)
    renderer.render(painter, QRectF(0, 0, size, size))
    painter.end()
    return QPixmap.fromImage(image)


class Tile(QFrame):
    """One tool, offered.

    The whole tile opens it, not only the button: a card with a name, a mark
    and a description reads as something to click, and clicking it did nothing
    until r43.0.0. The button stays -- it is what says *what* the click will do,
    and what a keyboard reaches.
    """

    #: Emitted when the tile itself is clicked, button aside.
    clicked = Signal()

    def __init__(self, tool, language: str, parent=None):
        super().__init__(parent)
        self.tool = tool
        self.language = language
        self.setFrameShape(QFrame.StyledPanel)
        # A minimum *width* so the wrapping is predictable, and no minimum
        # height at all: a fixed 190 px was what cut the fourth tool's
        # description off after two and a half of its three lines. The tile is
        # as tall as what is in it.
        self.setMinimumWidth(300)
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.MinimumExpanding)

        column = QVBoxLayout(self)
        head = QHBoxLayout()
        self.mark = QLabel()
        self.mark.setPixmap(tinted(tool.family, 48, mark_ink(self)))
        head.addWidget(self.mark)
        self.name = QLabel("<b>{n}</b>".format(n=tool.name))
        self.name.setTextFormat(Qt.RichText)
        head.addWidget(self.name, 1)
        column.addLayout(head)

        self.what = QLabel()
        self.what.setWordWrap(True)
        # A wrapped label reports the height of one line until it is asked for
        # a height at a given width, so it is asked -- see `retranslate`.
        self.what.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.MinimumExpanding)
        self.what.setAlignment(Qt.AlignTop)
        column.addWidget(self.what, 1)

        self.hint = QLabel()
        self.hint.setEnabled(False)
        column.addWidget(self.hint)

        self.open_button = QPushButton()
        column.addWidget(self.open_button, 0, Qt.AlignLeft)
        # The pointer says the tile is clickable before it is clicked.
        self.setCursor(Qt.PointingHandCursor)
        for passive in (self.mark, self.name, self.what, self.hint):
            passive.setCursor(Qt.PointingHandCursor)
        self.retranslate(language)

    def retranslate(self, language: str) -> None:
        self.language = language
        self.what.setText(tr("{k}_what".format(k=self.tool.key), language))
        self.hint.setText(tr("or_type", language).format(c=self.tool.command))
        self.open_button.setText(tr("open", language))
        self._fit_description()

    def _fit_description(self) -> None:
        """Give the description the height its text actually needs.

        Qt asks a wrapped label for a height *for a width* and the label is
        happy to answer -- but only if somebody asks. Left alone it reports
        one line, the layout believes it, and the rest is simply not drawn.
        """
        width = max(self.what.width(), self.minimumWidth() - 40)
        self.what.setMinimumHeight(self.what.heightForWidth(width))

    def changeEvent(self, event) -> None:  # noqa: N802 - Qt naming
        """Re-tint the tool's mark when the colours change under the tile."""
        from PySide6.QtCore import QEvent

        super().changeEvent(event)
        changed = (QEvent.PaletteChange, QEvent.ApplicationPaletteChange)
        if event.type() in changed and hasattr(self, "mark"):
            self.mark.setPixmap(tinted(self.tool.family, 48, mark_ink(self)))

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802 - Qt naming
        """A left click anywhere on the tile opens the tool.

        On release rather than on press, so that a click begun on the tile and
        carried off it does nothing -- the same as a button.
        """
        super().mouseReleaseEvent(event)
        if event.button() == Qt.LeftButton and self.rect().contains(event.position().toPoint()):
            self.clicked.emit()

    def resizeEvent(self, event) -> None:  # noqa: N802 - Qt naming
        super().resizeEvent(event)
        # The width changes as the window does, and so does the number of
        # lines the text needs.
        self._fit_description()


class ComingTile(QFrame):
    """The empty place, which is a promise rather than a gap."""

    def __init__(self, language: str, parent=None):
        super().__init__(parent)
        self.setFrameShape(QFrame.StyledPanel)
        self.setMinimumSize(300, 190)
        self.setEnabled(False)
        column = QVBoxLayout(self)
        self.name = QLabel()
        self.what = QLabel()
        self.what.setWordWrap(True)
        column.addWidget(self.name)
        column.addWidget(self.what, 1)
        self.retranslate(language)

    def retranslate(self, language: str) -> None:
        self.name.setText("<b>{t}</b>".format(t=tr("more", language)))
        self.name.setTextFormat(Qt.RichText)
        self.what.setText(tr("more_what", language))


class Launcher(QMainWindow):
    """What the suite is, and a way into each part of it."""

    def __init__(self, language: str = "en"):
        super().__init__()
        self.language = language
        self.windows: list = []
        self.tiles: list = []
        self._build()
        self._retranslate()
        self.resize(720, 520)
        self.setWindowIcon(self._icon())

    def _icon(self) -> QIcon:
        icon = QIcon()
        colour = mark_ink(self)
        for size in (16, 24, 32, 64, 128, 256):
            icon.addPixmap(tinted("suite", size, colour))
        return icon

    def _build(self) -> None:
        central = QWidget()
        outer = QVBoxLayout(central)

        head = QHBoxLayout()
        self.mark = QLabel()
        self.mark.setPixmap(tinted("suite", 52, mark_ink(self)))
        head.addWidget(self.mark)
        column = QVBoxLayout()
        self.title = QLabel("<b>{n}</b>".format(n=SUITE_NAME))
        self.title.setTextFormat(Qt.RichText)
        self.purpose = QLabel()
        self.purpose.setWordWrap(True)
        name_row = QHBoxLayout()
        name_row.setContentsMargins(0, 0, 0, 0)
        name_row.setSpacing(8)
        name_row.addWidget(self.title)
        self.revision_label = QLabel(REVISION)
        self.revision_label.setEnabled(False)
        self.revision_label.setToolTip(
            "{s} {r} - build {d}".format(s=SUITE_NAME, r=REVISION, d=__build_date__)
        )
        name_row.addWidget(self.revision_label)
        name_row.addStretch(1)
        column.addLayout(name_row)
        column.addWidget(self.purpose)
        head.addLayout(column, 1)
        outer.addLayout(head)

        grid = QGridLayout()
        grid.setSpacing(14)
        for position, tool in enumerate(TOOLS):
            tile = Tile(tool, self.language)
            opener = self._opener(tool)
            tile.open_button.clicked.connect(opener)
            tile.clicked.connect(opener)
            self.tiles.append(tile)
            grid.addWidget(tile, position // COLUMNS, position % COLUMNS)
        self.coming = ComingTile(self.language)
        grid.addWidget(self.coming, len(TOOLS) // COLUMNS, len(TOOLS) % COLUMNS)
        outer.addLayout(grid, 1)

        self.setCentralWidget(central)
        self.statusBar().showMessage(
            "{n} {r} - build {d}".format(n=SUITE_NAME, r=REVISION, d=__build_date__)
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

    def _opener(self, tool):
        """A bound callable per tool, so the tile knows what it opens.

        A lambda capturing the loop variable would give every tile the last
        tool -- the classic late-binding trap, and one nobody notices until
        there are three tiles.
        """

        def open_it() -> None:
            self.open_tool(tool.key)

        return open_it

    def open_tool(self, key: str) -> None:
        """Open a tool's window, keeping a reference so it is not collected.

        The window is named by the tool itself. This used to be a chain of
        ``elif key ==`` here, which fell out of step with ``TOOLS`` the moment
        a fourth tool was added: its tile did nothing when clicked, and said
        nothing either, because the chain ended in a bare ``return``.
        """
        import importlib

        wanted = next((tool for tool in TOOLS if tool.key == key), None)
        if wanted is None or not wanted.window:
            log.error("No window is named for %s", key)
            QMessageBox.warning(self, SUITE_NAME, tr("cannot_open", self.language).format(n=key))
            return
        module_name, _, class_name = wanted.window.partition(":")
        try:
            window = getattr(importlib.import_module(module_name), class_name)(
                language=self.language
            )
        except ImportError as exc:
            log.warning("Cannot open %s: %s", key, exc)
            QMessageBox.warning(self, SUITE_NAME, tr("needs_gui", self.language))
            return
        except Exception as exc:  # noqa: BLE001 - a tile that does nothing is worse
            log.error("Opening %s failed: %s", key, exc)
            QMessageBox.warning(self, SUITE_NAME, tr("cannot_open", self.language).format(n=key))
            return
        # Without this the window is garbage collected the moment this method
        # returns, and it vanishes as soon as it appears.
        self.windows.append(window)
        window.show()
        window.raise_()

    def _retranslate(self) -> None:
        language = self.language
        self.setWindowTitle(SUITE_NAME)
        self.purpose.setText(tr("purpose", language))
        for tile in self.tiles:
            tile.retranslate(language)
        self.coming.retranslate(language)
        self.actions_menu.setTitle(tr("menu_actions", language))
        self.language_action.setText(tr("language", language))
        self.colour_menu.retranslate(language)
        self.about_action.setText(tr("about", language))

    def changeEvent(self, event) -> None:  # noqa: N802 - Qt naming
        """Re-tint when the colours change, whoever changed them."""
        from PySide6.QtCore import QEvent

        super().changeEvent(event)
        if event.type() in (QEvent.PaletteChange, QEvent.ApplicationPaletteChange):
            self._recolour()

    def _recolour(self) -> None:
        """The mark and the icon, which were tinted when they were made.

        The tiles look after their own marks; a window that repainted its
        children would be doing their work and would miss the next one added.
        """
        if hasattr(self, "mark"):
            self.mark.setPixmap(tinted("suite", 52, mark_ink(self)))
        self.setWindowIcon(self._icon())

    def toggle_language(self) -> None:
        self.language = "de" if self.language == "en" else "en"
        remember_language(self.language)
        self._retranslate()

    def show_about(self) -> None:
        QMessageBox.information(
            self,
            SUITE_NAME,
            "{n} {r}\nbuild {d}\n\n{p}".format(
                n=SUITE_NAME, r=REVISION, d=__build_date__, p=tr("purpose", self.language)
            ),
        )


def run(argv: Optional[list] = None) -> int:
    setup_logging(tag="lrcs")
    arguments = list(argv if argv is not None else sys.argv)
    application = QApplication.instance() or QApplication(arguments)
    theme.apply(application)
    asked = "de" if any(a in ("--lang=de", "de") for a in arguments) else None
    window = Launcher(language=preferred_language(asked))
    # Set on the application, not only the window: that is what the macOS Dock
    # and the Windows task bar read.
    application.setWindowIcon(window.windowIcon())
    window.show()
    if QGuiApplication.instance() is application:
        return application.exec()
    return 0  # pragma: no cover - already inside another event loop
