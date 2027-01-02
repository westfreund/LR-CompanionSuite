# Architecture

**Revision r56.0.1 · Build date 2027-01-02**

## Guiding rule

**No core module knows about a user interface.** Everything below `cli.py` and
`tui/` is pure logic operating on data objects. That is what makes a future GUI
a matter of writing another front end, not another implementation.

```
                    ┌──────────┐   ┌──────────┐   ┌──────────┐
   front ends       │  cli.py  │   │  tui/    │   │  gui/    │
                    └────┬─────┘   └────┬─────┘   └────┬─────┘
                         └──────────────┼──────────────┘
                                        ▼
                    ┌────────────────────────────────────────┐
   orchestration    │  planner.build_plan  →  Plan           │
                    │  safety.preflight    →  PreflightResult│
                    │  executor.execute    →  RunResult      │
                    └───────────────┬────────────────────────┘
                                    ▼
                    ┌───────────────────────────┬────────────┐
   domain           │  rules  (templates)       │  config    │
                    └───────────────┬───────────┴────────────┘
                                    ▼
                    ┌────────────────────────────────────────┐
   persistence      │  catalog/  db · model · reader · writer│
                    │  journal · logging_setup               │
                    └────────────────────────────────────────┘
```

Data flows one way: `Settings` → `Plan` → `RunResult`. Each is a plain data
object that can be serialised, printed, stored and diffed.

## Repository layout

```
LR-FolderCraft/
├── README.md  README.de.md          project front pages, EN and DE
├── CHANGELOG.md                     revision history
├── LICENSE  LICENSE-MIT  LICENSE-GPL-3.0
├── pyproject.toml                   packaging, entry points, ruff, pytest
├── requirements.txt requirements-dev.txt
├── .gitlab-ci.yml                   lint, tests on 3.9-3.13, build
│
├── src/lrcompanion/
│   ├── version.py                   revision, build date, banner  (single source)
│   ├── logging_setup.py             log file, --debug, numbered STEP trail
│   ├── config.py                    Settings, validation, JSON profiles
│   ├── rules.py                     tokens, presets, sanitising
│   ├── folders.py                   classifies the folders a library already has
│   ├── planner.py                   Plan, PlannedMove, anchors, conflicts
│   ├── safety.py                    pre-flight checks
│   ├── executor.py                  backup, transaction, moves, rollback, undo
│   ├── journal.py                   append-only JSON-Lines run journal
│   ├── resume.py                    finishing a run the process did not survive
│   ├── runs.py                      the runs recorded beside a catalog
│   ├── movelog.py                   the human-readable record beside the library
│   ├── orphans.py                   files below a root that the catalog never knew
│   ├── exceptions_report.py         everything a run could not do, in one place
│   ├── report.py                    text / JSON / CSV rendering, bilingual
│   ├── cli.py                       argparse front end
│   ├── catalog/
│   │   ├── db.py                    connections, validation, id allocation
│   │   ├── model.py                 RootFolder, Folder, Photo, CatalogInfo
│   │   ├── reader.py                every read query
│   │   └── writer.py                every write statement
│   ├── tui/
│   │   ├── app.py                   the Textual application
│   │   └── app.tcss                 its stylesheet
│   ├── preferences.py               what the whole suite remembers: language, colours, index place
│   ├── colours.py                   the colour schemes, as data — no Qt in here
│   ├── reveal.py                    handing a path to the system: open it, show it
│   ├── bands.py                     ISO, focal length and aperture ranges, shared
│   ├── metasearch/                  LR-MetaSearch, strictly separate
│   │   ├── store.py                the index file and its schema
│   │   ├── scan.py                 finding and reading catalogs
│   │   ├── query.py                searching
│   │   ├── facets.py               what a field holds, and how often
│   │   ├── edits.py                which masks and which other edits a photograph has
│   │   ├── curation.py             marks, saved filter sets, free groups
│   │   ├── duplicates.py           sameness and nearness
│   │   ├── subset.py               copying and reducing catalogs
│   │   ├── merge.py                the reduced copies, put into one
│   │   ├── volumes.py              drive identity, per operating system
│   │   ├── location.py             where the index is kept, and copying it elsewhere
│   │   ├── drives.py               which drives are attached, and what moved
│   │   ├── relink.py               proving where a moved library really is
│   │   ├── main.py                 the `lrms` command
│   │   ├── cli.py                  its subcommands
│   │   ├── gui/                    the LR-MetaSearch window
│   │   └── tui/                    the LR-MetaSearch terminal interface
│   ├── linkrepair/                  LR-LinkRepair, root folders that point nowhere
│   │   ├── plan.py                 which root folders point nowhere, and to where
│   │   ├── apply.py                verified backup, journal, single-column write, undo
│   │   ├── main.py                 the `lrlink` command
│   │   ├── cli.py                  its subcommands
│   │   └── gui/                    the LR-LinkRepair window
│   ├── checkversion/                LR-CheckVersion, which only ever reads
│   │   ├── inspect.py               a library's version, state and contents
│   │   ├── main.py                  the `lrcheck` command
│   │   ├── cli.py                   its subcommands
│   │   └── gui/                     the LR-CheckVersion window
│   ├── keywordcraft/                LR-KeywordCraft, keywords out of folder names
│   │   ├── words.py                 what a path states; no catalog in here
│   │   ├── hints.py                 what stands out before it is written: slips, long names
│   │   ├── names.py                 the corrections remembered per library
│   │   ├── spelling.py              asks the dictionary of macOS, once per library
│   │   ├── review.py                the keywords that are there, each with a colour and a reason
│   │   ├── correct.py               renaming and merging keywords, and back
│   │   ├── plan.py                  which photographs lack which keyword
│   │   ├── apply.py                 backup, journal, write, check, undo row by row
│   │   ├── rename.py                renaming folders, disk and catalog together
│   │   ├── main.py                  the `lrkey` command
│   │   ├── cli.py                   its subcommands
│   │   └── gui/                     the LR-KeywordCraft window, its traffic light, the lists, the history
│   ├── suite/                       the launcher over all five
│   │   ├── __init__.py             the list of tools
│   │   ├── launcher.py             the window of tiles
│   │   ├── i18n.py                 the launcher's own strings, EN and DE
│   │   └── cli.py                  the `lrcs` command
│   └── gui/
│       ├── app.py                   the Qt main window, in five tabs
│       ├── workers.py               catalog / plan / apply on worker threads
│       ├── menus.py                 the right-click menu every list shares
│       ├── theme.py                 a scheme as a Qt palette, and the menu that picks one
│       ├── state.py                 what the window remembers between sessions
│       └── i18n.py                  interface strings, EN and DE
│
├── tests/                           1,236 tests, synthetic catalog fixture
├── install/                         installers for macOS, Linux, Windows
└── docs/  en/  de/  images/         this documentation, in both languages
```

