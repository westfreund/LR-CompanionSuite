# Changelog

All notable changes to LR-FolderCraft are documented here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
Versioning follows the project rule that **every feature extension is a major
change** — see [docs/en/11-versioning.md](docs/en/11-versioning.md).

For **why** each change was made, and what happened between the releases, see
[docs/en/12-history.md](docs/en/12-history.md) /
[docs/de/12-historie.md](docs/de/12-historie.md).

Alle wesentlichen Änderungen an LR-FolderCraft sind hier dokumentiert. Die
Versionierung folgt der Projektregel, dass **jede Feature-Erweiterung eine
große Änderung** ist — siehe [docs/de/11-versionierung.md](docs/de/11-versionierung.md).

---

## [56.1.0] — 2027-01-02

### Changed

- **LR-KeywordCraft says loudly why a library cannot be used.** With Lightroom open both
  pages are empty, and one quiet line explained it. Now a coloured notice says what is the
  matter and what to do: Lightroom has it open, not closed cleanly, drive missing, not
  readable.
- While the notice is there the window looks again every two seconds and fills itself once
  the library is free.

### Fixed

- An error while reading a library left the window at "Reading the library…" for good.

### Tests

1,240 in all.

## [56.0.1] — 2027-01-02

### Fixed

- **A corrected keyword could come back.** Where a remembered decision for a folder name
  contained the old word among others, such as `Journey, Stokholm`, correcting the keyword left
  the decision alone, and the next *Add keywords…* made the old one again. Such decisions now
  follow the correction, and taking it back restores them.

### Confirmed

- **Correcting keywords on a library in real use** (O-53), splitting at commas included:
  every assignment as expected.

### Tests

1,236 in all.

## [56.0.0] — 2027-01-02

"Wörterbuch": LR-KeywordCraft also asks a dictionary about keywords and folder names.

### Added

- **A dictionary behind the checks** (O-54): on the page with the keywords, under *Check
  names…* and *Rename folders…*, in `lrkey keywords` and `lrkey names`. It finds a slip that
  has no right spelling beside it in the library. What only the dictionary says is yellow,
  never red, and *Tick all* leaves it out.
- **It is right** in the lists of names and folders. The word is remembered beside the library
  and not pointed out again.
- *Not in the dictionary*, a choice above the list of keywords, for words there is no proposal
  for. Mostly names, so they stay green.

The dictionary is the spell checker of macOS, without network. On Windows and Linux the
checks work as before.

### Changed

- A misspelling used more often than the right word is no longer proposed in its place, if
  the dictionary knows the right one. This had happened when renaming folders.

### Tests

1,233 in all.

## [55.0.0] — 2027-01-01

"Rotstift": LR-KeywordCraft renames the keywords a library has and merges two that mean
the same.

### Added

- **Correct…** on the page with the keywords, and `lrkey correct` (O-53, second step). The
  name of a keyword that is there already merges the two; a comma makes several out of one.
  Backup, journal, check and taking back as for every run.
- Smart collections whose rules name an old word are pointed out before anything is written.
- Where a folder name still says the old word, the correction is remembered, so that the
  next run does not bring it back.

### Changed

- The traffic light, the log, *History…* and *Take back last run…* are below both pages.

### Confirmed

- **Renaming and merging a keyword and taking both back, in Lightroom**, on the test
  library (O-53).

### Tests

1,215 in all.

## [54.0.0] — 2027-01-01

"Sichtung": LR-KeywordCraft lists the keywords a library has and says which of them
look wrong.

### Added

- **Keywords in the library**, a second page in the window (O-53, first step): every
  keyword with its number of photographs, sortable and searchable, in traffic-light
  colours with the reason in words. It changes nothing in the library.
- *It is right* turns a keyword green; that is remembered beside the library.
- *Save as list…* and `lrkey keywords`, with `--all` and `--csv`.

### Tests

1,191 in all.

## [53.0.0] — 2027-01-01

"Fahrtenbuch": LR-KeywordCraft shows every earlier run and takes back the ones you
choose.

### Added

- **History…**: when each run was, what it did in detail, whether it still stands.
  Tick one or several to take them back, the newest first.
- `lrkey runs --details`, and `lrkey undo` takes several journals.

### Confirmed

- **Renaming a folder and taking it back, in Lightroom**, on the test library (O-52).

### Tests

1,176 in all.

## [52.0.0] — 2027-01-01

"Türschild": LR-KeywordCraft renames folders, on the disk and in the library
together.

### Added

- **Rename folders…** and `lrkey rename` (O-52): with a proposal where a name looks
  misspelled, a verified backup, a journal and a way back. Names other libraries that
  use the same folders. Puts itself right after an interruption. Tried on exFAT; **still
  to be confirmed in Lightroom**.

### Changed

- **Remembered corrections lie beside the library**, as `<library>.lrkey.json`, and
  travel with the drive. What r51.0.0 remembered is taken over.

### Tests

1,171 in all.

## [51.0.0] — 2027-01-01

"Lektorat": LR-KeywordCraft points out names that deserve a second look before
they become keywords.

### Added

- **Check names…**: slips, long names, and names that are really several keywords,
  with a proposal to tick, change or leave. The folders keep their names.
- **Another word for the library**: type it, or pick one of its own keywords.
- Both are **remembered per library**, and the command line uses them too:
  `lrkey names`, `--rename OLD=NEW`, `--ignore-names`.

### Changed

- A library without a single keyword is told so, and what to do about it, instead
  of "keeps its keywords differently".

### Confirmed

- **The first run on a library in real use** (O-50): 220 assignments on 44
  photographs, compared with the backup, nothing lost.

### Tests

1,143 in all.

## [50.0.0] — 2027-01-01

"Brücke": LR-KeywordCraft opens the library in Lightroom, and has been confirmed
there.

### Added

- **Open in Lightroom**, a button beside the library.
- **The window notices by itself** when Lightroom has opened or closed the library
  in the meantime, and keeps the ticked folders.

### Confirmed

- **Lightroom accepts what LR-KeywordCraft writes** (O-50): no message, the new
  keywords with their counts; after taking the run back, a keyword given by hand
  in between was still there.

### Tests

Two, 1,126 in all.

## [49.0.0] — 2027-01-01

"Ampel": LR-KeywordCraft shows how far a run is, and how it ended.

### Added

- **A progress bar** in the LR-KeywordCraft window, measured rather than
  animated: bytes copied and compared, keywords written, the check.
- **A traffic light** for the result, with the same thing in words. Green: the
  check passed. Yellow: refused, the library is unchanged. Red: the check failed
  or something unexpected happened.

### Fixed

- **The icon in the macOS Dock** was no longer shown after an update. The
  installer deleted the application and made it again; it is written over now.

### Tests

Three, 1,124 in all.

## [48.0.0] — 2027-01-01

"Stichwort": a fifth tool, LR-KeywordCraft, makes keywords out of folder names
(O-50).

### Added

- **LR-KeywordCraft** (`lrkey`), with a window, a command line, a mark and a tile
  in the launcher. Text, date, year, month and library name become keywords on
  every photograph of the chosen folders that lacks them. It only adds.
- **Verified backup, journal and check** around every run, and an undo that
  removes exactly the run's assignments and leaves later work in Lightroom alone.
- **Refuses** a library that is open, was not closed cleanly, or is behind
  Lightroom's current version.
- **`scripts/make_keyword_testbed.py`** builds a small library of copied
  photographs for trying it out in Lightroom.
- Chapter 16 in both languages.

### Fixed

- **LR-CheckVersion reported unwritten changes that were none**: on exFAT, SQLite
  leaves a one-byte `-wal` after a clean close.
- **`scripts/move_mac.py`** put the catalog copies of LR-LinkRepair's runs into
  the small settings package. They travel with the backups now.

### Not yet confirmed

Lightroom opening a library this tool has written to. Proven so far on copies of
real libraries, table by table.

### Tests

68 new ones, 1,121 in all.

## [47.0.0] — 2027-01-01

"Aufgeräumt": replacing an export can take Lightroom's previews with it (O-44).

### Added

- **The "Replace" question names Lightroom's preview folders** beside the
  catalogs it would replace (`Previews`, `Smart Previews`, `Helper`), with their
  size. A tick deletes them too; without it they stay.
- **`lrms export --overwrite-previews`** does the same together with
  `--overwrite`, which on its own only names them.

### Fixed

- **"Replace" and `--overwrite` deleted a catalog even while Lightroom had it
  open.** They now refuse, before any file is touched.

### Tests

Five, 1,053 in all.

## [46.0.0] — 2027-01-01

"Ortswechsel": the index can be kept somewhere else, from the window (O-42).

### Added

- **Change place …** and **Standard place** beside the index file on
  LR-MetaSearch's Libraries tab. The choice applies to every tool in the suite.
- **`lrms location`** says where the index is and what it holds;
  `--copy-to FOLDER`, `--use FILE` and `--standard` change it.
- The index is copied and checked, and the old file stays. An index already in
  the chosen folder is never overwritten: it is used, or kept under a dated name.
- If the chosen place is missing, the suite says so instead of starting an empty
  index there.
- `scripts/move_mac.py` packs the index from wherever it is kept.

### Fixed

- `lrms gui --index PATH` was documented and ignored: the window opened the
  standard index.
- A Lightroom catalog given as `--index` is refused. Before, the index's own
  tables would have been written into it.

- The published pictures of LR-MetaSearch showed the name of the computer they
  were taken on and its disk's id. They now show example values.

### Tests

Twelve, 1,048 in all.

## [45.0.0] — 2027-01-01

"Griffbereit": the right click reaches LR-FolderCraft too, the one window that
had none (O-47).

### Added

- **A right click on the catalog field** opens the library in Lightroom, shows
  it in the Finder or Explorer, or copies its path. Cut, copy and paste stay
  where they were, above the new entries.
- **A right click on a row under Folders & rules** shows that folder on disk.
  The row answers with its real path, so two root folders that both hold a
  `2019/` are told apart.
- While a run is writing to the catalog, *Open in Lightroom* is greyed out.

### Fixed

- The right-click menu kept the language its window was opened in. After a
  switch under *Actions* it answered in the other one, in every window that
  had the menu.

### Tests

Four, 1,036 in all. Each was proven by taking its safeguard out and watching
it fail.

## [44.2.1] — 2027-01-01

Found while checking that the move to another Mac had worked.

### Fixed

- **`lrms status` warned about differing Lightroom versions when every library
  it listed was on the same one.** It counted the file Lightroom leaves behind
  when it upgrades a library, which the index knows as a copy and does not
  list. The warning now speaks about the libraries shown; with `--all` that
  includes the copies.

### Fixed in the documentation

- The development chapter still said that no result had been opened in
  Lightroom and that grown folder structures had never met a real library.
  Both happened in August 2026.

### Tests

One, 1,032 in all. And four repaired that left a window open: each passed, and
the process then aborted if nothing else ran after it. Every window test was
run on its own to find them.

## [44.2.0] — 2027-01-01

Moving to another Mac. Nothing here alters what the programs do.

### Added

- **`scripts/move_mac.py`**: `pack` on the old machine, `restore`, `setup` and
  `check` on the new one, `prompt` for the assistant's first instruction there.
  The repository is public, so settings, profiles, the library index, journals,
  the assistant's memory and old chats travel in a private package instead.
  Every file is checked against its checksum; nothing that differs is
  overwritten.
- "Moving to another Mac" in the development chapter, both languages.

### Fixed in the documentation

- The development setup installed `.[dev]` without the graphical interface, so
  a fresh checkout could not run the window tests, and it did not say that the
  pip that comes with macOS has to be updated first.

### Tests

Six, 1,031 in all. And one repaired: the LR-LinkRepair icon test left its
window open, so the file passed and then aborted when it was run on its own.

## [44.1.0] — 2026-09-20

A documentation audit on its own, not as part of a change. Nothing here alters
what the programs do.

### Fixed in the documentation

- **The suite has four tools.** The English README said three, the German one
  said two, and neither table listed LR-CheckVersion. The website page said
  three above a table of four.
- **Fourteen presets**, not twelve, in both READMEs.
- **Nine pre-flight checks**, and a tenth when sources are missing — the
  status tables said eight.
- **Six right-click lists in three windows**, not "seven in four": the
  LR-FolderCraft window has none, which is now O-47 rather than a wrong
  number.
- The build-date badges had read 17 September since r38.
- The versioning chapter quoted r43.0.0 and "Angeklickt" to explain where the
  single source of truth lives.
- `--backup-dir` does not exist and never did; the backup location comes from
  `LRFC_BACKUP_DIR` or a profile's `backup_dir`.
- The library index chapter still listed "the target directory has to be
  empty" among its notes, 175 lines below the paragraph that replaced that
  rule in r36.0.0.
- The installers write five launchers and six Windows shims, not one and
  three, and `-NoApp` was missing from the Windows options.
- Six `lrms find` options were documented nowhere: `--min-iso`, `--max-iso`,
  `--min-focal`, `--max-focal`, `--only-copies`, `--include-superseded`.
- The revision table promised "every revision, in order" and had its last
  three rows backwards; its lead-in still counted thirty-nine.

### Added to the documentation

- The launcher has a section of its own, and the colour choice is named where
  the suite's other remembered settings are.
- The verification table carries what was proven on 20 September, including
  the two faults found by rendering a window and looking at it.

### Tests

Five, and two of them are repairs of tests that could not fail:

- The flag check descended exactly one level of subcommand, so the whole of
  `lrms find` was never checked. It now walks every parser, and immediately
  found the six undocumented options above.
- The versioning-example check asked whether the current version appeared
  anywhere in the file — which the revision header at the top satisfied,
  while the example below it sat three revisions back. It now reads the
  assignment itself.
- New: the revision rows must be in ascending order and match the changelog;
  the tool count in prose must match `TOOLS`; the number of right-click lists
  must match the code.

1,025 tests.

---

## [44.0.1] — 2026-09-20

### Fixed

- **A right click on a library did nothing.** The menu shipped in r43.0.0 was
  never reachable: PySide holds a bound method connected to a signal only
  weakly, and the object carrying the menu was stored nowhere, so it was
  collected as soon as the window had finished building itself and the
  connection went quietly dead. It is now a `QObject` owned by its table,
  which lives exactly as long as there is a table to click on. All six lists
  in three windows were affected — LR-FolderCraft's window has no such menu
  yet, which is O-47.
- The library lookup asked `self.sender()` for the table that was clicked.
  That answers about signals connected to the *window*, and the menu's signal
  is connected to the menu — so it named no table and the search guessed
  between the two. The clicked table is now handed in.

### Notes

- Every test of the menu called the lookup method directly, so all of them
  passed while the feature did nothing. There is now one that goes the whole
  way — the signal, the lookup, the entries that come back — and it fails
  without the fix. The modal `QMenu.exec` sits behind `Reveal.show_menu` so a
  headless run can build the menu without waiting on one.

---

## [44.0.0] — 2026-09-20 — "Eingefärbt"

Andreas asked for a window design based on light turquoise tones, and for
schemes he could choose between and keep in the settings.

### Added

- **Seven colour schemes for the whole suite**, chosen under *Actions →
  Colours* in every window and in the launcher. The choice is remembered
  beside the language, and it holds for every tool: a window that coloured
  only itself would be worse than one that coloured nothing.
- **Turquoise, dark is the new default.** The suite is used beside Lightroom,
  often on the same screen, and a bright window next to a dark one is a lamp
  in the corner of your eye while you are judging an exposure. The other six:
  Turquoise light, Slate dark, Amber dark, Lilac dark, Paper light, and
  *System colours*, which is the way back to what the operating system draws.
- **`lrcs --colours <name>`** sets the scheme from the terminal, so a window
  left in colours you cannot read can be put right without opening one.

### Changed

- Each tool's mark is drawn in the scheme's accent rather than in the text
  colour, so the colour that was chosen is visible without anything being
  selected.
- Tick boxes are drawn by the theme: an outline when empty, filled with the
  accent when ticked. Not decoration — setting any stylesheet on the
  application makes Qt draw every check indicator itself, and its idea of one
  without a rule is a bare check mark with no box, so an unticked row shows
  nothing at all. That is the r40.0.x fault over again, and it was found by
  rendering the value list and looking at it.
- Warnings, errors and notes are drawn in a pale ink on a dark window and a
  deep one on a light window. A red that reads on paper disappears on
  Lightroom's grey, which would have made the pre-flight warnings the least
  readable text in the window at the moment they matter most.
- The windows re-tint themselves when the colours change under them, whether
  that was a choice in the menu or the system switching between light and
  dark. LR-FolderCraft already did; the other three and the launcher's tiles
  now do too.

### Notes

- Every scheme is checked for contrast by a test rather than by eye: 4.5:1 for
  ordinary text and 3:1 for the secondary writing, against both the window and
  the field behind it. Two accents were darkened when the test first ran.
