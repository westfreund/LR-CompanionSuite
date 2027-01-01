# Usage

**Revision r51.0.0 · Build date 2027-01-01**

> **Close Lightroom Classic before running `apply`.** The tool refuses to start
> if it finds Lightroom's lock file, but a catalog that Lightroom opens *while*
> a run is in progress can still be damaged.

## The workflow

```
   info  ──►  plan  ──►  review  ──►  apply  ──►  open in Lightroom
   read       read       you           writes     confirm it looks right
   only       only
```

Never skip `plan`. It costs seconds and shows you the exact list of moves.

---

## `lrfc info CATALOG`

Reads the catalog and prints a summary: schema version, folder and file counts,
virtual copies, capture time range, cameras and file formats. Writes nothing.

```console
$ lrfc info /Volumes/Photos/2019/2019.lrcat
  Catalog                       : /Volumes/Photos/2019/2019.lrcat
  Schema version                : 18.0.0
  Root folders                  : 1
  Folders                       : 1
  Files                         : 9,452
  Images (incl. virtual copies) : 9,484
  Virtual copies                : 32
  Without capture date          : 0
  Capture range                 : 2019-01-03T17:42:29.18 .. 2019-12-29T13:39:50.98

Cameras:
  Canon EOS 5D Mark IV                        8,216
  Canon EOS 70D                               1,236
```

## `lrfc folders CATALOG [--counts]`

Prints the folder tree with catalog folder ids. You need those ids for
`--folder` and `--anchor-folder`.

```console
$ lrfc folders /Volumes/Photos/2019/2019.lrcat --counts
[4908476] /Volumes/Photos/2019/raw2019/
    [1971944] .  (9,452 files)
```

## `lrfc plan CATALOG -s STRUCTURE`

Builds the complete plan and prints it, together with the pre-flight checks.
**Writes nothing.**

`-s` is short for `--structure`, and takes either a preset name or a template
of your own.

```console
$ lrfc plan /Volumes/Photos/2019/2019.lrcat -s day
  Structure   : {yyyy}-{mm}-{dd}
  Example     : 2019-01-03
  Placement   : in-place
  Target root : /Volumes/Photos/2019/raw2019
  Anchor      : (root)

Summary:
  To be moved                   : 9,452
  Already in place              : 0
  Skipped                       : 0
  New folders                   : 152
  Virtual copies carried along  : 32
  Data volume                   : 337.1 GiB
```

Output formats:

| Flag | Result |
| --- | --- |
| *(none)* | human readable report plus pre-flight checks |
| `--json` | the complete plan, every move, machine readable |
| `--csv` | one row per file — open it in a spreadsheet |
| `--out DIR` | additionally write `plan-<timestamp>.json` and `.csv` |
| `--all` | do not truncate the target folder listing |

Reviewing a large plan in a spreadsheet is worth the minute:

```bash
lrfc plan CATALOG -s day --csv > plan.csv
```

## `lrfc apply CATALOG -s STRUCTURE`

Does the work. Prints the plan, runs the pre-flight checks, asks for
confirmation, then executes.

```bash
lrfc apply /Volumes/Photos/2019/2019.lrcat -s day        # asks first
lrfc apply /Volumes/Photos/2019/2019.lrcat -s day --yes  # no question
```

| Flag | Effect |
| --- | --- |
| `-y`, `--yes` | skip the confirmation question |
| `--no-backup` | do not back the catalog up — **strongly discouraged** |
| `--no-verify` | skip the post-run verification pass |
| `--keep-empty-folders` | keep folder entries that fell empty |
| `--out DIR` | write the plan files into `DIR` |

Exit codes: `0` success · `1` error · `2` usage · `3` pre-flight failed ·
`4` finished but verification found problems · `5` aborted.

## `lrfc undo JOURNAL`

Reverses a completed run: files go back to where they came from and the catalog
is restored from the backup that run wrote.

```bash
lrfc undo ~/Library/Application\ Support/LR-FolderCraft/backups/2019-20260822-162631.lrfc-journal.jsonl
```

The journal path is printed at the end of every run and recorded in the log.
`--yes` skips the confirmation. `--catalog-backup PATH` names the catalog copy
to restore from, for the rare case where the journal's own record of it is no
longer right — normally the journal knows.

## `lrfc tui`

The interactive interface for a terminal — the one that works over SSH, on a
machine with no screen, in a session that survives a dropped connection.

It offers the same options as the window and the same safety net: the
preconditions are shown and must be acknowledged before anything is written,
past runs are listable, and a run can be reversed from here.

| Key | Action |
| --- | --- |
| `Ctrl+L` | load the catalog |
| `Ctrl+P` | plan |
| `Ctrl+R` | apply |
| `Ctrl+Z` | the run history, and undo from it |
| `F1` | switch between English and German |
| `Ctrl+Q` | quit |
| `Esc` | close a dialog, declining it |

