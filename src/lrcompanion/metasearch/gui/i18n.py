"""Every string the LR-MetaSearch window shows, in both languages.

Kept as one table for the same reason the folder tool keeps one: a string that
exists in one language only is invisible until somebody switches, and then it
is glaring.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

TEXT = {
    "window_title": ("LR-MetaSearch", "LR-MetaSearch"),
    "purpose": (
        "Search across every Lightroom Classic library you own — even the ones "
        "whose drive is in a cupboard.",
        "Über alle Lightroom-Classic-Bibliotheken suchen — auch über die, deren "
        "Laufwerk gerade im Schrank liegt.",
    ),
    "tab_settings": ("1 · Settings", "1 · Einstellungen"),
    "tab_libraries": ("2 · Libraries", "2 · Bibliotheken"),
    "tab_search": ("4 · Search", "4 · Suche"),
    "tab_duplicates": ("5 · Duplicates", "5 · Dubletten"),
    "tab_export": ("6 · Export", "6 · Export"),
    "tab_checkversion": ("3 · CheckVersion", "3 · CheckVersion"),
    "tab_checkversion_hint": (
        "What state each library is in, and which are behind the version Lightroom writes today.",
        "In welchem Zustand jede Bibliothek ist, und welche hinter dem Stand "
        "zurückliegen, den Lightroom heute schreibt.",
    ),
    "tab_settings_hint": (
        "Load a saved bundle of libraries, search criteria and export settings "
        "before anything else — or save the current ones under a name.",
        "Ein gespeichertes Bündel aus Bibliotheken, Suchkriterien und "
        "Exporteinstellungen laden, bevor irgendetwas anderes geschieht — oder "
        "die aktuellen unter einem Namen sichern.",
    ),
    "tab_search_hint": (
        "What to look for, across every library in the index.",
        "Wonach gesucht wird, über alle Bibliotheken im Index.",
    ),
    "tab_libraries_hint": (
        "Which libraries and drives the index knows, and when it last read them.",
        "Welche Bibliotheken und Laufwerke der Index kennt, und wann zuletzt gelesen.",
    ),
    "tab_duplicates_hint": (
        "The same photograph held more than once — a report, nothing is changed.",
        "Dasselbe Foto mehrfach vorhanden — ein Bericht, es wird nichts verändert.",
    ),
    "tab_export_hint": (
        "Turn the current search into catalogs Lightroom can merge.",
        "Aus der aktuellen Suche Kataloge machen, die Lightroom zusammenführen kann.",
    ),
    # -- settings: profiles and remembered library roots
    "settings_intro": (
        "A profile bundles which folders to scan, what to search for, and "
        "where an export goes — save the current ones under a name, or load "
        "one here first, before anything else.",
        "Ein Profil bündelt, welche Ordner eingelesen werden, wonach gesucht "
        "wird und wohin ein Export geht — die aktuellen unter einem Namen "
        "sichern, oder hier zuerst eines laden, bevor irgendetwas anderes "
        "geschieht.",
    ),
    "profile_label": ("Profile", "Profil"),
    "profile_load": ("Load", "Laden"),
    "save_settings_into": (
        "The export is done. Keep this way of working in the profile “{n}”?\n\n"
        "Library folders, search criteria and the export settings — as they are "
        "now.",
        "Der Export ist fertig. Diese Arbeitsweise im Profil „{n}“ festhalten?\n\n"
        "Bibliotheksordner, Suchkriterien und Exporteinstellungen — so, wie sie "
        "jetzt sind.",
    ),
    "save_settings_new": (
        "The export is done. Keep this way of working as a profile?\n\n"
        "Library folders, search criteria and the export settings, under a name "
        "you give it — ready to run again.",
        "Der Export ist fertig. Diese Arbeitsweise als Profil festhalten?\n\n"
        "Bibliotheksordner, Suchkriterien und Exporteinstellungen, unter einem "
        "Namen deiner Wahl — bereit, es wieder zu tun.",
    ),
    "profile_new": ("New…", "Neu…"),
    "profile_save": ("Save", "Speichern"),
    "profile_none": ("(no profile)", "(kein Profil)"),
    "profile_new_prompt": (
        "A name for this way of working — the library folders, what to search "
        "for, and where an export goes:",
        "Ein Name für diese Arbeitsweise — die Bibliotheksordner, wonach gesucht "
        "wird und wohin ein Export geht:",
    ),
    "profile_overwrite": (
        "A profile called “{n}” already exists. Replace it?",
        "Ein Profil namens „{n}“ gibt es bereits. Ersetzen?",
    ),
    "profile_pick_first": (
        "Choose a profile to save into, or use “New…” to make one.",
        "Bitte ein Profil zum Hineinspeichern wählen — oder mit „Neu…“ eines anlegen.",
    ),
    "profile_delete": ("Delete", "Löschen"),
    "profile_export": ("Export…", "Exportieren…"),
    "profile_import": ("Import…", "Importieren…"),
    "profile_files": ("Profiles (*.json)", "Profile (*.json)"),
    "profile_exported": ("Exported “{n}” to {p}.", "„{n}“ nach {p} exportiert."),
    "profile_imported": ("Imported into {p}.", "Nach {p} importiert."),
    "profile_replace_confirm": (
        "A profile of that name is already saved. Replace it?",
        "Ein Profil dieses Namens ist schon gespeichert. Ersetzen?",
    ),
    "profile_name_prompt": ("Name for this profile:", "Name für dieses Profil:"),
    "profile_saved": ("Saved profile “{n}”.", "Profil „{n}“ gespeichert."),
    "profile_loaded": ("Loaded profile “{n}”.", "Profil „{n}“ geladen."),
    "profile_deleted": ("Deleted profile “{n}”.", "Profil „{n}“ gelöscht."),
    "profile_delete_confirm": (
        "Delete profile “{n}”? This cannot be undone.",
        "Profil „{n}“ löschen? Das lässt sich nicht rückgängig machen.",
    ),
    "no_profile_selected": ("Choose a profile first.", "Bitte zuerst ein Profil wählen."),
    "roots_group": ("Library folders in this profile", "Bibliotheksordner in diesem Profil"),
    # -- drives: what is attached, and what the index should make of it
    "check_drives": ("Check drives", "Laufwerke prüfen"),
    "drives_mended": (
        "{n} librar(ies) found again where their drive actually is.",
        "{n} Bibliothek(en) dort wiedergefunden, wo ihr Laufwerk wirklich ist.",
    ),
    "drives_new": ("Not read in yet: {l}.", "Noch nicht eingelesen: {l}."),
    "drives_absent": (
        "{n} drive(s) not attached — their libraries stay searchable.",
        "{n} Laufwerk(e) nicht angeschlossen — ihre Bibliotheken bleiben durchsuchbar.",
    ),
    "drives_read_in": (
        "A drive the index has never read is attached:\n  {l}\n\nAdd it to the "
        "library folders and read it in? Nothing on it is written to.",
        "Ein Laufwerk, das der Index noch nie gelesen hat, ist angeschlossen:\n  {l}"
        "\n\nZu den Bibliotheksordnern hinzufügen und einlesen? Es wird nichts "
        "darauf geschrieben.",
    ),
    "excludes_group": ("Folders to walk past", "Ordner, die übergangen werden"),
    # -- taking a library back out of the index
    "forget_selected": ("Remove from index", "Aus dem Index entfernen"),
    "forget_exports": ("Remove export copies", "Exportkopien entfernen"),
    "pick_a_library": ("Choose a library first.", "Bitte zuerst eine Bibliothek wählen."),
    "forget_confirm": (
        "Remove {n} librar(ies) from the index?\n  {l}\n\nOnly the index forgets "
        "them; not one file is touched. Read them in again and they come back.",
        "{n} Bibliothek(en) aus dem Index entfernen?\n  {l}\n\nNur der Index "
        "vergisst sie; keine einzige Datei wird angefasst. Erneutes Einlesen holt "
        "sie zurück.",
    ),
    "forget_exports_confirm": (
        "{n} librar(ies) in the index are copies this tool exported:\n  {l}\n\n"
        "They make every photograph in them turn up twice in a search. Remove them "
        "from the index? No file is touched.",
        "{n} Bibliothek(en) im Index sind Kopien, die dieses Werkzeug exportiert "
        "hat:\n  {l}\n\nDadurch taucht jedes Foto darin doppelt in der Suche auf. "
        "Aus dem Index entfernen? Es wird keine Datei angefasst.",
    ),
    "forget_no_exports": (
        "No export copies in the index.",
        "Keine Exportkopien im Index.",
    ),
    "forget_done": ("{n} librar(ies) removed from the index.", "{n} Bibliothek(en) entfernt."),
    "excludes_hint": (
        "Anything inside the folders above that a scan should not look at. A folder "
        "this tool has written an export into is walked past anyway — it says so "
        "itself — so this is for the rest. A pattern may use * and ?.",
        "Alles innerhalb der Ordner oben, was beim Einlesen nicht betrachtet werden "
        "soll. Ein Ordner, in den dieses Werkzeug einen Export geschrieben hat, wird "
        "ohnehin übergangen — er sagt es selbst —, dies ist für den Rest. Ein Muster "
        "darf * und ? enthalten.",
    ),
    "exclude_add": ("Add folder…", "Ordner hinzufügen…"),
    "exclude_add_pattern": ("Add pattern…", "Muster hinzufügen…"),
    "exclude_remove": ("Remove", "Entfernen"),
    "exclude_where": (
        "Which folder should be walked past?",
        "Welcher Ordner soll übergangen werden?",
    ),
    "exclude_pattern_prompt": (
        "A name or pattern to walk past, for example “_TEST” or “*-Auswahl”:",
        "Name oder Muster zum Übergehen, zum Beispiel „_TEST“ oder „*-Auswahl“:",
    ),
    "add_root": ("Add folder…", "Ordner hinzufügen…"),
    "remove_root": ("Remove selected", "Ausgewählte entfernen"),
    "scan_all_roots": ("Scan all of these now", "Alle jetzt einlesen"),
    "no_roots_yet": (
        "No folders remembered yet — add one, or read a library in on the Libraries tab.",
        "Noch keine Ordner gemerkt — einen hinzufügen oder im Reiter „Bibliotheken“ einlesen.",
    ),
    # -- criteria
    "criteria": ("What to look for", "Wonach gesucht wird"),
    "keywords": ("Keywords (all of them)", "Stichwörter (alle davon)"),
    "keywords_hint": ("comma separated", "kommagetrennt"),
    "any_keywords": ("Keywords (any of them)", "Stichwörter (eines genügt)"),
    "text": ("File name or folder", "Dateiname oder Ordner"),
    "camera": ("Camera", "Kamera"),
    "lens": ("Lens", "Objektiv"),
    "catalog": ("Library", "Bibliothek"),
    "extension": ("Extension", "Dateiendung"),
    "since": ("Captured from", "Aufgenommen ab"),
    "until": ("Captured until", "Aufgenommen bis"),
    "any_date": ("any date", "beliebig"),
    "min_rating": ("At least", "Mindestens"),
    "stars": ("{n} star(s)", "{n} Stern(e)"),
    "no_stars": ("any rating", "beliebig"),
    "iso": ("ISO", "ISO"),
    "focal_length": ("Focal length (mm)", "Brennweite (mm)"),
    "with_gps": ("Only with a position", "Nur mit Position"),
    "copies_mode": ("Copies", "Kopien"),
    "copies_originals": ("Originals only", "Nur Originale"),
    "copies_include": ("Include virtual copies", "Virtuelle Kopien einschließen"),
    "copies_only": ("Virtual copies only", "Nur virtuelle Kopien"),
    "search": ("Search", "Suchen"),
    "clear": ("Clear", "Zurücksetzen"),
    "keyword_filter_hint": ("Filter…", "Filtern…"),
    # -- criteria taken from a list of what the index holds
    "folder_part": ("Folder name", "Ordnername"),
    "name_part": ("Part of the file name", "Teil des Dateinamens"),
    "extension_format": ("Extension / Format", "Endung / Format"),
    "catalog_volume": ("Library / Drive", "Bibliothek / Laufwerk"),
    "year_month": ("Year / Month", "Jahr / Monat"),
    "rating_color": ("Stars / Colour", "Sterne / Farbe"),
    "aperture": ("Aperture", "Blende"),
    "bands": ("Ranges", "Bereiche"),
    # -- what Lightroom decided about the photograph (r29.0.0)
    "keyword_path": ("Keyword branch", "Stichwort-Ast"),
    "pick_edited": ("Flag / Edited", "Flag / Bearbeitung"),
    # -- what was done to a photograph (r41.0.0)
    "masks_edits": ("Masks / Edits", "Masken / Bearbeitungen"),
    "mask_kinds": ("Masks", "Masken"),
    "edit_aspects": ("Edits", "Bearbeitungen"),
    "mask_ai_subject": ("AI: Subject", "KI: Motiv"),
    "mask_ai_sky": ("AI: Sky", "KI: Himmel"),
    "mask_ai_background": ("AI: Background", "KI: Hintergrund"),
    "mask_ai_people": ("AI: People", "KI: Person"),
    "mask_ai_object": ("AI: Object", "KI: Objekt"),
    "mask_ai_landscape": ("AI: Landscape", "KI: Landschaft"),
    "mask_ai_other": ("AI: other", "KI: sonstige"),
    "mask_brush": ("Brush", "Pinsel"),
    "mask_linear": ("Linear gradient", "Linearer Verlauf"),
    "mask_radial": ("Radial gradient", "Radialer Verlauf"),
    "mask_other": ("Other mask", "Andere Maske"),
    "mask_none": ("No mask", "Keine Maske"),
    "aspect_retouch": ("Retouched", "Retuschiert"),
    "aspect_cropped": ("Cropped", "Beschnitten"),
    "aspect_grayscale": ("Black and white", "Schwarzweiß"),
    "aspect_point_color": ("Point colour", "Punktfarbe"),
    "aspect_hdr": ("HDR", "HDR"),
    "pick": ("Flag", "Flag"),
    "edited": ("Edited", "Bearbeitung"),
    "flag_picked": ("picked", "markiert"),
    "flag_unflagged": ("unflagged", "unmarkiert"),
    "flag_rejected": ("rejected", "abgelehnt"),
    "state_edited": ("edited", "bearbeitet"),
    "state_untouched": ("untouched", "unbearbeitet"),
    "branch_included": (
        "A branch stands for everything below it. Ticking one does not tick its "
        "children — it does not need to.",
        "Ein Ast steht für alles darunter. Ihn anzuhaken hakt die Unterpunkte nicht "
        "mit an — das ist auch nicht nötig.",
    ),
    "read_before": (
        "{n} librar(ies) were read before flags, edits and the keyword hierarchy were "
        "known. Their photographs are not counted here. Read them in again on the "
        "Libraries tab, with their drives attached.",
        "{n} Bibliothek(en) wurden eingelesen, bevor Flags, Bearbeitungsstand und "
        "Stichworthierarchie bekannt waren. Ihre Fotos zählen hier nicht mit. Im Reiter "
        "„Bibliotheken“ mit angeschlossenem Laufwerk erneut einlesen.",
    ),
    "col_detail": ("Knows", "Kennt"),
    "detail_current": ("everything", "alles"),
    "detail_old": ("no flags", "keine Flags"),
    "format": ("Format", "Format"),
    "volume": ("Drive", "Laufwerk"),
    "year": ("Year", "Jahr"),
    "month": ("Month", "Monat"),
    "ratings": ("Stars", "Sterne"),
    "color": ("Colour", "Farbe"),
    "pick_from_list": (
        "Choose from what the index actually holds — with how often each occurs",
        "Aus dem wählen, was der Index wirklich enthält — mit der Häufigkeit dazu",
    ),
    "pick_all": ("Tick all shown", "Alle gezeigten anhaken"),
    "pick_none": ("Untick all", "Alle abwählen"),
    "pick_ok": ("Use these", "Übernehmen"),
    "picked": ("{n} chosen", "{n} gewählt"),
    "no_value": ("(none)", "(keine)"),
    "counted_under": (
        "Counted under the other criteria set here — so a number always leads somewhere.",
        "Gezählt unter den übrigen hier gesetzten Kriterien — eine Zahl führt also immer "
        "irgendwohin.",
    ),
    "no_index_yet": (
        "Nothing to choose from yet — read a library in first.",
        "Noch nichts zur Auswahl — bitte zuerst eine Bibliothek einlesen.",
    ),
    # -- results
    "col_file": ("File", "Datei"),
    "col_catalog": ("Library", "Bibliothek"),
    "col_captured": ("Captured", "Aufnahme"),
    "col_camera": ("Camera", "Kamera"),
    "col_rating": ("★", "★"),
    "col_drive": ("Drive", "Laufwerk"),
    "col_folder": ("Folder", "Ordner"),
    "col_keywords": ("Keywords", "Stichwörter"),
    "hits": ("{n} match(es), showing {s}", "{n} Treffer, davon {s} gezeigt"),
    "no_hits": ("Nothing matches.", "Nichts gefunden."),
    "give_a_criterion": (
        "Give at least one criterion.",
        "Bitte mindestens ein Kriterium angeben.",
    ),
    "not_attached": (
        "! not where the catalog says — the drive may be detached, or the library "
        "was moved without telling Lightroom",
        "! nicht dort, wo der Katalog sagt — Laufwerk nicht angeschlossen, oder die "
        "Bibliothek wurde verschoben, ohne es Lightroom zu sagen",
    ),
    # -- libraries
    "scan": ("Read libraries in…", "Bibliotheken einlesen…"),
    # -- keeping the index up to date (r30.0.0)
    "refresh_all": ("Refresh everything", "Alles auffrischen"),
    "refresh_stale": ("Catch up the old ones", "Nur Veraltete nachholen"),
    "rebuild": ("Rebuild…", "Neu aufbauen…"),
    "discard": ("Discard everything…", "Alles verwerfen…"),
    "refresh_all_hint": (
        "Read every library the index knows, again, wherever it recorded them — no "
        "folder to choose. Marks and groups survive.",
        "Jede dem Index bekannte Bibliothek erneut einlesen, dort wo er sie vermerkt "
        "hat — ohne Ordnerwahl. Markierungen und Gruppen bleiben erhalten.",
    ),
    "refresh_stale_hint": (
        "Only the libraries read before this revision knew about flags, edits and the "
        "keyword hierarchy.",
        "Nur die Bibliotheken, die eingelesen wurden, bevor Flags, Bearbeitungsstand "
        "und Stichworthierarchie bekannt waren.",
    ),
    "rebuild_hint": (
        "Empty the index and read every known library in again. Marks, groups and "
        "saved searches survive.",
        "Den Index leeren und jede bekannte Bibliothek neu einlesen. Markierungen, "
        "Gruppen und gespeicherte Suchen bleiben erhalten.",
    ),
    "discard_hint": (
        "Empty the index completely, marks, groups and saved searches included.",
        "Den Index vollständig leeren, samt Markierungen, Gruppen und gespeicherten Suchen.",
    ),
    "rebuild_confirm": (
        "Empty the index and read all {n} known librar(ies) in again?\n\n"
        "Marks, groups and saved searches are kept and re-attached afterwards. "
        "A library whose drive is not attached cannot be read back in — its entry "
        "will be gone until you scan it again.",
        "Den Index leeren und alle {n} bekannten Bibliothek(en) neu einlesen?\n\n"
        "Markierungen, Gruppen und gespeicherte Suchen bleiben erhalten und werden "
        "danach wieder angeheftet. Eine Bibliothek, deren Laufwerk nicht "
        "angeschlossen ist, kann nicht zurückgelesen werden — ihr Eintrag fehlt dann, "
        "bis du sie erneut einliest.",
    ),
    "discard_confirm": (
        "Discard the whole index — {p} photograph(s) from {c} librar(ies), and every "
        "mark, group and saved search?\n\nThis cannot be undone. Everything has to be "
        "read in again, which needs the drives attached.",
        "Den gesamten Index verwerfen — {p} Foto(s) aus {c} Bibliothek(en), dazu jede "
        "Markierung, Gruppe und gespeicherte Suche?\n\nDas lässt sich nicht rückgängig "
        "machen. Alles muss neu eingelesen werden, wozu die Laufwerke angeschlossen "
        "sein müssen.",
    ),
    "refresh_done": (
        "Read {r} librar(ies) again; {s} could not be reached. The index holds {p} photographs.",
        "{r} Bibliothek(en) erneut gelesen, {s} nicht erreichbar. Der Index enthält {p} Fotos.",
    ),
    "refresh_unreachable": (
        "Not reachable, left untouched: {n}",
        "Nicht erreichbar, unverändert gelassen: {n}",
    ),
    "refresh_nothing": (
        "Nothing to read again — the index knows no library yet.",
        "Nichts erneut einzulesen — der Index kennt noch keine Bibliothek.",
    ),
    "refresh_nothing_stale": (
        "Every library is already up to date.",
        "Alle Bibliotheken sind bereits auf dem neuesten Stand.",
    ),
    "curation_kept": (
        "{n} mark(s) and group membership(s) re-attached.",
        "{n} Markierung(en) und Gruppenzugehörigkeit(en) wieder angeheftet.",
    ),
    "discard_done": ("The index is empty.", "Der Index ist leer."),
    "scan_running": ("Reading {n}…", "Liest {n}…"),
    "scan_where": ("Choose a folder or a drive to look in", "Ordner oder Laufwerk zum Durchsuchen"),
    "scan_done": (
        "Read {r} librar(ies); {c} were copies. The index holds {p} photographs.",
        "{r} Bibliothek(en) gelesen, {c} davon Kopien. Der Index enthält {p} Fotos.",
    ),
    "drives": ("Drives", "Laufwerke"),
    "libraries": ("Libraries", "Bibliotheken"),
    "col_drive_id": ("Identifier", "Kennung"),
    "col_certain": ("How", "Woher"),
    "certain": ("from the system", "vom System"),
    "guessed": ("guessed", "geraten"),
    "attached": ("attached", "angeschlossen"),
    "detached": ("not attached", "nicht angeschlossen"),
    "col_photos": ("Photographs", "Fotos"),
    "col_read": ("Last read", "Zuletzt gelesen"),
    "col_state": ("State", "Zustand"),
    "state_copy": ("a copy", "Kopie"),
    "state_current": ("current", "aktuell"),
    "show_copies": (
        "Show libraries judged to be copies",
        "Als Kopien erkannte Bibliotheken zeigen",
    ),
    "index_empty": (
        "The index is empty. Read some libraries in first.",
        "Der Index ist leer. Bitte zuerst Bibliotheken einlesen.",
    ),
    "index_file": ("Index file", "Indexdatei"),
    "index_place": ("Change place …", "Ort ändern …"),
    "index_place_hint": (
        "Keep the index in another folder. It is copied there; the file here stays.",
        "Den Index in einem anderen Ordner führen. Er wird dorthin kopiert, die Datei "
        "hier bleibt liegen.",
    ),
    "index_place_named": (
        "This window was started with --index, which applies to this start only.",
        "Dieses Fenster wurde mit --index gestartet; das gilt nur für diesen Start.",
    ),
    "index_place_pick": ("Folder for the index", "Ordner für den Index"),
    "index_standard": ("Standard place", "Standardort"),
    "index_standard_hint": ("Back to {p}", "Zurück zu {p}"),
    "index_same_place": ("The index is already at {p}.", "Der Index liegt schon unter {p}."),
    "index_not_there": (
        "The index is kept at {p}, which is not there right now. Attach its drive and open "
        "this window again, or choose another place on the Libraries tab.",
        "Der Index liegt unter {p}, und das ist zurzeit nicht erreichbar. Bitte das Laufwerk "
        "anschließen und dieses Fenster neu öffnen, oder im Reiter Bibliotheken einen "
        "anderen Ort wählen.",
    ),
    "index_nothing_to_copy": (
        "There is no index at {p} to copy, and none in the folder you chose.",
        "Unter {p} gibt es keinen Index zum Kopieren, und im gewählten Ordner auch keinen.",
    ),
    "index_holds": (
        "{c} libraries, {p} photographs, last read {d}",
        "{c} Bibliotheken, {p} Fotos, zuletzt gelesen {d}",
    ),
    "index_copy_ask": (
        "Copy the index here and use it from now on?\n{p}",
        "Den Index hierhin kopieren und ab jetzt dort führen?\n{p}",
    ),
    "index_copy_detail": (
        "This applies to every tool in the suite. The file at {o} stays where it is. "
        "On an external drive, the index is there only while the drive is attached.",
        "Das gilt für alle Werkzeuge der Suite. Die Datei unter {o} bleibt liegen. "
        "Auf einem externen Laufwerk ist der Index nur da, solange es angeschlossen ist.",
    ),
    "index_found_ask": (
        "There is already an index in this folder. Which one should it be?\n{p}",
        "In diesem Ordner liegt schon ein Index. Welcher soll gelten?\n{p}",
    ),
    "index_there": ("The one there: {w}", "Der dort: {w}"),
    "index_ours": ("The one in use: {w}", "Der bisherige: {w}"),
    "index_aside": (
        "If the one in use is copied there, the other is kept under a dated name.",
        "Wird der bisherige dorthin kopiert, bleibt der andere unter einem Namen mit "
        "Datum erhalten.",
    ),
    "cancel": ("Cancel", "Abbrechen"),
    "index_use_it": ("Use the one there", "Den dort benutzen"),
    "index_copy_here": ("Copy here", "Hierhin kopieren"),
    "index_copy_over": ("Copy the one in use", "Den bisherigen kopieren"),
    "index_moved": (
        "The index is now kept at {p}. Windows that are already open keep the old one "
        "until they are opened again.",
        "Der Index liegt jetzt unter {p}. Bereits offene Fenster behalten den alten, "
        "bis sie neu geöffnet werden.",
    ),
    "index_left": (
        "The index at {p} was left where it is and is no longer used.",
        "Der Index unter {p} bleibt liegen und wird nicht mehr benutzt.",
    ),
    # -- duplicates
    "find_duplicates": ("Look for duplicates", "Nach Dubletten suchen"),
    "across_only": ("Only across libraries", "Nur über Bibliotheken hinweg"),
    "near_instead": ("Bursts and brackets instead", "Stattdessen Serien und Reihen"),
    "dup_summary": (
        "{g} group(s) of identical files, {s} surplus copies, {a} spanning libraries.",
        "{g} Gruppe(n) gleicher Dateien, {s} überzählige Kopien, {a} über Bibliotheken hinweg.",
    ),
    "dup_note": (
        "A report. Nothing is changed, and nothing is deleted.",
        "Ein Bericht. Es wird nichts verändert und nichts gelöscht.",
    ),
    "no_similarity": (
        "Visual similarity is not offered: it needs the pixels, and reading a raw "
        "file needs a decoder this tool does not ship.",
        "Visuelle Ähnlichkeit gibt es hier nicht: Sie braucht die Bildpunkte, und ein "
        "RAW-Format zu lesen braucht einen Decoder, den dieses Werkzeug nicht mitbringt.",
    ),
    # -- export
    "export_intro": (
        "Every library the search touched is copied, and the copy reduced to the "
        "photographs found. The originals are only read.",
        "Jede Bibliothek, die die Suche berührt, wird kopiert und die Kopie auf die "
        "gefundenen Fotos verkleinert. Die Originale werden nur gelesen.",
    ),
    "export_target": ("Into this empty folder", "In diesen leeren Ordner"),
    "with_data": (
        "Take the .lrcat-data directory along (Lightroom needs it)",
        "Das Verzeichnis .lrcat-data mitnehmen (Lightroom braucht es)",
    ),
    "with_data_hint": (
        "Lightroom Classic 11 and later keeps masking data in a directory beside "
        "the catalog. It cannot be reduced and is often several times the size of "
        "the catalog — but without it Lightroom refuses the result.",
        "Lightroom Classic 11 und neuer legt Maskendaten in einem Verzeichnis "
        "neben dem Katalog ab. Es lässt sich nicht verkleinern und ist oft ein "
        "Vielfaches des Katalogs groß — ohne es verweigert Lightroom das Ergebnis.",
    ),
    # -- the export's naming, and the optional last step (O-40)
    "export_suffix": ("Add to each name", "An jeden Namen anhängen"),
    "export_suffix_hint": (
        "A copy is otherwise called exactly what the library is called, and one of "
        "them is a whole archive while the other is what a search found.",
        "Eine Kopie heißt sonst genau wie die Bibliothek — und die eine ist ein ganzes "
        "Archiv, die andere das, was eine Suche gefunden hat.",
    ),
    "merge_into_one": (
        "Finally: put the copies into one catalog",
        "Zum Schluss: die Kopien in einen Katalog zusammenführen",
    ),
    "merged_name": ("Call it", "Nennen"),
    "merged_default_name": ("Auswahl", "Auswahl"),
    "merge_hint": (
        "One catalog to open instead of several to import by hand. It is built from "
        "the copies, never from your libraries — and if it cannot be built soundly it "
        "is not handed over, leaving the copies to import the old way.",
        "Ein Katalog zum Öffnen statt mehrerer zum Von-Hand-Importieren. Er entsteht "
        "aus den Kopien, nie aus deinen Bibliotheken — und lässt er sich nicht "
        "einwandfrei bauen, wird er nicht herausgegeben; dann bleiben die Kopien zum "
        "einzelnen Importieren.",
    ),
    "merge_done": ("{n} photograph(s) in {t}.", "{n} Foto(s) in {t}."),
    "merge_masks": (
        "    Masking data carried across: {m:.0f} MB, from {s}.",
        "    Mitgenommene Maskendaten: {m:.0f} MB, aus {s}.",
    ),
    "masks_left_behind": (
        "Masking data that did not come along: {n} photograph(s) with an AI mask, "
        "whose raster data stayed beside its own library. Lightroom computes it "
        "again: Update AI Settings (⌥⌘U). {o} more carry a brush, gradient or "
        "radial mask, which lives in the develop settings and did come across — "
        "listed so you can look at them too.",
        "Nicht mitgekommene Maskendaten: {n} Foto(s) mit KI-Maske, deren Bilddaten "
        "bei der eigenen Bibliothek geblieben sind. Lightroom berechnet sie neu: "
        "KI-Einstellungen aktualisieren (⌥⌘U). Weitere {o} tragen eine Pinsel-, "
        "Verlaufs- oder Radialmaske; die steckt in den Entwicklungseinstellungen und "
        "ist mitgekommen — hier aufgeführt, damit auch sie geprüft werden können.",
    ),
    "masks_report": (
        "    The whole list is beside the catalog, in {p}.",
        "    Die vollständige Liste liegt neben dem Katalog, in {p}.",
    ),
    # -- getting AI masks back in Lightroom (confirmed by Andreas, 19 Sep 2026)
    "recompute_menu": ("Recompute AI masks in Lightroom…", "KI-Masken in Lightroom neu berechnen…"),
    "recompute_title": ("Recompute AI masks", "KI-Masken neu berechnen"),
    "recompute_after_merge": (
        "{n} photograph(s) in {t} carry an AI mask whose data stayed with its own "
        "library. Nothing is lost: Lightroom computes those masks again on request.",
        "{n} Foto(s) in {t} tragen eine KI-Maske, deren Daten bei ihrer eigenen "
        "Bibliothek geblieben sind. Verloren ist nichts: Lightroom berechnet diese "
        "Masken auf Wunsch neu.",
    ),
    "recompute_list": (
        "Which photographs: {p}, beside the catalog.",
        "Welche Fotos: {p}, neben dem Katalog.",
    ),
    "recompute_general": (
        "AI masks without their data — after a merge, a sync or a Lightroom update, "
        "marked with a red or yellow dot — can be computed again in Lightroom.",
        "KI-Masken ohne ihre Daten — nach dem Zusammenführen, einer Synchronisation "
        "oder einem Lightroom-Update, erkennbar am roten oder gelben Punkt — lassen "
        "sich in Lightroom neu berechnen.",
    ),
    "recompute_steps": (
        "One photograph: open it in Develop and choose Settings › Update AI Settings "
        "(⌥⌘U on a Mac, Ctrl+Alt+U on Windows).\n\n"
        "All at once, in Lightroom Classic:\n"
        "1. Open the catalog, go to Library and switch to the Grid (G) — in Loupe "
        "only the active photograph is updated.\n"
        "2. Choose Catalog › All Photographs (or a folder or collection) and select "
        "everything: ⌘A / Ctrl+A.\n"
        "3. Photo › Stacking › Expand All Stacks, so photographs inside stacks are "
        "included.\n"
        "4. Photo › Develop Settings › Update AI Settings (⌥⌘U / Ctrl+Alt+U).\n\n"
        "Lightroom works through them in the background and skips every photograph "
        "that needs nothing.",
        "Ein einzelnes Foto: im Entwickeln-Modul öffnen und Einstellungen › "
        "KI-Einstellungen aktualisieren wählen (⌥⌘U am Mac, Strg+Alt+U unter "
        "Windows).\n\n"
        "Alle auf einmal, in Lightroom Classic:\n"
        "1. Katalog öffnen, ins Bibliothek-Modul wechseln und die Rasteransicht "
        "wählen (G) — in der Lupenansicht wird nur das aktive Foto aktualisiert.\n"
        "2. Katalog › Alle Fotos wählen (oder einen Ordner, eine Sammlung) und alles "
        "markieren: ⌘A / Strg+A.\n"
        "3. Foto › Stapeln › Alle Stapel aufklappen, damit auch Fotos in Stapeln "
        "dabei sind.\n"
        "4. Foto › Entwicklungseinstellungen › KI-Einstellungen aktualisieren "
        "(⌥⌘U / Strg+Alt+U).\n\n"
        "Lightroom arbeitet sie im Hintergrund ab und überspringt jedes Foto, das "
        "nichts braucht.",
    ),
    "merge_open_it": (
        "Open it in Lightroom. Your libraries were only read.",
        "In Lightroom öffnen. Deine Bibliotheken wurden nur gelesen.",
    ),
    # -- when the last step was asked for and did not happen. It used to end
    #    on "export finished" with the reason buried in the log above.
    "merge_not_done": (
        "The catalogs were not put together.",
        "Die Kataloge wurden nicht zusammengeführt.",
    ),
    "merge_only_one": (
        "Only one library had anything to contribute, so there is nothing to put "
        "together. The reduced copy is ready to open.",
        "Nur eine Bibliothek hat etwas beigetragen — da gibt es nichts "
        "zusammenzuführen. Die verkleinerte Kopie kann geöffnet werden.",
    ),
    "merge_masks_refused": (
        "{n} photograph(s) carry an AI mask whose data cannot come along: only one "
        "library's store can, and that is {k}'s. These are the photographs:",
        "{n} Foto(s) tragen eine KI-Maske, deren Daten nicht mitkommen können: Nur "
        "der Speicher einer Bibliothek kann mit, und das ist der von {k}. Diese "
        "Fotos sind betroffen:",
    ),
    "merge_masks_question": (
        "{n} photograph(s) would arrive without their AI mask data: only one "
        "library's store can come along.\n\n"
        "Merge anyway? The masks from {k} come with it; the others have to be "
        "computed again in Lightroom afterwards — Update AI Settings, ⌥⌘U — and "
        "this window will say how. The photographs, develop settings, keywords and "
        "collections all come across either way. Your libraries are not touched, "
        "and the reduced copies stay where they are.\n\nThe result would be {t}, "
        "and {m:.0f} MB of masking data has to be copied into it.",
        "{n} Foto(s) kämen ohne die Daten ihrer KI-Masken an: Nur der Speicher "
        "einer Bibliothek kann mitkommen.\n\nTrotzdem zusammenführen? Die Masken aus "
        "{k} kommen mit; die übrigen lassen sich danach in Lightroom neu berechnen — "
        "KI-Einstellungen aktualisieren, ⌥⌘U —, und dieses Fenster sagt, wie. "
        "Fotos, Entwicklungseinstellungen, Stichwörter und Sammlungen kommen so oder "
        "so mit. Deine Bibliotheken werden nicht angefasst, und die verkleinerten "
        "Kopien bleiben liegen.\n\n"
        "Das Ergebnis wäre {t}; dabei sind {m:.0f} MB Maskendaten zu kopieren.",
    ),
    "merge_masks_declined": (
        "Left as separate copies. Import them into Lightroom one by one, or export "
        "in groups where only one library keeps masking data.",
        "Als einzelne Kopien belassen. Sie lassen sich der Reihe nach in Lightroom "
        "importieren — oder in Gruppen exportieren, in denen nur eine Bibliothek "
        "Maskendaten mitführt.",
    ),
    # -- CheckVersion, in the tab (O-41)
    "checkversion_intro": (
        "Read from the index this window already keeps — no library is opened. "
        "For a drive the index has never seen, use the LR-CheckVersion window.",
        "Aus dem Index gelesen, den dieses Fenster ohnehin führt — es wird keine "
        "Bibliothek geöffnet. Für ein Laufwerk, das der Index nie gesehen hat, das "
        "Fenster LR-CheckVersion benutzen.",
    ),
    "cv_look": ("Look now", "Jetzt nachsehen"),
    "col_version": ("Version", "Stand"),
    "col_folders": ("Folders", "Ordner"),
    "col_worth_knowing": ("Worth knowing", "Wissenswert"),
    "note_unreachable": ("drive not attached", "Laufwerk nicht angeschlossen"),
    "note_unreadable": ("cannot be read", "nicht lesbar"),
    "note_in_use": ("Lightroom has it open", "von Lightroom geöffnet"),
    "note_unwritten_changes": ("unwritten changes beside it", "ungeschriebene Änderungen daneben"),
    "note_behind": ("behind", "zurückliegend"),
    "note_index_behind": (
        "upgraded since the index read it",
        "seit dem Einlesen aktualisiert",
    ),
    "note_flags_unknown": ("flags not read yet", "Flags noch nicht gelesen"),
    "note_masks": ("masking data", "Maskendaten"),
    "note_unsound": ("something to look at", "etwas zu prüfen"),
    # -- the O-18 health checks, added up across the libraries that were checked
    "cv_health": ("Health checks", "Zustandsprüfung"),
    "cv_health_hint": (
        "Missing files, duplicate names, orphan photos and odd capture times. "
        "Slower: it asks the disk as well as the catalogs.",
        "Fehlende Dateien, doppelte Namen, Fotos ohne Ordner und merkwürdige "
        "Aufnahmezeiten. Langsamer: es wird auch die Festplatte gefragt.",
    ),
    "cv_health_title": ("Health:", "Zustand:"),
    "cv_health_sound": (
        "Health: nothing to report across {n} librar(ies).",
        "Zustand: in {n} Bibliothek(en) nichts zu melden.",
    ),
    "cv_health_offline_roots": (
        "{n} root folders not attached",
        "{n} Stammordner nicht erreichbar",
    ),
    "cv_health_missing_files": (
        "{n} files not where the catalog says",
        "{n} Dateien nicht am verzeichneten Ort",
    ),
    "cv_health_orphan_photographs": (
        "{n} photos whose folder is gone",
        "{n} Fotos ohne Ordner im Katalog",
    ),
    "cv_health_duplicate_names": (
        "{n} duplicate names in one folder",
        "{n} doppelte Namen in einem Ordner",
    ),
    "cv_health_future_dates": (
        "{n} capture times in the future",
        "{n} Aufnahmezeiten in der Zukunft",
    ),
    "cv_health_without_date": ("{n} without a capture time", "{n} ohne Aufnahmezeit"),
    "cv_health_empty_folders": ("{n} folders holding nothing", "{n} Ordner ohne Fotos"),
    "cv_upgrade": ("Upgrade the outdated ones…", "Veraltete aktualisieren…"),
    "cv_summary": (
        "{n} librar(ies), {p} photographs — {b} behind {v}.",
        "{n} Bibliothek(en), {p} Fotos — {b} hinter {v} zurück.",
    ),
    "cv_reread": ("Read those libraries in again", "Diese Bibliotheken neu einlesen"),
    "cv_index_behind": (
        "{n} librar(ies) were upgraded since the index read them — it is still "
        "answering with the old version.",
        "{n} Bibliothek(en) wurden aktualisiert, seit der Index sie gelesen hat — er "
        "antwortet noch mit dem alten Stand.",
    ),
    "cv_all_current": (
        "Every library is at {v}.",
        "Alle Bibliotheken stehen auf {v}.",
    ),
    "browse": ("Browse…", "Durchsuchen…"),
    "export": ("Export…", "Exportieren…"),
    "export_nothing": (
        "Search something first — the export works on what the search found.",
        "Bitte zuerst suchen — der Export arbeitet mit dem, was die Suche gefunden hat.",
    ),
    "export_confirm": (
        "{n} photograph(s) from {c} librar(ies) will be written to\n\n{p}\n\n"
        "The original catalogs are only read. Continue?",
        "{n} Foto(s) aus {c} Bibliothek(en) werden geschrieben nach\n\n{p}\n\n"
        "Die Ursprungskataloge werden nur gelesen. Fortfahren?",
    ),
    "export_done": (
        "Done. Open each in Lightroom and use File > Import from Another Catalog to merge them.",
        "Fertig. Jeden in Lightroom öffnen und über Datei > Aus anderem Katalog "
        "importieren zusammenführen.",
    ),
    # -- a name this export would take is already there. Only a name it would
    #    actually take: a folder that merely holds something is nobody's
    #    business but the operator's.
    "export_clash": (
        "{n} file(s) in {p} carry the names this export would write.",
        "{n} Datei(en) in {p} tragen die Namen, die dieser Export schreiben würde.",
    ),
    "export_clash_hint": (
        "Replace them, put the export somewhere else, or give the copies another "
        "name. Replacing deletes those catalogs and the data folders beside them, "
        "and nothing else in the folder is touched.",
        "Ersetzen, den Export woandershin legen oder den Kopien einen anderen Namen "
        "geben. Ersetzen löscht diese Kataloge und die Datenordner daneben; sonst "
        "wird im Ordner nichts angefasst.",
    ),
    "export_clash_open": (
        "Lightroom has this open: {n}. Close it there first, or put the export somewhere "
        "else, or give the copies another name. (If Lightroom is not running, the .lock "
        "file beside the catalog is a leftover.)",
        "In Lightroom geöffnet: {n}. Bitte dort zuerst schließen, den Export woandershin "
        "legen oder den Kopien einen anderen Namen geben. (Läuft Lightroom nicht, ist die "
        ".lock-Datei neben dem Katalog ein Überbleibsel.)",
    ),
    "export_previews": (
        "Lightroom's previews for them, which stay unless you tick the box below:",
        "Dazu Lightrooms Vorschauen, die ohne das Häkchen unten liegen bleiben:",
    ),
    "export_previews_too": (
        "Also delete Lightroom's previews ({n} folder(s), {m} MB)",
        "Auch Lightrooms Vorschauen löschen ({n} Ordner, {m} MB)",
    ),
    "export_overwrite": ("Replace", "Ersetzen"),
    "export_skipped": ("{n}: left out — {w}", "{n}: ausgelassen — {w}"),
    "skip_unreachable": ("the drive is not attached", "das Laufwerk ist nicht angeschlossen"),
    "skip_inside_the_target": (
        "it lives in the folder this export writes into",
        "sie liegt in dem Ordner, in den dieser Export schreibt",
    ),
    "export_other_folder": ("Another folder…", "Anderer Ordner…"),
    "export_other_name": ("Another name…", "Anderer Name…"),
    "export_suffix_prompt": (
        "What to add to each copy's name, so it cannot be taken for the library it came from:",
        "Was an den Namen jeder Kopie angehängt wird, damit sie nicht mit der "
        "Bibliothek verwechselt werden kann:",
    ),
    "merged_name_prompt": (
        "Name for the catalog the copies are put into:",
        "Name für den Katalog, in den die Kopien zusammengeführt werden:",
    ),
    # -- general
    "ready": ("Ready", "Fertig"),
    "working": ("Working…", "Arbeitet…"),
    "menu_actions": ("Actions", "Aktionen"),
    "language": ("Deutsch / English", "Deutsch / English"),
    "about": ("About", "Über"),
    "close": ("Close", "Schließen"),
}


def tr(key: str, language: str = "en") -> str:
    english, german = TEXT[key]
    return german if language == "de" else english
