"""Dressing the windows in a chosen colour scheme.

The colours themselves are data in :mod:`lrcompanion.colours`; this is the
one place that turns them into something Qt understands. Everything goes on
the ``QApplication``, not on a window, so that a dialog, a message box and a
tool opened from the launcher are all the same colour as whatever opened
them -- a window that themes only itself is worse than one that themes
nothing, because then only half of what you see changes.

Two things are worth knowing before changing anything here.

**The style has to be Fusion for a palette to be obeyed.** The macOS style
draws from the system appearance and quietly ignores most palette roles; the
Windows 11 style does the same with accent colours. Fusion honours the
palette on every platform, which is the whole reason it exists. The same
substitution is made for a different reason in ``metasearch/gui/facets.py``
-- there because the macOS style drew a check indicator only on the first row
of a list (r40.0.3).

**An application stylesheet wraps every widget's style in a proxy.** A widget
given its own style with ``setStyle`` -- which the value lists are, so their
tick boxes draw on every row (r40.0.3) -- still reports that style until it is
polished, and afterwards reports Qt's stylesheet proxy sitting on top of it.
The drawing underneath is unchanged, but any code or test comparing
``widget.style()`` with the object it handed over will start failing the day a
scheme is applied.

**A stylesheet is a last resort, not the mechanism.** Qt derives disabled
text, hover, alternating rows and the rest from the palette; anything written
as a stylesheet rule stops following the palette and has to be maintained per
scheme. Only what the palette has no role for is written here: the tab strip,
group-box titles, and the flat tone of a table header.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

from typing import Optional

from PySide6.QtGui import QAction, QActionGroup, QColor, QPalette
from PySide6.QtWidgets import QApplication, QMenu, QStyleFactory

from .. import colours
from ..logging_setup import get_logger
from ..preferences import colour_scheme as preferred_scheme
from ..preferences import set_colour_scheme as remember_scheme

log = get_logger("gui.theme")

#: What was applied last, so that a window can ask without reading the file
#: again and so that ``reapply`` has something to put back.
_current = ""


def current() -> str:
    """The scheme in force, which is the stored one until something applies."""
    return _current or preferred_scheme()


def _mix(first: str, second: str, weight: float) -> QColor:
    """*weight* parts of *first* to the rest of *second*."""
    one, two = QColor(first), QColor(second)
    return QColor(
        round(one.red() * weight + two.red() * (1 - weight)),
        round(one.green() * weight + two.green() * (1 - weight)),
        round(one.blue() * weight + two.blue() * (1 - weight)),
    )


def palette_for(scheme: colours.Scheme) -> QPalette:
    """The Qt palette *scheme* describes.

    The derived roles are worth naming: ``AlternateBase`` is the every-second
    row of a long table, ``Button`` is cut from the window rather than from
    the base so that a button reads as furniture, ``Mid``/``Dark`` are the
    lines Qt draws between panes, and the *Disabled* group is set explicitly
    because Qt's own guess at it is derived from the active text colour and
    comes out unreadable on a dark window.
    """
    palette = QPalette()
    window, base = QColor(scheme.window), QColor(scheme.base)
    text, muted = QColor(scheme.text), QColor(scheme.muted)
    accent = QColor(scheme.accent)
    border = QColor(scheme.border)

    palette.setColor(QPalette.Window, window)
    palette.setColor(QPalette.WindowText, text)
    palette.setColor(QPalette.Base, base)
    palette.setColor(QPalette.AlternateBase, _mix(scheme.base, scheme.window, 0.55))
    palette.setColor(QPalette.Text, text)
    palette.setColor(QPalette.PlaceholderText, muted)
    palette.setColor(QPalette.Button, _mix(scheme.window, scheme.base, 0.7))
    palette.setColor(QPalette.ButtonText, text)
    palette.setColor(QPalette.BrightText, QColor("#ffffff") if scheme.dark else QColor("#000000"))
    # A chosen row is *tinted*, not painted over: the accent at full strength
    # across a whole table row is a stripe of paint over the very numbers you
    # are reading. Done in the palette rather than with a
    # ``QAbstractItemView::item`` stylesheet rule, which was tried first and
    # made Qt draw the item itself -- tick boxes then came out as bare check
    # marks with no box, which is Andreas's r40.0.3 fault all over again.
    palette.setColor(QPalette.Highlight, _mix(scheme.accent, scheme.base, 0.34))
    palette.setColor(QPalette.HighlightedText, text)
    palette.setColor(QPalette.Link, accent)
    palette.setColor(QPalette.LinkVisited, _mix(scheme.accent, scheme.muted, 0.6))
    palette.setColor(QPalette.ToolTipBase, base)
    palette.setColor(QPalette.ToolTipText, text)
    palette.setColor(QPalette.Mid, border)
    palette.setColor(QPalette.Dark, _mix(scheme.border, scheme.window, 0.6))
    palette.setColor(QPalette.Light, _mix(scheme.base, scheme.text, 0.92))
    palette.setColor(QPalette.Shadow, _mix(scheme.border, "#000000", 0.4))

    for role in (QPalette.WindowText, QPalette.Text, QPalette.ButtonText):
        palette.setColor(QPalette.Disabled, role, muted)
    palette.setColor(QPalette.Disabled, QPalette.Highlight, border)
    palette.setColor(QPalette.Disabled, QPalette.HighlightedText, muted)
    return palette


def stylesheet_for(scheme: colours.Scheme) -> str:
    """The few pieces Qt has no palette role for.

    Deliberately short. Every rule here is one the palette cannot express,
    and each one is a thing that has to be checked again the next time a
    scheme is added.
    """
    header = _mix(scheme.window, scheme.base, 0.5).name()
    return """
        QTabBar::tab {{ padding: 6px 12px; }}
        QTabBar::tab:selected {{ color: {text}; border-bottom: 2px solid {accent}; }}
        QTabBar::tab:!selected {{ color: {muted}; }}
        QGroupBox {{ border: 1px solid {border}; border-radius: 4px; margin-top: 10px; }}
        QGroupBox::title {{
            subcontrol-origin: margin; left: 8px; padding: 0 4px; color: {muted};
        }}
        QHeaderView::section {{
            background: {header}; color: {muted};
            border: 0; border-bottom: 1px solid {border}; padding: 4px 6px;
        }}
        QToolTip {{ background: {base}; color: {text}; border: 1px solid {border}; }}
        /* Tick boxes have to be drawn here, and this is not decoration.
           Setting *any* stylesheet on the application makes Qt draw every
           check indicator itself, and its idea of one without a rule is a
           bare check mark with no box at all -- so an unticked row shows
           nothing, which is exactly the fault Andreas reported three times in
           r40.0.x. A ticked box is filled with the accent; an empty one is an
           outline. Both are visible, which is the whole requirement. */
        QCheckBox::indicator, QGroupBox::indicator, QMenu::indicator,
        QAbstractItemView::indicator, QTreeView::indicator, QListView::indicator {{
            width: 13px; height: 13px; border: 1px solid {muted};
            border-radius: 3px; background: {base};
        }}
        QCheckBox::indicator:checked, QGroupBox::indicator:checked,
        QMenu::indicator:checked, QAbstractItemView::indicator:checked,
        QTreeView::indicator:checked, QListView::indicator:checked {{
            background: {accent}; border-color: {accent};
        }}
        QAbstractItemView::indicator:indeterminate,
        QTreeView::indicator:indeterminate, QCheckBox::indicator:indeterminate {{
            background: {header}; border-color: {accent};
        }}
        QCheckBox::indicator:disabled, QAbstractItemView::indicator:disabled {{
            border-color: {border}; background: {header};
        }}
        QRadioButton::indicator {{
            width: 13px; height: 13px; border: 1px solid {muted};
            border-radius: 7px; background: {base};
        }}
        QRadioButton::indicator:checked {{ background: {accent}; border-color: {accent}; }}
        QProgressBar {{ border: 1px solid {border}; border-radius: 3px; text-align: center; }}
        QProgressBar::chunk {{ background: {accent}; }}
        QPushButton:default {{
            background: {accent}; color: {on_accent};
            border: 1px solid {accent}; border-radius: 4px;
        }}
        QPushButton:default:disabled {{
            background: {border}; color: {muted}; border-color: {border};
        }}
    """.format(
        text=scheme.text,
        muted=scheme.muted,
        accent=scheme.accent,
        border=scheme.border,
        base=scheme.base,
        on_accent=scheme.on_accent,
        header=header,
    )


#: What a finding is drawn in: the pale version on a dark window, the deep
#: one on a light window. A single set cannot serve both -- ``#b00020`` is a
#: perfectly good red on paper and almost invisible on Lightroom's grey, which
#: is where a pre-flight warning is least affordable to miss.
_LEVELS = {
    "error": ("#b00020", "#ff7b7b"),
    "warning": ("#b06000", "#e2a844"),
    "exception": ("#0057b0", "#7ab6ff"),
    "note": ("#606060", "#9aa4a6"),
    "ok": ("#1f7a3d", "#6fcf8f"),
}


def on_a_dark_window(widget=None) -> bool:
    """Whether what is behind *widget* is dark.

    Asked of the palette rather than of the scheme, because the system scheme
    has no colours of its own and the system itself may be in dark mode. One
    question, one answer, whichever way the window got its colours.
    """
    source = widget if widget is not None else QApplication.instance()
    if source is None:  # pragma: no cover - nothing to ask
        return False
    return source.palette().window().color().lightness() < 128


def level_ink(level: str, widget=None) -> QColor:
    """The colour for a finding of *level*, readable on the window it is on."""
    light, dark = _LEVELS.get(level, _LEVELS["note"])
    return QColor(dark if on_a_dark_window(widget) else light)


def mark_ink(widget) -> QColor:
    """What to draw a tool's mark in.

    The accent while a scheme is in force, so that the one picture in the
    window carries the colour that was chosen -- a scheme whose colour shows
    only when something is selected is a scheme nobody can see they picked.
    Under the system colours it is the ordinary text colour, because the
    system highlight is whatever that machine is set to and a mark in it
    would look like a mistake rather than a choice.
    """
    palette = widget.palette()
    if current() == colours.SYSTEM:
        return palette.windowText().color()
    return QColor(colours.scheme(current()).accent)


def apply(application: Optional[QApplication] = None, key: str = "") -> str:
    """Draw everything *application* owns in the scheme *key* names.

    Returns the scheme actually applied, which is the stored preference when
    *key* is empty. Applying the system scheme puts back the style and palette
    the application started with, so that choosing it is a way back rather
    than a seventh colour.
    """
    global _current
    application = application or QApplication.instance()
    if application is None:  # pragma: no cover - nothing to dress
        return _current
    wanted = key or preferred_scheme()
    scheme = colours.scheme(wanted)

    # Noted *before* the palette is set, not after. Qt delivers PaletteChange
    # to every widget from inside ``setPalette``, and a widget that re-tints
    # itself there asks which scheme is in force: with the note made
    # afterwards it got the previous answer and drew the old colour. The
    # launcher's tiles kept the shade they had, and only the windows that are
    # told separately caught up -- half a window changing colour.
    _current = scheme.key

    if scheme.key == colours.SYSTEM:
        application.setStyleSheet("")
        style = QStyleFactory.create(_system_style()) or QStyleFactory.create("Fusion")
        if style is not None:
            application.setStyle(style)
        application.setPalette(QApplication.style().standardPalette())
    else:
        fusion = QStyleFactory.create("Fusion")
        if fusion is not None:
            application.setStyle(fusion)
        application.setPalette(palette_for(scheme))
        application.setStyleSheet(stylesheet_for(scheme))
    log.info("Colour scheme %s applied", scheme.key)
    return scheme.key


_started_as = ""


def _system_style() -> str:
    """The style name the application had before any scheme was applied.

    Asked once and kept, because after the first :func:`apply` the answer is
    Fusion and the way back is lost. Qt clears a style's ``objectName`` the
    moment that style becomes the application's, so an empty answer means
    *this was asked too late* rather than *there is no style*; Fusion is then
    the honest fallback, being what was just installed.
    """
    global _started_as
    if not _started_as:
        style = QApplication.style()
        _started_as = (style.objectName() if style is not None else "") or "Fusion"
    return _started_as


def remember_style() -> None:
    """Note the platform's own style before replacing it.

    Called once at start-up, because after the first :func:`apply` the answer
    is Fusion and the way back is lost.
    """
    _system_style()


class ColourMenu(QMenu):
    """The submenu that offers every scheme, with the one in force ticked.

    Built once and installed by all five windows, so that the list cannot
    differ between them -- the language switch was copied five times and
    drifted, which is how "one language for the whole suite" became a
    revision of its own (r30).

    *on_change* is how a window puts right what a palette cannot: a mark that
    was tinted when it was built, an icon already handed to the window
    manager. Everything else follows the palette by itself.
    """

    def __init__(self, parent=None, language: str = "en", on_change=None) -> None:
        super().__init__(parent)
        self._on_change = on_change
        self._group = QActionGroup(self)
        self._group.setExclusive(True)
        self.actions_by_key = {}
        in_force = current()
        for key in colours.names():
            action = QAction(colours.label(key, language), self)
            action.setCheckable(True)
            action.setChecked(key == in_force)
            action.setData(key)
            action.triggered.connect(self._chooser(key))
            self._group.addAction(action)
            self.addAction(action)
            self.actions_by_key[key] = action
        self.retranslate(language)

    def _chooser(self, key: str):
        def choose() -> None:
            self.choose(key)

        return choose

    def choose(self, key: str) -> None:
        """Apply *key*, remember it, and tell the window to catch up."""
        remember_scheme(key)
        apply(None, key)
        for name, action in self.actions_by_key.items():
            action.setChecked(name == key)
        if self._on_change is not None:
            self._on_change()

    def retranslate(self, language: str) -> None:
        self.setTitle(_MENU_TITLE[1] if language == "de" else _MENU_TITLE[0])
        for key, action in self.actions_by_key.items():
            action.setText(colours.label(key, language))


#: The submenu's own name. Two words in a menu do not warrant a place in five
#: separate i18n tables, and keeping them here means a new front end gets
#: them for nothing.
_MENU_TITLE = ("Colours", "Farben")
