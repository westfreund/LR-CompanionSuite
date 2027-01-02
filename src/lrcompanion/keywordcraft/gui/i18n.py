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
    "not_ready": (
        "Nothing can be written to this library yet",
        "In diese Bibliothek kann noch nichts geschrieben werden",
    ),
    "stop_lightroom": (
        "Lightroom has this library open",
        "Lightroom hat diese Bibliothek geöffnet",
    ),
    "stop_lightroom_text": (
        "That is why folders and keywords are not shown. Nothing is lost. Quit Lightroom "
        "Classic completely; they appear here by themselves a moment later.",
        "Deshalb werden Ordner und Stichwörter nicht angezeigt. Es ist nichts verloren. Beende "
        "Lightroom Classic ganz, dann erscheinen sie kurz darauf von selbst.",
    ),
    "stop_unclean": (
        "This library was not closed cleanly",
        "Diese Bibliothek wurde nicht sauber geschlossen",
    ),
    "stop_gone": ("This library cannot be found", "Diese Bibliothek ist nicht zu finden"),
    "stop_gone_text": (
        "Is the drive attached? As soon as the file is there again it is read by itself.",
        "Ist das Laufwerk angeschlossen? Sobald die Datei wieder da ist, wird sie von selbst "
        "gelesen.",
    ),
    "stop_unreadable": (
        "This library could not be read",
        "Diese Bibliothek konnte nicht gelesen werden",
    ),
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
    "page_add": ("Add keywords", "Stichwörter ergänzen"),
    "page_keywords": ("Keywords in the library", "Vorhandene Stichwörter"),
    "page_keywords_count": (
        "Keywords in the library ({n} red)",
        "Vorhandene Stichwörter ({n} rot)",
    ),
    "kw_explain": (
        "Every keyword of the library. Red is very probably a mistake, yellow deserves a look. "
        "Green means nothing stood out, not that the word fits the pictures. Nothing in the "
        "library changes before you confirm it under “Correct…”.",
        "Alle Stichwörter der Bibliothek. Rot ist sehr wahrscheinlich ein Fehler, Gelb bitte "
        "ansehen. Grün heißt, dass nichts auffiel, nicht, dass das Wort zu den Bildern passt. "
        "Geändert wird erst etwas, wenn du es unter „Berichtigen…“ bestätigst.",
    ),
    "kw_search": ("Search keywords", "Stichwörter durchsuchen"),
    "kw_show_all": ("Show all", "Alle zeigen"),
    "kw_show_open": ("Red and yellow", "Rot und Gelb"),
    "kw_show_red": ("Red only", "Nur Rot"),
    "kw_show_yellow": ("Yellow only", "Nur Gelb"),
    "kw_show_green": ("Green only", "Nur Grün"),
    "kw_show_unknown": ("Not in the dictionary", "Dem Wörterbuch unbekannt"),
    "kw_level": ("Assessment", "Bewertung"),
    "kw_name": ("Keyword", "Stichwort"),
    "kw_below": ("Below", "Unter"),
    "kw_photos": ("Photos", "Fotos"),
    "kw_why": ("Why", "Warum"),
    "kw_proposal": ("Proposal", "Vorschlag"),
    "kw_count": (
        "{n} keywords: {r} red, {y} yellow, {g} green",
        "{n} Stichwörter: {r} rot, {y} gelb, {g} grün",
    ),
    "kw_choose": ("Choose a library above.", "Bitte oben eine Bibliothek wählen."),
    "kw_none": (
        "This library has no keywords yet.",
        "Diese Bibliothek hat noch keine Stichwörter.",
    ),
    "kw_locked": (
        "Cannot be read just now, see the notice above.",
        "Gerade nicht lesbar, siehe den Hinweis oben.",
    ),
    "kw_confirm": ("It is right", "Ist richtig so"),
    "kw_unconfirm": ("Point out again", "Wieder melden"),
    "kw_confirm_tip": (
        "Turns the selected keywords green and remembers it beside the library. Several can be "
        "selected with ⌘ or Ctrl.",
        "Stellt die ausgewählten Stichwörter auf Grün und merkt es sich neben der Bibliothek. "
        "Mehrere lassen sich mit ⌘ oder Strg auswählen.",
    ),
    "correct": ("Correct…", "Berichtigen…"),
    "correct_tip": (
        "Renames keywords or merges two that mean the same. Select them first, or go through "
        "the proposals.",
        "Benennt Stichwörter um oder führt zwei gleichbedeutende zusammen. Vorher auswählen "
        "oder die Vorschläge durchgehen.",
    ),
    "correct_title": ("Correct keywords", "Stichwörter berichtigen"),
    "correct_explain": (
        "Tick what should be changed; double-click “Becomes” to change a name. The name of a "
        "keyword that is there already merges the two. A comma makes several keywords. Nothing "
        "happens before you have confirmed once more.",
        "Ankreuzen, was geändert werden soll; ein Doppelklick auf „Wird zu“ ändert den Namen. "
        "Gibt es das Stichwort schon, werden beide zusammengeführt. Ein Komma macht mehrere "
        "Stichwörter daraus. Vorher wird noch einmal nachgefragt.",
    ),
    "correct_col": ("Keyword", "Stichwort"),
    "correct_rename": ("{o} → {n}: renamed, {p} photos", "{o} → {n}: umbenannt, {p} Fotos"),
    "correct_merge": (
        "{o} → {n}: {p} photos get “{n}”, “{o}” goes",
        "{o} → {n}: {p} Fotos bekommen „{n}“, „{o}“ entfällt",
    ),
    "correct_smart": (
        "ATTENTION: these smart collections look for one of the old words and may find nothing "
        "afterwards: {l}. Please change their rules in Lightroom.",
        "ACHTUNG: Diese Smart-Sammlungen suchen nach einem der alten Wörter und finden danach "
        "eventuell nichts mehr: {l}. Bitte ihre Regeln in Lightroom anpassen.",
    ),
    "correct_confirm_title": ("Correct these keywords?", "Diese Stichwörter berichtigen?"),
    "correct_confirm": (
        "{s}\n\nLibrary: “{l}”. First a copy of the library file is made and checked. This run "
        "can be taken back later. Please leave Lightroom closed until it is done.",
        "{s}\n\nBibliothek: „{l}“. Zuerst wird die Bibliotheksdatei kopiert und die Kopie "
        "geprüft. Dieser Lauf lässt sich später zurücknehmen. Lightroom bitte geschlossen "
        "lassen, bis er fertig ist.",
    ),
    "correct_yes": ("Correct", "Berichtigen"),
    "corrected": (
        "Done and checked. Keywords corrected: {n}. Backup: {b}",
        "Fertig und geprüft. Stichwörter berichtigt: {n}. Sicherung: {b}",
    ),
    "corrected_folders": (
        "Folder names still say the old word. So that it does not come back, this is "
        "remembered for the library: {s}",
        "In Ordnernamen steht noch das alte Wort. Damit es nicht wiederkommt, gilt für diese "
        "Bibliothek künftig: {s}",
    ),
    "outcome_corrected": (
        "Check passed. Keywords corrected: {n}, photographs concerned: {p}.",
        "Prüfung bestanden. Stichwörter berichtigt: {n}, betroffene Fotos: {p}.",
    ),
    "outcome_corrected_back": (
        "Check passed. Keywords as they were before: {n}.",
        "Prüfung bestanden. Stichwörter wieder wie vorher: {n}.",
    ),
    "undo_correct_confirm": (
        "The run of {w} corrected {n} keywords in “{l}”. They get their old names and "
        "photographs back. Whatever you have done in Lightroom since then stays as it is.",
        "Der Lauf vom {w} hat in „{l}“ {n} Stichwörter berichtigt. Sie bekommen ihre alten "
        "Namen und Fotos zurück. Was du seitdem in Lightroom getan hast, bleibt, wie es ist.",
    ),
    "history_corrected": (
        "Keywords corrected: {n}, on {p} photographs",
        "Stichwörter berichtigt: {n}, an {p} Fotos",
    ),
    "kw_save": ("Save as list…", "Als Liste speichern…"),
    "kw_file": ("{l} keywords.csv", "{l} Stichwörter.csv"),
    "history": ("History…", "Verlauf…"),
    "history_tip": (
        "Every earlier run on this library: what it did, and taking back one or several.",
        "Alle bisherigen Läufe auf dieser Bibliothek: was sie getan haben, und einen oder "
        "mehrere davon zurücknehmen.",
    ),
    "history_title": ("History", "Verlauf"),
    "history_explain": (
        "Select a run to see what it did. Tick the ones to take back; the newest goes first. "
        "Only what the run did is reversed. Your work in Lightroom since then stays.",
        "Einen Lauf auswählen zeigt, was er getan hat. Ankreuzen, was zurückgenommen werden "
        "soll; der neueste kommt zuerst dran. Rückgängig wird nur, was der Lauf getan hat. "
        "Deine Arbeit in Lightroom seitdem bleibt.",
    ),
    "history_when": ("When", "Wann"),
    "history_what": ("What", "Was"),
    "history_state": ("State", "Stand"),
    "history_renamed": ("Folders renamed: {n}", "Ordner umbenannt: {n}"),
    "history_added": (
        "Keywords added: {a} assignments on {p} photographs",
        "Stichwörter ergänzt: {a} Zuordnungen an {p} Fotos",
    ),
    "history_done": ("done", "ausgeführt"),
    "history_locked": ("done; library not free", "ausgeführt; Bibliothek nicht frei"),
    "history_undone": ("taken back", "zurückgenommen"),
    "history_cut": ("cut short", "unterbrochen"),
    "history_nothing": ("changed nothing", "nichts geändert"),
    "history_keyword": ("{k}: {n} photographs", "{k}: {n} Fotos"),
    "history_keyword_new": (
        "{k}: {n} photographs (new keyword)",
        "{k}: {n} Fotos (neues Stichwort)",
    ),
    "history_folders": ("In the folders:", "In den Ordnern:"),
    "history_close": ("Close", "Schließen"),
    "history_undo": ("Take back ticked ones… ({n})", "Angekreuzte zurücknehmen… ({n})"),
    "history_confirm_title": ("Take back these runs?", "Diese Läufe zurücknehmen?"),
    "history_confirm": (
        "{s}\n\nThe newest goes first. Before each one the library is copied and checked. "
        "Please leave Lightroom closed until it is done.",
        "{s}\n\nDer neueste kommt zuerst dran. Vor jedem wird die Bibliothek kopiert und "
        "geprüft. Bitte Lightroom geschlossen lassen, bis es fertig ist.",
    ),
    "outcome_history": (
        "Check passed: {n} runs taken back.",
        "Prüfung bestanden: {n} Läufe zurückgenommen.",
    ),
    "outcome_history_part": (
        "{n} of {m} runs taken back, then stopped. Please read the message below.",
        "{n} von {m} Läufen zurückgenommen, dann angehalten. Bitte die Meldung unten lesen.",
    ),
    "rename": ("Rename folders…", "Ordner umbenennen…"),
    "rename_tip": (
        "Gives folders a better name, on the disk and in the library together. Best done "
        "before adding keywords.",
        "Gibt Ordnern einen besseren Namen, auf der Platte und in der Bibliothek zugleich. Am "
        "besten, bevor Stichwörter ergänzt werden.",
    ),
    "rename_title": ("Rename folders", "Ordner umbenennen"),
    "rename_explain": (
        "Tick the folders to rename; double-click “Becomes” to change a name. The folder is "
        "renamed on the disk and in the library together. Nothing happens before you have "
        "confirmed once more. Keywords given already stay as they are.",
        "Ankreuzen, was umbenannt werden soll; ein Doppelklick auf „Wird zu“ ändert den Namen. "
        "Der Ordner wird auf der Platte und in der Bibliothek zugleich umbenannt. Vorher wird "
        "noch einmal gefragt. Schon vergebene Stichwörter bleiben, wie sie sind.",
    ),
    "rename_col": ("Folder", "Ordner"),
    "rename_use": ("Next…", "Weiter…"),
    "why_folder": ("Spelling", "Schreibweise"),
    "why_dictionary": (
        "Perhaps meant like this (dictionary)",
        "Vielleicht so gemeint (Wörterbuch)",
    ),
    "why_disputed": (
        "Stays: “{o}” in the library is not in the dictionary",
        "Bleibt so: „{o}“ in der Bibliothek kennt das Wörterbuch nicht",
    ),
    "why_unknown": ("Not in the dictionary: {w}", "Dem Wörterbuch unbekannt: {w}"),
    "why_right": ("You said it is right", "Von dir bestätigt"),
    "names_right_tip": (
        "The doubtful words in the selected rows are not pointed out again in this library. "
        "Remembered at once, beside the library.",
        "Die fraglichen Wörter in den markierten Zeilen werden in dieser Bibliothek nicht mehr "
        "gemeldet. Das wird sofort neben der Bibliothek gemerkt.",
    ),
    "why_selected": ("Selected", "Ausgewählt"),
    "rename_confirm_title": ("Rename these folders?", "Diese Ordner umbenennen?"),
    "rename_confirm": (
        "{s}\n\n{p} photographs in the library “{l}” are concerned.\n\nFirst a copy of the "
        "library file is made and checked. This run can be taken back later. Please leave "
        "Lightroom closed until it is done.",
        "{s}\n\nBetroffen sind {p} Fotos in der Bibliothek „{l}“.\n\nZuerst wird eine Kopie "
        "der Bibliotheksdatei angelegt und geprüft. Der Lauf lässt sich später zurücknehmen. "
        "Bitte Lightroom geschlossen lassen, bis es fertig ist.",
    ),
    "rename_more": ("and {n} more", "und {n} weitere"),
    "rename_shared": (
        "ATTENTION: these libraries use the folders as well and will not find their photographs "
        "there afterwards: {l}",
        "ACHTUNG: Auch diese Bibliotheken benutzen die Ordner und finden ihre Fotos dort "
        "danach nicht mehr: {l}",
    ),
    "rename_unread": (
        "Could not be asked whether they use the folders as well: {l}",
        "Nicht geprüft werden konnte, ob auch diese die Ordner benutzen: {l}",
    ),
    "rename_yes": ("Rename", "Umbenennen"),
    "renamed": (
        "Done and checked: {n} folders renamed. Backup: {b}",
        "Fertig und geprüft: {n} Ordner umbenannt. Sicherung: {b}",
    ),
    "interrupted": (
        "An earlier renaming was cut short. “Take back last run…” puts disk and library in "
        "line again.",
        "Ein früheres Umbenennen wurde unterbrochen. „Letzten Lauf zurücknehmen…“ bringt Platte "
        "und Bibliothek wieder in Einklang.",
    ),
    "undo_rename_confirm": (
        "The run of {w} renamed {n} folders in “{l}”. They get their old names back, on the "
        "disk and in the library.",
        "Der Lauf vom {w} hat in „{l}“ {n} Ordner umbenannt. Sie bekommen ihre alten Namen "
        "zurück, auf der Platte und in der Bibliothek.",
    ),
    "outcome_renamed": (
        "Check passed: {n} folders renamed, disk and library agree.",
        "Prüfung bestanden: {n} Ordner umbenannt, Platte und Bibliothek stimmen überein.",
    ),
    "outcome_renamed_back": (
        "Check passed: {n} folders have their old names back.",
        "Prüfung bestanden: {n} Ordner heißen wieder wie vorher.",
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
    "names_tick_proven": (
        "Tick all except the dictionary's",
        "Alle außer Wörterbuch ankreuzen",
    ),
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
