# Offene Punkte und Fahrplan

**Revision r56.0.1 · Build-Datum 2027-01-02**

Eine ehrliche Aufstellung dessen, was nicht erledigt, nicht verifiziert oder
bewusst ausgelassen ist. Jeder Punkt ist ein Ansatzpunkt für die nächste
Sitzung.

## Noch nicht verifiziert

### O-1 · Die Referenzbibliothek ist migriert und von Lightroom angenommen ✔
Abgeschlossen am 22.08.2026. Der Katalog mit 9.452 Dateien / 337 GiB auf
`/Volumes/1TB-2` wurde in 152 Tagesordner umsortiert, und **Lightroom Classic
öffnet das Ergebnis, alle Bilder sind in ihrem neuen Ordner auswählbar**.

Unabhängig vom Werkzeug geprüft: alle 9.489 Dateien vorhanden mit unveränderter
Größe, `integrity_check` ok, `foreign_key_check` sauber, keine verwaisten
Ordner, keine falschen Pfadpräfixe, alle 9.452 Katalogpfade auflösbar, alle 32
virtuellen Kopien an ihrem Master, keine Speicherklassen-Drift über 272.962
Zeilen, Write-Ahead-Log auf null eingecheckpointet, und ein Hash über
`Adobe_images`, `Adobe_imageDevelopSettings`, `AgLibraryKeywordImage` und
`AgLibraryCollectionImage` identisch zur Kopie von vor dem Lauf. Ein erneuter
Plan meldet 0 zu verschieben und 9.452 bereits am Ziel.

Es brauchte drei Anläufe, und jeder Fehlschlag war mehr wert als der Erfolg:

1. Abbruch bei Datei 850 am AppleDouble-Defekt (r1.0.3). Der Rollback legte alle
   850 Dateien zurück, entfernte 152 Ordner und ließ den Katalog bitgleich — ein
   ungeplanter, aber aussagekräftiger Test des Rollback-Pfads an einer echten
   Bibliothek.
2. Durchgelaufen, aber Lightroom verweigerte das Öffnen und reparierte den
   Katalog wieder und wieder in eine byte-identische Datei. Ursache war der
   Speicherklassen-Defekt (r1.0.5): der ID-Zähler als TEXT statt REAL
   geschrieben. Alle Prüfungen des Werkzeugs waren grün, weil keine davon
   `typeof()` betrachtete.
3. Durchgelaufen und angenommen.

### O-2 · Ein migrierter Katalog wurde in Lightroom geöffnet ✔
Abgeschlossen am 22.08.2026 zusammen mit O-1. Zweimal bestätigt: zuerst an einer
korrigierten Kopie des abgelehnten Katalogs — ein Wert zurück auf REAL, sonst
nichts —, was die Diagnose bewies, und danach an der frisch migrierten
Bibliothek.

### O-3 · Das Windows-Skript lief noch nie unter Windows
`install/install-windows.ps1` wurde sorgfältig geschrieben und strukturell
geprüft, es stand aber kein Windows-Rechner zur Verfügung. **Nächster
Schritt:** unter Windows 10/11 ausführen, danach dort `lrfc info` auf einen
Katalog.

### O-4 · Nur eine Katalogschemaversion getestet
Verifiziert gegen 18.0.0 (Lightroom Classic 14). 11.x–19.x werden mit Warnung
akzeptiert. **Nächster Schritt:** gegen einen älteren Katalog testen und
verifizierte Versionen in `VERIFIED_CATALOG_VERSIONS` ergänzen.

### O-5 · Cloud-synchronisierte Kataloge ungetestet
Die Synchronisationstabellen (`AgPendingOz*`) werden nicht angefasst und die
Foto-IDs ändern sich nicht — es sollte also gutgehen, ist aber unbelegt.
**Nächster Schritt:** mit Backup an einem synchronisierten Katalog testen und
das Ergebnis dokumentieren.

### O-6 · Netzlaufwerke ungetestet
SMB und NFS verhalten sich bei Sperren und atomarem Umbenennen anders.
**Nächster Schritt:** testen und eine Vorprüfungswarnung ergänzen, wenn ein
Netzpfad erkannt wird.

## Bekannte Grenzen

### O-7 · Mehrere Stammordner in einem Lauf ✔
Abgeschlossen in r3.0.0. Jeder Stammordner wird zu einem Scope mit eigenem
Anker, und alle werden in einer Transaktion und einem Journal abgearbeitet.
Über zwei physische Volumes geprüft: vier Dateien unter zwei verschiedenen
Stammordnern sortiert, alle Katalogpfade auflösbar, zweiter Lauf ohne
Arbeit.

### O-8 · Kein Fortsetzen nach Unterbrechung ✔
Erledigt in r20.0.0. `lrfc resume JOURNAL` bringt einen abgebrochenen Lauf zu
Ende, und `resume.py` erkennt eine Unterbrechung von selbst: `plan` und
`apply` verweigern einen zweiten Lauf, solange einer unvollendet ist, und das
Fenster bietet an, die Dateien zurückzulegen. Beim Durchgehen des Rückstands
in r34.0.0 bestätigt — der Punkt war schlicht nie abgehakt worden.

### O-9 · Kein Umbenennen von Dateien als Funktion
Dateien werden nur umbenannt, um einen Konflikt aufzulösen. Umbenennen als
Ziel — etwa nach `{yyyy}-{mm}-{dd}_{camera}_{seq}` — ist eine naheliegende
Erweiterung, vervielfacht aber die Risikofläche und gehört in ein eigenes
Major-Release.

### O-10 · Kein Vergleich zweier Pläne
Zwei Pläne zu vergleichen („was hat sich seit gestern geändert?“) hülfe bei
stetig wachsenden Bibliotheken. Das Plan-JSON enthält bereits alles Nötige.

### O-11 · Grobe Fortschrittsanzeige ✔
Erledigt in r34.0.0. Gemeldet wird jede Datei, nicht jede fünfundzwanzigste,
und eine Volume-übergreifende Kopie über 8 MB meldet ihren eigenen Fortschritt
während des Kopierens: Sie läuft in 4-MB-Stücken, und jedes sagt, wie weit es
ist (`{target}  (63 %)`). Darunter wäre die Prozentzahl nur Rauschen — die
Datei ist durch, bevor jemand sie liest. Umbenennen und Verschieben auf
demselben Volume bleiben, wie sie waren: `os.replace` hat keine Mitte, über
die sich berichten ließe.

### O-12 · Kein paralleles Kopieren
Volume-übergreifende Übertragungen laufen sequenziell. Parallelität hülfe bei
schnellen SSDs und schadete bei Magnetplatten — sie muss also gemessen und
optional gemacht werden.

### O-13 · Leere Verzeichnisse werden nur für Quellordner entfernt
Verzeichnisse, die schon vor dem Lauf leer waren, bleiben unangetastet. Das ist
Absicht — Verzeichnisse zu löschen, die das Werkzeug nicht angelegt hat, ist
nicht seine Aufgabe —, kann aber einen leicht unaufgeräumten Baum
hinterlassen.

### O-14 · `--ignore-lock` ist eine geladene Waffe
Es existiert, um einen gesperrten Katalog zu untersuchen. Nichts hindert daran,
es an `apply` zu übergeben. Man könnte es auf lesende Befehle beschränken.

## Zugesagt und zurückgestellt

Am 23.08.2026 gewünscht und bewusst bis nach dem zweiten Testlauf verschoben,
damit die Tests kein bewegliches Ziel haben. O-21, O-22 und O-24 wurden in
r5.0.0 vorgezogen, weil alle drei dem Masterkatalog-Lauf unmittelbar dienen.
Alles auf dieser Liste ist inzwischen geliefert; bei O-26 steht nur noch die
Wahl zwischen den sechs Entwürfen aus. Die ursprünglichen Anforderungen bleiben
unter jedem Punkt stehen, weil die Begründung mehr wert ist als der Haken.

### O-21 · Eine Seite zum Neuverknüpfen einer kopierten Bibliothek ✔ r5.0.0
Geliefert als [03-vorbereitung.md](03-vorbereitung.md) /
[before-you-start.md](../en/03-before-you-start.md), aus beiden Übersichten
verlinkt. Die ursprüngliche Anforderung folgt.

Ein Katalog merkt sich den **absoluten** Pfad seiner Stammordner. Kopiert man
eine Bibliothek auf ein anderes Laufwerk, benennt ein Volume um oder stellt aus
einer Sicherung wieder her, zeigt der Katalog weiterhin auf den alten Ort: Alle
Fotos gelten als fehlend, und dieses Werkzeug verweigert den Lauf (r4.0.1 nennt
die Ursache). Da vorher eine Kopie anzulegen genau das ist, was die
Sicherheitshinweise empfehlen, muss die Anleitung auch die Folge behandeln.

Gewünscht: eine eigene kurze Seite, verlinkt aus Installation, Bedienung und
Sicherheit, zweisprachig, mit dem Symptom, dem Lightroom-Weg (Rechtsklick auf
den Ordner, Fehlenden Ordner suchen) und der Alternative, das Volume wieder
umzubenennen. Dazu, wie man den vermerkten Pfad sieht (`lrfc folders KATALOG`),
damit man erkennt, was der Katalog erwartet.

### O-22 · Empfehlung, den Katalog vorher zu konvertieren ✔ r5.0.0
Geliefert als Abschnitt 2 derselben Seite. Die ursprüngliche Anforderung folgt.

Ein von einer älteren Lightroom-Classic-Fassung geschriebener Katalog lässt
sich in einer neueren erst nach Konvertierung öffnen. Mit einem nicht
konvertierten Katalog zu arbeiten hieße, in ein Schema zu schreiben, das das
installierte Lightroom noch gar nicht angenommen hat. In der Praxis beobachtet:
Eine wiederhergestellte Bibliothek hatte Schema 17.0.0 und wurde 18.0.0, sobald
Lightroom sie öffnete.

Gewünscht: die ausdrückliche Empfehlung, den Katalog einmal im installierten
Lightroom Classic zu öffnen — das verknüpft und konvertiert in einem Zug —,
bevor LR-FolderCraft läuft. Gehört neben O-21.

### O-23 · Beide Oberflächen sollen die Voraussetzungen nennen ✔ r9.0.0
Geliefert als `safety.preconditions()` samt Dialog, der angekreuzt und nicht
weggeklickt werden muss. Die ursprüngliche Anforderung folgt.

Gewünscht: Vor dem ersten Lauf einer Sitzung sollen TUI und GUI die drei
Voraussetzungen nennen — Lightroom geschlossen, Katalog einmal im installierten
Lightroom geöffnet, Sicherung vorhanden — und eine ausdrückliche Bestätigung
verlangen. Kein Dialog, den man reflexhaft wegklickt: Er soll zeigen, was
tatsächlich vorgefunden wurde (Schemaversion, ob alle Pfade auflösen, ob im
Backup-Verzeichnis eine frische Kopie liegt), damit die Bestätigung etwas
bedeutet.

Die Kommandozeile hat dafür den Vorprüfungsbericht; die beiden Oberflächen
zeigen ihn erst nach dem Planen.

### O-24 · Ein Verschiebeprotokoll neben der Bibliothek ✔ r5.0.0
Geliefert in `movelog.py`, gesteuert über `--no-move-log` und
`--move-log-dir`. Im `finally` des Laufs geschrieben, sodass auch ein
gescheiterter oder zurückgerollter Lauf festgehalten wird, und strikt
nicht-fatal. Die ursprüngliche Anforderung folgt.

Gewünscht: eine lesbare Aufzeichnung dessen, was ein Lauf getan hat, im Ordner
der Bibliothek selbst statt nur in `~/Library/Logs` — damit sie mitwandert,
wenn die Bibliothek umzieht oder archiviert wird, und damit man sie Monate
später findet, ohne zu wissen, wo das Werkzeug seine Logs ablegt.