- The colours are data in `colours.py` with no Qt in them; only
  `gui/theme.py` turns a scheme into a palette. A test holds that line.

---

## [43.0.0] — 2026-09-20 — "Angeklickt"

Four things from Andreas using the suite.

### Added

- **A tile opens its tool wherever it is clicked**, not only on its button. The
  button stays: it says what the click will do, and it is what a keyboard
  reaches. The pointer says the tile is clickable before it is clicked.
- **A right click on a library opens it in Lightroom**, and on a library, a
  folder or a photograph shows it in the Finder (Explorer on Windows) — in the
  library list, the CheckVersion tab, the search results, the library folders,
  and the tables in the LR-CheckVersion and LR-LinkRepair windows. Also **copy
  the path**. A photograph is shown in its folder, never opened: "where is
  this?" is not a request to start an editor. A library whose drive is in a
  cupboard says so rather than failing.
- **After a finished export the window offers to keep the settings** as a
  profile — the one chosen, by name, or a new one. It stays quiet when the
  chosen profile already says exactly this.
- **`lrcompanion/reveal.py`**, which knows what each platform does with a path,
  and **`gui/menus.py`**, the one right-click menu all seven tables share —
  three copies of "Show in Finder" would have drifted apart.
  `checkversion.open_in_lightroom` now goes through `reveal` too.

---

## [42.0.0] — 2026-09-19 — "Nachberechnet"

Andreas found that Lightroom Classic brings missing AI masks back —
*Update AI Settings*, ⌥⌘U — and asked for it as a pop-up and in the
documentation, and for the reduced copies to go into a folder of their own.

### Added

- **How to have Lightroom compute AI masks again**, as a pop-up straight after
  a merge that left AI mask data behind, and under *Actions › Recompute AI
  masks in Lightroom…* at any time: one photograph in Develop, or all of them
  in the Library grid — select all, expand stacks, *Photo › Develop Settings ›
  Update AI Settings*. The command line prints the same after such a merge.
  Written into both index documents too.
- **The reduced copies go into `Auswahl-Bibliotheken/`** inside the export
  folder. The folder then holds what is opened — the merged catalog, its mask
  list — and the copies it was made from sit one level down. The marker stays
  in the export folder; scans, refreshes and the check for export copies
  already in the index look for it in every folder above a catalog, so a copy
  one level down is still known for what it is, even when named outright.

### Changed

- **"Lost" was the wrong word.** Missing AI mask data is work for Lightroom,
  not a loss: the develop settings still say what each mask is. The merge
  dialog, the log, the command line and the mask list beside the catalog
  (*recompute in Lightroom* where it said *lost*) say so now. The merge still
  asks before it goes ahead.

### Verified

By Andreas in Lightroom Classic, on a merged catalog: every AI mask whose data
had stayed behind was computed again by *Update AI Settings*.

---

## [41.0.0] — 2026-09-19 — "Maskiert"

Andreas: editing points as a selection criterion — above all AI masks and
masks.

### Added

- **Masks** and **Edits**, two value lists on LR-MetaSearch's Search tab,
  beside Flag / Edited. Masks: AI subject, sky, background, people, object,
  landscape, brush, linear and radial gradient, other, and **no mask**. Edits:
  retouched, cropped, black and white, point colour, HDR. Counted, ticked and
  narrowed like every other list; within a list the ticks are alternatives.
  The boxes take no typing: they show the words and keep the names.
- **No mask** answers the question the merge raised: which photographs cannot
  lose anything? Only the AI kinds keep data in `.lrcat-data`; brush and
  gradients live in the develop settings and always travel.
- **`--is mask=…` and `--is edit=…`**, `lrms values mask` / `lrms values edit`,
  and both lists in the terminal interface — which all ask the same table.
- **`metasearch/edits.py`**, which reads masks and edits out of the develop
  settings and Lightroom's own columns. Nothing in `.lrcat-data` is opened.

### Verified

Against Andreas's nine libraries before anything was believed. The meaning of
`MaskSubType` and `MaskSubCategoryID` was taken from the names Lightroom gives
its own masks — every `2` called *Himmel*, every `1` *Motiv*, every `0` without
a category *Objekt*, category 22 *Hintergrund*, 20036 *Person* — as evidence,
never as the rule, since a mask can be renamed. Two things only the data could
say: the fields are written alphabetically, so a mask's subtype comes *before*
its `What` (the first cut read after it and filed all 85 AI masks as "other");
and `hasRetouch` is a string of flags, not a boolean. Re-read into a copy of his
index: all nine libraries in four seconds, 64 photographs with an AI mask, 37
of them a sky.

### Fixed

- **The last rows of the search criteria were only reachable by scrolling.**
  The area's height was a number, 330 pixels, set when the form had fewer
  rows; the new Masks / Edits row — the one asked for — sat below the visible
  edge, and so did the copies box beside it. It is asked of the form now, and
  again once the window is shown, when the fonts have settled (358 pixels
  before, 373 after). Found by looking at the window, not by a test; there is
  a test now. The window also opens taller, 860 rather than 780.

### Changed

- **`store.DETAIL` is 3.** An index read before this knows no masks or edits:
  its photographs are left out of both lists rather than counted as having none,
  and *Catch up the old ones* reads them again.

---

## [40.0.3] — 2026-09-19

### Fixed

- **Only the first row of a value list showed a tick box.** Qt 6.10's macOS
  style draws an item view's check indicator for the first row and for no
  other — checked or not — so every list in LR-MetaSearch showed one empty
  box above a column of bare values. That was Andreas's report all three
  times: "only one checkbox", "only all or nothing", "the boxes are not
  shown". r40.0.1 and r40.0.2 fixed real faults (a list narrowed by its own
  "at least" box; a click that had to hit a dozen pixels), but not this one,
  because nobody had *looked* at the list as it is drawn on his Mac. The value
  lists and the keyword tree are drawn in Qt's Fusion style now, which takes
  its colours from the application palette and follows light and dark mode.
  Verified by rendering the dialog on the real macOS style before and after.

---

## [40.0.2] — 2026-09-19

### Fixed

- **In LR-MetaSearch's value lists only "all" and "none" did anything.** Qt
  ticks a row only when the click lands on its indicator, and in the macOS
  style that is a box of about a dozen pixels at the far left edge of the row.
  Anybody clicks the value itself — and nothing happened, so to Andreas the
  lists looked as though single values could not be chosen at all. A click
  anywhere on a row now ticks or unticks it, the space bar does the same for
  the current row, and the keyword tree behaves alike. Qt is no longer left to
  toggle the rows itself, so a click on the box toggles exactly once rather
  than twice and back. Checked on the real macOS style, not only on the
  offscreen one the tests use.

---

## [40.0.1] — 2026-09-19

### Fixed

- **The star list in LR-MetaSearch's Search tab offered one checkbox.** A value
  list is counted under the *other* criteria already set, and ignores its own
  selection while it does — but it did not ignore the "at least N stars" box
  beside it, which is a criterion about the very same field. With that box on
  five, every other rating had been counted away and the list offered "5" and
  nothing else. Measured on Andreas's index: six values without the box, one
  with it; six either way now.
- **The same for the fields that have a typed twin**: a camera, lens, library
  or extension typed into the box no longer hides the other values from that
  box's own list, and the ISO and focal-length numbers typed beside the band
  lists no longer narrow those lists. One table, `facets.SAME_FIELD`, says
  which criteria describe the same field, and a test checks that every name in
  it exists. The command line (`lrms values`) and the terminal interface ask
  the same function and are fixed with it.

---

## [40.0.0] — 2026-09-19 — "Angelegt"

Andreas: "I would not know how to start a new one." He was right not to.

### Added

- **New… on LR-MetaSearch's Settings tab.** A profile could only be made by
  pressing *Save as…* and typing a name that was not in use — the same trap
  the folder window had until r19.1.0, where making one became its own button
  for exactly this reason. Several profiles over the *same* libraries is the
  ordinary case, not an exotic one: the library folders are named once, and
  one profile searches for a colour while the next asks for five stars.

### Changed

- **Save writes into the profile that is chosen** and no longer asks for a
  name. Without a selection it says which button makes a new one.
- **The profile list has a "(no profile)" row**, so "nothing chosen" is a state
  the window can be in and say something about, rather than the first profile
  in the list standing in for a choice nobody made. Load, Save, Delete and
  Export are switched off until something is chosen; New is not.
- **A new profile never replaces one of the same name without asking.**

---

## [39.1.0] — 2026-09-18

Andreas asked whether the documentation, the history and the generic prompt
were really up to date. They were not, in seven places. Nothing about the
program changed.

### Fixed

- **The architecture map was missing `bands.py` and `drives.py`** in both
  languages, and six top-level modules that had never been on it —
  `resume.py`, `runs.py`, `movelog.py`, `orphans.py`, `exceptions_report.py`,
  `__main__.py`. A test now asks the source tree instead: every module in the
  packages the map claims to cover has to be named in both maps.
- **The development status table still opened with "r1.0.0 is complete"**, said
  the command line had 9 commands where it has 13, and had no row for
  LR-CheckVersion at all.
- **The verification table in the history stopped at 15 September**, although
  everything from r29 onward was proven against Andreas's real libraries as it
  was built. Thirteen rows added: the curation cascade, the first merge, the
  AI-mask refusal, three Lightroom versions in one collection, the 14,103
  "missing" files that were an unplugged drive, the AppleDouble that vanished
  mid-walk, the two exports that failed and the one that did not, and 0 of 9
  libraries becoming 9 of 9 without opening a catalog. And "728 tests by now"
  became 952.
- **The resume prompt still described three tools.** LR-CheckVersion has
  existed since r32.0.0, and the export's merge and the suite launcher were not
  mentioned either. The conventions paragraph was a revision behind as well.
- **The versioning document showed r24.0.1 as the current example** in every
  code block.
- **Neither the installation table nor the FAQ said where the library index
  lives** — the thing Andreas had just had to ask about.

### Added

- **O-42, O-43 and O-44**: choosing the index's location from the window,
  exporting in groups so no masking data is lost at all, and Lightroom's
  preview folders being left behind by "Replace". All three came up while
  building r36–r39 and were answered in passing; now they are written down.

---

## [39.0.0] — 2026-09-18 — "Wiedergefunden"

Andreas, on adding more external drives: should there be one index per drive,
tied to its id? No — one index across all of them is the whole point, because
the question is asked while the drive is in a cupboard. But his second thought
was right: nothing noticed a drive turning up.

### Added

- **`lrms drives`** — what is attached, what moved, what nobody has read in
  yet, and what is in a cupboard, with `--mend` to act on the second.
- **The window checks when it opens.** A drive that came back somewhere else is
  found again by itself; a drive the index has never read is mentioned beside
  the drive list, and **Check drives** offers to read it in. Mending is not a
  decision anybody needs to be asked about; reading a drive in is, so only one
  of them asks.
- **`metasearch/drives.py`**: `attached()`, `survey()`, `mend()` and the
  distinction between a drive that moved, one that was renamed, one never read
  and one absent.

### Fixed

- **A drive that came back at a different mount point looked empty.** macOS
  mounts a second disk of the same name at `/Volumes/Name 1`, and every
  library on it was then unreachable until a full rescan. The index had
  everything needed to do better and used none of it: a catalog is stored with
  its drive's identity and its path *below the mount point*, "so it survives
  remounting" — and nothing ever read it that way. The libraries are now found
  again from those two, without opening a catalog, and only where the file is
  really there. Measured on Andreas's own index: 0 of 9 libraries reachable
  before mending, 9 of 9 after.
- **A renamed drive stays one drive.** The label is updated; the identity is
  what the libraries hang on.

The boot volume is deliberately left out of "a drive turned up": offering to
read in somebody's whole home disk every time a window opens is noise. Scan it
by name and it becomes an ordinary known drive.

---

## [38.0.0] — 2026-09-18 — "Namentlich"

Andreas asked which photographs lost their masking data. Answering it properly
turned up three things behind it, and the answer for his own export turned out
to be "none".

### Changed

- **The store that comes along is the one its photographs need.** It used to be
  the largest, which sounds right and was not: in Andreas's export the largest
  was 5.7 GB and belonged to a library whose fourteen selected photographs had
  no masks at all — it keeps that data for the fourteen thousand staying
  behind. The one library whose selection *did* carry masks had its store
  dropped. Ranked now by how many of the photographs **being merged** carry
  masks, AI masks first.
- **A merge is refused only when a photograph really loses something.** It used
  to refuse as soon as two libraries had a store at all. With the rule above,
  Andreas's four libraries merge with nothing lost and nothing asked — 515 MB
  from `shootings` instead of 5.7 GB from a library with nothing to lose.

### Added

- **A list of the photographs whose masking data did not come along**, by name,
  library and folder, written to `<catalog>-masks-left-behind.csv` beside the
  merged catalog — because that list is worked through in Lightroom afterwards
  and a log pane does not survive the window. Shown in the window and on the
  command line too, and the dialog now names the photographs rather than
  counting libraries. An AI mask is marked *lost* (its raster data sits beside
  its own library); a brush, gradient or radial mask is listed as *kept*,
  because it lives in the develop settings and travels with the row.

### Fixed

- **The merge wrote to its own sources.** Shifting ids and folding duplicates
  are writes, and they were being made into the catalog being read: a merge
  left its sources with shifted ids and one of them without its
  `Adobe_entityIDCounter`, so running it again built a catalog that failed its
  own verification — "the id counter (0) is not above the highest id". Each
  source is copied to a scratch file beside the target now. The catalog only,
  never the blob store.
- **A catalog without an id counter is given one.** An `UPDATE` matching no row
  succeeds and changes nothing.
- **`UNIQUE constraint failed: AgLibraryCollectionChangeCounter.collection`.**
  Two collections that fold into one take their bookkeeping with them, and a
  table with one row per collection then has two. The extra row is dropped —
  and only where the index would have refused it anyway.
- **`sqlite3` "unable to open database file", for real this time.** `merge.py`
  opened catalogs with a hand-written `mode=ro`, which needs POSIX locking that
  exFAT does not have. `catalog/db.py` has known that since r1.0.4; there is
  now one `read_only()` that everything uses, LR-CheckVersion included.

### Verified

Andreas's export, end to end, again: 83 photographs, four libraries, one
`Lila.lrcat` with 83 develop settings, 8 masked photographs and the 2 AI masks
among them **with their data**, `integrity_check` ok, id counter REAL. Nothing
left behind, so no list to write.

---

## [37.0.0] — 2026-09-18 — "Ausgenommen"

Andreas: the export failed with "unable to open database file", a search for
83 lila photographs came back with 164, and the export folder should not be
scanned in the first place. One cause runs through all of it — the export's own
copies were read into the index as libraries.

### Fixed

- **`Path("")` is `Path(".")`.** The reduction used an empty path to mean "no
  copy was written", and every guard was `if str(result.target)` — which is
  `"."`: truthy, and a directory that exists. So a library that contributed
  nothing was handed on as if it had, and the merge tried to open the working
  directory: **"unable to open database file"**. A skipped library now says so
  with a flag of its own, and a reason an interface can print.
- **The export could delete the file it was about to read.** With Replace, the
  target for one library was the source of another — because the copies from
  last time were in the index. A library that lives inside the folder the
  export writes into is left out, and said to be.
- **83 photographs came back as 164.** The reduced copies were in the index
  beside the libraries they came from, so every photograph was found twice.

### Added

- **An export folder says what it is.** Each export leaves a
  `.lr-companion-export` file in its target folder, written before the first
  copy so an interrupted run still leaves a marked folder. A scan walks past
  any folder carrying it, and a refresh no longer re-reads libraries in one.
  Delete the file and the folder is ordinary again — the tool never decides a
  folder is off limits for ever.
- **Exclusions of your own**, in the profile beside the library folders: a
  folder chosen by name, or a pattern such as `*-Auswahl`. `lrms scan
  --exclude PATH` on the command line, repeatable.
- **Libraries can be taken back out of the index.** *Remove from index* and
  *Remove export copies* on the Libraries tab, `lrms forget NAME` and
  `lrms forget --exports` on the command line. No file is touched; reading them
  in again brings them back, marks and groups included.
- **`Index.forget_catalog_by_id()`**, so an interface holding a listed row can
  take it away without going back to the database for a pair of strings — and
  a library recorded as a copy of a forgotten one stops pointing at nothing.

### Verified

Against Andreas's own drive, end to end: 83 lila photographs from four
libraries, four reduced copies, and one merged `Lila.lrcat` — 83 photographs,
83 develop settings, 149 folders, 13 collections, 159 keywords, `integrity_check`
ok, the id counter still REAL, and 5.7 GB of masking data carried across.

---

## [36.0.1] — 2026-09-18

### Fixed

