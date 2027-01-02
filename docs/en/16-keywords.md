# LR-KeywordCraft — keywords out of the folder names

**Revision r56.1.0 · Build date 2027-01-02**

Whoever files photographs by date and occasion has written down what they show
already, only not where Lightroom searches. `2026-11/2026-11-20 Bilderschule`
in the library `Fujifilm` states five things:

| Keyword | Where it comes from |
| --- | --- |
| `Bilderschule` | the text after the date |
| `2026-11-20` | the date |
| `2026` | the year |
| `November` | the month, by name |
| `Fujifilm` | the library |

LR-KeywordCraft gives them to every photograph in the folders you choose,
wherever they are missing.

> **Adding keywords changes none that are there**, and no image file is ever touched. Only
> *Correct…* and *Rename folders…* change what exists, and only when you ask for it. The
> library file is copied and the copy checked first, and
> every run can be taken back.

![The LR-KeywordCraft window](../images/keywordcraft-en.png)

## Before the first run

1. **Open the library once in the current Lightroom Classic**, so that it is on
   Lightroom's current version. An older one is refused; LR-CheckVersion says
   which ones are behind.
2. **Close Lightroom.** An open library is refused, and so is one that was not
   closed cleanly: part of it then sits in a side file (`.lrcat-wal`).
   Open and close it once in Lightroom; never delete that file.
3. Attach the drive the library is on. The photographs themselves do not have
   to be reachable.

## In the window

Start it from the launcher (`lrcs`) or with `lrkey gui`.

1. **Choose a library.** The list offers the ones LR-MetaSearch's index knows;
   *Other library…* opens any other. The line below says whether it can be
   written to, and if not, why.
2. **Tick folders on the left.** Ticking a folder ticks those below it. The
   *Date* column shows what was recognised in the name.
