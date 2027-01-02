# Open issues and roadmap

**Revision r56.1.0 · Build date 2027-01-02**

An honest list of what is not done, not verified, or deliberately left out.
Each item is a starting point for the next session.

## Not yet verified

### O-1 · The reference library is migrated and accepted by Lightroom ✔
Closed on 2026-08-22. The 9,452-file / 337 GiB catalog on `/Volumes/1TB-2` was
reorganised into 152 day folders, and **Lightroom Classic opens the result with
every photo selectable in its new folder**.

Verified independently of the tool: all 9,489 files present at an unchanged
size, `integrity_check` ok, `foreign_key_check` clean, no orphan folders, no bad
path prefixes, all 9,452 catalog paths resolving, all 32 virtual copies still
attached to their masters, no SQLite storage-class drift across 272,962 rows,
the write-ahead log checkpointed to zero, and a hash over `Adobe_images`,
`Adobe_imageDevelopSettings`, `AgLibraryKeywordImage` and
`AgLibraryCollectionImage` identical to the pre-run copy. Re-planning reports
0 to move and 9,452 already in place.

It took three attempts, and each failure was worth more than the success:

1. Aborted at file 850 on the AppleDouble defect (r1.0.3). The rollback restored
   all 850 files, removed 152 directories and left the catalog byte-identical —
   an unplanned but conclusive test of the rollback path on a real library.
2. Completed, but Lightroom refused to open the result and repaired it into a
   byte-identical file, over and over. The cause was the storage-class defect
   (r1.0.5): the id counter written as TEXT instead of REAL. Every check the
   tool ran passed, because none of them looked at `typeof()`.
3. Completed and accepted.

### O-2 · A migrated catalog has been opened in Lightroom ✔
Closed on 2026-08-22 together with O-1. Confirmed twice: first on a corrected
copy of the rejected catalog — one value cast back to REAL and nothing else —
which proved the diagnosis, and then on the freshly migrated library.

### O-3 · The Windows installer has not run on Windows
`install/install-windows.ps1` was written carefully and structurally checked,
but no Windows machine was available. **Next:** run it on Windows 10/11, then
`lrfc info` on a catalog there.

### O-4 · Only one catalog schema version tested
Verified against 18.0.0 (Lightroom Classic 14). 11.x–19.x are accepted with a
warning. **Next:** test against an older catalog and add verified versions to
`VERIFIED_CATALOG_VERSIONS`.

### O-5 · Cloud-synced catalogs untested
Sync tables (`AgPendingOz*`) are not touched and photo ids do not change, so it
should be fine — but it is unproven. **Next:** test with a synced catalog and a
backup, then document the outcome.

### O-6 · Network volumes untested
SMB and NFS behave differently around locking and atomic renames. **Next:**
test, and add a pre-flight warning if a network path is detected.

## Known limits

### O-7 · Several root folders in one run ✔
Closed in r3.0.0. Each root folder becomes a scope with its own anchor, and all
of them are handled in one transaction and one journal. Verified across two
physical volumes: four files sorted below two different roots, all catalog
paths resolving, and a second run reporting nothing to do.

### O-8 · No resume after interruption ✔
Closed in r20.0.0. `lrfc resume JOURNAL` finishes a run that was cut short,
and `resume.py` recognises an interruption on its own: `plan` and `apply`
refuse to start a second run while one is unfinished, and the window offers to
put the files back. Confirmed here in r34.0.0 while the backlog was gone
through — the entry had simply not been closed.

### O-9 · No file renaming as a feature
Files are renamed only to resolve a collision. Renaming as a goal — say to
`{yyyy}-{mm}-{dd}_{camera}_{seq}` — is a natural extension, but it multiplies
the risk surface and belongs in its own major release.

### O-10 · No dry-run diff against a previous plan
Comparing two plans ("what changed since yesterday?") would help on libraries
that keep growing. The plan JSON already contains everything needed.

### O-11 · Progress reporting is coarse ✔
Closed in r34.0.0. Every file is reported now, not every twenty-fifth, and a
cross-volume copy of more than 8 MB reports its own progress while it runs:
the copy goes through in 4 MB chunks and each one says how far it has got
(`{target}  (63 %)`). Below that size the percentage would be noise — the file
is gone before anybody reads it. Rename and same-volume moves are unchanged,
because `os.replace` has no middle to report.

### O-12 · No parallel copying
Cross-volume transfers are sequential. Parallelism would help on fast SSDs and
hurt on spinning disks, so it needs to be measured and made optional.

### O-13 · Empty directories on disk are only pruned for source folders
Directories that were empty before the run are left alone. That is deliberate —
deleting directories the tool did not create is not its business — but it can
leave a slightly untidy tree.

### O-14 · `--ignore-lock` is a loaded gun
It exists for inspecting a locked catalog. Nothing stops you passing it to
`apply`. It could be restricted to read-only commands.

## Agreed and deferred

Requested on 2026-08-23 and deliberately postponed until after the second test
run, so the tests are not chasing a moving target. O-21, O-22 and O-24 were
delivered in r5.0.0 because all three serve the master-catalog run directly.
Everything on this list has now been delivered; O-26 awaits only a choice
between the six proposals. The original requirements are kept below each item,
because the reasoning is worth more than the tick.

### O-21 · A page about reconnecting a copied library ✔ r5.0.0
Delivered as [03-before-you-start.md](03-before-you-start.md) /
[vorbereitung.md](../de/03-vorbereitung.md), linked from both indexes. The
original requirement follows.

A catalog records the **absolute** path of its root folders. Copy a library to
another drive, rename a volume, or restore from a backup, and the catalog still
points at the old location: every photo shows as missing, and this tool refuses
the run (r4.0.1 names the cause). Since making a copy first is exactly what the
safety guidance recommends, the guidance has to cover the consequence.

Wanted: a short page of its own, linked from installation, usage and safety in
both languages, showing the symptom, the Lightroom remedy (right-click the
folder, Find Missing Folder), and the alternative of renaming the volume back.
Include how to see the recorded path (`lrfc folders CATALOG`) so the reader can
tell what the catalog expects.

### O-22 · Recommend converting the catalog first ✔ r5.0.0
Delivered as section 2 of the same page. The original requirement follows.

A catalog written by an older Lightroom Classic opens in a newer one only after
conversion. Working on an unconverted catalog with this tool means writing to a
schema the installed Lightroom has not accepted yet. Observed in practice: a
restored library was schema 17.0.0 and became 18.0.0 the moment Lightroom
opened it.

Wanted: an explicit recommendation to open the catalog once in the installed
Lightroom Classic — which reconnects and converts in the same pass — before
running LR-FolderCraft. Belongs next to O-21.

### O-23 · Make both interfaces state the preconditions ✔ r9.0.0
Delivered as `safety.preconditions()` plus a dialog that must be ticked, not
clicked. The original requirement follows.

Wanted: before the first run in a session, the TUI and the GUI should state the
three preconditions — Lightroom closed, catalog opened once in the installed
Lightroom, backup present — and require an explicit acknowledgement. Not a
dialog that is clicked away by reflex: it should show what was actually found
(schema version, whether all paths resolve, whether a backup directory has a
recent copy) so the acknowledgement means something.

The command line has the pre-flight report for this; the two interfaces show it
only after planning.

### O-24 · A move log beside the library ✔ r5.0.0
Delivered in `movelog.py`, controlled by `--no-move-log` and `--move-log-dir`.
Written in the `finally` of the run so a failed or rolled-back run is recorded
too, and strictly non-fatal. The original requirement follows.

