# Prompts

**Revision r56.1.0 · Build-Datum 2027-01-02**

Dieses Dokument bewahrt die Anfrage, aus der LR-FolderCraft entstanden ist,
einen generischen Prompt zur Neuerzeugung eines vergleichbaren Werkzeugs sowie
den Kontext, der zum Fortsetzen der Entwicklung nötig ist.

---

## 1. Der ursprüngliche Prompt (wörtlich)

Aufgezeichnet exakt so, wie er am 22.08.2026 gestellt wurde.

```text
LR-FolderCraft
22.8.26

Problemstellung:
ich nutze lightroom classic auf diesem Rechner. Unterschiedliche Bibliotheken
kommen zum Einsatz.
Eine private HAuptbibliothek ist mittlerweile sehr angewachsen.
Es gibt nur nach Jahren aufgeteilte Verzeichnisse. Darin liegen dann einige
tausende Bilder.
Nun würde ich gerne die Bilder eines Jahres in einzelne separate Tagesordner
umsortieren und die entsprechenden Fotos dorthin verschieben lassen.

Ziel:
Da das Problem sicher häufiger besteht, würde ich gerne ein Tool mit dir
entwickeln, dass diese Aufgabe übernimmt.
Wichtig ist dabei, dass Die Verbindung zur Lightroom-Bibliothek nicht verloren
geht, da es ja mehrere Bearbeitungen, virtuelle Kopien, etc, geben kann.

Umsetzung:
Das Tool sollte also über eine API von Lightroom eine Datei anhand ihres
Aufnahmedatums in einen ggf. zu erstellenden Ordner verschieben können.
Die Ordnerstruktur soll angepasst werden können.
Mögliche kombinierbare Kriterien wären:
- Kameramodell
- Datum Jahr, Monat, Tag oder Kalenderwoche

Es sollen mehrere Gruppierungsebenen möglich sein.

Das Tool hätte ich gerne in Python erstellt, sodass es auf allen Plattformen
zum Einsatz kommen kann.
Die lokale Instanz wird im aktuell geöffneten VS Code Fenster im entsprechenden
Ordner liegen. Bitte hierzu alle notwendigen Verbindungen, Einstellungen, etc.
vornehmen.
Der Projektordner ist unter home /Projekte/LR-FolderCraft. So möchte ich auch
das Repository nennen.

Das Tool soll öffentlich unter meinen GITLAB Account veröffentlicht werden.

Eine umfassende Dokumentation ist anzufertigen.
Darunter den ursprünglichen Prompt.
Dann einen generischen Prompt der ein späteres neues generieren ermöglicht.
Außerdem alle Daten die notwendig sind, um die Weiterentwicklung an der
unterbrochenen Stelle fortzusetzen.
Als Sprachen sind immer Englisch und Deutsch zu verwenden (doppelte
Dokumentenhaltung).
Eine Strukturbeschreibung ist ebenfalls wichtig.
Eine umfassende Installationsanleitung und Installationsscripts für Windows und
MacOS erstellen.

Offene Punkte und eine FAQ sind ebenfalls vorzubereiten, damit wir
Anknüpfungspunkte haben.

Die Dokumentation bitte in einer geeigneten Weise strukturieren.

Alle Zwischenstände sind automatisch zu comitten und zu pushen.
Das Tool soll über eine TUI verfügen, die später um eine GUI erweitert werden
kann.
Ein Debug-Modus soll tieferen Einblick in die Prozesse geben, damit man
Fehlersuche betreiben kann.
Ein Logfile ist zu erstellen, in dem jeder durchgeführte Script-Schritt
dokumentiert wird.

Eine eindeutige Revisionierung ist notwendig. Jede Feature-Erweiterung ist eine
große Änderung.

Das Tool soll immer die Revision und das Erstellungsdatum anzeigen.

Lizenz ist GPL v3 sowie MIT.

Fragen bitte eindeutig formulieren. Für Struktur- und Ablaufideen bin ich offen
und dankbar.

Für einen Versuch liegt auf einem externen Datenträger eine Kopie einer
Lightroom-Bibliothek.
/Volumes/1TB-2/Lightroom/2019/2019.lrcat
```

### Gestellte Rückfragen und die gegebenen Antworten

| Frage | Antwort |
| --- | --- |
| Wo sollen die neuen Tagesordner angelegt werden? | **Frei konfigurierbar, beides möglich** — umgesetzt als `in-place` (Standard) und `new-tree`. |
| Welches TUI-Framework? | **Textual** — Widgets, Mausunterstützung, ein Weg zu einem Web-/GUI-Frontend. |
| Welche Python-Mindestversion? | **3.9+**, damit macOS' eigenes `/usr/bin/python3` ohne Installation genügt. |
| Wie weit beim Beispielkatalog gehen? | **Nur Analyse und Trockenlauf.** Der scharfe Lauf bleibt beim Anwender. |

---

## 2. Generischer Prompt zur Neuerzeugung

Damit lässt sich ein vergleichbares Werkzeug von Grund auf neu bauen, in einer
anderen Sprache oder mit einem anderen Technologiestapel. Er enthält die
Anforderungen und — wichtiger — die mühsam erarbeiteten Erkenntnisse, damit
dieselben Entdeckungen nicht noch einmal gemacht werden müssen.

Der Prompt ist bewusst auf Englisch gehalten, weil er sich an ein
Entwicklungswerkzeug richtet und die technischen Begriffe (Tabellen- und
Spaltennamen des Lightroom-Katalogs) ohnehin englisch sind.

````text
Build a cross-platform command line tool with a text user interface that
reorganises the folder structure of an Adobe Lightroom Classic library, without
breaking the catalog's connection to the image files.

That is where this began, and it is still the first thing to build. What it
grew into, and what the requirements below are really describing, is a *suite*:
five tools that share one core, one configuration and one launcher window —
the folder reorganiser, an index and search across every library you own, a
mender for catalog links that lead nowhere, a report on what state each
library is in, and a writer of keywords out of folder names. Build the first one properly and the others are additions to a
shape that already exists; build it as one program with five modes and they
are not. A tool of the suite owns its command, its mark, its window and its
chapter of the documentation.

## Problem

A Lightroom Classic library has grown into a few year folders, each holding
thousands of images. The user wants them re-sorted into subfolders by capture
date, camera model or ISO calendar week, with several grouping levels freely
combinable. Develop settings, virtual copies, collections, keywords and history
must all survive.

## Essential technical background (do not re-derive this)

* Lightroom Classic has NO API for moving photos between folders. The Lua SDK
  can read photos and metadata but cannot move them. The only automatable route
  is editing the catalog's SQLite database directly, with Lightroom closed.
* The catalog `.lrcat` is SQLite. The relevant tables:
  - `AgLibraryRootFolder(id_local, id_global, absolutePath, name,
    relativePathFromCatalog)` — `absolutePath` has a TRAILING SLASH.
  - `AgLibraryFolder(id_local, id_global, parentId, pathFromRoot, rootFolder,
    visibility)` — `pathFromRoot` is '' for the root folder itself, otherwise a
    POSIX relative path WITH a trailing slash ('2019/01/03/'). UNIQUE index on
    (rootFolder, pathFromRoot). `parentId` chains folders together.
  - `AgLibraryFile(id_local, id_global, baseName, extension, folder,
    idx_filename, lc_idx_filename, lc_idx_filenameExtension, originalFilename,
    sidecarExtensions)` — UNIQUE index on (lc_idx_filename, folder).
  - `Adobe_images(id_local, captureTime, fileFormat, masterImage, rootFile,
    copyName, ...)` — `rootFile` points at `AgLibraryFile.id_local`;
    `masterImage` non-NULL marks a virtual copy.
  - `AgHarvestedExifMetadata(image, cameraModelRef, cameraSNRef, lensRef,
    dateYear, dateMonth, dateDay)` joined to `AgInternedExifCameraModel`,
    `AgInternedExifCameraSN`, `AgInternedExifLens` by id.
  - `Adobe_variablesTable` holds `Adobe_entityIDCounter` — the catalog-wide
    counter Lightroom allocates every `id_local` from. New rows MUST take their
    ids from it and advance it; anything else eventually collides.
