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
    "explain": (
        "1. Choose a drive below -- LR-MetaSearch's index (`lrms scan`) must "
        "already know it. 2. If this drive only holds backups of libraries "
        "that live elsewhere, tick 'backup target' and stop here: nothing "
        "will be proposed for it. 3. Click 'Compute plan' to see, for every "
        "library whose stated photo folder is gone, where it might really be "
        "now -- nothing is changed yet. A location only counts as proven once "
        "every one of a handful of sample photographs this library actually "
        "owns has been found there, byte for byte; that is what the 'Proof' "
        "column counts. 4. Click 'Apply' to repoint only the proven rows -- "
        "each catalog is backed up and verified first, and the run can be "
        "undone afterwards.",
        "1. Unten ein Laufwerk wählen -- der Index von LR-MetaSearch (`lrms "
        "scan`) muss es bereits kennen. 2. Enthält dieses Laufwerk nur "
        "Sicherungen von Bibliotheken, die anderswo liegen, den Haken 'ist "
        "Backup-Ziel' setzen und hier aufhören: dafür wird dann nichts "
        "vorgeschlagen. 3. 'Plan berechnen' zeigt für jede Bibliothek, deren "
        "angegebener Fotoordner verschwunden ist, wo er vielleicht wirklich "
        "liegt -- noch ändert sich nichts. Als bewiesen gilt ein Ort erst, "
        "wenn eine Handvoll Beispiel-Fotos, die diese Bibliothek wirklich "
        "besitzt, dort tatsächlich gefunden wurden, Datei für Datei -- genau "
        "das zählt die Spalte 'Beweis'. 4. 'Anwenden' biegt nur die "
        "bewiesenen Zeilen um -- jeder Katalog wird zuvor gesichert und "
        "geprüft, und der Lauf lässt sich danach rückgängig machen.",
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
    "col_was": ("Stated path (gone)", "Angegebener Pfad (verschwunden)"),
    "col_proposed": ("Real location, if proven", "Tatsächlicher Ort, falls bewiesen"),
    "col_proof": ("Proof", "Beweis"),
    "col_proof_tip": (
        "How many of this library's own sample photographs were found, byte "
        "for byte, at the proposed location. A row is only proposed at all "
        "once every one of them matched.",
        "Wie viele der eigenen Beispiel-Fotos dieser Bibliothek am "
        "vorgeschlagenen Ort gefunden wurden, Datei für Datei. Eine Zeile "
        "wird nur vorgeschlagen, wenn wirklich jedes davon passte.",
    ),
    "proof_matched": ("{n} photo(s) matched", "{n} Foto(s) übereinstimmend"),
    "proof_none": ("none found nearby", "keins in der Nähe gefunden"),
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
