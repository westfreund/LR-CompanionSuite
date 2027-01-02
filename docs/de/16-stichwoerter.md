# LR-KeywordCraft — Stichwörter aus den Ordnernamen

**Revision r56.1.0 · Build-Datum 2027-01-02**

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

> **Das Ergänzen ändert kein vorhandenes Stichwort**, und eine Bilddatei wird nie angefasst.
> Nur *Berichtigen…* und *Ordner umbenennen…* ändern Vorhandenes, und das nur auf
> ausdrücklichen Wunsch. Vorher wird die Bibliotheksdatei kopiert und die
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
   nicht gewünscht ist, abwählen. *Namen prüfen…* zeigt, was vorher einen zweiten
   Blick verdient, siehe [unten](#namen-prüfen-bevor-sie-stichwörter-werden).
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

## Wenn Ordner und Stichwörter fehlen

Dann sagt ein farbiger Hinweis über den beiden Seiten, warum:

| Hinweis | Was zu tun ist |
| --- | --- |
| Lightroom hat diese Bibliothek geöffnet | Lightroom Classic ganz beenden |
| Diese Bibliothek wurde nicht sauber geschlossen | einmal in Lightroom öffnen und normal schließen; die Datei `.lrcat-wal` niemals löschen |
| Diese Bibliothek ist nicht zu finden | das Laufwerk anschließen |
| Diese Bibliothek konnte nicht gelesen werden | die Meldung unter der Überschrift lesen |
| In diese Bibliothek kann noch nichts geschrieben werden | darunter steht, was fehlt, zum Beispiel eine neuere Lightroom-Version; Ordner und Stichwörter sind trotzdem zu sehen |

Verloren ist nichts. Das Fenster sieht alle zwei Sekunden nach, und alles erscheint von
selbst, sobald der Grund behoben ist.

## Namen prüfen, bevor sie Stichwörter werden

Ein Ordnername ist schnell getippt, nach einem Stichwort wird jahrelang gesucht.
Die Zahl an ***Namen prüfen…*** sagt, wie viele Texte der angekreuzten Ordner
auffallen:

![Die Liste der Namen](../images/keywordcraft-names-de.png)

| Warum | Vorschlag |
| --- | --- |
| Ein Wort gleicht fast einem, das als Stichwort oder in anderen Ordnernamen öfter vorkommt | dessen Schreibweise |
| Das [Wörterbuch](#das-wörterbuch) kennt ein Wort nicht, aber ein fast gleiches | dieses |
| Ein Text besteht aus mehreren Namen, `Hafen mit Bilderschule` | mehrere Stichwörter |
| Ein Text ist lang: ab fünf Wörtern oder über 40 Zeichen | die bekannten Namen darin; sonst bleibt das Feld leer |

Nichts ist vorab angekreuzt. Ein Doppelklick auf *Wird zu* lässt dich etwas
anderes eintippen: Ein Komma ergibt mehrere Stichwörter, ein leeres Feld keines.
Was du übernimmst, zeigt die Vorschau sofort, und es wird für diese Bibliothek
gemerkt. **Die Ordner behalten ihre Namen**; geändert wird nur, was daraus als
Stichwort entsteht.

**Wo das gemerkt wird.** In einer kleinen Textdatei neben der Bibliothek, zum
Beispiel `Fujifilm.lrkey.json`. Sie wandert mit dem Laufwerk auf einen anderen
Rechner und lässt sich lesen und bearbeiten; löschen heißt: alles auf Anfang.
Lightroom beachtet sie nicht. Darf in den Ordner nicht geschrieben werden, liegt
die Auswahl stattdessen in den Einstellungen der Suite.

**Ein anderes Wort für die Bibliothek.** Neben *Bibliothek als* steht ihr
Dateiname. Das Feld lässt sich überschreiben, und die Liste darin bietet
vorhandene Stichwörter an, die ein Wort mit ihm teilen. Auch diese Wahl wird
gemerkt; die Bibliotheksdatei selbst wird nie umbenannt.

**Was die Prüfung nicht kann.** Sie vergleicht Buchstaben und versteht keinen
Sinn: Ein richtig geschriebener, aber falscher Name fällt nicht auf. Von zwei
Schreibweisen schlägt sie die vor, die schon Stichwort ist, sonst die häufigere,
außer das Wörterbuch kennt nur die andere. Wird trotzdem die falsche vorgeschlagen,
zuerst das Stichwort berichtigen, siehe [unten](#berichtigen).

## Die Stichwörter, die es schon gibt

Die zweite Seite, ***Vorhandene Stichwörter***, zeigt alle Stichwörter der Bibliothek mit
der Zahl ihrer Fotos. Das Ansehen ändert nichts in der Bibliothek.

![Die vorhandenen Stichwörter](../images/keywordcraft-keywords-de.png)

| Farbe | Bedeutung | Wann |
| --- | --- | --- |
| rot, *Fehler?* | sehr wahrscheinlich ein Fehler | fast geschrieben wie ein Stichwort mit mindestens dreimal so vielen Fotos; oder dasselbe Wort zweimal an derselben Stelle |
| gelb, *bitte ansehen* | kann durchaus stimmen | fast gleich geschrieben, aber ohne klare Mehrheit; das [Wörterbuch](#das-wörterbuch) kennt ein ähnliches Wort; eine andere Form eines Wortes (`Portrait`, `Portraits`); dasselbe Wort unter einem anderen Oberstichwort; mehrere Namen in einem; lang; nur an einem Foto oder an keinem |
| grün, *unauffällig* | nichts aufgefallen | auch alles, was du für richtig erklärt hast |

**Grün heißt nicht, dass das Wort zu den Bildern passt.** Ein richtig geschriebener, aber
falscher Name bleibt grün, ebenso ein Tippfehler, zu dem weder die Bibliothek noch das
Wörterbuch etwas weiß. Auch Rot
ist eine Vermutung: Die häufigere Schreibweise ist nicht immer die richtige.

- Ein Klick auf eine Spaltenüberschrift sortiert. Über der Liste stehen eine Suche und eine
  Auswahl nach Farbe.
- ***Ist richtig so*** stellt die ausgewählten Stichwörter auf Grün und merkt es sich in der
  Datei neben der Bibliothek, `Fujifilm.lrkey.json`. *Wieder melden* nimmt das zurück.
- ***Als Liste speichern…*** schreibt, was gerade zu sehen ist, in eine CSV-Datei für eine
  Tabellenkalkulation.

Solange Lightroom die Bibliothek offen hat, bleibt die Seite leer, siehe
[unten](#wenn-ordner-und-stichwörter-fehlen).

### Das Wörterbuch

Ein Tippfehler, der allein steht, etwa `Spatziergang`, hat in der Bibliothek nichts, womit
er sich vergleichen ließe. Deshalb wird zusätzlich die Rechtschreibprüfung von macOS
gefragt, auf Deutsch und Englisch. Sie braucht kein Internet. Unter Windows und Linux gibt
es sie vorerst nicht; die übrigen Prüfungen sind dort dieselben.

- **Es weist nur hin.** Die meisten Orte und Personen kennt es nicht und möchte manche davon
  in etwas anderes verwandeln. Seine Vorschläge sind deshalb gelb, nie rot, und der Knopf,
  der alle Vorschläge ankreuzt, lässt sie aus.
- **Du weißt es besser?** *Ist richtig so* klärt das, auf dieser Seite wie in den Listen für
  Namen und Ordner. Das Wort wird neben der Bibliothek gemerkt und nicht mehr gemeldet.
- **Ein Wort ohne Vorschlag** bleibt grün. *Dem Wörterbuch unbekannt*, in der Auswahl über
  der Liste, zeigt diese Wörter; meistens sind es Namen.
- **Ein häufiger Tippfehler** gilt nicht mehr als Vorbild. Steht `Helsinky` in der Bibliothek
  an vielen Fotos und `Helsinki` in einem Ordnernamen, behält der Ordner seinen Namen.

Wörter unter sechs Buchstaben bekommen keinen Vorschlag, und Personen aus der
Gesichtserkennung werden nicht geprüft.

### Berichtigen

![Stichwörter berichtigen](../images/keywordcraft-correct-de.png)

1. Ein oder mehrere Stichwörter auswählen und ***Berichtigen…*** klicken. Ohne Auswahl zeigt
   die Liste alle, zu denen es einen Vorschlag gibt.
2. Ankreuzen, was sich ändern soll; ein Doppelklick auf *Wird zu* lässt dich etwas anderes
   eintippen.
3. *Weiter…* sagt zu jedem, was geschehen wird, und fragt nach.

| Was du eintippst | Was geschieht |
| --- | --- |
| einen neuen Namen | das Stichwort wird **umbenannt**; seine Fotos behalten es |
| den Namen eines Stichworts, das in der Liste daneben steht | beide werden **zusammengeführt**: Die Fotos bekommen jenes, das falsche entfällt |
| eine Stelle in der Liste, `Orte > Stockholm` | mit genau diesem zusammengeführt |
| mehrere Namen mit Kommas | die Fotos bekommen jeden davon, das alte entfällt |

Lightroom selbst lehnt es ab, ein Stichwort auf einen vorhandenen Namen umzubenennen.
Zusammenführen heißt dort: das richtige vergeben und das falsche löschen. Genau das geschieht
hier in einem Zug.

- **Smart-Sammlungen** haben den Text eines Stichworts in ihren Regeln. Kommt ein altes Wort
  darin vor, nennt die Rückfrage sie; die Regeln bitte in Lightroom anpassen.
- **In Ordnernamen** steht eventuell noch das alte Wort. Dann wird die Berichtigung für diese
  Bibliothek gemerkt, damit *Stichwörter ergänzen…* es nicht zurückbringt. Was du früher unter
  *Namen prüfen…* entschieden hast, zieht mit, wenn das alte Wort eines der Stichwörter darin ist.
- **Die Bilddateien** behalten das alte Wort, falls es je in sie gespeichert wurde. Danach in
  Lightroom *Metadaten > Metadaten in Datei speichern* wählen und sie vorher nicht aus den
  Dateien *lesen*.
- Abgelehnt wird, was in Lightroom besser aufgehoben ist: Stichwörter von Personen aus der
  Gesichtserkennung, und das Zusammenführen eines Stichworts mit Synonymen oder mit weiteren
  Stichwörtern darunter.

*Letzten Lauf zurücknehmen…* gibt dem alten Stichwort seine Fotos zurück. Ein Foto, dem das
neue seitdem in Lightroom abgenommen wurde, bleibt außen vor. Gibt es das alte Wort
inzwischen wieder, wird nichts geändert.

## Ordner umbenennen

Ist der Ordnername selbst falsch, lässt er sich hier berichtigen, **auf der
Platte und in der Bibliothek zugleich**. Am besten, bevor Stichwörter ergänzt
werden: Schon vergebene bleiben, wie sie sind.

![Die Liste der Ordner](../images/keywordcraft-folders-de.png)

1. Links einen Ordner auswählen und ***Ordner umbenennen…*** klicken. Ohne Auswahl
   zeigt die Liste nur Ordner, zu denen es einen Vorschlag gibt; *Auch die
   unauffälligen zeigen* bringt alle.
2. Neuen Namen eintippen oder Vorschlag ankreuzen, dann *Weiter…*.
3. Die Rückfrage nennt jeden alten und neuen Namen, die Zahl der Fotos und
   **andere Bibliotheken, die dieselben Ordner benutzen**. Diese finden ihre Fotos
   dort danach nicht mehr, bis ihnen in Lightroom der neue Ort gezeigt wird.

Zurück geht es wie immer mit *Letzten Lauf zurücknehmen…*. Abgelehnt wird, was
nicht gut gehen kann: ein Name, den es dort schon gibt (zusammengelegt wird nie),
Zeichen, die auf einem anderen System nicht erlaubt sind, der Stammordner, ein
Ordner, in dem die Bibliothek selbst liegt, und ein Laufwerk, das nicht
angeschlossen ist.

Bei einem Fehler bekommen die Ordner ihren alten Namen zurück. Fällt mittendrin
der Strom aus, meldet sich das Fenster beim nächsten Öffnen der Bibliothek;
*Letzten Lauf zurücknehmen…* bringt Platte und Bibliothek wieder in Einklang.

**Was Lightroom dabei ändert**, ist an zwei seiner eigenen Sicherungen abgelesen,
zwischen denen sechs Ordner mit 766 Fotos umbenannt worden waren: nur der Pfad des
Ordners, `AgLibraryFolder.pathFromRoot`. Genau das schreibt auch dieses Werkzeug.

## Verlauf: ansehen und zurücknehmen

***Verlauf…*** zeigt alle bisherigen Läufe auf der gewählten Bibliothek, den neuesten
oben: wann, was, und ob er noch gilt. Ein Klick auf einen Lauf zeigt darunter die
Einzelheiten, also die Ordner mit altem und neuem Namen oder die Stichwörter mit der
Zahl der Fotos.

![Der Verlauf](../images/keywordcraft-history-de.png)

Einen oder mehrere ankreuzen und *Angekreuzte zurücknehmen…* klicken. Sie werden
nacheinander rückgängig gemacht, der neueste zuerst, jeder mit eigener Sicherung und
Prüfung. Geht es bei einem nicht weiter, hält es dort an und sagt, warum; was bis dahin
zurückgenommen wurde, bleibt zurückgenommen.

- Die Läufe müssen nicht aufeinander folgen. Baut ein späterer auf einem früheren auf,
  etwa ein zweimal umbenannter Ordner, gehören beide angekreuzt.
- Rückgängig wird nur, was der Lauf getan hat. Die Bibliothek wird **nicht** auf einen
  alten Stand zurückgesetzt; was seitdem in Lightroom geschah, bleibt.
- Ansehen geht auch, während Lightroom die Bibliothek offen hat, zurücknehmen nicht.

## Auf der Kommandozeile

```bash
lrkey check   KATALOG                       # darf er beschrieben werden? ändert nichts
lrkey folders KATALOG                       # seine Ordner, so wie --folder sie erwartet
lrkey names   KATALOG --folder 2026-11      # welche Texte einen zweiten Blick verdienen
lrkey plan    KATALOG --folder 2026-11      # welche Stichwörter wo fehlen
lrkey apply   KATALOG --folder 2026-11      # ergänzen, nach Rückfrage
lrkey keywords KATALOG                      # seine Stichwörter, und welche falsch aussehen
lrkey correct KATALOG --keyword Hafn --to Hafen           # umbenennen oder zusammenführen, nach Rückfrage
lrkey rename  KATALOG --folder 2026-11/Hafn --to Hafen    # Ordner umbenennen, nach Rückfrage
lrkey runs                                  # alle früheren Läufe
lrkey runs --details                        # dazu, was jeder getan hat
lrkey undo    JOURNAL [JOURNAL …]           # zurücknehmen, den neuesten zuerst
```

| Option von `names`, `plan` und `apply` | Bedeutung |
| --- | --- |
| `--folder ORDNER` | dieser Ordner und alles darunter; mehrfach möglich |
| `--all` | alle Ordner der Bibliothek |
| `--library-name TEXT` | das Stichwort der Bibliothek; sonst das gemerkte, sonst ihr Dateiname |
| `--rename ALT=NEU` | für diesen Text `NEU` schreiben; Kommas ergeben mehrere Stichwörter, nichts ergibt keines; mehrfach möglich, wird nicht gemerkt |
| `--ignore-names` | die für diese Bibliothek gemerkten Berichtigungen nicht anwenden |
| `--leave-out ART` | kein Stichwort dieser Art: `text`, `date`, `year`, `month`, `library` |
| `--without STICHWORT` | dieses eine Stichwort nicht |
| `--keep-together` | `A - B` bleibt ein Stichwort |
| `--innermost-only` | übergeordnete Ordner nicht lesen |
| `--storage-folder NAME` | diesen Ordnernamen wie `RAW` behandeln: kein Stichwort |
| `--date-format FORM` | `iso` (2026-11-20, der Standard), `dots` (2026.11.20), `german` (20.11.2026) |
| `--month-language SPRACHE` | `de` oder `en`; sonst die Sprache der Ausgabe |

`keywords` zeigt die auffälligen; `--all` zeigt auch die übrigen, `--csv DATEI` schreibt
alle in eine Datei.

`rename` nimmt `--folder` und `--to` auch mehrfach, immer paarweise, ebenso `correct` mit
`--keyword` und `--to`. `apply`, `correct` und `rename` kennen außerdem `--yes` (nicht nachfragen) und `--runs-dir` (wohin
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

**Das Berichtigen** ist an einer Testbibliothek abgelesen, verglichen vor und nach jedem
Schritt in Lightroom. Umbenennen ändert den Namen in der Zeile des Stichworts, sonst nichts.
Zusammenführen schreibt die Zuordnungen an das richtige Stichwort, entfernt die des falschen
samt seiner Zeile und zählt die beiden Tabellen neu.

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

### Dasselbe für das Umbenennen

| Schritt | Was zu tun ist | Was zu sehen sein sollte |
| --- | --- | --- |
| 1 | In LR-KeywordCraft die Testbibliothek wählen und `2026-11-21 Weihnachtsmarkt` anklicken, dann *Ordner umbenennen…* | der Ordner steht oben in der Liste |
| 2 | `2026-11-21 Märchenmarkt` eintippen, *Weiter…*, *Umbenennen* | grüne Ampel; der Ordner heißt auch im Finder so |
| 3 | In Lightroom öffnen | der neue Name im Ordnerbereich, kein Fragezeichen, und die Fotos lassen sich in *Entwickeln* öffnen |
| 4 | Lightroom schließen, *Letzten Lauf zurücknehmen…* | grüne Ampel, der alte Name im Finder |
| 5 | In Lightroom öffnen | der alte Name, wieder ohne Fragezeichen |

### Dasselbe für das Berichtigen

| Schritt | Was zu tun ist | Was zu sehen sein sollte |
| --- | --- | --- |
| 1 | Lightroom schließen. Die Testbibliothek wählen, Seite *Vorhandene Stichwörter*. Ein Stichwort mit vielen Fotos auswählen, *Berichtigen…*, neuen Namen eintippen | grüne Ampel |
| 2 | Ein anderes auswählen, *Berichtigen…*, den Namen eines vorhandenen **dritten** eintippen | die Rückfrage sagt, dass die Fotos dieses bekommen; grüne Ampel |
| 3 | In Lightroom öffnen | der neue Name; das zusammengeführte Stichwort ist weg, das dritte hat seine Fotos; keine Meldung |
| 4 | Lightroom schließen, *Verlauf…*, beide Läufe ankreuzen und zurücknehmen | grüne Ampel |
| 5 | In Lightroom öffnen | alle Stichwörter wie vorher, mit richtigen Zahlen |

## Grenzen

- Nachgewiesen an Bibliotheken mit Stand 1504001. Ein neuerer wird gemeldet,
  nicht abgelehnt.
- Eine Bibliothek ganz ohne Stichwörter wird abgelehnt: In Lightroom einem Foto
  irgendeines geben, schließen, erneut prüfen.
- Der Stammordner lässt sich nur in Lightroom umbenennen. Der Index von
  LR-MetaSearch kennt neue Ordnernamen erst nach dem Auffrischen.
- Neue Stichwörter werden nie unter ein Oberstichwort gehängt. Eines ganz zu löschen bleibt
  Lightroom überlassen.
- Eine Smart-Sammlung oder Suche nach Stichwörtern sieht die neuen erst, wenn
  Lightroom die Bibliothek wieder geöffnet hat.
- Der Index von LR-MetaSearch kennt sie, sobald die Bibliothek dort aufgefrischt
  wurde.

## Siehe auch

- [13-offene-punkte.md](13-offene-punkte.md) — O-50, und was entschieden wurde
- [06-sicherheit.md](06-sicherheit.md) — warum die Suite Kataloge so behandelt, wie sie es tut
- [15-bibliotheksindex.md](15-bibliotheksindex.md) — über alle Bibliotheken nach diesen Stichwörtern suchen
