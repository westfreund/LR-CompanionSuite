"""The LR-LinkRepair window's strings, in both languages.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

TEXT = {
    "purpose": (
        "Mend catalog links that lead nowhere -- never without proof, "
        "never on a drive marked as a backup.",
        "Katalogverknüpfungen reparieren, die ins Leere zeigen -- nie ohne "
        "Beweis, nie auf einem als Backup markierten Laufwerk.",
    ),
    "drive_label": ("Drive", "Laufwerk"),
    "backup_check": (
        "This drive is a backup target -- leave its catalogs alone",
        "Dieses Laufwerk ist ein Backup-Ziel -- seine Kataloge unangetastet lassen",
    ),
    "refresh": ("Reload drives", "Laufwerke neu laden"),
    "plan_button": ("Compute plan", "Plan berechnen"),
    "apply_button": ("Apply", "Anwenden"),
    "col_catalog": ("Library", "Bibliothek"),
    "col_was": ("Stated path", "Angegebener Pfad"),
    "col_proposed": ("Proven location", "Bestätigter Ort"),
    "col_checked": ("Photos checked", "Geprüfte Fotos"),
    "col_status": ("Status", "Status"),
    "status_proven": ("ready to repoint", "bereit zum Umbiegen"),
    "status_unproven": ("could not confirm", "nicht bestätigt"),
    "no_drives": (
        "The index knows no drives yet. Run `lrms scan` first.",
        "Der Index kennt noch keine Laufwerke. Zuerst `lrms scan` ausführen.",
    ),
    "backup_notice": (
        "This drive is marked as a backup target -- nothing is proposed for it.",
        "Dieses Laufwerk ist als Backup-Ziel markiert -- dafür wird nichts vorgeschlagen.",
    ),
    "nothing_to_plan": (
        "Nothing to repoint on this drive.",
        "Auf diesem Laufwerk nichts umzubiegen.",
    ),
    "confirm_apply": (
        "Repoint {n} root folder(s)? Each catalog is backed up first and every "
        "action is journalled, so this can be undone.",
        "{n} Root-Ordner umbiegen? Jeder Katalog wird zuerst gesichert und jede "
        "Aktion protokolliert, das lässt sich also rückgängig machen.",
    ),
    "apply_done": (
        "Repointed {n} root folder(s). Journal(s) written to {p}.",
        "{n} Root-Ordner umgebogen. Journal(e) geschrieben nach {p}.",
    ),
    "needs_gui": (
        "This tool needs the graphical extra: pip install 'lr-companion-suite[gui]'",
        "Dieses Werkzeug braucht das grafische Extra: pip install 'lr-companion-suite[gui]'",
    ),
    "menu_actions": ("Actions", "Aktionen"),
    "language": ("Deutsch / English", "Deutsch / English"),
    "about": ("About", "Über"),
}


def tr(key: str, language: str = "en") -> str:
    english, german = TEXT[key]
    return german if language == "de" else english