Wanted: a human-readable record of what a run did, written into the library's
own folder rather than only into `~/Library/Logs`, so it travels with the
library when it is moved or archived — and so it can be found months later
without knowing where the tool keeps its logs.

Sketch: `LR-FolderCraft_<catalog>_<yyyy-mm-dd_HHMM>.log` next to the `.lrcat`,
holding the revision and build date, the settings, the folder decisions, one
line per file moved (from, to, renamed), the counts, and the result including
the backup and journal paths. The JSON-Lines journal stays what it is -- a
machine-readable record for undo; this is the one a person reads. Make the
location configurable and allow it to be turned off, because a read-only or
full volume must not fail a run.

### O-25 · A short description inside the graphical interface ✔ r9.0.0
Delivered as a purpose line at the top of the window and Actions → About. The
original requirement follows.

The window says what it is only through its title bar. Someone opening it
without having read the documentation has no statement of what the tool does,
what it will and will not touch, or where its safety net is.

Wanted: a compact "About" reachable from the menu — what LR-FolderCraft does in
three sentences, the promise that only folder rows and the file's folder column
are ever written, the revision and build date, the licence, and a link to the
repository. Plus a one-line description in the window itself, above the catalog
field, so the purpose is visible without opening anything. Both languages, from
the existing `gui/i18n.py` table.

### O-26 · A logo ✔ r10.0.0
Six proposals, then three variants of the chosen one; 6c was picked. The mark
ships as two cuts in `docs/images/brand/`, the letters drawn rather than set,
and appears in the window icon, the About box and both READMEs. The proposals
are kept in `docs/images/logos/` for the record. The original requirement
follows.

The project has no mark of its own: not in the window, not in the READMEs, not
as the GitLab project avatar, not as a favicon for the documentation.

Wanted: a handful of distinct proposals to choose from, as SVG so they scale
and can be recoloured. Constraints worth respecting: it has to read at 16 px
for a favicon and a window icon as well as large; it should work in light and
dark; and it should suggest *ordering photographs into folders* rather than
being a generic camera. Once one is chosen: export the sizes the window icon,
the GitLab avatar and the documentation need, and reference it from both
READMEs.

## Extension: an index across every library

Agreed on **15 September 2026**. Andreas wants to use the tool beyond
reorganising folders. Four wishes were on the table; the decisions are recorded
here so that the shape of the work stays explicable later.

### What was checked first

Against the real catalogs, not from memory:

| Question | Finding |
| --- | --- |
| How many libraries? | **48 catalogs** reachable across several drives, together some 135,000 images and 600,000 keyword assignments |
| Keyword hierarchy | two levels at most; `genealogy` is a path of ids each prefixed by its digit count (`/594387/594391`) — **577 of 577** entries read that way |
| Count bookkeeping | `imageCountCache` is `-1`: Lightroom recomputes it, so nothing has to be kept consistent |
| Cloud sync | `AgRemotePhoto` is empty in the master catalog. **To be checked per catalog**, never assumed |
| Are copies detectable? | yes — `Adobe_images.id_global` is a UUID per photo that a copy carries with it. The trial found two groups of copies, one of them with **different image counts** (3296 / 3298), which any comparison by size or name would have missed |
| Drive identity | macOS gives each volume a `VolumeUUID`, independent of its name |

### The decisions

**It stays in this project**, but strictly separated. The safety machinery —
opening read-only, the backup, the journal, undo, resume — is the hard-won
asset; a second project would either duplicate it or do without. Four promises
go with that:

1. New code lives in modules of its own, **never** in `planner.py`,
   `executor.py` or `folders.py`.
2. A **guard test** checks that the folder path does not so much as import the
   new modules. A fault there cannot then reach it.
3. Subcommands of its own; the existing ones are untouched.
4. The existing tests are the floor, not the target.

**Catalogs and image files are not touched.** The index only reads.

### O-27 · An index across every library ✔ r19.0.0
An index of its own covering every known library, able to answer even when the
drive is in a cupboard — it then says *which* drive to connect.

Per image: **catalog name, folder name, file name, the keywords assigned in the
catalog, and the EXIF data.**

Three requirements shape the design:

- **Copies and backups of catalogs must not appear twice.** The route is proven
  above: the image UUIDs (`Adobe_images.id_global`) identify a copy as a copy.
  One of a group counts, the others are recorded rather than silently dropped —
  which one is the valid one is a person's decision.
- **Several drives, one index.** Its path and file name are chosen, so it can
  live where it is needed.
- **A stable identifier per drive**, not the drive's name: on macOS the
  `VolumeUUID`. On Windows the counterpart is the volume GUID; that is **still
  to be verified**. With neither available, a fingerprint of filesystem, size
  and creation date has to stand in — and must declare itself the weaker
  answer.

The index is a **snapshot**. It has to say, per catalog, when it last read it,
or it claims a currency it does not have.

### O-28 · Sameness and similarity ✔ r19.0.0
Finding duplicate files and duplicate catalogs. Two stages that must not be
confused:

- **Sameness** can be answered without the files: capture time, camera, file
  name and pixel dimensions from the catalog together make a dependable key.
  That works with the drive disconnected.
- **Similarity** — series, variants, crops — needs the image data and therefore
  a connected drive. It is a separate, slower pass, and must not pretend to
  come out of the index.

### O-29 · A set from the index, and a catalog from the set ✔ r19.0.0
Assemble a set from the filtered images and make a catalog of it — **across
catalogs**, carrying the settings held in the source catalog, into a catalog to
be newly created or updated.

The proposed route is **subtractive rather than constructive**: writing a
catalog from nothing would mean rebuilding develop settings, collections and
previews. Instead, take a **copy** of each source catalog and remove the images
not chosen. The result is certainly a valid catalog with every setting intact,
without a single new kind of row being written — and the original is never
touched. Merging the reduced catalogs is then Lightroom's own *"Import from
Another Catalog"*.

**Verified on 15 September 2026.** Andreas opened a reduced catalog in
Lightroom Classic: seven photographs, **with their develop settings**. The
subtractive route holds.

It took three attempts, and all three faults could only be found in Lightroom,
not here:

| Attempt | What was missing | Revision |
| --- | --- | --- |
| 1 | `.lrcat-data`, the directory holding the masking data, was not copied | r20.0.1 |
| 2 | The catalog named a drive that no longer exists — copied faithfully, and therefore a dead end | r20.0.2 |
| 3 | The reduction deleted the root folder's own row; nine folder rows became two | r20.0.3 |

The third is the instructive one: the whole design rests on **keeping only rows
Lightroom itself wrote** — and then one was deleted because it looked empty.

**Exporting where something of that name is already there (r36.0.0).** The
export used to refuse any target folder that was not empty, which asks the
wrong question twice over: a folder holding somebody's notes is no obstacle,
and a folder holding last week's export is not something to walk away from
either. It now looks at the names it is actually about to write — one
`<Library><suffix>.lrcat` per contributing library, plus the merged catalog if
that step is ticked — and asks only when one of them is taken. The window
offers the three answers there are: **replace** (those catalogs and their
`.lrcat-data` directories, and nothing else in the folder), **another
folder…**, or **another name…** — the suffix if the copies clash, the merged
name if that is what clashes. The command line names the files and points at
`--overwrite`, `--to`, `--suffix` and `--merge-into`.

The names are asked of `subset.planned()` rather than worked out a second
time, so the warning and the writer cannot drift apart.

### What turned out differently

Two things the plan of 15 September did not foresee:

- **Copies are matched by overlap, not by equality.** The first attempt hashed
  a sample of photo UUIDs. It worked against the real catalogs -- but only by
  luck: ordered by UUID, photographs added later scatter evenly through the
  sample. A test with a library of three photographs exposed it. The sample is
  now drawn in insertion order and compared for **overlap**. Against the real
  collection: six copies found instead of three.
- **The command line only, for now.** The index is a tool with questions of its
  own -- searching, drives, duplicates -- and pushing it into the existing
  window as an afterthought would have made both worse. The window and the
  terminal interface are still to come; see O-31.

### O-31 · The index in the window and the terminal interface ✔ r20.0.0 (in part)
The folder reorganisation has three front ends; the index has one. What is
needed at least: search with the criteria from `index find`, the list of drives
with what is attached, and the duplicate report. The export probably belongs
there too, but then with the same confirmation the command line asks for.

### O-32 · A tool of its own, with a name of its own? ✔ r20.0.0
Raised by Andreas on 15 September 2026, once the index existed: the searching
half probably deserves a **window of its own**, and may well be a **tool of its
own** with its own name. His suggestion: *LR-MetaSearch*.

The observation behind it holds. More searching and reassembling is going on
than was expected, and the index answers different questions from the folder
reorganisation, has a different data model, and addresses a different mood --
curating rather than tidying.

**Three things have to be decided, and they are often confused:**

| Question | Note |
| --- | --- |
| Its own name and window? | Everything argues for it. Cheap, and changes nothing technical. |
| Its own command (`lrms` rather than `lrfc index`)? | Follows from the name. An alias will do at first. |
| Its own repository? | This is the expensive question -- and the only one that is hard to undo. |

**Recommendation:** yes to the first two, not yet to the third. One repository
with two tools and a shared core costs one CI, one release ritual and one
documentation tree; two repositories cost all of it twice, and the shared core
-- `catalog/db.py` with its `mode=ro`/`immutable=1` fallback, lock detection and
schema checks -- would have to be duplicated or published as a package of its
own. For one person that is a lot.

The separation already exists in the code (`index/` plus its guard test), and
that is precisely what makes a later split cheap: the package can be lifted out
with its history when the time comes. The other direction is expensive.

**Still open:** whether the name fits. *MetaSearch* describes the searching
well but leaves out finding duplicates and assembling new catalogs. That is not
an objection -- a name need not cover everything -- but it should be a decision
rather than an accident.

### How O-32 was decided
On 15 September 2026: **LR-CompanionSuite**, one repository, two tools. The
name came from Andreas after two others were considered and dropped --
"MasterSuite" collided with his own `Masterkatalog`, and *Companion* says
exactly what relation the tools have to Lightroom.

The rename happened **now** rather than later: the website and the mirror
existed, but nothing had been posted anywhere yet. Today a new name cost close
to nothing; in two months it would have cost everything that had been built up
in findability.

At Andreas's request the **old GitLab repository is left standing untouched**.
The new one is a project of its own, not a renamed one.

Not decided, because it did not need to be: a second repository. The separation
exists in the code (`metasearch/` plus its guard test), which keeps that cut
cheap for whenever it is wanted.

### O-33 · LR-MetaSearch in the terminal interface ✔ r23.0.0
r20.0.0 brought the window, not the text interface. Delivered as
`lrms tui` / `lrfc index tui` (and a tile in the launcher): four tabs, the
same order as the window -- Search, Libraries, Curating, Export -- built on
Textual, exactly like the folder tool's own terminal interface.

Marks, saved filter sets and groups (O-35) act on **the current search**:
mark it, save it under a name, add it to a group, or export it, without
retyping the criteria a second time. Scanning and exporting run on a worker
thread, as everywhere else long jobs happen in this suite, so the interface
stays usable while a library is read in.

One thing learned building it: a single index connection cannot be shared
between the main thread and a worker thread -- SQLite refuses across threads
by design. Each worker opens its own connection to the same index file and
closes it when done, exactly the pattern the window's own workers already
used; sharing one connection was tried first and failed every threaded test
until this was found.

### O-34 · LR-LinkRepair — mending links that lead nowhere ✔ r25.0.0
Proposed by Andreas on 15 September 2026, as a third tool in the suite.

**The problem.** A catalog remembers where its photographs are as an absolute
path. Rename or replace a drive, or move the library, and those paths lead
nowhere: Lightroom reports every photograph as missing. By hand it is a matter
of *"Find Missing Folder"* per folder — across many libraries on one drive that
is not work a person should be doing.

**What already exists.** The logic is in `metasearch/relink.py`: it looks in
the catalog's own directory and a few above it, trying each tail of the stated
path, and accepts a candidate only once **six photographs the catalog names are
really there**. So far it is applied only to *copies* the tool made itself.
LR-MetaSearch's index already knows which libraries sit on which drive, which
is exactly the list such a tool needs to offer.

**What the design has to do:**

- **Choose a drive**, and within it include or exclude directories and
  individual libraries. Nothing selected by default: nothing happens without a
  deliberate choice.
- **Show before doing.** As everywhere in this suite: a plan that changes
  nothing — which catalog points where, where it would point instead, and on
  how many proven photographs that rests.
- **Never without proof.** No path is changed because it looks plausible.
- **Reversible.** Exactly one column in one table changes
  (`AgLibraryRootFolder.absolutePath`); the old values can be written down and
  written back. That is a smaller intervention than LR-FolderCraft's, and the
  same machinery — verified backup, journal, undo — carries it.

**The trap it has to know about.** On 15 September 2026 it emerged that
`G-DRIVE PROJECT` is a **backup drive**: another tool puts backups there, in a
directory assigned to the source drive. A backup catalog pointing at its source
drive is therefore **not broken, it is correct** — bending it towards the
backup would be wrong, and would quietly arrange for somebody to work on copies
instead of their photographs.

So the tool has to ask about this rather than guess:

| Situation | What is right |
| --- | --- |
| The library lives here and the drive was renamed | mend it |
| The library is a backup pointing at its source | **leave it** |
| The source is simply not attached right now | leave it, and say so |

A drive that serves as a backup target should be markable as one, and then be
left alone.

**Settled in r25.0.0.** Command name `lrlink`, with subcommands `drives`,
`mark-backup`/`--unmark`, `plan`, `apply`, `undo` and `gui`. A backup drive is
recognised **only** by the mark a person set -- never by anything found in the
directory naming, because that would be guessing again under another name. A
window of its own, not a tile with a dialog: choose a drive, toggle its backup
mark, see the plan in a table, apply it. Applying is also the first place in
the suite that writes a *live* catalog rather than a copy -- carried by the
same three-part safety LR-FolderCraft uses: verified backup, a journal before
every action, `lrlink undo` afterwards.

### O-30 · Writing keywords — deferred
Originally the first wish, **deferred entirely** at Andreas's decision. Since
1 January 2027 the wish is back, and built as a tool of its own: see O-50.

Why it deserves its own thought: the tool is as safe as it is today because it
**touches no photo row** — it changes `AgLibraryFolder` and
`AgLibraryFile.folder` and nothing else. Keywords hang directly off the images
through `AgLibraryKeywordImage` and break that promise.

If it is ever taken up, two routes are open: directly in the catalog with the
existing safety machinery, or a Lightroom plugin through the Lua SDK — Adobe's
intended route, which brings a second language, a second way to install, and
the limit of one open catalog at a time. The derivation itself, which is the
hard part, would be the same either way: getting the keywords *Andreas
Vorreyer* and *Kathrin* out of `2025.05.17 Andreas Vorreyer - Kathrin/` is
pattern work of the kind the existing rule engine already does.