## Module responsibilities

### `version.py`

The single source of truth for the revision, build date, codename and the
catalog schema versions this revision was verified against. Every UI surface
and every log header reads from here — nothing hard-codes a version string.

### `logging_setup.py`

Configures a package logger with two handlers: a file handler that always gets
everything from INFO (DEBUG with `--debug`, including source locations and SQL),
and a console handler that is quiet by default. `step()` emits numbered
`STEP nnn` lines that form the audit trail of a run.

### `config.py` — `Settings`

One frozen-in-intent dataclass holding everything that determines what a run
does. `validate()` raises a `ConfigError` describing the first problem.
Profiles are plain JSON — no third-party parser on the 3.9 baseline. A profile
deliberately never stores `dry_run`, so loading one cannot start a live run.

### `rules.py`

Pure functions, no I/O. Token definitions with bilingual descriptions, twelve
presets, template validation, rendering and portable name sanitising. This is
the module to extend when adding a new grouping criterion.

### `folders.py`

Pure classification, no I/O and no policy. Recognises a date at the start of a
folder name, compares it against the granularity the structure asks for, and
carries the vocabulary of possible decisions with bilingual labels. It never
decides: that is the caller's job.

### `catalog/`

- `db.py` — opening (read-only vs read-write), schema validation, lock
  detection, id allocation from `Adobe_entityIDCounter`, the exFAT read-only
  fallback.
- `model.py` — `RootFolder`, `Folder`, `Photo`, `CatalogInfo` and the capture
  time parser that tolerates Lightroom's format variants.
- `reader.py` — every read query, degrading gracefully when an older schema
  lacks a table.
- `writer.py` — the only place that writes: `ensure_folder`, `move_row`,
  `rename_file`, `prune_empty_folders`, `ensure_root_folder`.

### `planner.py`

The heart. Given a reader and settings it produces a `Plan`: one `PlannedMove`
per file with its status (`move`, `renamed`, `stay`, `skip-*`), the target
path, sidecars, size and whether it crosses a volume boundary. It also resolves
the anchor, detects collisions case-insensitively and aggregates statistics.
Reads the filesystem, writes nothing.

