# LR-KeywordCraft — Stichwörter aus den Ordnernamen

**Revision r50.0.0 · Build-Datum 2027-01-01**

Wer Fotos nach Datum und Anlass ablegt, hat schon aufgeschrieben, was sie
zeigen, nur nicht dort, wo Lightroom sucht. `2026-11/2026-11-20 Bilderschule`
in der Bibliothek `Fujifilm` sagt fünf Dinge:

| Stichwort | Herkunft |
| --- | --- |
| `Bilderschule` | der Text hinter dem Datum |
| `2026-11-20` | das Datum |
| `2026` | das Jahr |
| `November` | der Monat, als Name |
| `Fujifilm` | die Bibliothek |

LR-KeywordCraft gibt sie jedem Foto in den gewählten Ordnern, soweit sie
fehlen.

> **Es ergänzt nur.** Kein vorhandenes Stichwort wird geändert oder entfernt,
> keine Bilddatei angefasst. Vorher wird die Bibliotheksdatei kopiert und die
> Kopie geprüft, und jeder Lauf lässt sich zurücknehmen.

![Das LR-KeywordCraft-Fenster](../images/keywordcraft-de.png)

## Vor dem ersten Lauf

1. **Die Bibliothek einmal im aktuellen Lightroom Classic öffnen**, damit sie
   auf dessen Stand ist. Eine ältere wird abgelehnt; welche zurückliegen, sagt
   LR-CheckVersion.
2. **Lightroom schließen.** Eine geöffnete Bibliothek wird abgelehnt, ebenso
   eine nicht sauber geschlossene: Dann steht ein Teil von ihr in einer
   Nebendatei (`.lrcat-wal`). Einmal in Lightroom öffnen und wieder schließen;
   diese Datei niemals löschen.
3. Das Laufwerk mit der Bibliothek anschließen. Die Fotos selbst müssen nicht
   erreichbar sein.

## Im Fenster

Zu öffnen über den Startbildschirm (`lrcs`) oder mit `lrkey gui`.

1. **Bibliothek wählen.** Die Liste bietet an, was der Index von LR-MetaSearch
   kennt; *Andere Bibliothek…* öffnet jede weitere. Die Zeile darunter sagt, ob
   sie beschrieben werden kann, und wenn nicht, warum.
2. **Links Ordner ankreuzen.** Ein Kreuz gilt auch für die Ordner darunter. Die
   Spalte *Datum* zeigt, was im Namen erkannt wurde.
3. **Rechts die Stichwörter prüfen**: woher jedes kommt, wie vielen Fotos es
   fehlt, wie viele es schon haben und ob die Bibliothek es bereits kennt. Was
   nicht gewünscht ist, abwählen.
4. ***Stichwörter ergänzen…*** fragt noch einmal nach, dann wird kopiert,
   geschrieben und geprüft. Bis dahin ist nichts geschrieben.
5. ***Letzten Lauf zurücknehmen…*** entfernt genau das, was dieser Lauf ergänzt
   hat.
6. ***In Lightroom öffnen*** übergibt die Bibliothek. Solange Lightroom sie offen
   hat, lässt sich hier nichts ergänzen; dass sie wieder geschlossen ist, merkt
   das Fenster selbst.

Der Balken darunter zeigt, wie weit ein Lauf ist; bei einer großen Bibliothek
entfällt das meiste auf Kopieren und Vergleichen der Datei. Die Ampel sagt, wie
er ausging:

| Lampe | Bedeutung |
| --- | --- |
| grün, rechts | geschrieben, und die Prüfung danach ist bestanden |
| gelb, Mitte | nicht ausgeführt, zum Beispiel weil Lightroom offen ist; die Bibliothek ist unverändert |
| rot, links | die Prüfung schlug fehl und die Kopie wurde zurückgespielt, oder etwas Unerwartetes geschah; erst die Meldung lesen |

## Auf der Kommandozeile