## Curating: marks, saved filters, groups

Agreed on **16 September 2026**. Andreas wants to view, filter and mark the
copy of a whole library now sitting on a spare drive, keep the filters that
matter under a name, group photographs freely, and later export a marked
selection with its develop settings intact -- virtual copies included. A
suite home page listing every tool was also asked for; it already exists
(`suite/launcher.py`, delivered with r20.0.0) and needed no further decision.

Four questions were put and settled before any code was written, exactly as
for the index itself:

| Question | Decision |
| --- | --- |
| Where does curating live? | **Inside LR-MetaSearch**, not a third tool. The reasoning of O-32 still holds: one index, one guard test, one release ritual. |
| What to build first? | **The index schema and the command line**, mirroring how the index itself arrived (O-27: command line first, the window afterwards). |
| What is a "group"? | **A free grouping of the tool's own**, independent of Lightroom stacks or collections, so a photograph can sit in as many groups as make sense and a group can span libraries. |
| What about AI-based edits? | **Research first, promise nothing yet.** See O-36. |

### O-35 · Curating: marks, saved filter sets, free groups ✔ r21.0.0
Delivered as three new tables in the index (`marks`, `filter_sets`, `groups` /
`group_photos`) and the module that operates on them, `metasearch/curation.py`
-- read and write, but only ever against the index's own file, exactly as
`query.py` only ever reads a catalog.

- **Marks** are a free-text label attached to a photograph
  (`lrfc index mark --label pick ...`), removable the same way, and usable as
  a search criterion (`--mark pick`) precisely like a keyword or a camera
  model. `lrfc index marks` lists every label with how many photographs carry
  it.
- **Filter sets** keep a `query.Filter` under a name
  (`lrfc index set-save NAME ...`), loadable again with `--set NAME` on `find`
  or `export` instead of retyping the criteria. Serialised as JSON, because the
  filter is a flat structure of strings, numbers and short tuples and nothing
  about it needs a schema of its own.
- **Groups** collect photographs under a name regardless of which catalog they
  came from (`lrfc index group-add NAME ...`), created the moment something is
  first added.
- Every one of the three feeds the same selection the export already
  understood (O-29): a group, the hits of a saved set, or a marked label all
  resolve to a list of index row ids, and `subset.build()` does not care which
  of the three produced it.

**Delivered since:** the window and the terminal interface both show marks,
sets and groups (O-33, r23.0.0). A named group or an explicit id also reaches
`find` and `export` directly now (r24.0.0) -- `lrms export --group NAME --to
DIR` is the whole command, where printing a group's ids with `group-show` and
retyping them was the only way before.

### O-36 · Lightroom's AI-based edits ✔ r22.0.0 (a first, safe result)
Raised alongside O-35 on 16 September 2026. Researched against a real
library's `.lrcat-data` directory on 16 September 2026, rather than guessed
at -- exactly the caution O-29's three failed attempts had already taught.

**What `.lrcat-data` turned out to be.** A **RocksDB** database using
**BlobDB**: `CURRENT`, `IDENTITY`, `LOCK`, `LOG`, `MANIFEST-*` and `OPTIONS-*`
are RocksDB's own file names, and `OPTIONS-*` names the engine outright
(`rocksdb_version=10.6.2`). A couple of small `.sst` files hold short index
entries; the large `.blob` files -- the ones that make this directory several
times the size of the catalog (O-29) -- hold the actual values. That
explains the shape of the directory: a few huge files rather than many small
ones.

**A sentinel key binds the store to its catalog.** One tiny `.sst` file holds
exactly one entry, under the key `rocksdbIntegrityId`, whose value is a small
JSON object naming the catalog's path, its creation timestamp and the source
machine. This confirms what O-29 already assumed out of caution: the store is
not portable metadata that could be matched up after the fact, and export is
right to keep treating it as opaque -- copied whole or not at all.

**The per-photograph keys, found -- not guessed.** Every other key is a
32-character digest. None of them matches `Adobe_images.id_global` or any
other identifier held directly in a catalog column; a systematic check against
every UUID-shaped column in the schema came back empty. They do turn up,
however, verified byte for byte against a real library: as `MaskDigest`,
embedded inside `Adobe_imageDevelopSettings.text` -- Lightroom's own
Lua-table serialisation of develop settings, which is already read by the scan
and already sits in the catalog un-encrypted. Each mask entry in there
(`CorrectionMasks`) carries, in plain text, a `MaskID`, a `MaskName`
(Lightroom's or the user's own, e.g. *"Background 1"*, *"Person 1"*), a
`MaskSubCategoryID` and a `MaskSyncID`, next to the `MaskDigest` that is the
actual key into `.lrcat-data`.

**What this makes possible without touching `.lrcat-data` at all.** Whether a
photograph carries any local adjustment mask, and specifically an AI-based
one (Select Sky, Select Subject, Denoise), is a plain boolean Lightroom already
maintains per photograph: `Adobe_imageDevelopSettings.hasMasks` /
`hasAIMasks`. Delivered as **`--has-ai-masks`** and **`--has-masks`** on
`find` and `export`, and a count in `status` -- read the same safe way as
every other column in this project, nothing guessed, nothing opened that
was not already understood.

**What is deliberately still not attempted.** The mask *raster* and its
geometry, inside the `.blob` files themselves. Their internal encoding remains
completely undetermined -- likely a proprietary, evolving structure with no
published schema -- and reconstructing what a mask actually covers would mean
guessing at exactly that. Recognising *that* a photograph was edited this way,
and *what the mask is called*, needed none of that risk; recovering the mask
itself still would, and stays out of scope.

### O-37 · Choosing from what is there, instead of typing ✔ r28.0.0
Raised on 17 September 2026, when the project was handed to a new assistant.
The original requirement follows.

> For the search fields I would like lists showing what is actually in the
> selected libraries -- in the file names and the path information too --
> ideally with the number of occurrences, and selectable through checkboxes.
> The same for EXIF information and keywords in the Lightroom library, part of
> which already exists.

Delivered as `metasearch/facets.py` and a "…" button beside every criterion.
Eighteen fields are offered: keyword, mark, camera, lens, library, drive,
extension, format, whole folder, folder name, part of a file name, year,
month, stars, colour label, ISO, focal length and aperture. The same lists
reach the command line as `lrms values FIELD` and `--is FIELD=VALUE`, and the
terminal interface as a Values screen.

Three decisions worth keeping:

**Counted live, and never against itself.** Each list is counted under every
*other* criterion set, so it answers for the search being built. A field's own
selection is excluded from its own count, because including it would answer
"how many of the cameras you chose are the cameras you chose" and read every
other camera as nothing -- leaving the chosen value impossible to compare with
what it was chosen over. A chosen value is always shown even at nothing, or
ticking it could make it vanish and nobody could untick it.

**One box, two honest meanings.** A value picked from a list matches exactly,
because it came out of the index. Text somebody typed is still a "contains",
because a person cannot know how Lightroom spelled a camera. Typing into a box
drops what a list put there, so the two never overlap -- `textEdited` says a
person did it, where `textChanged` also fires when the window fills the box
itself.

**Verified against the real index before the interface existed.** 40,104
photographs, 9 libraries: the slowest list (the parts of a file name, which are
worked out rather than grouped) takes 55 ms, every other one under 15. The
list of ISO bands showed steps holding nothing, which is exactly the promise
the numbers are supposed to make -- they are dropped now.