Entwurf: `LR-FolderCraft_<Katalog>_<jjjj-mm-tt_HHMM>.log` neben der `.lrcat`,
mit Revision und Build-Datum, den Einstellungen, den Ordnerentscheidungen, je
einer Zeile pro verschobener Datei (von, nach, umbenannt), den Zählungen und
dem Ergebnis samt Backup- und Journalpfad. Das JSON-Lines-Journal bleibt, was
es ist — die maschinenlesbare Grundlage für das Rückgängigmachen; dies hier ist
das, was ein Mensch liest. Ort konfigurierbar und abschaltbar machen, denn ein
schreibgeschütztes oder volles Volume darf keinen Lauf scheitern lassen.

### O-25 · Eine Kurzbeschreibung in der grafischen Oberfläche ✔ r9.0.0
Geliefert als Zweckzeile oben im Fenster und Aktionen → Über. Die ursprüngliche
Anforderung folgt.

Das Fenster sagt nur über seine Titelzeile, was es ist. Wer es öffnet, ohne die
Dokumentation gelesen zu haben, findet keine Aussage darüber, was das Werkzeug
tut, was es anfasst und was nicht, und wo sein Sicherheitsnetz liegt.

Gewünscht: ein kompaktes „Über" aus dem Menü heraus — was LR-FolderCraft in
drei Sätzen tut, die Zusage, dass nur Ordnerzeilen und die Ordnerspalte der
Datei geschrieben werden, Revision und Build-Datum, die Lizenz und ein Verweis
auf das Repository. Dazu eine einzeilige Beschreibung im Fenster selbst, über
dem Katalogfeld, damit der Zweck sichtbar ist, ohne etwas zu öffnen.
Zweisprachig, aus der vorhandenen Tabelle in `gui/i18n.py`.

### O-26 · Ein Logo ✔ r10.0.0
Sechs Entwürfe, dann drei Varianten des gewählten; 6c wurde genommen. Die Marke
liegt als zwei Schnitte in `docs/images/brand/`, die Buchstaben gezeichnet statt
gesetzt, und erscheint im Fenstersymbol, im Über-Dialog und in beiden READMEs.
Die Entwürfe bleiben zur Dokumentation in `docs/images/logos/`. Die
ursprüngliche Anforderung folgt.

Das Projekt hat kein eigenes Zeichen: weder im Fenster noch in den READMEs,
noch als GitLab-Projektbild, noch als Favicon der Dokumentation.

Gewünscht: eine Handvoll unterschiedlicher Entwürfe zur Auswahl, als SVG, damit
sie skalieren und umfärbbar sind. Zu beachten: Es muss bei 16 px als Favicon
und Fenstersymbol ebenso lesbar sein wie groß; es muss auf hellem und dunklem
Grund funktionieren; und es sollte *Fotos in Ordner einsortieren* andeuten
statt eine beliebige Kamera zu zeigen. Nach der Auswahl: die Größen erzeugen,
die Fenstersymbol, GitLab-Profilbild und Dokumentation brauchen, und aus beiden
READMEs darauf verweisen.

## Erweiterung: Index über alle Bibliotheken

Abgestimmt am **15.09.2026**. Andreas möchte das Werkzeug über die
Ordnerreorganisation hinaus einsetzen. Vier Wünsche standen zur Debatte, die
Entscheidungen sind hier festgehalten, damit später nachvollziehbar bleibt,
*warum* der Zuschnitt so ist.

### Was vorher geprüft wurde

Nicht aus dem Gedächtnis, sondern an den echten Katalogen:

| Frage | Befund |
| --- | --- |
| Wie viele Bibliotheken? | **48 Kataloge** über mehrere Laufwerke erreichbar, zusammen rund 135.000 Bilder und 600.000 Stichwortzuordnungen |
| Stichwort-Hierarchie | maximal zwei Ebenen; `genealogy` ist ein ID-Pfad mit Stellenzahl-Präfix (`/594387/594391`) — **577 von 577** Einträgen ließen sich so lesen |
| Zählerpflege | `imageCountCache` steht auf `-1`: Lightroom rechnet selbst nach, es muss nichts konsistent gehalten werden |
| Wolkensynchronisation | `AgRemotePhoto` ist im Masterkatalog leer. **Je Katalog zu prüfen**, nicht pauschal anzunehmen |
| Kopien erkennbar? | ja — `Adobe_images.id_global` ist je Foto eine UUID, die eine Kopie mitträgt. Der Versuch fand zwei Kopiengruppen, darunter eine mit **unterschiedlicher Bildzahl** (3296 / 3298), die jeder Vergleich über Größe oder Namen übersehen hätte |
| Laufwerkskennung | macOS liefert je Datenträger eine `VolumeUUID`, unabhängig vom Namen |

### Die Entscheidungen

**Es bleibt in diesem Projekt**, aber streng getrennt. Die Sicherheitsmaschinerie
— nur lesend öffnen, Sicherung, Journal, Rücknahme, Wiederaufnahme — ist das
teuer erarbeitete Gut; ein zweites Projekt würde sie verdoppeln oder ohne sie
auskommen. Dafür gelten vier Zusagen:

1. Neuer Code lebt in eigenen Modulen, **niemals** in `planner.py`,
   `executor.py` oder `folders.py`.
2. Ein **Wächtertest** prüft, dass der Ordner-Pfad die neuen Module nicht
   einmal importiert. Ein Fehler dort kann ihn dann nicht erreichen.
3. Eigene Unterbefehle; die vorhandenen bleiben unberührt.
4. Die bestehenden Tests sind die Untergrenze, nicht das Ziel.

**Kataloge und Bilddateien werden nicht angefasst.** Der Index ist rein lesend.

### O-27 · Index über alle Bibliotheken ✔ r19.0.0
Ein eigener Index, der jede bekannte Bibliothek erfasst und auch dann Auskunft
gibt, wenn das Laufwerk im Schrank liegt — er sagt dann, *welches* Laufwerk
anzuschließen ist.

Je Bild aufzunehmen: **Katalogname, Ordnername, Dateiname, die im Katalog
vergebenen Stichwörter und die EXIF-Daten.**

Dazu gehören drei Anforderungen, die den Entwurf bestimmen:

- **Doppelungen durch Katalogkopien und Sicherungen müssen ausbleiben.** Der
  Weg dahin ist oben belegt: Die Bild-UUIDs (`Adobe_images.id_global`) weisen
  eine Kopie als Kopie aus. Von einer Gruppe zählt eine, die übrigen werden
  vermerkt, nicht stillschweigend verworfen — welche die gültige ist, entscheidet
  der Mensch.
- **Mehrere Laufwerke, eine Pflege.** Pfad und Dateiname des Index sind
  wählbar, damit er dort liegen kann, wo er gebraucht wird.
- **Je Laufwerk eine eindeutige Kennung**, nicht der Laufwerksname: unter macOS
  die `VolumeUUID`. Unter Windows ist das Gegenstück die Datenträger-GUID; das
  ist **noch zu verifizieren**. Fehlt beides, muss ein Fingerabdruck aus
  Dateisystem, Größe und Erstellungsdatum einspringen — und er muss sich als
  schwächer zu erkennen geben.

Der Index ist eine **Momentaufnahme**. Er muss zu jedem Katalog sagen, wann er
ihn zuletzt gelesen hat, sonst behauptet er Aktualität, die er nicht hat.

### O-28 · Gleichheits- und Ähnlichkeitsfilter ✔ r19.0.0
Doppelte Dateien und doppelte Kataloge finden. Zwei Stufen, die nicht
verwechselt werden dürfen:

- **Gleichheit** lässt sich ohne die Dateien beantworten: Aufnahmezeit, Kamera,
  Dateiname und Bildmaße aus dem Katalog ergeben zusammen einen belastbaren
  Schlüssel. Das funktioniert auch bei abgestecktem Laufwerk.
- **Ähnlichkeit** — Serien, Varianten, Beschnitte — braucht die Bilddaten und
  damit ein angeschlossenes Laufwerk. Sie ist deshalb ein eigener, langsamerer
  Durchgang und darf nicht so tun, als käme sie aus dem Index.

### O-29 · Aus dem Index ein Set, daraus ein Katalog ✔ r19.0.0
Aus den gefilterten Bildern ein Set zusammenstellen und daraus einen neuen
Katalog erzeugen — **katalogübergreifend**, mit den im Quellkatalog hinterlegten
Einstellungen, in einen neu zu erstellenden oder zu aktualisierenden Katalog
hinein.

Der vorgeschlagene Weg ist **subtraktiv statt konstruktiv**: Einen Katalog von
Grund auf zu schreiben hieße, Entwicklungseinstellungen, Sammlungen und
Vorschauen nachzubauen. Stattdessen je Quellkatalog eine **Kopie** anlegen und
darin die nicht gewählten Bilder entfernen. Das Ergebnis ist mit Sicherheit ein
gültiger Katalog mit allen Einstellungen, ohne dass eine einzige neue Zeilenart
geschrieben wird — und das Original wird nie angefasst. Das Zusammenführen der
reduzierten Kataloge übernimmt dann Lightroom selbst mit *„Aus anderem Katalog
importieren"*.

**Verifiziert am 15.09.2026.** Andreas hat einen reduzierten Katalog in
Lightroom Classic geöffnet: sieben Fotos, **samt ihrer Bearbeitungen**. Damit
ist der subtraktive Weg belegt.

Es brauchte drei Anläufe, und alle drei Fehler waren nur in Lightroom zu
finden, nicht hier:

| Anlauf | Was fehlte | Revision |
| --- | --- | --- |
| 1 | `.lrcat-data`, das Verzeichnis mit den Maskendaten, wurde nicht mitkopiert | r20.0.1 |
| 2 | Der Katalog nannte ein Laufwerk, das es nicht mehr gibt — getreu mitkopiert und damit eine Sackgasse | r20.0.2 |
| 3 | Die Verkleinerung löschte die Ordnerzeile des Wurzelordners selbst; neun Ordnerzeilen wurden zwei | r20.0.3 |

Der dritte ist der lehrreichste: Der ganze Entwurf beruht darauf, **nur Zeilen
zu behalten, die Lightroom selbst geschrieben hat** — und dann wurde eine
gelöscht, weil sie leer aussah.

**Exportieren, wo schon etwas dieses Namens liegt (r36.0.0).** Der Export
verweigerte bislang jeden Zielordner, der nicht leer war — und das stellt die
falsche Frage gleich doppelt: Ein Ordner mit fremden Notizen steht nicht im
Weg, und ein Ordner mit dem Export der letzten Woche ist auch kein Grund
umzukehren. Jetzt wird geprüft, welche Namen tatsächlich geschrieben würden —
je beitragender Bibliothek ein `<Bibliothek><Suffix>.lrcat`, dazu der
zusammengeführte Katalog, falls dieser Schritt angekreuzt ist — und nur
gefragt, wenn einer davon belegt ist. Das Fenster bietet die drei Antworten,
die es gibt: **Ersetzen** (diese Kataloge samt ihrer `.lrcat-data`-Ordner,
sonst nichts im Verzeichnis), **Anderer Ordner…** oder **Anderer Name…** — das
Suffix, wenn die Kopien kollidieren, der Name des Zielkatalogs, wenn dieser
kollidiert. Die Kommandozeile nennt die Dateien und weist auf `--overwrite`,
`--to`, `--suffix` und `--merge-into` hin.

Die Namen kommen aus `subset.planned()` statt ein zweites Mal ermittelt zu
werden — so können Warnung und Schreiber nicht auseinanderlaufen.

### Was bei der Umsetzung anders kam