- **"Replace" failed with `[Errno 2] No such file or directory: '._meta'`, and
  left a half-deleted mask store behind.** macOS keeps a file's metadata in an
  `._X` companion beside `X` on exFAT — which is what a photography drive is
  formatted as — and the kernel removes the companion together with its
  partner. `shutil.rmtree` lists a directory once and then deletes entry by
  entry, so a companion it listed was already gone when it reached it; and
  because `rmtree` abandons a directory it could not finish, the store was
  left part-deleted.

  Removal now tolerates an entry that vanishes under it, makes a second pass
  for anything the first one skipped, and asks the filesystem afterwards
  whether the directory is actually gone — "deleted, mostly" being the state
  that caused the damage. The merge's own two cleanup paths went through
  `rmtree(ignore_errors=True)` and would have failed the same way, silently;
  they use the same helper now.

  Reproduced and confirmed on the drive itself: `shutil.rmtree` fails on a
  copy of a real mask store there, `remove_tree` takes it away completely.

- This is the AppleDouble hazard a third time, in a third shape: r1.0.3 had it
  as a file moved twice, r20.0.x as a companion left behind by a copy, and now
  as one that disappears from under a directory walk. Any code that walks a
  directory on a photography drive has to expect entries to move under it.

---

## [36.0.0] — 2026-09-18 — "Platzgemacht"

Andreas: an export into a folder that already holds files of the same name
should ask, and offer a way to choose another folder or another name.

### Changed

- **The export no longer refuses a folder for being non-empty.** That asked
  the wrong question twice over: a folder holding somebody's notes is no
  obstacle, and a folder holding last week's export is not a reason to walk
  away either. It now looks at the names it is actually about to write — one
  `<Library><suffix>.lrcat` per contributing library, plus the merged catalog
  where that step is ticked — and speaks up only when one of them is taken.

### Added

- **A choice instead of a refusal.** The window lists what is in the way and
  offers the three answers there are: **Replace**, **Another folder…**, or
  **Another name…** — which asks for the suffix when the copies clash and for
  the merged catalog's name when that is what clashes. Replacing removes those
  catalogs, their `.lrcat-data` directories and the two journal companions,
  and nothing else in the folder: never a pattern, never a sweep.
- **`lrms export --overwrite`**, and a refusal that names the files it found
  and points at `--overwrite`, `--to`, `--suffix` and `--merge-into`.
- **`subset.planned()`**, which works out what an export would write without
  writing it, and which `build()` now uses itself — so the warning and the
  writer cannot arrive at different names. `merged_file_name()` moved into
  `merge.py` for the same reason: three callers were appending `.lrcat` on
  their own.

---

## [35.0.0] — 2026-09-18 — "Nachgefragt"

Andreas set his "lila" export running with the merge ticked and got four
reduced copies and no merged catalog, with nothing on screen to say why.

### Fixed

- **A merge that did not happen was reported as a finished export.** The
  refusal — four of his libraries keep masking data, and only one such store
  can come along — went into the export log, and the window's last line then
  said "export finished". The step somebody ticked looked as though it had
  simply not run. The window now says plainly that the catalogs were not put
  together, and why: several libraries with masking data, only one library
  contributing, or whatever else the merge reported.

### Added

- **An offer to merge anyway.** Losing one library's masks may be perfectly
  acceptable — the photographs, develop settings, keywords and collections
  come across either way — but it is not a decision that can be taken on
  somebody's behalf. The window asks, naming whose masks survive, what is
  lost, where the result goes and how much masking data has to be copied.
  Saying yes takes the last step again on the copies already written, so
  nothing is exported twice.
- **`MaskLossRefused`**, a class of its own rather than a message an interface
  has to recognise by its words. It is the one refusal a person can overturn,
  and an interface that cannot tell it apart can only report it — which is
  exactly what the window did. `lrms export` and `lrms merge` now point at
  `--accept-mask-loss` when they refuse for this reason.
- **O-40 written into the backlog.** The merge shipped in r31.0.0 with its
  number only in a code comment, so the entry that would have described this
  limitation did not exist. It does now.

---

## [34.0.0] — 2026-09-18 — "Nachgereicht"

Andreas went through the backlog and asked for the rest of it: O-16 corrected,
then O-17, O-18, O-19, O-11 and O-8, across every tool where they apply.

### Added

- **Health checks for a library (O-18)**, in LR-CheckVersion rather than as
  `lrfc doctor` — that is the tool that already walks every library on a
  drive, and one report per collection is worth more than one per catalog.
  Seven checks: root folders that are not attached at all, files not where the
  catalog says, photos whose folder is gone, duplicate names inside one folder,
  capture times in the future, photos with no capture time, folders holding
  nothing. A drive in a cupboard is told apart from lost files — run against
  Andreas's nine libraries the first version reported 14,103 missing files in
  one of them, where the catalog names `/Volumes/LR_Andy/` and
  `/Volumes/Extreme Pro/` is what is mounted. True, and useless. Counts rather than lists: *is
  something wrong, and how much* belongs here; *which photographs, exactly*
  belongs in LR-MetaSearch. `lrcheck report --health`, a tick box in the
  window, and the same in LR-MetaSearch's CheckVersion tab — asked for rather
  than always done, because the first check goes to the filesystem. A check
  the schema cannot answer counts as unanswered, not as zero.
- **Profiles can be handed over (O-19).** `lrfc profiles --export NAME --to
  FILE` and `--import FILE [--as NAME]`, plus **Export…** and **Import…**
  beside the profile list in both windows — LR-FolderCraft's profiles and
  LR-MetaSearch's search profiles alike. An import never replaces a profile of
  the same name without being told. The file carries the revision that wrote
  it and a marker, so a JSON file that is not a profile is refused rather than
  read into an empty one. What travels is the way of working, never the
  library.
- **Four grouping tokens (O-16, the half that was missing):** `{rating}`,
  `{label}`, `{iso}` and `{focal}`, so `{yyyy}/{rating}` or
  `{iso}/{camera_slug}` build folders. The bands come from the new
  `bands.py`, which is the same table LR-MetaSearch searches by: a library
  sorted into `ISO 800-1599` and then searched for `800-1599` must find that
  folder, and two tables drifting apart would be a bug invisible from either
  side.

### Changed

- **Progress is reported per file, and inside a large file (O-11).** Every
  file now, not every twenty-fifth; and a cross-volume copy of more than 8 MB
  goes through in 4 MB chunks, each one saying how far it has got. Below that
  size the percentage would be noise. Rename and same-volume moves are
  unchanged: `os.replace` has no middle to report.
- **O-8 and O-17 are marked closed.** Both were built in r20.0.0 — `lrfc
  resume` and `lrfc history` — and never struck off the list. A backlog
  nobody closes stops being read.

### Fixed

- **LR-CheckVersion's statistics panel could show a stale answer.** Looking
  again with the same row selected changes no selection, so nothing below was
  redrawn — and the panel went on saying the health had not been checked when
  it just had been.
- **The findings column had no words for two of its own findings**,
  `index_behind` on the command line and `unsound` everywhere, so they were
  dropped silently. There is a test now that asks each surface for every
  finding and every health check — the fourth time this project has been
  bitten by a hand-kept list beside a derived one.

---

## [33.0.1] — 2026-09-18

### Fixed

- **After upgrading libraries in Lightroom, LR-MetaSearch kept showing the old
  version, and there was no way to bring it up to date.** Lightroom upgrades a
  catalog **in place** and tells nobody, so the index goes on answering with
  what it read weeks ago — which looks like the upgrade not having worked.
  The CheckVersion tab now reads the version out of the catalog itself (the
  index still says *where* each library is), reports the difference as
  "upgraded since the index read it", and offers a button that reads those
  libraries in again without leaving the tab.
- **A file that is not a database no longer stops a whole drive's report.**
  `sqlite3.connect` is lazy, so the failure came at the first query — outside
  the guard meant to catch it. A photo drive is full of such files: macOS
  leaves an AppleDouble companion (`._Name.lrcat`) beside every file on exFAT.
- **The findings column left out anything it had no words for**, because the
  list of findings it knew was kept by hand beside the table of strings and
  fell behind the moment one was added — the same shape of mistake as the
  launcher's chain of keys in r33.0.0. It asks the strings now.

---

## [33.0.0] — 2026-09-18 — "Angedockt"

Three things from Andreas opening the launcher and looking at it properly.

### Fixed

- **LR-CheckVersion's tile did nothing when clicked.** The launcher matched
  the tool's key in a chain of `elif`, the fourth tool was added to `TOOLS`
  and not to the chain, and the chain ended in a bare `return` — so the tile
  was silent as well as inert. A tool now names its own window
  (`"module:class"`), which makes `TOOLS` what it always claimed to be: the
  only place a tool is added. A tile that still cannot open something now says
  so.
- **The tiles cut their descriptions off.** They had a fixed height of 190 px,
  and LR-CheckVersion's three-line description got two and a half: it needed
  75 px and had 64. A wrapped label reports the height of one line unless
  somebody asks it for a height at a given width, so it is asked — on every
  resize, because the width changes with the window.

### Added

- **An entry where the operating system keeps its programs**, with the suite's
  mark: an application bundle under `~/Applications` on macOS, a `.desktop`
  file on Linux, a Start menu shortcut on Windows. It points at the launcher
  inside the virtual environment, so there is still exactly one installation
  and this is a way in rather than a copy. `--no-app` / `-NoApp` skips it, and
  uninstalling takes it away again.
- **`suite.icns` and `suite.ico`**, written by `scripts/make_brand.py` from
  the same SVG as everything else — Qt writes both formats itself, so no
  `iconutil` and no third-party converter.

---

## [32.1.0] — 2026-09-18

### Changed

- **CheckVersion is the third tab of LR-MetaSearch, not the last.** Settings,
  Libraries, **CheckVersion**, Search, Duplicates, Export. Andreas asked for
  it, and the reason is not tidiness: the tab says which libraries are behind,
  and a library that is behind cannot be merged with one that is not — so
  finding that out at the export is finding it out too late. The same lesson
  as r27.0.0, which put the tabs in the order the work happens in.

### Fixed

- **The screenshot script picks tabs by name, not by number.** It photographed
  whatever sat in position 2, which after this reordering was the wrong tab.
  The order has now changed twice; a number there is a trap that springs
  quietly.

---

## [32.0.0] — 2026-09-18 — "Gleichstand"

O-41, Andreas's own design: a tool that finds out which libraries are behind
the version Lightroom writes today, and walks them through being upgraded —
one at a time, with the dialog left to the person.

His nine libraries stand at **three** different versions, which is what makes
this more than tidiness: two catalogs at different versions cannot be merged
(r31.0.0), because columns are matched by name and whatever a newer schema
holds and an older one lacks would be dropped in silence.

### Added

- **LR-CheckVersion**, the suite's fourth tool: `lrcheck`, a tile in the
  launcher, a window of its own, and a tab of the same name in LR-MetaSearch.
- **What state each library is in**: its version, how many photographs and
  folders, how many picked, rejected, unflagged and edited, the spread of star
  ratings 0 to 5, and the colour labels in use.
- **What is worth knowing besides**: a drive not attached, a catalog Lightroom
  has open, unwritten changes beside it in a write-ahead log (a copy taken now
  would silently lack the last thing done), masking data, and flags that have
  not been read yet — which is said as *not known*, never as nought.
- **Two ways in, deliberately different.** From LR-MetaSearch the index
  already knows every library and answers at once. `lrcheck` pointed at a
  drive reads the catalogs where they lie, which is slower and finds libraries
  the index has never seen.
- **`lrcheck upgrade`** hands each outdated library to Lightroom in turn. The
  reference version is derived rather than asked for: the newest one present
  is what Lightroom writes today, and opening any library raises it by itself
  after a Lightroom update.

### Not done, on purpose

Lightroom Classic has **no scripting dictionary** (no `OSAScriptingDefinition`
in its Info.plist) and its Lua SDK cannot upgrade a catalog or import another
one. The upgrade dialog could only be answered by driving the interface —
finding a button by position — which breaks on the next release, breaks
silently, and breaks against somebody's real library. So the tool opens the
catalog and stops there.

---

## [31.0.0] — 2026-09-18 — "Zusammengelegt"

The export made one reduced catalog per source library and left Lightroom's
*Import from Another Catalog* to put them together, once per library. Andreas
asked for that last step to be done here, and for the copies to be named so
they cannot be taken for the originals.

Verified in Lightroom by Andreas, twice: once on 50 photographs from two
libraries, and once on a selection built around AI-masked photographs.

### Added

- **A last, optional step: one catalog instead of several.** `lrms export
  --merge-into NAME`, or the tick on the Export tab. Built from the reduced
  copies, never from a library, and never handed over unless it passes its
  checks — a merge that cannot be shown to be sound deletes itself and leaves
  the copies to be imported the old way.
- **`lrms merge A.lrcat B.lrcat --to one.lrcat`** for copies that already
  exist.
- **A suffix on every copy** (`-Auswahl` by default, and changeable). A
  reduced export was called exactly what the library is called, and one of
  them is a whole archive while the other is what a search found.
- **The suffix and the merge settings travel in a profile**, beside the search
  criteria and the export target.

### How a merge is made survivable

- **Every id moves, the base catalog's included.** A catalog declares no
  foreign keys at all, and which columns hold references cannot be worked out
  from the values: 88 integer columns of a real library hold nothing but
  numbers that are also valid ids, among them `rating`, `fileHeight` and
  `dateYear`. So the list of reference columns is named, a named list can be
  incomplete, and moving *everything* means a column that was missed points at
  nothing rather than at the wrong row. A photograph missing a keyword is a
  nuisance; a photograph carrying somebody else's keyword is a lie.
- **Proven against the trusted path.** Reducing one catalog to A ∪ B and
  merging the reductions of A and B must produce the same library, table by
  table. On a real 51,496-photograph catalog that holds for 126 of 135 tables;
  the rest differ only in rows the reduction already leaves orphaned.
- **Refused rather than guessed** where catalogs come from different Lightroom
  versions — Andreas's nine libraries stand at three — or where more than one
  of them keeps masking data.

### Fixed

- **`.lrcat-data` cannot be merged by copying files.** It is a RocksDB store:
  `CURRENT` names a `MANIFEST` that lists the files belonging to the database,
  so another store's files add nothing beside them, and the names collide
  anyway. The first cut did exactly that and would have handed over a catalog
  that opens, shows every photograph and has silently lost every AI mask but
  the first library's. One store now comes along whole, the largest, and a
  merge where a second library would lose masks is refused.
- **Every copy gets the suffix, not only the first.** The collision counter
  was called `suffix` too, so the parameter of that name was overwritten after
  the first catalog and the second came out as `bottom_up2.lrcat`.
- **`lrms status` shows each library's Lightroom version** and says so when
  they differ.

---

## [30.2.0] — 2026-09-17

### Changed

- **Every window shows its revision beside the tool's name**, not only in the
  status bar. It was there all along — small, grey, at the very bottom edge of
  a large window, which is where nobody looks. The status bar keeps it, and
  now names the suite in all four windows rather than three.

### Fixed

- **The documented launcher was two tools old.** Its screenshot had not been
  regenerated since r20.0.0: it showed two tiles where there are three, and a
  status bar reading r19.0.0. It survived because whoever regenerated the
  images reverted it along with the genuinely cosmetic diffs — three times in
  one day, by the assistant writing this. The launcher is now rendered from
  the current code like every other picture.

---

## [30.1.0] — 2026-09-17

Documentation caught up with the three revisions before it, and the checks
that would have noticed it had not.

### Fixed

- **`cd LR-FolderCraft` after cloning `LR-CompanionSuite`** — in both READMEs,
  both installation pages, both development pages and both prompt pages. Ten
  places, wrong since the rename in r20.0.0, and at step two of the very first
  thing a new reader does. A test now compares the documented directory with
  the one `git clone` actually makes.

### Changed

- **The generic prompt carries what r28 to r30 cost to learn**: the catalog
  columns for the flag, the edited state and the keyword hierarchy — including
  that `hasDevelopAdjustments` is the obvious choice and is NULL for every row
  of a real catalog; that your own row ids are not a stable identity for
  anything you re-read; that adding a column must not cost somebody their
  index; that SQL `LIKE` treats `_` as a wildcard; how a value list is counted
  and why a field must not count against itself; and where a machine's real
  language setting is on macOS. It is the same English text on both pages, and
  a test now holds them identical and fails when the findings fall behind.
- **The resume prompt describes the suite**, not the folder tool alone, and
  points a new assistant at `CLAUDE.md` first.
- **`CLAUDE.md`** gained the five lessons from r28–r30 that a later assistant
  would otherwise re-derive, and now says where things stand.

---

## [30.0.0] — 2026-09-17 — "Aufgefrischt"

Two things Andreas asked for after r29.0.0 told him to read his libraries in
again: a button that does it, and German as the language the suite starts in.
Looking for the first one turned up a defect that made it dangerous.

### Fixed

