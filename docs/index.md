---
hide:
  - navigation
---

# Five tools that sit beside Adobe Lightroom Classic

<p align="center">
  <img src="images/brand/suite-128-dark.png" alt="LR-CompanionSuite" width="96" height="96">
</p>

**LR-CompanionSuite** is free, open source, and has no account, no telemetry and
no cost. It holds five tools:

| | | |
| :---: | --- | --- |
| <img src="images/brand/logo-64-dark.png" width="40" alt=""> | **LR-FolderCraft** · `lrfc` | Reorganise the folder tree — files and catalog together, so nothing is lost and every run can be taken back. |
| <img src="images/brand/metasearch-64-dark.png" width="40" alt=""> | **LR-MetaSearch** · `lrms` | Search across every library you own, find what is held twice, and build catalogs out of a selection. Reads only. |
| <img src="images/brand/linkrepair-64-dark.png" width="40" alt=""> | **LR-LinkRepair** · `lrlink` | Mend catalog links that lead nowhere after a drive was renamed or a library moved — never without proof, never on a drive marked as a backup. |
| <img src="images/brand/checkversion-64-dark.png" width="40" alt=""> | **LR-CheckVersion** · `lrcheck` | What state every library is in — photographs, folders, flags, stars, colours — and which are behind the version Lightroom writes today. Reads only. |
| <img src="images/brand/keywordcraft-64-dark.png" width="40" alt=""> | **LR-KeywordCraft** · `lrkey` | Turn what the folder names already say — text, date, year, month, library — into keywords on the photographs. Corrects them, too; every run can be taken back. |

`lrcs` opens a launcher offering all five.

