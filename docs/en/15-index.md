# LR-MetaSearch — the index across every library

**Revision r52.0.0 · Build date 2027-01-01**

Anyone who has worked with several Lightroom catalogs over the years ends up
with a question none of them can answer: *which library is this photograph
actually in?* The index answers it — even with the drive in a cupboard. It then
tells you **which** drive to connect.

> **The index only reads.** No catalog is opened for writing, no image file is
> touched. The only thing written is the index file itself — and, on export, a
> *copy* the tool made first. A test compares the catalog's bytes before and
> after every scan.

## In three commands

```bash
lrms scan                            # read every library it can reach
lrms status                          # what the index holds
lrms find --keyword Wedding --min-rating 4
```

## `lrms scan` — reading libraries in

```bash
lrms scan                            # looks in ~/Pictures and under /Volumes
lrms scan "/Volumes/Photos" ~/Pictures   # or in the places you name
lrms scan --index ~/my-index.db      # a different index file
```

Recorded per photograph: **catalog name, folder, file name, the keywords
assigned in the catalog** and the **EXIF data** — camera, lens, ISO, focal
length, aperture, shutter speed, pixel dimensions, rating, colour label and,
where there is one, the geographic position.

None of it requires opening an image file: Lightroom harvested these when the
photographs were imported and keeps them in the catalog. Aperture and shutter
speed are stored there in APEX and are converted to f-numbers and seconds as
they are read.

A catalog Lightroom currently has open is **reported and skipped** rather than
read behind its back. With `--include-locked` it is read anyway; what comes out
may then be out of date.

### Keeping it current

![The Libraries tab](../images/metasearch-en-libraries.png)

The index records where every library was when it read it, so bringing it up
to date needs no folder to be chosen again:

```bash
lrms refresh                     # read every known library again
lrms refresh --stale-only        # only those behind what this revision reads
lrms rebuild                     # empty it and read every known library again
lrms rebuild --discard --yes     # empty it completely, curation included
```

In the window the same four sit on the Libraries tab: **Refresh everything**,
**Catch up the old ones**, **Rebuild…** and **Discard everything…**. The last
two ask first, and `--discard` refuses without `--yes`.

| | What it does | What it costs |
| --- | --- | --- |
| Refresh everything | Re-reads every known library | nothing |
| Catch up the old ones | Only those read before this revision knew what it knows | nothing |
| Rebuild | Empties the index, reads every known library again | a library whose drive is absent drops out until scanned again |
| Discard everything | Empties it completely | marks, groups and saved searches too — cannot be undone |

**A drive in a cupboard is not a failure.** A library that cannot be reached is
named and left exactly as it was; dropping it would destroy the one thing the
index is for.

**Marks and groups survive.** They are written down against the photographs'
own Lightroom UUIDs before a library is re-read and re-attached afterwards.
What cannot be placed — because that drive was not attached — waits until it
can be, rather than being thrown away.

### Several drives, one index

The index spans drives on purpose. The question it exists to answer — *where is
this photograph?* — is asked while the drive is in a cupboard, so a library
whose drive is absent is **kept and marked**, never dropped, and there is one
index rather than one per drive. One index per drive would only ever be able to
search what is plugged in, which is what Lightroom already does.

The drive is still the key inside it. Every library hangs on the drive's own
identity — `VolumeUUID` on macOS, the volume serial number on Windows, the
filesystem UUID on Linux — not on its name, because two disks called "Backup"
are a matter of time. And each catalog's path is stored **below the mount
point**, so it survives being mounted somewhere else.

```bash
lrms drives          # what is attached, what moved, what nobody has read yet
lrms drives --mend   # point the index at where the drives actually are
```

```
  + Extreme Pro              /Volumes/Extreme Pro
  ~ Archiv 2024              /Volumes/Archiv 2024 1   was: Archiv 2024 /Volumes/Archiv 2024
  ? Neue Platte              /Volumes/Neu             not read in yet
  - Reise 2019               not attached, last seen 2026-08-30
```

- **Attached and known** (`+`) — nothing to do.
- **Moved or renamed** (`~`) — macOS mounts a second disk of the same name at
  `/Volumes/Name 1`, and until r39.0.0 every library on it then looked as
  though it had vanished. The libraries are found again from the drive's id and
  the stored path below the mount point, **without reading a single catalog** —
  and only where the file is really there. Where the *photographs* are is a
  different question with a different answer: that is the catalog's own claim,
  mended on evidence by the export's relinking, never by arithmetic.