- **Reading a library again no longer deletes its marks and groups.** They
  hung on the index's own row ids, which do not survive a re-read, so they
  cascaded away with the photographs and left the group as an empty shell
  with its name intact. Nobody notices until they look. Curation is now
  written down by the photographs' Lightroom UUIDs — which do survive — and
  re-attached afterwards. What cannot be placed waits in the stash rather
  than being thrown away: a library that failed to read today may read
  tomorrow.

### Added

- **Four ways to keep the index current**, on the Libraries tab, on the
  command line and in the terminal. None of them needs a folder to be chosen,
  because the index already records where every library was:
  - **Refresh everything** — read every known library again.
  - **Catch up the old ones** — only those read before the current revision
    knew what it knows, which after r29.0.0 is how flags and edits get filled
    in (`lrms refresh --stale-only`).
  - **Rebuild…** — empty the index and read every known library in again,
    keeping marks, groups and saved searches (`lrms rebuild`).
  - **Discard everything…** — empty it completely, curation included
    (`lrms rebuild --discard --yes`). The one thing here that cannot be
    undone, and it asks first; on the command line it refuses without
    `--yes`.
- **A library whose drive is not attached is named, never dropped.** Removing
  it from the index because it cannot be reached would destroy the one thing
  the index exists for.
- **A language the whole suite remembers.** One preference file read by every
  window, every terminal and every command line. The language switch in any
  window now sets it for all of them, `lrcs --set-language de` sets it
  without opening anything, and `--lang` still wins for a single run.
- **Guessed once, from the computer's own setting**, before anybody has
  chosen. On macOS that means reading the system's own preferences: a
  terminal commonly carries `LANG=C.UTF-8`, and Python reported `en_US` on a
  machine whose System Settings and every other application are German.

### Changed

- **`lrms status` says how much curation is waiting** to be re-attached, if
  any.

---

## [29.0.0] — 2026-09-17 — "Entschieden"

O-38: the three things r28.0.0 could not offer, because none of them is in
the index until the catalogs are read again — Lightroom's flag, whether a
photograph was ever developed, and the keyword hierarchy. Bundled into one
revision so the index is rebuilt **once** rather than twice.

All three were confirmed in a real catalog (51,496 photographs, read from a
backup copy, read-only) before being promised.

### Added

- **Flags.** Picked, unflagged, rejected — `Adobe_images.pick`. In the
  library this was checked against, 33,182 of 51,496 photographs are
  rejected, which makes hiding them the single most effective way to shrink
  a search.
- **Edited or not.** From `hasDevelopAdjustmentsEx`, cross-checked rather
  than assumed: every photograph carrying a mask, retouching or a crop sits
  on the "edited" side.
- **The keyword hierarchy.** Read by walking each keyword's parent, stored
  as `Nature|Animals|Bird`, and offered as a **tree** in the window.
  Choosing a branch finds everything below it, and a branch's number counts
  *photographs*, not keywords — one photograph filed under two keywords of
  the same branch is one photograph.
- All three are criteria everywhere: value lists in the window, `--is
  pick=rejected`, `--is edited=untouched`, `--is keyword_path=Nature` on the
  command line, and the terminal's Values screen. The values are words, not
  numbers, so a saved search reads as what it means.
- **`lrms status` now reports** how many photographs are picked, rejected
  and edited.

### Changed

- **An index is never thrown away over a new column.** The two new columns
  are added to an index already on disk, and each catalog records what it
  was read for (`catalogs.detail`). A library read before this revision
  keeps working, and every interface *says* what it does not know instead of
  counting its photographs as unflagged and untouched. Null means "not
  known" — it is not a zero.
- **The scan builds its query from what the catalog has.** Four hand-written
  variants would have been needed for four optional columns; there is now
  one query with `null` in place of whatever this catalog's Lightroom did
  not keep. The shape of a row no longer depends on the schema version.

### Fixed

- **The index's own indexes are created after the migration, not with the
  tables.** An index names a column, and a column added by a later revision
  does not exist yet in a file written by an earlier one — so creating both
  in one script failed on exactly the files the migration exists to rescue.

### Upgrading

Run **`lrms scan`** again, with the drives attached, to fill the new columns
in. Until then the three new criteria find nothing in the libraries read
earlier, and the window, the terminal and `lrms status` all say so.

---

## [28.0.0] — 2026-09-17 — "Abgehakt"

Andreas, on taking the project over to a new assistant: the search fields
still wanted typing and hoping. Where a field is filled from what the
libraries hold, that list should be on offer — with how often each value
occurs, and boxes to tick.

r26.0.0 did that for keywords alone, counted over the whole index. This does
it for every field, counted under the criteria already set: choose a camera
and the year list says how many photographs that camera took in each year.
A value with a number beside it is a promise that it leads somewhere.

Nothing new is read out of Lightroom for this, so **no library has to be read
in again.** Flags (picked / rejected), the edited-or-not state and the keyword
hierarchy do need a fresh read and are r29.0.0.

### Added

- **A value list behind every field.** A "…" button next to each criterion
  opens what the index holds for it: a line to narrow the list, every value
  with its count, a box beside each one. Offered for keywords, marks, camera,
  lens, library, drive, extension, format, whole folder, folder name, part of
  a file name, year, month, stars, colour label, and — as the steps a
  photographer thinks in — ISO, focal length and aperture.
- **Counted live.** Each list is counted under every *other* criterion
  currently set, so it answers for the search being built rather than for the
  index as a whole. A field never counts against itself: choosing one camera
  does not reduce the camera list to that camera, which would make it
  impossible to see what was chosen over what.
- **Folder names and file-name parts as criteria.** Every segment of a path is
  offered on its own ("2024", "Hochzeiten", "RAW"), matched as a whole
  segment, so asking for `RAW` does not also answer with `RAW-Archiv`. A file
  name offers its letters, not its numbers: `DSC_4711` is offered as `DSC`.
- **`lrms values FIELD`** prints the same list on the command line, under the
  same criteria, and **`--is FIELD=VALUE`** (repeatable) searches by picked
  values. The same field twice means either of them; two fields mean both.
- **The terminal interface** gets the picked-values line and a "Values…"
  screen that offers every field's values with their counts.

### Changed

- **Picked values match exactly, typed text still means "contains".** One box
  carries both: a value that came out of the index is matched whole, text
  somebody typed is a fragment — because a person cannot know how Lightroom
  spelled a camera. Typing into a box drops what a list put there, so the two
  meanings never overlap.
- **The standing keyword panel is gone**, replaced by the "…" button beside
  the keyword field. It counted over the whole index, where the button counts
  under the current criteria, and two keyword lists disagreeing about the same
  number would be worse than one.
- **`--min-iso`, `--max-iso` and the typed ISO/focal ranges are unchanged** and
  still combine with the picked bands, the same way every other criterion in
  the form combines.

### Fixed

- **Which filter fields survive being stored** is now derived from the filter
  itself rather than written out by hand in two places. A field added to only
  one of them came back from JSON as a list and then failed an `in` test, in a
  way nobody traces back to its cause.
- **An underscore in a folder name is a character again.** SQLite's `like`
  reads `_` as "any character", so a search for `LR_Master` would also have
  matched `LRxMaster`.

---

## [27.0.0] — 2026-09-17 — "Vorgemerkt"

Two things Andreas asked for after using the new search tab: the tab order
did not match the order the work actually happens in, and there was no way
to save a way of working -- which folders, which criteria, which export --
under a name and load it again.

### Added

- **Named profiles.** A profile bundles which folders to scan, the full
  search criteria and the export target/options under a name, saved to its
  own small file. The Settings tab -- now the very first tab, loadable
  before anything else -- holds the picker: load, save as, delete.
- **Remembered library folders.** Reading a library in on the Libraries tab
  now also remembers the folder; the Settings tab lists every one remembered
  so far, can add or remove folders without scanning them yet, and "Scan all
  of these now" reads every one of them in one go.

### Changed

- **Tab order now follows the workflow**: Settings, Libraries, Search,
  Duplicates, Export -- read a library in before searching it, not the
  other way round. Settings comes first of all, since loading a profile is
  meant to happen before anything else.

---

## [26.0.0] — 2026-09-17 — "Facettenreich"

Andreas's own report after using the search tab: the form was long, the
keyword field took typing and hoping, and two real fields (ISO, focal length)
were simply missing. All from LR-MetaSearch's own window, which already
searches by keyword, camera, lens and much else — this makes using those
criteria easier, it does not add new ones to the index.

### Added

- **The search tab is two columns, plus a keyword panel**, not one long form —
  the same criteria in roughly half the height, leaving the result table the
  room it had been giving up to the form above it.
- **Every keyword the index has, listed with its count**, filterable as you
  type, check any number and add them to "any of them" in one click — a
  search built from tags known to exist, not typed and hoped for.
- **Camera, lens and library fields suggest real values** from the index as
  you type (`QCompleter`, live), for the same reason: what counts as "a
  camera" is whatever the libraries actually contain.