[Install them](en/02-installation.md) ·
[Read the safety story](en/06-safety.md) ·
[Source code](https://gitlab.com/andy-freund/LR-CompanionSuite)

---

# Move Lightroom Classic folders without losing the catalog connection

<p align="center">
  <img src="images/brand/logo-128-dark.png" alt="LR-FolderCraft" width="96" height="96">
</p>

**LR-FolderCraft** rebuilds the folder tree of an Adobe Lightroom Classic
library on disk **and** in the catalog, in one operation, so that not a single
photo turns up missing afterwards.

Free, open source, no account, no telemetry, no cost.
[Install it](en/02-installation.md) · [Read the safety story](en/06-safety.md) ·
[Source code](https://gitlab.com/andy-freund/LR-CompanionSuite)

🇩🇪 **[Diese Seite auf Deutsch](#lightroom-ordner-verschieben-ohne-die-katalogverknüpfung-zu-verlieren)**

---

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/before-after-en-dark.svg">
  <img src="images/before-after-en-light.svg" alt="Before: five year folders. After: one folder per day.">
</picture>

## The problem you probably arrived with

Your Lightroom library grew into a handful of huge year folders. You would
like a proper structure — by year, month and day, by camera, by ISO week —
but every obvious way to get there is a trap:

- **Moving folders in Finder or Windows Explorer** breaks the catalog. Lightroom
  shows question marks on the folders and *"the file named … is offline or
  missing"* on the photos, and reconnecting thousands of them by hand is not a
  weekend project.
- **Dragging folders inside Lightroom's own Folders panel** does keep the
  catalog intact, but it moves one folder at a time, it is slow on tens of
  thousands of files, and a crash halfway through leaves you nowhere.
- **Re-importing** loses your develop settings, collections, flags, keywords
  and history. It is not an option.

## What LR-FolderCraft does instead

It reads the catalog, works out where every photo *should* live under the
structure you choose, then moves the files and rewrites the catalog's folder
records to match — as one operation, on tens of thousands of photos, in
minutes.

```bash
lrfc plan  ~/Pictures/Photos.lrcat --structure day      # see it first, nothing is touched
lrfc apply ~/Pictures/Photos.lrcat --structure day      # then do it
lrfc undo  .../journal.jsonl                            # and take it back if you want to
```

Or in a window, if you prefer one:

![The graphical front end](images/gui-en.png)

## Why you can trust it with your library

This is the part that matters, and it is why the tool exists at all.

- **The dry run is the default.** `plan` writes nothing, anywhere. You read the
  whole plan before anything happens.
- **The catalog is backed up** before it is touched, and the backup is verified.
- **The catalog is written last.** Files move first and every move is written
  to a journal as it happens. If the machine dies mid-run, the catalog is
  untouched — and `lrfc resume` puts the files back or carries the run to the
  end, whichever you want.
- **Every run can be undone.** The journal is the record of what actually
  happened, so undo is exact, not a guess. Records, logs and a copy of the
  settings are stored next to the catalog they belong to.
- **It was proven at scale before it was published**: a real 51,049-photo,
  2.36 TB library, migrated and reversed many times, verified byte-identical
  each time across ten catalog tables, all 51,049 paths and every file on disk.
- **The catalog is opened read-only** while planning, and Lightroom must be
  closed — the tool refuses to start otherwise.

## What it can do

- Structures by **year / month / day**, ISO week, camera, lens, ISO, file type,
  or your own template — cumulative date levels (`2019 / 2019-01 / 2019-01-03`)
  included.
- **Rules per folder**: keep a themed folder as it is, move it unchanged to the
  new location, file it into the structure, sort only what is inside it.
- Folders already named `2019-01-03 Wedding` can be **filed into the new
  structure with their extra text preserved**.
- **Sidecar files** (`.xmp`), virtual copies, stacks and raw+JPEG pairs are
  handled together.
- Files on disk that the catalog does not know about are collected into one
  clearly named folder rather than left scattered.
- **Three front ends** — command line, terminal interface, and a window —
  all with the same abilities, in **English and German**.

---

## LR-MetaSearch — search across every library

![The LR-MetaSearch window](images/metasearch-en.png)

```bash
lrms scan                                   # read your libraries into an index
lrms find --keyword Wedding --min-rating 4  # search across all of them
lrms duplicates                             # what is held more than once
```

Against the collection it was built on: **47 libraries, 183,407 photographs,
read in 26 seconds**, without opening a single image file. It answers with the
drive in a cupboard, and then tells you which drive to connect.

[**Read more →**](en/15-index.md)

---

## LR-LinkRepair — mend catalog links that lead nowhere

```bash
lrlink drives                          # every drive the index knows, backups marked
lrlink plan  --drive <identity>        # see what would be repointed -- nothing is touched
lrlink apply --drive <identity>        # repoint what was proven, backed up first
```

A renamed or replaced drive leaves a catalog naming a volume that no longer
exists. LR-LinkRepair proposes a new location only once photographs the
catalog names are proven to be there, and never touches a drive marked as a
backup target — a backup catalog pointing at its source drive is correct as it
is.

[**Read more →**](en/13-open-issues.md#o-34-lr-linkrepair-mending-links-that-lead-nowhere)

## LR-CheckVersion — what state every library is in

![The LR-CheckVersion window](images/checkversion-en.png)

```bash
lrcheck report --statistics        # versions, flags, stars, colours
lrcheck upgrade                    # walk the outdated ones through Lightroom
```

Lightroom upgrades a catalog the first time it opens it. A library not opened
since stays where it was, and a collection grown over years ends up spread
across several versions — the one this was built against stood at three.

That matters beyond tidiness: two catalogs at different versions **cannot be
merged**, because columns are matched by name and whatever a newer schema
holds and an older one does not would be dropped in silence.

So this reads every library — from LR-MetaSearch's index, which already knows
them all, or from a drive, which finds libraries the index has never seen —
and says which are behind, how many photographs and folders each holds, how
many are picked, rejected, unflagged or edited, the spread of star ratings and
the colour labels in use.

The one action is to **hand a library to Lightroom**, one at a time, so you
confirm the upgrade yourself. Nothing here answers that dialog: clicking it
from code would mean finding a button by position, which breaks on the next
Lightroom release, breaks silently, and breaks against a real library.

There is a tab of the same name in LR-MetaSearch, which uses the index that
window already keeps.

## LR-KeywordCraft

![The LR-KeywordCraft window](images/keywordcraft-en.png)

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

[**Read more →**](en/16-keywords.md)

## Requirements and limits

| | |
| --- | --- |
| Works with | **Adobe Lightroom Classic** (the catalog-based one) |
| Does **not** work with | Lightroom CC / the cloud-based Lightroom, which has no folder tree to rebuild |
| Runs on | macOS and Windows, Python 3.9 or newer |
| Licence | MIT **or** GPL-3.0-or-later — your choice |

[**Install it →**](en/02-installation.md) [**Full documentation →**](en/01-index.md)

---
---

# Fünf Werkzeuge, die neben Adobe Lightroom Classic stehen

**LR-CompanionSuite** ist frei, quelloffen, ohne Konto, ohne Telemetrie,
kostenlos. Sie enthält fünf Werkzeuge:

| | | |
| :---: | --- | --- |
| <img src="images/brand/logo-64-dark.png" width="40" alt=""> | **LR-FolderCraft** · `lrfc` | Den Ordnerbaum umsortieren — Dateien und Katalog in einem Zug, sodass nichts verloren geht und jeder Lauf zurücknehmbar ist. |
| <img src="images/brand/metasearch-64-dark.png" width="40" alt=""> | **LR-MetaSearch** · `lrms` | Über alle Bibliotheken suchen, Doppeltes finden und aus einer Auswahl Kataloge bauen. Liest nur. |
| <img src="images/brand/linkrepair-64-dark.png" width="40" alt=""> | **LR-LinkRepair** · `lrlink` | Katalogverknüpfungen reparieren, die ins Leere zeigen, nachdem ein Laufwerk umbenannt oder eine Bibliothek verschoben wurde — nie ohne Beweis, nie auf einem als Backup markierten Laufwerk. |
| <img src="images/brand/checkversion-64-dark.png" width="40" alt=""> | **LR-CheckVersion** · `lrcheck` | In welchem Zustand jede Bibliothek ist — Fotos, Ordner, Flags, Sterne, Farben — und welche hinter dem Stand zurückliegen, den Lightroom heute schreibt. Liest nur. |
| <img src="images/brand/keywordcraft-64-dark.png" width="40" alt=""> | **LR-KeywordCraft** · `lrkey` | Aus dem, was die Ordnernamen schon sagen — Text, Datum, Jahr, Monat, Bibliothek —, Stichwörter an den Fotos machen. Berichtigt sie auch; jeder Lauf ist zurücknehmbar. |

`lrcs` öffnet einen Startbildschirm, der alle fünf anbietet.

[Installieren](de/02-installation.md) ·
[Wie sicher das ist](de/06-sicherheit.md) ·
[Quelltext](https://gitlab.com/andy-freund/LR-CompanionSuite)

---

# Lightroom-Ordner verschieben, ohne die Katalogverknüpfung zu verlieren

**LR-FolderCraft** baut den Ordnerbaum einer Adobe-Lightroom-Classic-Bibliothek
neu auf — auf der Festplatte **und** im Katalog, in einem Zug, sodass hinterher
kein einziges Foto als fehlend auftaucht.

Frei, quelloffen, ohne Konto, ohne Telemetrie, kostenlos.
[Installieren](de/02-installation.md) · [Wie sicher das ist](de/06-sicherheit.md) ·
[Quelltext](https://gitlab.com/andy-freund/LR-CompanionSuite)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/before-after-de-dark.svg">
  <img src="images/before-after-de-light.svg" alt="Vorher: fünf Jahresordner. Nachher: ein Ordner je Tag.">
</picture>

## Das Problem, mit dem Sie vermutlich hier sind

Ihre Lightroom-Bibliothek ist in eine Handvoll riesiger Jahresordner
hineingewachsen. Sie hätten gern eine ordentliche Struktur — nach Jahr, Monat
und Tag, nach Kamera, nach Kalenderwoche — aber jeder naheliegende Weg dorthin
ist eine Falle:

- **Ordner im Finder oder Explorer verschieben** zerreißt den Katalog.
  Lightroom zeigt Fragezeichen auf den Ordnern und *„Die Datei … ist offline
  oder fehlt"* auf den Fotos. Tausende davon von Hand wieder zu verknüpfen ist
  kein Wochenendprojekt.
- **Ordner in Lightrooms eigenem Ordner-Bedienfeld ziehen** hält den Katalog
  zwar heil, bewegt aber immer nur einen Ordner, ist bei Zehntausenden Dateien
  quälend langsam, und ein Absturz mittendrin lässt Sie im Nirgendwo stehen.
- **Neu importieren** verliert Entwicklungseinstellungen, Sammlungen,
  Markierungen, Stichwörter und Verlauf. Das kommt nicht infrage.

## Was LR-FolderCraft stattdessen tut

Es liest den Katalog, ermittelt für jedes Foto den Ort, an den es nach der von
Ihnen gewählten Struktur gehört, verschiebt dann die Dateien und schreibt die
Ordnereinträge des Katalogs passend um — als einen Vorgang, über Zehntausende
Fotos, in Minuten.

```bash
lrfc --lang de plan  ~/Bilder/Fotos.lrcat --structure day   # erst ansehen, nichts wird angefasst
lrfc --lang de apply ~/Bilder/Fotos.lrcat --structure day   # dann ausführen
lrfc --lang de undo  .../journal.jsonl                      # und zurücknehmen, wenn Sie mögen
```

Oder in einem Fenster, wenn Ihnen das lieber ist:

![Die grafische Oberfläche](images/gui-de.png)

## Warum Sie ihm Ihre Bibliothek anvertrauen können

Das ist der Punkt, auf den es ankommt — und der Grund, warum es das Werkzeug
überhaupt gibt.

- **Der Probelauf ist der Normalfall.** `plan` schreibt nirgendwo etwas. Sie
  lesen den vollständigen Plan, bevor irgendetwas geschieht.
- **Der Katalog wird gesichert**, bevor er angefasst wird, und die Sicherung
  wird geprüft.
- **Der Katalog wird zuletzt geschrieben.** Erst wandern die Dateien, und jede
  Verschiebung wird sofort in ein Journal geschrieben. Stirbt die Maschine
  mittendrin, ist der Katalog unberührt — und `lrfc resume` stellt die Dateien
  zurück oder führt den Lauf zu Ende, wie Sie möchten.
- **Jeder Lauf lässt sich rückgängig machen.** Das Journal hält fest, was
  tatsächlich geschah; die Rücknahme ist damit exakt und keine Vermutung.
  Aufzeichnungen, Protokolle und eine Kopie der Einstellungen liegen neben dem
  Katalog, zu dem sie gehören.
- **Es wurde in echter Größe belegt, bevor es veröffentlicht wurde**: eine
  reale Bibliothek mit 51.049 Fotos und 2,36 TB, viele Male umgestellt und
  zurückgenommen, jedes Mal byte-identisch geprüft — über zehn Katalogtabellen,
  alle 51.049 Pfade und jede Datei auf der Platte.
- **Der Katalog wird zum Planen nur lesend geöffnet**, und Lightroom muss
  geschlossen sein — sonst startet das Werkzeug gar nicht erst.

## Was es kann

- Strukturen nach **Jahr / Monat / Tag**, Kalenderwoche, Kamera, Objektiv, ISO,
  Dateityp oder eigener Vorlage — kumulative Datumsebenen
  (`2019 / 2019-01 / 2019-01-03`) eingeschlossen.
- **Regeln je Ordner**: einen thematischen Ordner so lassen, wie er ist, ihn
  unverändert an den neuen Ort verschieben, ihn in die Struktur einreihen oder
  nur seinen Inhalt sortieren.
- Ordner, die bereits `2019-01-03 Hochzeit` heißen, lassen sich **mit ihrem
  Zusatztext in die neue Struktur einreihen**.
- **Beipackdateien** (`.xmp`), virtuelle Kopien, Stapel und RAW+JPEG-Paare
  werden zusammen behandelt.
- Dateien auf der Platte, die der Katalog nicht kennt, wandern in einen
  eindeutig benannten Ordner, statt verstreut liegen zu bleiben.
- **Drei Oberflächen** — Kommandozeile, Terminaloberfläche und Fenster — alle
  mit demselben Funktionsumfang, auf **Deutsch und Englisch**.

---

## LR-MetaSearch — über alle Bibliotheken suchen

![Das LR-MetaSearch-Fenster](images/metasearch-de.png)

```bash
lrms --lang de scan                              # Bibliotheken einlesen
lrms --lang de find --keyword Hochzeit --min-rating 4
lrms --lang de duplicates                        # was mehrfach vorhanden ist
```

An der Sammlung, an der es entstand: **47 Bibliotheken, 183.407 Fotos, in 26
Sekunden eingelesen**, ohne eine einzige Bilddatei zu öffnen. Es antwortet auch
bei abgestecktem Laufwerk — und sagt dann, welches anzuschließen ist.

[**Mehr dazu →**](de/15-bibliotheksindex.md)

---

## LR-LinkRepair — Katalogverknüpfungen reparieren, die ins Leere zeigen

```bash
lrlink drives                          # jedes bekannte Laufwerk, Backups markiert
lrlink plan  --drive <identity>        # zeigen, was umgebogen würde -- nichts wird angefasst
lrlink apply --drive <identity>        # umbiegen, was bewiesen wurde, zuvor gesichert
```

Ein umbenanntes oder ersetztes Laufwerk lässt einen Katalog ein Volume nennen,
das es nicht mehr gibt. LR-LinkRepair schlägt einen neuen Ort erst vor, wenn
Fotos, die der Katalog kennt, dort nachweislich liegen, und rührt nie ein als
Backup markiertes Laufwerk an — ein Backup-Katalog, der auf sein Quelllaufwerk
zeigt, ist korrekt, so wie er ist.

[**Mehr dazu →**](de/13-offene-punkte.md#o-34-lr-linkrepair-verknüpfungen-reparieren-die-ins-leere-zeigen)

## LR-CheckVersion — in welchem Zustand jede Bibliothek ist

![Das LR-CheckVersion-Fenster](images/checkversion-de.png)

```bash
lrcheck report --statistics        # Stände, Flags, Sterne, Farben
lrcheck upgrade                    # die veralteten der Reihe nach durch Lightroom
```

Lightroom aktualisiert einen Katalog, wenn es ihn zum ersten Mal öffnet. Eine
seither nicht geöffnete Bibliothek bleibt, wo sie war — und eine über Jahre
gewachsene Sammlung verteilt sich auf mehrere Stände; die, an der dies gebaut
wurde, stand auf dreien.

Das ist mehr als Unordnung: Zwei Kataloge auf verschiedenen Ständen lassen
sich **nicht zusammenführen**, denn Spalten werden über den Namen zugeordnet,
und was ein neueres Schema hat und ein älteres nicht, verschwände
stillschweigend.

Also liest dies jede Bibliothek — aus dem Index von LR-MetaSearch, der sie
ohnehin alle kennt, oder von einem Laufwerk, was auch Bibliotheken findet, die
der Index nie gesehen hat — und sagt, welche zurückliegen, wie viele Fotos und
Ordner jede enthält, wie viele markiert, abgelehnt, unmarkiert oder bearbeitet
sind, wie sich die Sterne verteilen und welche Farbmarkierungen vorkommen.

Die einzige Handlung ist, **eine Bibliothek an Lightroom zu übergeben**, eine
nach der anderen, damit du die Aktualisierung selbst bestätigst. Diesen Dialog
beantwortet hier nichts: Ihn aus dem Programm heraus wegzuklicken hieße, einen
Knopf nach seiner Position zu suchen — das bricht beim nächsten
Lightroom-Update, es bricht unbemerkt, und es bricht an einer echten
Bibliothek.

In LR-MetaSearch gibt es einen gleichnamigen Reiter, der den Index benutzt, den
jenes Fenster ohnehin führt.

## LR-KeywordCraft

![Das LR-KeywordCraft-Fenster](images/keywordcraft-de.png)

**Was die Ordnernamen schon sagen, als Stichwörter an den Fotos.**

Aus `2026-11/2026-11-20 Bilderschule` in der Bibliothek `Fujifilm` werden die
Stichwörter `Bilderschule`, `2026-11-20`, `2026`, `November` und `Fujifilm`, an
jedem Foto des Ordners, dem sie fehlen. Namen, die vorher einen zweiten Blick
verdienen, etwa Tippfehler und überlange, zeigt es mit einem Vorschlag an. Auch
den Ordner selbst kann es umbenennen, auf der Platte und in der Bibliothek zugleich.

```bash
lrkey folders KATALOG                    # die Ordner der Bibliothek
lrkey plan    KATALOG --folder 2026-11   # welche Stichwörter wo fehlen
lrkey apply   KATALOG --folder 2026-11   # ergänzen, zuvor gesichert
lrkey undo    JOURNAL                    # genau diese wieder entfernen
```

- **Ergänzt, und berichtigt auf Wunsch.** Es zeigt Stichwörter, die falsch aussehen, und
  benennt sie um oder führt sie zusammen, wenn du es sagst. Keine Bilddatei wird angefasst.
- **Erst die Vorschau**, im Fenster mit einem Haken neben jedem Stichwort.
- **Lehnt** eine Bibliothek ab, die in Lightroom geöffnet ist, nicht sauber
  geschlossen wurde oder hinter Lightrooms aktuellem Stand zurückliegt.
- **Einen Lauf zurücknehmen** lässt in Ruhe, was seitdem in Lightroom geschah.

[**Mehr dazu →**](de/16-stichwoerter.md)

## Voraussetzungen und Grenzen

| | |
| --- | --- |
| Arbeitet mit | **Adobe Lightroom Classic** (der katalogbasierten Fassung) |
| Arbeitet **nicht** mit | Lightroom CC / dem Cloud-Lightroom, das keinen Ordnerbaum hat, den man umbauen könnte |
| Läuft auf | macOS und Windows, Python 3.9 oder neuer |
| Lizenz | MIT **oder** GPL-3.0-or-later — Sie wählen |

[**Installieren →**](de/02-installation.md) [**Vollständige Dokumentation →**](de/01-index.md)