- **Never read in** (`?`) — offered, never done by itself.
- **Not attached** (`-`) — not a fault. That is what the index is for.

The window does the same on the Libraries tab: it checks when it opens, mends
what moved by itself, and says the rest in a line beside the drive list.
**Check drives** does it again and offers to read in a drive the index has
never seen. Reading in is a decision; mending is not, so only one of them asks.

### Folders a scan walks past

Lightroom's own working directories, always — a previews bundle holds no
catalogs and costs minutes to walk.

And **folders this tool has written an export into**. Each export leaves a
`.lr-companion-export` file in its target folder, and a scan that meets one
turns round. Without it the reduced copies come into the index as libraries in
their own right, beside the libraries they were made from: every photograph is
then found twice — 83 became 164 — and the next export tries to reduce its own
output back into the folder it is in. The marker is written before the first
copy, so an interrupted export still leaves a folder a scan walks past.
Delete the file and the folder is scanned like any other; the tool never
decides a folder is off limits for ever.

Beyond that, **your own exclusions**, kept in the profile beside the library
folders: a folder picked by name, or a pattern such as `_TEST` or `*-Auswahl`.

```bash
lrms scan /Volumes/Photos --exclude /Volumes/Photos/_TEST --exclude "*-Auswahl"
```

### Taking a library back out

An index that can take a library in but not let it go turns every mistake into
a permanent one:

```bash
lrms status                     # the names, as the index holds them
lrms forget "Zoa-Auswahl"       # one, by name
lrms forget --exports           # every export copy the index swallowed
```

In the window they are two buttons under the library list. **No file is
touched** — only the index forgets, and reading the library in again brings it
back, marks and groups included.

### Where the index file lives

Beside the profiles in the configuration directory by default. Since r46.0.0 it
can be kept somewhere else for good, and every tool in the suite follows:

- **In the window:** *Change place …* beside the index file on the Libraries
  tab. *Standard place* appears once the index is elsewhere, and leads back.
- **On the command line:**

```bash
lrms location                        # where it is, and what it holds
lrms location --copy-to ~/Backed-up  # copy it there, use it from now on
lrms location --use FILE             # use an index that already exists
lrms location --standard             # back to the standard place
```

**The index is copied, never moved.** The copy is checked before anything is
switched over, and the old file stays where it is. If the folder already holds
an index, the window shows what both contain and asks which one should count;
one that is replaced is kept under a dated name.

**On an external drive, the index is there only while the drive is attached** —
which costs it its main purpose, answering while the drives are in a cupboard.
If it is missing, the suite says so and does not start an empty one in its
place: marks, groups and saved searches exist nowhere else.

`--index PATH` still names another file for a single command.
Windows that are already open keep the index they started with.

### Copies and backups are not counted twice

This was the hardest requirement. A catalog Lightroom rewrote as
`…-v13-3.lrcat` during a version upgrade, and the version sitting in an
`_Archive` folder beside it, are **the same library** — counting both doubles
every answer.

They are recognised by the **UUIDs of their photographs**: Lightroom gives each
photograph one, and a copy carries the same ones. The comparison is not for
equality but for **overlap** — a copy and its original drift apart. In the
collection this was developed against, two versions of one library differed by
two photographs out of 3,296; asking whether they were identical would have
called them unrelated.

The sample is drawn in **insertion order**, not UUID order: photographs added
after the copy was taken otherwise scatter randomly through the sample, and
whether a grown copy is still recognised comes down to luck.

**One of a group counts; the others are recorded, not deleted.** Which one is
the valid one is your decision. The ones judged to be copies appear under
`index status --all` with a `=` in front.

## `lrms status` — what is in it

```
  47 catalogs, 183,407 photographs, 1,054 keywords, 1 drives, 6 known copies, 339 with AI-based masks

Drives:
  * G-DRIVE PROJECT          certain      722276AB-A223-4A2C-B68C-8A5E1D7CACEA
  * attached right now
```

**Certain** means the operating system gave up an identifier for the volume —
on macOS the `VolumeUUID`, on Windows the volume serial number, on Linux the
filesystem UUID. It survives renaming the drive. Where it says **guessed**,
none was to be had, and the index falls back to a fingerprint of name,
filesystem and size. That is weaker, which is why it says so.

