"""Every string the LR-KeywordCraft window shows, in both languages.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

TEXT = {
    "purpose": (
        "What the folder names already say, as keywords on the photographs.",
        "Was die Ordnernamen schon sagen, als Stichwörter an den Fotos.",
    ),
    "explain": (
        "Choose a library and tick folders on the left. On the right you see which keywords "
        "their names yield and how many photographs lack them. Only missing keywords are "
        "added; nothing is changed or removed.",
        "Bibliothek wählen und links Ordner ankreuzen. Rechts steht, welche Stichwörter aus "
        "den Namen entstehen und wie vielen Fotos sie fehlen. Es wird nur Fehlendes ergänzt, "
        "nichts geändert oder entfernt.",
    ),
    "library": ("Library", "Bibliothek"),
    "choose_library": ("— choose a library —", "— Bibliothek wählen —"),
    "browse": ("Other library…", "Andere Bibliothek…"),
    "browse_title": ("Choose a Lightroom library", "Lightroom-Bibliothek wählen"),
    "browse_filter": ("Lightroom libraries (*.lrcat)", "Lightroom-Bibliotheken (*.lrcat)"),
    "recheck": ("Check again", "Erneut prüfen"),
    "recheck_tip": (
        "Read the library again, for instance after closing Lightroom",
        "Die Bibliothek neu lesen, zum Beispiel nachdem Lightroom geschlossen wurde",
    ),
    "lightroom": ("Open in Lightroom", "In Lightroom öffnen"),
    "lightroom_tip": (
        "Opens this library in Lightroom. While it is open there, nothing can be added here.",
        "Öffnet diese Bibliothek in Lightroom. Solange sie dort offen ist, lässt sich hier "
        "nichts ergänzen.",
    ),
    "no_library": ("No library chosen yet.", "Noch keine Bibliothek gewählt."),
    "reading": ("Reading the library…", "Die Bibliothek wird gelesen…"),
    "ready": (
        "✓ Ready: closed cleanly and on Lightroom's current version ({v}).",
        "✓ Bereit: sauber geschlossen und auf Lightrooms aktuellem Stand ({v}).",
    ),
    "not_ready": ("✗ Cannot be written to yet:", "✗ Kann noch nicht beschrieben werden:"),
    "col_folder": ("Folder", "Ordner"),
    "col_photos": ("Photos", "Fotos"),
    "col_date": ("Date", "Datum"),
    "dated_day": ("day", "Tag"),
    "dated_range": ("period", "Zeitraum"),
    "dated_month": ("month", "Monat"),
    "dated_year": ("year", "Jahr"),
    "dated_none": ("none", "keins"),
    "col_keyword": ("Keyword", "Stichwort"),
    "col_kind": ("From", "Herkunft"),
    "col_missing": ("Missing on", "Fehlt bei"),
    "col_there": ("Already on", "Schon an"),
    "col_state": ("In the library", "In der Bibliothek"),
    "kind_text": ("Text", "Text"),
    "kind_date": ("Date", "Datum"),
    "kind_year": ("Year", "Jahr"),
    "kind_month": ("Month", "Monat"),
    "kind_library": ("Library", "Bibliothek"),
    "state_new": ("new", "neu"),
    "state_known": ("exists", "vorhanden"),
    "state_complete": ("complete", "vollständig"),
    "what": ("Becomes a keyword", "Wird zum Stichwort"),
    "opt_text": ("Text", "Text"),
    "opt_date": ("Date", "Datum"),
    "opt_year": ("Year", "Jahr"),
    "opt_month": ("Month", "Monat"),
    "opt_library": ("Library as", "Bibliothek als"),
    "opt_split": ("Two keywords at “ - ”", "An „ - “ trennen"),
    "opt_split_tip": (
        "“Summer holiday - Sunset” becomes two keywords instead of one.",
        "„Sommerurlaub - Sonnenuntergang“ ergibt zwei Stichwörter statt eines.",
    ),
    "opt_parents": ("Folders above as well", "Auch übergeordnete Ordner"),
    "opt_parents_tip": (
        "Reads the folders above, too. Folders that only say how photographs are stored, "
        "like RAW or JPEG, never become a keyword.",
        "Liest auch die Ordner darüber. Ordner, die nur die Ablage beschreiben, wie RAW oder "
        "JPEG, werden nie zum Stichwort.",
    ),
    "opt_library_tip": (
        "The keyword for the library. Type another word or choose one the library already "
        "has; it is remembered. The library itself keeps its name.",
        "Das Stichwort für die Bibliothek. Ein anderes Wort eintippen oder eines wählen, das "
        "es dort schon gibt; es wird gemerkt. Die Bibliothek selbst behält ihren Namen.",
    ),
    "names": ("Check names…", "Namen prüfen…"),
    "names_count": ("Check names… ({n})", "Namen prüfen… ({n})"),
    "names_tip": (
        "Goes through the texts out of the folder names: slips, long names, and names that "
        "are really several keywords.",
        "Geht die Texte aus den Ordnernamen durch: Tippfehler, lange Namen und Namen, die "
        "eigentlich mehrere Stichwörter sind.",
    ),
    "names_title": ("Check the names", "Namen prüfen"),
    "names_explain": (
        "Tick what should be corrected. Double-click “Becomes” to type something better: a "
        "comma makes several keywords, an empty field makes none. This changes the keywords "
        "only; the folders keep their names. Your choice is remembered for this library.",
        "Ankreuzen, was berichtigt werden soll. Ein Doppelklick auf „Wird zu“ lässt dich "
        "etwas Besseres eintippen: Ein Komma ergibt mehrere Stichwörter, ein leeres Feld "
        "keines. Das ändert nur die Stichwörter, die Ordner behalten ihre Namen. Die Auswahl "
        "wird für diese Bibliothek gemerkt.",
    ),
    "names_col_text": ("In the folder name", "Im Ordnernamen"),
    "names_col_becomes": ("Becomes", "Wird zu"),
    "names_col_why": ("Why", "Warum"),
    "names_show_all": ("Show the inconspicuous ones too", "Auch die unauffälligen zeigen"),
    "names_tick_all": ("Tick every proposal", "Alle Vorschläge ankreuzen"),
    "names_use": ("Use", "Übernehmen"),
    "why_similar": (
        "Close to a word on {n} photos",
        "Ähnelt einem Wort an {n} Fotos",
    ),
    "why_parts": ("Made of several names", "Besteht aus mehreren Namen"),
    "why_long": (
        "Long; these names in it are known",
        "Lang; diese Namen darin sind bekannt",
    ),
    "why_long_open": ("Long; please shorten or leave empty", "Lang; bitte kürzen oder leeren"),
    "all_folders": ("Tick all", "Alle ankreuzen"),
    "no_folders": ("Tick none", "Keinen ankreuzen"),
    "summary_none": (
        "Tick at least one folder to see its keywords.",
        "Mindestens einen Ordner ankreuzen, dann erscheinen die Stichwörter.",
    ),
    "summary_wait": ("Working out the preview…", "Die Vorschau wird berechnet…"),
    "summary_done": (
        "Nothing is missing: these photographs carry every ticked keyword already.",
        "Es fehlt nichts: Diese Fotos tragen schon jedes angekreuzte Stichwort.",
    ),
    "summary": (
        "{a} assignments on {p} photographs; new keywords: {k}. Nothing is written yet.",
        "{a} Zuordnungen an {p} Fotos, neue Stichwörter: {k}. Noch ist nichts geschrieben.",
    ),
    "apply": ("Add keywords…", "Stichwörter ergänzen…"),
    "undo": ("Take back last run…", "Letzten Lauf zurücknehmen…"),
    "confirm_title": ("Add the keywords?", "Stichwörter ergänzen?"),
    "confirm": (
        "{a} assignments on {p} photographs in the library “{l}”.\n\n"
        "First a copy of the library file is made and checked. This run can be taken back "
        "later. Please leave Lightroom closed until it is done.",
        "{a} Zuordnungen an {p} Fotos in der Bibliothek „{l}“.\n\n"
        "Zuerst wird eine Kopie der Bibliotheksdatei angelegt und geprüft. Der Lauf lässt "
        "sich später zurücknehmen. Bitte Lightroom geschlossen lassen, bis es fertig ist.",
    ),
    "confirm_yes": ("Add them", "Ergänzen"),
    "undo_title": ("Take back the last run?", "Letzten Lauf zurücknehmen?"),
    "undo_confirm": (
        "The run of {w} added {a} assignments to “{l}”.\n\n"
        "Exactly these are removed again. Whatever you have done in Lightroom since then "
        "stays as it is.",
        "Der Lauf vom {w} hat in „{l}“ {a} Zuordnungen ergänzt.\n\n"
        "Genau diese werden wieder entfernt. Was du seitdem in Lightroom getan hast, bleibt "
        "erhalten.",
    ),
    "undo_yes": ("Take back", "Zurücknehmen"),
    "cancel": ("Cancel", "Abbrechen"),
    "working": (
        "Working… please leave Lightroom closed.",
        "Läuft… bitte Lightroom geschlossen lassen.",
    ),
    "step_backup": (
        "Copying the library file and checking the copy…",
        "Die Bibliotheksdatei wird kopiert und die Kopie geprüft…",
    ),
    "step_write": ("Writing…", "Es wird geschrieben…"),
    "step_check": ("Checking the library…", "Die Bibliothek wird geprüft…"),
    "applied": (
        "Done and checked: {a} assignments on {p} photographs. Backup: {b}",
        "Fertig und geprüft: {a} Zuordnungen an {p} Fotos. Sicherung: {b}",
    ),
    "applied_next": (
        "The keywords are in the library. To put them into the picture files as well, select "
        "the photographs in Lightroom and use Metadata > Save Metadata to Files (⌘S).",
        "Die Stichwörter stehen in der Bibliothek. Sollen sie auch in die Bilddateien, in "
        "Lightroom die Fotos markieren und Metadaten > Metadaten in Datei speichern wählen (⌘S).",
    ),
    "undone": (
        "Taken back: {n} assignments removed, {k} keywords deleted again.",
        "Zurückgenommen: {n} Zuordnungen entfernt, {k} Stichwörter wieder gelöscht.",
    ),
    "undone_gone": (
        "{n} of them had been removed in Lightroom already.",
        "{n} davon waren in Lightroom schon entfernt worden.",
    ),
    "undone_kept": (
        "Kept, because they are used elsewhere by now: {k}",
        "Behalten, weil inzwischen anderswo benutzt: {k}",
    ),
    "outcome_none": (
        "Progress and the result of the check appear here.",
        "Hier erscheinen Fortschritt und Prüfergebnis.",
    ),
    "outcome_running": ("Under way…", "Läuft…"),
    "outcome_applied": (
        "Check passed: the library is intact, all {a} assignments on {p} photographs are there.",
        "Prüfung bestanden: Die Bibliothek ist in Ordnung, alle {a} Zuordnungen an {p} Fotos "
        "sind da.",
    ),
    "outcome_undone": (
        "Check passed: the library is intact, {n} assignments were removed.",
        "Prüfung bestanden: Die Bibliothek ist in Ordnung, {n} Zuordnungen wurden entfernt.",
    ),
    "outcome_refused": (
        "Not carried out; the library is unchanged. The reason is below.",
        "Nicht ausgeführt, die Bibliothek ist unverändert. Der Grund steht unten.",
    ),
    "outcome_failed": (
        "Something went wrong. Please read the message below before opening the library.",
        "Etwas ist schiefgegangen. Bitte erst die Meldung unten lesen, bevor du die Bibliothek "
        "öffnest.",
    ),
    "failed": ("Not done: {e}", "Nicht ausgeführt: {e}"),
    "menu_actions": ("Actions", "Aktionen"),
    "language": ("Deutsch / English", "Deutsch / English"),
    "about": ("About", "Über"),
}


def tr(key: str, language: str = "en") -> str:
    english, german = TEXT[key]
    return german if language == "de" else english