```bash
lrkey check   KATALOG                       # darf er beschrieben werden? ändert nichts
lrkey folders KATALOG                       # seine Ordner, so wie --folder sie erwartet
lrkey plan    KATALOG --folder 2026-11      # welche Stichwörter wo fehlen
lrkey apply   KATALOG --folder 2026-11      # ergänzen, nach Rückfrage
lrkey runs                                  # alle früheren Läufe
lrkey undo    JOURNAL                       # einen davon zurücknehmen
```

| Option von `plan` und `apply` | Bedeutung |
| --- | --- |
| `--folder ORDNER` | dieser Ordner und alles darunter; mehrfach möglich |
| `--all` | alle Ordner der Bibliothek |
| `--library-name TEXT` | das Stichwort der Bibliothek; sonst ihr Dateiname |
| `--leave-out ART` | kein Stichwort dieser Art: `text`, `date`, `year`, `month`, `library` |
| `--without STICHWORT` | dieses eine Stichwort nicht |
| `--keep-together` | `A - B` bleibt ein Stichwort |
| `--innermost-only` | übergeordnete Ordner nicht lesen |
| `--storage-folder NAME` | diesen Ordnernamen wie `RAW` behandeln: kein Stichwort |
| `--date-format FORM` | `iso` (2026-11-20, der Standard), `dots` (2026.11.20), `german` (20.11.2026) |
| `--month-language SPRACHE` | `de` oder `en`; sonst die Sprache der Ausgabe |

`apply` kennt außerdem `--yes` (nicht nachfragen) und `--runs-dir` (wohin
Sicherung und Journal kommen).

## Wie ein Name gelesen wird

| Im Pfad | Ergibt |
| --- | --- |
| `2026-11-20`, `2026.11.20`, `20.11.2026` am Anfang eines Namens | Datum, Jahr und Monat; immer in der einen gewählten Schreibweise |
| `2026-10-19...26 Herbstreise` | einen Zeitraum: `Herbstreise`, `2026`, `Oktober`, aber kein einzelnes Datum |
| ein Zeitraum über zwei Monate oder Jahre | nur, was für jeden Tag darin gilt |
| `2026-11`, `2026/11`, `2026/November` | Jahr und Monat |
| `Hafen - Nacht` | zwei Stichwörter, `Hafen` und `Nacht` |
| `Portfolio` | den Text und die Bibliothek; ein Datum wird nicht erfunden |
| `RAW`, `JPEG`, `Export`, `_Arbeit` und Ähnliches | nichts: Solche Ordner beschreiben nur die Ablage |
| Text der übergeordneten Ordner | ebenfalls ein Stichwort, wenn nicht abgeschaltet |

Der Name des Stammordners selbst bleibt außen vor, es sei denn, er beginnt mit
einem Datum. Groß- und Kleinschreibung zählt nicht: Gibt es `bilderschule`,
entsteht kein zweites `Bilderschule`. Neue Stichwörter kommen flach in die
Stichwortliste.

## Was geschrieben wird

- Zeilen in `AgLibraryKeyword` (neue Stichwörter) und `AgLibraryKeywordImage`
  (Zuordnungen), mit Ids aus Lightrooms eigenem Zähler,
- Änderungszähler und -zeit der betroffenen Fotos,
- die beiden Tabellen hinter Lightrooms Stichwortvorschlägen, für die
  Stichwörter des Laufs neu gezählt.

Diese Liste ist nicht geraten. Zwei von Lightrooms eigenen Sicherungen, zwischen
denen 51.165 Zuordnungen entstanden waren, wurden Tabelle für Tabelle
verglichen.

**Die Bilddateien bleiben, wie sie sind.** Lightroom macht es genauso: In diesem
Vergleich hatte sich kein einziger von 10.027 gespeicherten XMP-Blöcken
geändert. Sollen die Stichwörter in die Dateien, in Lightroom die Fotos
markieren und *Metadaten > Metadaten in Datei speichern* wählen (⌘S / Strg+S).