The index is a **snapshot**. Each catalog carries the moment it was last read.

## `lrms find` — searching

```bash
lrms find --keyword Wedding --keyword Berlin      # both must apply
lrms find --any-keyword Anna --any-keyword Ben    # one is enough
lrms find --camera "EOS R5" --since 2024-01-01 --min-rating 3
lrms find --text IMG_0042                         # file name or folder
lrms find --with-gps --ext cr3 --limit 200
lrms find --keyword Wedding --paths               # paths only, one per line
```

| Criterion | What it does |
| --- | --- |
| `--keyword` | repeatable; **all** must apply |
| `--any-keyword` | repeatable; **one** is enough |
| `--text` | file name or folder contains this |
| `--camera`, `--lens` | camera or lens name contains this |
| `--catalog` | only libraries whose name contains this |
| `--ext` | file extension, e.g. `cr3` |
| `--since`, `--until` | capture date, `YYYY-MM-DD`, inclusive |
| `--min-rating` | at least this many stars |
| `--with-gps` | only photographs with a position |
| `--include-copies` | count virtual copies too |
| `--min-iso`, `--max-iso` | ISO at least / at most this |
| `--min-focal`, `--max-focal` | focal length in mm, at least / at most |
| `--only-copies` | virtual copies *instead of* the originals |
| `--include-superseded` | also search libraries the scan judged to be copies of another |
| `--has-ai-masks` | only photographs with an AI-based mask (Select Sky/Subject, Denoise) |
| `--has-masks` | only photographs with any local adjustment mask |
| `--group NAME` | every photograph in this saved group, in addition to the above |
| `--id` | an explicit index row id, repeatable; combines with everything above |

A `!` in front of a hit means the drive is not attached at the moment. The
entry is still right — it tells you where to look.

`--group`/`--id` also reach `export`, so a saved group turns into a new
library in one step: `lrms export --group "Iceland 2024" --to ~/Desktop/Iceland`,
no need to print its ids with `group-show` and retype them.

`lrms keywords` lists every keyword with its count, `--cameras` every
camera.

## `lrms values` — choosing instead of typing

Every criterion above can be filled from what the libraries actually hold,
rather than typed and hoped for. `lrms values FIELD` prints the values, with
how many photographs carry each:

```bash
lrms values camera                       # every camera, commonest first
lrms values folder_part --like 2024      # folder names containing "2024"
lrms values year --is camera=X100VI      # the years *that* camera shot in
```

The fields are: `keyword`, `keyword_path`, `mark`, `camera`, `lens`,
`catalog`, `volume`, `extension`, `format`, `folder`, `folder_part`,
`name_part`, `year`, `month`, `rating`, `color`, `pick`, `edited`, `iso`,
`focal_length`, `aperture`. `lrms values` with no field names them.

Two of them are worked out rather than looked up:

- **`folder_part`** is one name between two separators, at any depth. A
  photograph in `/Volumes/LR/2024/Weddings/RAW/` is counted for `2024`, for
  `Weddings` and for `RAW`, so asking for `RAW` finds everything below any
  folder of that name — and not `RAW-Archiv`, which is a different name.
- **`name_part`** is a run of letters in the file name, two or more. `DSC_4711`
  offers `DSC`; the digits are what make each name unique and are the one thing
  nobody wants to pick from a list.

`iso`, `focal_length` and `aperture` come as steps rather than single values —
ISO in doubling stops, focal length by way of seeing, aperture by whole stop.

Three of them are what **Lightroom decided** about the photograph:

- **`pick`** is the flag: `picked`, `unflagged` or `rejected`. On a large
  library this is usually the fastest way to shrink a search — in the
  collection this was built against, two photographs in three are rejects.
- **`edited`** is `edited` or `untouched`: whether the photograph was ever
  developed.
- **`keyword_path`** is the keyword hierarchy, written `Nature|Animals|Bird`.
  Choosing a branch finds everything below it, so `--is keyword_path=Nature`
  finds the bird. The number beside a branch counts *photographs*: one
  photograph filed under two keywords of the same branch is one photograph.

```bash
lrms find --is pick=picked --is edited=edited        # the keepers, developed
lrms find --is keyword_path=Nature --is rating=5
```

