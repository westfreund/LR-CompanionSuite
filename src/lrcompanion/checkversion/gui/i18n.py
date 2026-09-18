"""Every string the LR-CheckVersion window shows, in both languages.

One table, for the same reason the other windows keep one: a string that
exists in one language only is invisible until somebody switches, and then it
is glaring.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

TEXT = {
    "window_title": ("LR-CheckVersion", "LR-CheckVersion"),
    "purpose": (
        "What state every Lightroom library is in — and which are behind the "
        "version Lightroom writes today.",
        "In welchem Zustand jede Lightroom-Bibliothek ist — und welche hinter dem "
        "Stand zurückliegen, den Lightroom heute schreibt.",
    ),
    "source": ("Look at", "Betrachten"),
    "source_index": ("the libraries the index knows", "die dem Index bekannten Bibliotheken"),
    "source_folder": ("a drive or folder, read now", "ein Laufwerk oder einen Ordner, jetzt lesen"),
    "browse": ("Choose…", "Wählen…"),
    "look": ("Look", "Nachsehen"),
    "reference": ("Newest version found: {v}", "Neuester gefundener Stand: {v}"),
    "summary": (
        "{n} librar(ies), {p} photographs, {f} folders — {b} behind.",
        "{n} Bibliothek(en), {p} Fotos, {f} Ordner — {b} zurückliegend.",
    ),
    "col_name": ("Library", "Bibliothek"),
    "col_version": ("Version", "Stand"),
    "col_photos": ("Photographs", "Fotos"),
    "col_folders": ("Folders", "Ordner"),
    "col_drive": ("Drive", "Laufwerk"),
    "col_notes": ("Worth knowing", "Wissenswert"),
    "statistics": ("What is in it", "Was darin ist"),
    "pick_a_library": (
        "Choose a library above to see what is in it.",
        "Oben eine Bibliothek wählen, um zu sehen, was darin ist.",
    ),
    "stat_flags": (
        "{p} picked · {r} rejected · {u} unflagged · {e} edited",
        "{p} markiert · {r} abgelehnt · {u} unmarkiert · {e} bearbeitet",
    ),
    "stat_flags_unknown": (
        "Flags and edits were not read for this library yet — read it in again.",
        "Flags und Bearbeitungsstand wurden für diese Bibliothek noch nicht gelesen "
        "— bitte erneut einlesen.",
    ),
    "stat_stars": ("Stars 0 to 5: {s}", "Sterne 0 bis 5: {s}"),
    "stat_colours": ("Colours: {c}", "Farben: {c}"),
    "stat_none": ("no colour labels", "keine Farbmarkierungen"),
    "stat_copies": ("{n} virtual copy/copies", "{n} virtuelle Kopie(n)"),
    "stat_masks": ("{m:.1f} MB of masking data", "{m:.1f} MB Maskendaten"),
    "upgrade": ("Upgrade the outdated ones…", "Veraltete aktualisieren…"),
    "upgrade_none": (
        "Every library is already at the newest version found.",
        "Alle Bibliotheken stehen bereits auf dem neuesten gefundenen Stand.",
    ),
    "upgrade_confirm": (
        "{n} librar(ies) are behind {v}:\n\n{list}\n\n"
        "Each is handed to Lightroom in turn. Lightroom asks whether to upgrade it "
        "and writes a new file beside the old one; the old one is left alone. "
        "Nothing here answers that dialog for you.\n\nStart with the first?",
        "{n} Bibliothek(en) liegen hinter {v} zurück:\n\n{list}\n\n"
        "Jede wird der Reihe nach an Lightroom übergeben. Lightroom fragt, ob es sie "
        "aktualisieren soll, und legt eine neue Datei neben die alte; die alte bleibt "
        "unangetastet. Diesen Dialog beantwortet hier nichts für dich.\n\n"
        "Mit der ersten beginnen?",
    ),
    "upgrade_next": (
        "{n} is open in Lightroom.\n\nConfirm the upgrade there and close the catalog, "
        "then continue.\n\n{done} of {total} done.",
        "{n} ist in Lightroom geöffnet.\n\nDort die Aktualisierung bestätigen und den "
        "Katalog schließen, dann weiter.\n\n{done} von {total} erledigt.",
    ),
    "index_behind_hint": (
        "{n} librar(ies) have been upgraded since the index read them. Read them in "
        "again in LR-MetaSearch, or the index keeps answering with the old version.",
        "{n} Bibliothek(en) wurden aktualisiert, seit der Index sie gelesen hat. In "
        "LR-MetaSearch erneut einlesen, sonst antwortet der Index weiter mit dem alten "
        "Stand.",
    ),
    "upgrade_done": (
        "Done. Read the libraries in again, so the index knows the new files.",
        "Fertig. Die Bibliotheken erneut einlesen, damit der Index die neuen Dateien kennt.",
    ),
    "upgrade_stopped": (
        "Stopped. Nothing else was opened.",
        "Abgebrochen. Es wurde nichts weiter geöffnet.",
    ),
    "no_index": (
        "The index holds no libraries yet. Choose a drive or folder instead, or read "
        "libraries in with LR-MetaSearch.",
        "Der Index kennt noch keine Bibliotheken. Stattdessen ein Laufwerk oder einen "
        "Ordner wählen — oder mit LR-MetaSearch einlesen.",
    ),
    "nothing_found": ("No libraries found there.", "Dort wurden keine Bibliotheken gefunden."),
    "working": ("Looking…", "Sieht nach…"),
    "ready": ("Ready", "Fertig"),
    "note_unreachable": ("drive not attached", "Laufwerk nicht angeschlossen"),
    "note_unreadable": ("cannot be read", "nicht lesbar"),
    "note_in_use": ("Lightroom has it open", "von Lightroom geöffnet"),
    "note_unwritten_changes": (
        "unwritten changes beside it",
        "ungeschriebene Änderungen daneben",
    ),
    "note_behind": ("behind", "zurückliegend"),
    "note_index_behind": (
        "upgraded since the index read it",
        "seit dem Einlesen aktualisiert",
    ),
    "note_flags_unknown": ("flags not read yet", "Flags noch nicht gelesen"),
    "note_masks": ("masking data", "Maskendaten"),
    "note_unsound": ("something to look at", "etwas zu prüfen"),
    # -- the O-18 health checks
    "health": ("Health checks", "Zustandsprüfung"),
    "health_hint": (
        "Missing files, duplicate names, orphan photos and odd capture times. "
        "Slower: it asks the disk as well as the catalog.",
        "Fehlende Dateien, doppelte Namen, Fotos ohne Ordner und merkwürdige "
        "Aufnahmezeiten. Langsamer: es wird auch die Festplatte gefragt.",
    ),
    "health_title": ("Health", "Zustand"),
    "health_sound": ("Nothing to report.", "Nichts zu melden."),
    "health_off": (
        "Not checked — tick “Health checks” and look again.",
        "Nicht geprüft — „Zustandsprüfung“ ankreuzen und erneut suchen.",
    ),
    "health_offline_roots": (
        "{n} root folder(s) are not there at all — a drive in a cupboard, or renamed",
        "{n} Stammordner sind gar nicht da — ein Laufwerk im Schrank oder umbenannt",
    ),
    "health_missing_files": (
        "{n} files are not where the catalog says (LR-LinkRepair mends that)",
        "{n} Dateien liegen nicht am verzeichneten Ort (LR-LinkRepair repariert das)",
    ),
    "health_orphan_photographs": (
        "{n} photos whose folder is gone from the catalog",
        "{n} Fotos, deren Ordner im Katalog fehlt",
    ),
    "health_duplicate_names": (
        "{n} duplicate file names inside one folder",
        "{n} doppelte Dateinamen innerhalb eines Ordners",
    ),
    "health_future_dates": (
        "{n} capture times in the future (a camera clock nobody set)",
        "{n} Aufnahmezeiten in der Zukunft (eine nie gestellte Kamerauhr)",
    ),
    "health_without_date": (
        "{n} photos with no capture time at all",
        "{n} Fotos ganz ohne Aufnahmezeit",
    ),
    "health_empty_folders": (
        "{n} folders holding no photos (untidy, not broken)",
        "{n} Ordner ohne Fotos (unaufgeräumt, nicht kaputt)",
    ),
    "menu_actions": ("Actions", "Aktionen"),
    "language": ("Deutsch / English", "Deutsch / English"),
    "about": ("About", "Über"),
}


def tr(key: str, language: str = "en") -> str:
    english, german = TEXT[key]
    return german if language == "de" else english