* A file's absolute path is
  `AgLibraryRootFolder.absolutePath + AgLibraryFolder.pathFromRoot + AgLibraryFile.idx_filename`.
* `captureTime` is a local, timezone-less ISO string with a variable number of
  fractional digits: '2019-01-03T17:42:29.18'. Parse tolerantly.
* `id_global` values are uppercase, dashed UUIDs (36 characters).
* Changing ONLY `AgLibraryFolder` rows and `AgLibraryFile.folder` preserves
  everything, because every other table refers to the unchanged
  `AgLibraryFile.id_local` / `Adobe_images.id_local`. Virtual copies share their
  master's file row and therefore follow automatically. Previews are keyed by
  image UUID, not by path.
* What Lightroom decided about a photograph, for anything that searches:
  - `Adobe_images.pick` — a REAL: -1 rejected, 0 unflagged, 1 picked. Expect
    rejects to dominate a working library; two photographs in three in the one
    this was built against.
  - `Adobe_images.rating` is NULL for "no stars", not 0, and `colorLabels` is
    the label's *name* in the user's own language ('Grün'), empty for none.
  - Whether a photograph was ever developed is
    `Adobe_imageDevelopSettings.hasDevelopAdjustmentsEx` — 1 developed, -1 not.
    **Not** `hasDevelopAdjustments`, which is the obvious choice by name and
    was NULL for all 51,496 rows of a real catalog. Cross-check whichever you
    pick against masks, retouching and crops before believing it.
  - Keywords are a tree: `AgLibraryKeyword(name, parent, genealogy)`. Walk
    `parent` rather than parsing `genealogy`, which holds ids you would have to
    resolve anyway, and drop the single unnamed root every keyword hangs under
    — it is a container, not a keyword. Lightroom's own XMP export writes a
    path as `Nature|Animals|Bird`; use the same separator and the result is
    recognisable.
* Lightroom holds `<Catalog>.lrcat.lock` while a catalog is open. Refuse to run.
* On filesystems without POSIX advisory locking — exFAT and FAT, i.e. most
  external photo drives — SQLite's `mode=ro` fails with "unable to open database
  file". Fall back to `immutable=1`, which is safe once you know no one else is
  writing.

## Pitfalls that WILL bite you

1. On case-insensitive filesystems (macOS, Windows, exFAT), probing both
   `name.xmp` and `name.XMP` finds the SAME file twice and you will try to move
   it twice. Match against a real directory listing instead.
2. Re-running on an already sorted library nests the structure inside itself if
   the anchor is computed as the common parent folder — that parent IS a target
   folder after the first run. Detect an anchor whose tail equals what the
   structure renders and step back. Runs must be idempotent.
3. Re-parenting a file and then renaming it as two statements violates the
   UNIQUE index on (lc_idx_filename, folder) in between. Change folder and name
   in ONE statement, defer rows that still collide, and break genuine rename
   cycles with temporary names.
4. Do not use the file modification time as a default date source. It is
   usually the copy date, and it misfiles photos silently.
5. ISO weeks: pair `{iso_week}` with `{iso_year}`, never with the calendar
   year. 30 December 2019 is week 1 of 2020.
6. **Preserve SQLite storage classes.** `Adobe_variablesTable.value` is declared
   without a type, so it has BLOB affinity and keeps exactly what you give it.
   Lightroom stores `Adobe_entityIDCounter` as a REAL; writing it back as a
   string (`repr(float)`, `str(...)`, an f-string) produces a value that reads
   identically, passes `integrity_check`, shows no difference in a row-value
   comparison — and makes Lightroom refuse to open the catalog. Lightroom's own
   repair copies the value through unchanged, so it repairs the catalog into a
   byte-identical file over and over. Bind numbers as numbers, and verify with
   `typeof()` after writing. Test for type drift explicitly: it is invisible to
   every other check.

7. **A catalog can have several root folders**, possibly on different drives.
   "The folder every selected photo sits under" only means something within one
   root, so compute one anchor per root, not one for the run. Deriving the
   anchor from a *subset* of the photos (say, only the ones being consolidated)
   looks tidier and breaks immediately: with a single such photo its own folder
   becomes the anchor and it is sorted into itself.
8. **Do not create a target directory with `mkdir(parents=True)`.** Create each
   missing level separately and record each one, or an undo cannot take the
   tree back down. And do create the target root itself -- naming a location
   that does not exist yet is the whole point of a "new tree" mode.
9. **On macOS, leave AppleDouble companions alone.** On exFAT/FAT the kernel
   moves `._X` together with `X` on rename; moving it yourself collides with
   what the system already did. On other platforms `._X` is an ordinary file a
   rename leaves behind, so there it must be carried along.
10. **Lightroom catalogs run in WAL mode.** Checkpoint after committing so the
    `.lcat` file is self-contained, and never describe `.lrcat-wal` as a stale
    file that can be deleted -- a non-empty one holds committed transactions.
    Beware that a read opened with `immutable=1` ignores the WAL entirely, so a
    verification pass using it validates a view the application will not see.

## Requirements a grown library adds

Real libraries are not one flat folder. They hold topic folders (`Urlaub`) and
folders that already carry a date (`2019-04-15 Ostern in Tirol`). What should
happen to each is a judgement call, so:

* Classify folders: a name that *begins* with a date is a dated folder; a date
  in the middle is ignored, because guessing there invents intent.
* A dated folder only counts as "already sorted" when its granularity is at
  least as fine as the structure asks for. A folder called `2019` is no answer
  to a request for day folders.
* Offer three decisions -- what to do with a topic folder, with a dated folder,
  and with a photo inside a dated folder whose own date does not match -- each
  with a default, a global switch, and a per-folder override.
* Let the operator decide per folder. The planner must not prompt: front ends
  pass a callback that receives one folder and returns an action, so the core
  stays free of any user interface. Never put the anchor folder itself up for a
  decision.
* Provide five actions, not three. Beyond "pull the photos up" (consolidate),
  "build the structure inside this folder" (sort-inside), "do not touch"
  (leave) and "honour the date in the name" (keep), a grown library needs
  **rebuild this folder where it stands**: the structure replaces the folder
  below its own parent, so `raw2026/2026-06-28 Makro Blume im Garten` becomes
  `raw2026/2026-06-28/Makro Blume im Garten`. Neither consolidate (which drags
  the photos out of `raw2026`) nor sort-inside (which nests the structure below
  the folder) can express that, and it is the single most-asked-for shape.
* Offer a token for the descriptive text after a folder name's date prefix.
  Without it the text is simply lost when a dated folder is rebuilt. And make a
  level whose tokens all render empty **collapse** rather than become a folder
  called `unnamed`, or the token is unusable as a level of its own.
* **Rules, not one answer per folder.** Asking about thirty-nine folders when
  the operator has four intentions is a failure of interface design. Provide an
  ordered `PATTERN=ACTION` list, first match wins, where a pattern is a path
  glob (covering everything below the folder it names) or a keyword selecting
  by kind: every folder, dated, dated-with-text, dated-without-text, undated.
  Precedence: per-folder override, then rule, then the interactive question,
  then the kind default -- and a rule must *silence* the question it already
  answers. Record on each folder which rule decided it, and show that, or a
  rule set cannot be checked before it is run.