- **ISO and focal length**, each as a from–to range, reading straight from
  columns the index already carried (`hasAIMasks`'s neighbours) but had no
  field for.
- **Originals / include copies / copies only**, replacing the previous
  "include virtual copies" checkbox with the three actual answers to "which
  copies": a checkbox could only ever say yes or no to widening the search, no
  answer meant "only copies, not the originals".
- `lrms find`/`export` gained matching flags: `--min-iso`, `--max-iso`,
  `--min-focal`, `--max-focal`, `--only-copies`.
- `metasearch.query.lenses()`, alongside the existing `cameras()`.

---

## [25.1.1] — 2026-09-17

### Fixed

- **Every window showed the generic Python rocket in the macOS Dock**, not the
  suite's own mark. `setWindowIcon` had only ever been called on the window
  itself; on macOS the Dock (and the Windows task bar) read the
  *application's* icon instead, which nobody had set except for `lrfc gui`.
  `lrcs`, `lrms gui` and `lrlink gui` now set it too, and `lrlink gui` no
  longer duplicates the window's own construction to do it.

---

## [25.1.0] — 2026-09-17

### Changed

- **LR-LinkRepair's own window explained the machinery, not the point.** The
  "Photos checked" column reported a raw count with nothing to say whether
  that meant proof or failure, and the window offered no explanation of the
  workflow at all before a plan existed. Now a permanent explanation walks
  through the four steps (choose a drive, mark a backup, compute a plan,
  apply it), the column is renamed "Proof" with a tooltip, and its cells read
  "N photo(s) matched" or "none found nearby" instead of a bare number. The
  command line's `plan`/`apply` output gained the same one-line explanation
  of what "(N photo(s) proven)" means.

---

## [25.0.0] — 2026-09-17 — "Neuverknüpft"

O-34: a third tool in the suite, proposed the same day the real catalog
collection turned up a drive that was doing double duty as a backup target.

### Added

- **LR-LinkRepair** (`lrlink`), mending `AgLibraryRootFolder.absolutePath`
  links that lead nowhere after a drive was renamed or a library moved.
  - `lrlink drives` lists every drive LR-MetaSearch's index knows, and which
    ones are marked as a backup target.
  - `lrlink mark-backup`/`--unmark` records that mark -- never guessed from a
    drive's name or contents.
  - `lrlink plan --drive ID` shows, without changing anything, which root
    folders on a drive would be repointed and to where -- only once
    photographs the catalog names are proven to be there, the same proof
    `metasearch.relink` already used for exported copies.
  - `lrlink apply` repoints what was proven: the catalog is backed up and
    verified first, every action is journalled before it is attempted, and
    `lrlink undo JOURNAL` reverses a completed run. This is the first place in
    the suite that writes to a *live* catalog rather than a copy.
  - A drive marked as a backup target is left alone entirely -- a backup
    catalog pointing at its source drive is correct as it is, and bending it
    would arrange for someone to work on copies instead of their photographs.
  - Its own tile in the `lrcs` launcher, its own window, and its own mark in
    the suite's visual family.

---

## [24.0.1] — 2026-09-16

Found scanning a real, older library rather than the synthetic catalogs the
test suite builds -- exactly what verifying r22.0.0 against real data was for.

### Fixed

- **A scan could fail outright on an older catalog.** `hasAIMasks`/`hasMasks`
  (O-36, r22.0.0) were added to Lightroom alongside Select Sky/Subject and
  Denoise; a catalog an older Lightroom last wrote has neither the columns
  nor, sometimes, the `Adobe_imageDevelopSettings` table at all. Referencing
  them unconditionally failed the *whole* catalog with "no such column:
  ds.hasAIMasks" rather than just leaving those two columns at their default.
  The scan now checks for the columns first.
- A run against the real, 47-catalog collection this was found on also
  surfaced "FOREIGN KEY constraint failed" on several unrelated catalogs --
  a side effect of the index file left in a partially-scanned state by the
  failure above, not a second bug. A fresh scan after the fix read all 47
  cleanly.

---

## [24.0.0] — 2026-09-16 — "Zusammengeführt"

The third step promised alongside O-35: a marked selection or a named group
turns into a new Lightroom-mergeable library directly, without first printing
its ids and retyping them.

### Added

- **`--group NAME`** on `find` and `export` (and, for consistency, everywhere
  else `--mark`/`--set` already applied): every photograph in the named group,
  in addition to any other criteria given. Resolved the same way `--id`
  already was, because group membership is not a catalog column to search by.
- **`--id`** now also reaches `find` and `export`, not only `mark` and
  `group-add` -- closing a gap the r21.0.0 changelog had already claimed was
  closed. `lrms group-show NAME` no longer has to be piped into anything by
  hand: `lrms export --group NAME --to DIR` is now the whole command.

---

## [23.0.0] — 2026-09-16 — "Viergeteilt"

O-33: LR-MetaSearch gains a terminal interface, its third front end after the
window and the command line, and the last of the three still missing it.

### Added

- **`lrms tui` / `lrfc index tui`** opens a Textual interface with four tabs,
  in the same order as the window: Search, Libraries, Curating, Export.
  Built the same way the folder tool's own terminal interface was: long jobs
  (scanning, exporting) run on a worker thread so the interface stays usable.
- Marks, saved filter sets and groups (O-35) act on the search currently on
  screen: mark it, save it under a name, add it to a group, or export it,
  without retyping the criteria a second time.
- `--has-ai-masks` / `--has-masks` (O-36) are available as checkboxes on the
  Search tab, exactly where every other criterion is.

### Fixed (during development, never released broken)

- Sharing one index connection between the main thread and a worker thread
  fails every threaded operation: SQLite refuses a connection used outside
  the thread that opened it. Each worker now opens its own connection to the
  same index file, the pattern the window's own workers already used.

---

## [22.0.0] — 2026-09-16 — "Durchleuchtet"

O-36's research, done against a real library's `.lrcat-data` directory rather
than guessed at, and a first safe result from it: which photographs carry an
AI-based mask is now something the index can answer.

### Added

- **`--has-ai-masks` / `--has-masks`** on `lrfc index find` and `export`,
  sourced directly from Lightroom's own `Adobe_imageDevelopSettings.hasAIMasks`
  / `hasMasks` columns. A photograph touched by Select Sky, Select Subject or
  Denoise is now found the same way one with a keyword or a rating always was
  — nothing about `.lrcat-data` itself had to be understood for this, because
  the catalog already carries the answer.
- `lrfc index status` reports how many photographs carry an AI-based mask.
- The scan reads both flags for every photograph; an existing index file
  gains the two columns the next time it is opened, no rescan required.

### Investigated (O-36)

- `.lrcat-data` is a **RocksDB** database using **BlobDB**: a couple of small
  `.sst` files hold short index entries, and the actual mask and edit payloads
  sit in a handful of large `.blob` files — which is why the directory is
  dominated by a few huge files rather than many small ones. Confirmed from a
  real library's file listing, its `OPTIONS-*` file (`rocksdb_version=10.6.2`)
  and a `.sst` dump.
- A sentinel key, `rocksdbIntegrityId`, binds the store to one catalog by
  path, creation timestamp and source MAC address. This confirms the caution
  already taken in O-29: the store is not portable metadata, and export keeps
  treating it as opaque, copied whole or not at all.
- The store's own per-photograph keys (32-character digests) match no column
  in the catalog directly — but turn up, verified byte for byte against a real
  library, as `MaskDigest` inside `Adobe_imageDevelopSettings.text`, Lightroom's
  own serialised develop settings. Each mask entry there already carries a
  name (`MaskName`), a type code (`MaskSubCategoryID`) and further identifiers,
  in plain text, without opening `.lrcat-data` at all.
- Deliberately left alone: the mask raster and geometry inside the `.blob`
  files themselves. Their internal encoding is still completely undetermined,
  and guessing at it is exactly the risk O-36 set out to avoid.

---

## [21.0.0] — 2026-09-16 — "Sichtung"

Curating, agreed as O-35: a photograph can now be marked, a search can be kept
under a name, and photographs can be grouped freely — all inside the same
index that already spans every library, none of it written back to Lightroom.

### Added

- **`lrfc index mark` / `unmark`** attach or remove a freely named label — a
  pick, a reject, a colour of one's own — on every photograph a filter or an
  explicit `--id` selects. A label is a search criterion in its own right
  (`--mark pick`), so a curated selection is found again the same way anything
  else is. `lrfc index marks` lists every label in use, with how many
  photographs carry it.
- **`lrfc index set-save` / `set-list` / `set-delete`** keep a search under a
  name and run it again with `--set NAME` on `find` or `export`, instead of
  retyping the criteria. A set is refused a second name unless `--overwrite`
  is given, so a saved search cannot be replaced by accident.
- **`lrfc index group-add` / `group-remove` / `group-list` / `group-show` /
  `group-delete`** collect photographs into a free group that answers to
  neither a Lightroom stack nor a collection, and can hold photographs from any
  number of libraries at once. A group is created the moment something is
  first added to it.
- All three sit on three new tables in the index (`marks`, `filter_sets`,
  `groups` / `group_photos`); the existing index file gains them the next time
  it is opened; nothing already in it is touched.
- `lrfc index export` and `find` accept marks, saved sets and explicit ids
  exactly where they already accepted keywords, camera or date — a marked
  selection can be exported with its develop settings and virtual copies the
  same way a filtered one always could (O-29).

### Known limits

- Command line only, like the index itself at first (O-27/O-31): the window
  and the terminal interface do not yet show marks, sets or groups.
- Whether Lightroom's AI-based edits (Denoise, sky and subject masks) can be
  recognised from the index is unresearched. `.lrcat-data` is already carried
  along by export (O-29) as an opaque blob store; what is inside it is not
  yet understood. Tracked as O-36.

---

## [20.0.3] — 2026-09-15

### Fixed

- **The reduction deleted the root folder's own row.** A catalog carries a row
  in `AgLibraryFolder` for the root folder itself — empty `pathFromRoot`, no
  files in it — and the pruning that tidied away emptied folders took it along
  with them. The copy had 2 folder rows where the original had 9. Folders are
  left alone now: an empty folder in a reduced catalog is untidy, a folder tree
  missing its root is broken, and only one of those is visible from outside
  Lightroom.

---

## [20.0.2] — 2026-09-15

Reported from Lightroom again: the catalog opened, and the photographs were
not found. Not something the export introduced — the original says the same
thing — but faithfully copying a dead end is not much of a service.

### Fixed

- **An exported catalog is pointed at where the photographs really are.** A
  catalog stores their location as an absolute path; drives get renamed and
  libraries get moved, and the catalog never notices. The library this was
  found on names `/Volumes/Foto_extern/…`, which has not existed for some time;
  the photographs are on another drive entirely.
- **Only with proof.** The search looks in the source catalog's own directory
  and a few above it, trying each tail of the stated path. A candidate is
  accepted only once six photographs named by the catalog are really there.
  `--no-relink` keeps whatever the original says.
- **A search result's `!` now means what it says.** It marked a hit when the
  drive holding the *catalog* was not mounted — which for a library whose
  volume was renamed is exactly when the answer is wrong. It tests the
  photographs' folder now, and the wording says what it found.

---

## [20.0.1] — 2026-09-15

Reported from Lightroom, which is the only place this could have been found.

### Fixed

- **An exported catalog would not open**: *"<name>.lrcat-data could not be
  opened"*. Lightroom Classic 11 and later keeps a directory of that name
  beside every catalog — a key-value store of blobs, masking data among them —
  and the export copied the `.lrcat` and its write-ahead log and left that
  behind. It travels with the copy now.
- The size is said out loud before anything is copied. The store cannot be
  reduced, because it is keyed by things this tool has no business guessing at,
  and it is routinely several times the size of the catalog: 492 MB beside a
  75 MB catalog in the library where this came to light. `--without-data`
  leaves it behind for anyone who decides to.
- The final report said the catalog's size alone after writing half a gigabyte.
- A scan no longer walks into `.lrcat-data`, which holds hundreds of megabytes
  and not one catalog.

### Added

- A test that runs `lrms export` **through the command line** rather than
  around it. The size report shipped with one `..` too many in an import, and
  every existing test called the library directly — so the command's own path
  had never been walked once.

---

## [20.0.0] — 2026-09-15 — "Zu zweit"

The project becomes a suite. Two tools under one roof, each with its own name,
its own command and its own window, and a launcher that offers both.

Renamed now rather than later on purpose: the website and the mirror exist, but
nothing has been posted anywhere yet, so the cost of a new name is close to
zero today and considerable in two months.

### Changed

- **The project is `LR-CompanionSuite`.** The Python package is `lrcompanion`,
  the distribution `lr-companion-suite`, the repository and the website follow.
  The old GitLab repository is left standing untouched, at its owner's request.
- **`LR-FolderCraft` is now one tool inside it**, unchanged in behaviour and
  still `lrfc`. The index it grew in r19 becomes **`LR-MetaSearch`**, with its
  own command `lrms` and its own window. `lrfc index` still works and points at
  `lrms`.
- **The configuration directory moves** from `LR-FolderCraft` to
  `LR-CompanionSuite`, carrying the profiles, the remembered window and the
  library index with it. Somebody's index of 183,407 photographs is not
  something to lose to a rename.
- The log directory and the installation directory follow the same name.

### Added

- **`lrcs`, a launcher** with one tile per tool: its mark, what it is for, the
  command for people who prefer typing, and a button. Adding a tool means
  adding an entry to one list.
- **The LR-MetaSearch window**, in four tabs: search, libraries, duplicates,
  export. Built on what the folder tool's window had to learn — one tab per
  step, the log outside the tabs, buttons in the order the work is done.
- **A mark per tool and one for the suite**, in the same single-colour,
  stroke-drawn family as the first: a lens over stacked libraries for
  LR-MetaSearch, four tiles for the suite. Both have a small cut for sixteen
  pixels, like the original.

### Fixed

- **`VERIFIED_CATALOG_VERSIONS` had been broken by the r19 release.** It names
  the Lightroom *catalog schema* the tool was verified against, which happened
  to read `18.0.0` — and the blanket replace that bumped the tool from 18.0.0
  to 19.0.0 took it along. The tool then warned about the very schema it had
  been tested on. Restored, and a test now refuses to let the two be equal by
  accident.

---

## [19.0.0] — 2026-09-15 — "Fundort"

An index across every known library, agreed as O-27 to O-29 and built on the
condition that the folder reorganisation stays exactly as it was. A guard test
enforces that: importing the command line, the planner, the executor or the
folder rules must not pull the index in at all.

### Added

- **`lrfc index scan`** reads every catalog it can find into an index of its
  own: catalog, folder, file name, the keywords assigned in the catalog, and
  the EXIF data Lightroom harvested at import -- camera, lens, ISO, focal
  length, aperture, shutter, dimensions, rating, colour label, position. No
  image file is opened; aperture and shutter are converted out of APEX on the
  way in. A catalog Lightroom has open is reported and skipped.
- **Copies and backups of catalogs are recognised and counted once.** By the
  UUIDs of their photographs, compared for *overlap* rather than equality,
  drawn in insertion order. One of a group counts; the others are recorded, not
  deleted. Against the reference collection this found six, where an earlier
  design that compared for equality found three.
- **A drive is identified by something other than its name**: the VolumeUUID on
  macOS, the volume serial number on Windows, the filesystem UUID on Linux.
  Where none is available the index falls back to a fingerprint and says so.
- **`lrfc index find`** searches across every library, by keyword, camera,
  lens, catalog, file name, extension, date range, rating or position -- and
  answers with the drive in a cupboard, marking which hits are out of reach.
- **`lrfc index duplicates`** reports the same photograph held more than once,
  and separately the bursts and brackets. Visual similarity is deliberately
  absent, and the documentation says why.
- **`lrfc index export`** turns a search into catalogs Lightroom can merge. It
  copies each source catalog and removes from the copy what was not selected,
  so everything that survives was written by Lightroom itself. The original is
  only read. Merging is Lightroom's own *Import from Another Catalog*.
- The synthetic catalog the tests build now has keywords, pixel dimensions and
  the harvested EXIF columns, so the index can be tested without a real library.

### Fixed

- Every doc carried a build date a week old: the guard checked the revision and
  not the date beside it.

### Known limits

- The index is reachable from the command line only; the window and the
  terminal interface are still to come (O-31).
- The Windows drive identifier is implemented but has not been tried on
  Windows.

---

## [18.0.0] — 2026-08-30 — "Übersicht"

Reported by the user: the settings were too many to fit in one window.

### Changed

- **The window is in tabs**, one per step of the work: Library, Structure,
  Options, Folders & rules, Result. Everything used to be stacked in a single
  scrolling column, which meant the structure, the options and the rules sat
  below the visible edge on a normal screen, behind a scrollbar nobody had
  reason to suspect. The mark, the profile row, the log and the buttons stay
  visible on every tab.
- **The log stays outside the tabs.** It is where an error appears, and an
  error behind a tab is an error nobody sees.
- **After a plan the window moves to the Result tab**, because that is where
  what is still to be decided is written down — but only when the plan was
  asked for. Changing a rule or a folder decision re-plans too, and jumping
  away each time would pull the operator out of the table they are working in.
- **The buttons run in the order the work is done**: Plan and Apply, then a
  rule, then Undo and History. Undo used to sit next to Apply as though it were
  the next step. History is a button now, not only a menu entry.
- Which tab was last open is remembered. The stored layout is version 2: the
  old four-section splitter no longer describes anything.

### Added

- **Profiles can be made and deleted.** The box lists the profiles that exist,
  **New…** asks for a name and makes one out of the options currently set, and
  **Delete** removes one after asking. Load, Save and Delete need a profile to
  be chosen and are greyed out otherwise.
- The terminal interface lists the profiles that exist and can delete one, so
  the two front ends still offer the same things.

### Fixed

- The window's own title for the fourth tab lost its ampersand: Qt reads a
  single `&` in a tab label as an accelerator marker.

---

## [17.0.3] — 2026-08-24

Reported by the user: the undo record of a successful run could not be found.

### Fixed

- **Undo and History were a dead end without a catalog on screen.** The run
  records live beside the catalog, so with the field empty there is nowhere to
  look — but the window reported "no runs recorded for this catalog", which
  says the opposite: that the catalog has never been touched. It now names the
  real reason and points at the field to fill in.
- **The fallback file chooser opened in the backup folder**, which has held no
  journal since the records moved beside the catalog. It starts in the
  catalog's `LR-FolderCraft` folder instead.

---

## [17.0.2] — 2026-08-24

Both reported by the user, from one reopening of the window.

### Fixed

- **A run repaired hours earlier was reported as interrupted again**, blocking
  every plan. `resume` put the files back but recorded nothing, so next time
  the run was judged from the paths alone — and a later run into the same
  target had recreated them. A repair is now written into the run's record and
  the run is never reported again.

- **And the far worse case that hid behind it.** The files sitting at those
  paths belonged to the *later* run. Reverting would have moved a standing
  run's files out from under its catalog. An interruption is now actionable
  only while nothing has happened since: once any run has moved files after it,
  it is marked overtaken and offers nothing to move, however it is reached.

- **The window came back 640×480 with two panes collapsed.** The interruption
  dialog was raised from the constructor, before the window had been laid out,
  so `width()` and the splitter sizes returned Qt's defaults and zeros — and
  those were what got saved on close. Geometry is now stored only once the
  window has actually been shown, and the dialog waits for that too.

---

## [17.0.1] — 2026-08-24

### Fixed

- **The list of recorded runs showed placeholders instead of a path.** The
  structure column printed `{yyyy}/{yyyy}-{mm}/{yyyy}-{mm}-{dd}`, which tells a
  reader nothing about what a run produced and made every row look alike. It
  now shows the path that structure yields, rendered on the way out so records
  written earlier show it too; the template itself stays on the tooltip and on
  its own line in `lrfc history`. Reported by the user.

  The example uses a fixed sample date, so the column is headed "Result looks
  like" and the one-line form says "like", to keep 2019 from reading as a fact
  about the run. A template whose tokens this revision no longer knows renders
  to nothing, and falls back to the raw text rather than leaving the cell
  blank.

- **The clock in that list was cut off**, printing `06:1`: the wider separator
  was put in before the text was cut to length, which pushed the minutes past
  the limit.

---

## [17.0.0] — 2026-08-23 — "Beisammen"

### Changed

- **The collection folder for files not in the catalog now sits in the target
  tree.** It used to stay behind in the source tree, so a run into a new folder
  left its results in two places and it was not clear afterwards which one held
  the outcome — the very confusion the sweep exists to remove. Reported by the
  user.

  Sorting in place is unaffected: the two roots are the same directory.

### Fixed

- **A collection folder on another drive would have failed.** Moving an orphan
  was hard-coded as a rename, which raises `EXDEV` across a device boundary —
  harmless while the folder stayed beside the source, fatal the moment it
  follows the target. Orphans now carry the scope's cross-volume flag and are
  copied and verified like any other file that crosses.

- **The free-space check ignored them.** With the collection in the target tree
  those bytes land on the target volume too, and are now counted.

---

## [16.1.0] — 2026-08-23

### Changed

- **The history now records every revision.** It had drifted to covering
  eighteen of thirty-nine, its prose stopping at r6.1.0 while the changelog
  went on: releasing touches the changelog, and nothing touched the history.
  Reconstructed from the commits, the changelog and the session record — a
  one-line entry per revision in both languages, plus the narrative for r7 to
  r16 and a table of all sixteen runs against real libraries.

- **A test now keeps it current**: the history must name every revision the
  changelog records as released, and the changelog must name every tag. That is
  the actual fix; the reconstruction alone would drift again.

---

## [16.0.1] — 2026-08-23

### Fixed

- **An interrupted reversal was diagnosed from the filesystem, and got it
  wrong.** A run whose reversal had completed hours earlier was reported as
  half done, because a later run into the same target tree had recreated the
  very paths the earlier one left behind. Files at their old places look
  identical whether a reversal was cut short or another run put them there, so
  the filesystem must not be asked.

  A reversal now records that it started, before a single file is touched, and
  an interrupted one is the record saying started-but-not-finished. A run
  marked undone is never reported again whatever the paths look like.

  It mattered because the false positive raised a *blocking* pre-flight error
  against a library that was perfectly sound. A check that refuses good work is
  worse than no check.

---

## [16.0.0] — 2026-08-23 — "Wiederaufnahme"

### Added

- **A run cut short can be finished.** `lrfc resume JOURNAL` reads the journal,
  compares it with what is on disk now, states what it found, and completes the
  job. Prompted by an interruption I caused myself while driving the window
  from a script: 27,660 files back, 23,050 still at their new paths, and
  nothing in the tool to say so.

  The direction is decided by where it stopped, not guessed:

  | Where it stopped | What happens |
  | --- | --- |
  | Before the catalog was committed | the files go back — SQLite discarded the staged transaction, so the catalog still describes the old layout |
  | After the commit | nothing moves — catalog and files already agree |
  | During a reversal | continue with `lrfc undo`, which is safe to repeat |

  The list of files to move back is **empty unless reverting is right**, so a
  caller cannot revert a committed run by reading the obvious-looking field.
  That distinction is tested, because it is the one that would do damage.

- **A new run is refused while one is unfinished** — a new pre-flight check.
  Planning on top of a half-moved library produces a plan for a library that
  does not exist. `lrfc history` marks the run and prints the command to settle
  it, the window offers to do it when the catalog is loaded, and the text
  interface has it on `Ctrl+E`.

---

## [15.0.2] — 2026-08-23

### Fixed

- **A superseded plan could become the one that Apply ran.** Changing a setting
  re-plans, and on a large catalog two plans overlap; the slower, earlier one
  landed last and replaced the newer. What Apply would then have executed was
  not what the window showed. Each request now carries a ticket and only the
  newest result is accepted.

  Found while driving a full cycle through the window: the run used a profile's
  settings rather than the rules set afterwards, and the run record proved it.

- **The first attempt at that fix introduced a worse bug**, which is worth
  recording. Passing the ticket through a lambda around the slot removed the
  QObject receiver from the connection, so Qt made it *direct* rather than
  queued and ran the handler on the worker thread — where building the folder
  table's combo boxes is illegal. Qt warns on stderr and then hands back
  widgets whose signals never fire, so the folder decisions silently stopped
  working. The ticket now travels in the signal and the bound method is
  connected, with a test that asserts results arrive on the main thread.

  The test for it had to use a real subclass: assigning a plain function to the
  instance recreates exactly the bug being tested for.

---

## [15.0.1] — 2026-08-23

### Fixed

- **`refile` repeated a label the structure had already placed.** A structure
  containing `{folder_label}` renders the text into the deepest level, and
  `refile` then appended it a second time: `2026-06-18 Voelki Voelki`. Two
  mechanisms doing the same job, with nothing to say so. `refile` now leaves
  the level alone when it already carries the folder's text, compared after the
  same ASCII folding so the check holds with that option on.

  Found by driving a full cycle through the command line with a structure that
  used both, which is a mistake a reader of the documentation could easily make.

---

## [15.0.0] — 2026-08-23 — "Gleichstand"

The text interface is a peer again. It had fallen behind by seven settings and
six whole capabilities — not through neglect, but one revision at a time, each
feature landing in the window and nowhere else.

### Added

- **`tests/test_parity.py`, written first and failing on purpose.** It reads
  the source of both front ends, collects the settings each one assigns, and
  fails when they differ. Separately it requires that any interface which
  *writes* offers the preconditions, the history and the undo. Twelve failures
  on its first run; the rest of this release is making them pass.

- **The safety net in the text interface.** The preconditions are shown before
  anything is written and must be acknowledged with a tick rather than a click,
  with a blocking finding refusing the acknowledgement in the rule and not
  merely by disabling a box. `Ctrl+Z` lists the runs recorded beside the
  catalog and reverses one. `Esc` closes a dialog by declining it.

  Until now this interface could move fifty thousand files with less protection
  than either of the others.

- **The seven missing settings**: cumulative dates, orphan collection and its
  folder name, the extension filters, the root folder to work on, and the rule
  list — typed as one comma separated line, in order, first match wins.

- **Profiles and the findings list**, so the text interface reports what the
  plan could not decide alone, each with the option that governs it, exactly as
  the window does.

---

## [14.0.1] — 2026-08-23

### Fixed

- **The romanisation added in r14.0.0 did nothing on macOS.** A catalog there
  hands back filenames **decomposed**: `Völki` arrives as `o` followed by a
  combining diaeresis, not as the single character `ö`. A per-character map
  never matches that, so the transliteration silently did not fire and the fold
  dropped the mark exactly as before — `Volki` again. Composing the text first
  fixes it.

  It passed every test because the tests were written with composed literals,
  which is what a Python source file contains. Only a real library on a real
  filesystem produced the other form.

- **The same blindness affected folder rules.** A pattern typed into the window
  arrives composed, a folder name out of the catalog arrives decomposed, and
  `Völki` therefore never matched `Völki`. Both sides are now composed before
  they are compared, so a rule naming a folder with an umlaut works.

---

## [14.0.0] — 2026-08-23 — "Umschrift"

### Added

- **The ASCII option now romanises instead of discarding.** `Völki` became
  `Volki` and `Tabaksmühle` became `Tabaksmuhle` — words that read as different
  words — and `Straße` became `Strae`, the sharp s vanishing outright, which is
  not a romanisation of anything. Letters an accent cannot carry are now
  spelled out: ä ö ü ß æ ø œ å þ ð đ ł ı and their capitals.

  Case follows the neighbouring letter, so `MÜNCHEN` gives `MUENCHEN` while
  `München` gives `Muenchen`. Where dropping the mark *is* the romanisation —
  `Café`, `Señor` — nothing changed. Slugs use the same folding, so
  `{camera_slug}` and friends agree with folder names.

  Noticed in the user's own run: three folders named after a place had come out
  as `Volki`. The existing test asserted the old output, so it had been
  encoding the defect rather than catching it.

---

## [13.0.4] — 2026-08-23

### Fixed

- **A run's record did not say which rules had shaped it.** `settings.json`
  reused the exclusion list that keeps a *profile* portable, which drops the
  rule list, the per-folder decisions and the escape hatches. Right for a
  profile, wrong for a record whose whole job is to answer "what did I actually
  do to this library" — a folder sat somewhere only a rule could explain, and
  no artefact said why.

  A run record now holds everything the run was told to do, `dry_run` aside.
  The move log additionally lists per-folder decisions, which had been recorded
  nowhere at all.

  Found by reading the record of a real run and being unable to explain the
  result from it.

---

## [13.0.3] — 2026-08-23

### Fixed

- **A deliberate refusal was reported as a crash.** `ExecutionError` was not in
  the command line's list of expected failures, so refusing to undo a run twice
  printed a traceback and called it "Unexpected error" — which is precisely
  what it is not. Seen while reversing the master-catalog run.

---

## [13.0.2] — 2026-08-23

Found by driving the text interface headlessly for the first time. It had never
been exercised beyond its own unit tests.

### Fixed

- **Three of the four shortcuts the footer advertises did nothing.** Textual
  reserves `ctrl+p` for its command palette and binds it with priority, so an
  ordinary binding of the same key never fires; `ctrl+r` and `f1` were
  swallowed the same way. Only `ctrl+l` worked. The command palette is now
  switched off — this application does not use it — and the bindings are
  declared with priority, so they also work while the cursor sits in a text
  field, which is where an operator's hands actually are.

  A footer promising four shortcuts and delivering one is worse than promising
  none, so there is now a test asserting every advertised key fires.

- **Escape did not close the confirmation dialog.** A modal that traps the
  operator until they find the right button is bad anywhere; in front of the
  one dialog that starts fifty thousand file moves it is worse than that.

---

## [13.0.1] — 2026-08-23

### Fixed

- **`leave` did not leave anything alone when sorting into a new tree.** It was
  expressed as "the same path, below the target root", which is identical to
  what `relocate` does as soon as the target root differs — so a folder the
  operator had explicitly excluded was carried into the new tree anyway. It now
  means what it says: those photos do not move, whatever the run does around
  them.

  Found by planning a real run before applying it and asking why 51,049 files
  were queued when 340 of them sat in a folder ruled `leave`.

---

## [13.0.0] — 2026-08-23 — "Laufakte"

The user runs this over several libraries on several external drives, and asked
for the rollback records to stop being a hazard. Their own third suggestion was
the right one and this follows it.

### Added

- **One folder per run, beside the catalog it changed**:
  `<catalog folder>/LR-FolderCraft/<timestamp>/` holding `run.json` (what was
  done, how much, whether it has been undone), `settings.json` (every option
  used, in the shape of a profile), `journal.jsonl` and `moves.log`.

  Journals from several libraries used to sit together in one configuration
  directory under names differing only by a timestamp. Reversing the wrong one
  puts a library into a state it was never in, and nothing on screen said which
  was which.

  The **catalog backup deliberately stays out**: a 700 MB copy beside the
  original, on the same drive, survives a mistake but not the drive. It still
  goes to the configuration directory and `run.json` records where.

  A read-only or full volume costs the records, never the run: they fall back
  to the configuration directory and the result says so.

- **`lrfc history CATALOG`** lists what has been done to that catalog, newest
  first, with the command to reverse each run that still stands. In the window
  it is **Actions → Run history…**, and *Undo* now opens that list instead of a
  file chooser, so the run being reversed is always one of this catalog's.

- **A run can only be undone once.** Doing it twice would move whatever now
  sits at those paths, so a run recorded as undone is refused; `--force`
  overrides it and almost never should.

  The journal is **kept rather than deleted**, which is where this departs from
  what was asked. After a partly failed undo the journal is the only account of
  what actually moved, and discarding it exactly when it is needed would be the
  wrong kind of tidiness. Marking the run is what stops it being offered again,
  and it does so without destroying evidence.

### Fixed

- Two runs starting in the same second shared a record folder and the second
  overwrote the first, silently. Unlikely for a large library, trivially
  reachable for a small one.

---

## [12.0.0] — 2026-08-23 — "Arbeitsweise"

For using one way of working across several libraries, which is what the user
asked for.

### Added

- **A switch for the folder decision most libraries need.** Above the rule
  list: *"Take existing day folders into the new structure, keeping their
  text"*. Every dated folder gets `refile` at once, so a library with dozens of
  named sessions needs no rule at all. It drives the *dated folder* box in the
  options rather than duplicating it, so the two can never disagree, and rules
  still win where they are set.

- **Profiles in the graphical interface**: a name field with *Load* and *Save*
  at the top of the window.

### Changed

- **A profile now carries the way of working and nothing of one library.** It
  used to store the catalog, the target folder, the rule list and the
  per-folder decisions, which made it useless for the job profiles exist for.
  Left out now: catalog, target root, root and anchor folder, folder ids, the
  rule list, and the per-folder decisions — the last being catalog row ids that
  would hit unrelated folders in the next library.

  Also left out: `ignore_lock`, `allow_unsupported_catalog` and
  `backup_catalog`. Escape hatches for one awkward run; carrying "ignore the
  lock" or "skip the backup" unnoticed into a different library months later is
  a trap, not a convenience. Loading a profile always leaves the safety net on.

- **The window no longer remembers the rule list**, at the user's request.
  Rules name folders that exist in one particular library, so carrying them
  silently into the next one puts decisions in front of the operator that were
  never made about the folders now on screen. A way of working that *should*
  travel belongs in a profile, which is saved and loaded deliberately.

---

## [11.0.0] — 2026-08-23 — "Vollstaendig"

Two requests from the user, and the documentation checked by machine rather
than by eye.

### Added

- **Cumulative date levels** (`--cumulative-dates`, and a checkbox in the
  window). `{yyyy}/{mm}/{dd}` builds `2019/2019-01/2019-01-03` instead of
  `2019/01/03`, so every folder name is complete on its own — a folder named
  `01` says nothing once it turns up in a search result or a file dialog.

  Only date levels take part: `{camera_slug}/{yyyy}/{mm}` becomes
  `{camera_slug}/{yyyy}/{yyyy}-{mm}`, because a camera is not a date. The
  authored structure is kept exactly as typed and the rewrite happens through
  `Settings.effective_structure`, so switching the option off returns what was
  written rather than an approximation of it. The live preview in the window
  shows the cumulative form as soon as the box is ticked.

  Two presets have it built in: `year/year-month/full-day` and `year/full-day`.

- **`refile`, a seventh folder action.** A dated folder carrying a session name
  is filed into the target structure with its text appended to the deepest date
  level:

      mobileRAW/2026-06-28 Makro Blume im Garten/
        -> 2026/2026-06/2026-06-28 Makro Blume im Garten/
      mobileRAW/(loose photos of 28 June)
        -> 2026/2026-06/2026-06-28/

  The two sit **side by side**, which is the point: merging them would discard
  the only thing distinguishing the session. `--mismatch-action leave` governs
  it as it does `resort`, so a shoot running past midnight stays whole.

- **`tests/test_docs.py`** checks that every folder action, every token, every
  preset and every long command-line flag appears in **both** language trees,
  that the trees hold the same numbered documents, and that every document
  carries the current revision. It found three flags documented nowhere on its
  first run: `--structure` (only ever written as `-s`), `--yes` and
  `--catalog-backup`.

---

## [10.1.0] — 2026-08-23

### Fixed

- **The mark was invisible in the graphical interface.** r10.0.0 set it as the
  window icon, and macOS shows no icon in a window title bar at all — so on the
  platform this tool is developed on, the mark that had just been chosen could
  not be seen anywhere. Reported by the user, who asked whether it was shown.

  It is now drawn **inside** the window, in a masthead above the catalog field:
  the mark, the name, and the one sentence saying what the tool does. Tinted
  from the palette's text colour and re-tinted when the system switches between
  light and dark, so a single-colour mark stays a single-colour mark.

- The icon is now set on the **application** as well as the window, which is
  what the macOS Dock and the Windows task bar actually read.

---

## [10.0.0] — 2026-08-23 — "Signet"

### Added

- **The project has a mark** (O-26 concluded). The user chose proposal 6c:
  scattered frames becoming an ordered set of folders, with the LR monogram set
  below as its own line.

  It ships as **two cuts**, both single-colour SVG taking `currentColor` so
  they adopt the surrounding text colour rather than needing a light and a dark
  copy: `logo.svg` for 32 px and above, and `logo-small.svg` for 24 px and
  below. The small cut exists because the full mark has four elements and none
  of them survive sixteen pixels — that is not a compromise, it is how every
  mark that works as a favicon is made.

  The letters are **drawn as strokes, not set as type**: a logo that depends on
  a font installed on the viewer's machine is not a logo, and stroked forms
  match the weight of the folders and the arrow besides.

- **The window carries it**, as an icon holding every size from 16 to 256 px so
  the system picks the cut drawn for the size it asks for, and in the About box
  beside the text. Both READMEs open with it, light and dark via `<picture>`.

- `scripts/make_brand.py` renders all seven sizes in both inks from the two
  sources. PNGs are never edited: change the SVG and run the script.

### Fixed

- **`logo-small.svg` rendered as an empty image** and nothing said so. A double
  hyphen inside an XML comment is illegal; the renderer reports no error and
  simply draws nothing. Caught by looking at a magnified 16 px probe rather
  than by trusting that a written file is a working file.
  `tests/test_brand.py` now parses both sources, checks they are single-colour,
  and asserts every exported PNG is the right size and not blank.

- The About box built its text and displayed it in one call, so a test could
  only reach it by driving a modal dialog. Text and display are separate now.

---

## [9.0.0] — 2026-08-23 — "Aufgeraeumt"

The last of the deferred backlog, and one new feature.

### Added

- **Files the catalog does not know can be collected** (`--collect-orphans`).
  A library worked in for years accumulates them: an export nobody imported, a
  Photoshop round trip, a stale `.xmp` whose raw file was deleted. They are
  invisible to Lightroom and they are why a reorganised tree still has odds and
  ends lying about. Each source root gets a folder — `_not-in-catalog` by
  default — and each such file is moved into it keeping the path it came from,
  so nothing collides and the origin stays visible. Nothing is deleted, the
  moves are journalled, and undo puts them back. Off by default, and reported
  in the findings list when on. Requested by the user.

  Never swept: anything the catalog references from any root, sidecars of
  catalogued photos, Lightroom's own files (`*.lrdata`, `*.lrcat-data`, the
  catalog and its side files), `.DS_Store` and AppleDouble companions, the
  collection folder itself, and a target tree the run is sorting into.

