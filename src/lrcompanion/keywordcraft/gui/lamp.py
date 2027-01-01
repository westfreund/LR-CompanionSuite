"""A traffic light: how the last run ended, readable from across the room.

Which lamp is lit says it as well as the colour does, for everybody who does
not tell red from green -- and the window writes the same thing beside it.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QPainter, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget

from ...gui.theme import level_ink

#: Red, yellow and green, in the order they are drawn.
LAMPS = ("error", "warning", "ok")

_SIZE, _GAP = 18, 6


class TrafficLight(QWidget):
    """Three lamps in a row, one of them lit or none."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.lit = ""
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)

    def show_lamp(self, lit: str) -> None:
        """Light one of :data:`LAMPS`, or none with an empty string."""
        self.lit = lit
        self.update()

    def sizeHint(self) -> QSize:  # noqa: N802 - Qt naming
        return QSize(3 * _SIZE + 4 * _GAP, _SIZE + 2 * _GAP)

    def paintEvent(self, _event) -> None:  # noqa: N802 - Qt naming
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        housing = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        painter.setPen(QPen(level_ink("note", self), 1))
        painter.setBrush(Qt.NoBrush)
        painter.drawRoundedRect(housing, housing.height() / 2, housing.height() / 2)
        for position, lamp in enumerate(LAMPS):
            ink = level_ink(lamp if lamp == self.lit else "note", self)
            painter.setPen(QPen(ink, 1.5))
            painter.setBrush(ink if lamp == self.lit else Qt.NoBrush)
            left = _GAP + position * (_SIZE + _GAP)
            painter.drawEllipse(QRectF(left, _GAP, _SIZE, _SIZE).adjusted(1, 1, -1, -1))
        painter.end()