* **Offer an action that moves a folder across unchanged.** Not every folder
  wants sorting: a curated selection, an external drop box, a job folder with
  an order of its own should arrive at the new location with its name, its
  contents and its sub-structure intact. Render no structure for it, keep its
  path relative to the source root, and ignore the run's anchor -- burying the
  folder one level deeper is not what "move this there" means. Sorting in place
  then leaves such a folder where it is, which is the honest outcome.
* **Match a rule pattern at any depth.** A bare name that only matches folders
  sitting directly below the root is not how anyone reads `_extern=leave`; test
  the pattern against the folder path, its name, and every partial path ending
  at it, and let it cover the subtree below.
* **A "leave mismatched photos alone" setting must govern the rebuild action
  too.** This is easy to miss and was missed: a shoot running past midnight
  leaves photos whose own date disagrees with the folder naming the session.
  Rebuilding by each photo's own date tears the session in two. Under that
  setting a stray photo must follow its *folder's* date instead of its own.
  Test it against real data -- a synthetic catalog will not have the case, and
  the fault is invisible in the counts.

## Front ends

Build the core so that a command line, a text interface and a graphical one all
reach it through the same three calls and nothing else: build a plan, run the
pre-flight checks, execute with a progress callback. Then:

* Take every interface default from the same settings object the command line
  uses. Reading the first entry of each dropdown instead lets the graphical
  front end quietly disagree with the documentation, per option, invisibly.
  Write a test that compares them.
* Run long work on threads and *wait* for them when the window closes.
  Destroying a running thread aborts the process -- which is exactly what a
  user closing the window mid-run does.
* Use the operating system's own folder chooser: it already has a "new folder"
  button, and re-implementing one is wasted work.
* Give the rule list a small editable table above the folder table, with the
  folder table gaining a column naming the rule that decided each row. Order is
  meaning, so provide move-up and move-down. Changing a rule must clear the
  manual decisions it might have made and replan, or the display stops matching
  what would run.
* **Offer the values a field actually holds, with how many carry each.** A
  text box is a guess: nobody remembers whether the camera was recorded as
  `NIKON Z 8` or `Nikon Z8`, and one wrong letter finds nothing while
  explaining nothing — the empty result looks exactly like "you own no such
  photograph". Count each list under the criteria *already set*, so the number
  beside a value is a promise that it leads somewhere, and leave a field's own
  selection out of its own count: including it answers "how many of the
  cameras you chose are the cameras you chose", reads every other camera as
  zero, and leaves the chosen one impossible to compare with what it was
  chosen over. Always show a value that is already ticked, even at zero, or
  ticking it can make it vanish and nobody can untick it.
* **One box can carry two meanings honestly, but only one at a time.** A value
  taken from such a list matches exactly, because it came out of the data; text
  a person typed stays a "contains", because they cannot know the spelling.
  Distinguish them by *who* changed the box — in Qt, `textEdited` fires only
  for a person, where `textChanged` also fires when the window fills the box
  itself.
* **A settings window outgrows one column.** Anything with more than a handful
  of options will not fit, and stacking it in a scrolling column hides most of
  it: the reader sees the first section and has no reason to suspect there is
  anything below the edge. Give each step of the work its own tab from the
  start. When this went wrong the first answer was to make the dividers easier
  to grab, which is a better handle on the wrong shape.
* **Keep the log outside the tabs.** It is where an error appears, and an error
  behind a tab is an error nobody sees.
* **Order the buttons by the work, and separate the two kinds.** Forward
  actions -- look, then act -- on the left; the ones that undo a run that has
  already happened after a visible rule. Undo sitting next to Apply reads as
  the next step, which for a button that moves fifty thousand files back is the
  wrong invitation.
* **Moving the window for the user is only welcome when the user asked.** Going
  to the result after a plan is helpful; doing it after the automatic replan
  that a changed rule triggers throws them out of the table they are working
  in. Tie it to the request, not to the event.
* **Making a saved thing must be its own action.** A name field beside Load and
  Save leaves the reader to work out that typing an unused name and pressing
  Save is how one comes into being -- and it turns a typo in the name into a
  second profile nobody wanted. List what exists, and give New a button. Then
  apply it to *every* window that saves something: this project learnt it once,
  wrote it down here, and shipped a second window with the same trap for
  twelve revisions, until somebody said "I would not know how to start a new
  one". A lesson recorded is not a lesson applied.
* **A modal dialog in a headless test hangs for ever.** A test that drove the
  window down a path that raises sat on an un-patched message box, and the
  suite ran for ten minutes instead of eighteen seconds; it looked like slow
  Qt tests. If a test can reach a dialog, patch it or do not go that way.
* **Qt eats a single ampersand in a tab or button label** as the accelerator
  marker. Double it.
* **Read a row id before the next insert moves it.** A cursor's `lastrowid`
  names the most recent insert on that cursor, so reading it after writing a
  child row gives the child's id. Every photograph's second keyword was hung on
  a row that did not exist, which surfaced as a foreign key error on 43 of 54
  catalogs and looked like the catalogs were at fault.
* **A reader that records what it read must roll back what it failed to read.**
  A catalog whose read threw left a row behind saying it held no photographs.
  Half a library in an index is worse than none, because the gap is invisible
  afterwards.
* **Copy the write-ahead log with the database.** A catalog in WAL mode keeps
  recent commits in `<name>.lrcat-wal`. Copy only the `.lrcat` and the copy
  silently lacks whatever was done last -- not lost, since the original keeps
  it, but absent without a word.
* **Identify a drive by something other than its name.** Two external disks
  called "Backup" are a matter of time. Every platform offers better: VolumeUUID
  on macOS, the volume serial number on Windows, the filesystem UUID on Linux.
  Where none is available, fall back to a fingerprint *and say that you did* --
  a weak answer presenting itself as a strong one is worse than no answer.
* **Match copies by overlap, not by equality.** Deciding whether two catalogs
  are the same library by hashing a sample of ids is exact and wrong: a copy and
  its original drift apart, and the pair that mattered differed by two
  photographs out of 3,296. Draw the sample in *insertion* order too -- ordered
  by a random id, later additions scatter evenly through it and whether a grown
  copy still matches comes down to luck. It passed against real data and failed
  the moment a test used a library of three.
* **Your own row ids are not a stable identity for anything you re-read.**
  Marks and group memberships hung on the index's own photo ids; re-reading a
  library replaced those rows and the foreign keys cascaded the curation away
  with them, leaving a group as an empty shell with its name intact. It went
  unnoticed for nine revisions, because re-reading is rare — and it would have
  been shipped as a convenient "update" button. Key anything a person creates
  to an id the *source* owns (`id_global` here), write it down before the rows
  go, and re-attach afterwards. Keep what cannot be placed rather than
  discarding it: a drive in a cupboard today may be plugged in tomorrow.
* **Adding a column must not cost somebody their index.** A cache that can only
  be rebuilt with every external drive plugged back in is not really a cache.
  Migrate in place, let the old rows say "not known" — NULL, which no `IN`
  clause matches, so nothing passes as a confident zero — and record on each
  source record *what it was read for*, so every interface can say what it does
  not know instead of counting unread photographs as unflagged.
* **Create your indexes after the migration, never with the tables.** An index
  names a column, and a column a later revision added does not exist yet in a
  file an earlier one wrote — so one `CREATE TABLE … ; CREATE INDEX …` script
  fails on exactly the files the migration exists to rescue.
