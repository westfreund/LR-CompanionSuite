<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/brand/suite-128-light.png">
    <img src="docs/images/brand/suite-128-dark.png" alt="LR-CompanionSuite" width="96" height="96">
  </picture>
</p>

# LR-CompanionSuite

**Five tools that sit beside Adobe Lightroom Classic rather than replacing it.**

[![Revision](https://img.shields.io/badge/revision-r56.0.0-blue)](CHANGELOG.md)
[![Build date](https://img.shields.io/badge/build-2027--01--01-lightgrey)](CHANGELOG.md)
[![Python](https://img.shields.io/badge/python-3.9%2B-blue)](pyproject.toml)
[![License](https://img.shields.io/badge/license-MIT%20OR%20GPL--3.0--or--later-green)](LICENSE)

🌐 **[Website](https://andy-freund.gitlab.io/LR-CompanionSuite/)** · 🇩🇪 [Diese Seite auf Deutsch](README.de.md) · 📚 [Full documentation](docs/) · [Dokumentation auf Deutsch](docs/de/)

<sub>Home is [GitLab](https://gitlab.com/andy-freund/LR-CompanionSuite) — issues and merge requests belong there. GitHub carries a read-only mirror.</sub>

---

| | | |
| :---: | --- | --- |
| <img src="docs/images/brand/logo-64-dark.png" width="48" alt=""> | **LR-FolderCraft** · `lrfc` | Reorganise the folder tree — files and catalog together, so nothing is lost and every run can be taken back. |
| <img src="docs/images/brand/metasearch-64-dark.png" width="48" alt=""> | **LR-MetaSearch** · `lrms` | Search across every library you own, find what is held twice, and build catalogs out of a selection. Reads only. |
| <img src="docs/images/brand/linkrepair-64-dark.png" width="48" alt=""> | **LR-LinkRepair** · `lrlink` | Mend catalog links that lead nowhere after a drive was renamed or a library moved — never without proof, never on a drive marked as a backup. |
| <img src="docs/images/brand/checkversion-64-dark.png" width="48" alt=""> | **LR-CheckVersion** · `lrcheck` | What state every library is in — photographs, folders, flags, stars and colours — and which are behind the version Lightroom writes today. Reads only; the upgrading stays your confirmation in Lightroom. |
| <img src="docs/images/brand/keywordcraft-64-dark.png" width="48" alt=""> | **LR-KeywordCraft** · `lrkey` | Turn what the folder names already say — text, date, year, month, library — into keywords on the photographs. Corrects them, too; every run can be taken back. |

`lrcs` opens a launcher that offers all five. Clicking anywhere on a tile
starts its tool.

---

# LR-FolderCraft

**Reorganise Adobe Lightroom Classic folder trees — without losing the catalog connection.**

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/before-after-en-dark.svg">
    <img src="docs/images/before-after-en-light.svg" alt="Before: five year folders. After: one folder per day, every catalog link intact." width="940">
  </picture>
</p>

## The problem

Your Lightroom library grew into a handful of year folders, each holding many
thousands of photos. You would like day folders — or camera folders, or ISO
week folders — but moving files in Finder or Explorer breaks every catalog
reference, and moving ten thousand photos inside Lightroom's Folders panel by
hand is not a plan.

## What this does

LR-FolderCraft moves the files **and** rewrites the catalog in one transaction,
so nothing is lost:

- ✅ develop settings and the full history
- ✅ virtual copies (they follow their master automatically)
- ✅ collections, keywords, flags, ratings, colour labels
- ✅ stacks, previews, smart previews
- ✅ XMP sidecar files, which travel with their photo

Only two things in the catalog ever change: new rows in `AgLibraryFolder`, and
`AgLibraryFile.folder` pointing somewhere else. Photo rows are never touched —
which is exactly why nothing about your edits can get lost.

![LR-FolderCraft](docs/images/gui-en.png)

<details><summary>…and the same thing in the terminal</summary>

![LR-FolderCraft TUI](docs/images/tui-en.svg)

</details>

## Quick start

```bash
git clone https://gitlab.com/andy-freund/LR-CompanionSuite.git
cd LR-CompanionSuite
./install/install-macos.sh              # macOS and Linux
# Windows: powershell -ExecutionPolicy Bypass -File .\install\install-windows.ps1
```

Then, **with Lightroom Classic closed**:

```bash
lrfc info  /Volumes/Photos/2019/2019.lrcat        # inspect, read only
lrfc plan  /Volumes/Photos/2019/2019.lrcat -s day # see exactly what would happen
lrfc apply /Volumes/Photos/2019/2019.lrcat -s day # do it
```

Or use one of the interfaces:

```bash
lrfc gui   # graphical, needs the gui extra
lrfc tui   # text, in the terminal
```

`plan` never writes anything. Read its output, then run `apply`.

The windows open in *Turquoise, dark*; **Actions → Colours** offers six more
schemes, the system colours among them. The choice holds for the whole suite
and can also be set with `lrcs --colours <name>`.

## Folder structures

A structure is a list of levels; each level is a template. Fourteen presets ship
with the tool:

| Preset | Result |
| --- | --- |
| `day` | `2019-01-03` |
| `year/day` | `2019/2019-01-03` |
| `year/month/day` | `2019/01/03` |
| `year/week` | `2019/W01` |
| `iso-week` | `2019-W01` |
| `camera/day` | `canon-eos-70d/2019-01-03` |
| `day/camera` | `2019-01-03/canon-eos-70d` |
| `camera/year/month/day` | `canon-eos-70d/2019/01/03` |
| `year/quarter/month` | `2019/Q1/01` |
| `year/month-name` | `2019/01 January` |

Run `lrfc presets` for the full list, `lrfc tokens` for every placeholder.

**Folders you already have** — topic folders like `Urlaub` and dated ones like
`2019-04-15 Ostern in Tirol` are recognised and, by default, dated folders keep
their name and their photos. `--interactive` asks you about each folder;
`--subfolder-action`, `--dated-folder-action` and `--folder-action ID=ACTION`
set it without being asked. See [usage.md](docs/en/04-usage.md).

Any combination works — separate levels with `/`:

```bash
lrfc plan CATALOG -s '{camera_slug}/{iso_year}-W{iso_week}'
lrfc plan CATALOG -s '{yyyy}/{mm} {month_name}/{dd} {weekday_short}'
```

Available placeholders include `{yyyy} {yy} {mm} {m} {dd} {d} {hh} {mi}
{month_name} {month_short} {quarter} {iso_week} {iso_year} {weekday}
{weekday_short} {doy} {camera} {camera_slug} {camera_sn} {lens} {lens_slug}
{format} {ext} {orig_folder}`.

## Safety

This tool edits your catalog database. It is built so that a failure cannot
leave you with a half-sorted library:

1. **Pre-flight checks** — Lightroom closed, write permissions, free space.
2. **Verified backup** — the catalog is copied and the copy is SHA-256 checked
   before anything else happens.
3. **Staged transaction** — all catalog changes are prepared but not committed.
4. **Journalled moves** — every file move is written to a journal, flushed and
   fsynced, *before* it is attempted.
5. **Commit last** — the catalog is only committed once every file has arrived.
6. **Automatic rollback** — if any move fails, the catalog transaction is
   discarded and the already-moved files are put back.
7. **Verification** — afterwards, every catalog path is checked against disk.

`lrfc undo JOURNAL` reverses a completed run.

Existing files are never overwritten. A name collision is resolved by renaming
(and the catalog is updated to match), or you can choose `--conflict skip`.

**Always keep an independent backup anyway.** See [docs/en/06-safety.md](docs/en/06-safety.md).

---

# LR-MetaSearch

**Search across every Lightroom Classic library you own — even the ones whose
drive is in a cupboard.**

Anyone who has worked with several catalogs over the years ends up with a
question none of them can answer: *which library is this photograph actually
in?* LR-MetaSearch answers it, and then tells you which drive to connect.

![LR-MetaSearch](docs/images/metasearch-en.png)

```bash
lrms scan                                  # read every library it can reach
lrms find --keyword Wedding --min-rating 4 # search across all of them
lrms duplicates                            # what is held more than once
lrms export --keyword "Best of" --to ~/Desktop/Selection
lrms gui                                   # or the window
```

**It only reads.** No catalog is opened for writing and no image file is
touched; a test compares the catalog's bytes before and after every scan. The
one thing it ever writes a catalog into is a *copy* it made itself.

Against the collection it was built on: **47 libraries, 183,407 photographs,
1,054 keywords, read in 26 seconds** — without opening a single image file,
because Lightroom already harvested the EXIF at import.

- Copies and backups of catalogs are **recognised and counted once**, by the
  overlap of their photo UUIDs rather than by their names.
- A drive is identified by its **VolumeUUID**, not by a name two drives can
  share — and a drive that comes back at a different mount point is found again
  from that id, without reading a single catalog. `lrms drives` says what is
  attached, what moved and what nobody has read in yet.
- Duplicate files are found from the catalogs alone, so it works with the drive
  disconnected. Visual similarity is deliberately not offered —
  [the documentation says why](docs/en/15-index.md).
- Export copies each library and reduces the copy, so everything that survives
  was written by Lightroom itself — each copy named so it cannot be taken for
  the library it came from. A last, optional step puts the copies into **one**
  catalog, so Lightroom has one to open instead of several to import; it is
  built only from the copies and is never handed over unless it passes its
  checks. Only one library's masking store can come along, so it is the one
  the merged photographs actually need — and any photograph whose mask data stays behind is named, in the window and in a CSV beside the result — together
  with how Lightroom computes them again (*Update AI Settings*, ⌥⌘U). The
  reduced copies sit in `Auswahl-Bibliotheken/`, one level below the result.
- Search by keyword, camera, lens, library, drive, folder name, part of a file
  name, extension, format, ISO, focal length, aperture, capture date, year,
  month, rating, colour label, GPS presence and originals/copies, in any
  combination.
- **Lightroom's own decisions are criteria too**: the flag (picked, unflagged,
  rejected), whether a photograph was ever developed, and the keyword
  hierarchy as a tree — choose a branch and everything below it is found.
- **What was done to a photograph**: which masks — AI subject, sky, background,
  people, object, brush, gradients, or none — and which other edits: retouched,
  cropped, black and white. Read from the develop settings, checked against real
  libraries.
- **Every field offers what is actually there.** A "…" button beside each
  criterion lists the values the libraries hold, with how many photographs
  carry each, and boxes to tick. The counts are taken under the criteria
  already set, so choosing a camera changes what the year list says — a number
  beside a value is a promise that it leads somewhere. The same lists on the
  command line: `lrms values camera`, `lrms find --is camera=X100VI`.
- **Four ways to keep the index current** — refresh everything, catch up only
  the libraries left behind, rebuild, or discard — none of which needs a folder
  to be chosen, because the index records where every library was. Marks and
  groups survive a re-read; a library whose drive is in a cupboard is named,
  never dropped.
- **Named profiles** bundle which folders to scan, the search criteria and
  the export target under a name — load one on the Settings tab, the first
  tab there is, before doing anything else. A finished export offers to keep
  the settings that produced it, into that profile or as a new one.
- **A right click reaches the thing itself.** Wherever a library, a folder or
  a photograph is shown — here and in the three other tools —
  the menu opens the library in Lightroom, shows it in the Finder or
  Explorer, or copies its path. A library whose drive is in a cupboard says
  so instead of failing.

[**Full documentation →**](docs/en/15-index.md)

---

# LR-LinkRepair

**Mend catalog links that lead nowhere — never without proof, never on a drive marked as a backup.**

A catalog remembers where its photographs are as an absolute path. Rename or
replace a drive, or move the library, and that path leads nowhere: Lightroom
reports every photograph in it as missing. By hand this is *Find Missing
Folder*, once per root folder, repeated across every library on a drive.

```bash
lrlink drives                    # every drive the index knows, backups marked
lrlink plan  --drive <identity>  # see what would be repointed -- nothing is touched
lrlink apply --drive <identity>  # repoint what was proven, backed up first
lrlink undo  <journal-file>      # and take it back if you want to
```

- **Never without proof.** A candidate is only proposed once photographs the
  catalog names are proven to be there — the same proof LR-MetaSearch's export
  already uses for the copies it makes.
- **Never on a backup drive.** `lrlink mark-backup` records that a drive is a
  backup target, and `plan`/`apply` then leave it alone entirely: a backup
  catalog pointing at its source drive is correct as it is.
- **Reversible.** Exactly one column changes per root folder
  (`AgLibraryRootFolder.absolutePath`). The catalog is backed up and verified
  first, every action is journalled before it is attempted, and `lrlink undo`
  reverses a completed run.
- Reads the same drive-and-library index `lrms scan` already builds — run that
  first.

[**Read more →**](docs/en/13-open-issues.md#o-34-lr-linkrepair-mending-links-that-lead-nowhere)

# LR-CheckVersion

**What state every library is in — and which are behind.**

Lightroom upgrades a catalog the first time it opens it. A library not opened
since stays where it was: the collection this was built against stood at
**three** different versions — and two catalogs at different versions cannot
be merged, because columns are matched by name and whatever a newer schema
holds and an older one lacks would be dropped in silence.

```bash
lrcheck report --statistics      # versions, flags, stars, colours
lrcheck report --health          # missing files, duplicate names, odd dates
lrcheck upgrade                  # walk the outdated ones through Lightroom
```

- Per library: photographs, folders, virtual copies, picked / rejected /
  unflagged, edited, star ratings 0 to 5, colour labels.
- And what else is worth knowing: a drive not attached, a catalog Lightroom
  has open, unwritten changes beside it, masking data. Flags that have not
  been read yet are reported as *not known*, never as nought.
- **Health checks** on request: root folders that are not attached, files not
  where the catalog says, photos whose folder is gone, duplicate names inside
  one folder, capture times in the future or missing altogether, folders
  holding nothing. A drive in a cupboard is told apart from lost files, because
  "attach the drive" is a different answer. Counts rather than lists — *which*
  photographs is what LR-MetaSearch is for.
- Reads from LR-MetaSearch's index, or from a drive the index has never seen.
- **Reads only.** Its one action hands a library to Lightroom so *you* confirm
  the upgrade — Lightroom Classic offers no way to do that from a script, and
  clicking its dialog by position would break silently against a real library.

There is a tab of the same name in LR-MetaSearch.

# LR-KeywordCraft

![The LR-KeywordCraft window](docs/images/keywordcraft-en.png)

**What the folder names already say, as keywords on the photographs.**

`2026-11/2026-11-20 Bilderschule` in the library `Fujifilm` becomes the keywords
`Bilderschule`, `2026-11-20`, `2026`, `November` and `Fujifilm`, on every
photograph of the folder that lacks them. Names that deserve a second look first, slips and
long ones, are pointed out with a proposal. A folder can be renamed here as well, on the
disk and in the library together.

```bash
lrkey folders CATALOG                    # the library's folders
lrkey plan    CATALOG --folder 2026-11   # which keywords are missing where
lrkey apply   CATALOG --folder 2026-11   # add them, backed up first
lrkey undo    JOURNAL                    # take exactly those off again
```

- **Adds, and corrects on request.** It points out keywords that look wrong, and renames or
  merges them when you say so. No image file is touched.
- **A preview first**, in the window with a tick beside every keyword.
- **Refuses** a library that Lightroom has open, that was not closed cleanly,
  or that is behind Lightroom's current version.
- **Taking a run back** leaves alone whatever was done in Lightroom since.

[**Read more →**](docs/en/16-keywords.md)

---

## Requirements

- Python 3.9 or newer (macOS ships with a suitable one)
- Adobe Lightroom Classic catalog, schema version 11.x–19.x
  (verified against 18.0.0 / Lightroom Classic 14)
- Lightroom Classic **closed** while the tool runs

The command line needs nothing but the standard library. `lrfc tui` adds
[Textual](https://textual.textualize.io/), `lrfc gui` adds
[PySide6](https://doc.qt.io/qtforpython/) -- each an optional extra.

## Documentation

| | English | Deutsch |
| --- | --- | --- |
| Overview | [docs/en/01-index.md](docs/en/01-index.md) | [docs/de/01-index.md](docs/de/01-index.md) |
| Installation | [installation.md](docs/en/02-installation.md) | [installation.md](docs/de/02-installation.md) |
| Usage | [usage.md](docs/en/04-usage.md) | [bedienung.md](docs/de/04-bedienung.md) |
| Structures & tokens | [structures.md](docs/en/05-structures.md) | [strukturen.md](docs/de/05-strukturen.md) |
| How it works | [how-it-works.md](docs/en/08-how-it-works.md) | [funktionsweise.md](docs/de/08-funktionsweise.md) |
| Safety & recovery | [safety.md](docs/en/06-safety.md) | [sicherheit.md](docs/de/06-sicherheit.md) |
| Architecture | [architecture.md](docs/en/09-architecture.md) | [architektur.md](docs/de/09-architektur.md) |
| Development | [development.md](docs/en/10-development.md) | [entwicklung.md](docs/de/10-entwicklung.md) |
| Versioning | [versioning.md](docs/en/11-versioning.md) | [versionierung.md](docs/de/11-versionierung.md) |
| FAQ | [faq.md](docs/en/07-faq.md) | [faq.md](docs/de/07-faq.md) |
| Open issues | [open-issues.md](docs/en/13-open-issues.md) | [offene-punkte.md](docs/de/13-offene-punkte.md) |
| Prompts | [prompts.md](docs/en/14-prompts.md) | [prompts.md](docs/de/14-prompts.md) |

## License

Dual licensed: **MIT OR GPL-3.0-or-later**. Choose whichever fits your use.
See [LICENSE](LICENSE), [LICENSE-MIT](LICENSE-MIT), [LICENSE-GPL-3.0](LICENSE-GPL-3.0).

## Disclaimer

Provided without any warranty. Adobe, Lightroom and Lightroom Classic are
trademarks of Adobe Inc. This project is not affiliated with, endorsed by or
supported by Adobe Inc.
