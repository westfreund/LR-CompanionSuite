# LR-MetaSearch — der Index über alle Bibliotheken

**Revision r56.0.0 · Build-Datum 2027-01-02**

Wer über die Jahre mit mehreren Lightroom-Katalogen arbeitet, hat irgendwann
eine Frage, die keiner davon beantworten kann: *In welcher Bibliothek liegt
dieses Foto eigentlich?* Der Index beantwortet sie — auch dann, wenn das
Laufwerk gerade im Schrank liegt. Er sagt dann, **welches** Laufwerk
anzuschließen ist.

> **Der Index liest nur.** Kein Katalog wird zum Schreiben geöffnet, keine
> Bilddatei angefasst. Das Einzige, was geschrieben wird, ist die Indexdatei
> selbst — und beim Export eine *Kopie*, die das Werkzeug zuvor selbst angelegt
> hat. Ein Test prüft nach jedem Durchlauf, dass der Katalog Byte für Byte
> derselbe ist.

## In drei Befehlen

```bash
lrms --lang de scan                  # alle erreichbaren Bibliotheken einlesen
lrms --lang de status                # was der Index enthält
lrms --lang de find --keyword Hochzeit --min-rating 4
```

## `lrms scan` — einlesen

```bash
lrms scan                            # sucht in ~/Pictures und unter /Volumes
lrms scan "/Volumes/Fotos" ~/Bilder  # oder an genannten Stellen
lrms scan --index ~/mein-index.db    # eine andere Indexdatei
```

Erfasst wird je Foto: **Katalogname, Ordner, Dateiname, die im Katalog
vergebenen Stichwörter** und die **EXIF-Daten** — Kamera, Objektiv, ISO,
Brennweite, Blende, Belichtungszeit, Bildmaße, Bewertung, Farbmarkierung und,
falls vorhanden, die geografische Position.

Nichts davon erfordert, die Bilddateien zu öffnen: Lightroom hat diese Angaben
beim Import geerntet und hält sie im Katalog. Blende und Belichtungszeit stehen
dort im APEX-Maß und werden beim Einlesen in Blendenzahl und Sekunden
umgerechnet.

Ein Katalog, den Lightroom gerade geöffnet hat, wird **gemeldet und
übersprungen** statt hinter dessen Rücken gelesen. Mit `--include-locked` auch
gelesen; die Angaben können dann veraltet sein.

### Den Index aktuell halten

![Der Reiter „Bibliotheken“](../images/metasearch-de-libraries.png)

Der Index vermerkt, wo jede Bibliothek lag, als er sie gelesen hat — ihn auf
den neuesten Stand zu bringen verlangt also keine erneute Ordnerwahl:

```bash
lrms refresh                     # jede bekannte Bibliothek erneut lesen
lrms refresh --stale-only        # nur die hinter dem aktuellen Lesestand
lrms rebuild                     # leeren und jede bekannte Bibliothek neu lesen
lrms rebuild --discard --yes     # vollständig leeren, samt Kuratierung
```

Im Fenster stehen dieselben vier im Reiter „Bibliotheken“: **Alles
auffrischen**, **Nur Veraltete nachholen**, **Neu aufbauen…** und **Alles
verwerfen…**. Die letzten beiden fragen vorher nach, und `--discard`
verweigert ohne `--yes`.

| | Was es tut | Was es kostet |
| --- | --- | --- |
| Alles auffrischen | Liest jede bekannte Bibliothek erneut | nichts |
| Nur Veraltete nachholen | Nur die, die vor dem aktuellen Lesestand eingelesen wurden | nichts |
| Neu aufbauen | Leert den Index, liest jede bekannte Bibliothek neu | Eine Bibliothek ohne angeschlossenes Laufwerk fällt heraus, bis sie erneut eingelesen wird |
| Alles verwerfen | Leert ihn vollständig | Auch Markierungen, Gruppen und gespeicherte Suchen — nicht umkehrbar |

**Ein Laufwerk im Schrank ist kein Fehler.** Eine nicht erreichbare Bibliothek
wird benannt und unverändert gelassen; sie zu entfernen würde genau das
zerstören, wofür der Index da ist.

**Markierungen und Gruppen bleiben erhalten.** Sie werden vor dem erneuten
Einlesen gegen die Lightroom-eigenen Foto-UUIDs notiert und danach wieder
angeheftet. Was sich nicht zuordnen lässt — weil jenes Laufwerk gerade nicht
angeschlossen war — wartet, statt verworfen zu werden.

### Mehrere Laufwerke, ein Index

Der Index spannt bewusst über Laufwerke. Die Frage, für die er da ist — *wo
liegt dieses Foto?* — wird gestellt, während die Platte im Schrank liegt. Eine
Bibliothek, deren Laufwerk fehlt, wird deshalb **behalten und markiert**, nie
verworfen, und es gibt einen Index statt einen je Laufwerk. Ein Index je
Laufwerk könnte immer nur durchsuchen, was gerade angeschlossen ist — dafür
genügt Lightroom.

Das Laufwerk ist darin trotzdem der Schlüssel. Jede Bibliothek hängt an der
Kennung des Laufwerks — `VolumeUUID` unter macOS, Volume-Seriennummer unter
Windows, Dateisystem-UUID unter Linux —, nicht an seinem Namen: Zwei Platten
namens „Backup“ sind eine Frage der Zeit. Und der Pfad jedes Katalogs wird
**unterhalb des Einhängepunkts** gespeichert, damit er ein Wiederanstecken
übersteht.

```bash
lrms drives          # was angeschlossen ist, was sich bewegt hat, was neu ist
lrms drives --mend   # den Index dorthin zeigen lassen, wo die Laufwerke sind
```

```
  + Extreme Pro              /Volumes/Extreme Pro
  ~ Archiv 2024              /Volumes/Archiv 2024 1   vorher: Archiv 2024 /Volumes/Archiv 2024
  ? Neue Platte              /Volumes/Neu             noch nicht eingelesen
  - Reise 2019               nicht angeschlossen, zuletzt gesehen 2026-08-30
```

- **Angeschlossen und bekannt** (`+`) — nichts zu tun.
- **Verschoben oder umbenannt** (`~`) — macOS hängt eine zweite Platte
  gleichen Namens als `/Volumes/Name 1` ein, und bis r39.0.0 sah dann jede
  Bibliothek darauf aus, als wäre sie verschwunden. Sie werden aus der Kennung
  des Laufwerks und dem gespeicherten Pfad unterhalb des Einhängepunkts
  wiedergefunden, **ohne einen einzigen Katalog zu lesen** — und nur dort, wo
  die Datei wirklich liegt. Wo die *Fotos* liegen, ist eine andere Frage mit
  einer anderen Antwort: Das ist die Angabe des Katalogs, belegbasiert
  korrigiert beim Export, nie per Rechnung.
