# Working on LR-CompanionSuite

Context for an AI assistant (Claude or otherwise) picking up this project.
Everything that matters about the *state* of the work is in this repository
and its git history. What is personal is not, because the repository is public:
settings, index, journals, memory and old chats move to another Mac with
`scripts/move_mac.py` (see "Moving to another Mac" in
[docs/en/10-development.md](docs/en/10-development.md)). Never commit a package
it made.

## Read these first, in order

1. [docs/en/10-development.md](docs/en/10-development.md) — current state, what is *not* done yet
2. [docs/en/13-open-issues.md](docs/en/13-open-issues.md) — the prioritised backlog (items numbered O-1 onward; closed ones carry "✔ rX.Y.Z")
3. [docs/en/12-history.md](docs/en/12-history.md) / [CHANGELOG.md](CHANGELOG.md) — what changed, revision by revision, and why
4. [docs/en/09-architecture.md](docs/en/09-architecture.md) — module map and the guiding rule: no core module knows about a user interface
5. [docs/en/14-prompts.md](docs/en/14-prompts.md) — the original prompt, a generic prompt for regenerating a comparable tool, and a resume guide

## The short version to get running

```bash
git clone https://gitlab.com/andy-freund/LR-CompanionSuite.git
cd LR-CompanionSuite && python3 -m venv .venv && source .venv/bin/activate
python -m pip install --upgrade pip && python -m pip install -e '.[dev,gui]' && pytest -q
```

Tests print no final "N passed" summary in this project; to count them use
`pytest --collect-only -q` and sum the per-file counts.

Lint: `ruff check src tests && ruff format --check src tests`.

**Andy runs the suite from a separate, non-editable install**, not this
checkout's own `.venv`: `~/.local/share/lr-companion-suite/venv`, with
wrapper scripts at `~/.local/bin/{lrcs,lrfc,lrms,lrlink,lrcheck,lrkey}`. After any change he
should be able to see, re-run `./install/install-macos.sh --with-gui --no-path`
(idempotent, reuses the existing venv) — otherwise he is testing a stale build.

## Conventions

- Python 3.9 baseline everywhere; `from __future__ import annotations` at the
  top of every module.
- Bilingual docs: `docs/en/*.md` + `docs/de/*.md`, numbered 01–16, always
  updated together. Every file carries the header line
  `**Revision rX.Y.Z · Build date/Build-Datum YYYY-MM-DD**`.
- Versioning is a project rule, not plain semver: **every feature extension is
  a MAJOR bump** (with a new German one-word codename); behaviour-preserving
  work (refactors, docs, tests, UI clarity fixes) is MINOR; bug fixes only are
  PATCH. See [docs/en/11-versioning.md](docs/en/11-versioning.md).
- No core module (`planner.py`, `executor.py`, `folders.py`, `catalog/`) may
  import `cli`, `tui`, `gui`, or `metasearch` — a test enforces this for
  `metasearch` and `linkrepair` already; keep it true for anything new.
- Never write to a Lightroom catalog without a verified backup and a journal
  written *before* each action; every writer needs an undo path. Never run a
  live migration/apply against the user's real library without explicit
  consent — read-only verification first.
- Commit, tag (`git tag -a vX.Y.Z`), and push at every completed revision.
  **Andy authorised pushing without asking on 2026-09-17**, so push branch and
  tag once the revision is actually finished — tests green, lint clean, both
  documentation trees updated, version bumped — and report it as done. That
  covers routine revision pushes only, and since 2027-01-01 to **both**
  remotes: `origin` (GitLab) and `github` (the mirror), branch and tag each: a force-push, a rewritten history or a
  deletion is still his call.

**A lesson recorded is not a lesson applied.** "Making a saved thing must be
its own action" was learnt in the folder window in r19.1.0 and written into
the generic prompt — and LR-MetaSearch shipped with the same trap for twelve
revisions, until Andreas said he would not know how to start a second profile.
When a lesson is written down, check the other front ends for it the same day.

**When Andreas reports what he *sees*, render it on his Mac before explaining
it.** `QWidget.grab().save(png)` under the real cocoa platform, then look at
the picture. "Only one checkbox" took three revisions because it was reasoned
about: Qt 6.10's macOS style draws an item view's tick box on the first row
only, and the headless tests run in Fusion, where it never happens. The value
lists are drawn in Fusion on purpose (`metasearch/gui/facets.py`).