Folder rules are typed as one comma separated line, in order, first match
wins:

```
_extern=leave, _fineart=relocate, dated+label=refile, *=sort-inside
```

A table would look nicer, but order is the only thing that matters here and a
line of text carries it plainly.

Profiles work as they do in the window: type a name, *Save* stores the options,
*Load* applies them without touching this library's catalog, target or rules.

**Parity is enforced by a test.** `tests/test_parity.py` asserts that every
option one interface can set, the other can set too, and that any interface
which writes offers the preconditions, the history and undo. The text interface
once grew a full apply path while lacking all three, which made it the surface
with the greatest effect and the smallest safety net — nobody decided that, it
accumulated one revision at a time.

## `lrfc presets` / `lrfc tokens` / `lrfc profiles`

Help surfaces. `presets` lists the ready made structures with an example path,
`tokens` every placeholder, `profiles` your saved settings. All accept
`--lang de`.

### Handing a profile to somebody else

A profile has always been one small JSON file. What was missing was a way to
get one out of — or into — the folder the tool keeps them in, which is a
different place on every platform and not somewhere anybody should have to go
digging:

```bash
lrfc profiles --export cameras --to ~/Desktop        # a folder: named after the profile
lrfc profiles --export cameras --to season.json      # or a file of your choosing
lrfc profiles --import ~/Downloads/cameras.lrfc-profile.json
lrfc profiles --import shared.json --as borrowed     # save it under another name
```

An import never replaces a profile of the same name without being told:
`--as NAME` keeps both, `--force` replaces. `--force` also lets an export
overwrite a file that is already there.

What travels is the **way of working**, never the library: the catalog, the
target folder and the per-folder decisions stay behind, for the same reason a
profile never carried them in the first place — a folder id means one thing in
your catalog and something else in the one it arrives at. The file carries the
revision that wrote it, and anything the receiving revision does not know is
skipped with a warning rather than refused.

The window has the same two buttons beside the profile list, **Export…** and
**Import…**, and LR-MetaSearch's Settings tab has them beside its own.

---

## Selecting what to work on

By default every file in the catalog is considered.

```bash
lrfc plan CATALOG -s day --root-folder 4908476   # one root folder
lrfc plan CATALOG -s day --folder 1971944        # one catalog folder
lrfc plan CATALOG -s day --folder 12 --folder 13 # several, repeatable
lrfc plan CATALOG -s day --include-ext cr2 --include-ext dng
lrfc plan CATALOG -s day --exclude-ext jpg
```

## Placement: where the new folders go

**`in-place`** (default) builds the structure below the folder that currently
holds your selection:

```
raw2019/                 raw2019/
  IMG_0001.CR2     ──►     2019-01-03/
  IMG_0002.CR2               IMG_0001.CR2
  ...                        IMG_0002.CR2
                           2019-01-06/
```

The anchor is the deepest folder common to every selected photo. If your photos
already live in day folders, the tool notices that the anchor is itself a
rendered level and steps back, so a second run changes nothing.

Override it with `--anchor-folder ID` (see `lrfc folders`).

**`new-tree`** builds a fresh tree somewhere else and registers it as an
additional root folder in the catalog. The target does not have to exist -- it
and every missing level above it are created, and removed again by a rollback
or `lrfc undo`:

```bash
lrfc plan CATALOG -s year/month/day --target-root /Volumes/Photos/sorted
```

Passing `--target-root` switches to `new-tree` automatically. If the target is
on a different volume the files are copied, checksum-verified and only then
removed from the source — much slower, and the pre-flight check will insist on
enough free space.

## Edge cases

### Photos without a capture date

| `--on-missing-date` | Behaviour |
| --- | --- |
| `unsorted` (default) | into a `_unsorted` folder; rename it with `--unsorted-folder` |
| `skip` | left where they are, counted and reported |
| `abort` | refuse to plan at all |

Which timestamp counts is controlled by `--date-source`, repeatable and
order-sensitive. The default is `capture`, then `exif-fields`:

- `capture` — Lightroom's own capture time, the value you see and can edit in
  the Metadata panel. A corrected date wins, which is what you want.
- `exif-fields` — the harvested `dateYear/dateMonth/dateDay` columns.
- `file-mtime` — the file's modification time. **Not a default**: it is usually
  the date the file was copied, not the date the photo was taken, and using it
  silently files photos under the wrong day. Opt in only if you know it fits:

```bash
lrfc plan CATALOG -s day --date-source capture --date-source file-mtime
```

### Name collisions

Two files with the same name can only meet if you merge several source folders
into one target folder.