- **Noch nie eingelesen** (`?`) — wird angeboten, nie von selbst getan.
- **Nicht angeschlossen** (`-`) — kein Fehler. Dafür ist der Index da.

Im Fenster steht dasselbe im Reiter „Bibliotheken“: Beim Öffnen wird geprüft,
Verschobenes von selbst repariert und der Rest in einer Zeile neben der
Laufwerksliste gesagt. **Laufwerke prüfen** tut es erneut und bietet an, ein
dem Index unbekanntes Laufwerk einzulesen. Einlesen ist eine Entscheidung,
Reparieren nicht — deshalb fragt nur eines von beiden.

### Ordner, die beim Einlesen übergangen werden

Lightrooms eigene Arbeitsverzeichnisse immer — ein Vorschaubündel enthält
keine Kataloge und kostet Minuten.

Und **Ordner, in die dieses Werkzeug einen Export geschrieben hat**. Jeder
Export hinterlässt im Zielordner eine Datei `.lr-companion-export`, und ein
Einlesevorgang, der darauf trifft, kehrt um. Ohne sie kommen die verkleinerten
Kopien als eigenständige Bibliotheken in den Index, neben die Bibliotheken, aus
denen sie entstanden: Jedes Foto wird dann doppelt gefunden — aus 83 wurden
164 — und der nächste Export versucht, seine eigene Ausgabe erneut in den
Ordner hinein zu verkleinern. Die Markierung wird vor der ersten Kopie
geschrieben, sodass auch ein abgebrochener Export einen übergangenen Ordner
hinterlässt. Wird die Datei gelöscht, ist der Ordner wieder ein ganz normaler;
das Werkzeug erklärt keinen Ordner auf Dauer für tabu.

Darüber hinaus **eigene Ausnahmen**, im Profil neben den Bibliotheksordnern:
ein per Namen gewählter Ordner oder ein Muster wie `_TEST` oder `*-Auswahl`.

```bash
lrms scan /Volumes/Fotos --exclude /Volumes/Fotos/_TEST --exclude "*-Auswahl"
```

### Eine Bibliothek wieder herausnehmen

Ein Index, der eine Bibliothek aufnehmen, aber nicht wieder hergeben kann,
macht aus jedem Versehen einen Dauerzustand:

```bash
lrms status                     # die Namen, wie der Index sie führt
lrms forget "Zoa-Auswahl"       # eine, per Name
lrms forget --exports           # alle Exportkopien, die der Index geschluckt hat
```

Im Fenster sind es zwei Schaltflächen unter der Bibliotheksliste. **Es wird
keine Datei angefasst** — nur der Index vergisst; erneutes Einlesen holt die
Bibliothek samt Markierungen und Gruppen zurück.

### Wo die Indexdatei liegt

Standardmäßig neben den Profilen im Konfigurationsverzeichnis. Seit r46.0.0
lässt er sich dauerhaft woanders führen, und alle Werkzeuge der Suite folgen:

- **Im Fenster:** *Ort ändern …* neben der Indexdatei im Reiter Bibliotheken.
  *Standardort* erscheint, sobald der Index woanders liegt, und führt zurück.
- **Auf der Kommandozeile:**

```bash
lrms location                        # wo er liegt und was er enthält
lrms location --copy-to ~/Gesichert  # dorthin kopieren und ab jetzt benutzen
lrms location --use DATEI            # einen vorhandenen Index benutzen
lrms location --standard             # zurück an den Standardort
```

**Der Index wird kopiert, nie verschoben.** Die Kopie wird geprüft, bevor
umgeschaltet wird, und die alte Datei bleibt liegen. Enthält der Ordner schon
einen Index, zeigt das Fenster den Inhalt beider und fragt, welcher gelten
soll; ein ersetzter bleibt unter einem Namen mit Datum erhalten.

**Auf einem externen Laufwerk ist der Index nur da, solange es angeschlossen
ist** — damit verliert er seinen Hauptzweck, zu antworten, während die Platten
im Schrank liegen. Fehlt er, sagt die Suite das und legt keinen leeren an seiner
Stelle an: Markierungen, Gruppen und gespeicherte Suchen gibt es nur dort.

`--index PFAD` nennt weiterhin eine andere Datei für einen einzelnen Befehl.
Bereits offene Fenster behalten den Index, mit dem sie gestartet sind.

### Kopien und Sicherungen werden nicht doppelt gezählt

Das war die schwierigste Anforderung. Ein Katalog, den Lightroom beim
Versionswechsel als `…-v13-3.lrcat` neu angelegt hat, und die Fassung in einem
`_Archiv`-Ordner daneben, sind **dieselbe Bibliothek** — sie zweimal zu zählen
verdoppelt jede Antwort.

Erkannt werden sie an den **UUIDs ihrer Fotos**: Lightroom vergibt je Foto eine,
und eine Kopie trägt dieselben. Verglichen wird dabei nicht auf Gleichheit,
sondern auf **Überlappung** — eine Kopie und ihr Original laufen auseinander.
In der Sammlung, an der das entwickelt wurde, unterschieden sich zwei Fassungen
derselben Bibliothek um zwei Fotos von 3.296; ein Vergleich auf Gleichheit
hätte sie für unverwandt gehalten.

Die Stichprobe wird in **Aufnahmereihenfolge** gezogen, nicht nach UUID: Fotos,
die nach der Kopie hinzukamen, verteilen sich sonst zufällig über die
Stichprobe, und ob eine gewachsene Kopie noch erkannt wird, wäre Glückssache.

**Von einer Gruppe zählt eine, die übrigen werden vermerkt — nicht gelöscht.**
Welche die gültige ist, entscheiden Sie. Die Vermuteten stehen unter
`index status --all` mit einem `=` davor.

## `lrms status` — was drin ist

```
  47 Kataloge, 183.407 Fotos, 1.054 Stichwörter, 1 Laufwerke, 6 erkannte Kopien, 339 mit KI-basierten Masken

Laufwerke:
  * G-DRIVE PROJECT          eindeutig    722276AB-A223-4A2C-B68C-8A5E1D7CACEA
  * gerade angeschlossen
```