* **`_` is a wildcard in SQL `LIKE`.** Folder names are full of underscores:
  `LR_Master` unescaped also matches `LRxMaster`. Escape `%`, `_` and the
  escape character itself, and say `ESCAPE` in the statement.
* **Find the tables that refer to a thing, do not list them.** Removing
  photographs from a catalog touches 46 tables in one Lightroom version and a
  different number in the next. Look for the column by name; a hard-coded list
  rots with the first release.
* **Prefer subtraction to construction.** Building a catalog from nothing means
  recreating develop settings, collections and previews, and getting any of it
  wrong yields a file that opens and is quietly wrong. Copying the original and
  deleting what is not wanted leaves only rows the application itself wrote.
* **Do not ship a weak version under a name that promises more.** "Similarity"
  that cannot see the pixels is not similarity. State the limit instead; a user
  who trusts the name and gets the weak version is worse off than one who was
  told.
* **A warning that is sound advice in one place is nonsense in another.**
  "Check the result in Lightroom" belongs to a run that writes. Emitted 40 times
  during a read-only scan it teaches the reader to ignore warnings.
* **Group digits the way the reader's language does.** `{:,}` is English; a
  German reader sees 183,407 as a decimal.
* **An application's file is often not one file.** A Lightroom catalog is a
  `.lrcat`, a `-wal` beside it, and since version 11 a `.lrcat-data` *directory*
  of blobs that is routinely several times larger. Copy the one you know about
  and the application refuses the result. Before copying anything an application
  owns, list what else sits beside it under the same stem -- and expect a
  directory, not only files.
* **Test the command, not only the library behind it.** A size report shipped
  with one `..` too many in a relative import and reached a user, because every
  test called the functions directly and the command's own path had never once
  been walked.
* **An absolute path stored in a file is a claim, not a fact.** A catalog
  records where its photographs are and never notices a renamed drive. Copy it
  somewhere and the claim travels intact and useless. Check before you carry it,
  and if you correct it, correct it only on evidence: six files named by the
  catalog actually present at the new place. Guessing where somebody's
  photographs are is not a thing to do on their behalf.
* **Check the thing you are actually asked about.** "Is this photograph
  reachable" was answered by testing whether the drive holding the *catalog*
  was mounted -- which is precisely wrong for a library whose volume was
  renamed, the one case where the question matters.
* **Do not tidy a structure you do not own.** Pruning rows that "had nothing
  in them" removed the row an application keeps for the root of its own tree,
  and the result opened and was quietly broken. A copy that is untidy is fine;
  a copy that is missing a structural row it did not know was structural is
  not, and the difference is invisible from outside the application.
* **Compose text before you map or compare it.** macOS hands back filenames
  decomposed, so a name a user typed as "Völki" arrives as "o" plus a combining
  diaeresis. Any per-character table, and any pattern comparison, silently
  misses it -- the transliteration below shipped broken for exactly this reason
  and every test passed, because a Python source literal is composed and only a
  real filesystem produces the other form. Normalise to NFC at the boundary.
* **An ASCII option must romanise, not discard.** Normalising to NFKD and
  dropping what will not encode is the obvious implementation and it is wrong
  for German: it turns Voelki into Volki and Strasse into Strae, words that
  read as different words or as nothing at all. Spell out the letters an accent
  cannot carry -- ä ö ü ß æ ø œ and the rest -- before folding, and take the
  case from the neighbouring letter so an all-caps word stays all caps. Where
  dropping the mark genuinely is the romanisation, as in French or Spanish,
  NFKD is still right.
* **A run record is not a profile.** Prune a profile so it can be applied to
  the next library; prune a run record and it stops answering the only question
  it exists for. Record the rules, the per-folder decisions and even the escape
  hatches that were used -- everything the run was told to do.
* **Write each run's record beside the thing it changed.** Journals from
  several libraries sitting together in one configuration directory, under
  names that differ by a timestamp, is how the wrong library gets rolled back
  -- and the operator has no way to tell which is which. One folder per run,
  beside that catalog, holding the journal, the settings used and a prose
  account of what moved. Offer a history command and a history view that read
  it, and make undo pick from *that catalog's* runs rather than from a file
  chooser. Keep the large backup out of it: a copy beside the original, on the
  same drive, survives a mistake but not the drive.
* **Mark a reversed run, do not delete its journal.** Undoing twice would move
  whatever now sits at those paths, so refuse it -- but the journal after a
  partly failed undo is the only account of what actually moved, and discarding
  it exactly when it is needed is the wrong kind of tidiness. Record the
  reversal on the run; that is what stops it being offered again.
* **A saved profile must carry the way of working and nothing of one library.**
  Leave out the catalog, the target folder, the root folder, the rule list and
  the per-folder decisions -- and leave out the escape hatches too, the "ignore
  the lock" and "skip the backup" flags, because a profile that carries those
  into a different library months later is a trap rather than a convenience.
  What remains is portable, which is the only reason to have profiles at all.
  The same reasoning governs whatever the interface remembers by itself.
* **Give the one folder decision most libraries need its own control.** Asking
  an operator to write a rule to say "keep my existing day folders" is asking
  them to learn a syntax for the common case. Put it up front as a switch that
  sets the dated-folder default, and bind it to that setting rather than
  duplicating it, so the two can never disagree.
* **Offer cumulative date levels.** `{yyyy}/{mm}/{dd}` giving `2019/01/03` is
  only half of what people want: a folder named `01` says nothing once it is
  out of its tree, in a search result or a file dialog. An option that rewrites
  each date level to repeat the ones above it -- `2019/2019-01/2019-01-03` --
  costs a dozen lines and is asked for by every photographer sooner or later.
  Apply it only to date levels, so a camera or a label level is not repeated,
  and keep the authored structure untouched so switching the option off returns
  exactly what was typed.
* **Offer an action that files a described folder into the structure by name.**
  A dated folder called `2026-06-28 Makro Blume im Garten` holds a session, and
  the description is the only thing distinguishing it from the other photos of
  that day. Filing it into the target structure while appending its text to the
  deepest date level keeps the session identifiable, and the plain day folder
  for the same date must sit **beside** it rather than swallowing it. This is
  distinct from splitting the text onto its own level and from rebuilding the
  folder in place; a grown library wants all three at different moments.
* **Offer to collect what the catalog does not know.** A library worked in for
  years accumulates files the application cannot see, and they are why a
  reorganised tree still has odds and ends in it. Sweeping them into one named
  folder, keeping the path each came from, is worth having -- but define the
  exclusions before the inclusions, and test each: a file referenced from any
  root, a sidecar of a catalogued photo, the application's own working data,
  the filesystem's scribbles, the collection folder itself, and any tree the
  run is sorting into. Recognise a sidecar from the catalogued file beside it
  rather than from the move, or a second run sweeps up what the first one
  sorted -- a photo already in the right place makes no move. Default it off:
  it moves files nobody asked about.
* **State the preconditions and make the operator tick, not click.** Before the
  first destructive run, report what was actually found -- the schema version
  read, whether every root resolves and with how many files, when the last
  backup was made. A dialog that recites three rules gets dismissed by reflex;
  one that says "51,049 of 51,049 files found" is read. Put the refusal of a
  blocking finding in the rule rather than in whether the control is clickable:
  a disabled checkbox can still be ticked from code.
* **Give every planning request a ticket and discard superseded results.**
  Re-planning on every changed setting is right; letting the slower earlier
  plan land last is not, because the plan the operator then applies is not the
  one on screen.
* **In Qt, connect a bound method of a QObject, never a lambda.** A lambda has
  no QObject receiver, so the connection becomes direct rather than queued and
  the slot runs on the worker thread. Creating widgets there is illegal: Qt
  warns on stderr and then hands back widgets whose signals never fire again,
  which presents as the interface ignoring the operator. Pass whatever the slot
  needs through the signal instead. A test for this must override with a real
  method on a subclass -- assigning a plain function to the instance recreates
  the bug it is testing for.