- **The preconditions are stated and must be acknowledged** (O-23). Before
  Apply starts, the window reports what it actually found — the schema version
  it read, whether every root folder resolves and with how many files, when the
  last backup was made — and requires a tick box, not a click. A finding that
  blocks cannot be acknowledged at all, and the guard is in the rule rather
  than in whether the box is clickable, because a disabled checkbox can still
  be ticked from code. Asked once per catalog per session.
  `safety.preconditions()` answers the same questions without a plan, so any
  front end can put them up front.

- **The window says what the tool is** (O-25): a purpose line above the catalog
  field, visible without opening anything, and **Actions → About** with what it
  does, the promise that only the folder rows and each file's folder column are
  ever written, the revision, the build date and the licence.

- **Six logo proposals** (O-26) in `docs/images/logos/`, single-colour SVG that
  takes the surrounding text colour, with a comparison page showing each at
  96 px, at 40 px on a light and a dark ground, and at 16 px inside a browser
  tab — the size at which most marks fail and the one a window icon is almost
  always seen at. Awaiting a choice.

### Fixed

- **A rule pattern found `_extern` only at the top of a tree** — see r8.0.0;
  the sweep's first nested test found it again from the other side.

- **The sweep would have collected the sidecars of already-sorted photos.** A
  photo that is already in the right place makes no move, so recognising
  sidecars from the moves would have left them unaccounted for on a second run.
  They are now recognised from the catalogued photo they sit beside.

- **The sweep called itself off when sorting in place.** The target root is
  then the source root, and protecting the target tree from being swept ended
  the walk before it began.

---

## [8.0.1] — 2026-08-23

### Fixed

- **The menu entries were invisible on macOS.** Qt documents that adding an
  action directly to a `QMenuBar` is not supported there, because the bar is
  the system-wide one — and that is exactly what both entries did. The language
  switch nobody had found and the undo shipped in r8.0.0 were therefore
  unreachable on the platform the tool is developed on. Reported by the user,
  who looked for the undo after a real 51,049-file run and could not find it.

  Both now live in an **Actions** menu, and undo is additionally a button
  beside *Apply*: a rollback reachable only through a menu is one nobody finds
  when they need it. Both are disabled while a run is in progress. A test
  asserts that every top-level entry on the bar opens a menu.

- The documentation said the language could be switched "from the menu bar",
  which was advice that could not be followed. It now names the Actions menu.

---

## [8.0.0] — 2026-08-23 — "Rueckfahrkarte"

### Added

- **`relocate`, a sixth folder action**: carry a folder to the new location
  unchanged — same name, same contents, same sub-structure, no sorting applied.
  For material that should come along without being touched: a curated
  `_fineart` folder, an `_extern` drop box, a job folder with an order of its
  own. It keeps the folder's path relative to the source root, renders no
  structure, and ignores the run's anchor, because burying the folder one level
  deeper is not what "move this there" means. Sorting in place leaves such a
  folder where it is, reported as already in place. Requested by the user.

- **Undo is now in the graphical interface.** `lrfc undo` had existed since
  r1.0.0 and was reachable only from the command line — a rollback the operator
  cannot reach from the window they actually use is one they will not have when
  they need it. **Undo a run…** in the menu bar asks for the run's journal (the
  one just made is offered first), states plainly what will happen, and then
  puts every moved file back, removes the folders the run created if empty, and
  restores the catalog from that run's backup. Requested by the user.