| `--conflict` | Behaviour |
| --- | --- |
| `rename` (default) | second file becomes `NAME_1.ext`; the catalog is updated so Lightroom follows |
| `skip` | leave it where it is and report it |
| `abort` | refuse to plan |

An existing file at the target is **never** overwritten, in any mode.

### Sidecar files

`IMG_1234.xmp` and `IMG_1234.CR2.xmp` are both recognised and moved with their
photo. If the photo is renamed, the sidecar is renamed to match. Disable with
`--no-sidecars`.

**macOS AppleDouble companions** (`._IMG_1234.CR2`) need no attention from you.
On exFAT and FAT — the usual filesystems on external photo drives — macOS keeps
a file's extended attributes and resource fork in such a companion, and the
kernel moves it together with the file. LR-FolderCraft deliberately leaves that
to macOS; moving it a second time would collide with what the system has
already done.

On Linux and Windows there is no such emulation, so a `._X` written earlier by
a Mac would be left behind by a rename. There the tool carries it along
explicitly, `--no-sidecars` included, so the drive keeps its metadata for the
next time it is plugged into a Mac.

### Non-ASCII folder names

`--ascii` folds folder names to plain ASCII (`Grün` → `Grun`). Useful when the
library is shared with a system that struggles with Unicode. Illegal characters
(`< > : " / \ | ? *`), trailing dots and Windows device names (`CON`, `LPT1`, …)
are always handled, on every platform.

## The launcher

```bash
lrcs                                              # the window that offers all five
lrcs --list                                       # name them instead, and say
                                                  # which language and colours are set
```

One tile per tool, each with its mark, its name, what it does and the command
that starts it without the launcher. **Clicking anywhere on a tile starts that
tool** — the button is still there, because it says what the click will do and
because a keyboard reaches it, but the whole card is the target. A tool opened
this way is a window of its own; the launcher stays open behind it, and
closing the launcher does not close what it opened.

The **Actions** menu carries the two settings that belong to the person rather
than to a tool: the language and the colours. Both hold for every window in
the suite.

## The graphical interface

```bash
lrfc gui                                          # English
lrfc gui --lang de                                # German
lrfc gui --lang de /Volumes/Photos/2019/2019.lrcat  # German, catalog chosen
```

The language can also be switched inside the window without restarting, from
the **Actions** menu. The entry always names the **other** language, so in the
English interface it reads "Deutsch".

A right click on the catalog field opens the library in Lightroom, shows it in
the Finder (Explorer on Windows) or copies its path, below the usual cut, copy
and paste. On a row under **Folders & rules** it shows that folder on disk.
While a run is under way, *Open in Lightroom* is greyed out.

### The colours

**Actions → Colours** offers seven schemes, and the one you choose holds for
every window in the suite — the launcher, all five tools, and every dialog
they open. It is remembered beside the language, so the next start is the
colour you left.

| Scheme | What it is for |
| --- | --- |
| **Turquoise, dark** | The default. Lightroom's own grey with a turquoise accent, for working beside it on one screen. |
| **Turquoise, light** | The same accent on a near-white window, for a bright room. |
| **Slate, dark** | A cooler, blue-accented dark, if turquoise is not your colour. |
| **Amber, dark** | Warm dark, which some find easier late in the evening. |
| **Lilac, dark** | Dark with a violet accent. |
| **Paper, light** | A warm off-white, closer to a printed page than to a screen. |
| **System colours** | Whatever the operating system draws, which is how the suite looked before r44.0.0. |

The dark schemes are the default deliberately: the suite is used beside
Lightroom, often on the same screen, and a bright window next to a dark one is
a lamp in the corner of your eye while you are judging an exposure.

The same choice can be made from the terminal, which matters if a window has
been left in colours you cannot read:

```bash
lrcs --colours teal-dark      # or teal-light, slate-dark, amber-dark,
lrcs --colours system         # lilac-dark, paper — and the way back
lrcs --list                   # says which language and colours are set
```

### What the window remembers

Settings you make in the window are kept, so the next start begins where you
left off: the language, the catalog, the target folder and its mode, the
structure, the extension filters, the folder actions, the rule list, the window
size, the divider and the tab that was last open. They live in `gui-state.json` in the
configuration directory; deleting that file restores the defaults.

Two things are deliberately **not** remembered:

| | Why not |
| --- | --- |
| Per-folder decisions | They are catalog folder ids. Restoring them against a different catalog would apply an answer given about one folder to whatever unrelated folder happens to share that number. |
| The "make a backup" switch | It always starts on. Turning the safety net off should be decided for the run at hand, not inherited from a run three weeks ago. |

It needs the `gui` extra: `pip install 'lr-companion-suite[gui]'`. Without it the
command explains how to install it rather than failing with a traceback.

One window, top to bottom:

```
┌──────────────────────────────────────────────────────────────┐
│  LR-FolderCraft                            (mark, purpose)   │
│  Profile: [ choose ▾ ] [New…] [Load] [Save] [Delete]         │
├──────────────────────────────────────────────────────────────┤
│ ⟦1 · Library⟧ 2 · Structure  3 · Options  4 · Folders …      │
│                                                              │
│   Catalog / Source / Target                                  │
│                                                              │
├──────────────────────────────────────────────────────────────┤
│  Log                                                         │
├──────────────────────────────────────────────────────────────┤
│ [Plan] [Apply] │ [Undo…] [History…]              ▬▬▬   0 %   │
└──────────────────────────────────────────────────────────────┘
```

**Always visible** are the mark, the profile row, the log and the buttons.
Everything else sits in five tabs, one per step of the work:

| Tab | What it holds |
| --- | --- |
| **1 · Library** | **Catalog**: the `.lrcat` path with a Browse button, and a one-line summary once loaded: files, images, virtual copies, capture range · **Source**: the root folder to work on (or all of them), and extension filters · **Target**: below the current folder, or into a new folder chosen with the system dialog — its *New Folder* button creates one, and a path that does not exist yet is created during the run |
| **2 · Structure** | a preset, or your own template, with a live preview that updates as you type, and a Placeholders button listing all 25 |
| **3 · Options** | name conflicts, photos without a date, and the three decisions about existing folders, plus sidecars, catalog backup and ASCII names |
| **4 · Folders & rules** | the rule list, and below it one row per folder with its kind, photo count, the rule that decided it and a dropdown — changing one re-plans immediately |
| **5 · Result** | one row per cause with the file count, the option that governs it and that option's current value — selecting a row lists the files it concerns |

![Tab 1: catalog, source and target](../images/gui-en.png)

![Tab 4: the rules and the folders found](../images/gui-en-folders.png)

Tabs 4 and 5 fill up with the first **Plan**; before that they are empty. After
a plan the window moves to **5 · Result** by itself, because that is where what
is still to be decided is written down.

The **log** stays outside the tabs on purpose: it is where an error appears,
and an error behind a tab is an error nobody sees. Between the tabs and the log
sits a **divider** — a thin horizontal line the pointer turns into a double
arrow over. Dragging gives one or the other more room; dragged fully shut the
log is hidden, not gone.

The **buttons** stand in the order the work is done: look first, then act — and
after a vertical rule, the two that deal with a run that has already happened.
The rule is deliberate: without it Undo sat next to Apply as though it were the
next step.

The **Actions** menu switches between English and German at any time, and
holds the undo entry.

### If something seems to be missing

Up to r17 everything was stacked in one scrolling column. The window showed the
catalog and hid the structure, the options and the rules behind a scrollbar
nobody had reason to suspect. Hence the tabs.

If something still seems to be missing:

- **The section you want is in another tab.** Every tab label carries a tooltip
  saying what is inside.
- **Tabs 4 and 5 are empty before the first plan.** They describe a result that
  does not exist yet.
- **On a small screen the first three tabs scroll within themselves.** A
  scrollbar down the right-hand edge says so.
- **The log may be dragged shut.** Pull the divider above it upwards.

The window fits small screens: it opens no larger than the space the screen
offers, and the buttons and the progress bar always stay put. Which tab was
last open is remembered.

The option defaults are taken from the same `Settings` object the command line
uses, so the interface cannot quietly disagree with the documentation. There is
a test asserting exactly that.

Long operations run on worker threads, so the window stays responsive while
nine thousand files are moved, and closing it waits for the work to finish
rather than killing it.

## Folders your library already has

A library that has grown over years is rarely one flat folder. It holds topic
folders — `Urlaub`, `Hochzeit Meyer` — and folders that already carry a date —
`2019-04-15 Ostern in Tirol`. What should happen to those is a judgement call,
so LR-FolderCraft recognises them, states what it found, and lets you decide.

### What counts as a dated folder

A name that **begins** with a date, optionally followed by descriptive text:

| Name | Recognised as |
| --- | --- |
| `2019-04-15 Ostern in Tirol` | day |
| `2019_06_01 Hochzeit` | day |
| `20190415_Hochzeit` | day |
| `2019.03.10` | day |
| `2019-04` | month |
| `2019 Jahresrueckblick` | year |
| `Urlaub`, `Sommer 2019`, `raw2019` | not a date |

A date in the middle of a name is ignored: guessing there would invent intent.

A dated folder only counts when it is **at least as fine** as the structure
asks for. A folder called `2019` is no answer to a request for day folders, so
it is treated as a topic folder and its photos are sorted properly. A day
folder does satisfy a request for year folders. If the structure has no date
tokens at all, folder dates say nothing and are ignored.

### The four actions