> **These three need the libraries read in again.** They are not in an index
> built before r29.0.0, and a library that has not been read since knows none
> of them. `lrms status`, the window and the terminal all say how many
> libraries that applies to. Run `lrms scan` with the drives attached.



**Searching by what was picked** uses `--is FIELD=VALUE`, repeatable:

```bash
lrms find --is camera=X100VI --is year=2026        # this camera, that year
lrms find --is year=2025 --is year=2026            # either year
lrms find --is folder_part=Weddings --is rating=5
```

The same field twice means **either** of them; two different fields mean
**both**. A picked value matches exactly, where `--camera` matches a fragment:
the value came out of the index, so there is nothing left to guess.

**Counted under what is already set.** `lrms values year --is camera=X100VI`
answers for that camera alone. A field never counts against itself — asking for
cameras while a camera is picked still lists them all, or the one picked could
not be compared with what it was picked over.

## Masks and edits — what was done to a photograph

Two lists beside Flag / Edited on the Search tab, and two fields on the command
line: **which masks** a photograph carries, and **which other edits**.

| Masks | | Edits | |
| --- | --- | --- | --- |
| AI: Subject | Select Subject | Retouched | content-aware remove, heal, clone |
| AI: Sky | Select Sky, and Landscape → Sky | Cropped | smaller than the file, by more than a pixel |
| AI: Background | Select Background | Black and white | Lightroom's own switch |
| AI: People | Select People, and its parts | Point colour | |
| AI: Object | Select Object | HDR | edited in HDR mode |
| AI: Landscape | Landscape → vegetation and the like | | |
| Brush · Linear gradient · Radial gradient | | | |
| Other mask | range, depth and anything else | | |
| **No mask** | read, and none found | | |

A photograph can carry several at once and counts once under each. Within one
list the ticks are alternatives — *Sky* and *Subject* finds a photograph with
either — and between lists they all have to hold, as everywhere else.

**No mask** is there on purpose. It is the answer to "which of these need
nothing done after a merge?" (see O-40): only the **AI** kinds keep data
beside the catalog, in `.lrcat-data`, and where it stays behind Lightroom has
to compute it again (see *Getting AI masks back in Lightroom*). A brush, gradient or radial mask lives in
the develop settings and always travels with the photograph.

```bash
lrms values mask                              # what there is, and how often
lrms find --is mask=ai_sky --is mask=ai_subject
lrms find --is mask=none --is color=Lila      # lila, and nothing to recompute
lrms find --is edit=retouch
```

**How it is read, and how it was checked.** Nothing in `.lrcat-data` is
opened. Lightroom keeps a photograph's masks in plain text in the develop
settings — each mask with a `What` (`Mask/Image`, `Mask/Paint`, …), a
`MaskSubType` and, for the categories, a `MaskSubCategoryID`. What those numbers
mean was established against Andreas's own nine libraries, using the names
Lightroom gives a mask it makes itself as evidence: every `MaskSubType 2` was
called *Himmel*, every `1` *Motiv*, every `0` without a category *Objekt*, and
so on. The names are not what decides — a mask can be renamed — the numbers
are. A kind nobody has used yet lands under *AI: other* rather than being
guessed at. The other edits come from Lightroom's own columns; `hasRetouch`
turned out to be a string of flags rather than a yes or no, and a crop has no
flag at all and is read from the dimensions.

**An index read before r41.0.0 does not know any of this yet.** Its photographs
are left out of both lists rather than counted as having no mask, and the
window says so when a list is opened. **Catch up the old ones** on the Libraries
tab reads them again; on nine libraries and 40,000 photographs that took four
seconds.

## Curating: marks, saved filter sets, free groups

A search answers a question; curating remembers the answer. All three of the
following live in the index file alone — nothing is written to a catalog, and
none of it needs Lightroom running.

```bash
lrms mark --label pick --keyword Wedding --min-rating 4   # attach a label
lrms mark --label pick --id 1042 --id 1077                # or by row id
lrms unmark --label pick --id 1042                        # take it back off
lrms marks                                                 # every label, with counts
```

A label is just a word you choose — `pick`, `reject`, `for-print`, whatever the
work calls for. A photograph can carry several. `--mark LABEL` on `find` or
`export` then searches by it like any other criterion.