### O-38 · What only a fresh read of the catalog can answer ✔ r29.0.0
Raised with O-37 and deliberately held back to **one** rebuild of the index
rather than two. All three were confirmed to exist in a real catalog
(Masterkatalog, 51,496 photographs, read from a backup copy read-only) before
being promised:

- **Flags.** `Adobe_images.pick`: −1 rejected, 0 unflagged, 1 picked. In that
  library 33,182 photographs are rejected — which makes "hide the rejects" the
  single most effective way to shrink a search there.
- **Edited or not.** Not `hasDevelopAdjustments`, which is `NULL` for all
  51,496 rows and would have been the obvious wrong choice: it is
  `Adobe_imageDevelopSettings.hasDevelopAdjustmentsEx`, 1 for edited (36,140)
  and −1 for not (15,356). Cross-checked rather than assumed — every
  photograph carrying a mask, retouching or a crop sits on the `1` side.
- **The keyword hierarchy.** `AgLibraryKeyword.parent`/`genealogy`. Worth
  knowing before building it: in that library the hierarchy is *flat* — 576 of
  577 keywords hang directly under the single root, none deeper. A tree would
  look exactly like today's list until keywords start being nested.

Both new columns must be added to the index **without** forcing a rebuild:
an index built while the drives were attached is the whole point of the tool,
and discarding it over two columns would be the wrong trade. Each catalog
should instead record which level of detail it was read at, so the interface
can say "this library was read before flags were known" rather than quietly
counting every photograph as unflagged.

**Delivered in r29.0.0**, all three, as `pick`, `edited` and
`photo_keywords.path`, with `catalogs.detail` recording what each library was
read for. `store.DETAIL` is raised whenever a revision starts reading
something new; `Index.read_before` answers which libraries are behind it, and
the window, the terminal and `lrms status` each say so rather than showing a
zero that looks like an answer.

Two things the building taught:

**Null is not zero.** A photograph whose catalog was read earlier matches no
flag at all -- not "unflagged". The difference is the whole reason the index
could be kept rather than rebuilt, and it is enforced by the `in` clause
itself, which null never satisfies.

**A branch counts photographs, not keywords.** The number beside `Nature` in
the tree has to be what choosing `Nature` will find. Adding its children up
says two where one photograph carries both `Nature|Animals|Bird` and
`Nature|Plants|Oak`, so the count is taken over photographs.

The hierarchy is built by walking each keyword's `parent` rather than reading
`genealogy`, which holds ids that would have to be resolved anyway, and the
unnamed root Lightroom hangs everything under is left out of the path -- it is
a container, not a keyword.

### O-39 · Keeping the index current, and a language that is remembered ✔ r30.0.0
Raised on 17 September 2026, reading r29.0.0's own advice to scan again:

> Can the index be updated at the press of a button, or optionally rebuilt? I
> could not find that. And it would be good if we could set German as the main
> language.

Neither existed. The window could read a *folder* in, or the folders a profile
remembered -- but a library sitting in the index whose folder was in no profile
could not be refreshed at all, even though the index records exactly where it
is. Nothing offered to start over.

**What looking for it turned up.** Reading a library again deleted every mark
and group membership in it. `marks` and `group_photos` hang on the index's own
row ids, a re-read replaces the photograph rows, and the foreign keys cascaded
the curation away with them -- leaving the group as an empty shell with its
name intact. It had been that way since r21.0.0 and nobody had noticed, because
re-reading a library is rare. Handing over an "update" button without fixing it
first would have handed over a button that quietly destroys somebody's work.

The fix is the photograph's `id_global`, which Lightroom keeps and a re-read
does not change: curation is written down against it before the photographs go
and re-attached once they come back. What cannot be placed stays in the stash
rather than being discarded -- a drive in a cupboard today may be plugged in
tomorrow, and throwing marks away in the meantime would be the one
irreversible act in a read-only tool.

**Four ways to keep it current**, deliberately distinct, none of them asking
for a folder:

| | What it does | What it costs |
| --- | --- | --- |
| Refresh everything | Re-reads every known library | nothing |
| Catch up the old ones | Only those behind the current detail level | nothing |
| Rebuild | Empties the index, reads every known library again | a library whose drive is absent drops out until it is scanned again |
| Discard everything | Empties it completely | marks, groups and saved searches too; cannot be undone |

**The language.** One preference file the whole suite reads -- three windows,
two terminal interfaces, four command lines. Before this each of them began in
English and offered a switch that lasted until it was closed, which is not a
setting but a chore. Guessed once from the computer's own setting before
anybody has chosen, and on macOS that means reading
`~/Library/Preferences/.GlobalPreferences.plist`: the shell reported
`LANG=C.UTF-8` and `locale.getdefaultlocale()` reported `en_US` on a machine
whose System Settings, and every other application on it, are German. A
graphical application gets no `LANG` at all.

### O-40 · One catalog instead of several ✔ r31.0.0, corrected in r35.0.0
Andreas, on being handed one reduced copy per library: could they not be put
into one catalog, so Lightroom has one thing to open instead of several to
import by hand? They can, as an **optional last step** of the export — it is
the riskiest thing this project does, rows from one catalog transplanted into
another, and it only ever touches copies the export made itself. Every id is
shifted into its own high range, including the base's, so a reference column
this code has not been told about leads nowhere rather than somewhere wrong.
The equivalence test in `tests/test_merge.py` is what turns the named list of
reference columns from a guess into something measured.

**Masking data is the one thing that cannot be combined.** `.lrcat-data` is a
RocksDB store; two of them in one directory are not a store. One comes along
whole — the largest — and where more than one library has one, the merge
refuses rather than hand over a catalog that opens and has quietly lost the
rest.

**What r35.0.0 corrected.** That refusal was right and invisible. It went into
the export log and the window then said "export finished", so Andreas ticked
the step, ran his export across four libraries that all keep masking data, and
got four copies and no explanation. The window now says plainly that the
catalogs were not put together, says why, and — for the mask case, which is
the one refusal a person can overturn — asks whether to merge anyway, naming
whose masks survive, what it costs and how much data has to be copied. Saying
yes takes the last step again on the copies already written, without redoing
the export. The command line already had `--accept-mask-loss` and now points
at it when it refuses.

**r42.0.0: not lost, recomputed.** The mask data that stays behind is not
gone for good. Lightroom Classic computes an AI mask again from the develop
settings, which still say what the mask is: *Update AI Settings* (⌥⌘U /
Ctrl+Alt+U), one photograph at a time or a whole selection in Grid view.
Andreas found it and confirmed it on a merged catalog on 19 September 2026.
The window shows the steps as soon as a merge has left mask data behind, and
under *Actions* at any time; the command line prints them. The reduced copies
also moved into a folder of their own, `Auswahl-Bibliotheken/`, so the export
folder holds what is opened and not everything it was made from.

### O-41 · Which libraries are behind, and walking them up ✔ r32.0.0
Andreas's own design, raised on 18 September 2026 once r31.0.0 had to refuse a
merge across Lightroom versions:

> A separate tool in the suite. It checks all the libraries on a drive, opens
> the outdated ones in Lightroom one after another, and gives the operator the
> chance to upgrade them. In LR-MetaSearch we could build this in as a tab of
> its own after the sources have been chosen.

Delivered as **LR-CheckVersion** (`lrcheck`), the suite's fourth tool, with a
tab of the same name in LR-MetaSearch.