| Action | What it does |
| --- | --- |
| `consolidate` | move the photos up and sort them below the run's anchor |
| `sort-inside` | keep the folder and build the structure *inside* it |
| `resort` | rebuild the folder **where it stands**, below its own parent |
| `refile` | file it into the target structure, but **keep its descriptive text** on the deepest date level |
| `relocate` | carry the folder to the new location **unchanged** — same name, same contents, no sorting |
| `leave` | do not touch the photos in this folder at all — they stay put even when the rest of the library is sorted into a new tree |
| `keep` | a dated folder: leave the photos it correctly describes |

`resort` is the one that needs an example. Given
`raw2026/2026-06-28 Makro Blume im Garten` and the structure
`{yyyy}-{mm}-{dd}/{folder_label}`:

| Action | Result |
| --- | --- |
| `consolidate` | `2026-06-28/Makro Blume im Garten` — pulled out of `raw2026` |
| `sort-inside` | `raw2026/2026-06-28 Makro Blume im Garten/2026-06-28/…` — nested |
| `resort` | `raw2026/2026-06-28/Makro Blume im Garten` — split, in place |
| `refile` | `2026-06-28 Makro Blume im Garten` under the target structure — beside a plain `2026-06-28`, not merged into it |
| `relocate` | `<new root>/raw2026/2026-06-28 Makro Blume im Garten` — carried over as it is |

`relocate` is the one for material that should come along without being
touched: a `_fineart` folder, an `_extern` drop box, a job folder with its own
order. It keeps the folder's whole sub-structure and its path below the source
root, so `_extern/2020/Fest` lands as `_extern/2020/Fest` under the new root.
The run's structure is not rendered for it at all, and the anchor is ignored —
burying the folder one level deeper is not what "move this there" means.

It only does something when the run has somewhere else to put the folder, that
is with a target folder set. Sorting in place leaves a relocated folder exactly
where it is, which `plan` reports as "already in place".

Putting `{folder_label}` in the structure *as well* is redundant, and the
level is left alone rather than carrying the text twice.

`refile` is for a library whose dated folders carry session names. It files the
folder where the structure says, and appends its text to the deepest date
level, so the session keeps its name inside the new tree:

```
mobileRAW/2026-06-28 Makro Blume im Garten/   ->  2026/2026-06/2026-06-28 Makro Blume im Garten/
mobileRAW/(loose photos of 28 June)           ->  2026/2026-06/2026-06-28/
```

The two live **side by side**. Merging them would throw away the only thing
that distinguishes the session, which is why `refile` exists next to
`consolidate` rather than instead of it.

### The three defaults

| Situation | Flag | Default |
| --- | --- | --- |
| A topic subfolder | `--subfolder-action` | `consolidate` |
| A dated folder | `--dated-folder-action` | `keep` |
| A photo in a kept or resorted dated folder whose date does not match | `--mismatch-action` | `move-out` |

With the defaults, `2019-04-15 Ostern in Tirol` keeps its name and its photos,
while a photo in it that was shot on a different day moves to its own date
folder. Topic folders are merged into the shared date structure.

`--mismatch-action leave` matters more than it looks. A shoot that runs past
midnight leaves photos whose own date disagrees with the folder naming the
session. Under `keep` those photos simply stay. Under `resort` they follow the
**folder's** date rather than their own, so the session is rebuilt whole
instead of being torn across two day folders.

### Rules: deciding whole classes of folders at once

Answering one folder at a time does not scale. A grown library has dozens of
folders and perhaps four distinct intentions. `--rule` expresses the
intentions:

```bash
lrfc plan CATALOG -s '{yyyy}-{mm}-{dd}/{folder_label}' \
    --rule '_extern=leave' \
    --rule '_fineart=leave' \
    --rule 'dated+label=resort' \
    --rule 'dated=keep' \
    --rule '*=sort-inside' \
    --mismatch-action leave
```

Rules are **ordered** and the **first match wins**, so put the specific ones
first. A pattern is either a path glob or one of five keywords:

| Pattern | Selects |
| --- | --- |
| `*` | every folder no earlier rule matched |
| `dated` | folders whose name starts with a date |
| `dated+label` | dated folders that also carry descriptive text |
| `dated-only` | dated folders with nothing but the date |
| `plain` | folders without a date in the name |
| `_extern`, `raw20*`, `_in_Arbeit/*` | a folder path or name, `*` and `?` allowed |

A pattern finds its folder **however deep it sits** and covers everything
**below** it, so the single rule `_extern` reaches `_extern`,
`raw2019/_extern`, and `raw2019/_extern/2020/Fest` alike. Writing a slash makes
it a path: `_in_Arbeit/2021` matches that pair of folders, not any `2021`.

`keep` asked of a folder with no date in its name softens to `leave` — the
honest reading of "honour the date in the name" when there is none.

### Precedence

