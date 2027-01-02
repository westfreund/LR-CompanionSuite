"""The line that says how the library is, and the box it becomes when it is not.

A library Lightroom has open is not read, so both pages are empty. Said in one
quiet line that reads as "everything is gone": the first person it happened to
thought the tool was broken. So whatever keeps a library from being used is
said in a coloured box, with a headline and what to do. No dialog: the window
looks again by itself, and a dialog would be one more thing to click away.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QStyle, QVBoxLayout

from ...gui.theme import level_ink


class Notice(QFrame):
    """One text; as a warning also a headline, a sign and a colour."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("notice")
        self.warning = False
        row = QHBoxLayout(self)
        self.sign = QLabel()
        row.addWidget(self.sign, 0, Qt.AlignTop)
        column = QVBoxLayout()
        self.headline = QLabel()
        self.headline.setWordWrap(True)
        font = self.headline.font()
        font.setBold(True)
        font.setPointSizeF(font.pointSizeF() * 1.15)
        self.headline.setFont(font)
        column.addWidget(self.headline)
        self.label = QLabel()
        self.label.setWordWrap(True)
        column.addWidget(self.label)
        row.addLayout(column, 1)
        for label in (self.headline, self.label):
            # Paths and messages are shown as they are, never as markup.
            label.setTextFormat(Qt.PlainText)
        self.say("")

    def say(self, text: str) -> None:
        """How things are; nothing to do about it."""
        self._show("", text)

    def warn(self, headline: str, text: str) -> None:
        self._show(headline, text)

    def _show(self, headline: str, text: str) -> None:
        self.warning = bool(headline)
        self.headline.setText(headline)
        self.label.setText(text)
        self.headline.setVisible(self.warning)
        self.sign.setVisible(self.warning)
        edge = 10 if self.warning else 0
        self.layout().setContentsMargins(edge, edge, edge, edge)
        self._paint()

    def _paint(self) -> None:
        if not self.warning:
            self.setStyleSheet("")
            return
        size = QSize(28, 28)
        sign = self.style().standardIcon(QStyle.SP_MessageBoxWarning)
        self.sign.setPixmap(sign.pixmap(size))
        # Asked of the window: the rule below changes this frame's own palette, and
        # its next answer would be the ink for the opposite background.
        ink = level_ink("warning", self.window())
        red, green, blue = ink.red(), ink.green(), ink.blue()
        # Only this frame: a rule without the name would reach the labels in it.
        self.setStyleSheet(
            "#notice {{ border: 2px solid {c}; border-radius: 6px; "
            "background-color: rgba({r}, {g}, {b}, 45); }}".format(
                c=ink.name(), r=red, g=green, b=blue
            )
        )

    def repaint_sign(self) -> None:
        """The colours of the window changed."""
        if self.warning:
            self._paint()


__all__ = ["Notice"]