**Eindeutig** heißt: Das Betriebssystem hat eine Kennung des Datenträgers
geliefert — unter macOS die `VolumeUUID`, unter Windows die Seriennummer des
Datenträgers, unter Linux die UUID des Dateisystems. Sie überlebt das
Umbenennen des Laufwerks. Steht dort **geraten**, war keine zu bekommen, und
der Index behilft sich mit einem Fingerabdruck aus Name, Dateisystem und Größe.
Das ist schwächer, und deshalb steht es da.

Der Index ist eine **Momentaufnahme**. Zu jedem Katalog steht, wann er zuletzt
gelesen wurde.

## `lrms find` — suchen

```bash
lrms find --keyword Hochzeit --keyword Berlin     # beide müssen zutreffen
lrms find --any-keyword Anna --any-keyword Ben    # eines genügt
lrms find --camera "EOS R5" --since 2024-01-01 --min-rating 3
lrms find --text IMG_0042                         # Dateiname oder Ordner
lrms find --with-gps --ext cr3 --limit 200
lrms find --keyword Hochzeit --paths              # nur Pfade, zeilenweise
```

| Kriterium | Wirkung |
| --- | --- |
| `--keyword` | mehrfach angebbar; **alle** müssen zutreffen |
| `--any-keyword` | mehrfach angebbar; **eines** genügt |
| `--text` | Dateiname oder Ordner enthält dies |
| `--camera`, `--lens` | Kamera- oder Objektivbezeichnung enthält dies |
| `--catalog` | nur Bibliotheken, deren Name dies enthält |
| `--ext` | Dateiendung, etwa `cr3` |
| `--since`, `--until` | Aufnahmedatum, `JJJJ-MM-TT`, einschließlich |
| `--min-rating` | mindestens so viele Sterne |
| `--with-gps` | nur Fotos mit Position |
| `--include-copies` | virtuelle Kopien mitzählen |
| `--min-iso`, `--max-iso` | ISO mindestens / höchstens |
| `--min-focal`, `--max-focal` | Brennweite in mm, mindestens / höchstens |
| `--only-copies` | virtuelle Kopien *statt* der Originale |
| `--include-superseded` | auch Bibliotheken durchsuchen, die der Scan für Kopien einer anderen hält |
| `--has-ai-masks` | nur Fotos mit KI-basierter Maske (Himmel/Motiv auswählen, Denoise) |
| `--has-masks` | nur Fotos mit irgendeiner lokalen Korrekturmaske |
| `--group NAME` | jedes Foto in dieser gespeicherten Gruppe, zusätzlich zum Obigen |
| `--id` | eine explizite Index-Zeilen-ID, mehrfach angebbar; kombiniert sich mit allem Obigen |

Ein `!` vor einem Treffer heißt: Das Laufwerk ist gerade nicht angeschlossen.
Der Eintrag stimmt trotzdem — er sagt Ihnen, wo zu suchen ist.

`--group`/`--id` erreichen auch `export`, sodass eine gespeicherte Gruppe in
einem Schritt zu einer neuen Bibliothek wird:
`lrms export --group "Island 2024" --to ~/Desktop/Island` — kein Ausdrucken
der IDs mit `group-show` und erneutes Eintippen nötig.

`lrms keywords` listet alle Stichwörter mit Anzahl, `--cameras` alle
Kameras.

## `lrms values` — auswählen statt tippen

Jedes Kriterium oben lässt sich aus dem füllen, was die Bibliotheken
tatsächlich enthalten, statt es zu tippen und zu hoffen. `lrms values FELD`
gibt die Werte aus, mit der Zahl der Fotos je Wert:

```bash
lrms values camera                       # jede Kamera, häufigste zuerst
lrms values folder_part --like 2024      # Ordnernamen, die „2024“ enthalten
lrms values year --is camera=X100VI      # die Jahre, in denen *diese* Kamera lief
```

Die Felder sind: `keyword`, `keyword_path`, `mark`, `camera`, `lens`,
`catalog`, `volume`, `extension`, `format`, `folder`, `folder_part`,
`name_part`, `year`, `month`, `rating`, `color`, `pick`, `edited`, `iso`,
`focal_length`, `aperture`. `lrms values` ohne Feld nennt sie alle.

Zwei davon werden errechnet statt nachgeschlagen:

- **`folder_part`** ist ein Name zwischen zwei Trennzeichen, in beliebiger
  Tiefe. Ein Foto in `/Volumes/LR/2024/Hochzeiten/RAW/` zählt für `2024`, für
  `Hochzeiten` und für `RAW` — wer `RAW` sucht, findet alles unterhalb eines
  so benannten Ordners, und eben nicht `RAW-Archiv`, das ein anderer Name ist.
- **`name_part`** ist eine Folge von Buchstaben im Dateinamen, mindestens zwei.
  `DSC_4711` bietet `DSC` an; die Ziffern machen jeden Namen einzigartig und
  sind genau das, was niemand aus einer Liste auswählen will.

`iso`, `focal_length` und `aperture` kommen als Stufen statt als Einzelwerte —
ISO in Verdopplungsschritten, Brennweite nach Sehweise, Blende in ganzen Stufen.

Drei davon sind das, was **Lightroom über das Foto entschieden** hat:

- **`pick`** ist das Flag: `picked` (markiert), `unflagged` (unmarkiert) oder
  `rejected` (abgelehnt). In einer großen Bibliothek ist das meist der
  schnellste Weg, eine Suche zu verkleinern — in der Sammlung, an der dies
  gebaut wurde, sind zwei von drei Fotos abgelehnt.
- **`edited`** ist `edited` oder `untouched`: ob das Foto je entwickelt wurde.
- **`keyword_path`** ist die Stichworthierarchie, geschrieben als
  `Natur|Tiere|Vogel`. Die Wahl eines Astes findet alles darunter, also findet
  `--is keyword_path=Natur` auch den Vogel. Die Zahl neben einem Ast zählt
  *Fotos*: Ein Foto unter zwei Stichwörtern desselben Astes ist ein Foto.

```bash
lrms find --is pick=picked --is edited=edited        # die Behalter, entwickelt
lrms find --is keyword_path=Natur --is rating=5
```

> **Diese drei brauchen ein erneutes Einlesen der Bibliotheken.** In einem vor
> r29.0.0 gebauten Index stehen sie nicht, und eine seither nicht gelesene
> Bibliothek kennt keines davon. `lrms status`, das Fenster und das Terminal
> sagen jeweils, wie viele Bibliotheken das betrifft. Mit angeschlossenen
> Laufwerken `lrms scan` ausführen.



**Nach Gewähltem suchen** geht mit `--is FELD=WERT`, wiederholbar:

```bash
lrms find --is camera=X100VI --is year=2026        # diese Kamera, jenes Jahr
lrms find --is year=2025 --is year=2026            # eines der beiden Jahre
lrms find --is folder_part=Hochzeiten --is rating=5
```