**Why it matters more than tidiness.** Lightroom upgrades a catalog the first
time it opens it and writes a new file beside the old one; a library not
opened since stays where it was. Andreas's nine stood at three versions
(1400000, 1500000, 1504001). Two catalogs at different versions cannot be
merged, because columns are matched by name and whatever a newer schema holds
and an older one lacks would be dropped in silence — and only for the
photographs from the wrong side.

**The reference version is derived, not asked for.** The newest one present is
what Lightroom writes today, so nothing has to be opened to establish it, and
opening any library raises it by itself after a Lightroom update. The original
proposal was to open one deliberately to find out; it turned out not to be
needed.

**Two ways in, because the two callers know different things.** From
LR-MetaSearch the index already holds every library, its drive and its
statistics, so the answer is instant and no catalog is opened. `lrcheck`
pointed at a drive reads the catalogs where they lie — slower, and it finds
libraries the index has never seen.

**What it reports**, beyond the version: photographs, folders, virtual copies,
picked / rejected / unflagged, edited, star ratings 0 to 5, colour labels, and
whether the drive is attached, whether Lightroom has the catalog open, whether
a write-ahead log beside it holds changes the catalog file does not yet have
(a copy taken then silently lacks the last thing done), and how much masking
data sits beside it. Flags that have not been read yet are reported as *not
known*, never as nought.

**What it deliberately does not do.** Lightroom Classic has no scripting
dictionary — no `OSAScriptingDefinition` in its Info.plist, and it answers
only the standard commands every macOS application does — and its Lua SDK can
neither upgrade a catalog nor import another one. The upgrade dialog could
only be answered by driving the interface, finding a button by its position.
That breaks on the next Lightroom release, breaks silently, and breaks against
somebody's real library. So the tool opens the catalog and stops; the person
answers Lightroom's question.

### O-45 · Choosing by what was done to a photograph ✔ r41.0.0
Andreas, 19 September 2026: editing points as a selection criterion, above all
AI masks and masks. O-36 had already made *whether* a photograph has an AI mask
a flag on the command line; the window offered nothing, and nothing said
*which* kind.

**Delivered** as two value lists on the Search tab, *Masks* and *Edits*, with
the same counts, ticks and "counted under the other criteria" as every other
list, and as `--is mask=…` / `--is edit=…` on the command line. Masks: AI
subject, sky, background, people, object, landscape, brush, linear and radial
gradient, other — and *no mask*, which answers "what can a merge not lose?".
Edits: retouched, cropped, black and white, point colour, HDR.

**Read from the develop settings, never from `.lrcat-data`.** The meaning of
`MaskSubType` and `MaskSubCategoryID` was established against Andreas's nine
libraries, with the names Lightroom gives its own masks as the evidence and
never as the rule. Two things only the real data could say: the fields are
written in alphabetical order, so a mask's subtype sits *before* its `What`
(the first cut read after it and put all 85 AI masks under "other"); and
`hasRetouch` is a string of flags, not a boolean. `hasLensBlur` exists and was
zero in every library, so it is not offered until somebody has used it.

**Still open.** The export could use this to warn *before* it runs which
photographs would lose their AI masks in a merge, rather than after — see O-43.

## Ideas, not commitments

### O-15 · GUI ✔
Closed in r3.0.0: a Qt front end with all settings, per-folder decisions, a
native target-folder chooser and a progress bar. Rearranged into tabs in
r18.0.0, once it became clear the settings no longer fit in one window. `textual serve` would still be
a cheap way to reach the text interface remotely, if that is ever wanted.

### O-16 · More grouping criteria ✔ (in part)
Two different things were hiding under one number, and both are now done:

**Finding photographs by them** — LR-MetaSearch (r28.0.0 onward) offers ISO
band, focal length band, aperture, rating, colour label, flag, edited state,
keyword path, folder and name fragments as lists of the values actually
present, each with its count, chosen by tick rather than typed.

**Sorting folders by them** — LR-FolderCraft gained `{rating}`, `{label}`,
`{iso}` and `{focal}` in r34.0.0, so `{yyyy}/{rating}` or `{iso}/{camera_slug}`
build folders. The bands are the same table LR-MetaSearch searches by
(`bands.py`), because a library sorted into `ISO 800-1599` and then searched
for `800-1599` must find that folder.

Still out, and deliberately: **GPS location** needs a reverse-geocoding data
source and would make the tool depend on a service; **import session** is in
the catalog but means little once photographs have been reorganised once;
**`{orig_folder}` sub-patterns** wait for a real need.

### O-17 · Undo history / multiple journals ✔
Closed in r20.0.0. `lrfc history CATALOG` lists every run recorded beside a
catalog, newest first, with its structure, its folder and the `lrfc undo`
command for it; the window has the same list. An interrupted run is marked in
both. Confirmed here in r34.0.0 — like O-8, it had been built and not
struck out.

### O-18 · Catalog health report ✔
Closed in r34.0.0, in LR-CheckVersion rather than as `lrfc doctor`: that is
the tool that already walks every library on a drive, and one health report
per collection is worth more than one per catalog. Seven checks — root
folders that are not attached at all, files not where the catalog says (those
two ask the disk), photos whose folder is gone, duplicate names inside one
folder, capture times in the future, photos with no capture time, and folders
holding nothing.

A drive in a cupboard is told apart from lost files, and had to be: run
against Andreas's nine libraries it first reported 14,103 missing files in
one of them, when the catalog simply names `/Volumes/LR_Andy/` and
`/Volumes/Extreme Pro/` is what is mounted. True, and useless — the answer is
"attach the drive", and a five-figure count of lost photographs buries it.