### Fixed

- **A rule pattern only matched folders directly below the root.** `_extern`
  found `_extern` but not `raw2019/_extern`, which is not how anyone reads that
  rule. A pattern is now tested against the folder's path, its name and every
  partial path ending at it, and still covers the whole subtree below — so one
  rule reaches `_extern`, `raw2019/_extern` and `raw2019/_extern/2020/Fest`
  alike. Writing a slash still pins it to a path: `_in_Arbeit/2021` does not
  match some other `2021`.

  Found by writing the first `relocate` test against a nested folder; the
  master catalog happens to keep `_extern` at the top, so no run had exposed it.

---

## [7.1.0] — 2026-08-23

### Fixed

- **The log section had no size of its own.** `_balance_splitter` set three
  sizes for what became four sections when the findings table was added in
  r6.0.0; Qt calls a short list undefined. There is now one share per section
  and an assertion that says so, so adding a fifth cannot repeat it.

- **The dividers between the sections were nearly invisible.** Qt draws a
  splitter handle as a few faint dots, so a section that would not show
  everything looked broken rather than merely small — the user found the
  sections "hard to find". The handles are now wider with a rule through them,
  highlight under the pointer, carry a resize cursor and a tooltip saying what
  dragging does.

### Changed

- **Both usage documents explain the dividers**, with a diagram of where they
  sit, what dragging one fully shut does, and the fact that the settings
  section scrolls within itself — plus the sentence that matters when something
  looks wrong: the section is too small, not empty. The FAQ gained the two
  questions in the words someone would actually search for. Requested by the
  user.

- The window-layout tables in both languages now list the findings section and
  the rule list, which had been added without being described.

---

## [7.0.0] — 2026-08-23 — "Gedaechtnis"

### Added

- **The window remembers what you set.** Language, catalog, target folder and
  its mode, structure, extension filters, folder actions, the rule list, window
  size and splitter positions, in `gui-state.json` in the configuration
  directory. The language is written the moment it is toggled; the rest on
  close. A missing, unreadable or outdated file simply means the defaults, and
  a remembered value a later revision no longer offers leaves the default
  standing rather than emptying the control.

  Two things are deliberately never restored. **Per-folder decisions** are
  catalog folder ids, so restoring them against a different catalog would apply
  an answer given about one folder to whatever unrelated folder shares that
  number. **The backup switch** always starts on: turning the safety net off
  should be decided for the run at hand.

- `--lang` is now genuinely optional for `lrfc gui`: given, it wins for the
  session; omitted, the remembered language is used.

### Fixed

- **The target folder could not be named.** The field and its Browse button were
  disabled until the "into a new folder" radio button above them was selected,
  which reads as "this cannot be done" rather than "select that first" and left
  no hint which control to press. Both are now always usable, and naming a
  folder — by typing or by choosing one — selects that mode, because typing a
  target path while sorting in place cannot mean anything else. Reported by the
  user, who could not find a way to give a base folder.

---

## [6.1.0] — 2026-08-23

### Changed

- **The documents are numbered by weight**, at the user's request: the lower the
  number, the sooner a reader is likely to need it. Both languages carry the
  same numbers, so `04-usage.md` and `04-bedienung.md` are the same document.
  Renamed with `git mv`, so each file's history follows it. All 174 internal
  links were rewritten and verified.

- **The history document now states its own provenance.** It was written
  retroactively, and says so in a table separating what is machine-recorded
  (dates, order, revision contents, test output) from what is a narrative
  written afterwards (reasoning, alternatives, lessons) — with the `git`
  commands to trace an individual change exactly.

### Fixed

- Two upper-case German headings still using ASCII substitutes for umlauts,
  missed by the r6.0.0 pass because it matched lower case.

- Photos with no usable capture date were filed into the unsorted folder without
  a word about it. Routing a dateless photo somewhere is a decision the tool
  made for the operator, so it now appears in the findings list with the option
  that governs it, like every other one. Two such photos exist in the master
  catalog.

---

## [6.0.0] — 2026-08-23 — "Klartext"

Saying what the plan could not decide on its own.

### Added

- **A findings report** (`exceptions_report.py`). A plan is not just a count of
  files to move; it also holds the cases the tool decided for you. Reporting
  them as a single "skipped: 43" is the same as not reporting them. Each cause
  now gets its own entry naming the number of files, examples, and — the point —
  **the option that governs it**, so the answer is one setting away rather than
  a search through the documentation.

  Levels: BLOCKS (a file the catalog names but the disk does not have, a failed
  pre-flight check), Warning, Exception (no usable date, a name collision, the
  extension filter, a stray date inside a dated folder), Note (renames, folders
  no rule spoke about).

- **The graphical interface shows them in a table** between the settings and
  the folder table: level colour-coded, the governing option and its current
  value in their own columns, and the affected files listed when a row is
  selected. The counts line above it is now only counts — warnings used to be
  crammed onto it. The command line plan report gained the same list.

- **A project history** in both languages,
  [docs/en/12-history.md](docs/en/12-history.md) /
  [docs/de/12-historie.md](docs/de/12-historie.md), reconstructed retroactively. The
  changelog says what changed; this says why, and what happened in between —
  the decisions and their reasoning, the tests against real libraries, and the
  four occasions on which the tool was wrong in a way that mattered. None of it
  is recoverable from the code.

- **`scripts/make_screenshots.py`.** The images in the READMEs had gone stale
  within one revision because there was no way to remake them. The script
  builds a demonstration catalog, drives both interfaces against it and writes
  all four files.

### Fixed

- **Global command line flags were ignored before the subcommand.** Every
  sub-parser redeclares `--lang`, `--debug`, `--verbose`, `--quiet`,
  `--log-file` and `--log-dir`, and a sub-parser's default overwrites what the
  top level already parsed. `lrfc --lang de plan X` therefore ran in English and
  `lrfc --debug plan X` ran without debug logging — since r1.0.0. Found by
  reading the German output of the new findings report and noticing it was
  English. There is now a test per flag and position.

- **German messages used ASCII substitutes for umlauts** — "ueber Mitternacht",
  "zusammenfuehren", "Uebersprungen" — while the graphical interface's own text
  used real ones, so the two disagreed on screen. All of it now uses proper
  umlauts.

---

## [5.0.0] — 2026-08-23 — "Regelwerk"

Expressing what a grown library actually needs. Prompted by a master catalog
whose 39 folders held four distinct intentions and could not be described with
the vocabulary the tool had.

### Added

- **`resort`, a fifth folder action.** Rebuilds a folder *where it stands*,
  below its own parent: `raw2026/2026-06-28 Makro Blume im Garten` becomes
  `raw2026/2026-06-28/Makro Blume im Garten`. Neither `consolidate` (which
  drags the photos out of `raw2026`) nor `sort-inside` (which nests the
  structure below the folder itself) could express this.

- **The `{folder_label}` token** — the descriptive text after a folder name's
  date prefix, empty when there is none. Together with `resort` this is what
  splits a dated folder into a date level and a description level instead of
  losing the description.

- **Levels that render empty now collapse** instead of becoming a folder called
  `unnamed`, which is what makes `{folder_label}` usable as a level of its own:
  `{yyyy}-{mm}-{dd}/{folder_label}` gives a plain day folder for a photo whose
  folder carries no text.

- **An ordered rule list**, `PATTERN=ACTION`, first match wins, via `--rule`
  and the `folder_rules` setting. Patterns are path globs — covering everything
  below the folder they name — or the keywords `dated`, `dated+label`,
  `dated-only`, `plain` and `*`. Precedence: per-folder override, then rule,
  then the interactive question, then the kind default. A rule silences the
  question it already answers, and each folder records which rule decided it.

  The master catalog's 39 folders are now five lines rather than 39 dropdowns.

- **A rule table in the graphical interface**, above the folder table, with
  add, remove and reorder. The folder table gains a "Decided by" column naming
  the rule that settled each row, or marking the decision as the user's own.
  Changing a rule clears the manual decisions it might have made and replans.

- **A move log beside the library** (O-24). A plain text record named after the
  tool, the date and the catalog, written next to the `.lrcat` file: every
  source and target path, the rules used, the backup and journal locations, and
  a summary. The JSON-Lines journal remains what it was — a machine-readable
  record for undo; this is the one a person reads months later. Written in the
  run's `finally`, so a failed run is recorded too, and strictly non-fatal: an
  unwritable directory leaves a note on the result and nothing else.
  `--no-move-log` and `--move-log-dir` control it.

- **A preparation page** in both languages (O-21, O-22):
  [before-you-start.md](docs/en/03-before-you-start.md) /
  [vorbereitung.md](docs/de/03-vorbereitung.md) — reconnecting a library whose
  drive was renamed or restored, and converting the catalog to the installed
  Lightroom Classic first. Linked from both indexes.

### Fixed

- **`resort` tore sessions in two.** A shoot that runs past midnight leaves
  photos whose own date disagrees with the folder naming the session. Rebuilding
  such a folder filed each photo by its own date, which is precisely what
  `--mismatch-action leave` says must not happen. That setting now governs
  `resort` as well, so a stray photo follows its folder's date and the session
  stays whole.

  Found by simulating the new rules against the real master catalog before
  writing a line of it to disk: 1 of 23 sessions split, the twelve frames of
  `2026-06-27 Test 150mm Spiegelobjektiv` that were shot the evening before.
  The fault is invisible in the counts and does not occur in any synthetic
  catalog.

---

## [4.0.2] — 2026-08-23

### Fixed

- **A repeated `new-tree` run was not a no-op.** Whether a photo already sits
  where it belongs was decided by comparing paths *and* requiring in-place
  placement. Running the same `new-tree` migration twice therefore planned
  every file as a move onto itself, which then tripped the "never overwrite an
  existing file" guard and rolled the whole run back. The check is now purely
  about the paths, as it should always have been.

  Found by verifying a real run: after 9,452 files had been sorted into a new
  tree, planning the identical run again still offered to move all of them.

### Added

- **A guard that only four tables may ever be written.** The promise that
  develop settings, virtual copies, collections and keywords survive rests on
  the tool touching nothing but `AgLibraryFolder`, `AgLibraryFile`,
  `AgLibraryRootFolder` and `Adobe_variablesTable`. A test now hashes every
  table before and after a run and fails if anything else differs.

  Motivated by that same verification: six further tables had changed in the
  live catalog, and the only way to answer "was that us?" was to grep the
  source for SQL statements. It was not — the user had edited a photo in
  Lightroom to check that access worked. But that should be a property the
  suite enforces, not an argument made after the fact.

### Verified against

- The reference library reorganised through the graphical interface with
  `{camera_slug}/{yyyy}/{mm}/{dd}` and `new-tree` placement: 9,452 files into a
  second root folder in ten seconds, every file present at an unchanged size,
  `integrity_check` ok, `foreign_key_check` clean, 210 folder rows with no
  orphans and no bad prefixes, all 9,452 catalog paths resolving, the id
  counter still REAL, and the write-ahead log checkpointed away.

- **And then actually used.** Editing a photo in Lightroom afterwards shows the
  whole chain intact: the file is found at its new path, its develop history
  from 2022 is still there, a new step ("convert to black and white") is added
  on top, and the result is written back. A migrated library is not merely
  readable, it is fully workable.

## [4.0.1] — 2026-08-23

### Fixed

- **A catalog that has lost track of its photos is now named as such.** When
  the drive is mounted under a different name than the catalog records — which
  happens whenever a volume is renamed or a library is restored elsewhere — the
  pre-flight reported "No write permission for /Volumes", because the search
  for an existing parent directory had walked all the way up. That sends the
  operator looking for a permission problem that is not there.

  With in-place placement the target *is* the catalog's own root folder, so a
  missing one now says exactly that, names the path, and points at Lightroom's
  Find Missing Folder.

- **Every file missing is an error, not a warning.** A few strays in a large
  library are normal and must not block a run. All of them missing means the
  catalog is disconnected from its photos, and sorting it would be meaningless.
  The warning also states the total now ("3 of 9,452"), so the scale is visible
  at a glance.

  Found while preparing a test: a restored 2019 library recorded its root as
  `/Volumes/LR_Archiv/...` while the drive was mounted as `/Volumes/1TB-2`.

## [4.0.0] — 2026-08-23 — "Prüfstand"

The installer now verifies what it installed, repairs what is missing, updates
what has aged, and only advertises interfaces that actually work.

### Added

- **Verification.** Each optional interface is one importable module and one
  pip requirement, and the installer imports it after installing. Nothing is
  reported as ready that cannot be imported.

- **`--check` / `-Check`** verifies an existing installation and reinstalls
  whatever is missing, without touching what works. It also reports when a
  newer version of a component is available.

- **The installation remembers its components.** A `components` file in the
  install prefix records which interfaces were asked for, so a repair can tell
  "never asked for" from "installed and broken" — the two are indistinguishable
  by import alone.

- **Updating.** Re-running the installer upgrades anything already present that
  has gone out of date, instead of leaving an old version in place.

- **The environment is reused** rather than deleted and rebuilt, which makes
  adding the graphical interface later a matter of seconds. `--recreate` /
  `-Recreate` forces a clean build.

- **It asks about the graphical interface** when run in a terminal and nobody
  said either way. `--with-gui` / `--no-gui` (and `-WithGui` / `-NoGui`) skip
  the question for scripted installs; a non-interactive run never prompts.

### Fixed

- **The installer advertised `lrfc gui` even when it had not installed it.**
  Reported from use: a run without `--with-gui` finished with `lrfc gui` in its
  list of next steps, and the command then said PySide6 was missing. The final
  report now lists only the interfaces that were installed and verified, and
  prints the exact command to add anything that is not there.

- A component that fails to install is named explicitly, with the reason and
  the command to try by hand, rather than being passed over in a run that
  reports success.

## [3.0.2] — 2026-08-23

### Fixed

- **The window did not fit a small screen.** It opened at a fixed 1024x860,
  which is taller than the usable area of a 13-inch laptop once the menu bar
  and the dock are taken off, leaving the Plan and Apply buttons below the
  bottom edge with no way to reach them.

  The settings now live in a scroll area, and the action row with the progress
  bar sits outside it so it can never be the thing that scrolls away. The
  window opens at the smaller of a comfortable size and the space the screen
  actually offers, and its minimum is 720x420. Settings, folder table and log
  share one splitter, so the space can be given to whichever part is in use.

  Five regression tests: the window never opens larger than the screen, the
  minimum fits a small laptop, the action row stays inside the window at five
  heights down to 420, the settings scroll when they do not fit, and shrinking
  below the minimum is refused.

## [3.0.1] — 2026-08-23

### Fixed

- **The installer left an un-runnable command.** It wrote the launcher into
  `~/.local/bin` and then only *printed* a note that the directory is not on
  the PATH — which macOS never puts there by itself. Reported from a real
  installation: the script finished, said it had verified itself, and the
  terminal answered `lrfc: command not found`.

  The installer now appends the PATH line to the startup file the user's shell
  actually reads (`~/.zshrc`, `~/.bash_profile`/`~/.bashrc`,
  `~/.config/fish/config.fish`, else `~/.profile`), skips it when the directory
  is already listed, and takes exactly that line back out on `--uninstall`,
  leaving the rest of the file untouched. `--no-path` keeps the old
  print-only behaviour.

  On Windows the entry was already added; the uninstaller now removes it again,
  and the message says plainly that an open terminal keeps its old PATH.

- The installation guides and both FAQs explain the "command not found" case,
  including how to tell a PATH problem from a broken installation.

## [3.0.0] — 2026-08-22 — "Weitwinkel"

Two large additions: a graphical interface, and runs that span several root
folders.

### Added

- **A Qt graphical interface**, `lrfc gui`, as the optional `gui` extra.
  One window holds the catalog with a file chooser and a summary, the source
  root folder and extension filters, the target (in place, or a new folder
  picked with the system dialog — its *New Folder* button creates one, and a
  path that does not exist yet is created during the run), the structure with a
  live preview and a placeholder reference, every option, the folders that were
  found with a dropdown each for their decision, a progress bar with a counter,
  and a log. English and German, switchable at any time.

  Catalog reading, planning and execution run on worker threads, so the window
  stays responsive; closing it waits for the work rather than killing it.

- **A run can span several root folders.** Each becomes a `RootScope` with its
  own anchor, and all of them are handled in one transaction and one journal.
  With `new-tree` placement they share a single scope and everything is
  consolidated into the new tree. Verified across two physical volumes.
  Closes O-7.

- Pre-flight now checks every scope: each target must be writable or creatable,
  and free space is summed **per target volume**, so two scopes copying onto
  the same drive cannot both pass while together they do not fit.

- The plan lists every root folder with its anchor when there is more than one,
  in the text report and under `scopes` in the JSON export.