* **Enforce parity between front ends with a test, from the first day.** Three
  interfaces over one core is a fine design and a slow trap: every feature
  lands in whichever one is being worked on, and the others fall behind one
  revision at a time until nobody notices that the terminal interface can move
  fifty thousand files but cannot undo them, and shows no preconditions before
  it does. Nobody decides that. Read the source of each front end, collect the
  settings it assigns, and fail the build when they differ -- and separately
  require that any interface which *writes* offers the preconditions, the
  history and the undo. The check costs half an hour and is the only thing that
  keeps the promise honest.
* **Plan for the process dying mid-run, because it will.** A crash, a pulled
  cable, a closed terminal: the built-in rollback never gets to run and the
  library sits between two states. The journal already knows every step, so
  make a command that reads it, compares it with what is on disk *now*, says
  plainly what it found, and finishes the job. The order of the run decides the
  direction and no guessing is needed: interrupted before the commit means the
  catalog is untouched and the files go back; after the commit means the two
  agree and nothing moves; an interrupted reversal continues, because undo
  restores the catalog last. Refuse to start a new run while one is unfinished
  -- planning on a half-moved library plans for a library that is not there.
  And make the "files to move back" list *empty* unless reverting is the right
  direction, so that no caller can revert a committed run by reading the
  obvious-looking field.
* **Put undo in every front end, not only on the command line.** A rollback
  that exists but cannot be reached from the window the operator actually uses
  is a rollback they will not have when they need it. Reverse the file moves in
  the order they were journalled, remove the directories the run created if
  they are empty, and restore the catalog from that run's backup -- the
  database and the filesystem have to move back together or neither has moved
  back. Say so in the confirmation, and require the application to be closed.
* Write a human-readable record of each run **beside the library**, named after
  the tool, the date and the catalog. The machine-readable journal lives in the
  backup directory and exists for undo; this is the one a person finds months
  later. Write it in the run's `finally` so a failed run is recorded too, make
  it switchable and relocatable, and make it strictly non-fatal: by the time it
  is written the photos are already moved and verified, so a full disk must
  leave a note on the result, never fail the run.

* **Merging two of an application's databases is renumbering, not copying.**
  Every row carries an id the rows around it refer to, so the incoming ids get
  a fixed offset and every column that refers to one moves with them. Three
  things make that harder than it sounds. The schema may declare **no foreign
  keys at all** -- Lightroom's declares none -- so the list of referring
  columns is yours to write and to test. A column named like a reference may
  hold text (`owningModule`): shift only where `typeof(...) = 'integer'`, or
  `'AgLibrary' + 1000000000` silently becomes `0` and takes four tables with
  it. And `ATTACH` cannot run inside a transaction, so turn autocommit on
  first.
* **`INSERT OR IGNORE` across a UNIQUE index drops rows and keeps the
  references to them.** Merging two catalogs of the same application duplicates
  what the application creates by itself -- the built-in smart collections,
  every keyword named "Urlaub" -- and ignoring the duplicate leaves the
  children of the dropped row pointing at nothing. Fold instead: find the row
  that survives, map the dropped id onto it, and cascade the mapping into
  everything that referred to it. Test the *cascade*, not just the fold: an
  optimisation that skips the second pass when the first found nothing is
  exactly what disables it.
* **A copy that "worked" can be silently missing what you never looked at.**
  Merging the blob directories beside two catalogs by copying files produced a
  catalog Lightroom opened happily, with the AI masks gone. It is a RocksDB
  store: a `CURRENT` file names a `MANIFEST`, which lists the `.sst` and
  `.blob` files that belong; two stores' files in one directory are not a
  store. Carry one whole, refuse when more than one has content -- and count
  *content*, not files: an empty store still has three dozen bookkeeping
  files. This was found only because somebody asked for a test with masked
  photographs in it.
* **When one number covers two features, it will be reported as half done.**
  "More grouping criteria" meant both *finding* photographs by ISO or rating
  and *sorting folders* by them. One was built, the entry stayed open, and the
  other looked like it had been forgotten. Split the entry as soon as you see
  the seam.
* **A backlog entry that is built and never struck out stops being read.** Two
  of six items in one revision had been finished fourteen revisions earlier
  and were still listed as open. Close the entry in the revision that closes
  the work.
* **One table for a range, shared by everything that uses it.** A library
  sorted into `ISO 800-1599` and then searched for `800-1599` must find that
  folder. Two tables of bands, one in the sorter and one in the search, agree
  on the day they are written and not much longer -- and the disagreement is
  invisible from either side. Make the bands half-open (at least *low*, below
  *high*) or an intermediate value falls between two of them: ISO 320 is a
  real setting, and an aperture stored as APEX comes back as 1.41, not 1.4.
* **A health report answers "is something wrong, and how much", not "which
  ones".** Counts keep it fast and keep it honest; the tool that lists
  photographs is the one built for listing photographs. Distinguish *no* from
  *not asked*: a check the schema cannot answer is unanswered, never zero. And
  make the check that touches the filesystem opt-in -- it is the one that turns
  a report on a cupboard of libraries into a wait. And separate *unreachable*
  from *lost*: a library whose drive is not plugged in reported every one of
  its 14,103 photographs as missing, which is true and useless, because the
  answer is "attach the drive" and a five-figure count buries it.
* **Let a saved setting leave the folder you keep it in.** A profile is
  already a file; what is missing is a way out, because the folder it lives in
  is somewhere different on every platform and nowhere anybody should be sent
  digging. Put a marker in the exported file so a JSON file that is *not* one
  is refused instead of read into an empty profile, never replace a
  same-named one without asking, and strip what belongs to one library -- a
  folder id means one thing here and something else there.
* **Report progress per file, and inside a file only where it means
  something.** Every twenty-fifth file is a leftover from when files were
  small. Chunk a copy that is worth chunking -- a few megabytes -- and leave
  the rest alone: a percentage on a file that is gone before it is read is
  noise, and a rename has no middle to report.
* **Ask what the application can rebuild before calling something lost.**
  Every warning here said AI masks were "lost" in a merge, and a whole backlog
  entry was about grouping exports to avoid it. Lightroom recomputes an AI mask
  from the develop settings on request -- the settings say what the mask is,
  only its pixels are missing. The person using the tool found that out, not
  the tool. Before building around a loss, ask the user and the application's
  own menus whether it is one.
* **Learn what an undocumented number means from the application's own
  words, then decide by the number.** Lightroom's mask kinds are integers
  nobody publishes, but it names every mask it makes itself -- *Himmel 1*,
  *Motiv 1* -- and across a real library the names line up one to one with the
  numbers. That is the evidence; the rule is the number, because a person can
  rename a mask. Anything not seen yet goes under "other", not under a guess.
* **Serialised structures have an order, and it is rarely the order you
  assume.** Lightroom writes each table's fields alphabetically, so the field
  that says what kind of mask an entry is comes *before* the field that says it
  is a mask at all. Reading "after the marker" filed every one of 85 AI masks
  under "other". Check a parser against the real data by counting what it
  finds, not by reading one example.
* **Never read a number out of a truncated column.** A diagnostic table cut
  each cell to thirteen characters, `1:1225` became `1:122`, and a correct
  count of black-and-white photographs looked ten times too high. Print what
  you are going to reason from in full.