**Audit the documentation on its own, not only as part of a change.** r39.1.0
found seven stale places, none of them touched by the revisions that made them
stale: the architecture map missing two modules, the status table still opening
with "r1.0.0", the resume prompt describing three tools, and the verification
table in `12-history.md` stopping two weeks short. That table is the record of
what has actually been proven against real libraries — when a revision is
verified against Andreas's own drive, add the row in the same commit.

## Hard-won lessons (do not re-derive)

- **Revision header bumps**: never blindly `sed 's/rOLD/rNEW/g'` across
  `docs/`. `12-history.md`/`12-historie.md` (the "every revision, in order"
  table), `07-faq.md` and `13-open-issues.md`/`13-offene-punkte.md`
  intentionally keep *old* revision numbers as historical facts. Use a small
  Python script with an anchored regex that only touches the
  `**Revision r... · Build date/Build-Datum ...**` header line, `count=1` per
  file — then `grep -rn "rNEW" docs/` and check every hit by hand.
- **Adding a new tool to the suite** touches, in order: `version.py` +
  `pyproject.toml` (version bump, new script entry), a new
  `src/lrcompanion/<tool>/` package (`plan`/`apply`/`cli`/`main`/`gui`/`i18n`,
  modelled on `linkrepair/`), an icon SVG pair created first under
  `docs/images/brand/<tool>[-small].svg` and copied byte-identical into
  `src/lrcompanion/resources/` (then `python scripts/make_brand.py`),
  `suite/__init__.py` + `suite/i18n.py` + `suite/launcher.py`, a full
  bilingual doc sweep (README×2, CHANGELOG, docs/index.md, open-issues,
  architecture, history, prompts' test count, development status table), and
  the three install scripts (`install/install-macos.sh` is symlinked from
  `install-linux.sh`; `install-windows.ps1` is separate and had a real latent
  bug where every `.cmd` wrapper pointed at the same `.exe` — check any
  script section you touch was already correct for more than two commands).
- **SVG comments**: a double hyphen (`--`) inside an XML/SVG `<!-- -->`
  comment silently renders a blank image. Validate with
  `python -c "import xml.dom.minidom; xml.dom.minidom.parse(path)"` — it
  reports the exact line/column; Qt's `QSvgRenderer` only says `valid: False`.
- **Synthetic test catalogs** (`tests/conftest.py`) do not cover every real
  Lightroom schema version. Guard new SQL columns in `scan.py` with
  `pragma table_info(...)` checks before joining on them, add a regression
  test that drops the column/table from the fixture, and — when possible —
  verify against a real library.
- **macOS Dock/task-bar icon**: `setWindowIcon()` on a `QMainWindow` is not
  what the Dock or Windows task bar reads — call it on the `QApplication`
  instance too (see `linkrepair/gui/app.py::run` or `suite/launcher.py::run`
  for the pattern).
- **Regenerating screenshots** (`scripts/make_screenshots.py`) re-renders
  *every* tool's images even if you only changed one; expect cosmetic,
  non-deterministic diffs (fonts/hinting) in the untouched ones and revert
  those with `git checkout --` rather than committing noise. **Look at each
  one before reverting it.** The launcher's picture was reverted as noise at
  every regeneration from r20.0.0 to r30.2.0 and still showed two tiles where
  the suite has three, and a revision ten releases old. Anything that changed
  because the *interface* changed is not noise.
- **The index may never be thrown away to gain a column.** It is built while
  the drives are attached, which is the whole point of it. Add the column in
  `store._migrate_columns`, let old rows mean *not known* (NULL, which no `IN`
  matches, so nothing passes as a confident zero), raise `store.DETAIL`, and
  let each interface say what it does not know. Create the SQL indexes *after*
  the migration, never in the same script as the tables — an index names a
  column that an older file does not have yet.
- **Anything a person created is keyed to Lightroom's id, not to ours.** Marks
  and group memberships hung on the index's own photo ids and cascaded away
  every time a library was re-read — unnoticed from r21.0.0 to r30.0.0. They
  now go through `curation_stash`, keyed by `photos.uuid`. Any new per-photo
  thing the *user* creates has to do the same.
- **Front ends take the language from `preferences.language()`**, never from a
  literal `"en"` — except the widget constructors, which keep an explicit
  default so tests do not depend on the developer's machine. The test fixture
  pins it; if you assert on output text, assert on one language deliberately.
- **`hasDevelopAdjustments` is a trap**: NULL for every row of a real catalog.
  `hasDevelopAdjustmentsEx` carries the answer (1 developed, -1 not). Verify
  any new catalog column against a real library before believing it — reading a
  backup copy with `sqlite3` and `immutable=1` costs a minute.

## Where things stand

At the time this file was last touched: **r48.0.0**, five tools
(LR-FolderCraft, LR-MetaSearch, LR-LinkRepair, LR-CheckVersion, LR-KeywordCraft) plus the
`lrcs` launcher,
1,121 tests, all green. Check `src/lrcompanion/version.py` and
[CHANGELOG.md](CHANGELOG.md) for whatever is current now — this file is not
kept in lock-step with every revision the way the numbered docs are.

The recent run was all LR-MetaSearch, driven by Andreas using it:
r27 named profiles, r28 a value list behind every search field, r29 the flag /
edited state / keyword tree out of the catalog, r30 keeping the index current
on a button and one language for the whole suite, r31 the export's copies put
into one catalog, r32 LR-CheckVersion, r33 the launcher looked at properly,
r34 the backlog gone through (O-8, O-11, O-16, O-17, O-18, O-19). O-37 to O-41
in [docs/en/13-open-issues.md](docs/en/13-open-issues.md) record what was
decided and why.

**The colours are one setting for the whole suite, and they live in
`colours.py` as data.** No Qt in that module — `gui/theme.py` is the only
place that turns a scheme into a palette, and a test holds the line. Two
traps, both found by tests rather than by eye: Qt **clears a style's
`objectName` the moment that style becomes the application's**, so the way
back to the system look cannot be kept as a name read too late, and any test
asserting on that name passes or fails depending on what ran before it (check
the style *object*, not its name). And a widget re-tinting itself on
`PaletteChange` asks which scheme is in force from **inside** `setPalette` —
so note the scheme *before* applying the palette, or half the window changes
colour and the tiles keep the old one. Every scheme's contrast is checked by a
test (4.5:1 text, 3:1 muted, both grounds); two accents failed it the first
time and were darkened. And the one only *looking* could find: **any**
stylesheet on the application makes Qt draw every tick box itself, and its
idea of one without a rule is a bare check mark with no box — an unticked row
shows nothing, which is r40.0.x again. `stylesheet_for` draws them
deliberately; if you add a rule there, render a value list and look at it.

**A signal connected to a bound method needs something to hold the object.**
PySide keeps such a connection only weakly. `Reveal` was built, connected and
stored nowhere, so it was collected the moment each window finished building
itself: the right-click menu of r43.0.0 never appeared anywhere, in any
window, and nobody noticed for a revision. It is a `QObject` parented to its
table now. Anything that connects a signal in a constructor and is not a
`QObject` with a parent has this fault — check before shipping it.

**LR-KeywordCraft writes onto the photographs' own rows.** What Lightroom itself
writes for a keyword was read off two of its backups (`keywordcraft/apply.py`,
module docstring); verify any further table the same way before touching it. Its
undo removes the run's rows and never restores the backup. Ask
`catalog.db.has_pending_wal()` whether a `-wal` holds anything: on exFAT a
one-byte one stays behind after every clean close. Until O-50 says otherwise,
Lightroom has not yet opened a library this tool wrote to.

**A test that calls the handler is not a test of the feature.** All six tests
of that menu called the lookup method directly and passed while a right click
did nothing at all. Drive the real path: emit the signal the widget emits, and
prove the test by reverting the fix and watching it fail. Where the real path
ends in something modal, give it a small method of its own
(`Reveal.show_menu`) so a headless run can stop just short of it —
`QMenu.exec` cannot be replaced from Python.

**A figure in prose goes stale in about two revisions, and a test that cannot
fail hides it.** The r44.1.0 audit found the English README saying three tools
and the German one two, both preset counts three short, the status tables
counting eight pre-flight checks where there are nine and a tenth, and the
versioning chapter quoting r43.0.0 to explain where the single source of truth
lives. Worse than any of them: two tests existed to catch exactly this and
could not. The flag check descended one level of subcommand, so the whole of
`lrms find` went unchecked — six options were documented nowhere. The
versioning check asked whether the current version appeared *anywhere in the
file*, which the revision header at the top satisfied. **When you write a test
that guards a document, make it fail on purpose once** — revert the fix and
watch it go red — or you have written a comment. And prefer a test that reads
the structure (the architecture map is now parsed as a tree, so two files
called `i18n.py` can be told apart) over one that greps for a name.

**A backlog entry that is built and not struck out stops being read.** Two of
the six items in r34 had been finished in r20 and were still listed as open.
When something is done, close its entry in the same revision — and give it an
entry at all: the merge shipped in r31 with its O-40 number living only in a
code comment, so the entry that would have described its one real limitation
did not exist until r35.

**One index across all drives, never one per drive.** The question it answers
is asked while the drive is in a cupboard. `metasearch/drives.py` is where
"which drives are attached, and what does that mean" lives: `survey()` splits
them into known / moved / never-read / absent, and `mend()` rebuilds a
catalog's path from the drive id plus the relative path — only where the file
is really there. Where the *photographs* are stays a separate, evidence-based
question (`relink.py`).

**Open a catalog for reading with `catalog.db.read_only()`, never a
hand-written `mode=ro`.** A photo drive is exFAT, exFAT has no advisory
locking, and SQLite then says "unable to open database file". `catalog/db.py`
has handled it since r1.0.4; `merge.py` and `checkversion` each grew their own
open and one of them was wrong until r38.0.0.

**AI mask data left behind by a merge is not lost.** Lightroom Classic
recomputes it: *Update AI Settings*, ⌥⌘U (confirmed by Andreas, 19 Sep 2026).
Never write "lost" about it again; the window shows the steps after such a
merge (`show_recompute_guide`), and window tests neutralise that modal -- and the
"keep these settings?" question after an export -- with an autouse fixture in
`tests/test_suite_gui.py`. Anything else that pops a modal by itself belongs
in that fixture too, or the suite hangs. The reduced copies live in
`subset.COPIES_FOLDER` below the export folder; use `inside_export_folder()`,
not `is_export_folder()`, to ask whether a catalog is export output.

**The merge copies each source to a scratch file before touching it** — id
shifting and duplicate folding are writes, and until r38.0.0 they were made
into the source catalog itself, which left one of Andreas's copies without its
`Adobe_entityIDCounter` and made the next run fail verification. Keep the
promise in `merge()`'s docstring literally true.

**The export's own output must never come back in as input.** An export
folder carries `.lr-companion-export` (see `subset.mark_as_export`); scans and
refreshes walk past it, `scan.exports_in_the_index()` finds copies an older
index already swallowed, and `subset.planned()` refuses a source that lies
inside the run's own target. Before r37.0.0 the copies came in as libraries:
83 photographs were found as 164, and "Replace" deleted the file it was about
to read.

**Never use `Path("")` as a sentinel** — it is `Path(".")`: truthy, existing,
and openable. Use `subset.NOWHERE` and the `written` flag. Every
`if str(result.target)` guard in the project was silently always-true until
r37.0.0.

**AppleDouble bites on deletion too, not only on moving and copying.** On
exFAT the kernel removes `._X` with `X`, and `shutil.rmtree` lists a directory
once and then deletes entry by entry — so it reaches a companion that is
already gone and abandons the rest. Use `subset.remove_tree()` for any
directory on a photography drive; never `ignore_errors=True`, which turns a
half-removed mask store into a silent one. Third shape of this hazard:
r1.0.3 (moved twice), r20.0.x (left behind by a copy), r36.0.1 (vanished
mid-walk).

**Guard on the names a run will write, not on the folder being untidy.** The
export refused any non-empty target directory; r36.0.0 replaced that with a
comparison against the names it is about to take, and `subset.planned()` is
where those names come from — `build()` uses it too, so a warning and the
writer cannot drift apart.

**A step that was asked for and skipped must be reported as prominently as one
that ran.** The export's merge refused four of Andreas's libraries over their
masking data, put the reason in the log pane, and the window then said "export
finished". Any summary line that claims a job finished while a part of it was
skipped is a lie the interface tells for free.

Two things Andreas verified in Lightroom himself, because nothing else can:
the merged catalog from r31, and a second one built around AI-masked
photographs -- which is how the RocksDB finding below was made.