Dasselbe Feld zweimal heißt **oder**, zwei verschiedene Felder heißen **und**.
Ein gewählter Wert wird exakt verglichen, wo `--camera` einen Ausschnitt
vergleicht: Der Wert stammt aus dem Index, da bleibt nichts zu raten.

**Gezählt unter dem, was schon gesetzt ist.** `lrms values year --is
camera=X100VI` antwortet nur für diese Kamera. Ein Feld zählt nie gegen sich
selbst — wer Kameras abfragt, während eine Kamera gewählt ist, bekommt weiter
alle zu sehen, sonst ließe sich die gewählte nicht mit dem vergleichen, wogegen
sie gewählt wurde.

## Masken und Bearbeitungen — was mit einem Foto gemacht wurde

Zwei Listen neben Flag / Bearbeitung im Such-Reiter und zwei Felder auf der
Kommandozeile: **welche Masken** ein Foto trägt und **welche anderen
Bearbeitungen**.

| Masken | | Bearbeitungen | |
| --- | --- | --- | --- |
| KI: Motiv | Motiv auswählen | Retuschiert | inhaltsbasiert entfernen, reparieren, kopieren |
| KI: Himmel | Himmel auswählen, und Landschaft → Himmel | Beschnitten | kleiner als die Datei, um mehr als ein Pixel |
| KI: Hintergrund | Hintergrund auswählen | Schwarzweiß | Lightrooms eigener Schalter |
| KI: Person | Personen auswählen, samt ihrer Teile | Punktfarbe | |
| KI: Objekt | Objekt auswählen | HDR | im HDR-Modus bearbeitet |
| KI: Landschaft | Landschaft → Vegetation und Ähnliches | | |
| Pinsel · Linearer Verlauf · Radialer Verlauf | | | |
| Andere Maske | Bereich, Tiefe und alles Übrige | | |
| **Keine Maske** | eingelesen, keine gefunden | | |

Ein Foto kann mehreres zugleich tragen und zählt dann unter jedem einmal.
Innerhalb einer Liste sind Häkchen Alternativen — *Himmel* und *Motiv* findet
ein Foto mit dem einen oder dem anderen —, zwischen den Listen muss alles
zutreffen, wie überall.

**Keine Maske** steht bewusst da. Es beantwortet die Frage „bei welchen davon
ist nach dem Zusammenführen nichts zu tun?“ (siehe O-40): Nur die **KI**-Arten
halten Daten neben dem Katalog, in `.lrcat-data`, und wo sie zurückbleiben,
muss Lightroom sie neu berechnen (siehe *KI-Masken in Lightroom zurückholen*). Eine Pinsel-, Verlaufs- oder
Radialmaske steckt in den Entwicklungseinstellungen und reist immer mit.

```bash
lrms values mask                              # was es gibt, und wie oft
lrms find --is mask=ai_sky --is mask=ai_subject
lrms find --is mask=none --is color=Lila      # lila, nichts neu zu berechnen
lrms find --is edit=retouch
```

**Wie es gelesen wird, und wie es geprüft wurde.** In `.lrcat-data` wird
nichts geöffnet. Lightroom hält die Masken eines Fotos im Klartext in den
Entwicklungseinstellungen — jede mit einem `What` (`Mask/Image`, `Mask/Paint`,
…), einem `MaskSubType` und bei den Kategorien einer `MaskSubCategoryID`. Was
diese Zahlen bedeuten, wurde an Andreas' eigenen neun Bibliotheken ermittelt,
mit den Namen als Beleg, die Lightroom einer selbst angelegten Maske gibt: Jeder
`MaskSubType 2` hieß *Himmel*, jeder `1` *Motiv*, jeder `0` ohne Kategorie
*Objekt* und so weiter. Entscheidend sind nicht die Namen — eine Maske lässt
sich umbenennen —, sondern die Zahlen. Eine Art, die noch niemand benutzt hat,
landet unter *KI: sonstige*, statt erraten zu werden. Die übrigen
Bearbeitungen kommen aus Lightroms eigenen Spalten; `hasRetouch` erwies sich
als Folge von Kennzeichen statt als Ja/Nein, und für einen Beschnitt gibt es
gar kein Kennzeichen — er wird aus den Abmessungen gelesen.

**Ein vor r41.0.0 eingelesener Index weiß davon noch nichts.** Seine Fotos
fehlen in beiden Listen, statt als „ohne Maske“ gezählt zu werden, und das
Fenster sagt es beim Öffnen einer Liste. **Nur Veraltete nachholen** im Reiter
„Bibliotheken“ liest sie neu ein; bei neun Bibliotheken und 40.000 Fotos
dauerte das vier Sekunden.

## Kuratieren: Markierungen, gespeicherte Filter, freie Gruppen

Eine Suche beantwortet eine Frage; Kuratieren merkt sich die Antwort. Alle drei
folgenden Mittel leben allein in der Indexdatei — nichts wird in einen Katalog
geschrieben, und keines davon braucht ein laufendes Lightroom.

```bash
lrms mark --label pick --keyword Hochzeit --min-rating 4   # Label vergeben
lrms mark --label pick --id 1042 --id 1077                 # oder per Zeilen-ID
lrms unmark --label pick --id 1042                         # wieder entfernen
lrms marks                                                  # alle Labels mit Anzahl
```

Ein Label ist einfach ein selbst gewähltes Wort — `pick`, `reject`,
`fuer-druck`, was die Arbeit gerade braucht. Ein Foto kann mehrere tragen.
`--mark LABEL` bei `find` oder `export` sucht danach wie nach jedem anderen
Kriterium.

```bash
lrms set-save "beste-2024" --keyword Hochzeit --min-rating 4  # Suche merken
lrms find --set beste-2024                                     # erneut ausführen
lrms set-list                                                   # alle gespeicherten Sets
lrms set-delete beste-2024
```

Ein gespeichertes Set sind die Kriterien, nicht die Treffer — nach `lrms scan`
erneut ausgeführt, sieht es, was sich geändert hat. `--overwrite` ersetzt ein
bereits bestehendes Set; ohne dieses Flag wird das Speichern unter einem
bereits benutzten Namen verweigert statt es stillschweigend zu überschreiben.

```bash
lrms group-add "Island 2024" --keyword Island --camera "EOS R5"
lrms group-add "Island 2024" --id 2201                       # weitere per ID
lrms group-remove "Island 2024" --id 2201
lrms group-list                                               # alle Gruppen
lrms group-show "Island 2024"                                 # ihre Fotos
lrms group-delete "Island 2024"                                # die Gruppe, nicht die Fotos
```