Zwei Dinge, die der Entwurf vom 15.09. so nicht vorhergesehen hatte:

- **Kopien werden über Überlappung erkannt, nicht über Gleichheit.** Der erste
  Entwurf verglich einen Hash über eine Stichprobe von Foto-UUIDs. Das
  funktionierte an den echten Katalogen — aber nur mit Glück: Sortiert man nach
  UUID, verteilen sich später hinzugekommene Fotos zufällig über die
  Stichprobe. Ein Test mit einer Bibliothek aus drei Fotos deckte es auf. Jetzt
  wird die Stichprobe in Aufnahmereihenfolge gezogen und auf **Überlappung**
  geprüft. Ergebnis an der echten Sammlung: sechs erkannte Kopien statt drei.
- **Oberfläche vorerst nur Kommandozeile.** Der Index ist ein Werkzeug mit
  eigenen Fragen — Suche, Laufwerke, Dubletten —, und ihn nebenbei in das
  Fenster zu drücken hätte beides verschlechtert. Fenster und
  Terminaloberfläche stehen aus; siehe O-31.

### O-31 · Der Index in Fenster und Terminaloberfläche ✔ r20.0.0 (teilweise)
Die Ordnerumsortierung hat drei Oberflächen, der Index bisher eine. Gebraucht
werden mindestens: Suche mit den Kriterien aus `index find`, die Laufwerksliste
mit dem Hinweis, was angeschlossen ist, und der Dublettenbericht. Der Export
gehört wahrscheinlich ebenfalls dazu, dann aber mit derselben Rückfrage wie auf
der Kommandozeile.

### O-32 · Ein eigenes Werkzeug mit eigenem Namen? ✔ r20.0.0
Am 15.09.2026 von Andreas aufgeworfen, nachdem der Index stand: Der Suchteil
verdient vermutlich ein **eigenes Fenster**, und womöglich ist er gar ein
**eigenes Werkzeug** mit eigenem Namen. Vorschlag: *LR-MetaSearch*.

Die Beobachtung dahinter trägt: Es wird mehr gesucht und neu zusammengestellt
als zunächst gedacht. Der Index beantwortet andere Fragen als die
Ordnerumsortierung, hat ein anderes Datenmodell und richtet sich an eine andere
Stimmung — Kuratieren statt Aufräumen.

**Zu entscheiden sind drei Dinge, die oft verwechselt werden:**

| Frage | Anmerkung |
| --- | --- |
| Eigener Name und eigenes Fenster? | Dafür spricht alles. Kostet wenig, ändert nichts an der Technik. |
| Eigener Befehl (`lrms` statt `lrfc index`)? | Folgt aus dem Namen. Ein Alias genügt zunächst. |
| Eigenes Repository? | Das ist die teure Frage — und die einzige, die schwer rückgängig zu machen ist. |

**Empfehlung:** die ersten beiden ja, das dritte vorerst nein. Ein Repository
mit zwei Werkzeugen und gemeinsamem Kern kostet eine CI, ein
Veröffentlichungsritual und einen Dokumentationsbaum; zwei Repositorys kosten
alles doppelt, und der gemeinsame Kern — `catalog/db.py` mit dem
`mode=ro`/`immutable=1`-Rückfall, Sperrerkennung und Schemaprüfung — müsste
entweder dupliziert oder als eigenes Paket veröffentlicht werden. Für eine
Person ist das viel.

Die Trennung im Code besteht bereits (`index/` plus Wächtertest), und genau
deshalb ist ein späterer Schnitt billig: Das Paket lässt sich mit seiner
Historie herauslösen, wenn es so weit ist. Umgekehrt ist es teuer.

**Offen bleibt:** ob der Name treffend ist. *MetaSearch* beschreibt das Suchen
gut, unterschlägt aber das Erkennen von Dubletten und das Zusammenstellen neuer
Kataloge. Das ist kein Einwand — ein Name muss nicht alles abdecken —, aber es
sollte bewusst entschieden sein.

### Wie O-32 entschieden wurde
Am 15.09.2026: **LR-CompanionSuite**, ein Repository, zwei Werkzeuge. Der Name
kam von Andreas, nachdem zwei andere Vorschläge geprüft und verworfen waren —
„MasterSuite" kollidierte mit seinem eigenen `Masterkatalog`, und *Companion*
sagt genau, in welchem Verhältnis die Werkzeuge zu Lightroom stehen.

Umbenannt wurde **jetzt** und nicht später: Website und Spiegel standen, aber
es war noch nirgends etwas gepostet. Heute kostete der neue Name fast nichts;
in zwei Monaten hätte er alles gekostet, was an Auffindbarkeit aufgebaut war.

Auf Andreas' Wunsch bleibt das **alte GitLab-Repository unangetastet stehen**.
Das neue ist ein eigenes Projekt, kein umbenanntes.

Nicht entschieden, weil nicht nötig: ein zweites Repository. Die Trennung im
Code besteht (`metasearch/` plus Wächtertest), und damit bleibt der Schnitt
billig, wenn er je gewollt ist.

### O-33 · LR-MetaSearch in der Terminaloberfläche ✔ r23.0.0
r20.0.0 brachte das Fenster, nicht die Textoberfläche. Ausgeliefert als
`lrms tui` / `lrfc index tui` (und eine Kachel im Startbildschirm): vier
Reiter, in derselben Reihenfolge wie das Fenster — Suche, Bibliotheken,
Kuratieren, Export —, gebaut mit Textual, genau wie die eigene
Terminaloberfläche des Ordnerwerkzeugs.

Markierungen, gespeicherte Filter-Sets und Gruppen (O-35) wirken auf **die
aktuelle Suche**: markieren, unter einem Namen speichern, einer Gruppe
hinzufügen oder exportieren — ohne die Kriterien ein zweites Mal einzutippen.
Einlesen und Export laufen in einem eigenen Thread, wie überall sonst in
dieser Suite bei langen Arbeiten, damit die Oberfläche bedienbar bleibt,
während eine Bibliothek eingelesen wird.

Eine Lehre aus dem Bau: Eine einzelne Index-Verbindung lässt sich nicht
zwischen Hauptthread und Arbeitsthread teilen — SQLite verweigert das
absichtlich über Threads hinweg. Jeder Worker öffnet eine eigene Verbindung
zur selben Indexdatei und schließt sie danach, genau das Muster, das die
Worker des Fensters bereits nutzten; eine gemeinsame Verbindung wurde zuerst
versucht und scheiterte an jedem Test mit mehreren Threads, bis das gefunden
war.

### O-34 · LR-LinkRepair — ins Leere laufende Verknüpfungen richtigstellen ✔ r25.0.0
Von Andreas am 15.09.2026 vorgeschlagen, als drittes Werkzeug der Suite.

**Das Problem.** Ein Katalog merkt sich den Ort seiner Fotos als absoluten
Pfad. Wird ein Laufwerk umbenannt, ersetzt oder die Bibliothek verschoben,
zeigen diese Pfade ins Leere, und Lightroom meldet jedes Foto als fehlend. Von
Hand ist das je Ordner über *„Fehlenden Ordner suchen"* zu beheben — bei vielen
Bibliotheken auf einem Laufwerk ist das keine Arbeit, die ein Mensch tun
sollte.

**Was vorhanden ist.** Die Logik liegt bereits in
`metasearch/relink.py`: Sie sucht den wahren Ort im Ordner des Katalogs und
einigen darüber, mit den hinteren Teilen des behaupteten Pfades daran — und
nimmt einen Kandidaten erst an, wenn **sechs vom Katalog benannte Fotos dort
wirklich liegen**. Bisher wird sie nur auf *Kopien* angewandt, die das Werkzeug
selbst angelegt hat. Der Index von LR-MetaSearch weiß außerdem schon, welche
Bibliotheken auf welchem Laufwerk liegen — das ist genau die Auswahlliste, die
ein solches Werkzeug braucht.

**Was der Entwurf können muss:**

- **Ein Laufwerk wählen**, und darunter Verzeichnisse und einzelne
  Bibliotheken ein- oder abwählen. Voreinstellung: alles abgewählt, nichts
  passiert ohne ausdrückliche Auswahl.
- **Erst zeigen, dann tun.** Wie überall in dieser Suite: ein Plan, der nichts
  ändert — welcher Katalog zeigt wohin, wohin würde er zeigen, und auf wie
  vielen nachgewiesenen Fotos beruht das.
- **Nie ohne Beweis.** Kein Pfad wird geändert, weil er plausibel aussieht.
- **Zurücknehmbar.** Geändert wird genau eine Spalte in genau einer Tabelle
  (`AgLibraryRootFolder.absolutePath`); die alten Werte lassen sich
  aufschreiben und zurückschreiben. Das ist ein noch kleinerer Eingriff als der
  von LR-FolderCraft, und dieselbe Maschinerie — geprüfte Sicherung, Journal,
  Rücknahme — trägt ihn.

**Die Falle, die es kennen muss.** Am 15.09.2026 stellte sich heraus, dass
`G-DRIVE PROJECT` ein **Backup-Laufwerk** ist: Ein anderes Werkzeug legt dort
Sicherungen in einem dem Quelllaufwerk zugeordneten Verzeichnis ab. Ein
Backup-Katalog, der auf sein Quelllaufwerk zeigt, ist damit **nicht kaputt,
sondern richtig** — ihn auf die Sicherung umzubiegen wäre falsch und würde
stillschweigend dafür sorgen, dass jemand mit Sicherungskopien arbeitet statt
mit seinen Bildern.

Das Werkzeug muss diesen Fall also fragen und nicht raten:

| Lage | Was richtig ist |
| --- | --- |
| Die Bibliothek lebt hier, das Laufwerk wurde umbenannt | richtigstellen |
| Die Bibliothek ist eine Sicherung und zeigt auf ihre Quelle | **so lassen** |
| Die Quelle ist gerade nicht angeschlossen | so lassen, und das sagen |

Ein Laufwerk, das als Sicherungsziel dient, sollte sich als solches markieren
lassen — dann bleibt es in Ruhe.

**So umgesetzt in r25.0.0.** Befehlsname `lrlink`, mit den Unterbefehlen
`drives`, `mark-backup`/`--unmark`, `plan`, `apply`, `undo` und `gui`. Ein
Sicherungslaufwerk wird ausschließlich über die vom Menschen gesetzte
Markierung erkannt — nie über einen Fund im Verzeichnisnamen, denn genau das
wäre wieder Raten statt Wissen. Ein eigenes Fenster (keine bloße Kachel mit
Dialog): Laufwerk wählen, die Sicherungsmarkierung umschalten, den Plan in
einer Tabelle sehen, anwenden. Das Anwenden ist zugleich die erste Stelle in
der Suite, die einen *lebenden* Katalog schreibt statt einer Kopie — mit
derselben dreifachen Absicherung wie LR-FolderCraft: geprüfte Sicherung,
Journal vor jeder Aktion, `lrlink undo` danach.

### O-30 · Stichwörter schreiben — zurückgestellt
Ursprünglich der erste Wunsch, auf Andreas' Entscheidung hin **komplett
zurückgestellt**. Am 1. Januar 2027 kam der Wunsch zurück und
ist als eigenes Werkzeug gebaut, siehe O-50.

Der Grund, warum das eine eigene Überlegung verdient: Das Werkzeug ist heute
deshalb so sicher, weil es **keine Fotozeile anfasst** — es ändert
`AgLibraryFolder` und `AgLibraryFile.folder`, sonst nichts. Stichwörter hängen
über `AgLibraryKeywordImage` unmittelbar an den Bildern und brechen mit dieser
Zusage.