Counts, not lists: the question "is something wrong, and how much" belongs
here, and "which photographs, exactly" belongs in LR-MetaSearch. Asked for
rather than always done (`lrcheck report --health`, a tick box in the window
and in LR-MetaSearch's CheckVersion tab), because the first check goes to the
filesystem and a cupboard full of libraries would make it wait. A check the
schema cannot answer is counted as unanswered, not as zero.

### O-19 · Preset sharing ✔
Closed in r34.0.0. `lrfc profiles --export NAME --to FILE` and
`--import FILE [--as NAME]`, with **Export…** and **Import…** beside the
profile list in both windows — LR-FolderCraft's profiles and LR-MetaSearch's
search profiles alike. A profile was always a JSON file; what was missing was
a way out of the folder the tool keeps them in, which is a different place on
every platform.

An import never replaces a profile of the same name without being told. The
file carries the revision that wrote it and a marker, so a JSON file that is
not a profile is refused rather than read into an empty one — plain JSON is
what half the world writes. What travels is the way of working, never the
library: catalog, target folder and the per-folder decisions stay behind,
because a folder id means one thing in one catalog and something else in the
next.

A shared collection of structures on the web is a different thing again, and
still nothing more than an idea.

### O-42 · The index's own location, from the window ✔ r46.0.0
Raised by Andreas on 18 September 2026 while asking where the index lives.
Seeing it was done in r39.0.0; changing it took a command line, which somebody
who opened the suite from a tile does not have.

**Delivered** as *Change place …* and *Standard place* on the Libraries tab and
as `lrms location`, remembered in the preferences for the whole suite.

**What the plain setting would have broken.** The index is not only a cache:
marks, groups and saved searches live nowhere else. So it is copied and checked,
and the old file stays. A place that is missing — its drive is in the cupboard —
is reported, never filled with an empty index. An open window keeps the index it
started with, because its hits carry ids that mean other photographs in another
one. And `scripts/move_mac.py` packs the index from wherever it is kept.

**Found on the way:** `lrms gui --index PATH` was documented and ignored.

### O-43 · Exporting in groups so no masking data is lost
Only one library's `.lrcat-data` can come along in a merge (see O-40). Since
r38.0.0 the one that comes is the one the merged photographs actually need,
which removes the loss in the common case — but where two libraries both have
masked photographs in the same selection, one of them still loses. The export
could offer to write **one merged catalog per group** instead, each group
holding masks from one library only, so nothing is lost and Lightroom is given
a handful of catalogs rather than one. **Next:** decide whether that is better
than the honest question it asks today; it trades one decision for several
files.

**Much less needed since r42.0.0.** Andreas found on 19 September 2026 that
Lightroom Classic computes missing AI masks again — *Update AI Settings*,
⌥⌘U, for one photograph or a whole selection — and confirmed it on a merged
catalog. What stays behind in a merge is therefore work for Lightroom, not a
loss, and the window now says how straight after the merge. Grouped exports
would save that step and nothing else; kept here in case a collection turns
up where recomputing is slow or not what the photographer wants.

### O-44 · Lightroom's previews are left behind on "Replace" ✔ r47.0.0
Replacing an export removed the catalog, its `.lrcat-data` and the two journal
companions. If Lightroom had opened that catalog, `<name> Previews.lrdata`,
`<name> Helper.lrdata` and sometimes `<name> Smart Previews.lrdata` stayed
beside it, belonging to a catalog that no longer existed.

**Delivered:** the dialog names them with their size and offers a tick to delete
them too, off by default. On the command line `--overwrite` names them and
`--overwrite-previews` removes them.

**Found on the way:** "Replace" never asked whether Lightroom had that very
catalog open. It now refuses while the `.lock` file is there, before the first
file is touched.

### O-48 · Reaching a thing from where it is shown ✔ r43.0.0
Andreas, 20 September 2026, after a day of using the suite: a launcher tile
should start its tool when the tile is clicked, not only its button; a right
click on a library should open it in Lightroom; a right click on a folder
should open a window there; and a finished export should offer to keep the
settings that produced it. Four wishes with one shape — the interface knew the
path and made him read it off a row and type it somewhere else.

**Delivered.** The whole tile is clickable and says so with the pointer. A
shared module (`gui/menus.py`, over the Qt-free `reveal.py`) puts *Open in
Lightroom*, *Show in Finder/Explorer* and *Copy the path* on six lists in
three windows; a library whose drive is in a cupboard says so instead of
failing. After an export — and its merge, if one was asked for —
LR-MetaSearch offers to keep the settings: into the chosen profile if it has
changed, as a new one if none is chosen, and silently not at all if nothing
has.

**It did not work at all until r44.0.1.** The menu object was collected the
moment each window finished building itself, because PySide holds a bound
method connected to a signal only weakly, so every right click did nothing
anywhere for one revision. And one window was left out entirely — O-47.

### O-49 · A window design of one's own ✔ r44.0.0
Andreas, 20 September 2026: "could we move to a window design based on light
turquoise tones? Perhaps even a settable colour scheme?"

**Delivered** as seven schemes under *Actions → Colours*, one choice for the
whole suite, remembered beside the language and settable from a terminal with
`lrcs --colours <name>` — which is the way back when a window has been left in
colours nobody can read. Turquoise dark is the default, because the suite is
used beside Lightroom and a bright window next to a dark one is a lamp in the
corner of your eye. The colours are data in `colours.py` with no Qt in them;
`gui/theme.py` alone turns a scheme into a palette, and a test holds that
line. Every scheme's contrast is checked by a test rather than by eye.

**What it cost to learn:** an application stylesheet makes Qt draw every tick
box itself, and without a rule that is a bare check mark with no box — an
unticked row showing nothing, which is r40.0.x returning by another door. The
theme draws them deliberately now. See also O-46, which is the part of the
wish that was not built.

### O-46 · A colour scheme per profile, not only per suite
r44.0.0 makes the scheme one setting for the whole suite, which is what
Andreas chose when asked. His reason for wanting schemes at all, though, was
that "a different colour setting would then be usable for different
applications" — and a *search profile* is what a different application looks
like here: "lila" is one way of working, a duplicate hunt is another. Hanging
a scheme on a profile would mean opening a profile changes the window's
colour, which is a strong and useful signal about which way of working is
loaded, and a jarring one if it happens without warning. **Next:** if it is
wanted, an optional `colours` field on a search profile, empty meaning *leave
the window as it is* — never a required one, or every old profile would drag
the suite back to whatever was default when it was saved.

### O-47 · LR-FolderCraft's window has a right click ✔ r45.0.0
Andreas asked for a right click "everywhere libraries are shown". r43.0.0 gave
it to three windows and left out the one that was there first; the r44.1.0
documentation audit found the gap.

**Delivered** on the catalog field (open in Lightroom, show, copy the path) and
on the folder table, whose rows answer with the folder's real path on disk.

**What the plain install would have broken:** a text field has a menu of its
own, and replacing it takes paste away from the very field a path is pasted
into. The entries follow that menu instead. *Open in Lightroom* is greyed out
while a worker runs, because a run may be writing to that catalog. And the
menu now asks its window for the language each time; it used to keep the one
the window was opened in.

**Left as it is:** the field's own entries (Undo, Cut, Paste …) come from Qt
and stay English in the German interface, as they always were.

### O-50 · A fifth tool: keywords out of the folder name ✔ r48.0.0
Asked for by Andreas on 1 January 2027: open a library and give every
photograph in a chosen subfolder the facts its path already states, as keywords,
wherever they are missing. **His conditions:** the library is on Lightroom's
current version first, and a copy is made before anything is written. Delivered
as **LR-KeywordCraft** (`lrkey`), see [16-keywords.md](16-keywords.md).

**The five questions, answered with defaults that can be changed:**

| Question | Default | To change it |
| --- | --- | --- |
| How is the date written? | always `2026-11-20` | `--date-format` |
| `Sommerurlaub - Sonnenuntergang`? | two keywords | tick in the window, `--keep-together` |
| Text of the folders above? | counts; `RAW` and the like never | tick in the window, `--innermost-only` |
| Folders without a date? | text and library, and the preview says so | untick the folder |
| Flat or under a parent? | flat | not offered |

**What Lightroom writes** was read off two of its own backups, 51,165
assignments on 10,027 photographs apart: the keyword, the assignment, the
photograph's touch counter and two derived tables that agree with the
assignments to the last row. No XMP block had changed, so the keywords reach
the files only through *Save Metadata to Files*.

**Confirmed in Lightroom by Andreas** on the same day, with a test library of
copied photographs: no message on opening, the new keywords with their counts,
and after taking the run back a keyword added by hand in between was still
there. The steps are in the last part of chapter 16. The first run on a library in
real use followed the same day: 220 assignments on 44 photographs, compared with
the backup, nothing lost.

**Addition r51.0.0, asked for by Andreas:** check names before they become
keywords, and another word for the library. Decided: no dictionary but a comparison
with the library's own keywords and folder names; nothing is ticked beforehand;
what was decided is remembered per library. Mistakes in meaning are not found. (The
dictionary came after all, as a second witness: O-54.)

### O-51 · Checking libraries for completeness, with help to put them right
Asked for by Andreas on 1 January 2027, explicitly to be prepared only: is a
library complete, on the current version, can every picture be found? And where
not, what helps?

**Proposal: not a sixth tool but an extension of LR-CheckVersion.** It reads
every library already, has seven health checks and a tab in LR-MetaSearch.
Correcting is left to the tools that already back up, keep a journal and can
undo; the check itself goes on writing nothing.

| Question | Today | Missing |
| --- | --- | --- |
| Current Lightroom version | LR-CheckVersion, upgrading included | nothing |
| Root folders reachable | counted | which one, holding how many photographs; an empty one is harmless but reported alike |
| Picture files present | only whether the *folder* is there | each single file, and the JPG beside a raw |
| Files that are not in the catalog | `orphans.py`, only while LR-FolderCraft reorganises | as a check; new photographs told apart from exports |
| Catalog file undamaged | only before and after writing | as a check |
| Latest backup | not checked | its age, and whether it can be read; Lightroom's zip may hold everything in `.lrcat-wal` |
| Picture files readable | not checked | empty and truncated files; the whole content only on request, it takes long |

**A finding about the check that exists:** "files not where the catalog says"
asks for the folder only. A single file gone from a folder that is there goes
unreported. That is to be fixed first.

**What nine real libraries show** (only read, in seconds): not one photograph is
missing from a reachable folder. Five have unreachable root folders, but only one
of those holds photographs: 127, whose path belongs to a former user account and
which lie on another drive under the same names. In the same library 12 JPGs are
missing beside their raws, and some 8,000 files are not in the catalog, nearly
all of them in folders for exports; 23 raws, however, lie right in the folders by
year. Without telling the folders apart, those 23 would drown. Four libraries
have no backup beside them.

**Help, exactly one per finding:**

| Finding | Help |
| --- | --- |
| root folder moved | hand over to LR-LinkRepair |
| empty, unreachable root folder | explain; remove it in Lightroom |
| a single file missing | look for it on the attached drives and show where it is |
| file not in the catalog | show the folder; take it in with *Synchronize Folder* in Lightroom |
| outdated version | the existing way through Lightroom |
| no backup, or an old one | explain how Lightroom makes one |

Nothing is deleted, and importing happens in Lightroom only.

**To be decided before building:**

1. Extend LR-CheckVersion, and does its name still fit then?
2. Which folders count as storage for exports? The list LR-KeywordCraft uses
   would be a start.
3. Are name and size proof enough for a file found elsewhere, or is the content
   needed?
4. From what age is a backup too old?
5. Only shown, or a list in a file to work through as well?

**Next:** settle the five questions, then start with the check per file.

### O-52 · Renaming subfolders, on the disk and in the catalog ✔ r52.0.0
Proposed by Andreas on 1 January 2027 and built: *Rename folders…* in LR-KeywordCraft,
`lrkey rename`, see [16-keywords.md](16-keywords.md). The library file keeps its name;
for that there is the substitute word.

**Decided:** a name that exists already is refused rather than merged. Other libraries
that use the same folder are named and not changed along. Keywords given already stay,
so rename first and add afterwards. The root folder is left to Lightroom.

**Confirmed in Lightroom** on the same day, together with Andreas on the test library,
renaming as well as taking it back. Not yet used on a real library.

**Addition r53.0.0, asked for by Andreas:** *History…* lists every run on a library and
takes back one or several, the newest first.

### O-53 · Listing, checking and correcting the keywords that are there
Asked for by Andreas on 1 January 2027: a page of its own in LR-KeywordCraft with every
keyword of the library and how often it is used, and the check for those too. His
workflow, which becomes the structure of the window:

1. Choose a library.
2. Check folder names and library name, rename folders where needed (r51, r52).
3. **Read the keywords that are there, group and check them, offer corrections.**
4. Add missing keywords out of library and folder names (r48).

**Proposal, in two steps.** First the page that only reads: keyword, parent, number of
photographs, sortable, searchable, with a list to a file. With it, groups that stand
out: nearly the same spelling, twice under different parents, unused, used only once,
very long, several names in one.

Then correcting: rename and merge, with backup, journal and undo. Unlike anything so
far this changes assignments that exist. What Lightroom writes for it has to be read
off its backups first, as for O-50 and O-52; above all what happens to synonyms,
keywords of people and smart collections.

**Limit:** whether a word that is spelled correctly fits the picture is not told by
comparing letters. The page can only group things so that a person notices.

**Traffic-light colours, asked for by Andreas,** on every keyword, with the reason in
words beside it so that the colour does not stand alone:

| Colour | Meaning | Example |
| --- | --- | --- |
| Red | very probably a mistake, with a proposal | spelled nearly like a much more frequent keyword; the same word twice in one place |
| Yellow | please look | used only once, unused, very long, several names in one, the same word under another parent |
| Green | nothing stood out, or confirmed by a person | |

Green does not mean "fits the picture". What somebody confirms is remembered beside the
library and not reported again.

**Step 1 done in r54.0.0:** the page that only reads, `lrkey keywords` and the list as a
file; described in chapter 16.

**Step 2 built in r55.0.0:** renaming, merging and splitting, `lrkey correct`. The backups
held no example, so it was read off the test library, step by step.

**Confirmed in Lightroom** on the same day, together with Andreas on the test library:
renaming, merging, and taking both back. On 2 January 2027 Andreas corrected
13 keywords of a real library, 6 of them split at commas; every assignment was as expected,
and Lightroom opened the library without a message. Left to Lightroom: people, and merging a
keyword with synonyms or with keywords below it.

### O-54 · A dictionary behind the checks ✔ r56.0.0
Asked for by Andreas on 2 January 2027, after slips without a counterpart had become
keywords and a folder had been given a wrong name on the tool's own proposal: the wrong
spelling was simply the more frequent one. Tried beforehand on 249 words of two real
libraries. The dictionary of macOS found the slips and also questioned names of towns and
people, so it only adds yellow hints and never the last word; what somebody calls right is
remembered.

**Left open:** a dictionary on Windows and Linux. Both would need a further package.

### O-20 · Localisation beyond EN/DE
`rules.py` holds month and weekday names in a dictionary keyed by language, and
`Check`/`TokenSpec` carry both strings inline. A third language means extending
those structures — the architecture is ready, the text is not externalised into
`.po` files yet, which it would need to be at that point.

## Answered questions

Kept so the reasoning is not lost.

| Question | Decision |
| --- | --- |
| Where do new folders go? | Both modes implemented; `in-place` is the default. |
| Which TUI framework? | Textual — widgets, mouse, and a path to Textual Web. |
| Python baseline? | 3.9, so macOS's own Python works with no install. |
| How far to go on the sample catalog? | Analysis and dry-run only; the live run stays with the user. |
| Rename or skip on collision? | Rename by default, with the catalog updated so nothing is lost. Every rename is in the plan, the report and the journal. |
| Is `file-mtime` a good default date source? | No. It is usually the copy date and would misfile photos silently. Opt-in only. |

## Open questions

**Q-1 · Should `apply` refuse `--ignore-lock`?** Safer, but it removes an
escape hatch for a stale lock file after a Lightroom crash. Perhaps require an
additional `--i-know-what-i-am-doing`.

**Q-2 · Should the unsorted folder be inside the anchor or beside it?** It is
currently inside, next to the day folders. Beside it would keep the sorted tree
clean.

**Q-3 · Should `apply` write a report file by default?** It currently writes
the plan into the reports directory. A machine readable *result* file could be
useful for automation.

**Q-4 · How should a resume distinguish "interrupted" from "finished"?** The
journal has `run-end`, but a hard power cut leaves none. Absence of `run-end`
plus a `catalog-commit` is ambiguous for exactly one instant.