Strongest first:

1. `--folder-action ID=ACTION` — one named catalog folder
2. the first matching `--rule`
3. your answer under `--interactive`
4. the `--subfolder-action` / `--dated-folder-action` default for its kind

A rule **silences the question it already answers**, which is the point: five
rules and `--interactive` will ask only about folders no rule speaks about.

`plan` lists every folder with which rule decided it, so a rule set can be
checked before it is run.

### Deciding one folder at a time

```bash
lrfc folders CATALOG                      # find the folder ids
lrfc plan CATALOG -s day --folder-action 4711=sort-inside
```

`--folder-action ID=ACTION` is repeatable and beats both the rules and the
global defaults.

### Being asked

```bash
lrfc plan CATALOG -s day --interactive
```

Every folder that could reasonably go either way is put to you, with what was
found, how many photos it holds, how many carry a different date, and which
option is the default. Enter accepts the default, so nothing happens by
accident. The anchor folder is never offered: it is the container the run sorts
into, not a subfolder whose fate is in question.

In the TUI the same choice is made by pressing Enter on a row of the folder
table — it cycles that folder's decision and re-plans immediately.

In the graphical interface the rule list is a small table above the folder
table: add, remove and reorder rules there, and the folder table below shows
which rule decided each folder. A decision made by hand in that table still
beats every rule and is marked as yours.

Whatever you choose, `plan` lists every folder it found, what kind it is, what
was decided and whether that came from a default, a rule, an explicit
`--folder-action` or your own answer. The JSON export carries the same under
`folders`.

## Before the first run: the preconditions

Before Apply starts anything, the window states what it actually found about
the library and asks for a deliberate yes:

```
Before this run
  ✓  No Lightroom lock file — the catalog is free.
  ✓  Catalog schema 18.0.0, a version this revision was verified against.
  ✓  All 1 root folder(s) holding files exist on disk (51,049 files).
  ✓  A previous backup of this catalog exists, from 2026-08-23 09:08.

  ☐  I have read this, Lightroom Classic is closed, and I have a backup of my own
```

The tick box has to be ticked before the button becomes usable, so the
acknowledgement cannot be given by reflex — and a finding that **blocks** (a
root folder that does not exist) cannot be acknowledged at all. It is asked
once per catalog per session.

Same information from the command line: `lrfc info CATALOG` reports the schema
version and the root folders, and `lrfc plan` runs the full pre-flight.

## What the tool is

The window opens with the mark, the name and one sentence saying what the
tool does. **Actions → About LR-FolderCraft** gives the three-sentence version: what it
does, the promise that only the folder rows and each file's folder column are
ever written, the revision and build date, and the licence. The purpose of the
tool is also stated in one line at the top of the window, so it is visible
without opening anything.

## Files the catalog does not know

A library worked in for years collects them: an export nobody imported, a
Photoshop round trip, a stale `.xmp` whose raw file was deleted, a stray
`.png`. Lightroom cannot see them, so a reorganised tree still has odds and
ends lying about afterwards.

```bash
lrfc apply CATALOG -s day --collect-orphans
```

The collection folder sits **in the target tree**, beside everything else
the run produced — `_not-in-catalog` by default, `--orphan-folder NAME` to
choose. Every such file is moved into it **keeping the path it came from**, so
nothing collides and the origin stays visible:

```
mobileRAW/raw2021/3Stufig HZ-1239 Kopie.png
  -> RAW/_not-in-catalog/raw2021/3Stufig HZ-1239 Kopie.png
```

Nothing is deleted, the moves are journalled like any other, and undoing the
run puts them back.

**What is never swept:**

| | |
| --- | --- |
| Anything the catalog references | from any root, including files this run is about to move |
| Sidecars of catalogued photos | they belong to their photo and travel with it — recognised from the photo beside them, not from the move, so a second run cannot sweep up what the first one sorted |
| Lightroom's own files | the catalog, its side files, `*.lrdata` previews, `*.lrcat-data` |
| The filesystem's scribbles | `.DS_Store`, `Thumbs.db`, AppleDouble `._X` companions |
| The collection folder itself | and a target tree this run is sorting into |

A target on another drive makes these copies rather than renames, like any
other cross-volume move, and the free-space check counts them.

The sweep is **off by default**: it moves files nobody asked the tool about.
When it is on, `plan` reports how many were found and lists examples, so it is
never a surprise.

### Taking existing day folders along

A library whose dated folders carry session names does not want a rule per
folder. The checkbox **"Take existing day folders into the new structure,
keeping their text"**, above the rule list, gives every dated folder the
`refile` action at once:

```bash
lrfc plan CATALOG -s year/month/day --cumulative-dates --dated-folder-action refile
```