Falls es je aufgenommen wird, stehen zwei Wege offen: direkt im Katalog, mit der
vorhandenen Sicherheitsmaschinerie — oder ein Lightroom-Plugin über das Lua-SDK,
der von Adobe vorgesehene Weg, der aber eine zweite Sprache, einen zweiten
Installationsweg und die Beschränkung auf jeweils einen offenen Katalog
mitbringt. Die Ableitung selbst, also der schwierige Teil, wäre in beiden Fällen
dieselbe: Aus `2025.05.17 Andreas Vorreyer - Kathrin/` die Stichwörter
*Andreas Vorreyer* und *Kathrin* zu gewinnen, ist Musterarbeit, wie sie die
vorhandene Regel-Maschine bereits leistet.

## Kuratieren: Markierungen, gespeicherte Filter, Gruppen

Abgestimmt am **16.09.2026**. Andreas möchte die Kopie einer ganzen Bibliothek,
die gerade auf einem Ersatzlaufwerk liegt, ansehen, filtern und markieren, die
wichtigen Filter unter einem Namen aufbewahren, Fotos frei gruppieren und
später eine markierte Auswahl samt Entwicklungseinstellungen exportieren —
virtuelle Kopien eingeschlossen. Eine Suite-Startseite mit allen Werkzeugen war
ebenfalls gewünscht; sie besteht bereits (`suite/launcher.py`, seit r20.0.0)
und brauchte keine weitere Entscheidung.

Vier Fragen wurden gestellt und geklärt, bevor Code entstand — wie schon beim
Index selbst:

| Frage | Entscheidung |
| --- | --- |
| Wo lebt das Kuratieren? | **Innerhalb von LR-MetaSearch**, kein drittes Werkzeug. Die Begründung aus O-32 trägt weiter: ein Index, ein Wächtertest, ein Veröffentlichungsritual. |
| Was zuerst bauen? | **Datenbankschema und Kommandozeile**, so wie schon der Index selbst entstand (O-27: erst Kommandozeile, dann das Fenster). |
| Was ist eine „Gruppe"? | **Eine freie, eigene Gruppierung**, unabhängig von Lightroom-Stapeln oder -Sammlungen, sodass ein Foto in beliebig vielen Gruppen stehen und eine Gruppe mehrere Bibliotheken umfassen kann. |
| Wie mit KI-Bearbeitungen umgehen? | **Erst erforschen, noch nichts versprechen.** Siehe O-36. |

### O-35 · Kuratieren: Markierungen, gespeicherte Filter-Sets, freie Gruppen ✔ r21.0.0
Geliefert als drei neue Tabellen im Index (`marks`, `filter_sets`, `groups` /
`group_photos`) und das Modul, das darauf arbeitet, `metasearch/curation.py` —
lesend und schreibend, aber ausschließlich gegen die eigene Indexdatei, genau
wie `query.py` ausschließlich einen Katalog liest.

- **Markierungen** sind ein frei benanntes Etikett an einem Foto
  (`lrfc index mark --label pick ...`), ebenso entfernbar, und als
  Suchkriterium nutzbar (`--mark pick`) — genau wie ein Stichwort oder ein
  Kameramodell. `lrfc index marks` listet jedes Etikett mit der Zahl der Fotos,
  die es tragen.
- **Filter-Sets** bewahren einen `query.Filter` unter einem Namen
  (`lrfc index set-save NAME ...`), wieder ladbar mit `--set NAME` bei `find`
  oder `export`, statt die Kriterien erneut einzutippen. Als JSON
  serialisiert, weil der Filter eine flache Struktur aus Zeichenketten, Zahlen
  und kurzen Tupeln ist und kein eigenes Schema braucht.
- **Gruppen** sammeln Fotos unter einem Namen, unabhängig davon, aus welchem
  Katalog sie stammen (`lrfc index group-add NAME ...`), angelegt in dem
  Moment, in dem ihr zum ersten Mal etwas hinzugefügt wird.
- Alle drei speisen dieselbe Auswahl, die der Export bereits kennt (O-29):
  eine Gruppe, die Treffer eines gespeicherten Sets oder eine Markierung
  ergeben allesamt eine Liste von Index-Zeilen-IDs, und `subset.build()`
  unterscheidet nicht, welches der drei sie geliefert hat.

**Seither ausgeliefert:** Fenster und Terminaloberfläche zeigen Markierungen,
Sets und Gruppen inzwischen beide (O-33, r23.0.0). Eine benannte Gruppe oder
eine explizite ID erreicht jetzt außerdem direkt `find` und `export`
(r24.0.0) — `lrms export --group NAME --to DIR` ist der ganze Befehl, wo
vorher nur das Ausdrucken der Gruppen-IDs mit `group-show` und erneute
Eintippen half.

### O-36 · KI-Bearbeitungen von Lightroom ✔ r22.0.0 (ein erstes, sicheres Ergebnis)
Zusammen mit O-35 am 16.09.2026 aufgeworfen. Am 16.09.2026 an einem echten
`.lrcat-data`-Verzeichnis einer echten Bibliothek erforscht statt geraten —
genau die Vorsicht, die O-29s drei fehlgeschlagene Anläufe bereits gelehrt
hatten.

**Was `.lrcat-data` tatsächlich ist.** Eine **RocksDB**-Datenbank mit
**BlobDB**: `CURRENT`, `IDENTITY`, `LOCK`, `LOG`, `MANIFEST-*` und `OPTIONS-*`
sind RocksDBs eigene Dateinamen, und `OPTIONS-*` nennt die Engine ausdrücklich
(`rocksdb_version=10.6.2`). Ein paar kleine `.sst`-Dateien halten kurze
Indexeinträge; die großen `.blob`-Dateien — die, die dieses Verzeichnis ein
Vielfaches des Katalogs groß machen (O-29) — halten die eigentlichen Werte.
Das erklärt die Form des Verzeichnisses: wenige riesige Dateien statt vieler
kleiner.

**Ein Wächter-Schlüssel bindet den Speicher an seinen Katalog.** Eine winzige
`.sst`-Datei enthält genau einen Eintrag, unter dem Schlüssel
`rocksdbIntegrityId`, dessen Wert ein kleines JSON-Objekt ist, das den Pfad
des Katalogs, seinen Erstellungszeitpunkt und die Quellmaschine nennt. Das
bestätigt, was O-29 bereits aus Vorsicht annahm: Der Speicher ist keine
portable Metadatei, die sich nachträglich zuordnen ließe, und der Export tut
richtig daran, ihn weiterhin als opak zu behandeln — ganz oder gar nicht
kopiert.

