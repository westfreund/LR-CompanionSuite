"""The launcher's strings, in both languages.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

TEXT = {
    "title": ("LR-CompanionSuite", "LR-CompanionSuite"),
    "purpose": (
        "Tools that sit beside Adobe Lightroom Classic rather than replacing it.",
        "Werkzeuge, die neben Adobe Lightroom Classic stehen, statt es zu ersetzen.",
    ),
    "foldercraft_what": (
        "Reorganise the folder tree — files and catalog together, so nothing is "
        "lost and every run can be taken back.",
        "Den Ordnerbaum umsortieren — Dateien und Katalog in einem Zug, sodass "
        "nichts verloren geht und jeder Lauf zurücknehmbar ist.",
    ),
    "metasearch_what": (
        "Search across every library you own, find what is held twice, and build "
        "catalogs out of a selection. Reads only.",
        "Über alle Bibliotheken suchen, Doppeltes finden und aus einer Auswahl "
        "Kataloge bauen. Liest nur.",
    ),
    "linkrepair_what": (
        "Mend catalog links that lead nowhere after a drive was renamed or a "
        "library moved — never without proof, never on a drive marked as a backup.",
        "Katalogverknüpfungen reparieren, die ins Leere zeigen, nachdem ein "
        "Laufwerk umbenannt oder eine Bibliothek verschoben wurde — nie ohne "
        "Beweis, nie auf einem als Backup markierten Laufwerk.",
    ),
    "checkversion_what": (
        "See what state every library is in — how many photographs, flags, stars "
        "and colours — and which are behind the version Lightroom writes today. "
        "Reads only; upgrading stays your confirmation in Lightroom.",
        "Sehen, in welchem Zustand jede Bibliothek ist — wie viele Fotos, Flags, "
        "Sterne und Farben — und welche hinter dem Stand zurückliegen, den "
        "Lightroom heute schreibt. Liest nur; das Aktualisieren bleibt deine "
        "Bestätigung in Lightroom.",
    ),
    "keywordcraft_what": (
        "Turn what the folder names already say — text, date, year, month, library — "
        "into keywords on the photographs. Corrects them, too; every run can be taken back.",
        "Was die Ordnernamen schon sagen — Text, Datum, Jahr, Monat, Bibliothek — als "
        "Stichwörter an die Fotos hängen. Berichtigt sie auch; jeder Lauf ist zurücknehmbar.",
    ),
    "cannot_open": (
        "{n} could not be opened. The log says why.",
        "{n} ließ sich nicht öffnen. Das Protokoll sagt, warum.",
    ),
    "open": ("Open", "Öffnen"),
    "or_type": ("or type: {c}", "oder tippen: {c}"),
    "more": ("More to come", "Weitere folgen"),
    "more_what": (
        "A tile appears here for every tool the suite grows.",
        "Für jedes weitere Werkzeug der Suite erscheint hier eine Kachel.",
    ),
    "language": ("Deutsch / English", "Deutsch / English"),
    "menu_actions": ("Actions", "Aktionen"),
    "about": ("About", "Über"),
    "needs_gui": (
        "This tool needs the graphical extra: pip install 'lr-companion-suite[gui]'",
        "Dieses Werkzeug braucht das grafische Extra: pip install 'lr-companion-suite[gui]'",
    ),
}


def tr(key: str, language: str = "en") -> str:
    english, german = TEXT[key]
    return german if language == "de" else english
