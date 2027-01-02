<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/brand/suite-128-light.png">
    <img src="docs/images/brand/suite-128-dark.png" alt="LR-CompanionSuite" width="96" height="96">
  </picture>
</p>

# LR-CompanionSuite

**Fünf Werkzeuge, die neben Adobe Lightroom Classic stehen, statt es zu ersetzen.**

[![Revision](https://img.shields.io/badge/revision-r56.0.0-blue)](CHANGELOG.md)
[![Build-Datum](https://img.shields.io/badge/build-2027--01--01-lightgrey)](CHANGELOG.md)
[![Python](https://img.shields.io/badge/python-3.9%2B-blue)](pyproject.toml)
[![Lizenz](https://img.shields.io/badge/Lizenz-MIT%20ODER%20GPL--3.0--or--later-green)](LICENSE)

🌐 **[Website](https://andy-freund.gitlab.io/LR-CompanionSuite/)** · 🇬🇧 [This page in English](README.md) · 📚 [Dokumentation](docs/de/) · [Documentation in English](docs/en/)

<sub>Zu Hause ist das Projekt bei [GitLab](https://gitlab.com/andy-freund/LR-CompanionSuite) — Tickets und Merge Requests gehören dorthin. GitHub trägt einen Nur-Lese-Spiegel.</sub>

---

| | | |
| :---: | --- | --- |
| <img src="docs/images/brand/logo-64-dark.png" width="48" alt=""> | **LR-FolderCraft** · `lrfc` | Den Ordnerbaum umsortieren — Dateien und Katalog in einem Zug, sodass nichts verloren geht und jeder Lauf zurücknehmbar ist. |
| <img src="docs/images/brand/metasearch-64-dark.png" width="48" alt=""> | **LR-MetaSearch** · `lrms` | Über alle Bibliotheken suchen, Doppeltes finden und aus einer Auswahl Kataloge bauen. Liest nur. |
| <img src="docs/images/brand/linkrepair-64-dark.png" width="48" alt=""> | **LR-LinkRepair** · `lrlink` | Katalogverknüpfungen reparieren, die ins Leere zeigen, nachdem ein Laufwerk umbenannt oder eine Bibliothek verschoben wurde — nie ohne Beweis, nie auf einem als Backup markierten Laufwerk. |
| <img src="docs/images/brand/checkversion-64-dark.png" width="48" alt=""> | **LR-CheckVersion** · `lrcheck` | In welchem Zustand jede Bibliothek ist — Fotos, Ordner, Flags, Sterne und Farben — und welche hinter dem Stand zurückliegen, den Lightroom heute schreibt. Liest nur; das Aktualisieren bleibt deine Bestätigung in Lightroom. |
| <img src="docs/images/brand/keywordcraft-64-dark.png" width="48" alt=""> | **LR-KeywordCraft** · `lrkey` | Aus dem, was die Ordnernamen schon sagen — Text, Datum, Jahr, Monat, Bibliothek —, Stichwörter an den Fotos machen. Berichtigt sie auch; jeder Lauf ist zurücknehmbar. |

`lrcs` öffnet einen Startbildschirm, der alle fünf anbietet. Ein Klick
irgendwo auf eine Kachel startet ihr Werkzeug.

---

# LR-FolderCraft

**Die Ordner einer Adobe-Lightroom-Classic-Bibliothek umsortieren — ohne die Katalogverknüpfung zu verlieren.**

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/before-after-de-dark.svg">
    <img src="docs/images/before-after-de-light.svg" alt="Vorher: fünf Jahresordner. Nachher: ein Ordner je Tag, jede Katalogverknüpfung erhalten." width="940">
  </picture>
</p>

## Das Problem

Die Lightroom-Bibliothek ist über die Jahre gewachsen und besteht aus einigen
Jahresordnern mit jeweils mehreren tausend Bildern. Gewünscht wären
Tagesordner — oder Kameraordner, oder Kalenderwochen. Verschiebt man die
Dateien aber im Finder oder Explorer, reißt jede Katalogverbindung ab, und
zehntausend Fotos von Hand im Ordner-Bedienfeld zu sortieren ist kein Plan.

## Was das Werkzeug tut

LR-FolderCraft verschiebt die Dateien **und** schreibt den Katalog in einem
Vorgang um. Erhalten bleiben:

- ✅ Entwicklungseinstellungen und der komplette Verlauf
- ✅ Virtuelle Kopien (sie folgen ihrem Master automatisch)
- ✅ Sammlungen, Stichwörter, Markierungen, Bewertungen, Farbmarkierungen
- ✅ Stapel, Vorschauen, Smart-Vorschauen
- ✅ XMP-Sidecar-Dateien, die mit ihrem Foto mitwandern

Am Katalog ändern sich nur zwei Dinge: neue Zeilen in `AgLibraryFolder` und ein
anderer Wert in `AgLibraryFile.folder`. Die Bildzeilen werden nie angefasst —
genau deshalb kann an den Bearbeitungen nichts verloren gehen.

![LR-FolderCraft](docs/images/gui-de.png)

<details><summary>…dasselbe im Terminal</summary>

![LR-FolderCraft TUI](docs/images/tui-de.svg)

</details>

## Schnellstart

```bash
git clone https://gitlab.com/andy-freund/LR-CompanionSuite.git
cd LR-CompanionSuite
./install/install-macos.sh              # macOS und Linux
# Windows: powershell -ExecutionPolicy Bypass -File .\install\install-windows.ps1
```

Danach, **mit geschlossenem Lightroom Classic**:

```bash
lrfc info  /Volumes/Fotos/2019/2019.lrcat        # nur lesen, nur ansehen
lrfc plan  /Volumes/Fotos/2019/2019.lrcat -s day # zeigt genau, was passieren würde
lrfc apply /Volumes/Fotos/2019/2019.lrcat -s day # führt es aus
```

Oder eine der Oberflächen:

```bash
lrfc gui   # grafisch, braucht das Extra gui
lrfc tui   # Text, im Terminal
```

`plan` schreibt nichts. Ausgabe prüfen, dann `apply` starten.

Die Fenster öffnen in *Türkis, dunkel*; **Aktionen → Farben** bietet sechs
weitere Schemata an, darunter die Systemfarben. Die Wahl gilt für die ganze
Suite und lässt sich auch mit `lrcs --colours <name>` setzen.

## Ordnerstrukturen

Eine Struktur ist eine Liste von Ebenen; jede Ebene ist ein Template. Vierzehn
Vorlagen sind eingebaut:

| Vorlage | Ergebnis |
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
| `year/month-name` | `2019/01 Januar` |

`lrfc presets` zeigt alle Vorlagen, `lrfc tokens` alle Platzhalter.

**Vorhandene Ordner** — thematische wie `Urlaub` und datierte wie
`2019-04-15 Ostern in Tirol` werden erkannt; datierte behalten standardmäßig
Namen und Bilder. `--interactive` fragt Sie zu jedem Ordner,
`--subfolder-action`, `--dated-folder-action` und `--folder-action ID=AKTION`
setzen es ohne Rückfrage. Siehe [bedienung.md](docs/de/04-bedienung.md).

Beliebige Kombinationen sind möglich — Ebenen mit `/` trennen:

```bash
lrfc plan KATALOG -s '{camera_slug}/{iso_year}-W{iso_week}'
lrfc plan KATALOG -s '{yyyy}/{mm} {month_name}/{dd} {weekday_short}'
```

Verfügbare Platzhalter sind unter anderem `{yyyy} {yy} {mm} {m} {dd} {d} {hh}
{mi} {month_name} {month_short} {quarter} {iso_week} {iso_year} {weekday}
{weekday_short} {doy} {camera} {camera_slug} {camera_sn} {lens} {lens_slug}
{format} {ext} {orig_folder}`.

Mit `--lang de` sind Monats- und Wochentagsnamen deutsch.

## Sicherheit

Das Werkzeug verändert die Katalogdatenbank. Es ist so gebaut, dass ein Fehler
keine halb sortierte Bibliothek hinterlassen kann:

1. **Vorprüfungen** — Lightroom geschlossen, Schreibrechte, freier Speicher.
2. **Geprüftes Backup** — der Katalog wird kopiert und die Kopie per SHA-256
   verifiziert, bevor irgendetwas anderes geschieht.
3. **Vorbereitete Transaktion** — alle Katalogänderungen werden erstellt, aber
   noch nicht bestätigt.
4. **Journalisierte Verschiebungen** — jede Dateibewegung wird protokolliert,
   geflusht und per fsync gesichert, *bevor* sie versucht wird.
5. **Commit zuletzt** — der Katalog wird erst bestätigt, wenn alle Dateien
   angekommen sind.
6. **Automatischer Rollback** — scheitert eine Bewegung, wird die
   Katalogtransaktion verworfen und alle bereits verschobenen Dateien werden
   zurückgelegt.
7. **Verifikation** — danach wird jeder Katalogpfad gegen die Platte geprüft.

`lrfc undo JOURNAL` macht einen abgeschlossenen Lauf rückgängig.

Vorhandene Dateien werden nie überschrieben. Ein Namenskonflikt wird durch
Umbenennen gelöst (der Katalog wird entsprechend nachgeführt), alternativ
`--conflict skip`.

**Trotzdem immer ein unabhängiges Backup vorhalten.** Siehe
[docs/de/06-sicherheit.md](docs/de/06-sicherheit.md).

---

# LR-MetaSearch

**Über alle Lightroom-Classic-Bibliotheken suchen — auch über die, deren
Laufwerk gerade im Schrank liegt.**

Wer über die Jahre mit mehreren Katalogen gearbeitet hat, kommt irgendwann zu
einer Frage, die keiner davon beantworten kann: *In welcher Bibliothek liegt
dieses Foto eigentlich?* LR-MetaSearch beantwortet sie und sagt dann, welches
Laufwerk anzuschließen ist.

![LR-MetaSearch](docs/images/metasearch-de.png)

```bash
lrms --lang de scan                              # alle erreichbaren Bibliotheken einlesen
lrms --lang de find --keyword Hochzeit --min-rating 4
lrms --lang de duplicates                        # was mehrfach vorhanden ist
lrms --lang de export --keyword "Best of" --to ~/Desktop/Auswahl
lrms --lang de gui                               # oder das Fenster
```

**Es liest nur.** Kein Katalog wird zum Schreiben geöffnet, keine Bilddatei
angefasst; ein Test vergleicht den Katalog Byte für Byte vor und nach jedem
Durchlauf. Das Einzige, worin je ein Katalog geschrieben wird, ist eine
*Kopie*, die das Werkzeug selbst angelegt hat.

An der Sammlung, an der es entstand: **47 Bibliotheken, 183.407 Fotos, 1.054
Stichwörter, eingelesen in 26 Sekunden** — ohne eine einzige Bilddatei zu
öffnen, weil Lightroom die EXIF-Daten beim Import bereits geerntet hat.

- Kopien und Sicherungen von Katalogen werden **erkannt und nur einmal
  gezählt**, über die Überlappung ihrer Foto-UUIDs statt über Namen.
- Ein Laufwerk wird über seine **VolumeUUID** erkannt, nicht über einen Namen,
  den zwei Laufwerke tragen können. Und ein Laufwerk, das an anderer
  Stelle zurückkommt, wird über diese Kennung wiedergefunden, ohne einen einzigen
  Katalog zu lesen. `lrms drives` sagt, was angeschlossen ist, was sich bewegt hat
  und was noch niemand eingelesen hat.
- Doppelte Dateien werden allein aus den Katalogen gefunden, funktionieren also
  bei abgestecktem Laufwerk. Visuelle Ähnlichkeit gibt es bewusst nicht —
  [die Doku sagt, warum](docs/de/15-bibliotheksindex.md).
- Der Export kopiert jede Bibliothek und verkleinert die Kopie; alles, was
  übrig bleibt, hat Lightroom selbst geschrieben — jede Kopie so benannt, dass
  sie nicht mit ihrer Bibliothek verwechselt wird. Ein letzter, freiwilliger
  Schritt legt die Kopien in **einen** Katalog zusammen, damit Lightroom einen
  zum Öffnen hat statt mehrerer zum Importieren; er entsteht nur aus den Kopien
  und wird nur herausgegeben, wenn er seine Prüfungen besteht. Nur der
  Maskenspeicher einer Bibliothek kann mitkommen — es ist der, den die
  zusammengeführten Fotos wirklich brauchen —, und jedes Foto, dessen Maskendaten zurückbleiben, wird benannt: im Fenster und in einer CSV neben dem Ergebnis —
  samt der Anleitung, wie Lightroom sie neu berechnet (*KI-Einstellungen
  aktualisieren*, ⌥⌘U). Die verkleinerten Kopien liegen in
  `Auswahl-Bibliotheken/`, eine Ebene unter dem Ergebnis.
- Suche nach Stichwort, Kamera, Objektiv, Bibliothek, Laufwerk, Ordnername,
  Teil eines Dateinamens, Dateiendung, Format, ISO, Brennweite, Blende,
  Aufnahmedatum, Jahr, Monat, Bewertung, Farbmarkierung, GPS-Position und
  Original/Kopie, beliebig kombiniert.
- **Auch Lightrooms eigene Entscheidungen sind Kriterien**: das Flag
  (markiert, unmarkiert, abgelehnt), ob ein Foto je entwickelt wurde, und die
  Stichworthierarchie als Baum — einen Ast wählen findet alles darunter.
- **Was mit einem Foto gemacht wurde**: welche Masken — KI Motiv, Himmel,
  Hintergrund, Person, Objekt, Pinsel, Verläufe oder keine — und welche anderen
  Bearbeitungen: retuschiert, beschnitten, Schwarzweiß. Aus den
  Entwicklungseinstellungen gelesen und an echten Bibliotheken geprüft.
- **Jedes Feld bietet an, was wirklich da ist.** Ein „…“-Knopf neben jedem
  Kriterium listet die vorhandenen Werte auf, mit der Zahl der Fotos je Wert
  und Kästchen zum Ankreuzen. Gezählt wird unter den bereits gesetzten
  Kriterien — wer eine Kamera wählt, ändert damit, was die Jahresliste sagt.
  Eine Zahl neben einem Wert ist die Zusage, dass er irgendwohin führt.
  Dieselben Listen auf der Kommandozeile: `lrms values camera`,
  `lrms find --is camera=X100VI`.
- **Vier Wege, den Index aktuell zu halten** — alles auffrischen, nur die
  zurückliegenden Bibliotheken nachholen, neu aufbauen oder alles verwerfen —
  keiner davon verlangt eine Ordnerwahl, denn der Index weiß, wo jede
  Bibliothek lag. Markierungen und Gruppen überstehen das erneute Einlesen;
  eine Bibliothek, deren Laufwerk im Schrank liegt, wird benannt und nie
  entfernt.
- **Benannte Profile** bündeln einzulesende Ordner, Suchkriterien und
  Exportziel unter einem Namen — im Reiter Einstellungen laden, dem ersten
  Reiter, noch vor allem anderen. Ein fertiger Export bietet an, die
  Einstellungen zu behalten, die ihn erzeugt haben: in diese Vorlage oder als
  neue.
- **Ein Rechtsklick erreicht die Sache selbst.** Überall, wo eine Bibliothek,
  ein Ordner oder ein Foto gezeigt wird — hier und in den drei anderen
  Werkzeugen —, öffnet das Menü die Bibliothek in Lightroom, zeigt sie im
  Finder oder Explorer oder kopiert ihren Pfad. Eine Bibliothek, deren
  Laufwerk im Schrank liegt, sagt das, statt zu scheitern.

[**Vollständige Dokumentation →**](docs/de/15-bibliotheksindex.md)

---

# LR-LinkRepair

**Katalogverknüpfungen reparieren, die ins Leere zeigen — nie ohne Beweis, nie auf einem als Backup markierten Laufwerk.**

Ein Katalog merkt sich den Ort seiner Fotos als absoluten Pfad. Wird ein
Laufwerk umbenannt oder ersetzt, oder eine Bibliothek verschoben, zeigt dieser
Pfad ins Leere: Lightroom meldet jedes Foto darin als fehlend. Von Hand ist das
*Fehlenden Ordner suchen*, einmal je Root-Ordner, wiederholt über jede
Bibliothek auf einem Laufwerk.

```bash
lrlink drives                    # jedes bekannte Laufwerk, Backups markiert
lrlink plan  --drive <identity>  # zeigen, was umgebogen würde -- nichts wird angefasst
lrlink apply --drive <identity>  # umbiegen, was bewiesen wurde, zuvor gesichert
lrlink undo  <journal-datei>     # und zurücknehmen, wenn gewünscht
```

- **Nie ohne Beweis.** Ein Kandidat wird erst vorgeschlagen, wenn Fotos, die
  der Katalog nennt, nachweislich dort liegen — derselbe Beweis, den
  LR-MetaSearchs Export bereits für seine Kopien nutzt.
- **Nie auf einem Backup-Laufwerk.** `lrlink mark-backup` merkt sich, dass ein
  Laufwerk ein Backup-Ziel ist, und `plan`/`apply` lassen es dann vollständig
  in Ruhe: Ein Backup-Katalog, der auf sein Quelllaufwerk zeigt, ist korrekt,
  so wie er ist.
- **Rückgängig machbar.** Es ändert sich genau eine Spalte je Root-Ordner
  (`AgLibraryRootFolder.absolutePath`). Der Katalog wird zuerst gesichert und
  geprüft, jede Aktion wird protokolliert, bevor sie versucht wird, und
  `lrlink undo` macht einen abgeschlossenen Lauf rückgängig.
- Nutzt denselben Laufwerks-/Bibliotheksindex, den `lrms scan` bereits baut —
  der muss zuerst laufen.

[**Mehr dazu →**](docs/de/13-offene-punkte.md#o-34-lr-linkrepair-verknüpfungen-reparieren-die-ins-leere-zeigen)

# LR-CheckVersion

**In welchem Zustand jede Bibliothek ist — und welche zurückliegen.**

Lightroom aktualisiert einen Katalog beim ersten Öffnen. Eine seither nicht
geöffnete Bibliothek bleibt, wo sie war: Die Sammlung, an der dies gebaut
wurde, stand auf **drei** Ständen — und zwei Kataloge auf verschiedenen
Ständen lassen sich nicht zusammenführen, denn Spalten werden über den Namen
zugeordnet, und was ein neueres Schema hat und ein älteres nicht, verschwände
stillschweigend.

```bash
lrcheck report --statistics      # Stände, Flags, Sterne, Farben
lrcheck report --health          # fehlende Dateien, doppelte Namen, seltsame Daten
lrcheck upgrade                  # die veralteten der Reihe nach durch Lightroom
```

- Je Bibliothek: Fotos, Ordner, virtuelle Kopien, markiert / abgelehnt /
  unmarkiert, bearbeitet, Sterne 0 bis 5, Farbmarkierungen.
- Und was sonst wissenswert ist: Laufwerk nicht angeschlossen, von Lightroom
  geöffnet, ungeschriebene Änderungen daneben, Maskendaten. Noch nicht gelesene
  Flags werden als *unbekannt* gemeldet, nie als null.
- **Zustandsprüfung** auf Wunsch: nicht erreichbare Stammordner, Dateien nicht
  am verzeichneten Ort, Fotos ohne Ordner im Katalog, doppelte Namen innerhalb
  eines Ordners, Aufnahmezeiten in der Zukunft oder gar keine, Ordner ohne
  Fotos. Ein Laufwerk im Schrank wird von verlorenen Dateien unterschieden,
  denn „Laufwerk anschließen“ ist eine andere Antwort. Zahlen statt Listen —
  *welche* Fotos, dafür ist LR-MetaSearch da.
- Liest aus dem Index von LR-MetaSearch — oder von einem Laufwerk, das der
  Index nie gesehen hat.
- **Liest nur.** Die einzige Handlung übergibt eine Bibliothek an Lightroom,
  damit *du* die Aktualisierung bestätigst — Lightroom Classic bietet dafür
  keinen Weg per Skript, und seinen Dialog nach Knopfposition wegzuklicken
  bräche unbemerkt an einer echten Bibliothek.

In LR-MetaSearch gibt es einen gleichnamigen Reiter.

# LR-KeywordCraft

![Das LR-KeywordCraft-Fenster](docs/images/keywordcraft-de.png)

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

[**Mehr dazu →**](docs/de/16-stichwoerter.md)

---

## Voraussetzungen

- Python 3.9 oder neuer (macOS bringt eine passende Version mit)
- Adobe-Lightroom-Classic-Katalog, Schemaversion 11.x–19.x
  (verifiziert gegen 18.0.0 / Lightroom Classic 14)
- Lightroom Classic **geschlossen**, während das Werkzeug läuft

Die Kommandozeile benötigt nur die Standardbibliothek. `lrfc tui` bringt
[Textual](https://textual.textualize.io/) mit, `lrfc gui`
[PySide6](https://doc.qt.io/qtforpython/) — beides optionale Extras.

## Dokumentation

| | Deutsch | English |
| --- | --- | --- |
| Überblick | [docs/de/01-index.md](docs/de/01-index.md) | [docs/en/01-index.md](docs/en/01-index.md) |
| Installation | [installation.md](docs/de/02-installation.md) | [installation.md](docs/en/02-installation.md) |
| Bedienung | [bedienung.md](docs/de/04-bedienung.md) | [usage.md](docs/en/04-usage.md) |
| Strukturen & Platzhalter | [strukturen.md](docs/de/05-strukturen.md) | [structures.md](docs/en/05-structures.md) |
| Funktionsweise | [funktionsweise.md](docs/de/08-funktionsweise.md) | [how-it-works.md](docs/en/08-how-it-works.md) |
| Sicherheit & Wiederherstellung | [sicherheit.md](docs/de/06-sicherheit.md) | [safety.md](docs/en/06-safety.md) |
| Architektur | [architektur.md](docs/de/09-architektur.md) | [architecture.md](docs/en/09-architecture.md) |
| Weiterentwicklung | [entwicklung.md](docs/de/10-entwicklung.md) | [development.md](docs/en/10-development.md) |
| Versionierung | [versionierung.md](docs/de/11-versionierung.md) | [versioning.md](docs/en/11-versioning.md) |
| FAQ | [faq.md](docs/de/07-faq.md) | [faq.md](docs/en/07-faq.md) |
| Offene Punkte | [offene-punkte.md](docs/de/13-offene-punkte.md) | [open-issues.md](docs/en/13-open-issues.md) |
| Prompts | [prompts.md](docs/de/14-prompts.md) | [prompts.md](docs/en/14-prompts.md) |

## Lizenz

Doppelt lizenziert: **MIT ODER GPL-3.0-or-later**. Nach Wahl anwendbar.
Siehe [LICENSE](LICENSE), [LICENSE-MIT](LICENSE-MIT), [LICENSE-GPL-3.0](LICENSE-GPL-3.0).

## Haftungsausschluss

Bereitstellung ohne jede Gewährleistung. Adobe, Lightroom und Lightroom Classic
sind Marken der Adobe Inc. Dieses Projekt steht in keiner Verbindung zu Adobe
Inc. und wird von Adobe weder unterstützt noch empfohlen.