3. **Check the keywords on the right**: where each comes from, how many
   photographs lack it, how many have it, and whether the library knows it
   already. Untick what you do not want. *Check names…* shows what deserves a
   second look first, see [below](#checking-names-before-they-become-keywords).
4. ***Add keywords…*** asks once more, then copies, writes and checks. Until
   then nothing has been written.
5. ***Take back last run…*** removes exactly what that run added.
6. ***Open in Lightroom*** hands the library over. While Lightroom has it, nothing
   can be added here; the window notices by itself once it is closed again.

The bar below shows how far a run is; on a large library most of it is copying
and comparing the file. The traffic light says how it ended:

| Lamp | Meaning |
| --- | --- |
| green, right | written, and the check afterwards passed |
| yellow, middle | not carried out, for instance because Lightroom is open; the library is unchanged |
| red, left | the check failed and the copy was put back, or something unexpected happened; read the message first |

## If folders and keywords are missing

Then a coloured notice above the two pages says why:

| Notice | What to do |
| --- | --- |
| Lightroom has this library open | quit Lightroom Classic completely |
| This library was not closed cleanly | open it once in Lightroom and close it normally; never delete the `.lrcat-wal` file |
| This library cannot be found | attach the drive |
| This library could not be read | read the message below the headline |
| Nothing can be written to this library yet | what is missing is said below it, such as a newer Lightroom version; folders and keywords are shown all the same |

Nothing is lost. The window looks again every two seconds, and everything appears by
itself once the reason is gone.

## Checking names before they become keywords

A folder name is typed in a hurry; a keyword is searched by for years. The figure
on ***Check names…*** says how many texts of the ticked folders stand out:

![The list of names](../images/keywordcraft-names-en.png)

| Why | Proposal |
| --- | --- |
| A word is nearly the same as one used more often, as a keyword or in other folder names | that spelling |
| The [dictionary](#the-dictionary) does not know a word, but one that is nearly the same | that one |
| A text is made of several names, `Hafen mit Bilderschule` | several keywords |
| A text is long: five words or more, or over 40 characters | the known names in it; the field stays empty otherwise |

Nothing is ticked beforehand. Double-click *Becomes* to type something else: a
comma makes several keywords, an empty field makes none. The preview shows at once
what you chose, and it is remembered for this library. **The folders keep their
names**; only the keywords made from them change.

**Where it is remembered.** In a small text file beside the library, for instance
`Fujifilm.lrkey.json`. It travels with the drive to another computer and can be read
and edited; deleting it means starting afresh. Lightroom takes no notice of it. Where
that folder may not be written to, the choice goes into the suite's settings instead.

**Another word for the library.** The field beside *Library as* holds its file
name. Type over it, or pick one of the library's own keywords that share a word
with it. This choice is remembered too; the library file itself is never renamed.

**What the check cannot do.** It compares letters and understands no meaning: a
wrong name spelled correctly goes unnoticed. Of two spellings it proposes the one that is
a keyword already, or else the more frequent one, unless the dictionary knows only the
other. If a wrong one is proposed all the same, correct the keyword first, see
[below](#correcting-them).

## The keywords that are there already

The second page, ***Keywords in the library***, lists every keyword of the library with
its number of photographs. Looking changes nothing in the library.

![The keywords in the library](../images/keywordcraft-keywords-en.png)

| Colour | Meaning | When |
| --- | --- | --- |
| red, *mistake?* | very probably a mistake | spelled nearly like a keyword with at least three times as many photographs; or the same word twice in the same place |
| yellow, *please look* | may well be right | nearly the same spelling without a clear majority; the [dictionary](#the-dictionary) has a word like it; another form of a word (`Portrait`, `Portraits`); the same word under another parent; several names in one; long; on one photograph only, or on none |
| green, *nothing found* | nothing stood out | also everything you called right |

**Green does not mean that the word fits the pictures.** A wrong name spelled correctly
stays green, and so does a slip neither the library nor the dictionary has an answer to. Red is a guess too: the
more frequent spelling is not always the right one.

- A click on a column heading sorts. Above the list are a search and a choice of colours.
- ***It is right*** turns the selected keywords green and remembers it in the file beside
  the library, `Fujifilm.lrkey.json`. *Point out again* takes that back.
- ***Save as list…*** writes what is shown to a CSV file for a spreadsheet.

While Lightroom has the library open the page stays empty, see
[below](#if-folders-and-keywords-are-missing).

### The dictionary

A slip that stands alone, `Spatziergang` say, has nothing in the library to be compared
with. So the spell checker of macOS is asked as well, in German and English. It works
without a network. On Windows and Linux there is none for now; the other checks are the same.

- **It only points out.** It does not know most towns and people and may want to turn them
  into something else. Its proposals are therefore yellow, never red, and the button that
  ticks all proposals leaves them out.
- **You know better?** *It is right* settles it, on this page as in the lists for names and
  folders. The word is remembered beside the library and not pointed out again.
- **A word without a proposal** stays green. *Not in the dictionary*, in the choice above the
  list, shows those; mostly they are names.
- **A slip made often** is no longer taken for the model. If the library says `Helsinky` on
  many photographs and a folder says `Helsinki`, the folder keeps its name.

Words under six letters get no proposal, and the names of people from face recognition are
not checked.

### Correcting them

![Correcting keywords](../images/keywordcraft-correct-en.png)

1. Select one or several keywords and click ***Correct…***. With nothing selected the list
   shows all keywords there is a proposal for.
2. Tick what is to change; double-click *Becomes* to type something else.
3. *Next…* says what will happen to each, and asks.

| What you type | What happens |
| --- | --- |
| a new name | the keyword is **renamed**; its photographs keep it |
| the name of a keyword beside it in the list | the two are **merged**: the photographs get that one, the wrong one goes |
| a place in the list, `Places > Stockholm` | merged with exactly that one |
| several names with commas | the photographs get each of them, the old one goes |

Lightroom itself refuses to rename a keyword to a name that exists. Merging there means
giving the right keyword and deleting the wrong one, which is what is done here in one go.

- **Smart collections** keep the text of a keyword in their rules. Those that name an old
  word are listed in the question; change their rules in Lightroom.
- **Folder names** may still say the old word. The correction is then remembered for the
  library, so that *Add keywords…* does not bring it back. What you decided earlier under
  *Check names…* follows too, if the old word is one of the keywords in it.
- **The picture files** keep the old word if it was ever saved into them. Use *Metadata >
  Save Metadata to Files* in Lightroom afterwards, and do not *read* it from the files
  before.
- Refused, and better done in Lightroom: keywords of people from face recognition, and
  merging one that has synonyms or other keywords below it.

*Take back last run…* gives the old keyword its photographs back. One that has lost the new
keyword in Lightroom since then is left out. If the old word exists again by then, nothing
is changed.

## Renaming folders

Where the folder name itself is wrong, it can be put right here, **on the disk and in
the library together**. Best done before adding keywords: those given already stay as
they are.

![The list of folders](../images/keywordcraft-folders-en.png)

1. Select a folder on the left and click ***Rename folders…***. With nothing selected
   the list shows only folders there is a proposal for; *Show the inconspicuous ones
   too* brings all of them.
2. Type the new name or tick the proposal, then *Next…*.
3. The question names every old and new name, the number of photographs and **other
   libraries that use the same folders**. Those will not find their photographs there
   afterwards, until they are shown the new place in Lightroom.

The way back is *Take back last run…*, as always. Refused is what cannot go well: a
name that exists there already (folders are never merged), characters another system
does not allow, the root folder, a folder the library itself lies in, and a drive that
is not attached.

After an error the folders get their old names back. If the power fails half way, the
window says so the next time the library is opened; *Take back last run…* puts disk and
library in line again.

**What Lightroom changes** was read off two of its own backups, between which six
folders with 766 photographs had been renamed: the folder's path only,
`AgLibraryFolder.pathFromRoot`. That is exactly what this tool writes.

## History: looking and taking back

***History…*** shows every earlier run on the chosen library, the newest at the top:
when, what, and whether it still stands. Selecting a run shows the details below: the
folders with old and new name, or the keywords with their number of photographs.

![The history](../images/keywordcraft-history-en.png)

Tick one or several and click *Take back ticked ones…*. They are undone one after the
other, the newest first, each with a backup and a check of its own. Where one cannot be
taken back it stops there and says why; what was taken back until then stays so.

- The runs need not follow each other. Where a later one rests on an earlier one, such
  as a folder renamed twice, tick both.
- Only what the run did is reversed. The library is **not** set back to an old state;
  what happened in Lightroom since then stays.
- Looking is possible while Lightroom has the library open, taking back is not.

## On the command line

```bash
lrkey check   CATALOG                       # may it be written to? changes nothing
lrkey folders CATALOG                       # its folders, as --folder wants them
lrkey names   CATALOG --folder 2026-11      # which texts deserve a second look
lrkey plan    CATALOG --folder 2026-11      # which keywords are missing where
lrkey apply   CATALOG --folder 2026-11      # add them, after asking
lrkey keywords CATALOG                      # the keywords it has, and which look wrong
lrkey correct CATALOG --keyword Hafn --to Hafen           # rename or merge, after asking
lrkey rename  CATALOG --folder 2026-11/Hafn --to Hafen    # rename a folder, after asking
lrkey runs                                  # every earlier run
lrkey runs --details                        # and what each of them did
lrkey undo    JOURNAL [JOURNAL …]           # take back, the newest first
```

| Option of `names`, `plan` and `apply` | Meaning |
| --- | --- |
| `--folder FOLDER` | this folder and everything below it; may be repeated |
| `--all` | every folder of the library |
| `--library-name TEXT` | the library's keyword; otherwise the remembered one, or its file name |
| `--rename OLD=NEW` | write `NEW` for this text; commas make several keywords, nothing makes none; may be repeated, is not remembered |
| `--ignore-names` | do not use the corrections remembered for this library |
| `--leave-out KIND` | no keyword of this kind: `text`, `date`, `year`, `month`, `library` |
| `--without KEYWORD` | not this one keyword |
| `--keep-together` | `A - B` stays one keyword |
| `--innermost-only` | do not read the folders above |
| `--storage-folder NAME` | treat this folder name like `RAW`: no keyword |
| `--date-format FORM` | `iso` (2026-11-20, the default), `dots` (2026.11.20), `german` (20.11.2026) |
| `--month-language LANG` | `de` or `en`; the output language otherwise |

`keywords` shows the conspicuous ones; `--all` shows the others too, `--csv FILE` writes
all of them to a file.

`rename` takes `--folder` and `--to` more than once, always in pairs, and so does `correct`
with `--keyword` and `--to`. `apply`, `correct` and `rename` also take `--yes` (do not ask) and `--runs-dir` (where backup and
journal go).

## How a name is read

| In the path | Becomes |
| --- | --- |
| `2026-11-20`, `2026.11.20`, `20.11.2026` at the start of a name | date, year and month; always written in the one form you chose |
| `2026-10-19...26 Herbstreise` | a period: `Herbstreise`, `2026`, `October`, but no single date |
| a period across two months or years | only what holds for every day of it |
| `2026-11`, `2026/11`, `2026/November` | year and month |
| `Hafen - Nacht` | two keywords, `Hafen` and `Nacht` |
| `Portfolio` | the text and the library; no date is invented |
| `RAW`, `JPEG`, `Export`, `_working` and the like | nothing: such folders say how pictures are stored |
| text of the folders above | a keyword as well, unless switched off |

The root folder's own name is left out, unless it begins with a date. Capitals
make no difference: where `bilderschule` exists, no second `Bilderschule` is
made. New keywords go flat into the keyword list.

## What is written

- rows in `AgLibraryKeyword` (new keywords) and `AgLibraryKeywordImage`
  (assignments), with ids from Lightroom's own counter,
- the touch counter and time of the photographs concerned,
- the two tables behind Lightroom's keyword suggestions, counted afresh for the
  keywords of the run.

That list was not guessed. Two of Lightroom's own backups, with 51,165
assignments made in between, were compared table by table.

**The picture files stay as they are.** Lightroom does the same: in that
comparison not one of 10,027 stored XMP blocks had changed. To put the keywords
into the files, select the photographs in Lightroom and use *Metadata > Save
Metadata to Files* (⌘S / Ctrl+S).

**Correcting** was read off a test library, compared before and after each step in
Lightroom. Renaming changes the name in the keyword's own row and nothing else. Merging
writes the assignments to the right keyword, removes those of the wrong one and its row,
and counts the two tables afresh.

## Safety, and the way back

Every run has a folder of its own holding the backup and the journal, on macOS
below `~/Library/Application Support/LR-CompanionSuite/keywordcraft-runs/`. The
order is fixed: check, copy, compare the copy, write in one transaction, check
the library. If the last check fails, the copy goes back by itself.

**Taking a run back does not restore the copy.** You may have worked in
Lightroom since, and the old file would take that work with it. Only the
assignments of that run are removed, and the keywords it made, where nothing
else uses them by now.

The copies are as large as the library file and are never deleted by the tool.
Remove old run folders yourself once you are sure; without its journal a run
can no longer be taken back.

## Trying it out together with Lightroom

Whether Lightroom is content with a library can only be seen in Lightroom. This
makes a small library for it, with **copies** of twenty photographs from a
library of yours, which is only read and has to be closed:

```bash
python scripts/make_keyword_testbed.py REAL.lrcat ~/Pictures/LR-KeywordCraft-Test
```

| Step | What to do | What should be seen |
| --- | --- | --- |
| 1 | Open `Fujifilm Test.lrcat` in Lightroom, close it again | 20 photographs in six folders. The first time Lightroom may report that `.lrcat-data` is missing; it makes a new one |
| 2 | Choose it in LR-KeywordCraft, tick all folders | 61 assignments on 20 photographs |
| 3 | *Add keywords…* | a green lamp, and "Done and checked" |
| 4 | Open it in Lightroom | the new keywords in the keyword list, with the right counts; a click on the arrow beside one shows its photographs |
| 5 | Give one photograph a keyword of your own, for instance `By hand`; close Lightroom | |
| 6 | *Take back last run…* in LR-KeywordCraft | 61 assignments removed |
| 7 | Open it in Lightroom | the keywords of the run are gone, `By hand` is still there |

The figures are those of the library this was written with; the number of
assignments depends on the keywords the copied photographs carry already.
Delete the folder afterwards.

### The same for renaming

| Step | What to do | What should be seen |
| --- | --- | --- |
| 1 | Choose the test library in LR-KeywordCraft, click `2026-11-21 Weihnachtsmarkt`, then *Rename folders…* | the folder is at the top of the list |
| 2 | Type `2026-11-21 Märchenmarkt`, *Next…*, *Rename* | a green lamp; the folder has that name in the Finder too |
| 3 | Open it in Lightroom | the new name in the folder panel, no question mark, and the photographs open in *Develop* |
| 4 | Close Lightroom, *Take back last run…* | a green lamp, the old name in the Finder |
| 5 | Open it in Lightroom | the old name, again without a question mark |

### The same for correcting

| Step | What to do | What should be seen |
| --- | --- | --- |
| 1 | Close Lightroom. Choose the test library, page *Keywords in the library*. Select a keyword on many photographs, *Correct…*, type a new name | a green lamp |
| 2 | Select another one, *Correct…*, type the name of a **third** that exists | the question says the photographs get it; a green lamp |
| 3 | Open it in Lightroom | the new name; the merged keyword is gone, the third has its photographs; no message |
| 4 | Close Lightroom, *History…*, tick both runs, take them back | a green lamp |
| 5 | Open it in Lightroom | all keywords as before, with the right counts |

## Limits

- Verified on libraries of version 1504001. A newer one is announced and not
  refused.
- A library without a single keyword is refused: give any photograph one in
  Lightroom, close it, check again.
- The root folder can only be renamed in Lightroom. LR-MetaSearch's index knows new
  folder names only once it has been refreshed.
- New keywords are never nested under a parent. Deleting one altogether is left to
  Lightroom.
- A smart collection or a search over keywords sees the new ones only after
  Lightroom has opened the library again.
- LR-MetaSearch's index knows them once the library has been refreshed there.

## See also

- [13-open-issues.md](13-open-issues.md) — O-50, and what was decided
- [06-safety.md](06-safety.md) — why the suite treats catalogs the way it does
- [15-index.md](15-index.md) — searching across every library by these keywords