- Installers grew `--with-gui` (macOS/Linux) and `-WithGui` (Windows), and CI
  gained a headless Qt job.

### Fixed

- **The graphical interface used the first entry of each dropdown as its
  default** instead of the documented one, so `subfolder_action` silently
  started at `sort-inside` rather than `consolidate`. Every option default is
  now read from a fresh `Settings()`, and a test compares the two.

- **Closing the window while a worker was running aborted the process.**
  Destroying a running `QThread` does that. Threads are now awaited on close
  and dropped from the list when they finish.

### Changed

- `Plan.root_folder`, `.anchor_segments` and `.target_root_path` are now
  convenience properties for the first scope; `Plan.scopes` is the real model
  and `PlannedMove.scope` says which one a move belongs to.

## [2.0.1] — 2026-08-22

### Fixed

- **A target root that does not exist yet is now created.** Naming a new
  location is the whole point of `--placement new-tree`, but the run aborted
  with `FileNotFoundError` because only the folders *below* the root were
  created. Every missing level is now made, and journalled individually, so a
  rollback or `lrfc undo` takes the whole tree back down again.

- The `target-writable` pre-flight check said "target location is writable" for
  a path that did not exist, because it walked up to the nearest existing
  parent. It now says plainly that the target will be created, and where.

## [2.0.0] — 2026-08-22 — "Wegweiser"

A grown library is not one flat folder. It has topic folders and folders that
already carry a date, and what should happen to them is a judgement call. This
release makes the tool **recognise** those folders and lets the operator decide
— per folder if they want to.

### Added

- **Folder classification.** Every source folder is examined. A name that
  *begins* with a date is a dated folder: `2019-04-15 Ostern in Tirol`,
  `2019_06_01 Hochzeit`, `20190415_Hochzeit`, `2019.03.10`, `2019-04`, `2019`.
  Anything else is a topic folder. A date in the middle of a name is ignored —
  guessing there would invent intent.

- **A dated folder only counts when it is fine enough.** A folder called `2019`
  is no answer to a request for day folders, so it is treated as a topic folder
  and its photos are sorted properly. A day folder does satisfy a request for
  year folders. With a structure that has no date tokens at all, folder dates
  are irrelevant and ignored.

- **Three decisions, each with a default, a global switch and a per-folder
  override:**

  | setting | flag | choices | default |
  | --- | --- | --- | --- |
  | `subfolder_action` | `--subfolder-action` | `consolidate`, `sort-inside`, `leave` | `consolidate` |
  | `dated_folder_action` | `--dated-folder-action` | `keep`, `consolidate`, `sort-inside`, `leave` | `keep` |
  | `mismatch_action` | `--mismatch-action` | `move-out`, `leave` | `move-out` |

  `--folder-action ID=ACTION` decides one catalog folder explicitly and beats
  the defaults. Decisions live in `Settings.folder_actions`, so a profile can
  carry them.

- **Asking the operator.** `lrfc plan|apply --interactive` puts every folder
  that could reasonably go either way to the operator, showing what was found,
  how many photos are affected, how many carry a different date, and which
  option is the default. Enter accepts the default. The planner itself never
  prompts: front ends pass a `decide` callback, so the core stays free of any
  user interface. In the TUI the same choice is made by pressing Enter on a row
  of the folder table, which cycles the decision and re-plans.

- **The plan shows its findings**: which folders exist, what kind each is, how
  many photos, what was decided and whether that came from a default, an
  explicit override or the operator. Also in the JSON export, under `folders`.

### Changed

- **A dated folder's photos now stay put by default.** Previously
  `2019-04-15 Ostern in Tirol` was dissolved into a bare `2019-04-15`, losing
  the description. Photos inside it whose capture date does *not* match still
  move out to their own date folder — a photo filed in the wrong place gets
  corrected. Set `--dated-folder-action consolidate` for the old behaviour, or
  `--mismatch-action leave` to make a dated folder entirely off limits.

- The anchor folder is never offered as a decision and always sorts its own
  photos: "leave subfolders alone" must not silently mean "do nothing at all".

[2.0.0]: https://gitlab.com/andy-freund/LR-CompanionSuite/-/tags/v2.0.0

## [1.0.6] — 2026-08-22

### Added

- **Pre-flight now detects a catalog damaged by 1.0.0–1.0.4.** If
  `Adobe_entityIDCounter` has storage class `text` instead of a number, the
  check reports it, names the revisions responsible, and prints the one
  statement that repairs it. Such a catalog cannot be opened by Lightroom at
  all, so reusing it silently would only deepen the confusion.

### Confirmed

The r1.0.5 diagnosis is verified against the reference library: a copy of the
rejected catalog with `Adobe_entityIDCounter` cast back to REAL — and nothing
else changed — opens in Lightroom Classic, with all 9,452 photos selectable in
their new day folders. One value of the wrong SQLite storage class was the
entire fault; the folder reorganisation itself had been correct from the start.

[1.0.6]: https://gitlab.com/andy-freund/LR-CompanionSuite/-/tags/v1.0.6

## [1.0.5] — 2026-08-22

**Root cause of the failure reported in 1.0.4.** Lightroom Classic could not
open the reorganised catalog because the id counter had changed SQLite storage
class.

### Fixed

- **`Adobe_entityIDCounter` was written back as TEXT instead of REAL.**
  `allocate_ids()` stored the new value with `repr(float)`, producing the string
  `'4914941.0'` where Lightroom keeps the number `4914941.0`.
  `Adobe_variablesTable.value` is declared without a type, so it has BLOB
  affinity and stores exactly what it is handed — the value *reads* the same and
  nothing flags it:

  * `PRAGMA integrity_check` and `foreign_key_check` pass;
  * the schema is unchanged;
  * comparing row values finds no difference, because both sides print
    `4914941.0`;
  * **Lightroom's own catalog repair copies the value through unchanged**, so it
    produced a byte-identical file and failed again — repairing in a loop that
    could never converge.

  The counter is now written back in whatever storage class it already had, and
  `allocate_ids()` re-reads `typeof()` afterwards and aborts the run if it
  changed. Recovering an affected catalog needs one statement:

  ```sql
  UPDATE Adobe_variablesTable
     SET value = CAST(value AS REAL)
   WHERE name = 'Adobe_entityIDCounter';
  ```

### Added

- Three regression tests: the counter keeps REAL, a catalog that genuinely uses
  TEXT is not converted either, and a broad guard that compares the SQLite
  storage class of every column of every row that exists before *and* after a
  run. Type drift is invisible to both value comparison and `integrity_check`,
  so it needs a check of its own.

### How it was found

Two controlled tests separated content from environment: the migrated catalog
on an internal APFS disk still failed to open, while the untouched original on
the same exFAT volume opened fine. That ruled out the filesystem and pointed at
the data — after which comparing `typeof()` against the *original* (rather than
against Lightroom's repair, where both sides were already TEXT) showed the one
differing value.

[1.0.5]: https://gitlab.com/andy-freund/LR-CompanionSuite/-/tags/v1.0.5

## [1.0.4] — 2026-08-22

Lightroom Classic refused to open the reorganised reference catalog with an
"unexpected error" and quarantined it. Its own repair then produced a catalog
whose **135 tables are byte-for-byte identical in content** to what this tool
had written — every folder row, every file-to-folder mapping, every variable.
The reorganisation was correct; what Lightroom objected to was the state of the
*file*, and the investigation exposed three genuine defects.

### Fixed

- **The catalog is left self-contained after a run.** Lightroom catalogs run in
  WAL mode. A plain commit leaves new data in `<catalog>.lrcat-wal` until
  something checkpoints it, so the `.lrcat` file alone did not describe the
  finished state. `commit()` now runs `PRAGMA wal_checkpoint(TRUNCATE)` and logs
  the outcome, including when the checkpoint reports busy.

- **Verification no longer looks through a blind view.** On filesystems without
  POSIX locking — exFAT, i.e. the drive this library lives on — reads fall back
  to `immutable=1`, and *that mode ignores the write-ahead log entirely*. The
  post-run verification therefore validated the main database file rather than
  what Lightroom would see, and reported "passed" regardless. Connections now
  record whether they ignore the WAL, and verification fails with an explicit
  problem if it had to read past a non-empty one.

- **The pre-flight check no longer gives dangerous advice.** It called
  `.lrcat-wal` and `.lrcat-shm` "stale side files" and suggested clearing them.
  For a WAL-mode catalog they are ordinary working files, and deleting a
  non-empty write-ahead log throws away committed transactions. The check now
  reports how much the catalog depends on its WAL and says never to delete it,
  and warns separately about a `-journal`, which really does indicate an
  interrupted transaction.

- **The test suite no longer writes into the user's directories.** Tests that
  exercised `apply` deposited catalog backups, journals and reports in the
  caller's real LR-FolderCraft configuration directory. An autouse fixture now
  redirects all four location variables into the pytest temp tree.

### Still unexplained

The precise trigger for Lightroom's error could not be determined from outside
the application: the file passed `integrity_check` and `foreign_key_check`, its
schema was identical to the original, and its contents matched Lightroom's own
repair exactly. The defects above are real and were worth fixing on their own
merits, but none of them is *proven* to be the cause.

[1.0.4]: https://gitlab.com/andy-freund/LR-CompanionSuite/-/tags/v1.0.4

## [1.0.3] — 2026-08-22

### Fixed

- **macOS already moves AppleDouble companions; 1.0.1 moved them a second
  time.** The premise of the previous release was wrong. Measured on an exFAT
  volume: writing an extended attribute to `X.dat` creates `._X.dat`, and after
  `os.replace("X.dat", "sub/X.dat")` the companion has moved to `sub/` on its
  own, with the attributes still readable on the moved file. The kernel's
  AppleDouble emulation handles it transparently.

  The explicit move therefore collided with the file macOS had already placed
  at the target, and aborted the first live run against the reference library
  at file 850 of 9,452. The rollback did its job: 850 files were restored, 152
  directories removed, the catalog transaction discarded, and the library came
  back byte-identical — catalog SHA-256 unchanged, all 9,489 files present with
  identical sizes.

  Companion handling is now platform-aware. On macOS the kernel is left to it.
  On other platforms `._X` is an ordinary file that a rename leaves behind, so
  it is still carried along explicitly to preserve the metadata of a drive that
  will go back to a Mac. Both branches are covered by tests.

[1.0.3]: https://gitlab.com/andy-freund/LR-CompanionSuite/-/tags/v1.0.3

## [1.0.2] — 2026-08-22

### Fixed

- **The read-only fallback for lock-less filesystems never actually ran.**
  `sqlite3.connect()` is lazy: it opens nothing, so a volume that cannot
  provide SQLite's shared lock — exFAT and FAT, i.e. most external photo
  drives — raises on the first *statement*, not on connecting. The `try` only
  wrapped the connect call, so the `immutable=1` fallback was dead code and the
  failure surfaced as an unhandled `unable to open database file` deep inside
  the caller.

  The fallback is now driven by a probe query. Two regression tests cover it: a
  connection that connects and then refuses every statement must fall back, and
  a genuinely unreadable file must still raise rather than be masked.

  This hid itself for a long time: a stray `.lrcat-shm` file left behind by an
  earlier read-write connection happened to make `mode=ro` succeed. Removing
  that file exposed the defect.

[1.0.2]: https://gitlab.com/andy-freund/LR-CompanionSuite/-/tags/v1.0.2

## [1.0.1] — 2026-08-22

### Fixed

- **macOS AppleDouble companions are moved with their photo.** On filesystems
  that cannot store extended attributes and resource forks natively — exFAT and
  FAT, which is what most external photo drives use — macOS keeps them in a
  `._<filename>` companion. A plain rename does not carry it, so the companion
  was orphaned in the source folder and the moved file lost its attributes.
  Found on the reference library, where 37 of 9,452 files had one.

  Companions move unconditionally, including with `--no-sidecars`: `._X` is the
  other half of `X`, not an independent document like an XMP sidecar. A renamed
  photo takes its companion under the new name.

[1.0.1]: https://gitlab.com/andy-freund/LR-CompanionSuite/-/tags/v1.0.1

## [1.0.0] — 2026-08-22 — “Daybreak”

First release. Reorganises a Lightroom Classic folder tree by moving the files
and rewriting the catalog in one reversible operation.

### Added

**Core**
- Direct, narrowly scoped access to the `.lrcat` SQLite database. Only
  `AgLibraryFolder` rows and `AgLibraryFile.folder` (plus the name columns on a
  forced rename) are ever changed. Row ids come from Lightroom's own
  `Adobe_entityIDCounter`.
- Token based folder templates with 25 placeholders across date, camera and
  file categories, and 12 presets. Unlimited grouping levels.
- Bilingual month and weekday names (EN/DE) without a system locale.
- Portable name sanitising for Windows, macOS and Linux, including reserved
  device names, trailing dots and an optional ASCII fold.
- Two placement modes: `in-place` (structure below the current folder) and
  `new-tree` (a fresh tree registered as an additional root folder).
- Selection by root folder, catalog folder and file extension.
- Configurable capture-date resolution (`capture`, `exif-fields`,
  `file-mtime`), collision handling (`rename`, `skip`, `abort`) and
  missing-date handling (`unsorted`, `skip`, `abort`).
- XMP sidecar detection for both naming conventions, moved with their photo and
  renamed alongside it.
- Reusable JSON profiles.

**Safety**
- Eight pre-flight checks before anything is written.
- SHA-256 verified catalog backup.
- Staged catalog transaction committed only after every file has moved.
- Append-only, fsynced JSON-Lines journal.
- Automatic rollback of both the catalog and the filesystem on any failure.
- `lrfc undo` to reverse a completed run.
- Post-run verification of every catalog path against the filesystem.
- Existing files are never overwritten.
- Cross-volume transfers are copy-verify-delete, with a free-space check.

**Interfaces**
- CLI: `info`, `folders`, `plan`, `apply`, `undo`, `profiles`, `tokens`,
  `presets`, `tui`. Plans export as JSON and CSV.
- Textual TUI with a live folder-name preview, target folder table, progress
  bar, log pane, confirmation dialog and EN/DE switching.
- Debug mode and a per-run log file carrying a numbered `STEP` audit trail.

**Project**
- 270 tests, 87 % coverage, built on a synthetic catalog fixture so no
  Lightroom installation is needed.
- GitLab CI: lint, tests on Python 3.9–3.13, a dedicated safety job, build.
- Installers for macOS, Linux and Windows.
- Complete documentation in English and German.
- Dual licensed MIT OR GPL-3.0-or-later.

### Fixed during development

Defects the test suite and the end-to-end runs exposed before release, recorded
because the same traps await anyone working on this kind of tool:

- Sidecars were discovered twice on case-insensitive filesystems, because
  `name.xmp` and `name.XMP` resolve to the same file. Replaced per-name probing
  with a cached, case-insensitive directory index.
- Re-running on an already sorted library nested the structure inside itself.
  The anchor now drops any trailing segments that match a *prefix* of what the
  structure renders — a partial overlap, not just a full one, since a common
  parent folder may cover only the first levels of a multi-level structure.
- Re-parenting a file and renaming it as two statements briefly violated the
  UNIQUE index on `(lc_idx_filename, folder)`. Folder and name now change in one
  statement, with a deferral loop and a temporary-name pass for rename cycles.
- `mkdir(parents=True)` created several directory levels but journalled only the
  leaf, so `undo` left empty intermediates behind. Every created level is now
  journalled.
- `file-mtime` was a default date source. It is usually the copy date, not the
  capture date, and silently misfiled photos. It is now opt-in.

### Verified against

- Lightroom Classic catalog schema **18.0.0** (Lightroom Classic 14), a real
  9,452-file / 337 GiB library on exFAT.
- End-to-end apply / re-plan / undo cycles on reduced working copies (40 and 30
  files, single- and four-level structures): catalog integrity `ok`, foreign key
  check clean, folder tree valid, all paths resolving, virtual copy still
  attached to its master, and a hash over `Adobe_images`,
  `Adobe_imageDevelopSettings`, `AgLibraryKeywordImage` and
  `AgLibraryCollectionImage` **unchanged** before and after. Re-planning after a
  run reports every file as already in place, and `undo` restores the catalog,
  the files and the directory tree exactly.
- The macOS installer, executed for real: install, run from a clean environment
  with no `PYTHONPATH`, read a live catalog, uninstall.
- **A full production migration** (2026-08-22): the reference library's 9,452
  files / 337 GiB reorganised into 152 day folders, then independently checked —
  every file present at an unchanged size, `integrity_check` ok,
  `foreign_key_check` clean, no orphan folders, all catalog paths resolving, all
  32 virtual copies still attached, and the develop/keyword/collection hash
  identical to a pre-run copy. Re-planning afterwards reports nothing to do.

### Known limits

See [docs/en/13-open-issues.md](docs/en/13-open-issues.md).

[1.0.0]: https://gitlab.com/andy-freund/LR-CompanionSuite/-/tags/v1.0.0