* **A tick box must tick where people click.** Qt toggles a checkable list row
  only when the click lands on the indicator; in the macOS style that is a box
  of a dozen pixels at the row's far edge, and a click on the value itself does
  nothing. To the person using it, single choices look impossible and only
  "all" and "none" work. Make the whole row the target, own the toggling so a
  click on the box does not toggle twice, and test it on the platform's real
  style: headless tests run with a different one and will not notice. And
  before explaining a report about what somebody *sees*, render it on their
  platform and look: Qt 6.10's macOS style drew the box on the first row of an
  item view and no other, the report said exactly that three times, and two
  plausible fixes for other faults came first.
* **A colour scheme belongs to the application, not to a window, and its
  colours belong to the core as data.** Keep the schemes in a plain module a
  command line can read without Qt being importable, and let exactly one
  module turn one into a palette; a test that imports the data module and
  finds no Qt in `sys.modules` holds that line. Set the palette on the
  application object, or a dialog and a tool opened from a launcher stay the
  old colour and half the screen changes. Prefer the palette to a stylesheet:
  Qt derives disabled text, hover and alternating rows from it, and every
  stylesheet rule stops following the scheme and has to be maintained per
  scheme afterwards. Two traps cost an afternoon between them. Qt **clears a
  style's `objectName` the moment that style becomes the application's**, so a
  way back to the system look cannot be kept as a name read too late, and a
  test asserting on that name passes or fails depending on what ran before it
  — check the style *object* you kept, never its name. And a widget that
  re-tints itself on a palette change asks which scheme is in force from
  *inside* `setPalette`, so note the scheme **before** applying the palette.
  Beware one trap that only looking finds: putting **any** stylesheet on the
  application makes Qt draw every check indicator itself, and its idea of one
  without an explicit rule is a bare check mark with no box -- so an unticked
  row shows nothing at all, which is the tick-box fault above returning by
  another door. Draw the indicators in the stylesheet deliberately, and render
  a list of tick boxes and look at it whenever you touch that stylesheet.
  Check contrast with a test rather than with your eye — 4.5:1 for text, 3:1
  for secondary writing, against every ground it sits on — and expect it to
  catch something: two accents were too pale the first time it ran. Finally,
  the default scheme is part of the interface: if the screenshots in the
  documentation are generated, generate them in it.
* **A signal connected to a bound method needs something to hold the object.**
  PySide keeps such a connection only weakly. A helper that installs a context
  menu was built, connected and stored nowhere, so it was collected the moment
  each window finished building itself: the menu never appeared, in any
  window, and it took a revision and the person asking "is this implemented?
  it does not work here" to find out. Make such a helper a `QObject` with a
  parent -- then the toolkit keeps it for as long as there is a widget to
  click on, and nobody has to remember to store it.
* **A test that calls the handler is not a test of the feature.** Every test
  of that menu called its lookup method directly and passed while a right
  click did nothing at all. Drive the path the person drives: emit the signal
  the widget emits, and *prove* the test by reverting the fix and watching it
  fail. Where the real path ends in something modal, give that step a small
  method of its own so a headless run can stop just short of it -- a
  toolkit's `exec` usually cannot be replaced from the test.
* **Before replacing a file, ask who has it open.** A "Replace" that checks
  names and not locks will one day take a database from under the program that
  is writing to it. Check every target before touching the first. And name what
  another program has put beside the file, with its size, rather than deleting
  it or staying silent: it is not yours, and somebody will wonder.
* **A setting for where a file lives is a question about what is in it.** An
  index that can be rebuilt may be started afresh anywhere; one that also holds
  what a person typed may not. Copy, check, switch over, leave the original, and
  when the chosen place is missing say so -- creating an empty file there looks
  exactly like having lost everything. A window that is open keeps the file it
  started with: ids on screen mean something only there. Refuse a file that is
  some other program's database *before* the code that prepares a new one runs.
* **Before giving a widget a context menu, ask what it loses.** A text field
  has one already, and replacing it takes paste away from the field a path is
  pasted into; add to that menu instead. Look up the language when the menu
  opens, not when it is installed, if the window can switch. And do not offer
  to open a file in another program while a worker is writing to it.
* **A window test closes its window, on every path.** One left open with a
  worker running passes, and the process aborts afterwards -- unseen for as
  long as another test follows it. Run each window test on its own once.
* **Stamping a revision on every document is a job for an anchored regex, not
  for `sed`.** Some documents keep old revision numbers on purpose — a history
  table, a backlog, an FAQ that says "since rN" — and a blind replace across
  the tree rewrites history into a lie. Touch only the one header line, one
  substitution per file, then grep for the new number and look at every hit.
* **Adding a second tool to the suite touches more than you think, in order:**
  the single version file and the packaging entry point, a package for the new
  tool modelled on the last one, an icon pair created before anything else,
  the launcher's registry, a full bilingual documentation sweep, and every
  install script. In a script that repeats a section per command, check *every*
  item and not the first: one installer pointed every command shim at the same
  executable, correct for the first two and wrong for the third.
* **Validate a generated asset with a parser that reports a position.** A
  double hyphen inside an XML comment renders a blank image and the toolkit
  says only "not valid"; a real parser names the line and column.
* **A synthetic fixture is a newer file than the ones in the wild.** Guard
  every new database column with a check that it exists before joining on it,
  add a regression test that removes it from the fixture, and verify against a
  real file when one can be had.
* **One module owns opening the data store.** State the platform quirk once
  (here: a photography drive is exFAT, exFAT has no advisory locking, and the
  obvious read-only open then fails) and make one function the only way in —
  or a later feature grows its own opener and gets it wrong, which is exactly
  what happened twice.
* **The window icon the task bar reads is the application's, not the
  window's.** Set it on both. Same shape as the palette rule above.
* **A screenshot generator re-renders everything.** Expect cosmetic diffs in
  the images you did not change — and look at each one before discarding it as
  noise, because anything that changed because the *interface* changed is not
  noise. A launcher picture was reverted as noise ten releases running while
  it showed two tiles for three.
* **An appearance setting must be reachable without the window.** Offer
  `--colours <name>` on the command line too: a scheme that makes a window
  unreadable cannot be changed from inside that window.
* **A map of the code is a hand-kept list beside a directory that grows.** Two
  modules were missing from the architecture document, each for a couple of
  revisions, which is about how long it takes for a map to stop being consulted
  at all. Write a test that reads the source tree and fails when a module is
  not named -- the same answer as every other drifting list in this project.
  The same applies to any figure written into prose: how many commands, how
  many tokens, how many tests. Derive it or test it; do not type it twice.
* **Ask, periodically, whether the documentation is still true.** Not "was it
  updated with the last change" -- it was -- but whether the parts nobody
  touches have quietly gone stale: the status table that still names the first
  release, the regeneration prompt that describes three tools where there are
  four, the record of what has been verified that stopped two weeks ago. Those
  are the pages a newcomer reads first and the author never re-reads.
* **Store what survives, then actually use it.** Each catalog was recorded with
  its drive's identity and its path *below the mount point*, with a comment
  saying this was "so it survives remounting" -- and every lookup went through
  the absolute path written down at scan time. The moment the operating system
  mounted a drive one place to the side, an index that knew exactly where
  everything was reported all of it missing. A field stored for a purpose and
  never read for it is worse than one that was never stored: it makes the
  design look finished.
* **Detect the state change, do not make the person report it.** A removable
  drive appearing is a fact the machine can see. Compare what is mounted with
  what is recorded, and split the answer by what it means: known and here,
  known and moved, known and away, here and never read. Then act only on the
  ones where acting is obviously right -- correcting a path from an id is not a
  decision anybody wants to be asked about, while reading in a stranger's disk
  very much is.