```bash
lrms set-save "best-2024" --keyword Wedding --min-rating 4  # keep a search
lrms find --set best-2024                                   # run it again
lrms set-list                                                # every saved set
lrms set-delete best-2024
```

A saved set is the criteria, not the results — run it again after `lrms scan`
and it sees what changed. `--overwrite` replaces one that already exists;
without it, saving under a name in use is refused rather than silently
overwritten.

```bash
lrms group-add "Iceland 2024" --keyword Iceland --camera "EOS R5"
lrms group-add "Iceland 2024" --id 2201                     # add more, by id
lrms group-remove "Iceland 2024" --id 2201
lrms group-list                                              # every group
lrms group-show "Iceland 2024"                                # its photographs
lrms group-delete "Iceland 2024"                              # the group, not the photos
```

A group is a free-form list of photographs kept under a name — independent of
Lightroom's own stacks and collections, and able to span every catalog the
index knows. `group-add`/`group-remove` accept the same `--id` and filter
flags as `mark`, so a group can be built from a search, from explicit ids, or
both at once.

`lrms export` accepts `--mark`, `--set`, `--group` and `--id` exactly as
`find` does, so a marked selection, a saved search or a named group turns
into a Lightroom catalog the same way any other search result can --
`lrms export --group "Iceland 2024" --to ~/Desktop/Iceland` is the whole
command, no need to print the group's ids with `group-show` first.

Both the window and the terminal interface (`lrms tui`, see below) show
marks, sets and groups too. Whether a photograph carries an
AI-based edit (Select Sky, Select Subject, Denoise) can be searched for with
`--has-ai-masks` (see `find`, above); what the mask itself contains stays
unopened — see O-36 in [13-open-issues.md](13-open-issues.md).

## `lrms duplicates` — the same file more than once

```bash
lrms duplicates                       # the totals and the first groups
lrms duplicates --across-catalogs     # only what spans libraries
lrms duplicates --near                # bursts and brackets
```

Two questions that look alike and are not:

**Sameness** is answerable from the catalogs alone: capture time, camera, file
name and pixel dimensions together. Any one of them repeats within a library;
all four together do not, unless it really is the same photograph. It works
with the drive disconnected.

**Nearness** — a burst, a bracket, a raw beside its JPEG — is also answerable
from the catalog, because such photographs differ in ways it records.

**What is not here is visual similarity.** Telling two different frames apart
by what they show needs the pixels, and reading the pixels of a raw file needs
a decoder this tool does not ship. Better to state the limit than to offer a
weak version of it under a name that promises more.

Virtual copies are **not** counted as duplicates — they share their file with
their master, and otherwise every edit would be a duplicate.

The command **changes nothing**. It is a report.

## `lrms export` — a catalog out of a search

```bash
lrms export --keyword "Best of" --min-rating 4 --to ~/Desktop/Selection
```

The obvious way would be to write a catalog. That would mean recreating develop
settings, collections, stacks and previews — and getting any of it wrong
produces a catalog that opens and is quietly wrong, which is the worst outcome
available.

So it goes the other way round. Every library involved is **copied**, and from
the copy everything not selected is removed. What survives was written by
Lightroom itself and is therefore right: develop settings, keywords,
collections, ratings, all of it.

```
  Auswahl-Bibliotheken/shootings-Auswahl.lrcat      20 of 6,043  (10.5 MB)

Open each in Lightroom, then use File > Import from Another Catalog to merge
them into the catalog you want — or tick the merge and have one built for you.
```

Each copy is named after the library it came from, so it cannot be taken for
that library, and they sit in `Auswahl-Bibliotheken/` one level below the
export folder.

### Where the export goes

Each library the search touched becomes its own reduced copy, in a folder of
their own inside the target: the target then holds what you open, and the
copies it was made from sit one level down.

```
_TEST/
  .lr-companion-export              says "this is an export": scans walk past
  Lila.lrcat  Lila.lrcat-data       the merged catalog, if that step is ticked
  Lila-masks-left-behind.csv        only if AI mask data stayed behind
  Auswahl-Bibliotheken/
    Fujifilm X100VI-Auswahl.lrcat   one reduced copy per library
    shootings-Auswahl.lrcat  …
```

The target folder does not have to be empty — what matters is whether a
**name this export would write** is already taken:

- Nothing of that name there → it just runs.
- A catalog of that name there → the window asks, listing them, and offers the
  three answers there are: **Replace** (those catalogs and the `.lrcat-data`
  directories beside them; nothing else in the folder is touched), **Another
  folder…**, or **Another name…** — the suffix if the copies clash, the name of
  the merged catalog if that is what clashes.

If Lightroom has opened such a catalog, its preview folders (`… Previews.lrdata`,
`… Smart Previews.lrdata`, `… Helper.lrdata`) lie beside it. The question names
them with their size. They stay unless you tick the box, or add
`--overwrite-previews` to `--overwrite`. A catalog Lightroom has open at that
moment is not replaced at all.

On the command line the same thing is a refusal that names the files and points
at the ways out:

```bash
lrms export --keyword Wedding --to ~/Desktop/Wedding             # refuses, and says which
lrms export --keyword Wedding --to ~/Desktop/Wedding --overwrite # replaces those catalogs
lrms export --keyword Wedding --to ~/Desktop/Wedding --overwrite --overwrite-previews
lrms export --keyword Wedding --to ~/Desktop/Wedding --suffix -v2
```

### One catalog instead of several

Each library the search touched becomes its own reduced copy, named after it
with **`-Auswahl`** appended so it cannot be taken for the library itself
(`--suffix` changes it, an empty one gives the plain name back). Lightroom's
*Import from Another Catalog* then merges them, once per copy.

The last step does that here instead:

```bash
lrms export --keyword Wedding --to ~/Desktop/Wedding --merge-into "Wedding 2026"
lrms merge A.lrcat B.lrcat --to together.lrcat     # for copies that already exist
```

In the window it is a tick on the Export tab, with a box for the name.

**It is built from the copies, never from a library**, and it is not handed
over unless it passes its checks: the catalog's integrity, every photograph
that went in present, every photograph reaching a file, and an id counter
above everything in it. A merge that cannot be shown to be sound deletes
itself and leaves the copies to be imported the old way.

**Two things it refuses rather than guesses:**

- **Catalogs from different Lightroom versions.** Columns are matched by name,
  so whatever a newer schema has and an older one lacks would be dropped in
  silence, and only for the photographs from the wrong side. `lrms status`
  shows each library's version. Open the older ones in Lightroom once — that
  upgrades them — and read them in again.
- **More than one library with masking data.** `.lrcat-data` is a RocksDB
  store: `CURRENT` names a `MANIFEST` listing the files that belong to the
  database, so a second store's files add nothing beside the first's. One
  store comes along whole — **the one the photographs being merged actually
  need**, ranked by how many of them carry an AI mask, not by which library
  keeps the most data. That distinction is the whole difference between a
  merge that loses something and one that does not: in the collection this was
  built against the largest store was 5.7 GB belonging to a library whose
  fourteen selected photographs had no masks at all.

  The merge stops only when a photograph would arrive without its AI mask
  data, and then it says which. This is the one refusal you can overturn: the
  photographs, develop settings, keywords and collections come across either
  way, and the missing mask data **Lightroom computes again** (below). The
  window asks, naming the photographs, where the result goes and how much data
  has to be copied; on the command line it is `--accept-mask-loss`, on `export`
  and on `merge` alike.

  Either way the affected photographs are written to
  **`<catalog>-masks-left-behind.csv`** beside the merged catalog — that list
  is worked through in Lightroom afterwards, and a log pane does not survive
  the window. An **AI mask** is marked *recompute in Lightroom*: its raster
  data stayed beside its own library. A **brush, gradient or radial** mask is
  listed as *kept*, since it lives in the develop settings and travels with the
  row — listed anyway, because a photograph with a mask is one to look at.

### Getting AI masks back in Lightroom

Nothing about a mask is lost with its data: the develop settings still say
what the mask is — a sky, a subject, a person — and **Lightroom Classic
computes the pixels again on request**. Andreas confirmed this on a merged
catalog on 19 September 2026. The window shows these steps by itself after a
merge that left mask data behind, and any time under *Actions › Recompute AI
masks in Lightroom…*.

- **One photograph:** open it in Develop and choose **Settings › Update AI
  Settings** — **⌥⌘U** on a Mac, **Ctrl+Alt+U** on Windows.