### `safety.py`

Independent checks returning bilingual `Check` objects. Separate from the
planner so a front end can show them live while the user is still choosing.

### `executor.py`

The only module that changes anything. Owns the ordering described in
[08-how-it-works.md](08-how-it-works.md#the-execution-order), the rollback, the
cross-volume verified copy and `undo`.

### `report.py`

All rendering, no dependencies. Text (EN/DE), JSON and CSV.

## Key data objects

```python
Settings      # what to do        -> config.py
Plan          # what would happen -> planner.py
  .moves      #   List[PlannedMove]
  .stats      #   PlanStats
  .warnings   #   List[str]
RunResult     # what happened     -> executor.py
PreflightResult
CatalogInfo
```

## Design decisions worth knowing

| Decision | Reason |
| --- | --- |
| No dependency for the CLI | works on a stock Python; the TUI is an extra |
| Python 3.9 baseline | macOS ships 3.9; `from __future__ import annotations` covers the syntax gap |
| `str.format()` over f-strings in messages | keeps log calls lazy and the 3.9 target honest |
| Plan and execution split | the plan is reviewable, exportable and testable without side effects |
| Journal before action | a crash leaves a usable record |
| Commit the catalog last | the database is never ahead of the disk |
| Ids from `Adobe_entityIDCounter` | anything else eventually collides with Lightroom's own allocation |
| Case-insensitive path keys | macOS, Windows and exFAT are case insensitive |
| Bilingual at the data level | `Check` and `TokenSpec` carry both languages, so no translation layer is needed |

## Adding a new grouping criterion

1. Add a `TokenSpec` to `TOKEN_SPECS` in `rules.py`, with both descriptions.
2. Produce the value in `TokenContext.values()`.
3. If it needs new catalog data, extend `Photo` and the query in `reader.py`.
4. Optionally add a preset to `PRESETS` and `PRESET_DESCRIPTIONS`.
5. Add a case to `tests/test_rules.py::test_tokens_render`.
6. Bump the **major** version — see [11-versioning.md](11-versioning.md).

Nothing else needs to change: the CLI, the TUI, the docs tables and the help
output are all generated from `TOKEN_SPECS`.

## The three front ends

`cli.py`, `tui/` and `gui/` all reach the core through the same three calls and
nothing else:

```python
with open_catalog(path) as conn:
    plan = build_plan(CatalogReader(conn), settings, decide=ask_about_folder)
checks = preflight(plan)
result = execute(plan, settings, progress=callback)
```

`decide` is optional and is how a front end asks the operator about a folder
without the planner knowing a user interface exists. It receives a `FolderCase`
and returns an action or `None` for "use the default". `progress` is called as
`progress(done, total, message)` while files move.

### `metasearch/`

The index across every library, deliberately off to one side. It opens catalogs
read-only and writes only into a file of its own -- and, on export, into a
*copy* it made first. A test checks that `cli.py`, `planner.py`, `executor.py`
and `folders.py` do not so much as import this package: a fault here cannot
reach the part that moves photographs.

`facets.py` answers one question: which values a field holds, and for how
many photographs, **under the criteria already set**. It is the counting half
of every value list in the suite -- the window's "…" buttons, `lrms values`,
the terminal's Values screen -- so that all three agree on a number. It builds
its `where` clause from `query.conditions`, the same one the search itself
uses, because a list that counted differently from the search it feeds would
be worse than no list at all.

`store.DETAIL` is what lets the index outlive a revision that reads something
new. It is raised whenever a scan starts reading another column, written onto
every catalog row it reads, and compared against by `Index.read_before` -- so a
library read earlier keeps working and each interface can say what it does not
know, rather than the index being thrown away and rebuilt. Rebuilding needs
every drive plugged back in, which is precisely what the index exists to avoid.

`gui/profiles.py` is the window's own addition, not the index's: a named
bundle of which folders to scan, the search criteria and the export settings,
saved as one small JSON file per profile beside the index rather than as a
row inside it -- the index is one file everybody's scans land in, a profile
is personal to whoever saved it. The window's own tabs follow the order that
bundle implies: settings (loadable before anything else), then libraries,
then search, then duplicates, then export.

See [15-index.md](15-index.md).

### `linkrepair/`

Writes a *live* catalog rather than a copy (O-34).
`plan.py` only ever reads: it asks LR-MetaSearch's own index which libraries
sit on a chosen drive, reuses `metasearch.relink.find_root` to prove a new
location for a root folder whose stated path is gone, and refuses outright to
propose anything for a drive marked as a backup target. `apply.py` is the one
place that changes anything: a verified backup
(`executor.backup_catalog`, reused as-is), a journal entry before every write,
one `AgLibraryRootFolder.absolutePath` update per proven candidate, and a
commit only once every candidate for a catalog has succeeded -- the same
commit-last discipline `executor.py` uses for a whole folder tree, applied here
to a single column. `apply.undo` reverses a run by restoring the verified
backup wholesale, which is simpler than reversing one column and exactly as
correct, since nothing else about the catalog changed in between.

### `checkversion/`

The only tool that writes nothing at all -- not even to a copy. It opens a
catalog with ``immutable=1`` and reads; the one question it cannot answer that
way, whether Lightroom has the catalog open, it answers by looking for the
lock file rather than by trying.

Its two sources are not a preference but a consequence of where the question
came from. Inside LR-MetaSearch the index is already open and already knows
every library, so ``from_index`` answers at once. Pointed at a drive,
``look_over`` reads the catalogs where they lie, which is slower and finds
libraries the index has never seen.

Its one action, ``open_in_lightroom``, hands a catalog to the operating system
and stops. See O-41 for why the dialog that follows is deliberately not
answered from here.

See [index.md](../index.md).

### `keywordcraft/`

Writes to a live catalog as well, and onto the photographs' own rows (O-50).
`words.py` turns a path into facts and knows neither SQLite nor a window, so
every odd folder name somebody meets becomes a one-line test. `plan.py` only
reads and answers which photographs lack which keyword. `apply.py` plans again
against the catalog as it is at that moment and refuses if the answer changed,
then backs up, writes in one transaction and checks the result.

Its undo differs from LR-LinkRepair's on purpose: it deletes the rows the
journal names instead of copying the backup back, because there may be an
evening of work in Lightroom between the run and the undo.

`hints.py` compares the texts with the library's keywords and the other folder
names, and with a dictionary only after that, and only proposes. What somebody decides is kept by
`names.py` and reaches `words.py` as `Options.renames`, so preview and writer go
the same way.

`review.py` judges the keywords a library has with the same comparisons (O-53). It only
reads, and it says red, yellow or green without knowing a colour: `gui/keywords.py` asks
the theme for that.

`spelling.py` asks the dictionary (O-54), through `osascript` and without a further
package. Without an answer everything works as if there were none. The result is a plain
value, `Spelling`, handed to `hints.py`, `review.py` and `rename.py`: none of them starts
anything itself. The window fetches it in `OpenWorker`, off its own thread.

`correct.py` renames and merges them. It is the only part that removes assignments it did
not make itself, so the journal keeps the whole row of a merged keyword and every
assignment it had; taking back puts those in again under their old ids.

`rename.py` is the only part that changes disk and catalog together (O-52). The
directories are renamed inside the catalog's open transaction, which is committed
last. Since the catalog changes all at once or not at all, one look at it after an
interruption says which way the directories have to go. The catalog gets the spelling
the disk hands back.

### `suite/`

The launcher. Its whole job is to say what the suite contains and get out of
the way -- and to have an obvious place for the next tool to go. A tool is added
to one list in `suite/__init__.py` and the tile appears. The whole tile opens
its tool, not only its button: a card with a mark, a name and a description
reads as something to click.

### `gui/`

PySide6, an optional extra, imported lazily by `cli.cmd_gui` so a missing
dependency produces an explanation rather than a traceback.

- `app.py` builds one window and collects a `Settings` from its widgets. The
  option defaults are read from a fresh `Settings()` rather than from the first
  entry of each list, so the interface cannot drift away from the documented
  defaults -- a test asserts it.
- `workers.py` runs catalog reading, planning and execution on `QThread`s and
  reports back through signals. It also owns the rule that a thread must be
  waited for, not abandoned: destroying a running `QThread` aborts the process,
  which is what happens when a window is closed mid-run.
- `i18n.py` holds every interface string in both languages.
- `state.py` remembers the settings between sessions -- deliberately *without*
  the per-folder decisions, the rule list and the backup switch.

## Root folders and scopes

A catalog may hold several root folders, possibly on different drives. Each
becomes a `RootScope` with its own anchor, because "the folder every selected
photo sits under" only means anything within one root. Every `PlannedMove`
carries the index of its scope, and the executor creates folder rows and
directories per scope -- all inside the one transaction and the one journal.

With `new-tree` placement every source root shares a single scope: everything
is consolidated into the new tree regardless of where it came from.