**Die Foto-Schlüssel, gefunden — nicht geraten.** Jeder andere Schlüssel ist
ein 32-stelliger Digest. Keiner davon stimmt mit `Adobe_images.id_global` oder
einer anderen im Katalog direkt gehaltenen Kennung überein; eine systematische
Prüfung jeder UUID-förmigen Spalte im Schema blieb ergebnislos. Sie tauchen
aber auf, Byte für Byte an einer echten Bibliothek verifiziert: als
`MaskDigest`, eingebettet in `Adobe_imageDevelopSettings.text` — Lightrooms
eigene Lua-Tabellen-Serialisierung der Entwicklungseinstellungen, die der Scan
bereits liest und die bereits unverschlüsselt im Katalog liegt. Jeder
Maskeneintrag darin (`CorrectionMasks`) trägt im Klartext eine `MaskID`, einen
`MaskName` (von Lightroom oder dem Nutzer vergeben, z. B. *„Hintergrund 1"*,
*„Person 1"*), eine `MaskSubCategoryID` und eine `MaskSyncID`, neben dem
`MaskDigest`, der der eigentliche Schlüssel in `.lrcat-data` ist.

**Was das ermöglicht, ohne `.lrcat-data` überhaupt anzurühren.** Ob ein Foto
irgendeine lokale Korrekturmaske trägt, und insbesondere eine KI-basierte
(Himmel oder Motiv auswählen, Denoise), ist ein einfacher Bool'scher Wert, den
Lightroom bereits je Foto pflegt: `Adobe_imageDevelopSettings.hasMasks` /
`hasAIMasks`. Ausgeliefert als **`--has-ai-masks`** und **`--has-masks`** bei
`find` und `export`, dazu eine Zählung in `status` — genauso sicher gelesen
wie jede andere Spalte in diesem Projekt, nichts geraten, nichts geöffnet, was
nicht schon verstanden war.

**Was bewusst weiterhin nicht versucht wird.** Die Masken-*Rasterdaten* und
ihre Geometrie, innerhalb der `.blob`-Dateien selbst. Ihre interne Kodierung
bleibt vollständig unbestimmt — vermutlich ein proprietäres, sich wandelndes
Format ohne veröffentlichtes Schema —, und zu rekonstruieren, was eine Maske
tatsächlich abdeckt, hieße, genau dieses Risiko einzugehen. Zu erkennen,
*dass* ein Foto so bearbeitet wurde, und *wie die Maske heißt*, brauchte
nichts davon; die Maske selbst zurückzugewinnen bräuchte es weiterhin, und
bleibt außerhalb des Umfangs.

### O-37 · Auswählen statt tippen ✔ r28.0.0
Aufgebracht am 17. September 2026 bei der Übergabe des Projekts an einen neuen
Assistenten. Die ursprüngliche Anforderung:

> Ich würde mir hier für die Suchfelder Listen wünschen, in denen man eine in
> den ausgewählten Bibliotheken bzw. Dateinamen und Pfadangaben steckende
> Information (gerne mit Anzahl der Vorkommnisse) angezeigt bekommt und über
> Checkboxen auswählen könnte. Für Exif-Informationen und Stichwörter in der
> Lightroom-Bibliothek gilt das gleichermaßen, wobei ein Teil schon vorhanden
> ist.

Geliefert als `metasearch/facets.py` und ein „…“-Knopf neben jedem Kriterium.
Achtzehn Felder stehen zur Auswahl: Stichwort, Markierung, Kamera, Objektiv,
Bibliothek, Laufwerk, Dateiendung, Format, ganzer Ordner, Ordnername, Teil
eines Dateinamens, Jahr, Monat, Sterne, Farbmarkierung, ISO, Brennweite und
Blende. Dieselben Listen erreichen die Kommandozeile als `lrms values FELD`
und `--is FELD=WERT`, die Terminaloberfläche als Bildschirm „Werte“.

Drei Entscheidungen, die es wert sind, festgehalten zu werden:

**Live gezählt, und nie gegen sich selbst.** Jede Liste wird unter allen
*übrigen* gesetzten Kriterien gezählt, antwortet also für die Suche, die
gerade entsteht. Die eigene Auswahl eines Feldes bleibt bei dessen eigener
Zählung außen vor — sonst lautete die Antwort „wie viele der gewählten Kameras
sind die gewählten Kameras“, jede andere Kamera stünde auf null, und der
gewählte Wert ließe sich nicht mehr mit dem vergleichen, wogegen er gewählt
wurde. Ein gewählter Wert bleibt auch bei null in der Liste, sonst könnte das
Ankreuzen ihn verschwinden lassen und niemand könnte ihn wieder abwählen.

**Ein Feld, zwei ehrliche Bedeutungen.** Ein aus der Liste gewählter Wert wird
exakt verglichen, denn er stammt aus dem Index. Getippter Text bleibt ein
„enthält“, denn niemand weiß, wie Lightroom eine Kamera geschrieben hat. Wer
in ein Feld tippt, verwirft damit, was eine Liste hineingeschrieben hatte —
`textEdited` sagt, dass ein Mensch es war, wo `textChanged` auch auslöst, wenn
das Fenster das Feld selbst füllt.

**Am echten Index geprüft, bevor es eine Oberfläche gab.** 40.104 Fotos, 9
Bibliotheken: Die langsamste Liste (die Bestandteile der Dateinamen, die
errechnet und nicht gruppiert werden) braucht 55 ms, jede andere unter 15. Die
ISO-Liste zeigte dabei Stufen ohne einen einzigen Treffer — genau das Gegenteil
der Zusage, die die Zahlen geben sollen; sie entfallen jetzt.

### O-38 · Was nur ein erneutes Einlesen des Katalogs beantworten kann ✔ r29.0.0
Zusammen mit O-37 aufgebracht und bewusst zurückgestellt, damit der Index
**einmal** neu aufgebaut wird statt zweimal. Alle drei wurden in einem echten
Katalog nachgewiesen (Masterkatalog, 51.496 Fotos, an einer Sicherungskopie
nur lesend geprüft), bevor sie zugesagt wurden:

- **Flags.** `Adobe_images.pick`: −1 abgelehnt, 0 unmarkiert, 1 markiert. In
  jener Bibliothek sind 33.182 Fotos abgelehnt — womit „Abgelehnte ausblenden“
  dort die wirksamste Art ist, eine Suche zu verkleinern.
- **Bearbeitet oder nicht.** Nicht `hasDevelopAdjustments`, das für alle 51.496
  Zeilen `NULL` ist und die naheliegende falsche Wahl gewesen wäre, sondern
  `Adobe_imageDevelopSettings.hasDevelopAdjustmentsEx`: 1 für bearbeitet
  (36.140), −1 für unbearbeitet (15.356). Gegengeprüft statt angenommen — jedes
  Foto mit Maske, Retusche oder Beschnitt liegt auf der Seite der 1.
- **Die Stichworthierarchie.** `AgLibraryKeyword.parent`/`genealogy`. Vorab
  wissenswert: In jener Bibliothek ist die Hierarchie *flach* — 576 von 577
  Stichwörtern hängen direkt unter der einen Wurzel, keines tiefer. Ein Baum
  sähe genauso aus wie die heutige Liste, bis Stichwörter verschachtelt werden.

Beide neuen Spalten müssen **ohne** erzwungenen Neuaufbau in den Index kommen:
Ein Index, der bei angeschlossenen Platten entstanden ist, ist der ganze Sinn
des Werkzeugs, und ihn wegen zweier Spalten zu verwerfen wäre der falsche
Tausch. Stattdessen sollte jeder Katalog festhalten, auf welchem Stand er
eingelesen wurde, damit die Oberfläche sagen kann „diese Bibliothek wurde
gelesen, bevor es Flags gab“, statt jedes Foto stillschweigend als unmarkiert
zu zählen.

**In r29.0.0 geliefert**, alle drei, als `pick`, `edited` und
`photo_keywords.path`, dazu `catalogs.detail` als Festhalten dessen, wofür
jede Bibliothek gelesen wurde. `store.DETAIL` wird angehoben, sobald eine
Revision Neues aus dem Katalog liest; `Index.read_before` beantwortet, welche
Bibliotheken zurückliegen, und Fenster, Terminal und `lrms status` sagen es
jeweils, statt eine Null zu zeigen, die wie eine Antwort aussieht.

Zwei Dinge, die das Bauen gelehrt hat:

**Null ist nicht Nullkommanichts.** Ein Foto, dessen Katalog früher gelesen
wurde, passt auf gar kein Flag — nicht auf „unmarkiert“. Genau dieser
Unterschied erlaubt es, den Index zu behalten statt ihn neu zu bauen, und er
wird von der `in`-Klausel selbst durchgesetzt, die null nie erfüllt.

**Ein Ast zählt Fotos, keine Stichwörter.** Die Zahl neben `Natur` im Baum muss
das sein, was die Wahl von `Natur` findet. Die Kinder aufzuaddieren ergäbe
zwei, wo ein Foto sowohl `Natur|Tiere|Vogel` als auch `Natur|Pflanzen|Eiche`
trägt — deshalb wird über Fotos gezählt.

Die Hierarchie entsteht durch Verfolgen des `parent` jedes Stichworts, nicht
aus `genealogy`, das IDs enthält, die ohnehin erst aufgelöst werden müssten;
die namenlose Wurzel, unter die Lightroom alles hängt, bleibt aus dem Pfad
heraus — sie ist ein Behälter, kein Stichwort.

### O-39 · Den Index aktuell halten, und eine Sprache, die sich merkt ✔ r30.0.0
Aufgebracht am 17. September 2026, beim Lesen des Rats von r29.0.0, erneut
einzulesen:

> Kann man den Index auf Knopfdruck updaten oder gar optional neu erstellen
> lassen? Diese Funktion habe ich nicht gefunden. Außerdem wäre es schön, wenn
> wir Deutsch als Hauptsprache einstellen könnten.

Beides gab es nicht. Das Fenster konnte einen *Ordner* einlesen oder die im
Profil gemerkten Ordner — eine Bibliothek aber, die im Index steht und deren
Ordner in keinem Profil vermerkt ist, ließ sich gar nicht auffrischen, obwohl
der Index genau weiß, wo sie liegt. Ein Neuanfang wurde überhaupt nicht
angeboten.

**Was die Suche danach zutage förderte.** Erneutes Einlesen löschte jede
Markierung und Gruppenzugehörigkeit der Bibliothek. `marks` und `group_photos`
hängen an den Zeilennummern des Index, ein erneutes Lesen ersetzt die
Fotozeilen, und die Fremdschlüssel rissen die Kuratierung mit — zurück blieb
die Gruppe als leere Hülle mit unverändertem Namen. So war es seit r21.0.0, und
es war niemandem aufgefallen, weil man selten neu einliest. Einen
„Aktualisieren“-Knopf auszuliefern, ohne das zuerst zu reparieren, hieße einen
Knopf auszuliefern, der stillschweigend fremde Arbeit vernichtet.

Die Lösung ist `id_global` des Fotos: Lightroom führt es, und ein erneutes
Einlesen ändert es nicht. Die Kuratierung wird dagegen notiert, bevor die Fotos
verschwinden, und wieder angeheftet, sobald sie zurück sind. Was sich nicht
zuordnen lässt, bleibt liegen, statt verworfen zu werden — ein Laufwerk, das
heute im Schrank liegt, steckt morgen vielleicht wieder, und die Markierungen
inzwischen wegzuwerfen wäre die einzige unumkehrbare Handlung in einem
Werkzeug, das nur liest.

**Vier Wege, ihn aktuell zu halten**, bewusst unterschieden, keiner davon nach
einem Ordner fragend:

| | Was es tut | Was es kostet |
| --- | --- | --- |
| Alles auffrischen | Liest jede bekannte Bibliothek erneut | nichts |
| Nur Veraltete nachholen | Nur die hinter dem aktuellen Lesestand | nichts |
| Neu aufbauen | Leert den Index, liest jede bekannte Bibliothek neu | Eine Bibliothek ohne angeschlossenes Laufwerk fällt heraus, bis sie erneut eingelesen wird |
| Alles verwerfen | Leert ihn vollständig | Auch Markierungen, Gruppen und gespeicherte Suchen; nicht umkehrbar |

**Die Sprache.** Eine Einstellungsdatei, die die ganze Suite liest — drei
Fenster, zwei Terminaloberflächen, vier Kommandozeilen. Vorher begann jede von
ihnen auf Englisch und bot einen Umschalter, der bis zum Schließen hielt; das
ist keine Einstellung, sondern eine Pflichtübung. Einmal aus der
Rechnereinstellung geraten, bevor jemand gewählt hat — und auf macOS heißt das,
`~/Library/Preferences/.GlobalPreferences.plist` zu lesen: Die Shell meldete
`LANG=C.UTF-8` und `locale.getdefaultlocale()` meldete `en_US` auf einem
Rechner, dessen Systemeinstellungen und jede andere Anwendung darauf deutsch
sind. Eine grafische Anwendung bekommt gar kein `LANG`.

### O-40 · Ein Katalog statt vieler ✔ r31.0.0, korrigiert in r35.0.0
Andreas, als er je Bibliothek eine verkleinerte Kopie bekam: Ließen die sich
nicht zu einem Katalog zusammenlegen, damit Lightroom eines zu öffnen hat
statt mehrerer zum Von-Hand-Importieren? Sie lassen sich — als **optionaler
letzter Schritt** des Exports. Es ist das Riskanteste, was dieses Projekt tut:
Zeilen aus einem Katalog in einen anderen verpflanzt, und es fasst
ausschließlich Kopien an, die der Export selbst angelegt hat. Jede ID wandert
in ihren eigenen hohen Bereich, auch die der Basis, sodass eine
Referenzspalte, von der dieser Code nichts weiß, ins Leere führt statt
irgendwohin. Der Äquivalenztest in `tests/test_merge.py` macht aus der
benannten Spaltenliste eine gemessene statt einer geratenen.

**Maskendaten sind das Einzige, was sich nicht vereinen lässt.**
`.lrcat-data` ist ein RocksDB-Speicher; zwei davon in einem Verzeichnis sind
kein Speicher. Einer kommt ganz mit — der größte —, und wo mehr als eine
Bibliothek einen hat, verweigert das Zusammenführen, statt einen Katalog
herauszugeben, der sich öffnet und den Rest stillschweigend verloren hat.

**Was r35.0.0 korrigiert hat.** Diese Verweigerung war richtig und unsichtbar.
Sie landete im Export-Protokoll, und das Fenster sagte anschließend „Export
fertig“ — also kreuzte Andreas den Schritt an, exportierte über vier
Bibliotheken, die alle Maskendaten mitführen, und bekam vier Kopien ohne jede
Erklärung. Das Fenster sagt jetzt deutlich, dass nicht zusammengeführt wurde,
sagt warum, und fragt im Maskenfall — der einzigen Verweigerung, die sich
überstimmen lässt — nach, ob trotzdem zusammengeführt werden soll: mit Namen,
Kosten und Datenmenge. Ein Ja nimmt den letzten Schritt auf den bereits
geschriebenen Kopien noch einmal, ohne den Export zu wiederholen. Die
Kommandozeile hatte `--accept-mask-loss` schon und weist nun darauf hin, wenn
sie verweigert.

**r42.0.0: nicht verloren, neu berechnet.** Die zurückbleibenden Maskendaten
sind nicht endgültig weg. Lightroom Classic berechnet eine KI-Maske aus den
Entwicklungseinstellungen neu, die weiterhin sagen, was die Maske ist:
*KI-Einstellungen aktualisieren* (⌥⌘U / Strg+Alt+U), für ein einzelnes Foto
oder eine ganze Auswahl in der Rasteransicht. Andreas hat es gefunden und am
19.09.2026 an einem zusammengeführten Katalog bestätigt. Das Fenster zeigt die
Schritte, sobald ein Zusammenführen Maskendaten zurückgelassen hat, und
jederzeit unter *Aktionen*; die Kommandozeile gibt sie aus. Außerdem liegen die
verkleinerten Kopien jetzt in einem eigenen Unterordner,
`Auswahl-Bibliotheken/`, sodass im Exportordner liegt, was man öffnet, und
nicht alles, woraus es entstand.

### O-41 · Welche Bibliotheken zurückliegen, und sie hochziehen ✔ r32.0.0
Andreas' eigener Entwurf, aufgebracht am 18. September 2026, nachdem r31.0.0
ein Zusammenführen über Lightroom-Versionen hinweg verweigern musste:

> Ein separates Tool in der Suite. Dieses Tool checkt alle Bibliotheken eines
> Laufwerks, öffnet diese nacheinander in Lightroom, wenn veraltet, und gibt
> dem Bediener die Möglichkeit, diese zu aktualisieren. Und im Tool
> LR-MetaSearch könnten wir dies als eigenen Punkt nach Auswahl der Quellen
> einbauen.

Geliefert als **LR-CheckVersion** (`lrcheck`), das vierte Werkzeug der Suite,
mit gleichnamigem Reiter in LR-MetaSearch.

**Warum das mehr ist als Ordnung.** Lightroom aktualisiert einen Katalog beim
ersten Öffnen und legt eine neue Datei neben die alte; eine seither nicht
geöffnete Bibliothek bleibt, wo sie war. Andreas' neun standen auf drei
Ständen (1400000, 1500000, 1504001). Zwei Kataloge auf verschiedenen Ständen
lassen sich nicht zusammenführen, denn Spalten werden über den Namen
zugeordnet, und was ein neueres Schema hat und ein älteres nicht, verschwände
stillschweigend — und zwar nur für die Fotos der falschen Seite.

**Der Referenzstand wird abgeleitet, nicht erfragt.** Der höchste vorhandene
ist der, den Lightroom heute schreibt; es muss also nichts geöffnet werden, um
ihn zu kennen, und nach einem Lightroom-Update hebt ihn das erste geöffnete
Katalog von selbst. Der ursprüngliche Vorschlag, dafür eigens eine Bibliothek
zu öffnen, erwies sich als überflüssig.

**Zwei Zugänge, weil die beiden Aufrufer Verschiedenes wissen.** Aus
LR-MetaSearch kennt der Index jede Bibliothek, ihr Laufwerk und ihre
Statistik — die Antwort kommt sofort, und kein Katalog wird geöffnet.
`lrcheck` auf ein Laufwerk gerichtet liest die Kataloge, wo sie liegen; das
dauert länger und findet Bibliotheken, die der Index nie gesehen hat.

**Was es berichtet**, über den Stand hinaus: Fotos, Ordner, virtuelle Kopien,
markiert / abgelehnt / unmarkiert, bearbeitet, Sterne 0 bis 5,
Farbmarkierungen — und ob das Laufwerk angeschlossen ist, ob Lightroom den
Katalog geöffnet hat, ob ein Write-Ahead-Log daneben Änderungen enthält, die
die Katalogdatei noch nicht hat (eine dann gezogene Kopie entbehrt
stillschweigend des zuletzt Getanen), und wie viele Maskendaten danebenliegen.
Noch nicht gelesene Flags werden als *unbekannt* gemeldet, nie als null.

**Was es bewusst nicht tut.** Lightroom Classic hat kein
AppleScript-Wörterbuch — kein `OSAScriptingDefinition` in seiner Info.plist,
es beantwortet nur die Standardbefehle jeder macOS-Anwendung — und sein
Lua-SDK kann weder einen Katalog aktualisieren noch einen anderen
importieren. Der Aktualisierungsdialog ließe sich nur beantworten, indem man
die Oberfläche fernsteuert und einen Knopf nach seiner Position sucht. Das
bricht beim nächsten Lightroom-Update, es bricht unbemerkt, und es bricht an
der echten Bibliothek eines Menschen. Also öffnet das Werkzeug den Katalog und
hört dort auf; die Frage beantwortet der Mensch.

### O-45 · Auswahl nach dem, was mit einem Foto gemacht wurde ✔ r41.0.0
Andreas, 19.09.2026: Bearbeitungspunkte als Auswahlkriterium, vor allem
KI-Masken und Masken. O-36 hatte schon *ob* ein Foto eine KI-Maske trägt als
Schalter auf die Kommandozeile gebracht; das Fenster bot nichts, und *welche*
Art, sagte nichts.

**Geliefert** als zwei Wertelisten im Such-Reiter, *Masken* und
*Bearbeitungen*, mit denselben Zahlen, Häkchen und „gezählt unter den übrigen
Kriterien“ wie jede andere Liste, und als `--is mask=…` / `--is edit=…` auf der
Kommandozeile. Masken: KI Motiv, Himmel, Hintergrund, Person, Objekt,
Landschaft, Pinsel, linearer und radialer Verlauf, andere — und *keine Maske*,
die Antwort auf „was kann beim Zusammenführen nicht verloren gehen?“.
Bearbeitungen: retuschiert, beschnitten, Schwarzweiß, Punktfarbe, HDR.

**Aus den Entwicklungseinstellungen gelesen, nie aus `.lrcat-data`.** Was
`MaskSubType` und `MaskSubCategoryID` bedeuten, wurde an Andreas' neun
Bibliotheken ermittelt — mit den Namen, die Lightroom seinen eigenen Masken
gibt, als Beleg, nie als Regel. Zweierlei konnten nur die echten Daten sagen:
Die Felder stehen alphabetisch, der Untertyp einer Maske also *vor* ihrem
`What` (der erste Wurf las dahinter und legte alle 85 KI-Masken unter
„sonstige“); und `hasRetouch` ist eine Folge von Kennzeichen, kein Ja/Nein.
`hasLensBlur` existiert, war aber in jeder Bibliothek null und wird deshalb
erst angeboten, wenn es jemand benutzt hat.

**Noch offen.** Der Export könnte damit *vor* dem Lauf warnen, welche Fotos
beim Zusammenführen ihre KI-Masken verlören, statt danach — siehe O-43.

## Ideen, keine Zusagen

### O-15 · GUI ✔
Abgeschlossen in r3.0.0: ein Qt-Frontend mit allen Einstellungen,
Entscheidungen je Ordner, nativer Zielordnerauswahl und Fortschrittsbalken.
In r18.0.0 in Reiter gegliedert, nachdem sich zeigte, dass die Einstellungen
in ein Fenster nicht mehr hineinpassen.
`textual serve` bliebe ein günstiger Weg, die Textoberfläche aus der Ferne zu
bedienen, falls das je gewünscht ist.

### O-16 · Weitere Gruppierungskriterien ✔ (teilweise)
Unter einer Nummer steckten zwei verschiedene Dinge; beide sind nun erledigt:

**Fotos danach finden** — LR-MetaSearch bietet seit r28.0.0 ISO-Bereich,
Brennweitenbereich, Blende, Bewertung, Farbmarkierung, Flag, Bearbeitungsstand,
Stichwortpfad sowie Ordner- und Namensfragmente als Listen der tatsächlich
vorkommenden Werte an, jeweils mit Anzahl, zum Ankreuzen statt zum Tippen.

**Ordner danach sortieren** — LR-FolderCraft kennt seit r34.0.0 `{rating}`,
`{label}`, `{iso}` und `{focal}`, sodass sich `{yyyy}/{rating}` oder
`{iso}/{camera_slug}` bauen lassen. Die Bereiche sind dieselbe Tabelle, nach
der LR-MetaSearch sucht (`bands.py`) — eine nach `ISO 800-1599` sortierte
Bibliothek muss bei der Suche nach `800-1599` genau diesen Ordner finden.

Bewusst offen bleiben: **GPS-Ort** bräuchte eine Reverse-Geocoding-Quelle und
machte das Werkzeug von einem Dienst abhängig; **Importsitzung** steht zwar im
Katalog, sagt aber nach der ersten Umsortierung wenig; **Teilmuster von
`{orig_folder}`** warten auf einen echten Bedarf.

### O-17 · Undo-Historie / mehrere Journale ✔
Erledigt in r20.0.0. `lrfc history KATALOG` listet jeden neben einem Katalog
vermerkten Lauf auf, den neuesten zuerst, mit Struktur, Ordner und dem
zugehörigen `lrfc undo`-Befehl; das Fenster zeigt dieselbe Liste. Ein
unterbrochener Lauf ist in beiden markiert. Wie O-8 in r34.0.0 bestätigt —
gebaut, aber nie abgehakt.

### O-18 · Katalog-Gesundheitsbericht ✔
Erledigt in r34.0.0 — in LR-CheckVersion statt als `lrfc doctor`: Das ist das
Werkzeug, das ohnehin jede Bibliothek eines Laufwerks abgeht, und ein Bericht
je Sammlung ist mehr wert als einer je Katalog. Sieben Prüfungen:
Stammordner, die gar nicht erreichbar sind, Dateien nicht am verzeichneten Ort
(diese beiden fragen die Festplatte), Fotos ohne Ordner im Katalog, doppelte
Namen innerhalb eines Ordners, Aufnahmezeiten in der Zukunft, Fotos ganz ohne
Aufnahmezeit und Ordner ohne Fotos.

Ein Laufwerk im Schrank wird von verlorenen Dateien unterschieden — und das
musste es: An Andreas' neun Bibliotheken meldete die Prüfung zuerst 14.103
fehlende Dateien in einer davon, während der Katalog schlicht
`/Volumes/LR_Andy/` nennt und `/Volumes/Extreme Pro/` eingehängt ist. Wahr und
nutzlos: Die Antwort lautet „Laufwerk anschließen“, und eine fünfstellige Zahl
verlorener Fotos begräbt sie.

Zahlen, keine Listen: „Stimmt etwas nicht, und wie viel?“ gehört hierher,
„welche Fotos genau?“ gehört in LR-MetaSearch. Auf Anforderung statt immer
(`lrcheck report --health`, ein Kästchen im Fenster und im CheckVersion-Reiter
von LR-MetaSearch), denn die erste Prüfung geht ans Dateisystem, und ein
Schrank voller Bibliotheken ließe warten. Was das Schema nicht beantworten
kann, zählt als unbeantwortet, nicht als null.

### O-19 · Vorlagen teilen ✔
Erledigt in r34.0.0. `lrfc profiles --export NAME --to DATEI` und
`--import DATEI [--as NAME]`, dazu **Exportieren…** und **Importieren…** neben
der Profilliste in beiden Fenstern — für die Profile von LR-FolderCraft ebenso
wie für die Suchprofile von LR-MetaSearch. Ein Profil war immer schon eine
JSON-Datei; was fehlte, war der Weg aus dem Ordner heraus, in dem das Werkzeug
sie ablegt — auf jeder Plattform woanders.

Ein Import ersetzt ein gleichnamiges Profil nie ungefragt. Die Datei nennt die
Revision, die sie geschrieben hat, und trägt eine Kennung, sodass eine
JSON-Datei, die kein Profil ist, abgewiesen statt zu einem leeren Profil
verarbeitet wird — einfaches JSON schreibt die halbe Welt. Mit auf die Reise
geht die Arbeitsweise, nie die Bibliothek: Katalog, Zielordner und die
Entscheidungen je Ordner bleiben zurück, denn eine Ordner-ID bedeutet in einem
Katalog etwas anderes als im nächsten.

Eine geteilte Strukturensammlung im Netz ist etwas anderes und nach wie vor
nicht mehr als eine Idee.

### O-42 · Der Ort des Index, aus dem Fenster heraus ✔ r46.0.0
Von Andreas am 18. September 2026 aufgeworfen, als er fragte, wo der Index
liegt. Das Sehen war seit r39.0.0 erledigt; das Ändern brauchte eine
Kommandozeile, die niemand hat, der die Suite über eine Kachel öffnet.

**Geliefert** als *Ort ändern …* und *Standardort* im Reiter Bibliotheken und
als `lrms location`, in den Einstellungen für die ganze Suite gemerkt.

**Was eine bloße Einstellung zerstört hätte.** Der Index ist nicht nur ein
Zwischenspeicher: Markierungen, Gruppen und gespeicherte Suchen gibt es nur
dort. Er wird deshalb kopiert und geprüft, und die alte Datei bleibt liegen. Ein
Ort, der fehlt, weil sein Laufwerk im Schrank liegt, wird gemeldet und nie mit
einem leeren Index gefüllt. Ein offenes Fenster behält den Index, mit dem es
gestartet ist, denn die IDs seiner Treffer meinen in einem anderen Index andere
Fotos. Und `scripts/move_mac.py` packt den Index von dort ein, wo er liegt.

**Nebenbei gefunden:** `lrms gui --index PFAD` war dokumentiert und wirkungslos.

### O-43 · In Gruppen exportieren, damit keine Maskendaten verloren gehen
Beim Zusammenführen kann nur der `.lrcat-data`-Speicher einer Bibliothek
mitkommen (siehe O-40). Seit r38.0.0 ist es der, den die zusammengeführten
Fotos wirklich brauchen — womit der Verlust im Regelfall entfällt. Haben
jedoch zwei Bibliotheken maskierte Fotos in derselben Auswahl, verliert eine
davon weiterhin. Der Export könnte stattdessen anbieten, **je Gruppe einen
zusammengeführten Katalog** zu schreiben, wobei jede Gruppe Masken nur einer
Bibliothek enthält: Dann geht nichts verloren, und Lightroom bekommt eine
Handvoll Kataloge statt eines. **Als Nächstes:** entscheiden, ob das besser
ist als die ehrliche Rückfrage von heute — es tauscht eine Entscheidung gegen
mehrere Dateien.

**Seit r42.0.0 kaum noch nötig.** Andreas hat am 19.09.2026 herausgefunden,
dass Lightroom Classic fehlende KI-Masken neu berechnet — *KI-Einstellungen
aktualisieren*, ⌥⌘U, für ein Foto oder eine ganze Auswahl —, und es an einem
zusammengeführten Katalog bestätigt. Was beim Zusammenführen zurückbleibt, ist
damit Arbeit für Lightroom und kein Verlust, und das Fenster sagt direkt nach
dem Zusammenführen, wie. Gruppierte Exporte sparten nur noch diesen Schritt;
der Punkt bleibt stehen für den Fall einer Sammlung, bei der das Neuberechnen
langsam ist oder nicht gewünscht.

### O-44 · Lightrooms Vorschauen bleiben beim „Ersetzen“ liegen ✔ r47.0.0
Ersetzen entfernte den Katalog, sein `.lrcat-data` und die beiden
Journal-Begleiter. Hatte Lightroom den Katalog einmal geöffnet, blieben
`<Name> Previews.lrdata`, `<Name> Helper.lrdata` und manchmal `<Name> Smart
Previews.lrdata` daneben liegen und gehörten zu einem Katalog, den es nicht
mehr gab.

**Geliefert:** Der Dialog nennt sie mit ihrer Größe und bietet ein Häkchen an,
sie mitzulöschen; es ist nicht gesetzt. Auf der Kommandozeile nennt
`--overwrite` sie, und `--overwrite-previews` entfernt sie.

**Nebenbei gefunden:** „Ersetzen“ fragte nie, ob Lightroom genau diesen Katalog
geöffnet hat. Jetzt verweigert es, solange die `.lock`-Datei da ist, und zwar
bevor die erste Datei angefasst wird.

### O-48 · Eine Sache dort erreichen, wo sie angezeigt wird ✔ r43.0.0
Andreas, 20. September 2026, nach einem Tag Benutzung: Eine Kachel im
Startbildschirm soll ihr Werkzeug starten, wenn man die Kachel anklickt, nicht
nur ihren Knopf; ein Rechtsklick auf eine Bibliothek soll sie in Lightroom
öffnen; ein Rechtsklick auf einen Ordner ein Fenster dort; und ein fertiger
Export soll anbieten, die Einstellungen zu behalten, die ihn erzeugt haben.
Vier Wünsche derselben Gestalt — die Oberfläche kannte den Pfad und ließ ihn
von einer Zeile ablesen und anderswo eintippen.

**Geliefert.** Die ganze Kachel ist anklickbar und sagt das mit dem
Mauszeiger. Ein gemeinsames Modul (`gui/menus.py`, über dem Qt-freien
`reveal.py`) legt *In Lightroom öffnen*, *Im Finder/Explorer zeigen* und
*Pfad kopieren* auf sechs Listen in drei Fenstern; eine Bibliothek, deren
Laufwerk im Schrank liegt, sagt das, statt zu scheitern. Nach einem Export —
und dessen Zusammenführung, falls verlangt — bietet LR-MetaSearch an, die
Einstellungen zu behalten: in die gewählte Vorlage, wenn sie sich geändert
hat, als neue, wenn keine gewählt ist, und stillschweigend gar nicht, wenn
sich nichts geändert hat.

**Es funktionierte bis r44.0.1 überhaupt nicht.** Das Menü-Objekt wurde
eingesammelt, sobald das jeweilige Fenster fertig gebaut war, denn PySide hält
eine an ein Signal gebundene Methode nur schwach — eine Revision lang tat also
jeder Rechtsklick nirgends etwas. Und ein Fenster blieb ganz außen vor: O-47.

### O-49 · Ein eigenes Fensterdesign ✔ r44.0.0
Andreas, 20. September 2026: „Könnte man auf ein auf leichten Türkistönen
basierendes Fensterdesign umstellen? Vielleicht sogar einstellbare
Farbschemata?“

**Geliefert** als sieben Schemata unter *Aktionen → Farben*, eine Wahl für die
ganze Suite, neben der Sprache gemerkt und im Terminal mit
`lrcs --colours <name>` setzbar — das ist der Weg zurück, wenn ein Fenster in
Farben zurückbleibt, die niemand lesen kann. Türkis dunkel ist voreingestellt,
denn die Suite steht neben Lightroom, und ein helles Fenster neben einem
dunklen ist eine Lampe im Augenwinkel. Die Farben sind Daten in `colours.py`,
ohne Qt darin; allein `gui/theme.py` macht daraus eine Palette, und ein Test
hält diese Linie. Der Kontrast jedes Schemas wird von einem Test geprüft, nicht
vom Auge.

**Was das Lernen kostete:** Ein Anwendungs-Stylesheet lässt Qt jedes
Ankreuzfeld selbst zeichnen, und ohne eigene Regel ist das ein bloßer Haken
ohne Kasten — eine nicht angehakte Zeile zeigt gar nichts, r40.0.x durch eine
andere Tür. Das Farbschema zeichnet sie jetzt bewusst. Siehe auch O-46, den
Teil des Wunsches, der nicht gebaut wurde.

### O-46 · Ein Farbschema je Profil, nicht nur je Suite
r44.0.0 macht das Schema zu einer Einstellung für die ganze Suite — so hat
Andreas es auf Nachfrage gewählt. Sein Grund, überhaupt Schemata zu wollen,
war aber: „So wäre dann für unterschiedliche Anwendungen ein unterschiedliches
Farbsetting verwendbar." Und eine *Suchvorlage* ist hier genau das, was eine
unterschiedliche Anwendung ausmacht: „lila" ist eine Arbeitsweise, eine
Dublettensuche eine andere. Ein Schema an eine Vorlage zu hängen hieße, dass
das Laden einer Vorlage die Fensterfarbe ändert — ein starkes und nützliches
Signal dafür, welche Arbeitsweise geladen ist, und ein irritierendes, wenn es
unangekündigt geschieht. **Als Nächstes:** falls gewünscht, ein optionales
Feld `colours` an der Suchvorlage, leer bedeutet *Fenster lassen, wie es ist* —
nie ein verpflichtendes, sonst zöge jede alte Vorlage die Suite auf das
zurück, was beim Speichern gerade voreingestellt war.

### O-47 · LR-FolderCrafts Fenster hat einen Rechtsklick ✔ r45.0.0
Andreas bat um einen Rechtsklick „an allen Stellen, an denen Bibliotheken
angezeigt werden“. r43.0.0 gab ihn drei Fenstern und ließ ausgerechnet das aus,
das zuerst da war; die Dokumentationsprüfung in r44.1.0 fand die Lücke.

**Geliefert** am Katalogfeld (in Lightroom öffnen, zeigen, Pfad kopieren) und
an der Ordnertabelle, deren Zeilen mit dem echten Pfad auf der Platte antworten.

**Was das bloße Einhängen zerstört hätte:** Ein Textfeld hat ein eigenes Menü,
und es zu ersetzen nimmt genau dem Feld das Einfügen, in das man einen Pfad
einfügt. Die Einträge folgen deshalb auf dieses Menü. *In Lightroom öffnen* ist
grau, solange ein Hintergrund-Thread arbeitet, denn ein Lauf schreibt womöglich
gerade in diesen Katalog. Und das Menü fragt sein Fenster jetzt jedes Mal nach
der Sprache; vorher behielt es die, in der das Fenster geöffnet wurde.

**Bleibt, wie es ist:** Die eigenen Einträge des Feldes (Undo, Cut, Paste …)
stammen von Qt und sind in der deutschen Oberfläche weiterhin englisch.

### O-50 · Ein fünftes Werkzeug: Stichwörter aus dem Ordnernamen ✔ r48.0.0
Von Andreas am 1. Januar 2027 gewünscht: eine Bibliothek öffnen und allen Fotos
eines gewählten Unterordners die Angaben, die schon im Pfad stehen, als
Stichwörter eintragen, soweit sie fehlen. **Seine Bedingungen:** Die Bibliothek
ist vorher auf Lightrooms aktuellem Stand, und vor dem Schreiben entsteht eine
Kopie. Geliefert als **LR-KeywordCraft** (`lrkey`), siehe
[16-stichwoerter.md](16-stichwoerter.md).

**Die fünf Fragen, beantwortet mit änderbaren Vorgaben:**

| Frage | Vorgabe | Ändern mit |
| --- | --- | --- |
| Wie wird das Datum geschrieben? | immer `2026-11-20` | `--date-format` |
| `Sommerurlaub - Sonnenuntergang`? | zwei Stichwörter | Haken im Fenster, `--keep-together` |
| Text übergeordneter Ordner? | zählt; `RAW` und Ähnliches nie | Haken im Fenster, `--innermost-only` |
| Ordner ohne Datum? | Text und Bibliothek, und die Vorschau sagt es | Ordner abwählen |
| Flach oder unter einem Oberstichwort? | flach | nicht vorgesehen |

**Was Lightroom schreibt**, ist an zwei seiner eigenen Sicherungen abgelesen,
zwischen denen 51.165 Zuordnungen an 10.027 Fotos lagen: das Stichwort, die
Zuordnung, der Änderungszähler des Fotos und zwei abgeleitete Tabellen, die bis
auf die letzte Zeile zu den Zuordnungen passen. Kein XMP-Block hatte sich
geändert; in die Dateien kommen die Stichwörter also nur über *Metadaten in
Datei speichern*.

**In Lightroom bestätigt, durch Andreas** am selben Tag, an einer Testbibliothek
mit kopierten Fotos: keine Meldung beim Öffnen, die neuen Stichwörter mit ihren
Zahlen, und nach dem Zurücknehmen war ein zwischendurch von Hand ergänztes
Stichwort noch da. Die Schritte stehen am Ende von Kapitel 16. Der erste Lauf auf
einer wirklich benutzten Bibliothek folgte noch am selben Tag: 220 Zuordnungen an
44 Fotos, mit der Sicherung verglichen, nichts verloren.

**Nachtrag r51.0.0, von Andreas gewünscht:** Namen prüfen, bevor sie Stichwörter
werden, und ein Ersatzbegriff für die Bibliothek. Entschieden: kein Wörterbuch,
sondern der Vergleich mit den eigenen Stichwörtern und Ordnernamen; nichts ist
vorab angekreuzt; was entschieden wurde, wird je Bibliothek gemerkt. Sinnfehler
findet das nicht. (Das Wörterbuch kam doch noch, als zweiter Zeuge: O-54.)

### O-51 · Bibliotheken auf Vollständigkeit prüfen, mit Hilfe zur Korrektur
Von Andreas am 1. Januar 2027 gewünscht, ausdrücklich erst zum Vorbereiten: Ist
eine Bibliothek vollständig, auf aktuellem Stand, sind alle Bilder auffindbar?
Und wo nicht, was hilft?

**Vorschlag: kein sechstes Werkzeug, sondern der Ausbau von LR-CheckVersion.**
Es liest schon jede Bibliothek, hat sieben Zustandsprüfungen und einen Reiter in
LR-MetaSearch. Korrigieren sollen die Werkzeuge, die schon sichern, Journal
führen und zurücknehmen können; die Prüfung selbst schreibt weiterhin nichts.

| Frage | Heute | Fehlt |
| --- | --- | --- |
| Aktueller Lightroom-Stand | LR-CheckVersion, samt Führung durchs Aktualisieren | nichts |
| Stammordner erreichbar | gezählt | welcher, mit wie vielen Fotos; ein leerer ist harmlos, wird aber gleich gemeldet |
| Bilddateien vorhanden | nur, ob der *Ordner* da ist | jede einzelne Datei, auch das JPG neben dem RAW |
| Dateien, die nicht im Katalog stehen | `orphans.py`, nur beim Umsortieren in LR-FolderCraft | als Prüfung; neue Aufnahmen getrennt von Exporten |
| Katalogdatei unbeschädigt | nur vor und nach einem Schreibvorgang | als Prüfung |
| Jüngste Sicherung | nicht geprüft | Alter und Lesbarkeit; Lightrooms Zip kann alles in `.lrcat-wal` enthalten |
| Bilddateien lesbar | nicht geprüft | leere und abgeschnittene Dateien; der ganze Inhalt nur auf Wunsch, das dauert |

**Ein Befund an der vorhandenen Prüfung:** „Dateien nicht am verzeichneten Ort“
fragt nur nach dem Ordner. Eine einzelne verschwundene Datei in einem
vorhandenen Ordner meldet sie nicht. Das gehört zuerst behoben.

**Was neun echte Bibliotheken zeigen** (nur gelesen, in Sekunden): Kein einziges
Foto fehlt in einem erreichbaren Ordner. Fünf haben unerreichbare Stammordner,
aber nur einer davon enthält Fotos: 127, deren Pfad zu einem früheren
Benutzerkonto gehört und die unter gleichem Namen auf einem anderen Laufwerk
liegen. In derselben Bibliothek fehlen 12 JPGs neben ihren RAWs, und rund 8.000
Dateien stehen nicht im Katalog, fast alle in Ordnern für Exporte; 23 RAWs
liegen dagegen mitten in den Jahresordnern. Ohne Unterscheidung nach Ordner
gingen diese 23 unter. Bei vier Bibliotheken liegt keine Sicherung daneben.

**Korrekturhilfen, je Befund genau eine:**

| Befund | Hilfe |
| --- | --- |
| Stammordner verschoben | an LR-LinkRepair übergeben |
| leerer, unerreichbarer Stammordner | erklären; entfernen in Lightroom |
| einzelne Datei fehlt | auf den angeschlossenen Laufwerken suchen und den Fundort zeigen |
| Datei nicht im Katalog | Ordner zeigen; aufnehmen mit *Ordner synchronisieren* in Lightroom |
| veralteter Stand | der vorhandene Weg durch Lightroom |
| keine oder alte Sicherung | erklären, wie Lightroom eine anlegt |

Gelöscht wird nichts, und importiert wird nur in Lightroom.

**Vor dem Bau zu entscheiden:**

1. Ausbau von LR-CheckVersion, und passt dessen Name dann noch?
2. Welche Ordner gelten als Ablage für Exporte? Dieselbe Liste wie in
   LR-KeywordCraft wäre ein Anfang.
3. Genügt als Beweis für einen Fund Name und Größe, oder braucht es den Inhalt?
4. Ab welchem Alter ist eine Sicherung zu alt?
5. Nur Anzeige, oder auch eine Liste als Datei zum Abarbeiten?

**Als Nächstes:** die fünf Fragen klären, dann mit der Prüfung je Datei beginnen.

### O-52 · Unterordner umbenennen, auf der Platte und im Katalog ✔ r52.0.0
Von Andreas am 1. Januar 2027 vorgeschlagen und gebaut: *Ordner umbenennen…* in
LR-KeywordCraft, `lrkey rename`, siehe [16-stichwoerter.md](16-stichwoerter.md). Die
Bibliotheksdatei behält ihren Namen; für sie gibt es den Ersatzbegriff.

**Entschieden:** Einen Namen, den es schon gibt, lehnt es ab, statt zusammenzulegen.
Andere Bibliotheken, die denselben Ordner benutzen, werden genannt und nicht
mitgeändert. Schon vergebene Stichwörter bleiben; deshalb zuerst umbenennen, dann
ergänzen. Der Stammordner bleibt Lightroom überlassen.

**In Lightroom bestätigt** am selben Tag, gemeinsam mit Andreas an der
Testbibliothek, Umbenennen wie Zurücknehmen. An einer echten Bibliothek noch nicht
benutzt.

**Nachtrag r53.0.0, von Andreas gewünscht:** *Verlauf…* listet alle Läufe auf einer
Bibliothek und nimmt einen oder mehrere zurück, den neuesten zuerst.

### O-53 · Vorhandene Stichwörter auflisten, prüfen und berichtigen
Von Andreas am 1. Januar 2027 gewünscht: eine eigene Seite in LR-KeywordCraft mit
allen Stichwörtern der Bibliothek und der Zahl ihrer Verwendungen, und die Prüfung
auch dafür. Sein Ablauf, der zur Gliederung des Fensters wird:

1. Bibliothek auswählen.
2. Ordner- und Bibliotheksnamen prüfen, Ordner gegebenenfalls umbenennen (r51, r52).
3. **Vorhandene Stichwörter auslesen, gruppieren, prüfen, Korrekturen anbieten.**
4. Fehlende Stichwörter aus Bibliotheks- und Ordnernamen ergänzen (r48).

**Vorschlag, in zwei Schritten.** Zuerst die Seite, die nur liest: Stichwort,
Oberstichwort, Zahl der Fotos, sortier- und durchsuchbar, als Datei ausgebbar. Dazu
Gruppen, die auffallen: fast gleich geschrieben, doppelt unter verschiedenen
Oberstichwörtern, unbenutzt, nur einmal benutzt, sehr lang, mehrere Namen in einem.

Danach das Berichtigen: umbenennen und zusammenführen, mit Sicherung, Journal und
Undo. Anders als bisher ändert das vorhandene Zuordnungen. Was Lightroom dabei
schreibt, ist vorher an seinen Sicherungen abzulesen, wie bei O-50 und O-52;
besonders, was mit Synonymen, Personen-Stichwörtern und Smart-Sammlungen geschieht.

**Grenze:** Ob ein richtig geschriebenes Wort zum Bild passt, sagt kein Vergleich von
Buchstaben. Die Seite kann nur so gruppieren, dass es einem Menschen auffällt.

**Ampelfarben, von Andreas gewünscht,** an jedem Stichwort, mit dem Grund als Text
daneben, damit die Farbe nicht allein steht:

| Farbe | Bedeutung | Beispiel |
| --- | --- | --- |
| Rot | sehr wahrscheinlich ein Fehler, mit Vorschlag | fast gleich geschrieben wie ein viel häufigeres Stichwort; dasselbe Wort doppelt an einer Stelle |
| Gelb | bitte ansehen | nur einmal benutzt, unbenutzt, sehr lang, mehrere Namen in einem, dasselbe Wort unter einem anderen Oberstichwort |
| Grün | nichts aufgefallen, oder von einem Menschen bestätigt | |

Grün heißt nicht „passt zum Bild“. Was jemand bestätigt, wird neben der Bibliothek
gemerkt und nicht erneut gemeldet.

**Schritt 1 erledigt in r54.0.0:** die Seite, die nur liest, `lrkey keywords` und die Liste
als Datei; beschrieben in Kapitel 16.

**Schritt 2 gebaut in r55.0.0:** umbenennen, zusammenführen und aufteilen, `lrkey correct`.
Die Sicherungen enthielten kein Beispiel, deshalb ist es Schritt für Schritt an der
Testbibliothek abgelesen.

**In Lightroom bestätigt** am selben Tag, gemeinsam mit Andreas an der Testbibliothek:
umbenennen, zusammenführen und beides zurücknehmen. Am 2. Januar 2027 hat Andreas
in einer echten Bibliothek 13 Stichwörter berichtigt, 6 davon per Komma aufgeteilt; jede Zuordnung
war wie erwartet, und Lightroom öffnete die Bibliothek ohne Meldung. Lightroom überlassen bleiben
Personen und das Zusammenführen eines Stichworts mit Synonymen oder Stichwörtern darunter.

### O-54 · Ein Wörterbuch hinter den Prüfungen ✔ r56.0.0
Von Andreas am 2. Januar 2027 gewünscht, nachdem Tippfehler ohne Gegenstück zu Stichwörtern
geworden waren und ein Ordner auf Vorschlag des Werkzeugs einen falschen Namen bekommen
hatte: Die falsche Schreibweise war schlicht die häufigere. Vorher an 249 Wörtern zweier
echter Bibliotheken ausprobiert. Das Wörterbuch von macOS fand die Tippfehler und zweifelte
auch an Orten und Personen; deshalb gibt es nur gelbe Hinweise und nie den Ausschlag. Was
jemand für richtig erklärt, wird gemerkt.

**Offen geblieben:** ein Wörterbuch unter Windows und Linux. Beide bräuchten ein weiteres Paket.

### O-20 · Weitere Sprachen über EN/DE hinaus
`rules.py` hält Monats- und Wochentagsnamen in einem nach Sprache
geschlüsselten Dictionary, und `Check`/`TokenSpec` tragen beide Texte inline.
Eine dritte Sprache hieße, diese Strukturen zu erweitern — die Architektur ist
bereit, die Texte liegen aber noch nicht in `.po`-Dateien, was dann nötig
würde.

## Beantwortete Fragen

Festgehalten, damit die Begründung nicht verloren geht.

| Frage | Entscheidung |
| --- | --- |
| Wo entstehen die neuen Ordner? | Beide Modi implementiert; `in-place` ist Standard. |
| Welches TUI-Framework? | Textual — Widgets, Maus und ein Weg zu Textual Web. |
| Python-Basis? | 3.9, damit macOS' eigenes Python ohne Installation genügt. |
| Wie weit beim Beispielkatalog gehen? | Nur Analyse und Trockenlauf; der scharfe Lauf bleibt beim Anwender. |
| Umbenennen oder überspringen bei Konflikt? | Standardmäßig umbenennen, mit nachgeführtem Katalog, damit nichts verloren geht. Jede Umbenennung steht im Plan, im Bericht und im Journal. |
| Ist `file-mtime` eine gute Standardquelle? | Nein. Es ist meist das Kopierdatum und würde Fotos stillschweigend falsch einsortieren. Nur bewusst zuschaltbar. |

## Offene Fragen

**F-1 · Soll `apply` `--ignore-lock` verweigern?** Sicherer, nimmt aber den
Notausgang bei einer verwaisten Sperrdatei nach einem Lightroom-Absturz.
Vielleicht ein zusätzliches `--i-know-what-i-am-doing` verlangen.

**F-2 · Soll der `_unsorted`-Ordner innerhalb oder neben dem Anker liegen?**
Derzeit innerhalb, neben den Tagesordnern. Daneben hielte den sortierten Baum
sauberer.

**F-3 · Soll `apply` standardmäßig eine Ergebnisdatei schreiben?** Derzeit
wird der Plan ins Berichtsverzeichnis geschrieben. Eine maschinenlesbare
*Ergebnis*-Datei könnte für Automatisierung nützlich sein.

**F-4 · Wie soll ein Resume „unterbrochen“ von „fertig“ unterscheiden?** Das
Journal hat `run-end`, aber ein harter Stromausfall hinterlässt keines. Das
Fehlen von `run-end` bei vorhandenem `catalog-commit` ist für genau einen
Augenblick mehrdeutig.
