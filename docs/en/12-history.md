# Project history

**Revision r56.1.0 · Build date 2027-01-02**

The [CHANGELOG](https://gitlab.com/andy-freund/LR-CompanionSuite/-/blob/main/CHANGELOG.md) says what changed in each revision. This
document says **why**, and what happened in between: the decisions taken, the
tests run against real libraries, and the four occasions on which the tool was
wrong in a way that mattered.

It is written for whoever picks the project up later — including a future
version of its own authors — because the reasoning behind a fix is worth more
than the fix, and none of it is recoverable from the code.

## How this document came about, and what it can be trusted for

It was written **retroactively on 2026-08-23**, not kept as the work went along.
Entries from that date onward are written as the work happens.

That distinction matters, so here is exactly what it rests on:

| Part | Source | Reliable? |
| --- | --- | --- |
| Dates, order, what changed when | Commit history and tags | Yes — machine recorded |
| What each revision contains | [CHANGELOG.md](https://gitlab.com/andy-freund/LR-CompanionSuite/-/blob/main/CHANGELOG.md) | Yes — written at the time |
| Test results and their numbers | Run output, quoted in the commits | Yes |
| Reasoning, alternatives, what was learned | Reconstructed from the record | The account is faithful, but it is a narrative written afterwards |

So it is a companion to the change history, not a replacement for it. **To trace
an individual change**, use the tools that record it exactly:

```bash
git log --oneline --reverse          # every step, in order
git show v5.0.0                      # what one revision was
git log -p -- src/lrcompanion/planner.py    # one file's whole life
```

The CHANGELOG lists releases newest first. This document reads **forwards**,
oldest first, because it is meant to be read as a story rather than looked up.

---

---

## Every revision, in order

Eighty-eight revisions between 22 August and 20 September, from the core to
a suite of four tools. The times are when
each was released; a name appears where a revision carries one, since the
project rule makes every feature extension a major version and only those get
named.

For *what* changed, one line each is here; for *why*, read the sections below
and the [CHANGELOG](https://gitlab.com/andy-freund/LR-CompanionSuite/-/blob/main/CHANGELOG.md).

| Revision | Time | Name | What it was about |
| --- | --- | --- | --- |
| **r1.0.0** | 16:28 | Daybreak | The core: catalog reader and writer, planner, executor, journal, pre-flight checks, CLI. The write surface is fixed at five statements against four tables. |
| **r1.0.1** | 18:06 |  | AppleDouble companions `._X` are moved along. This change caused the first live run to abort. |
| **r1.0.2** | 18:23 |  | The exFAT fallback was dead code: `sqlite3.connect()` is lazy, so the failure came only at the first query. Fixed with a probe query. |
| **r1.0.3** | 18:30 |  | Measured what the kernel does on exFAT: it moves `._X` itself. On macOS the companion is now left alone; elsewhere it travels along. |
| **r1.0.4** | 19:42 |  | Pre-flight called `.lrcat-wal` a stale side file. Wrong and dangerous: a non-empty write-ahead log holds committed transactions. |
| **r1.0.5** | 20:05 |  | The cause of Lightroom refusing the catalog: the id counter was written as TEXT instead of REAL. The storage class is now read, preserved and verified. |
| **r1.0.6** | 20:41 |  | Detection of catalogs already damaged by r1.0.0 to r1.0.4. |
| **r2.0.0** | 22:19 | Wegweiser | Grown libraries: folder classification, dated versus topic, a granularity rule, and the decision callback front ends supply. The planner never prompts. |
| **r2.0.1** | 22:43 |  | A target root that does not exist yet is created, which is the whole point of a new tree. |
| **r3.0.0** | 23:19 | Weitwinkel | The graphical interface (PySide6/Qt) and runs spanning several root folders. Across volumes: copy, verify by SHA-256, delete. |
| **r3.0.1** | 00:08 |  | `lrfc` was not on PATH after installing. The installer now edits the shell startup file. |
| **r3.0.2** | 07:02 |  | The window was taller than a small screen. Settings scroll and the action row is pinned. |
| **r4.0.0** | 07:29 | Pruefstand | The installer verifies each component by importing it and advertises only what works. It had been offering `lrfc gui` without PySide6. |
| **r4.0.1** | 07:40 |  | A catalog whose root folder no longer exists was reported as a permissions problem. The disconnected path is now named. |
| **r4.0.2** | 08:08 |  | A repeated new-tree run was not a no-op and rolled itself back. The already-in-place check now compares paths only. |
| **r5.0.0** | 09:26 | Regelwerk | Folder rules, the `{folder_label}` token and the `resort` action. Thirty-nine folders become five lines. Simulation revealed that `resort` tore a session that ran past midnight. |
| **r6.0.0** | 10:22 | Klartext | The findings report: each cause with its file count, examples and the option that governs it. Plus the project history and reproducible screenshots. Found: `--lang de` before the subcommand had no effect. |
| **r6.1.0** | 10:41 |  | Documents numbered by weight, the same numbers in both languages. The history now states its own provenance. |
| **r7.0.0** | 10:56 | Gedaechtnis | The window remembers its settings. Not remembered: per-folder decisions (catalog ids) and the backup switch. Fixed: the target folder was unreachable because field and button looked disabled. |
| **r7.1.0** | 11:06 |  | The dividers between sections were nearly invisible. Also fixed: the log section had no size of its own since the findings table arrived. |
| **r8.0.0** | 11:29 | Rueckfahrkarte | The `relocate` action carries a folder across unchanged, and undo reaches the window. Fixed: a rule pattern matched only folders directly below the root. |
| **r8.0.1** | 11:50 |  | The menu entries were invisible on macOS: Qt does not support actions directly on the menu bar there. Undo is now also a button. |
| **r9.0.0** | 13:12 | Aufgeraeumt | Collect files not in the catalog, acknowledge the preconditions, a purpose line and About box, six logo proposals. Two of the sweep's exclusions were found only by testing. |
| **r10.0.0** | 13:50 | Signet | The mark, in two cuts with drawn letters. On the way: `logo-small.svg` drew nothing, because of a double hyphen inside an XML comment. |
| **r10.1.0** | 16:17 |  | The mark was invisible: macOS shows no icon in a window title bar. It is now inside the window. |
| **r11.0.0** | 16:33 | Vollstaendig | Cumulative date levels and the `refile` action. Plus a test requiring every action, token and flag in both language trees; it found three undocumented flags at once. |
| **r12.0.0** | 17:10 | Arbeitsweise | A switch for the commonest folder decision, and profiles that carry the way of working only: no catalog, no target, no rules, no escape hatches. |
| **r13.0.0** | 17:20 | Laufakte | One record folder per run, beside the catalog. A history, and a run can be undone only once. Fixed: two runs in the same second shared a folder. |
| **r13.0.1** | 17:33 |  | `leave` left nothing alone under new-tree: it was identical to `relocate` as soon as the target root differed. |
| **r13.0.2** | 18:31 |  | Three of the four TUI shortcuts never fired; Textual claims `ctrl+p` with priority. Escape did not close the confirmation dialog. |
| **r13.0.3** | 18:42 |  | A deliberate refusal was reported as a crash, with a traceback and the words 'Unexpected error'. |
| **r13.0.4** | 19:03 |  | The run record did not name the rules that shaped the run: it reused the profile's exclusion list, which is wrong for a record. |
| **r14.0.0** | 19:07 | Umschrift | ASCII names spell out umlauts instead of discarding them. `Straße` had become `Strae`. The existing test had enshrined the wrong output as correct. |
| **r14.0.1** | 20:33 |  | The romanisation did nothing: macOS hands back decomposed filenames, so the character map never matched. The same blindness affected rule patterns. |
| **r15.0.0** | 21:26 | Gleichstand | The text interface becomes a peer: seven missing settings, preconditions, history, undo, profiles. A parity test prevents the drift recurring. |
| **r15.0.1** | 21:46 |  | `refile` repeated a label the structure had already placed: `2026-06-18 Voelki Voelki`. |
| **r15.0.2** | 22:00 |  | A superseded plan could become the one that ran. The first attempt at fixing it was worse: a lambda around the slot made the connection direct rather than queued, and widgets were built on the worker thread. |
| **r16.0.0** | 22:17 | Wiederaufnahme | A run cut short can be finished. The direction follows from where it stopped, not from a guess. A new run is refused while one is unfinished. |
| **r16.0.1** | 22:37 |  | A completed reversal was reported as interrupted, because a later run had recreated the same paths. The false positive blocked sound libraries. |
| **r16.1.0** | 22:52 |  | The history names every released revision, and a test holds it to that. It had been covering 18 of 39. |
| **r17.0.0** | 23:—  | Beisammen | The collection folder for files not in the catalog moves into the target tree rather than staying in the source: a run's result had been split across two places. Fixed on the way: across a drive boundary the move would have failed. |
| **r17.0.1** | 06:30 |  | The list of runs showed placeholders instead of a path, and the clock was cut off at `06:1`. |
| **r17.0.2** | 07:20 |  | A repaired run was reported as interrupted again — and the files it offered to put back belonged to the standing run. Also: the window came back 640×480 with two panes collapsed. |
| **r17.0.3** | 07:50 |  | Undo could not find this morning's run: with the remembered catalog gone, the window said no runs were recorded and opened a chooser in a folder that has held no journal for revisions. It now names the real reason and starts where the journals are. |
| **r18.0.0** | 30 Aug | Übersicht | The window stacked everything in one scrolling column, so the structure, the options and the rules sat below the visible edge. Now five tabs, one per step, buttons in the order the work is done -- and profiles can be made and deleted rather than coming into being by typing a name nobody had used. |
| **r19.0.0** | 15 Sep | Fundort | An index across every library: 47 catalogs, 183,407 photographs, read-only. Catalog copies are matched by the overlap of their photo UUIDs -- a test with three photographs exposed that the first design worked only by luck. With it a duplicate report, and an export that copies and reduces catalogs rather than writing new ones. |
| **r20.0.0** | 15 Sep | Zu zweit | The project becomes a suite: **LR-CompanionSuite**, holding LR-FolderCraft and LR-MetaSearch, each with its own name, command, mark and window, plus a launcher. The configuration, index of 183,407 photographs included, moves with it. Fixed on the way: the r19 release had overwritten the verified catalog schema version with the tool's own. |
| **r20.0.1** | 15 Sep |  | An exported catalog would not open: Lightroom has kept a `.lrcat-data` directory beside the catalog since version 11, and the export left it behind. Found by Andreas in Lightroom — the only place it could have been. |
| **r20.0.2** | 15 Sep |  | The exported catalog opened but found no photographs: the source catalog names a drive that no longer exists. The export puts that right now — but only once six photographs are proven to be where it thinks. Also fixed: searching judged reachability by the catalog's drive rather than the photographs' folder. |
| **r20.0.3** | 15 Sep |  | The reduction had deleted the root folder's own row — nine folder rows became two. Folders are left alone now. The second fault in a row that only a look in Lightroom could find. |
| **r21.0.0** | 16 Sep | Sichtung | Curating joins the index: a photograph can be marked, a search kept under a name, and photographs grouped freely, all inside the same file that already spans every library. Nothing of it is written back to Lightroom, and none of it yet has a window or a terminal of its own. |
| **r22.0.0** | 16 Sep | Durchleuchtet | `.lrcat-data` turns out to be a RocksDB blob store, looked into rather than guessed at: its per-photograph keys are Lightroom's own mask digests, found embedded in the catalog's own develop-settings text. Which photographs carry an AI-based mask (Select Sky, Select Subject, Denoise) can now be searched for -- without opening the store itself, which stays exactly as opaque as O-29 already treated it. |
| **r23.0.0** | 16 Sep | Viergeteilt | LR-MetaSearch's terminal interface, the last of its three front ends still missing: Search, Libraries, Curating, Export, in the same order as the window. Sharing one index connection between threads turned out to fail outright -- each worker opens its own, the pattern the window's workers already used. |
| **r24.0.0** | 16 Sep | Zusammengeführt | A named group or an explicit id now reaches `find` and `export` directly -- `lrms export --group NAME --to DIR` is the whole command, where printing a group's ids and retyping them was the only way before. |
| **r24.0.1** | 16 Sep |  | Verifying r22.0.0 against a real, older library rather than the test suite's synthetic ones found what testing was for: `hasAIMasks`/`hasMasks` do not exist on every catalog, and referencing them unconditionally had failed the whole read. The scan checks first now. |
| **r25.0.0** | 17 Sep | Neuverknüpft | O-34: **LR-LinkRepair**, the suite's third tool -- proposed the same day the real, 47-catalog collection first turned up a drive doing double duty as a backup target. A candidate is only ever proposed once photographs the catalog names are proven to be there, the same proof `metasearch.relink` already used for exported copies; a drive marked as a backup is never touched at all. Applying repoints a *live* catalog for the first time in the suite -- verified backup, then a journal, then a single-column update, committed last -- and the run can be undone. Own command (`lrlink`), own tile and mark in the launcher, own window.  |
| **r25.1.0** | 17 Sep |  | Andreas opened the new window and could not tell what it wanted from him: a "Photos checked" count that said nothing about proof or failure, and no explanation of the workflow before a plan existed. The window now walks through the four steps up front, and the count reads "N photo(s) matched" or "none found nearby" rather than a bare number that meant one thing when proven and something else entirely when not. |
| **r25.1.1** | 17 Sep |  | Every window but LR-FolderCraft's showed the generic Python rocket in the macOS Dock: `setWindowIcon` had only ever been set on the window, and the Dock reads the application's icon instead. `lrcs`, `lrms gui` and `lrlink gui` now set it too. |
| **r26.0.0** | 17 Sep | Facettenreich | Andreas's own report using the search tab: a long one-column form, a keyword field that took typing and hoping, and two fields (ISO, focal length) simply missing. Now two columns plus a keyword panel listing every tag the index actually has with its count, camera/lens/library fields that suggest real values as you type, ISO and focal length as ranges, and "originals / include copies / copies only" in place of a checkbox that could not say the third of those. |
| **r27.0.0** | 17 Sep | Vorgemerkt | Two more things from using the window: the tabs read Search, Libraries, ... which is not the order the work happens in, and there was no way to save a way of working -- which folders, which criteria, which export -- under a name. Settings is now the first tab, loadable before anything else, holding named profiles that bundle remembered library folders, the full search criteria and the export target. The rest of the tabs now read Libraries, Search, Duplicates, Export -- read a library in before searching it. |
| **r28.0.0** | 17 Sep | Abgehakt | Andreas handed the project to a new assistant and named what was still missing: the search fields wanted typing and hoping, where a list of what the libraries actually hold -- with how often each value occurs, and boxes to tick -- was the obvious thing. r26.0.0 had done that for keywords alone and counted over the whole index; every field now has one, counted under the criteria already set, so choosing a camera changes what the year list says. A field never counts against itself, or the one value chosen could not be compared with what it was chosen over. Checked against the real 40,104-photograph index before the interface existed: 55 ms for the slowest list. Flags, the edited-or-not state and the keyword hierarchy need a fresh read of the catalogs and are r29.0.0 -- bundled there so the index is rebuilt once rather than twice. |
| **r29.0.0** | 17 Sep | Entschieden | O-38: what r28.0.0 could not offer, because none of it is in the index until the catalogs are read again -- Lightroom's flag, whether a photograph was ever developed, and the keyword hierarchy. All three confirmed in a real 51,496-photograph catalog before being promised, which is where the trap showed: the obvious column, `hasDevelopAdjustments`, is null for every single row, and its neighbour `…Ex` carries the answer. Two decisions shape the rest: an index is **never thrown away over a new column** -- it is migrated, and each catalog records what it was read for, so every interface can say what it does not know instead of counting unread photographs as unflagged; and a keyword branch counts photographs rather than keywords, because one photograph under two keywords of the same branch is one photograph. |
| **r30.0.0** | 17 Sep | Aufgefrischt | Andreas asked for the button r29.0.0's advice implied -- read the libraries in again -- and for German as the language the suite starts in. Looking for the first turned up what made it dangerous: re-reading a library **silently deleted every mark and group membership in it**, because those hang on the index's own row ids and cascaded away with the photographs, leaving the group as an empty shell with its name intact. Curation is now written down by Lightroom's own photo UUIDs, which survive, and re-attached afterwards; what cannot be placed waits rather than being thrown away. Four ways to keep the index current followed, none of which needs a folder chosen, because the index records where every library was. The language turned out to need reading macOS's own preferences: the shell said `LANG=C.UTF-8` and Python said `en_US` on a machine that is German throughout. |
| **r30.1.0** | 17 Sep |  | Andreas asked the three questions that keep documentation honest: was it adjusted, was the history kept up, is the generic prompt current? The first two were yes; the third was no -- only its test count had been touched, while three revisions' worth of hard-won findings had not gone in. They did. The asking also turned up `cd LR-FolderCraft` after cloning `LR-CompanionSuite`, in ten places including both READMEs and both installation pages: wrong since the rename in r20.0.0, at step two of the first thing a reader does. Three tests now hold the line -- the prompt identical in both trees, the findings present in it, and the documented directory the one git actually makes. |
| **r30.2.0** | 17 Sep |  | Andreas asked for the revision to be shown in every tool and on the launcher. It already was -- in the status bar, small and grey at the bottom edge of a window that is nearly eight hundred pixels tall, which is a good definition of not shown. It now sits beside each tool's name as well. Looking for it turned up worse: the launcher's screenshot in the documentation still showed **two** tiles and read r19.0.0, because every regeneration since r20.0.0 had reverted it as cosmetic noise -- three of those on this day, by the assistant that then found it. LR-LinkRepair has been in the launcher since r25.0.0 and in its picture since now. |
| **r31.0.0** | 18 Sep | Zusammengelegt | The export made one reduced catalog per library and left the putting-together to Lightroom, once per library. Andreas asked for that last step here. It is the riskiest thing the project does -- transplanting rows between catalogs that declare **no foreign keys at all**, where a reference column cannot be told from an ordinary number by its values (88 integer columns of a real library hold nothing but valid ids, `rating` and `dateYear` among them). So every id moves, the base's included: a column the named list missed then points at nothing rather than at the wrong row. Proven against the trusted subtraction path, table by table, on a real 51,496-photograph catalog. Andreas opened the results in Lightroom twice, and the second test -- his idea, built around AI-masked photographs -- found the worst defect of the lot: `.lrcat-data` is a RocksDB store, so copying a second one's files in beside the first adds nothing, and the merge would have quietly lost every AI mask but one library's. |
| **r32.0.0** | 18 Sep | Gleichstand | Andreas's own design, after r31 had to refuse a merge across Lightroom versions and his own nine libraries turned out to stand at three: a tool that finds which are behind and walks them through being upgraded. **LR-CheckVersion**, the fourth in the suite, with a tab of the same name in LR-MetaSearch. It reads and reports -- versions, photographs, folders, flags, stars, colours, and what else is worth knowing about a library -- and its one action is to hand a catalog to Lightroom so the person confirms the upgrade themselves. Not automated on purpose: Lightroom Classic ships no scripting dictionary and its Lua SDK cannot upgrade a catalog, so the dialog could only be answered by finding a button by position, which breaks silently against a real library. |
| **r32.1.0** | 18 Sep |  | Andreas, on seeing the new tab sitting last: should it not be third, after the libraries and before the search? It should. The tab says which libraries are behind, and a library that is behind cannot be merged with one that is not -- so at the export it is said too late. The same lesson as r27.0.0. The reordering also caught the screenshot script photographing tab number 2, which was no longer the search: it picks by name now. |
| **r33.0.0** | 18 Sep | Angedockt | Andreas opened the launcher and looked at it properly: the descriptions were cut off, LR-CheckVersion's tile did nothing at all when clicked, and could the suite not have an entry under Applications? The tile was a real defect and an instructive one -- the launcher matched the tool's key in a chain of `elif`, the fourth tool went into `TOOLS` and not into the chain, and the chain ended in a bare `return`, so it was silent as well as inert. A tool names its own window now. The cut-off text was a fixed tile height of 190 px against a description needing 75 where it had 64. And the suite now installs an application bundle on macOS, a .desktop file on Linux and a Start menu shortcut on Windows, each pointing at the one installation rather than copying it. |
| **r33.0.1** | 18 Sep |  | Andreas upgraded his libraries in Lightroom and LR-MetaSearch went on showing the old version, with nothing to press. Lightroom upgrades a catalog **in place** and tells nobody: all nine of his files had moved to 1504001 while the index still said 1400000 and 1500000 for six of them. The tab reads the version out of the catalog now -- the index still says where each library *is* -- flags the difference, and offers to read them in again. Two more found while fixing it: a file that is not a database took a whole drive's report down (connect is lazy, so the failure landed outside the guard, and a photo drive is full of AppleDouble companions), and the findings column silently dropped any finding its hand-kept list had not heard of. |
| **r34.0.0** | 18 Sep | Nachgereicht | Andreas went through the backlog and asked for the rest of it: O-16 corrected, then O-17, O-18, O-19, O-11 and O-8 -- across every tool where they apply. Two of the six were already built and never struck out (O-8 resume, O-17 history), which is its own finding: a backlog nobody closes stops being read. O-16 turned out to be two things under one number -- finding photographs by ISO, focal length, rating and colour (LR-MetaSearch, since r28.0.0) and *sorting folders* by them (LR-FolderCraft, new here: `{rating}`, `{label}`, `{iso}`, `{focal}`), out of the same band table, because a library sorted into `ISO 800-1599` must be findable by searching `800-1599`. O-18 went into LR-CheckVersion rather than `lrfc doctor`: six checks, counts rather than lists, and asked for rather than always done because one of them goes to the disk -- run against Andreas's own libraries the first version reported 14,103 files not where the catalog says, all in the one whose root is `/Volumes/LR_Andy/` while `/Volumes/Extreme Pro/` is mounted -- true and useless, so a drive in a cupboard is now counted as a drive in a cupboard. O-19: profiles travel as files now, in both tools, with a marker so a JSON file that is not a profile is refused. O-11: every file reported, and a cross-volume copy over 8 MB reporting its own progress in 4 MB steps. |
| **r35.0.0** | 18 Sep | Nachgefragt | Andreas ran his "lila" export with the merge ticked and got four reduced copies and no merged catalog. The merge had refused, and it was right to: four of his libraries keep masking data, `.lrcat-data` is a RocksDB store, and only one can come along whole. But the refusal went into the export log and the window's last line then said "export finished" -- so the step he had ticked looked like a step that had not run. Two things came of it. The window says plainly when the catalogs were not put together and why; and because this is the one refusal a person can overturn -- losing three libraries' masks may be perfectly acceptable, the photographs and develop settings come across either way -- it now asks, naming whose masks survive and how much data has to be copied, and takes the last step again on the copies already written. The refusal also became a class of its own rather than a message to be recognised by its words, which is what let the window tell it apart in the first place. And O-40 was written into the backlog: the merge shipped in r31 with its number only in a code comment, so the entry that would have described this limitation never existed. |
| **r36.0.0** | 18 Sep | Platzgemacht | Andreas: an export into a folder that already holds files of the same name should ask, and offer a way out. The old rule refused any folder that was not empty, which asks the wrong question twice -- a folder with somebody's notes in it is no obstacle, and a folder with last week's export in it is not a reason to walk away either. It now works out the names it is about to write and speaks up only when one is taken; the window lists them and offers Replace, Another folder or Another name, the last asking for the suffix or for the merged catalog's name depending on which of them collided. Replacing removes those catalogs, their .lrcat-data directories and the two journal companions -- never a pattern, never a sweep of the folder. The names come from a new `subset.planned()` that `build()` uses itself, because a warning about a name and the code that writes it must not be two separate rules. Confirmed against the `_TEST` folder from r35: four names in the way, all four listed. |
| **r36.0.1** | 18 Sep |  | Andreas pressed Replace and got `[Errno 2] No such file or directory: '._meta'`. The AppleDouble hazard a third time, in a third shape: macOS keeps a file's metadata in `._X` beside `X` on exFAT and removes the companion with its partner, while `shutil.rmtree` lists a directory once and then deletes entry by entry -- so the companion it had listed was gone when it got there, and because rmtree abandons a directory it could not finish, the mask store was left part-deleted. His copy lost exactly one empty directory, `meta`, which was put back. Removal now tolerates the vanishing entry, makes a second pass, and asks the filesystem whether the directory is really gone rather than assuming it. The merge's two cleanup paths used `ignore_errors=True` and would have failed the same way without saying anything; they share the helper now. Reproduced on the drive itself before and after: plain rmtree fails there on a copy of a real store, the new one does not. |
| **r37.0.0** | 18 Sep | Ausgenommen | Three reports from Andreas with one cause behind them: the export failed with "unable to open database file", a search for 83 lila photographs returned 164, and the export folder should not be scanned at all. His scan root is the whole drive and the export folder is on it, so the reduced copies came into the index as libraries of their own -- every photograph found twice, and then the export tried to reduce its own output back into the folder it was in. With Replace that meant one library's target was another's source, and the run deleted the file it was about to read. The error itself was older and worse: `Path("")` is `Path(".")`, which is truthy and exists, so every `if str(result.target)` guard let a library that contributed nothing through, and the merge was handed the working directory. An export folder now says what it is, with a marker file written before the first copy; scans walk past it, exclusions of one's own can be named by path or pattern, and libraries can be taken back out of the index -- which nothing could do before. Verified on his drive end to end: 83 photographs, four copies, one merged Lila.lrcat with 83 develop settings, integrity ok and 5.7 GB of masks carried across. |
| **r38.0.0** | 18 Sep | Namentlich | Andreas asked which photographs had lost their masking data. Answering it properly turned the rule over: the store that came along was the *largest*, and in his export that was 5.7 GB belonging to a library whose fourteen selected photographs had no masks at all -- it keeps that data for the fourteen thousand staying behind -- while the one library whose selection did carry masks had its store dropped. Ranked now by how many of the photographs *being merged* need it, his four libraries merge with nothing lost and nothing asked: 515 MB from shootings instead of 5.7 GB from a library with nothing to lose. Where something is lost it is now named -- file, library and folder, in a CSV beside the merged catalog, because that list is worked through in Lightroom afterwards and a log pane does not survive the window. Three faults surfaced on the way: the merge was writing into its own sources (shifting ids and folding duplicates are writes), which left one of them without its id counter and made a second run fail its own verification; a catalog without that counter was never given one, because an UPDATE matching no row succeeds; and merge.py opened catalogs with a hand-written `mode=ro`, which exFAT cannot lock -- the same "unable to open database file" catalog/db.py had known about since r1.0.4, now behind one shared `read_only()`. |
| **r39.0.0** | 18 Sep | Wiedergefunden | Andreas, on adding more external drives: should there be one index per drive, tied to its id? No -- one index across all of them is the whole point, because the question it answers is asked while the drive is in a cupboard, and a per-drive index could only ever search what is plugged in. But his fallback was the right instinct: nothing noticed a drive turning up. And checking turned up something worse. A catalog is stored with its drive's identity and its path *below the mount point*, "so it survives remounting" -- and nothing had ever read it that way. macOS mounts a second disk of the same name at /Volumes/Name 1, and every library on it then looked as though it had vanished. Measured on his own index: 0 of 9 libraries reachable, 9 of 9 after mending, without opening a single catalog. The window checks when it opens, mends what moved by itself and only mentions a drive nobody has read in -- mending is not a decision, reading a drive in is. |
| **r39.1.0** | 18 Sep |  | Andreas asked the question that had found a real gap once before: is the documentation actually up to date, the history included, and the generic prompt? It was not, in seven places. The architecture map had never heard of `bands.py` or `drives.py` -- nor of six top-level modules that had been there for dozens of revisions. The status table still opened with "r1.0.0 is complete" and counted nine command-line commands where there are thirteen, with no row for LR-CheckVersion at all. The resume prompt still described three tools. The versioning document showed r24.0.1 in every example. And neither the installation table nor the FAQ said where the library index lives -- the thing he had just had to ask about. Worst of the lot: the verification table, the record of what has actually been proven against real libraries, stopped on 15 September, although everything from r29 onward had been proven against his own. Thirteen rows added. The map now has a test that asks the source tree instead of trusting the list. |
| **r40.0.0** | 19 Sep | Angelegt | Andreas, about LR-MetaSearch's Settings tab: "I would not know how to start a new one." He was right not to. The only way to make a profile was to press *Save as…* and type a name that happened to be unused -- the same trap the folder window had until r19.1.0, where making one became its own button for exactly this reason, and the lesson had been written into the generic prompt without being applied to the second window. Several profiles over the *same* libraries is the ordinary case: the folders are named once, one profile looks for a colour, the next for five stars. New… now makes one, Save writes into the one that is chosen, and the list has a "(no profile)" row so that nothing chosen is a state the window can say something about. |
| **r40.0.1** | 19 Sep |  | Andreas: the star list in the Search tab has only one checkbox. A value list is counted under the other criteria already set and ignores its own selection while it does -- but not the "at least N stars" box beside it, which is a criterion about the very same field. With that box on five, the list offered "5" and nothing else: six values on his index without the box, one with it. The same flaw sat in every field with a typed twin (camera, lens, library, extension) and in the ISO and focal-length numbers beside their band lists. One table now names which criteria describe the same field, and a test checks every name in it exists. |
| **r40.0.2** | 19 Sep |  | Andreas, after r40.0.1: ticking still does not work -- "I can only choose all or nothing". Qt ticks a list row only when the click lands on its indicator, which in the macOS style is a box of about a dozen pixels at the far left; a click on the value itself did nothing. Reproduced on the real cocoa platform with QTest: text click unchanged, indicator click ticked. The dialog now toggles rows itself, anywhere on the row, once per click, with the space bar for the keyboard -- in the keyword tree too. The tests run offscreen with a different style, which is why none of them had noticed. |
| **r40.0.3** | 19 Sep |  | Andreas, a third time: the boxes are not shown, only the first in each list. Rendered on his Mac this time instead of reasoned about: Qt 6.10's macOS style draws an item view's tick box for the first row only, checked or not -- and a plain QListWidget from before any of this week's changes did exactly the same. So it had been his first report all along ("only one checkbox"); r40.0.1 and r40.0.2 fixed genuine faults next to it, and neither of them was this. The lists are drawn in Fusion now, which follows the palette in light and dark. The lesson is the cheap one: look at the picture before explaining it. |
| **r41.0.0** | 19 Sep | Maskiert | Andreas asked for editing points as a selection criterion, above all AI masks. O-36 had made *whether* a photograph has an AI mask a command-line flag; the window offered nothing and nothing said *which* kind. Two value lists now, Masks and Edits, with *no mask* among them -- the answer to what a merge cannot lose. The meaning of Lightroom's mask numbers was taken from his own nine libraries, with Lightroom's default mask names as evidence and never as the rule. The first cut read each mask's subtype *after* its `What`, but Lightroom writes the fields alphabetically, so it comes before; all 85 AI masks landed under "other" until the check against the names showed it. A column read through a truncated table (`1:122`, really `1:1225` black-and-white photographs) nearly passed for a bug the other way round. `hasRetouch` turned out to be a string of flags. Read into a copy of his index: 64 photographs with an AI mask, 37 of them a sky, in four seconds for nine libraries. Looking at the finished window then showed the new row below the visible edge: the criteria area had a fixed height of 330 pixels from when the form was smaller. It is measured from the form now. |
| **r42.0.0** | 19 Sep | Nachberechnet | Andreas brought the good news himself: Lightroom Classic computes missing AI masks again -- Settings > Update AI Settings, ⌥⌘U, one photograph or a whole selection in the Library grid -- and he confirmed it on a merged catalog. Every warning this project had written about AI masks "lost" in a merge had overstated the damage: the develop settings still say what each mask is, only its pixels have to be computed again. The window now shows the steps straight after such a merge and under Actions at any time, the command line prints them, and "lost" became "recompute in Lightroom" everywhere. He also asked for the reduced copies to go into a folder of their own, Auswahl-Bibliotheken, so the export folder holds what is opened; the marker stays one level up, so everything that asks whether a catalog is export output now looks in every folder above it. |
| **r43.0.0** | 20 Sep | Angeklickt | Four things from Andreas using the suite: a tile should open its tool wherever it is clicked, a right click on a library should open it in Lightroom, a right click on a folder should open a Finder window there, and a finished export should offer to keep the settings. All four were things the interface could have saved somebody and did not -- the path was there on the row, and reading it out of a table to type it somewhere else is exactly what a program is for. The menu lives in one module rather than in each window: six lists across three windows, and three copies of "Show in Finder" would have drifted apart. |
| **r44.0.0** | 20 Sep | Eingefärbt | Andreas asked for a window design based on light turquoise tones, and wondered whether the scheme could be chosen and kept in the settings. Seven of them now are, one choice for the whole suite, remembered beside the language. Dark by default, because the suite is used beside Lightroom and a bright window next to a dark one is a lamp in the corner of your eye while you are judging an exposure. Two things were learnt building it. Qt clears a style's name the moment that style becomes the application's, so the way back to the system look cannot be kept as a name read too late -- and a test that asserted on that name passed or failed depending on which tests had run before it. And a widget that re-tints itself when the palette changes asks which scheme is in force from *inside* ``setPalette``: noting the scheme afterwards meant the launcher's tiles kept the colour they had while the rest of the window changed. Every scheme's contrast is checked by a test rather than by eye; two accents were too pale and were darkened the first time it ran. One thing only looking could find: setting *any* stylesheet on the application makes Qt draw every tick box itself, and without a rule for it that is a bare check mark with no box -- an unticked row showing nothing, which is r40.0.x all over again. The theme now draws them: an outline when empty, filled with the accent when ticked. |
| **r44.0.1** | 20 Sep | — | Andreas: "the right click to open a library does not work here". It never had. PySide holds a bound method connected to a signal only weakly, and the object carrying the menu was built, connected and then stored nowhere -- collected as soon as the window had finished building itself, taking the connection with it. All six lists in three windows, silent since r43.0.0. It is now a `QObject` owned by its table. The reason nothing caught it is the more useful half: every test of the menu called the lookup method directly, so each one passed on a feature that did nothing. There is now one test that goes the whole way -- the signal, the lookup, the entries that come back -- and it was checked by reverting the fix and watching it fail. A second one counts a live menu under every list that has one. |
| **r44.1.0** | 20 Sep | — | Andreas asked for the documentation to be gone through on its own. Four audits ran in parallel over the two trees, the generic prompt, the history and the backlog, and what they found was mostly arithmetic that had quietly stopped being true: the English README said three tools and the German one said two, both preset counts said twelve where there are fourteen, the status tables said eight pre-flight checks where there are nine and a tenth, the build-date badges had sat on 17 September since r38, and the versioning chapter quoted r43.0.0 to explain where the single source of truth lives. Six `lrms find` options were documented nowhere at all. Three claims were wrong in the other direction -- this project's own words about its right-click menu said "seven lists in four windows" when there are six in three, because LR-FolderCraft's window has none (now O-47). Every one of these had a test that was supposed to catch it and could not: the flag check descended exactly one level of subcommand, and the versioning check was satisfied by the revision header at the top of the very file whose example had drifted. Those two are fixed, and three more were added -- the revision rows must be in order, the tool count in prose must match `TOOLS`, and the number of right-click lists must match the code. |
| **r44.2.0** | 1 Jan 2027 | — | Andreas asked for the project to be moved to another MacBook, to be used and maintained there from now on. `CLAUDE.md` had claimed that nothing beyond the repository was needed, which was true of the work and not of the workshop: settings, profiles, the index, the assistant's memory and the chats of two days in Copilot existed on one machine only, and the repository is public. `scripts/move_mac.py` packs them privately, restores them without overwriting, installs both environments and checks the result. Rehearsed in a fresh clone with an empty home. |
| **r44.2.1** | 1 Jan 2027 | — | The first session on the new Mac checked the move and found it complete, and three older faults beside it. `lrms status` warned that the libraries came from different Lightroom versions while listing nine on the same one: it counted the file Lightroom leaves behind after an upgrade, which the index already knew to be a copy. Four window tests passed and then aborted the process, because they left a window open with a worker still running; it only showed once the suite was split into parts. And the development chapter still listed as not done two things Andreas had done in August. |
| **r45.0.0** | 1 Jan 2027 | Griffbereit | O-47: the right click reaches LR-FolderCraft, so it now works in eight places in four windows. It had been filed as "an install and two lookups, not a design", and that was nearly true. Three things would have gone wrong with the plain install: the catalog field would have lost cut, copy and paste; Lightroom could have been offered a catalog in the middle of a run that was writing to it; and the menu kept the language of the moment the window opened, a fault the other three windows had carried since r43.0.0. |
| **r46.0.0** | 1 Jan 2027 | Ortswechsel | O-42: the place of the index can be changed from the window and with `lrms location`, for the whole suite at once. Every tool already asked one function where the index is, so the setting itself was one line; the work was in what it could destroy. Marks and groups exist only in the index, so it is copied and checked and the original stays; a place whose drive is missing is reported rather than filled with an empty index; and an open window keeps the index its hits came from. On the way it turned out that `lrms gui --index` had been documented and ignored. |
| **r47.0.0** | 1 Jan 2027 | Aufgeräumt | O-44: replacing an export names the preview folders Lightroom has put beside the old one, with their size, and deletes them if asked. A look at the real drive showed a third kind the backlog had not mentioned, *Smart Previews*, and one export that already had such folders. It also raised the question nobody had asked: what if Lightroom has that catalog open right now? "Replace" would have deleted it all the same. It refuses now. |
| **r48.0.0** | 1 Jan 2027 | Stichwort | O-50: a fifth tool, LR-KeywordCraft, turns what the folder names say into keywords. Andreas gave the rule, the example and two conditions: a library on Lightroom's current version, and a copy first. What Lightroom writes was not guessed but read off two of its own backups with 51,165 assignments between them: six tables, two of them derived, and no XMP. Its undo removes the rows of the run instead of restoring the copy, so that work done in Lightroom since survives. On exFAT the undo first refused its own result, because SQLite leaves a one-byte `-wal` there after a clean close; anything shorter than that log's header now counts as empty, in LR-CheckVersion too. The right click works in nine places in five windows. `move_mac.py` would have put the catalog copies of run folders into the small settings package; they travel with the backups now. |
| **r49.0.0** | 1 Jan 2027 | Ampel | During the first joint test of LR-KeywordCraft Andreas asked for a progress bar and a traffic light on the check at the end. The bar is measured: copying and comparing the library file is most of the wait, so most of the bar is that. Yellow and red are kept apart on purpose, "refused, nothing touched" is not "the check failed". The same test cost the Dock its icon: the installer deleted the application bundle on every update, and writes over it now. |
| **r50.0.0** | 1 Jan 2027 | Brücke | The joint test passed: Lightroom opens what LR-KeywordCraft wrote without a word. Andreas's next wish was a button to get there. It brought a second thing with it: as soon as Lightroom has the library, "Ready" is no longer true, so the window looks again whenever somebody comes back to it, and keeps the ticked folders. |
| **r51.0.0** | 1 Jan 2027 | Lektorat | After the first run on a library in real use Andreas asked for proposals for better names before they become keywords: slips, long names, and another word for the library. The obvious means was the dictionary macOS brings. On the folder names of nine real libraries it found two or three slips and wanted to turn about twenty towns and people into other words. The comparison is now with what the library itself says: its keywords and the other folder names. Nothing is ticked beforehand. |
| **r52.0.0** | 1 Jan 2027 | Türschild | O-52: renaming folders on the disk and in the library together, proposed by Andreas. What Lightroom changes was in its own backups already: six renamed folders, and only their path was different. The same catalogs showed a trap: on an exFAT drive `ü` is two characters, on the internal disk one, and the catalog always follows its disk; so the new name is read back from there. Also proposed by Andreas, the remembered corrections now lie beside the library instead of in the computer's settings. |
| **r53.0.0** | 1 Jan 2027 | Fahrtenbuch | Renaming is confirmed in Lightroom. After taking it back Andreas asked for a list of earlier runs and a way to take back one or several; until then the window offered the last one only. The journals held everything already. Several always go from the newest to the oldest, since only that way does a folder renamed twice find back to its first name. |
| **r54.0.0** | 1 Jan 2027 | Sichtung | O-53, first step: the keywords a library has already, on a page of their own, with the traffic-light colours Andreas asked for. Red is kept for two cases only, a spelling with a clear majority against it and the same word twice in one place; a list that is red all over is not read. The same word under another parent was planned as red and became yellow, since Lightroom allows it and people do it on purpose. |
| **r55.0.0** | 1 Jan 2027 | Rotstift | O-53, second step: renaming and merging keywords. 58 of Lightroom's backups held not one renamed or deleted keyword to read it off, so Andreas did each step by hand on the test library and it was compared before and after. Lightroom refuses to rename to a name that exists; merging is therefore something the tool offers and Lightroom does not. What was not seen is refused: people, and merging with synonyms or keywords below. |
| **r56.0.0** | 2 Jan 2027 | Wörterbuch | O-54: a dictionary behind the checks. Until now a slip was seen only if the library held the right word more often; where the slip was the more frequent one, it was even proposed as the better name, and folders were renamed that way. The spell checker of macOS had been turned down in r51 because it wants to change towns and people into other words. It is heard now, but only as a witness: yellow at most, left out of *Tick all*, silenced by one click for each word, and with the power to stop a wrong proposal |
| **r56.0.1** | 2 Jan 2027 | Wörterbuch | The check after the first corrections on a real library asked what the next run would add, and found four old names on their way back. Three came from decisions remembered earlier that named the corrected keyword among others. They follow the correction now; what they said before is kept, because from the new text alone an undo cannot tell a word put in from one that stood there |
| **r56.1.0** | 2 Jan 2027 | Wörterbuch | With Lightroom open LR-KeywordCraft showed two empty pages, and Andreas took it for broken right after an update; the one line that explained it was not noticed. He asked for a warning. It is a coloured notice and no dialog, because the window finds out by itself when the library is free, and a dialog would only be one more thing to click away |

---

## 2026-08-22 — the brief

Andreas Freund asked for a tool that reorganises a Lightroom Classic folder
tree — by capture date, camera, calendar week, in freely combinable levels —
**without losing the catalog connection**. Develop settings, virtual copies and
collections had to survive.

Decisions taken at the start, all of which still hold:

| Decision | Why |
| --- | --- |
| Edit the catalog database directly | There is no alternative. The Lua SDK cannot move a photo between folders; Finder can move files but leaves every photo missing; dragging in the Folders panel is correct but manual. |
| No core module knows about a user interface | So a command line, a text interface and a graphical one are three thin front ends over the same three calls, and a fourth costs nothing. |
| Every feature extension is a major version | The user's rule. It makes the revision number say *how much has changed* rather than how carefully it was numbered. |
| Dual licence GPL v3 and MIT | The user's requirement. |
| Everything documented in English and German | The user's requirement. Both trees are complete, not one translated on demand. |
| Commit and push every intermediate state | The user's requirement, and it turned out to matter: the id-counter defect below was diagnosed by comparing tagged revisions. |

### r1.0.0 — the core

Catalog reader and writer, planner, executor, journal, pre-flight checks, CLI.
The write surface was fixed at five statements against four tables and has not
grown since; a test asserts it.

---

## 2026-08-22, afternoon — the first real library

Test library: `2019.lrcat`, 9,489 photos, 337 GiB, on an exFAT external drive.
A full copy was made first, on the user's initiative.

**The first live run aborted at file 850.** Cause: macOS AppleDouble companions.
On exFAT the kernel moves `._X` together with `X` on rename, and the tool moved
it a second time, onto a file that was already there.

This was then got **wrong twice**:

- **r1.0.1** moved `._X` explicitly. That was the change that caused the abort.
- **r1.0.3** measured what the kernel actually does on exFAT and made the
  behaviour platform-aware: on macOS, leave the companion alone; elsewhere `._X`
  is an ordinary file a rename leaves behind, so it must be carried along.

The lesson recorded in the generic prompt: *measure what the platform does
before compensating for it.*

**r1.0.2** fixed a fallback that had never run. `sqlite3.connect()` is lazy, so
the `mode=ro` connection that exFAT cannot support did not fail until the first
query — by which time the `immutable=1` fallback had been skipped. Fixed with a
probe query.

### r1.0.4 — dangerous advice, twice followed

Pre-flight called `.lrcat-wal` and `.lrcat-shm` "stale side files" to be
cleared. That is wrong: a non-empty write-ahead log holds committed
transactions. The tool said so, and its own author acted on it twice. The check
and the documentation were corrected, and the FAQ now states plainly that a
non-empty WAL must never be deleted.

---

## 2026-08-22, evening — Lightroom refuses the catalog

After a migration that reported success and passed verification, **Lightroom
would not open the catalog**: "cannot be opened because of an unexpected error."

The diagnosis took three experiments run by the user:

| | Setup | Result |
| --- | --- | --- |
| Test A | Migrated catalog, copied to APFS | Lightroom tries to repair, does not open |
| Test B | Original catalog on exFAT | Opens, but finds no photos |
| Test C | Migrated catalog, one value cast back to REAL | **Opens, all photos selectable** |

Test C identified the cause exactly. `Adobe_variablesTable.Adobe_entityIDCounter`
had been written as **TEXT** instead of **REAL**. SQLite is happy to store a
number as text in a column with no strict type; Lightroom is not. One value in
one row, in a table that has nothing to do with folders, made the entire catalog
unopenable.

**r1.0.5** reads the stored type before writing, writes back in the same storage
class, and verifies afterwards that the class did not change — refusing to
continue if it did. Two tests now guard it: one for the counter, one asserting
that a whole run changes the storage class of no existing row anywhere.

**r1.0.6** added detection for catalogs already damaged by r1.0.0–r1.0.4, so an
affected library can be identified rather than merely failing.

Two further findings from the same episode:

- **The verification was blind.** It read with `immutable=1`, which ignores the
  write-ahead log — so it validated a view Lightroom would never see.
- **The tests were writing into the user's real configuration directory.** An
  autouse fixture now redirects every user path.

### The migration, repeated and verified

With r1.0.5 the user restored the copy as a fresh original and the run was
repeated. It was then verified independently: integrity check, foreign keys,
the folder tree, every path, storage-class drift across 272,962 rows, a hash
over the develop, keyword and collection tables, and the WAL checkpointed.

**Lightroom opened it, and the photos were selectable in their new folders.**

---

## 2026-08-22, night — what a grown library actually looks like

The user's next requirement: real libraries have subfolders, and a folder that
already carries a date must not be moved or renamed. Asked whether these should
be global switches, the answer was **case-by-case consultation of the
operator**.

**r2.0.0** added folder classification — dated versus topic, with a granularity
rule so that a folder called `2019` is no answer to a request for day folders —
and the decision callback that front ends supply. The planner itself never
prompts.

**r3.0.0** added the graphical interface (PySide6/Qt, chosen by the user over
the alternatives) and support for runs spanning several root folders, after the
user asked whether the tool works across all reachable drives and whether
moving integrates copying across volumes. It does both: same volume is an
atomic rename, across volumes is copy, SHA-256 verify, delete.

---

## 2026-08-23, morning — the installation, from the user's side

Three defects reported by the user from a real installation, none of which any
test could have found:

- **r3.0.1** — `lrfc` was not on `PATH` after installing. The installer now
  edits the shell startup file. (My first verification of the fix was wrong:
  `zsh -l -c` does not read `.zshrc`.)
- **r3.0.2** — the window was taller than a small screen. Settings now scroll
  and the action row is pinned.
- **r4.0.0** — the installer advertised `lrfc gui` without having installed
  PySide6. It now verifies each component by importing it, and only advertises
  what actually works. A `components` file records what was wanted, so `--check`
  can tell "never installed" from "broken".

**r4.0.1** — pre-flight blamed permissions for a catalog whose root folder no
longer exists. It now names the disconnected path, which is the actual problem.

**r4.0.2** — a repeated `new-tree` run was not a no-op: whether a photo was
already in place was decided by comparing paths *and* requiring in-place
placement. Running the same migration twice therefore planned every file as a
move onto itself and rolled the whole run back.

### The second real test

The user ran the 2019 library again through the GUI, this time into
`camera/year/month/day`. Lightroom opened the result without complaint. The
user then edited a photo to confirm the library was genuinely workable — the
2022 develop history was intact.

---

## 2026-08-23, midday — the master catalog

A second library, `Masterkatalog.Neu.lrcat`, 51,049 photos, on a different
drive, with a genuinely complex structure: 16 topic folders (`_extern`,
`_fineart`, `_in_Arbeit/2020…2026`, `raw2020…raw2026`) and 23 dated folders
carrying descriptive text under `raw2026`.

Two things were established before anything ran:

- **The catalog is disconnected.** It records `/Volumes/LR_Master/mobileRAW/`
  while the drive is mounted as `/Volumes/Extreme Pro`; 0 of 51,049 paths
  resolve. The copy itself was verified complete — all 51,049 files present
  under the substituted path, a 300-file sample all non-empty. It must be
  reconnected in Lightroom before any run.
- **Five of the six root folders hold no files at all** — import leftovers.

Asked what should happen to the structure, the user's answer named four
distinct intentions across 39 folders. The vocabulary the tool had could not
express them, which produced **r5.0.0**:

- `resort`, an action that rebuilds a folder *where it stands*, below its own
  parent — neither `consolidate` nor `sort-inside` could say that;
- `{folder_label}`, the descriptive text after a folder name's date, with empty
  levels collapsing so the token is usable as a level of its own;
- an ordered rule list, first match wins, so 39 folders are five lines;
- the move log beside the library (O-24) and the preparation page (O-21, O-22).

### A fault the simulation caught

Simulating the new rules against a scratch copy of the master catalog — before
writing a single byte — showed `resort` filing each photo by its own date, which
tore `2026-06-27 Test 150mm Spiegelobjektiv` in two because twelve of its frames
were shot the evening before. That is precisely what the user had said must not
happen.

`--mismatch-action leave` now governs `resort` as well. 1 of 23 sessions split
before the fix, 0 after. **The fault is invisible in the counts and does not
occur in any synthetic catalog** — only a real library has a shoot that runs
past midnight.

### And one found by reading the output

Checking that report in German revealed that `lrfc --lang de plan X` ran in
English. Every sub-parser redeclares the global flags, and a sub-parser's
default overwrites what the top level already parsed. `--debug` before the
subcommand was silently ignored too, since r1.0.0.

---

## 2026-08-23, afternoon — plain words

Two questions from the user, each of which found a gap.

**"Does the interface show which exceptions were found, so preferences can be
set on them?"** — Only inadequately. Warnings sat on the same line as the
counts, and the exceptions were *one* number, "skipped". That is as good as no
report at all. **r6.0.0** gives each cause its own entry with the file count,
examples and the option that governs it — a table of its own in the graphical
interface, a section of its own on the command line.

**"We have no history file."** — True. This document is the answer.

Checking the new output turned up two old faults: `lrfc --lang de plan X` ran in
English, because every sub-parser redeclares the global flags and their defaults
overwrite what the top level already parsed (since r1.0.0, and `--debug` with
it). And German messages used ASCII substitutes for umlauts while the graphical
interface's own text used real ones — the two stood side by side on screen.

**r6.1.0** numbered the documents by weight, at the user's request, with the
same numbers in both languages.

---

## 2026-08-23, late afternoon — the return ticket

Two more requests, and the second is the one that mattered.

**"Could a topic folder be moved to the new location unchanged?"** — It could
not; every action either sorted the folder's contents or left them alone. The
`relocate` action fills the gap, for material that should come along without
being touched.

**"Could we build a rollback?"** — It had been there since r1.0.0, and could be
reached only from the command line. A rollback the operator cannot reach from
the window they actually use is a rollback they will not have when they need
it, so **Undo a run…** went into the menu bar. Reversing means files and
catalog together: the moves are undone in reverse order, the created folders
removed if empty, and the catalog restored from that run's own backup.

Writing the first `relocate` test against a nested folder exposed an older
fault: a rule pattern only ever matched folders sitting directly below the
root, so `_extern` found `_extern` but not `raw2019/_extern`. No run had shown
it, because the master catalog happens to keep `_extern` at the top.

---

## 2026-08-23, afternoon to night — what using it turns up

From r7 to r16 barely a revision came out of a plan. Nearly every one existed
because the user was using the tool and something was wrong.

**What the interface would not give up.** The target folder could not be
reached, because field and button *looked* disabled (r7.0.0). The dividers
between sections were all but invisible (r7.1.0). The menu entries were missing
entirely on macOS, where Qt does not support actions directly on the menu bar
— which made the undo just built unreachable (r8.0.1). And the newly chosen
mark was nowhere to be seen, because macOS shows no icon in a window title bar
(r10.1.0). Four times the same shape: built, present, unusable.

**What only real data showed.** A rule pattern matched only folders directly
below the root (r8.0.0). `leave` left nothing alone under new-tree, being
identical to `relocate` (r13.0.1). The run record did not name the rules that
had shaped the run, so the result could not be explained from it (r13.0.4).
`Straße` became `Strae`, the sharp s vanishing outright (r14.0.0). And the fix
for that did nothing, because macOS hands back decomposed filenames and the
character map never matched (r14.0.1).

**Two tests that enshrined the wrong answer.** The ASCII test asserted
`"Grun Strae"` as correct: it had not caught the defect, it had recorded it.
And the test for the romanisation used a source literal, which cannot produce
the decomposed form at all.

**And fixes worse than the fault.** To discard a superseded plan I passed a
ticket through a lambda around the slot, which removed the QObject receiver, so
Qt made the connection direct rather than queued and widgets were built on the
worker thread. The folder decisions silently stopped working (r15.0.2). And the
first detector for interrupted runs read the state from paths; a later run into
the same target turned that into a false positive that blocked sound libraries
(r16.0.1).

**Guards rather than good intentions.** Three times the answer was not a fix
but a check that makes the regression impossible: that every action, token and
flag appears in both language trees (r11.0.0); that both interfaces can set the
same settings and every writing interface offers preconditions, history and
undo (r15.0.0); and that this history names every released revision.

**Finally, the interruption.** Driving the window from a script I killed a
process partway through a reversal: 27,660 files back, 23,050 still at their
new paths. Recoverable, because the catalog is restored last — but nothing in
the tool said so or helped. That became r16.0.0.


---

## 30 August 2026 — the window no longer fitted in a window

Andreas reported that the settings were too many for one window. They were.
Everything was stacked in a single scrolling column: the window showed the
catalog and hid the structure, the options and the rules below the visible
edge, behind a scrollbar nobody had reason to suspect.

The prehistory is the interesting part. This exact problem had been reported
once before — then as "the collapsible sections are hard to find" — and the
answer had been to make the dividers easier to grab: wider, with a rule, a
cursor and a tooltip. A better handle on the wrong shape. Only r18.0.0 changed
the shape.

**r18.0.0 "Übersicht"** put the window into five tabs, one per step of the
work, and left the mark, the profile row, the log and the buttons in place. The
log stayed outside the tabs deliberately: it is where an error appears, and an
error behind a tab is an error nobody sees. The buttons got the order of the
work and a rule between forward and back — *Undo* had been sitting next to
*Apply* as though it were the next step.

Building it produced a fresh instance of the same mistake at once: after a plan
the window brings the result forward, which is helpful — except that changing a
rule re-plans *automatically*, so it would have thrown the operator out of the
folder table on every rule. The same crowding in a different coat.

Profiles were straightened out in the same pass. Until then a profile came into
being by typing a name nobody had used yet and pressing *Save* —
undiscoverable, and a typo silently made a second one.

Incidentally: the test suite was taking ten minutes instead of eighteen
seconds. One test hung on a modal warning, and that had gone past me as "the
GUI tests are just slow".

## 15 September 2026 — four wishes, and which one had to go first

Andreas came with four: edit keywords automatically, derive them from file and
folder names, build a new catalog out of a search, and index keywords across
every library. Explicitly asking to agree and document before anything was
built.

Checking against the real catalogs first settled three of the four:

| Question | Finding |
| --- | --- |
| How many libraries? | **48** across several drives, some 135,000 images |
| Keyword hierarchy | two levels at most; `genealogy` is a path of digit-count-prefixed ids — 577 of 577 read that way |
| Count bookkeeping | `imageCountCache` is `-1`; Lightroom recomputes it |
| Copies detectable? | yes, via `Adobe_images.id_global` — the trial found a pair with **different image counts** (3296/3298) |

**The first wish was deferred entirely**, at Andreas's decision. The reason
deserves recording: the tool is as safe as it is because it **touches no photo
row**. Keywords hang directly off the images through `AgLibraryKeywordImage`
and break that promise. The index, by contrast, only reads.

**r19.0.0 "Fundort"** brought the index: 47 libraries, 183,407 photographs,
1,054 keywords, read in 26 seconds without opening a single image file. A guard
test seals the new package off from the folder path — `cli.py`, `planner.py`,
`executor.py` and `folders.py` may not so much as import it.

Recognising copies was the most instructive part. The first design hashed a
sample of photo UUIDs. It worked against the real catalogs — and **only by
luck**: ordered by UUID, photographs added later scatter evenly through the
sample. A test with a library of *three* photographs exposed it. Insertion
order plus an overlap test instead of equality took the count of recognised
copies from three to six, all genuine.

The export runs deliberately backwards: rather than writing a catalog, copy the
existing one and remove from the copy what was not selected. What survives was
written by Lightroom itself.

## What the real tests have shown

All runs against `Masterkatalog.Neu.lrcat`, 51,049 photos, 2.36 TB, unless
noted otherwise.

| Date | Library | What was run | Result |
| --- | --- | --- | --- |
| 22 Aug | `2019.lrcat`, 9,489 | first live run | aborted at file 850 — AppleDouble collision |
| 22 Aug | `2019.lrcat` | repeated | ran and verified, **Lightroom refused the catalog** |
| 22 Aug | `2019.lrcat` | after r1.0.5 | ran, **Lightroom opened it**, photos selectable |
| 23 Aug | `2019.lrcat` | `camera/year/month/day` via the window | opened, a photo edited afterwards |
| 23 Aug 11:40 | master catalog | `{yyyy}/{mm}/{dd}`, command line | 51,049 moved, Lightroom opened, undone |
| 23 Aug 16:52 | master catalog | cumulative date levels | verified, undone |
| 23 Aug 17:34 | master catalog | all four folder actions at once, orphans | verified, undone |
| 23 Aug 18:50 | master catalog | window, with per-folder decisions | verified, undone |
| 23 Aug 20:25 | master catalog | window, ASCII names | showed the romanisation was not firing |
| 23 Aug 21:05 | master catalog | window after r14.0.1 | `Voelki` correct, undone |
| 23 Aug 21:35 | master catalog | **text interface**, writing | 50,709 moved, undone via `Ctrl+Z` |
| 23 Aug 21:40 | master catalog | **command line**, `{folder_label}` + `refile` | exposed the doubled label |
| 23 Aug 22:24 | master catalog | **window** after r15.0.2 | verified, undone |
| 23 Aug 22:31 | master catalog | command line, **killed after 35 s** | 13,605 moved, `resume` put them all back |
| 23 Aug 22:41 | master catalog | **text interface** after r16.0.1 | verified, undone via `Ctrl+Z` |
| 23 Aug 22:46 | master catalog | text interface, **killed after 45 s** | resumed from within it via `Ctrl+E` |
| 30 Aug | GUI after r18.0.0 | window in tabs, profiles made and deleted | 633 tests, confirmed in use by Andreas |
| 15 Sep | **48 catalogs**, several drives | first index run | 43 of 54 failed — cursor `lastrowid` read after the child insert |
| 15 Sep | the same | after the fix | 47 libraries, 183,407 photographs, 1,054 keywords in 26 s |
| 15 Sep | the same | copy detection by equality | 3 copies — as it turned out, by luck |
| 15 Sep | the same | by overlap, insertion order | **6 copies**, all genuine (`_Archiv`, `-v13`) |
| 15 Sep | `shootings.lrcat`, 6,043 | export: copy reduced to 7 photographs | 10.0 MB instead of 78.3 MB, original byte-identical |
| 15 Sep | `shootings.lrcat`, 6,043 | export opened in Lightroom | **7 photographs with their develop settings** — O-29 proven, after three attempts |
| 17 Sep | 9 libraries, `Extreme Pro` | re-reading the index, keeping marks | curation re-attached by photo UUID — the cascade that had silently eaten it since r21 |
| 18 Sep | 2 reduced copies | first merge, opened in Lightroom | one catalog, develop settings intact — after `owningModule` nearly cost four tables |
| 18 Sep | 2 copies **with AI masks** | merge with masking data | the file-by-file copy had silently lost every mask but the first library's; refused instead |
| 18 Sep | 9 libraries | `lrcheck report` | three Lightroom versions in one collection: 1400000, 1500000, 1504001 |
| 18 Sep | the same, after upgrading | version read from the file, not the index | all nine at 1504001; the index still said the old ones — hence `index_behind` |
| 18 Sep | the same | `lrcheck report --health` | 14,103 files reported missing in one library — the drive is `/Volumes/LR_Andy/`, mounted is `/Volumes/Extreme Pro/` |
| 18 Sep | the same | health after telling the two apart | "2 root folders not attached" instead: true, and actionable |
| 18 Sep | 4 copies in `_TEST` | "Replace" over an existing export | `FileNotFoundError: '._meta'` — macOS removes an AppleDouble with its partner, mid-walk |
| 18 Sep | a real mask store on exFAT | `shutil.rmtree` vs `remove_tree` | plain rmtree fails there (`._000028.sst`); the new one takes it away whole |
| 18 Sep | 4 libraries, 83 lila photographs | export + merge, first full run | `unable to open database file` — the export's own copies had been read in as libraries |
| 18 Sep | the same, after r37 | export + merge | 83 photographs in one catalog, 149 folders, 13 collections, 159 keywords, integrity ok |
| 18 Sep | the same, after r38 | merge, store chosen by need | 515 MB from `shootings` instead of 5.7 GB from a library with no masks — **nothing left behind** |
| 18 Sep | 9 libraries, index copy | drive remounted one place to the side | 0 of 9 reachable before mending, **9 of 9 after**, without opening a catalog |
| 19 Sep | the value dialog, Andreas's Mac | rendered on the real macOS style (Qt 6.10) | a tick box on the first row only; in Fusion, on every row, light and dark |
| 19 Sep | 9 libraries, develop settings | mask entries against Lightroom's own names | subtype 1 = *Motiv* (22), 2 = *Himmel* (42), 0 without category = *Objekt* (37), categories 22, 20036, 50005, 50006 -- one to one |
| 19 Sep | the same | first recogniser | all 85 AI masks under "other": the subtype sits *before* `What` |
| 19 Sep | a copy of the index, all 9 | re-read after r41.0.0 | 4 s; 64 AI-masked photographs, 37 sky, 14 object, 8 subject; 1,215 black and white |
| 19 Sep | merged catalog, Lightroom Classic | Update AI Settings (⌥⌘U), by Andreas | **the AI masks whose data had stayed behind were computed again** |
| 20 Sep | the value list, drawn with a scheme applied | tick boxes under an application stylesheet | bare check marks, **no box at all** — Qt draws the indicator itself as soon as any stylesheet exists |
| 20 Sep | every list that offers one, Andreas's Mac | the right-click menu shipped in r43.0.0 | **nothing happened, anywhere** — the object carrying it had been collected, and the connection with it |
| 20 Sep | the same, after r44.0.1 | the right click, by Andreas | opens the library, shows it in the Finder — confirmed in use |
| 20 Sep | the whole suite, by Andreas | the colour schemes of r44.0.0 in daily use | confirmed: "das mit den Farben gefällt mir" |
| 1 Jan 2027 | synthetic catalog, the new Mac | the menus of r45.0.0 drawn in the real macOS style | paste kept, *Open in Lightroom* grey during a run; **not yet clicked by Andreas** |
| 1 Jan 2027 | a copy of the real index, 45,063 photographs | copied to an exFAT disk image, read there, image detached | same contents; once detached, reported missing and **no empty index created**; not yet used by Andreas |
| 1 Jan 2027 | a copy of the real previews of the export `lila`, on an exFAT disk image | named and removed by r47.0.0 | 104 MB in 338 entries gone, the file beside them untouched; the originals on the drive only read |
| 1 Jan 2027 | copies of two real libraries | LR-KeywordCraft on every folder, 20,128 and 34,180 assignments, then undone | under a second each; only the six expected tables changed, a second plan found nothing missing; after the undo only id counter, time stamps and row numbers differ |
| 1 Jan 2027 | the same on an exFAT disk image | written and undone | the undo refused at first over a one-byte `-wal`; fixed, repeated, same result. **Not yet opened in Lightroom** |
| 1 Jan 2027 | a test library with 20 copied photographs, by Andreas | opened in Lightroom, then LR-KeywordCraft r48.0.0 on all folders | 61 assignments and 13 new keywords, compared with the backup table by table: only the expected six tables changed |
| 1 Jan 2027 | the same library, by Andreas in Lightroom | opened after the run, one keyword added by hand, closed, run taken back with r49.0.0, opened again | **confirmed**: no message, new keywords there; afterwards all 61 assignments and 13 keywords gone, the one added by hand kept |
| 1 Jan 2027 | **the first library in real use**, by Andreas | LR-KeywordCraft r50.0.0 on one folder of 44 photographs; opened and closed in Lightroom afterwards; then compared with the backup, reading only | exactly 220 new assignments and 5 new keywords, no earlier assignment changed or lost, catalog undamaged |
| 1 Jan 2027 | nine real libraries, only read | the check of names of r51.0.0 on every folder | 35 hints on 113 texts in the largest collection, several real slips among them; at most one in each of the others. At least once the keyword already there was the wrong spelling. **Not yet used by Andreas** |
| 1 Jan 2027 | two backups of a real library, made by Lightroom itself, only read | six folders with 766 photographs renamed in Lightroom in between | only `pathFromRoot` changed, row and ids the same; no change to any photograph that came from the renaming |
| 1 Jan 2027 | a copy of the test library with its photographs, on an exFAT disk image | four folders renamed in one run, one inside another, with umlauts, and one in its capitals only; then taken back | only `AgLibraryFolder` changed, same spelling in catalog and on disk, companion files moved along; afterwards every table and every path as before |
| 1 Jan 2027 | the test library, by Andreas, r52.0.0 | renamed a folder, opened it in Lightroom, took it back, opened it in Lightroom again; then compared with both backups, reading only | **passed**: the tool changed `AgLibraryFolder` only, everything else is Lightroom's own view settings; all 20 photographs where the catalog says, catalog undamaged |
| 1 Jan 2027 | nine real libraries, only read | every keyword judged by r54.0.0 | 3 red, by the look of them all real slips; 32 yellow, mostly on no photograph or on one. Andreas has not gone through the list yet |
| 1 Jan 2027 | the test library, by Andreas in Lightroom | renamed a keyword, tried a name that exists, gave another to all 20 photographs, took one off all of them; compared before and after | renaming changes the keyword's own row only; an existing name is refused; taking off removes the rows and lowers the derived tables. Deleting a keyword itself was not seen, its row was still there |
| 1 Jan 2027 | copies of two real libraries and the test library, two of them on an exFAT disk image | r55.0.0 renamed, merged and split, up to 1,442 photographs, then taken back | only the six expected tables changed; afterwards all keywords and assignments as before |
| 1 Jan 2027 | the test library, by Andreas, r55.0.0 | renamed one keyword and merged another, 20 photographs each; opened in Lightroom, took both back, opened again; then compared, reading only | **passed**, no message from Lightroom; keywords, assignments, folders, files and stored metadata as before the test |
| 2 Jan 2027 | a real library of 15,555 photographs, by Andreas, r55.0.0 | 8 folders with 854 photographs renamed, then opened in Lightroom; compared afterwards, reading only | every photograph found at its new place, keywords and edits unchanged |
| 2 Jan 2027 | a second real library of 10,054 photographs, by Andreas, r55.0.0 | keywords added, then opened in Lightroom; compared afterwards, reading only | 34,180 assignments and 20 keywords new, exactly those in the journal; nothing lost |
| 2 Jan 2027 | copies of both, r56.0.0 | the dictionary asked about all keywords and folder names | under a second each; 7 known slips found, several names of towns and people questioned as well |
| 2 Jan 2027 | the first of them again, by Andreas, r55.0.0 and r56.0.0 | 13 keywords corrected in six runs, 7 renamed or merged and 6 split; the runs replayed on a copy and compared, reading only | every assignment as expected, nothing double or orphaned; 8 more folders renamed, every file in its place; opened in Lightroom afterwards, **no message** |

Every cycle ended byte-identical to where it started: ten catalog tables, every
path, and all 51,063 files on disk.

**Most of the defects that mattered were found by real runs, not by the test
suite.** Its job is to keep them fixed — 1,240 tests by now. The pattern held to
the end: every entry from 17 September onward began with Andreas using the
tool and reporting what he saw.

## See also

- [CHANGELOG.md](https://gitlab.com/andy-freund/LR-CompanionSuite/-/blob/main/CHANGELOG.md) — what changed, per revision
- [13-open-issues.md](13-open-issues.md) — what is known to be missing
- [14-prompts.md](14-prompts.md) — the original brief and the regeneration prompt
- [10-development.md](10-development.md) — how to continue the work