`2026-06-28 Makro Blume im Garten` then keeps its title inside the new tree and
sits beside the plain `2026-06-28` holding that day's other photos. The
checkbox and the *dated folder* box in the options are the same setting, so
they always agree.

Rules still win where they are set — the checkbox is the default underneath
them, not a competitor.

## What a run leaves behind

Everything one run produces goes into a folder **beside the catalog it
changed**:

```
Masterkatalog.Neu/
    Masterkatalog.Neu.lrcat
    LR-FolderCraft/
        2026-08-23_165247/
            run.json        what was done, how much, and whether it was undone
            settings.json   everything the run was told to do, rules included
            journal.jsonl   the machine readable record undo works from
            moves.log       the same thing in prose, for a person
```

This matters most where it is easiest to go wrong: an external drive holding
several libraries. Their journals used to sit together in one configuration
directory under similar names, and reversing the wrong one puts a library back
into a state it was never in. Now each catalog's runs are under that catalog.

The **catalog backup is deliberately not there.** A 700 MB copy beside the
original, on the same drive, survives a mistake but not the drive. It keeps
going to the configuration directory and `run.json` records where. Set `LRFC_BACKUP_DIR` to the catalog folder if portability matters more to
you than surviving a dead disk — or put a `backup_dir` in a saved profile.
There is no `--backup-dir` flag: it was written here for one that never
existed.

If the volume is read-only or full, the run still happens: the records fall
back to the configuration directory and the result says so.

### `lrfc history CATALOG`

Lists what has been done to that catalog, newest first, with the command to
reverse each run that still stands:

```console
$ lrfc history /Volumes/Extreme\ Pro/.../Masterkatalog.Neu.lrcat
2 run(s), newest first:
  2026-08-23 16:52  51,049 file(s)  {yyyy}/{yyyy}-{mm}/{yyyy}-{mm}-{dd}  [can be undone]
    .../LR-FolderCraft/2026-08-23_165247
    undo: lrfc undo .../LR-FolderCraft/2026-08-23_165247/journal.jsonl
  2026-08-23 11:40  51,049 file(s)  {yyyy}/{mm}/{dd}  [undone 2026-08-23 12:45]
    .../LR-FolderCraft/2026-08-23_114055
```

In the window the same list is **Actions → Run history…**, and choosing *Undo*
opens it rather than a file chooser, so the run being reversed is always one of
*this* catalog's.

### A run is undone once

Reversing a run twice would move whatever now sits at those paths, so a run
recorded as undone is refused — `--force` overrides it, and almost never should.

The journal is **kept**, not deleted. After a partly failed undo it is the only
account of what actually moved, and discarding it exactly when it is needed
would be the wrong kind of tidiness. Marking the run is what stops it being
offered again.


## When a run is cut short

A run stages the catalog, moves the files, and commits — in that order. If the
process dies partway, the built-in rollback never gets to run and the library
is left between two states.

The journal recorded every step, so what happened is knowable rather than
guessable:

```console
$ lrfc resume .../LR-FolderCraft/2026-08-23_220136/journal.jsonl
Interrupted before the catalog was committed. The catalog still describes the
old layout, but 23,050 file(s) already sit at their new paths. They belong back.
Put 23,050 file(s) back? [y/N]
```

Which direction "finishing" means is decided by where it stopped, not by a
guess:

| Where it stopped | What that means | What happens |
| --- | --- | --- |
| Before the catalog was committed | SQLite discarded the staged transaction, so the catalog still describes the old layout | the files go back |
| After the commit | catalog and files agree; the run was effectively complete | nothing moves |
| During a reversal | undo restores the catalog last, so it is still describing the new layout | continue with `lrfc undo` |

The third case is safe to simply repeat: a file is moved only while it is still
at the place it is being moved from, so running undo again finishes it.

An interruption can only be acted on **while nothing has happened since**.
Once any later run has moved files, the paths the older one left are occupied
by that run and say nothing about it, so it is marked overtaken and offers
nothing to move. A repair is recorded, so a run settled once is never raised
again.

**A new run is refused while one is unfinished.** Planning on top of a
half-moved library produces a plan for a library that does not exist, and
applying it makes the tangle worse. `lrfc history` marks the run and prints the
command; the window offers to settle it when the catalog is loaded; the text
interface has it on `Ctrl+E`.


## Profiles


Save a way of working once and apply it across libraries:

```bash
lrfc plan CATALOG -s '{camera_slug}/{yyyy}-{mm}-{dd}' --save-profile by-camera
lrfc apply ANOTHER_CATALOG --profile by-camera
lrfc profiles
```

In the window the **Profile** row sits above the tabs, so it is always in
view:

| | |
| --- | --- |
| The dropdown | lists the profiles that exist. With none chosen it reads *(no profile)* and every button but *New…* is greyed out. |
| **New…** | asks for a name and makes a profile out of the options currently set. If the name is taken, it asks before replacing it. |
| **Load** | puts the chosen profile's options into the window, and re-plans at once if a catalog is loaded. |
| **Save** | writes the options currently set back into the **chosen** profile. |
| **Delete** | removes the chosen profile after asking. The options in the window stay as they are. |

Up to r17 there was only a name field with *Load* and *Save*. A profile came
into being by typing a name nobody had used yet and pressing Save — which
nobody could be expected to guess, and which also meant a typo in the name
silently made a second profile. Making one is its own button now.

The terminal interface lists the profiles that exist below its name field, and
has *Delete* beside the other two.

### What a profile holds — and what it does not

A profile holds the **options**: structure, cumulative dates, the three folder
defaults, conflict handling, extension filters, sidecars, ASCII names, the
sweep for files not in the catalog and its folder name, the move log, date
sources, language.

Deliberately **not** included:

| | Why not |
| --- | --- |
| Catalog, target folder, root folder | They belong to a library, not to a way of working |
| The rule list | Rules name folders that exist in one particular library |
| Per-folder decisions | They are catalog folder ids; in the next library they would hit unrelated folders |
| `--ignore-lock`, `--allow-unsupported-catalog`, "no backup" | Escape hatches for one awkward run. Carrying them unnoticed into the next library months later is exactly what a profile must not do |

That is what lets one profile serve several collections. A profile also never
stores `dry_run`, so loading one can never start a live run by accident.
`--config FILE.json` loads settings from a particular file.

## Logging and debugging

Every run writes a log file with a numbered `STEP` trail:

```
2026-08-22 16:26:31,412 | INFO | lrcompanion | STEP 004 | Anchor resolved: ...
2026-08-22 16:26:31,502 | INFO | lrcompanion | STEP 007 | Moved 40 file(s) and 1 sidecar(s)
```

| Flag | Effect |
| --- | --- |
| `--debug` | DEBUG level with file, line and function; every SQL statement |
| `--verbose` | show progress on the console too |
| `--quiet` | console shows errors only |
| `--log-file PATH` | write the log somewhere specific |
| `--log-dir DIR` | choose the directory for the auto-named log |

The log file always records the revision, build date, Python version, platform
and full command line, so a log can be tied to an exact tool revision later.

Attach the log **and** the plan JSON when reporting a problem.

### Undoing a run from the window

The **Undo…** button beside *Apply* — and the same entry in the **Actions**
menu — reverses a completed run. It asks for
the run's journal — the newest is offered first, because it is nearly always
the one meant — states plainly what will happen, and then puts every moved file
back where it was, removes the folders the run created if they are empty, and
restores the catalog from the backup that run made.

Lightroom Classic must be closed for this, exactly as for the run itself.

Runs are undone newest first. Reversing an older run while a newer one still
stands would restore a catalog that does not describe what is on disk; if you
need to go further back, undo each run in turn. `lrfc undo JOURNAL` does the
same thing from the command line.

### What the plan could not decide alone

Both `plan` and the graphical interface list, separately from the counts, every
case the tool decided for you:

```
Needs your answer:
  [EXCEPTION] 12 photo(s) in 1 dated folder(s) whose own date differs from the
              folder name -- often a shoot that ran past midnight
          --mismatch-action = leave
          - raw2026/2026-06-27 Test 150mm Spiegelobjektiv/ (12)
```

Each entry names the option that governs it and what that option is currently
doing, so changing your mind is one flag away.

| Level | Meaning |
| --- | --- |
| `BLOCKS` | the run will not start: a failed pre-flight check, or a file the catalog names that the disk does not have |
| `Warning` | the run will start, but something is not as expected |
| `Exception` | a decision the tool made for you, which a setting can change |
| `Note` | worth knowing, nothing to answer |

In the graphical interface this is a table of its own between the settings and
the folder table. Selecting a row shows which files it concerns.

### The move log, beside the library

An `apply` run leaves a plain text record next to the `.lrcat` file:

```
Lightroom.Kataloge/Masterkatalog.Neu/
    Masterkatalog.Neu.lrcat
    LR-FolderCraft_2026-08-23_143012_Masterkatalog.Neu.log
```

That is not the debug log. The debug log is for diagnosing the tool; this is
for the person who, months later, wonders where a photo went. It lists every
source and target path, the rules that were used, where the catalog backup and
the journal went, and a summary.

| Flag | Effect |
| --- | --- |
| `--no-move-log` | do not write it |
| `--move-log-dir DIR` | write it here instead of beside the catalog |

Writing it can never fail a run. If the directory is not writable — a
read-only volume, a full disk — the run still succeeds and the result carries a
note saying the record could not be written. By the time it is written the
photos are already moved and verified.

Dry runs write no move log: nothing moved.