- **All at once:**
  1. Open the catalog, go to **Library** and switch to the **Grid** (G). In
     Loupe view only the active photograph is updated.
  2. Choose **Catalog › All Photographs** — or a folder, or a collection — and
     select everything: **⌘A** / **Ctrl+A**.
  3. **Photo › Stacking › Expand All Stacks**, so photographs inside stacks are
     included.
  4. **Photo › Develop Settings › Update AI Settings** (⌥⌘U / Ctrl+Alt+U).

  Lightroom works through them in the background and skips every photograph
  that needs nothing. The same helps after a sync or a Lightroom update, when
  masks show a red or yellow dot.

**When the step does not happen, the window says so.** A merge that was ticked
and skipped — because only one library had anything to contribute, because of
the masking data, or because it failed its checks — is reported as what it is.
It is not a lost export: the reduced copies are written and can still be
imported one at a time.

### When the catalog names a drive that is gone

A catalog remembers where its photographs are as an **absolute path**. Rename a
drive or move the library and the catalog does not notice: it goes on naming a
volume that no longer exists. On its own machine that is a nuisance; in a
reduced export it is a dead end, because Lightroom opens the catalog and finds
nothing.

So the export checks, and puts it right -- but **only with proof**. It looks in
the source catalog's own directory and a few above it, trying each tail of the
stated path against them. A candidate counts only once **six photographs from
the catalog are really there**. Guessing about where somebody's photographs are
is not something this tool does.

```
Photographs are not at /Volumes/Foto_extern/Andy/shootings/ any more;
pointed at /Volumes/G-DRIVE PROJECT/lr-andy/Andy/shootings/
```

`--no-relink` keeps whatever the original says.

**If the source is a backup**, the export then points at the backed-up files
rather than the originals. That is usually what is wanted — the backup is the
drive that is attached — but it is worth knowing.

The same applies to searching: a `!` before a hit means the file is **not
where the catalog says**. That can mean three things, and the tool cannot tell
which:

- The drive is simply not attached.
- The library was moved, or the drive renamed.
- **The catalog is a backup** and is quite correctly pointing at its source
  drive. That is not a fault — see O-34 in
  [13-open-issues.md](13-open-issues.md).

What is checked is the photographs' folder, not the catalog's drive: those are
not the same place.

### What comes along — and why it is so large

Lightroom Classic 11 and later keeps a **directory** called
`<name>.lrcat-data` beside every catalog. Inside is a key-value store of
`.blob` and `.sst` files; masking data among them. It belongs to the catalog:
without it Lightroom refuses with *"<name>.lrcat-data could not be opened"*.

So it travels with the copy. Two things worth knowing:

- **It cannot be reduced.** The store is keyed by things this tool knows
  nothing about, and guessing would mean quietly damaging the catalog. So it
  comes whole or not at all.
- **It is often several times the size of the catalog.** In the library where
  this came to light: 492 MB beside a 75 MB catalog. An export of seven
  photographs becomes half a gigabyte. The command says how large before it
  copies.

`--without-data` leaves it behind. The reduced catalog still opens — but the
work held in there is not in it. That is a decision to take deliberately, not
a default.

> **Proven in Lightroom.** On 15 September 2026 a catalog made this way was
> opened in Lightroom Classic: the chosen photographs, with their develop
> settings.

Merging across libraries is Lightroom's **File → Import from Another Catalog**.
It does that well, and it is not this tool's business to reimplement it.

Note:

- The original is only read. The copy is taken together with its write-ahead
  log, so whatever Lightroom did last comes along.
- A virtual copy brings its master with it — it cannot exist without one.
- The target folder does not have to be empty — only the names this run is
  about to write must be free, and it says which are not.
- The `.lrcat-data` directory comes along; see above.
- The **image files are not copied.** The reduced catalog points at the same
  files as before. To take the photographs along, use Lightroom's option to
  copy them while importing.

## The window

```bash
lrms gui            # or through the launcher: lrcs
```

![The LR-MetaSearch window](../images/metasearch-en.png)

Six tabs, in the order the work happens in: **Settings** (a saved bundle of
everything below, loadable before anything else), **Libraries** (drives and
catalogs, saying which are attached), **CheckVersion** (what state each one is
in, and which are behind), **Search**, **Duplicates** and **Export**. The log
sits below the tabs because that is where errors appear — and an error behind a
tab is an error nobody sees. The same lesson the folder window learned in r18.

CheckVersion sits third rather than last for a reason that is not tidiness: a
library that is behind cannot be merged with one that is not, and finding that
out at the export is finding it out too late.