## Sicherheit und der Weg zurück

Jeder Lauf bekommt einen eigenen Ordner mit Sicherung und Journal, unter macOS
in `~/Library/Application Support/LR-CompanionSuite/keywordcraft-runs/`. Die
Reihenfolge steht fest: prüfen, kopieren, Kopie vergleichen, in einer
Transaktion schreiben, Bibliothek prüfen. Schlägt die letzte Prüfung fehl, kommt
die Kopie von selbst zurück.

**Zurücknehmen spielt nicht die Kopie ein.** Vielleicht wurde seitdem in
Lightroom gearbeitet, und die alte Datei nähme diese Arbeit mit. Entfernt werden
nur die Zuordnungen dieses Laufs und die Stichwörter, die er angelegt hat,
soweit sie inzwischen nichts anderes benutzt.

Die Kopien sind so groß wie die Bibliotheksdatei und werden vom Werkzeug nie
gelöscht. Alte Laufordner selbst entfernen, sobald alles stimmt; ohne sein
Journal lässt sich ein Lauf nicht mehr zurücknehmen.

## Gemeinsam mit Lightroom ausprobieren

Ob Lightroom mit einer Bibliothek zufrieden ist, zeigt nur Lightroom. Dafür
entsteht hiermit eine kleine Bibliothek mit **Kopien** von zwanzig Fotos aus
einer vorhandenen; diese wird nur gelesen und muss geschlossen sein:

```bash
python scripts/make_keyword_testbed.py ECHT.lrcat ~/Pictures/LR-KeywordCraft-Test
```

| Schritt | Was zu tun ist | Was zu sehen sein sollte |
| --- | --- | --- |
| 1 | `Fujifilm Test.lrcat` in Lightroom öffnen und wieder schließen | 20 Fotos in sechs Ordnern. Beim ersten Mal meldet Lightroom eventuell, dass `.lrcat-data` fehlt; es legt ihn neu an |
| 2 | In LR-KeywordCraft wählen, alle Ordner ankreuzen | 61 Zuordnungen an 20 Fotos |
| 3 | *Stichwörter ergänzen…* | eine grüne Ampel und „Fertig und geprüft“ |
| 4 | In Lightroom öffnen | die neuen Stichwörter in der Stichwortliste, mit richtigen Zahlen; ein Klick auf den Pfeil daneben zeigt die Fotos |
| 5 | Einem Foto ein eigenes Stichwort geben, zum Beispiel `Von Hand`; Lightroom schließen | |
| 6 | In LR-KeywordCraft *Letzten Lauf zurücknehmen…* | 61 Zuordnungen entfernt |
| 7 | In Lightroom öffnen | die Stichwörter des Laufs sind weg, `Von Hand` ist noch da |

Die Zahlen gehören zu der Bibliothek, mit der dies geschrieben wurde; wie viele
Zuordnungen es werden, hängt davon ab, welche Stichwörter die kopierten Fotos
schon tragen. Den Ordner danach löschen.

## Grenzen

- Nachgewiesen an Bibliotheken mit Stand 1504001. Ein neuerer wird gemeldet,
  nicht abgelehnt.
- Stichwörter werden nie unter ein Oberstichwort gehängt, nie umbenannt und nie
  zusammengelegt.
- Eine Smart-Sammlung oder Suche nach Stichwörtern sieht die neuen erst, wenn
  Lightroom die Bibliothek wieder geöffnet hat.
- Der Index von LR-MetaSearch kennt sie, sobald die Bibliothek dort aufgefrischt
  wurde.

## Siehe auch

- [13-offene-punkte.md](13-offene-punkte.md) — O-50, und was entschieden wurde
- [06-sicherheit.md](06-sicherheit.md) — warum die Suite Kataloge so behandelt, wie sie es tut
- [15-bibliotheksindex.md](15-bibliotheksindex.md) — über alle Bibliotheken nach diesen Stichwörtern suchen