Eine Gruppe ist eine frei zusammengestellte Liste von Fotos unter einem Namen
— unabhängig von Lightrooms eigenen Stapeln und Sammlungen, und kann jeden
Katalog umfassen, den der Index kennt. `group-add`/`group-remove` akzeptieren
dieselben `--id`- und Filter-Flags wie `mark`, sodass eine Gruppe aus einer
Suche, aus expliziten IDs oder aus beidem zugleich entstehen kann.

`lrms export` akzeptiert `--mark`, `--set`, `--group` und `--id` genau wie
`find`, sodass sich eine markierte Auswahl, eine gespeicherte Suche oder eine
benannte Gruppe genauso in einen Lightroom-Katalog verwandeln lässt wie jedes
andere Suchergebnis —
`lrms export --group "Island 2024" --to ~/Desktop/Island` ist der ganze
Befehl, kein Ausdrucken der Gruppen-IDs mit `group-show` nötig.

Sowohl das Fenster als auch die Terminaloberfläche (`lrms tui`, siehe unten)
zeigen Markierungen, Sets und Gruppen inzwischen ebenfalls. Ob ein Foto eine
KI-basierte Bearbeitung trägt (Himmel oder Motiv auswählen, Denoise), lässt
sich mit `--has-ai-masks` durchsuchen (siehe `find` oben); was die Maske
selbst enthält, bleibt ungeöffnet — siehe O-36 in
[13-offene-punkte.md](13-offene-punkte.md).

## `lrms duplicates` — dieselbe Datei mehrfach

```bash
lrms duplicates                       # Übersicht und die ersten Gruppen
lrms duplicates --across-catalogs     # nur, was über Bibliotheken geht
lrms duplicates --near                # Serien und Belichtungsreihen
```

Zwei Fragen, die sich ähneln und nicht dasselbe sind:

**Gleichheit** ist aus den Katalogen allein zu beantworten: Aufnahmezeit,
Kamera, Dateiname und Bildmaße ergeben zusammen einen belastbaren Schlüssel.
Jedes einzelne Merkmal wiederholt sich in einer Bibliothek, alle vier zusammen
nicht — es sei denn, es ist wirklich dasselbe Foto. Das funktioniert bei
abgestecktem Laufwerk.

**Nähe** — eine Serie, eine Belichtungsreihe, RAW neben JPEG — ist ebenfalls aus
dem Katalog zu beantworten, weil sich solche Aufnahmen in Merkmalen
unterscheiden, die er festhält.

**Was hier nicht ist: visuelle Ähnlichkeit.** Zwei verschiedene Aufnahmen daran
zu unterscheiden, *was* sie zeigen, braucht die Bildpunkte, und die eines
RAW-Formats zu lesen braucht einen Decoder, den dieses Werkzeug nicht
mitbringt. Lieber die Grenze nennen, als eine schwache Fassung unter einem
Namen anbieten, der mehr verspricht.

Virtuelle Kopien werden **nicht** als Dubletten gezählt — sie teilen sich ihre
Datei mit dem Original, und sonst wäre jede Bearbeitung eine Dublette.

Der Befehl **ändert nichts**. Er ist ein Bericht.

## `lrms export` — aus der Suche ein Katalog

```bash
lrms export --keyword "Best of" --min-rating 4 --to ~/Desktop/Auswahl
```

Der naheliegende Weg wäre, einen Katalog zu schreiben. Das hieße,
Entwicklungseinstellungen, Sammlungen, Stapel und Vorschauen nachzubauen — und
etwas davon falsch zu machen ergäbe einen Katalog, der sich öffnen lässt und
unbemerkt falsch ist. Das ist das schlechteste erreichbare Ergebnis.

Deshalb geht es andersherum: Jede beteiligte Bibliothek wird **kopiert**, und
aus der Kopie wird entfernt, was nicht gewählt war. Was übrig bleibt, hat
Lightroom selbst geschrieben und ist damit richtig — Entwicklungseinstellungen,
Stichwörter, Sammlungen, Bewertungen, alles.

```
  Auswahl-Bibliotheken/shootings-Auswahl.lrcat      20 von 6.043  (10,5 MB)

Jeden in Lightroom öffnen und über Datei > Aus anderem Katalog importieren
in den gewünschten Katalog zusammenführen.
```

### Wohin der Export geht

Jede von der Suche berührte Bibliothek wird zu einer eigenen verkleinerten
Kopie, in einem eigenen Unterordner des Ziels: Im Zielordner liegt dann, was
man öffnet, und die Kopien, aus denen es entstand, eine Ebene tiefer.

```
_TEST/
  .lr-companion-export              sagt „dies ist ein Export“: Einlesen geht vorbei
  Lila.lrcat  Lila.lrcat-data       der zusammengeführte Katalog, falls angekreuzt
  Lila-masks-left-behind.csv        nur, wenn KI-Maskendaten zurückblieben
  Auswahl-Bibliotheken/
    Fujifilm X100VI-Auswahl.lrcat   je Bibliothek eine verkleinerte Kopie
    shootings-Auswahl.lrcat  …
```

Der Zielordner muss nicht leer sein — es zählt allein, ob ein **Name, den
dieser Export schreiben würde**, schon belegt ist:

- Nichts dieses Namens da → es läuft einfach.
- Ein Katalog dieses Namens da → das Fenster fragt nach, listet sie auf und
  bietet die drei Antworten, die es gibt: **Ersetzen** (diese Kataloge samt
  der `.lrcat-data`-Ordner daneben; sonst wird im Verzeichnis nichts
  angefasst), **Anderer Ordner…** oder **Anderer Name…** — das Suffix, wenn
  die Kopien kollidieren, der Name des zusammengeführten Katalogs, wenn dieser
  kollidiert.

Hat Lightroom einen solchen Katalog schon geöffnet, liegen dessen Vorschauordner
daneben (`… Previews.lrdata`, `… Smart Previews.lrdata`, `… Helper.lrdata`). Die
Nachfrage nennt sie mit ihrer Größe. Sie bleiben liegen, außer Sie setzen das
Häkchen oder ergänzen `--overwrite` um `--overwrite-previews`. Ein Katalog, den
Lightroom gerade geöffnet hat, wird gar nicht ersetzt.

Auf der Kommandozeile ist dasselbe eine Verweigerung, die die Dateien nennt
und die Auswege zeigt:

```bash
lrms export --keyword Hochzeit --to ~/Desktop/Hochzeit             # verweigert und sagt, welche
lrms export --keyword Hochzeit --to ~/Desktop/Hochzeit --overwrite # ersetzt diese Kataloge
lrms export --keyword Hochzeit --to ~/Desktop/Hochzeit --overwrite --overwrite-previews
lrms export --keyword Hochzeit --to ~/Desktop/Hochzeit --suffix -v2
```

### Ein Katalog statt vieler

Jede von der Suche berührte Bibliothek wird zu ihrer eigenen verkleinerten
Kopie, benannt wie sie selbst, mit angehängtem **`-Auswahl`**, damit sie nicht
mit der Bibliothek verwechselt wird (`--suffix` ändert das, ein leeres gibt den
schlichten Namen zurück). Lightrooms *Aus anderem Katalog importieren* führt
sie dann zusammen, einmal je Kopie.

Der letzte Schritt macht das stattdessen hier:

```bash
lrms export --keyword Hochzeit --to ~/Desktop/Hochzeit --merge-into "Hochzeit 2026"
lrms merge A.lrcat B.lrcat --to zusammen.lrcat     # für schon vorhandene Kopien
```

Im Fenster ist es ein Haken im Reiter „Export", mit einem Feld für den Namen.

**Er entsteht aus den Kopien, nie aus einer Bibliothek** — und er wird nur
herausgegeben, wenn er seine Prüfungen besteht: Unversehrtheit des Katalogs,
jedes hineingegebene Foto vorhanden, jedes Foto erreicht eine Datei, und der
ID-Zähler liegt über allem darin. Ein Zusammenführen, das sich nicht als
einwandfrei zeigen lässt, löscht sich selbst und überlässt die Kopien dem
einzelnen Importieren.

**Zwei Dinge verweigert es, statt zu raten:**

- **Kataloge verschiedener Lightroom-Versionen.** Spalten werden über den Namen
  zugeordnet; was ein neueres Schema hat und ein älteres nicht, verschwände
  stillschweigend — und zwar nur für die Fotos der falschen Seite. `lrms
  status` zeigt die Version je Bibliothek. Die älteren einmal in Lightroom
  öffnen (das aktualisiert sie) und erneut einlesen.
- **Mehr als eine Bibliothek mit Maskendaten.** `.lrcat-data` ist ein
  RocksDB-Speicher: `CURRENT` benennt ein `MANIFEST`, das die zur Datenbank
  gehörenden Dateien auflistet — die Dateien eines zweiten Speichers bringen
  daneben also nichts. Ein Speicher kommt ganz mit: **der, den die
  zusammenzuführenden Fotos wirklich brauchen**, bestimmt danach, wie viele von
  ihnen eine KI-Maske tragen, und nicht danach, welche Bibliothek die meisten
  Daten hält. Dieser Unterschied entscheidet, ob beim Zusammenführen überhaupt
  etwas verloren geht: In der Sammlung, an der dies gebaut wurde, war der
  größte Speicher 5,7 GB groß und gehörte zu einer Bibliothek, deren vierzehn
  ausgewählte Fotos gar keine Masken haben.

  Angehalten wird nur, wenn ein Foto ohne die Daten seiner KI-Maske ankäme —
  und dann wird gesagt, welches. Dies ist die einzige Verweigerung, die sich
  überstimmen lässt: Fotos, Entwicklungseinstellungen, Stichwörter und
  Sammlungen kommen so oder so mit, und die fehlenden Maskendaten **berechnet
  Lightroom neu** (siehe unten). Das Fenster fragt nach und nennt die
  betroffenen Fotos, wohin das Ergebnis kommt und wie viel zu kopieren ist; auf
  der Kommandozeile heißt das `--accept-mask-loss`, bei `export` wie bei
  `merge`.

  In jedem Fall werden die betroffenen Fotos in
  **`<Katalog>-masks-left-behind.csv`** neben dem zusammengeführten Katalog
  festgehalten — diese Liste arbeitet man später in Lightroom ab, und ein
  Protokollfenster überlebt das Schließen nicht. Eine **KI-Maske** ist als
  *recompute in Lightroom* vermerkt: Ihre Bilddaten sind bei der eigenen
  Bibliothek geblieben. Eine **Pinsel-, Verlaufs- oder Radialmaske** steht als
  *kept* darin, denn sie steckt in den Entwicklungseinstellungen und reist mit
  der Zeile mit — aufgeführt trotzdem, denn ein Foto mit Maske ist eines zum
  Nachsehen.

### KI-Masken in Lightroom zurückholen

Mit den Daten einer Maske geht nichts verloren: Die Entwicklungseinstellungen
sagen weiterhin, was die Maske ist — ein Himmel, ein Motiv, eine Person —, und
**Lightroom Classic berechnet die Bildpunkte auf Wunsch neu**. Andreas hat das
am 19.09.2026 an einem zusammengeführten Katalog bestätigt. Das Fenster zeigt
diese Schritte von selbst nach einem Zusammenführen, bei dem Maskendaten
zurückblieben, und jederzeit unter *Aktionen › KI-Masken in Lightroom neu
berechnen…*.

- **Ein einzelnes Foto:** im Entwickeln-Modul öffnen und **Einstellungen ›
  KI-Einstellungen aktualisieren** wählen — **⌥⌘U** am Mac, **Strg+Alt+U**
  unter Windows.
- **Alle auf einmal:**
  1. Katalog öffnen, ins **Bibliothek**-Modul wechseln und die
     **Rasteransicht** wählen (G). In der Lupenansicht wird nur das aktive Foto
     aktualisiert.
  2. **Katalog › Alle Fotos** wählen — oder einen Ordner, eine Sammlung — und
     alles markieren: **⌘A** / **Strg+A**.
  3. **Foto › Stapeln › Alle Stapel aufklappen**, damit auch Fotos in Stapeln
     dabei sind.
  4. **Foto › Entwicklungseinstellungen › KI-Einstellungen aktualisieren**
     (⌥⌘U / Strg+Alt+U).

  Lightroom arbeitet sie im Hintergrund ab und überspringt jedes Foto, das
  nichts braucht. Dasselbe hilft nach einer Synchronisation oder einem
  Lightroom-Update, wenn Masken einen roten oder gelben Punkt zeigen.

**Findet der Schritt nicht statt, sagt es das Fenster.** Ein angekreuztes und
übersprungenes Zusammenführen — weil nur eine Bibliothek etwas beizutragen
hatte, wegen der Maskendaten oder weil es seine Prüfungen nicht bestand — wird
als das gemeldet, was es ist. Verloren ist dabei nichts: Die verkleinerten
Kopien liegen geschrieben da und lassen sich weiter einzeln importieren.