* **Never transform the thing you are reading.** Merging shifted every id in
  each incoming database and folded its duplicates -- both writes, both made
  *into the source catalog* while the module's own docstring said the sources
  were only read. It survived until the order of the sources changed: one of
  them came back with its id counter folded away, and the next run built a
  result that failed its own verification. Copy each input to a scratch file
  first. It is cheap, and it makes a failed run repeatable instead of
  poisonous.
* **Rank by what the job needs, not by what is biggest.** Only one of several
  blob stores could come along, so the largest was kept -- and the largest
  belonged to a library whose *selected* photographs had no masks at all,
  while the one library that needed its store lost it. Size was a proxy for
  "how much would be lost" and a bad one. Count the things actually being
  carried.
* **An UPDATE that matches no row succeeds.** A value the code "sets" in a
  table that does not have that row stays unset, and the mistake surfaces
  wherever the value is next read -- in this case as a verification failure
  after a whole merge had run. Where a row must exist, write it.
* **A list somebody has to act on belongs in a file.** "Which photographs lost
  their masks" is worked through afterwards, one photograph at a time, in
  another program. Printed into a log pane it is gone when the window closes.
  Write it beside the result, in a format that sorts.
* **A tool's own output must not come back in as input.** An index built by
  scanning a drive found the export folder on that same drive and read the
  reduced copies in as libraries: every photograph turned up twice, and the
  next export then tried to reduce its own output back into the folder it was
  in -- deleting, under "replace", the very file it was about to read. Have the
  output *say what it is*, with a marker file the scan walks past, written
  before the first copy so an interrupted run leaves a marked folder too. A
  marker in the folder beats a remembered list of paths: it survives the index
  being rebuilt, it travels with the folder, and deleting it is how somebody
  says "scan this after all". Add an explicit exclusion list beside it, because
  not every folder somebody wants left alone is one you wrote. And, separately
  from all of that, refuse to read a source that lies inside the run's own
  target -- the guarantee has to hold even when the index is wrong.
* **Never use an empty path as a sentinel.** ``Path("")`` is ``Path(".")``: it
  is truthy, it exists, and it is a directory a database driver will try to
  open. A record meaning "nothing was written here" said so with an empty
  target, every caller tested it with ``if str(record.target)``, and the answer
  was always yes -- so a library that contributed nothing was passed on as if
  it had, and the error surfaced two layers away as "unable to open database
  file". Say it with a boolean and a reason, or with a path that cannot exist.
* **On a photography drive, entries move under a directory walk.** macOS keeps
  a file's metadata in an ``._X`` companion beside ``X`` on exFAT and removes
  the companion together with its partner. Anything that lists a directory once
  and then acts entry by entry -- ``shutil.rmtree`` does exactly that -- will
  reach an entry that is already gone. Tolerate the missing one, go round a
  second time for whatever the first pass skipped when it gave up, and then ask
  the filesystem whether the job is actually done. Never ``ignore_errors``: a
  directory half removed is worse than one not removed, because it still looks
  like a directory.
* **Refuse on the name you are about to take, not on the folder being
  untidy.** An export refused any target directory that was not empty, which
  is the wrong question asked twice: a folder holding somebody else's files is
  no obstacle, and a folder holding the previous run is not a reason to stop
  either. Work out the names the run will write, compare those, and let
  everything else in the folder alone. Then make the answer theirs: replace,
  go elsewhere, or call it something else -- and when you replace, remove only
  the exact names you are about to write, never a pattern.
* **Anything that warns about a name must ask the code that writes it.** The
  warning and the writer are otherwise two naming rules that agree on the day
  they are written and drift apart afterwards, and the drift shows up as a
  refusal nobody was warned about. Split the naming into a function that says
  what *would* be written, and have the writer use the same function.
* **A step that was asked for and did not happen has to be said out loud.**
  The export's optional last step refused -- correctly -- to merge four
  libraries that each keep masking data, wrote the reason into the log pane,
  and the window then ended on "export finished". The person had ticked the
  step, got the copies and no explanation, and reported it as the step not
  working. Report the *absence* of an expected outcome as prominently as the
  outcome, and never let a summary line say a job finished when a part of it
  was skipped.
* **Give the one refusal a person can overturn its own class.** Most refusals
  are final; this one -- losing all but one library's masking data -- may be
  perfectly acceptable, because everything else comes across either way. An
  interface that can only match the message text can do nothing but print it,
  which is precisely what happened. A class the caller can catch turns the
  refusal into a question: name what survives, what is lost, where the result
  goes and what it costs, and let the answer take the step again on what is
  already written rather than redoing the work before it.
* **When a test stubs out a function, let the stub take what it does not
  know.** Adding an argument to the real function broke three stubs and with
  them the single most important test in the suite. `**rest` in a stub costs
  nothing and keeps the test testing what it was written for.
* **Let the other program's own backups tell you what it writes.** Before
  writing keywords into a foreign database, two backups that program had made
  itself were compared table by table. That showed two derived tables nobody
  would have guessed and proved a third, expected one untouched. It needs no
  experiment on live data, and it is stronger evidence than any: thousands of
  real cases instead of one.
* **An undo that restores the backup is only right while nothing has happened
  since.** Where a person goes on working in the same file, take back the rows
  the run wrote, each only if it is still exactly that row, and keep what
  something else has come to use.
* **A write-ahead log that exists is not a log that holds something.** On exFAT
  SQLite leaves a side file of one byte after a clean close. A check for
  "exists" or "not empty" then refuses a sound database, the tool's own result
  first of all. Anything shorter than the log's 32-byte header is empty.
* **Check names against the collection, not against a dictionary.** Folder names
  are made of towns and people, and a spell checker turns those into ordinary
  words ten times for every slip it finds. The words the collection already uses
  are the better reference. Measure it on real names before choosing, and leave
  the decision to a person: the spelling in use may itself be the wrong one.
* **Read a file name back from the disk before storing it.** exFAT on a Mac
  returns an umlaut decomposed whatever was asked for, the internal disk returns
  it as given, and Lightroom's catalog follows its disk. Compare names composed,
  store what the directory listing says.
* **Where disk and database change together, commit the database last** and
  journal each rename before it happens. The database is then all or nothing,
  and after a power failure one look at it says which way the disk has to go.

## Functional requirements

* Folder structures as an ordered list of levels; each level a template of
  literal text plus placeholders. Unlimited levels, freely combinable.
* Placeholders for year, 2-digit year, month, padded and unpadded day, hour,
  minute, month name, short month, quarter, ISO week, ISO year, weekday, short
  weekday, day of year, camera model, camera slug, camera serial, lens, lens
  slug, file format, extension, lower-case extension, original folder, folder
  label — and, from the photograph itself, rating, colour label, ISO band and
  focal-length band. Thirty of them by the end, which is worth knowing before
  you write the list into prose somewhere: derive that number, never type it.
* Ready made presets (day, year/month/day, year/week, camera/day, ...).
* Two placement modes: build the structure below the current folder, or build a
  new tree elsewhere and register it as an additional root folder.
* Selection by root folder, catalog folder, file extension.
* Handle photos with no capture date (unsorted folder / skip / abort).
* Handle name collisions (rename with catalog update / skip / abort). Never
  overwrite an existing file.
* Move XMP sidecars with their photo, both naming conventions
  (`IMG.xmp` and `IMG.CR2.xmp`), renaming them alongside.
* Sanitise folder names for Windows, macOS and Linux: illegal characters,
  trailing dots, reserved device names (CON, LPT1, ...), length limit, optional
  ASCII folding.