The same tab has a **Health checks** box. Ticked, it adds up across every
library what is not as it should be: root folders that are not attached,
files not where the catalog says, photos whose folder is gone, duplicate names
inside one folder, capture times in the future or missing altogether, folders
holding nothing. Counts rather than
lists — *which* photographs is what the Search tab is for. It is a box rather
than something always done because the first of those checks goes to the disk,
and a cupboard full of libraries would make it wait.

**Profiles on the Settings tab.** A profile holds a whole way of working: which
library folders to scan, what to walk past, the search criteria, and where an
export goes and what it is called. **New…** makes one out of everything now on
screen; **Save** writes back into the one that is chosen; **Load**, **Delete**,
and **Export… / Import…** write it to a file and take one back in, so a way of
searching can be handed to somebody else.

Making one is its own button on purpose. Several profiles over the *same*
libraries is the ordinary case — the folders are named once, and one profile
searches for a colour while the next asks for five stars — and a Save that
doubles as "make a new one if the name is unused" leaves nobody able to work
out how to start the second.

An import never replaces a profile of the same name without asking, and a JSON
file that is not a profile is refused rather than read into an empty one.

The keyword branch opens as a **tree**: every level can be ticked, and ticking
a branch does not tick what is below it, because a branch already means "here
or anywhere below".

Beside every criterion is a **"…" button**: it opens what the index holds for
that field — a line to narrow the list, every value with how many photographs
carry it, a box beside each one. The counts are taken under the other criteria
already set, so the list answers for the search being built rather than for the
index as a whole. What is about the *same* field is left out while counting —
the list's own ticks, and the box beside it: "at least 4 stars" does not shrink
the star list to 4 and 5, and a camera typed into its box does not hide the
others from its list.

A value picked from a list is matched exactly; text typed by hand into camera,
lens or library is still a "contains", because nobody can know how Lightroom
spelled a camera. Typing into a box drops what a list put there, so a search
never carries both meanings at once.

Long jobs run on worker threads, so the window stays usable while 47 libraries
are read in.

### A right click on a library, a folder or a photograph

Wherever one is shown — the library list, the CheckVersion tab, the search
results, the library folders on the Settings tab, and the same tables in the
LR-CheckVersion and LR-LinkRepair windows, and since r45.0.0 the catalog and
the folders in LR-FolderCraft — a right click offers:

- **Open in Lightroom** for a library. The system opens it; Lightroom asks
  whatever it asks, and you answer it.
- **Show in Finder** (Explorer on Windows) for the library, the folder, or the
  photograph — a window opens with the file selected. A photograph is *shown*,
  never opened: "where is this?" is not a request to start an editor.
- **Copy the path**, for everything else.

A library whose drive is in a cupboard says so rather than failing.

### Keeping the settings after an export

An export is where a way of working proves itself, so that is where the window
offers to keep it: once the export — and the merge, if it was ticked — is
done, it asks whether to save the settings as a profile. With a profile
chosen it offers that one by name and writes into it; with none chosen it
offers to make one. It stays quiet when the chosen profile already says exactly
this, which would be a question with one sensible answer and no effect.

## The terminal interface

```bash
lrms tui             # or: lrfc index tui
```

Four tabs, the same order as the window: **Search**, **Libraries**,
**Curating** and **Export**. Marks, saved filter sets and groups act on the
search currently on screen -- mark it, save it under a name, add it to a
group, or export it, without retyping the criteria a second time. Scanning
and exporting run on a worker thread, as everywhere else long jobs happen in
this suite.

The **Picked values** field takes the same entries as `--is` on the command
line (`camera=X100VI, year=2026`), and the **Values…** button opens a screen
offering every field's values with their counts, to tick off.

## Limits

| | |
| --- | --- |
| The index is a snapshot | Scan again after a library changes |
| Visual similarity | Not included, see above |
| Windows drive identity | Implemented, but **not tried on a Windows machine** |
| `.lrcat-data`'s mask *content* | Its keys are understood (O-36); the mask raster itself is not, and stays unopened |

## See also

- [13-open-issues.md](13-open-issues.md) — O-27 to O-30, and how this came about
- [06-safety.md](06-safety.md) — why the tool treats catalogs the way it does
- [04-usage.md](04-usage.md) — the folder reorganisation, the older and larger half of the tool