### Wenn der Katalog auf ein Laufwerk zeigt, das es nicht mehr gibt

Ein Katalog merkt sich den Ort seiner Fotos als **absoluten Pfad**. Wird ein
Laufwerk umbenannt oder die Bibliothek verschoben, merkt der Katalog davon
nichts — er nennt weiter einen Datenträger, den es so nicht mehr gibt. Am
eigenen Rechner ist das lästig; in einem verkleinerten Export ist es eine
Sackgasse: Lightroom öffnet den Katalog und findet keine Fotos.

Der Export prüft das deshalb und stellt es richtig — aber **nur mit Beweis**.
Gesucht wird im Ordner des Quellkatalogs und einigen darüber, jeweils mit den
hinteren Teilen des behaupteten Pfades daran. Ein Kandidat zählt erst, wenn
**sechs Fotos aus dem Katalog dort wirklich liegen**. Über den Ort der Fotos
eines Menschen zu raten ist nichts, was dieses Werkzeug tut.

```
Die Fotos liegen nicht mehr unter /Volumes/Foto_extern/Andy/shootings/;
verwiesen auf /Volumes/G-DRIVE PROJECT/lr-andy/Andy/shootings/
```

Mit `--no-relink` bleibt der Pfad so, wie er im Original steht.

**Wenn die Quelle eine Sicherung ist**, zeigt der Export folglich auf die
gesicherten Dateien, nicht auf die Originale. Das ist meist das Gewünschte —
die Sicherung ist ja angeschlossen — sollte einem aber bewusst sein.

Dasselbe gilt für die Suche: Ein `!` vor einem Treffer heißt, dass die Datei
**nicht dort liegt, wo der Katalog sagt**. Das kann dreierlei bedeuten, und das
Werkzeug kann nicht entscheiden, welches:

- Das Laufwerk ist gerade nicht angeschlossen.
- Die Bibliothek wurde verschoben oder das Laufwerk umbenannt.
- **Der Katalog ist eine Sicherung** und zeigt völlig richtig auf sein
  Quelllaufwerk. Das ist kein Mangel — siehe O-34 in
  [13-offene-punkte.md](13-offene-punkte.md).

Geprüft wird dabei der Ordner der Fotos, nicht das Laufwerk des Katalogs: Das
sind nicht dieselben Orte.

### Was mitkopiert wird — und warum es so groß ist

Lightroom Classic 11 und neuer legt neben jedem Katalog ein **Verzeichnis**
`<Name>.lrcat-data` ab. Darin steht ein Schlüssel-Wert-Speicher aus `.blob`-
und `.sst`-Dateien; unter anderem die Maskendaten. Es gehört zum Katalog: Fehlt
es, verweigert Lightroom mit *„<Name>.lrcat-data konnte nicht geöffnet
werden"*.

Deshalb wandert es mit. Zwei Dinge sollten Sie dazu wissen:

- **Es lässt sich nicht verkleinern.** Der Speicher ist nach Dingen
  geschlüsselt, über die dieses Werkzeug nichts weiß; daran zu raten hieße, den
  Katalog still zu beschädigen. Also kommt er ganz mit oder gar nicht.
- **Er ist oft ein Vielfaches des Katalogs.** In der Bibliothek, an der das
  auffiel: 492 MB neben 75 MB Katalog. Ein Export von sieben Fotos wird so zu
  einem halben Gigabyte. Der Befehl nennt die Größe, bevor er kopiert.

Mit `--without-data` bleibt es weg. Der verkleinerte Katalog öffnet dann
trotzdem — aber die dort abgelegte Arbeit ist nicht darin. Das ist eine
bewusste Entscheidung, keine Voreinstellung.

> **In Lightroom belegt.** Am 15.09.2026 wurde ein so erzeugter Katalog in
> Lightroom Classic geöffnet: die gewählten Fotos samt ihrer Bearbeitungen.

Das Zusammenführen über Bibliotheken hinweg macht Lightroom mit **Datei → Aus
anderem Katalog importieren**. Das kann es gut, und es ist nicht Aufgabe dieses
Werkzeugs, das nachzubauen.

Beachten Sie:

- Das Original wird nur gelesen. Die Kopie entsteht mit ihrem
  Write-Ahead-Log, damit auch das mitkommt, was Lightroom zuletzt getan hat.
- Eine virtuelle Kopie zieht ihr Original mit — ohne dieses kann sie nicht
  bestehen.
- Der Zielordner muss nicht leer sein — frei sein müssen nur die Namen, die
  dieser Lauf schreiben wird, und er sagt, welche es nicht sind.
- Das `.lrcat-data`-Verzeichnis kommt mit; siehe oben.
- Die **Bilddateien werden nicht mitkopiert.** Der reduzierte Katalog verweist
  auf dieselben Dateien wie zuvor. Wer die Fotos mitnehmen will, benutzt in
  Lightroom beim Importieren die Option, sie zu kopieren.

## Das Fenster

```bash
lrms gui            # oder über den Startbildschirm: lrcs
lrms --lang de gui
```

![Das LR-MetaSearch-Fenster](../images/metasearch-de.png)

Sechs Reiter, in der Reihenfolge der Arbeit: **Einstellungen** (ein
gespeichertes Bündel aus allem Folgenden, vor allem anderen ladbar),
**Bibliotheken** (Laufwerke und Kataloge, mit dem Hinweis, was gerade
angeschlossen ist), **CheckVersion** (in welchem Zustand jede ist und welche
zurückliegen), **Suche**, **Dubletten** und **Export**. Das Protokoll liegt
unter den Reitern, weil dort die Fehler erscheinen — und ein Fehler hinter
einem Reiter ist ein Fehler, den niemand sieht. Dieselbe Lehre wie beim
Ordnerfenster in r18.

CheckVersion steht an dritter statt an letzter Stelle, und das ist keine
Ordnungsliebe: Eine zurückliegende Bibliothek lässt sich nicht mit einer
aktuellen zusammenführen, und das beim Export zu erfahren, ist zu spät.

Im selben Reiter sitzt ein Kästchen **Zustandsprüfung**. Angekreuzt, zählt es
über alle Bibliotheken zusammen, was nicht stimmt: nicht erreichbare
Stammordner, Dateien nicht am verzeichneten Ort, Fotos ohne Ordner im Katalog,
doppelte Namen innerhalb eines Ordners, Aufnahmezeiten in der Zukunft oder gar
keine, Ordner ohne Fotos. Zahlen statt Listen — *welche* Fotos, dafür ist der Such-Reiter da. Ein
Kästchen und nicht immerzu, weil die erste dieser Prüfungen an die Festplatte
geht und ein Schrank voller Bibliotheken warten ließe.