* Reusable configuration profiles.
* One preference, read by every front end, for the language everything speaks.
  A switch per window that lasts until the window closes is not a setting but a
  chore. Guess it once from the machine before anybody has chosen — and on
  macOS that means reading
  `~/Library/Preferences/.GlobalPreferences.plist`, because a terminal commonly
  carries `LANG=C.UTF-8`, `locale.getdefaultlocale()` answered `en_US` on a
  machine that was German throughout, and a graphical application gets no
  `LANG` at all. Then pin the language in the test fixtures: output that
  depends on whose machine the suite runs on is not something a test may
  assert on.

## Non-functional requirements

* Python, cross-platform, minimum version = the one the target OS ships.
* A dry run that writes absolutely nothing and shows the complete plan; export
  as JSON and CSV.
* Safety, in this order: pre-flight checks → verified catalog backup → staged
  catalog transaction → journalled file moves → commit LAST → verification.
  Automatic rollback of both database and filesystem on any failure. A separate
  undo command driven by the journal.
* Same-volume moves via atomic rename; cross-volume via copy, checksum compare,
  then delete, with a free-space pre-check.
* A log file recording every executed step, numbered, plus a debug mode with
  source locations and SQL.
* A text interface and a graphical one, both structured so that no core module
  knows a user interface exists.
* Unique revisioning where every feature extension is a MAJOR bump. Revision
  and build date shown in every interface and every log header, from a single
  source of truth.
* Documentation in English and German, kept in parallel: overview,
  installation, before you start, usage, structures, safety, FAQ, how it
  works, architecture, development continuation, versioning, history, open
  issues, prompts, and a chapter per tool beyond the first. Number the files
  so the two trees can be compared by a test. The history is the one nobody
  forces you to write and the one that turns out to matter: it is where the
  record of what has actually been proven against real data lives.
* Installation scripts for macOS, Linux and Windows creating an isolated
  virtual environment.
* Tests against a synthetic catalog so no Lightroom installation is required.
* Dual licence MIT OR GPL-3.0-or-later.

## Working method

Ask clear questions where two readings would lead to materially different work.
Verify against a real catalog read-only first. Never run a live migration on the
user's library without explicit consent. Commit and push at every milestone.
````

---

## 3. Entwicklung fortsetzen

Der zum Weiterarbeiten nötige Kontext steht in
[10-entwicklung.md](10-entwicklung.md) — aktueller Stand, was *nicht* erledigt
ist, Teststrategie und wo welche Änderung hingehört.
[13-offene-punkte.md](13-offene-punkte.md) enthält den priorisierten Rückstand,
die bereits getroffenen Entscheidungen und die noch offenen Fragen.

Zwei Dinge sind nachweislich nicht erledigt, und sie sind die ehrliche Antwort
auf „was fehlt noch": Das Windows-Installationsskript lief noch nie unter
Windows (O-3), und nur ein Lightroom-Katalogschema ist gegen eine echte
Bibliothek verifiziert (O-4).

### Die Kurzfassung

```bash
git clone https://gitlab.com/andy-freund/LR-CompanionSuite.git
cd LR-CompanionSuite && python3 -m venv .venv && source .venv/bin/activate
python -m pip install --upgrade pip && python -m pip install -e '.[dev,gui]'
pytest                                            # 1.240 Tests sollten grün sein
```

*Benutzt* wird die Suite aus einer eigenen, nicht-editierbaren Installation,
nicht aus diesem Arbeitsverzeichnis — `~/.local/share/lr-companion-suite/venv`
mit Startern in `~/.local/bin`. Nach jeder Änderung, die jemand sehen soll,
`./install/install-macos.sh --with-gui --no-path` erneut laufen lassen; es ist
idempotent und benutzt die vorhandene Umgebung weiter. Wer das auslässt,
betrachtet einen Stand von vor der eigenen Änderung.

Auf einem neuen Mac nicht von Hand: Was nicht im Repository liegt, muss mit
umziehen. Siehe [Umzug auf einen anderen Mac](10-entwicklung.md#umzug-auf-einen-anderen-mac);
`python3 scripts/move_mac.py prompt` gibt den ersten Prompt für dort aus.

Danach in dieser Reihenfolge lesen:

1. `CLAUDE.md` — die Übergabe, und was man nicht neu herleiten muss
2. `docs/de/10-entwicklung.md` — wo die Dinge stehen
3. `docs/de/09-architektur.md` — die Modulkarte und die Regel, dass kein
   Kernmodul eine Oberfläche kennt
4. `docs/de/13-offene-punkte.md` — was als Nächstes ansteht. O-1 und O-2 sind
   geschlossen; die lebenden beginnen bei O-3, die aktuelle Arbeit ab O-43
5. `docs/de/08-funktionsweise.md` — die Katalog-Interna
6. `src/lrcompanion/planner.py` — das Herzstück des Ordnerwerkzeugs
7. `src/lrcompanion/metasearch/store.py` — der Index und was er enthält
8. `src/lrcompanion/suite/launcher.py` und `src/lrcompanion/colours.py` — die
   Suite als Ganzes: das Fenster, das die Werkzeuge anbietet, und die
   Einstellungen, die der Person gehören und nicht einem Werkzeug
9. `src/lrcompanion/gui/app.py` — das Qt-Frontend, falls die Oberfläche dran ist

### Prompt zum Fortsetzen mit einem KI-Assistenten

```text
Setze die Arbeit an LR-CompanionSuite fort, einer Python-Suite aus fünf
Werkzeugen für Adobe-Lightroom-Classic-Kataloge, mit einem Starter (`lrcs`)
darüber: LR-FolderCraft sortiert Ordnerstrukturen neu, indem es den
SQLite-Katalog (.lrcat) umschreibt und dabei die Dateien verschiebt;
LR-MetaSearch führt einen nur lesenden Index über alle Bibliotheken, durchsucht
ihn und exportiert eine Auswahl als verkleinerte Kataloge, die es auch zu einem
zusammenführen kann; LR-LinkRepair repariert Stammordner, die ins Leere zeigen;
LR-CheckVersion meldet, in welchem Zustand jede Bibliothek ist, welche
hinter dem Lightroom-Stand der übrigen zurückliegen und was in ihnen nicht
stimmt; und LR-KeywordCraft macht aus Ordnernamen Stichwörter. Das Repository liegt unter
https://gitlab.com/andy-freund/LR-CompanionSuite.

Lies zuerst: CLAUDE.md (die Übergabe und die Lehren, die man nicht neu
herleiten muss), docs/de/10-entwicklung.md (aktueller Stand und was NICHT
erledigt ist), docs/de/13-offene-punkte.md (der Rückstand, Punkte ab O-1
nummeriert) und docs/de/08-funktionsweise.md (Katalog-Interna und
Ausführungsreihenfolge).

Konventionen: Python-3.9-Basis mit `from __future__ import annotations`; kein
Kernmodul darf aus einer Oberfläche (cli, tui, gui) oder aus dem Paket eines
Werkzeugs importieren — metasearch, linkrepair, checkversion, keywordcraft, suite (ein Test
wacht über zwei davon, die Regel gilt für alle); jede Zustandsänderung läuft über logging_setup.step(); jede
Feature-Erweiterung erhöht die Hauptversion und bekommt ein deutsches
Einwort-Codename, verhaltensneutrale Arbeit erhöht die Nebenversion; die
gesamte Dokumentation existiert auf Englisch und Deutsch und beide Fassungen
sind gemeinsam zu pflegen; zu jeder abgeschlossenen Revision committen, taggen
und pushen.

Bevor du den Executor änderst, stelle sicher, dass
tests/test_executor.py::test_rollback_restores_everything_when_a_move_fails
weiterhin grün ist — es ist der wichtigste Test der Suite.

<hier beschreiben, was zu tun ist>
```