**Profile im Reiter „Einstellungen“.** Ein Profil hält eine ganze Arbeitsweise
fest: welche Bibliotheksordner eingelesen werden, was übergangen wird, die
Suchkriterien sowie Ziel und Benennung des Exports. **Neu…** legt eines aus
allem an, was gerade auf dem Bildschirm steht; **Speichern** schreibt in das
gewählte zurück; **Laden**, **Löschen** sowie **Exportieren… / Importieren…**
schreiben es in eine Datei und holen eines zurück, damit sich eine Suchweise
weitergeben lässt.

Dass das Anlegen eine eigene Schaltfläche hat, ist Absicht. Mehrere Profile
über *dieselben* Bibliotheken sind der Normalfall — die Ordner werden einmal
benannt, und das eine Profil sucht nach einer Farbe, das nächste nach fünf
Sternen. Ein „Speichern“, das nebenbei auch „lege ein neues an, falls der Name
frei ist“ bedeutet, lässt niemanden herausfinden, wie das zweite entsteht.

Ein Import ersetzt ein gleichnamiges Profil nie ungefragt, und eine JSON-Datei,
die kein Profil ist, wird abgewiesen statt zu einem leeren Profil verarbeitet.

Der Stichwort-Ast öffnet sich als **Baum**: Jede Ebene lässt sich anhaken, und
einen Ast anzuhaken hakt die Unterpunkte nicht mit an — ein Ast bedeutet
ohnehin schon „hier oder irgendwo darunter“.

Neben jedem Kriterium steht ein **„…“-Knopf**: Er öffnet, was der Index für
dieses Feld enthält — eine Zeile zum Einengen der Liste, jeden Wert mit der
Zahl der Fotos, die ihn tragen, und ein Kästchen daneben. Gezählt wird unter
den übrigen bereits gesetzten Kriterien; die Liste antwortet also für die
Suche, die gerade entsteht, und nicht für den Index als Ganzes. Was dasselbe
Feld betrifft, bleibt beim Zählen außen vor — die eigenen Häkchen der Liste und
das Feld daneben: „mindestens 4 Sterne“ schrumpft die Sterne-Liste nicht auf 4
und 5, und eine eingetippte Kamera versteckt die übrigen nicht aus ihrer Liste.

Ein aus der Liste gewählter Wert wird exakt verglichen; von Hand getippter Text
in Kamera, Objektiv oder Bibliothek bleibt ein „enthält“, denn niemand weiß,
wie Lightroom eine Kamera geschrieben hat. Wer in ein Feld tippt, verwirft
damit, was eine Liste hineingeschrieben hatte — eine Suche trägt also nie
beide Bedeutungen zugleich.

Lange Arbeiten laufen in eigenen Threads, das Fenster bleibt also bedienbar,
während 47 Bibliotheken eingelesen werden.

### Rechtsklick auf eine Bibliothek, einen Ordner oder ein Foto

Überall, wo eines davon angezeigt wird — die Bibliotheksliste, der Reiter
CheckVersion, die Suchtreffer, die Bibliotheksordner im Reiter „Einstellungen“
sowie dieselben Tabellen in den Fenstern LR-CheckVersion und LR-LinkRepair, seit
r45.0.0 auch Katalog und Ordner in LR-FolderCraft —,
bietet ein Rechtsklick an:

- **In Lightroom öffnen** für eine Bibliothek. Das System öffnet sie; Lightroom
  fragt, was es fragt, und du antwortest.
- **Im Finder zeigen** (unter Windows im Explorer) für die Bibliothek, den
  Ordner oder das Foto — es öffnet sich ein Fenster mit der ausgewählten Datei.
  Ein Foto wird *gezeigt*, nie geöffnet: „Wo liegt das?“ ist keine
  Aufforderung, einen Editor zu starten.
- **Pfad kopieren**, für alles Übrige.

Liegt das Laufwerk einer Bibliothek im Schrank, wird das gesagt, statt zu
scheitern.

### Die Einstellungen nach dem Export behalten

Beim Export bewährt sich eine Arbeitsweise, also bietet das Fenster genau dort
an, sie zu behalten: Ist der Export — und das Zusammenführen, falls angekreuzt
— fertig, wird gefragt, ob die Einstellungen als Profil gespeichert werden
sollen. Mit gewähltem Profil wird es beim Namen genannt und beschrieben, ohne
Auswahl wird angeboten, eines anzulegen. Nichts gefragt wird, wenn das gewählte
Profil bereits genau dies enthält — das wäre eine Frage mit nur einer
sinnvollen Antwort und ohne Wirkung.

## Die Terminaloberfläche

```bash
lrms tui             # oder: lrfc index tui
```

Vier Reiter, in derselben Reihenfolge wie das Fenster: **Suche**,
**Bibliotheken**, **Kuratieren** und **Export**. Markierungen, gespeicherte
Filter-Sets und Gruppen wirken auf die gerade angezeigte Suche — markieren,
unter einem Namen speichern, einer Gruppe hinzufügen oder exportieren, ohne
die Kriterien ein zweites Mal einzutippen. Einlesen und Export laufen in
einem eigenen Thread, wie überall sonst in dieser Suite bei langen Arbeiten.

Das Feld **Gewählte Werte** nimmt dieselben Angaben auf wie `--is` auf der
Kommandozeile (`camera=X100VI, year=2026`), und der Knopf **Werte…** öffnet
einen Bildschirm, der für jedes Feld die vorhandenen Werte mit ihrer Häufigkeit
zum Ankreuzen zeigt.

## Grenzen

| | |
| --- | --- |
| Der Index ist eine Momentaufnahme | Nach Änderungen an einer Bibliothek erneut einlesen |
| Visuelle Ähnlichkeit | Nicht enthalten, siehe oben |
| Windows-Laufwerkskennung | Umgesetzt, aber **nicht an einem Windows-Rechner erprobt** |
| Inhalt der Masken in `.lrcat-data` | Die Schlüssel sind verstanden (O-36); die Maskenrasterdaten selbst nicht, und bleiben ungeöffnet |

## Siehe auch

- [13-offene-punkte.md](13-offene-punkte.md) — O-27 bis O-30, wie es dazu kam
- [06-sicherheit.md](06-sicherheit.md) — warum das Werkzeug Kataloge so behandelt, wie es sie behandelt
- [04-bedienung.md](04-bedienung.md) — die Ordnerumsortierung, das ältere und größere Teil des Werkzeugs
