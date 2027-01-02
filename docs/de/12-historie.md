# Projekthistorie

**Revision r56.1.0 · Build-Datum 2027-01-02**

Der [CHANGELOG](https://gitlab.com/andy-freund/LR-CompanionSuite/-/blob/main/CHANGELOG.md) sagt, was sich in jeder Revision geändert
hat. Dieses Dokument sagt **warum**, und was dazwischen geschah: die getroffenen
Entscheidungen, die Tests an echten Bibliotheken und die vier Gelegenheiten, bei
denen das Werkzeug auf eine Weise falsch lag, die zählte.

Es ist für den geschrieben, der das Projekt später aufnimmt — einschließlich
einer künftigen Fassung seiner eigenen Autoren — denn die Begründung einer
Fehlerbehebung ist mehr wert als die Behebung selbst, und nichts davon lässt
sich aus dem Code zurückgewinnen.

## Wie dieses Dokument entstand, und wofür es taugt

Es wurde **am 23.08.2026 rückwirkend** geschrieben, nicht begleitend geführt.
Einträge ab diesem Datum entstehen begleitend zur Arbeit.

Dieser Unterschied zählt, deshalb genau, worauf es fußt:

| Teil | Quelle | Belastbar? |
| --- | --- | --- |
| Daten, Reihenfolge, was wann geändert wurde | Commit-Historie und Tags | Ja — maschinell festgehalten |
| Was jede Revision enthält | [CHANGELOG.md](https://gitlab.com/andy-freund/LR-CompanionSuite/-/blob/main/CHANGELOG.md) | Ja — seinerzeit geschrieben |
| Testergebnisse und ihre Zahlen | Lauf-Ausgaben, in den Commits zitiert | Ja |
| Begründungen, Alternativen, Gelerntes | Aus dem Bestand rekonstruiert | Die Darstellung ist wahrheitsgetreu, aber im Nachhinein verfasst |

Es ist also eine Ergänzung zur Änderungshistorie, kein Ersatz. **Um eine
einzelne Änderung nachzuverfolgen**, nehmen Sie die Werkzeuge, die sie exakt
festhalten:

```bash
git log --oneline --reverse          # jeder Schritt, der Reihe nach
git show v5.0.0                      # was eine Revision war
git log -p -- src/lrcompanion/planner.py    # das ganze Leben einer Datei
```

Der CHANGELOG listet Releases neueste zuerst. Dieses Dokument liest sich
**vorwärts**, ältestes zuerst, weil es als Erzählung gedacht ist und nicht zum
Nachschlagen.

---

---

## Jede Revision, der Reihe nach

Achtundachtzig Revisionen zwischen dem 22. August und dem 20. September, vom
Kern bis zu einer Suite aus vier Werkzeugen. Die
Zeiten sind die der Auslieferung; ein Name steht dort, wo eine Revision einen
trägt — nach der Projektregel ist jede Feature-Erweiterung eine Hauptversion,
und nur die bekommen einen.

Wer wissen will, *was* sich geändert hat, findet es hier in einer Zeile; wer
wissen will, *warum*, liest die Abschnitte darunter und den
[CHANGELOG](https://gitlab.com/andy-freund/LR-CompanionSuite/-/blob/main/CHANGELOG.md).

| Revision | Zeit | Name | Worum es ging |
| --- | --- | --- | --- |
| **r1.0.0** | 16:28 | Daybreak | Der Kern: Katalogleser und -schreiber, Planer, Ausführung, Journal, Vorabprüfungen, CLI. Die Schreibfläche wird auf fünf Anweisungen gegen vier Tabellen festgelegt. |
| **r1.0.1** | 18:06 |  | AppleDouble-Begleiter `._X` werden mitverschoben. Diese Änderung verursachte den Abbruch beim ersten Echtlauf. |
| **r1.0.2** | 18:23 |  | Der exFAT-Rückfall war toter Code: `sqlite3.connect()` arbeitet verzögert, der Fehler kam erst bei der ersten Abfrage. Behoben mit einer Prüfabfrage. |
| **r1.0.3** | 18:30 |  | Nachgemessen, was der Kernel auf exFAT tut: Er verschiebt `._X` selbst. Unter macOS bleibt der Begleiter jetzt liegen, sonst wird er mitgeführt. |
| **r1.0.4** | 19:42 |  | Die Vorabprüfung nannte `.lrcat-wal` eine veraltete Nebendatei. Falsch und gefährlich: Ein nicht leeres WAL enthält festgeschriebene Transaktionen. |
| **r1.0.5** | 20:05 |  | Die Ursache, an der Lightroom den Katalog verweigerte: Der ID-Zähler wurde als TEXT statt REAL geschrieben. Speicherklasse wird jetzt gelesen, erhalten und nachgeprüft. |
| **r1.0.6** | 20:41 |  | Erkennung von Katalogen, die r1.0.0 bis r1.0.4 bereits beschädigt hatten. |
| **r2.0.0** | 22:19 | Wegweiser | Gewachsene Bibliotheken: Ordnerklassifikation datiert gegen thematisch, Granularitätsregel, und der Entscheidungs-Callback, den die Oberflächen liefern. Der Planer fragt nie selbst. |
| **r2.0.1** | 22:43 |  | Eine Zielwurzel, die es noch nicht gibt, wird angelegt — genau darum geht es bei „neuer Baum“. |
| **r3.0.0** | 23:19 | Weitwinkel | Grafische Oberfläche (PySide6/Qt) und Läufe über mehrere Wurzelordner. Über Volumes hinweg: kopieren, per SHA-256 prüfen, löschen. |
| **r3.0.1** | 00:08 |  | `lrfc` lag nach der Installation nicht im PATH. Das Skript bearbeitet nun die Startdatei der Shell. |
| **r3.0.2** | 07:02 |  | Das Fenster war höher als ein kleiner Bildschirm. Einstellungen scrollen, die Aktionszeile ist verankert. |
| **r4.0.0** | 07:29 | Pruefstand | Das Installationsskript prüft jede Komponente durch Importieren und bewirbt nur, was funktioniert. Zuvor hatte es `lrfc gui` ohne PySide6 angeboten. |
| **r4.0.1** | 07:40 |  | Ein Katalog mit nicht mehr existierendem Wurzelordner wurde als Rechteproblem gemeldet. Jetzt wird der nicht verbundene Pfad benannt. |
| **r4.0.2** | 08:08 |  | Ein wiederholter `new-tree`-Lauf war keine Nulloperation und rollte sich selbst zurück. Die Prüfung „schon am Ziel“ vergleicht jetzt nur noch Pfade. |
| **r5.0.0** | 09:26 | Regelwerk | Ordnerregeln, der Platzhalter `{folder_label}` und die Aktion `resort`. 39 Ordner werden zu fünf Zeilen. Die Simulation deckte auf, dass `resort` eine Session über Mitternacht zerriss. |
| **r6.0.0** | 10:22 | Klartext | Ausnahmen-Bericht: jede Ursache mit Dateizahl, Beispielen und der Option, die sie steuert. Dazu die Projekthistorie und reproduzierbare Screenshots. Gefunden: `--lang de` vor dem Unterbefehl wirkte nicht. |
| **r6.1.0** | 10:41 |  | Dokumente nach Gewichtung nummeriert, in beiden Sprachen mit denselben Nummern. Die Historie nennt seither ihre eigene Herkunft. |
| **r7.0.0** | 10:56 | Gedaechtnis | Das Fenster merkt sich seine Einstellungen. Nicht gemerkt werden Einzelentscheidungen (Katalog-IDs) und der Sicherungsschalter. Behoben: Der Zielordner war nicht erreichbar, weil Feld und Knopf gesperrt aussahen. |
| **r7.1.0** | 11:06 |  | Die Teiler zwischen den Bereichen waren fast unsichtbar. Dazu ein Fehler: Der Protokollbereich bekam keine eigene Größe, seit die Ausnahmen-Tabelle dazukam. |
| **r8.0.0** | 11:29 | Rueckfahrkarte | Die Aktion `relocate` trägt einen Ordner unverändert hinüber, und das Rückgängigmachen kommt in die GUI. Behoben: Ein Regelmuster traf nur Ordner direkt unter der Wurzel. |
| **r8.0.1** | 11:50 |  | Die Menüeinträge waren unter macOS unsichtbar: Qt unterstützt dort keine Aktionen direkt an der Menüleiste. Rückgängig steht jetzt zusätzlich als Schaltfläche. |
| **r9.0.0** | 13:12 | Aufgeraeumt | Katalogfremde Dateien einsammeln, Voraussetzungen bestätigen lassen, Kurzbeschreibung und Über-Dialog, sechs Logo-Entwürfe. Zwei Ausnahmen des Einsammelns fand erst der Test. |
| **r10.0.0** | 13:50 | Signet | Die Marke, in zwei Schnitten und mit gezeichneten Buchstaben. Dabei: `logo-small.svg` zeichnete nichts, weil ein doppelter Bindestrich im XML-Kommentar stand. |
| **r10.1.0** | 16:17 |  | Die Marke war unsichtbar: macOS zeigt keine Symbole in Fenstertitelleisten. Sie steht jetzt im Fenster. |
| **r11.0.0** | 16:33 | Vollstaendig | Kumulative Datumsebenen und die Aktion `refile`. Dazu ein Test, der jede Aktion, jeden Platzhalter und jeden Schalter in beiden Sprachbäumen einfordert — er fand sofort drei undokumentierte Schalter. |
| **r12.0.0** | 17:10 | Arbeitsweise | Ein Schalter für die häufigste Ordnerentscheidung, und Profile, die nur noch die Arbeitsweise tragen: kein Katalog, kein Ziel, keine Regeln, keine Notausgänge. |
| **r13.0.0** | 17:20 | Laufakte | Eine Ordnerakte je Lauf, neben dem Katalog. Verlauf, und ein Lauf lässt sich nur einmal zurücknehmen. Behoben: Zwei Läufe in derselben Sekunde teilten sich den Ordner. |
| **r13.0.1** | 17:33 |  | `leave` ließ unter `new-tree` nichts liegen — es war identisch mit `relocate`, sobald die Zielwurzel abwich. |
| **r13.0.2** | 18:31 |  | Drei der vier Tastenkürzel der TUI feuerten nie; Textual belegt `ctrl+p` mit Vorrang. Escape schloss den Bestätigungsdialog nicht. |
| **r13.0.3** | 18:42 |  | Eine bewusste Verweigerung wurde als Absturz gemeldet, mit Rückverfolgung und der Aufschrift „Unexpected error“. |
| **r13.0.4** | 19:03 |  | Die Laufakte nannte die Regeln nicht, die den Lauf geformt hatten — sie übernahm die Ausschlussliste der Profile. Für eine Aufzeichnung ist das falsch. |
| **r14.0.0** | 19:07 | Umschrift | ASCII-Namen schreiben Umlaute aus statt sie wegzuwerfen. `Straße` war zu `Strae` geworden. Der vorhandene Test hatte das falsche Ergebnis als Sollzustand festgeschrieben. |
| **r14.0.1** | 20:33 |  | Die Umschrift lief ins Leere: macOS liefert Dateinamen zerlegt, die Zeichentabelle traf nie. Betraf ebenso den Vergleich von Regelmustern. |
| **r15.0.0** | 21:26 | Gleichstand | Die Textoberfläche wird gleichwertig: sieben fehlende Einstellungen, Voraussetzungen, Verlauf, Rückgängig, Profile. Ein Gleichstands-Test verhindert das erneute Auseinanderlaufen. |
| **r15.0.1** | 21:46 |  | `refile` wiederholte einen Zusatztext, den die Struktur bereits gesetzt hatte: `2026-06-18 Voelki Voelki`. |
| **r15.0.2** | 22:00 |  | Ein überholter Plan konnte der ausgeführte werden. Der erste Behebungsversuch war schlimmer: Ein Lambda um den Slot machte die Verbindung direkt statt eingereiht, und Widgets entstanden im Arbeitsthread. |
| **r16.0.0** | 22:17 | Wiederaufnahme | Ein abgebrochener Lauf lässt sich abschließen. Die Richtung ergibt sich aus der Abbruchstelle, nicht aus einer Vermutung. Ein neuer Lauf wird verweigert, solange einer offen ist. |
| **r16.0.1** | 22:37 |  | Eine abgeschlossene Rücknahme wurde als abgebrochen gemeldet, weil ein späterer Lauf dieselben Pfade angelegt hatte. Der Fehlalarm blockierte gesunde Bibliotheken. |
| **r16.1.0** | 22:52 |  | Die Historie nennt jede ausgelieferte Revision, und ein Test hält sie dazu an. Zuvor deckte sie 18 von 39 ab. |
| **r17.0.0** | 23:—  | Beisammen | Der Sammelordner für katalogfremde Dateien liegt im Zielbaum statt in der Quelle: sonst lag das Ergebnis eines Laufs an zwei Orten. Dabei behoben: Über Laufwerksgrenzen wäre das Verschieben gescheitert. |
| **r17.0.1** | 06:30 |  | Die Liste der Läufe zeigte Platzhalter statt eines Pfads, und die Uhrzeit war auf `06:1` abgeschnitten. |
| **r17.0.2** | 07:20 |  | Ein reparierter Lauf wurde erneut als abgebrochen gemeldet — und die Dateien, die er hätte zurückstellen wollen, gehörten dem laufenden Lauf. Dazu: Das Fenster kam mit 640×480 und zwei zugeklappten Bereichen zurück. |
| **r17.0.3** | 07:50 |  | Rückgängig fand den Lauf von heute früh nicht: Ohne gemerkten Katalog meldete das Fenster, es seien keine Läufe aufgezeichnet, und öffnete einen Dateidialog in einem Ordner, in dem seit Revisionen kein Journal mehr liegt. Es nennt jetzt den wahren Grund und startet dort, wo die Journale liegen. |
| **r18.0.0** | 30.08. | Übersicht | Das Fenster stapelte alles in einer scrollenden Spalte, sodass Struktur, Optionen und Regeln unterhalb des sichtbaren Randes lagen. Jetzt fünf Reiter, einer je Arbeitsschritt, Schaltflächen in der Reihenfolge der Arbeit — und Profile lassen sich anlegen und löschen, statt durch Tippen eines unbenutzten Namens zu entstehen. |
| **r19.0.0** | 15.09. | Fundort | Ein Index über alle Bibliotheken: 47 Kataloge, 183.407 Fotos, rein lesend. Kopien von Katalogen werden über die Überlappung ihrer Foto-UUIDs erkannt — ein Test mit drei Fotos deckte auf, dass der erste Entwurf nur mit Glück funktionierte. Dazu Dublettenbericht und ein Export, der Kataloge kopiert und verkleinert, statt neue zu schreiben. |
| **r20.0.0** | 15.09. | Zu zweit | Aus dem Projekt wird eine Suite: **LR-CompanionSuite** mit LR-FolderCraft und LR-MetaSearch darin, je eigener Name, Befehl, Marke und Fenster, dazu ein Startbildschirm. Die Konfiguration samt Index mit 183.407 Fotos wird mitgenommen. Nebenbei behoben: Das r19-Release hatte die verifizierte Katalog-Schemaversion mit der Werkzeugversion überschrieben. |
| **r20.0.1** | 15.09. |  | Ein exportierter Katalog ließ sich nicht öffnen: Lightroom legt seit Version 11 ein Verzeichnis `.lrcat-data` neben den Katalog, und der Export nahm es nicht mit. Von Andreas in Lightroom gefunden — dem einzigen Ort, an dem das auffallen konnte. |
| **r20.0.2** | 15.09. |  | Der exportierte Katalog öffnete, fand aber keine Fotos: Der Quellkatalog nennt ein Laufwerk, das es nicht mehr gibt. Der Export stellt das jetzt richtig — aber erst, wenn sechs Fotos am vermuteten Ort wirklich liegen. Ebenfalls behoben: Die Suche prüfte die Erreichbarkeit am Laufwerk des Katalogs statt am Ordner der Fotos. |
| **r20.0.3** | 15.09. |  | Die Verkleinerung hatte die Zeile des Wurzelordners selbst gelöscht — von neun Ordnerzeilen blieben zwei. Ordner werden jetzt in Ruhe gelassen. Der zweite Fehler in Folge, den nur ein Blick in Lightroom finden konnte. |
| **r21.0.0** | 16.09. | Sichtung | Kuratieren zieht in den Index ein: Ein Foto lässt sich markieren, eine Suche unter einem Namen aufbewahren, und Fotos frei gruppieren — alles in derselben Datei, die schon jede Bibliothek umfasst. Nichts davon wird an Lightroom zurückgeschrieben, und noch hat keines davon ein eigenes Fenster oder Terminal. |
| **r22.0.0** | 16.09. | Durchleuchtet | `.lrcat-data` entpuppt sich als RocksDB-Blobspeicher, nachgeschaut statt geraten: Seine Foto-Schlüssel sind Lightrooms eigene Masken-Digests, gefunden eingebettet im Entwicklungseinstellungstext des Katalogs selbst. Ob ein Foto eine KI-basierte Maske trägt (Himmel/Motiv auswählen, Denoise), lässt sich jetzt durchsuchen — ohne den Speicher selbst zu öffnen, der so opak bleibt, wie O-29 ihn schon behandelt hatte. |
| **r23.0.0** | 16.09. | Viergeteilt | Die Terminaloberfläche von LR-MetaSearch, die letzte der drei fehlenden Oberflächen: Suche, Bibliotheken, Kuratieren, Export, in derselben Reihenfolge wie das Fenster. Eine Index-Verbindung zwischen Threads zu teilen scheiterte rundweg — jeder Worker öffnet jetzt seine eigene, das Muster, das die Worker des Fensters bereits nutzten. |
| **r24.0.0** | 16.09. | Zusammengeführt | Eine benannte Gruppe oder eine explizite ID erreicht jetzt direkt `find` und `export` — `lrms export --group NAME --to DIR` ist der ganze Befehl, wo vorher nur das Ausdrucken der Gruppen-IDs und erneute Eintippen half. |
| **r24.0.1** | 16.09. |  | Die Überprüfung von r22.0.0 an einer echten, älteren Bibliothek statt an den synthetischen Katalogen der Testsuite fand genau das, wofür Prüfen gut ist: `hasAIMasks`/`hasMasks` gibt es nicht in jedem Katalog, und sie ungefragt anzusprechen hatte das ganze Lesen scheitern lassen. Der Scan prüft jetzt vorher nach. |
| **r25.0.0** | 17.09. | Neuverknüpft | O-34: **LR-LinkRepair**, das dritte Werkzeug der Suite — vorgeschlagen an dem Tag, an dem die echte, 47 Kataloge umfassende Sammlung erstmals ein Laufwerk zeigte, das zugleich Backup-Ziel war. Ein Kandidat wird nur vorgeschlagen, wenn Fotos, die der Katalog nennt, nachweislich dort liegen — derselbe Beweis, den `metasearch.relink` bereits für exportierte Kopien nutzte —, und ein als Backup markiertes Laufwerk wird gar nicht erst angefasst. Das Anwenden biegt zum ersten Mal in der Suite einen *lebenden* Katalog um: gesicherte Kopie, dann Journal, dann eine einzelne Spaltenänderung, zuletzt committet — und der Lauf lässt sich rückgängig machen. Eigener Befehl (`lrlink`), eigene Kachel samt Markierung im Startbildschirm, eigenes Fenster. |
| **r25.1.0** | 17.09. |  | Andreas öffnete das neue Fenster und konnte nicht erkennen, was es von ihm wollte: eine Zahl „Geprüfte Fotos", die weder Beweis noch Fehlschlag erkennen ließ, und keine Erklärung des Ablaufs, bevor ein Plan existierte. Das Fenster führt jetzt vorab durch die vier Schritte, und die Zahl liest sich als „N Foto(s) übereinstimmend" oder „keins in der Nähe gefunden" statt einer nackten Zahl, die bei Beweis etwas anderes bedeutete als ohne. |
| **r25.1.1** | 17.09. |  | Jedes Fenster außer dem von LR-FolderCraft zeigte im macOS-Dock die generische Python-Rakete: `setWindowIcon` war nur auf dem Fenster gesetzt, das Dock liest aber das Icon der Anwendung. `lrcs`, `lrms gui` und `lrlink gui` setzen es jetzt ebenfalls. |
| **r26.0.0** | 17.09. | Facettenreich | Andreas' eigener Bericht beim Benutzen des Such-Reiters: ein langes einspaltiges Formular, ein Stichwortfeld, das Tippen und Hoffen verlangte, und zwei schlicht fehlende Felder (ISO, Brennweite). Jetzt zwei Spalten plus ein Stichwort-Bedienfeld, das jedes im Index vorhandene Stichwort mit Anzahl auflistet, Kamera-/Objektiv-/Bibliotheksfelder, die beim Tippen echte Werte vorschlagen, ISO und Brennweite als Bereiche, und „Nur Originale / Kopien einschließen / nur Kopien“ anstelle einer Checkbox, die die dritte Antwort nicht kannte. |
| **r27.0.0** | 17.09. | Vorgemerkt | Zwei weitere Punkte aus der Benutzung des Fensters: Die Reiter hießen Suche, Bibliotheken, ... was nicht die Reihenfolge der eigentlichen Arbeit ist, und es gab keine Möglichkeit, eine Arbeitsweise — welche Ordner, welche Kriterien, welcher Export — unter einem Namen zu sichern. Einstellungen ist jetzt der erste Reiter, vor allem anderen ladbar, mit benannten Profilen, die gemerkte Bibliotheksordner, die vollständigen Suchkriterien und das Exportziel bündeln. Die übrigen Reiter heißen jetzt Bibliotheken, Suche, Dubletten, Export — erst einlesen, dann durchsuchen. |
| **r28.0.0** | 17.09. | Abgehakt | Andreas übergab das Projekt an einen neuen Assistenten und benannte, was noch fehlte: Die Suchfelder verlangten Tippen und Hoffen, wo eine Liste des tatsächlich Vorhandenen — mit Häufigkeit und Ankreuzfeldern — das Naheliegende war. r26.0.0 hatte das nur für Stichwörter getan und über den ganzen Index gezählt; jetzt hat jedes Feld eine solche Liste, gezählt unter den bereits gesetzten Kriterien — wer eine Kamera wählt, ändert damit, was die Jahresliste sagt. Ein Feld zählt nie gegen sich selbst, sonst ließe sich der gewählte Wert nicht mehr mit dem vergleichen, wogegen er gewählt wurde. Vorab am echten Index mit 40.104 Fotos geprüft, bevor es eine Oberfläche gab: 55 ms für die langsamste Liste. Flags, der Bearbeitungsstand und die Stichworthierarchie brauchen ein erneutes Einlesen der Kataloge und kommen in r29.0.0 — dort gebündelt, damit der Index einmal neu aufgebaut wird statt zweimal. |
| **r29.0.0** | 17.09. | Entschieden | O-38: Was r28.0.0 nicht bieten konnte, weil nichts davon im Index steht, bevor die Kataloge erneut gelesen werden — Lightrooms Flag, ob ein Foto je entwickelt wurde, und die Stichworthierarchie. Alle drei an einem echten Katalog mit 51.496 Fotos nachgewiesen, bevor sie zugesagt wurden; dabei zeigte sich die Falle: Die naheliegende Spalte `hasDevelopAdjustments` ist in jeder einzelnen Zeile null, die Antwort trägt die Nachbarspalte `…Ex`. Zwei Entscheidungen prägen den Rest: Ein Index wird **nie wegen einer neuen Spalte weggeworfen** — er wird migriert, und jeder Katalog hält fest, wofür er gelesen wurde, damit jede Oberfläche sagen kann, was sie nicht weiß, statt ungelesene Fotos als unmarkiert zu zählen; und ein Stichwort-Ast zählt Fotos statt Stichwörter, denn ein Foto unter zwei Stichwörtern desselben Astes ist ein Foto. |
| **r30.0.0** | 17.09. | Aufgefrischt | Andreas wünschte sich den Knopf, den r29.0.0 nahelegte — die Bibliotheken erneut einlesen — und Deutsch als Startsprache der Suite. Die Suche nach dem ersten förderte zutage, was ihn gefährlich gemacht hätte: Erneutes Einlesen **löschte stillschweigend jede Markierung und Gruppenzugehörigkeit** darin, denn die hängen an den Zeilennummern des Index und verschwanden mit den Fotos — zurück blieb die Gruppe als leere Hülle mit unverändertem Namen. Die Kuratierung wird jetzt über Lightrooms eigene Foto-UUIDs notiert, die das Einlesen überstehen, und danach wieder angeheftet; was sich nicht zuordnen lässt, wartet, statt verworfen zu werden. Daraus wurden vier Wege, den Index aktuell zu halten — keiner verlangt eine Ordnerwahl, denn der Index weiß, wo jede Bibliothek lag. Für die Sprache musste macOS' eigene Einstellung gelesen werden: Die Shell meldete `LANG=C.UTF-8` und Python `en_US` auf einem durchweg deutschen Rechner. |
| **r30.1.0** | 17.09. |  | Andreas stellte die drei Fragen, die Dokumentation ehrlich halten: Wurde sie angepasst, wurde die Historie nachgeführt, ist der generische Prompt aktuell? Die ersten beiden ja; die dritte nein — nur die Testzahl war angefasst worden, während die Erkenntnisse aus drei Revisionen fehlten. Sie stehen jetzt drin. Die Nachfrage förderte außerdem `cd LR-FolderCraft` nach dem Klonen von `LR-CompanionSuite` zutage, an zehn Stellen einschließlich beider READMEs und beider Installationsseiten: falsch seit der Umbenennung in r20.0.0, und zwar in Schritt zwei dessen, was ein Leser als Erstes tut. Drei Tests halten das jetzt fest — der Prompt in beiden Bäumen identisch, die Erkenntnisse darin vorhanden, und das dokumentierte Verzeichnis dasjenige, das git wirklich anlegt. |
| **r30.2.0** | 17.09. |  | Andreas bat darum, die Revision in jedem Werkzeug und auf der Startseite anzuzeigen. Sie stand bereits da — in der Statuszeile, klein und grau am unteren Rand eines fast achthundert Pixel hohen Fensters, was eine brauchbare Definition von „nicht angezeigt“ ist. Jetzt steht sie zusätzlich neben dem Namen jedes Werkzeugs. Die Suche danach förderte Schlimmeres zutage: Das Startseiten-Bild in der Dokumentation zeigte noch **zwei** Kacheln und meldete r19.0.0, weil jede Neuerzeugung seit r20.0.0 es als kosmetisches Rauschen zurückgesetzt hatte — dreimal davon an diesem Tag, durch denselben Assistenten, der es dann fand. LR-LinkRepair ist seit r25.0.0 in der Startseite und seit jetzt auch in ihrem Bild. |
| **r31.0.0** | 18.09. | Zusammengelegt | Der Export lieferte je Bibliothek einen verkleinerten Katalog und überließ das Zusammenführen Lightroom, einmal pro Bibliothek. Andreas wünschte sich diesen letzten Schritt hier. Es ist das Riskanteste, was das Projekt tut — Zeilen zwischen Katalogen verpflanzen, die **gar keine Fremdschlüssel** deklarieren und in denen sich eine Verweisspalte an ihren Werten nicht erkennen lässt (88 Integer-Spalten einer echten Bibliothek enthalten ausschließlich gültige IDs, darunter `rating` und `dateYear`). Deshalb wandert jede ID, auch die des Basiskatalogs: Eine von der Liste übersehene Spalte zeigt dann ins Leere statt auf die falsche Zeile. Gegen den vertrauten Subtraktionsweg bewiesen, Tabelle für Tabelle, an einem echten Katalog mit 51.496 Fotos. Andreas hat die Ergebnisse zweimal in Lightroom geöffnet, und der zweite Test — seine Idee, rund um KI-maskierte Fotos — förderte den schlimmsten Fehler zutage: `.lrcat-data` ist ein RocksDB-Speicher, das Hineinkopieren eines zweiten bringt nichts, und der Merge hätte stillschweigend alle KI-Masken bis auf die einer Bibliothek verloren. |
| **r32.0.0** | 18.09. | Gleichstand | Andreas' eigener Entwurf, nachdem r31 einen Merge über Lightroom-Versionen hinweg verweigern musste und sich zeigte, dass seine neun Bibliotheken auf dreien stehen: ein Werkzeug, das findet, welche zurückliegen, und der Reihe nach durch die Aktualisierung führt. **LR-CheckVersion**, das vierte der Suite, mit gleichnamigem Reiter in LR-MetaSearch. Es liest und berichtet — Stände, Fotos, Ordner, Flags, Sterne, Farben und was sonst über eine Bibliothek wissenswert ist — und seine einzige Handlung ist, einen Katalog an Lightroom zu übergeben, damit der Mensch die Aktualisierung selbst bestätigt. Bewusst nicht automatisiert: Lightroom Classic hat kein AppleScript-Wörterbuch, und sein Lua-SDK kann keinen Katalog aktualisieren; der Dialog ließe sich nur beantworten, indem man einen Knopf nach seiner Position sucht — das bricht unbemerkt an einer echten Bibliothek. |
| **r32.1.0** | 18.09. |  | Andreas, als er den neuen Reiter ganz hinten sah: Sollte er nicht an dritter Stelle stehen, nach den Bibliotheken und vor der Suche? Sollte er. Der Reiter sagt, welche Bibliotheken zurückliegen — und eine zurückliegende lässt sich nicht mit einer aktuellen zusammenführen; beim Export gesagt ist es zu spät. Dieselbe Lehre wie r27.0.0. Das Umsortieren ertappte nebenbei das Screenshot-Skript dabei, Reiter Nummer 2 zu fotografieren, der nicht mehr die Suche war: Es wählt jetzt über den Namen. |
| **r33.0.0** | 18.09. | Angedockt | Andreas hat den Startbildschirm geöffnet und genau hingesehen: Die Beschreibungen waren abgeschnitten, die Kachel von LR-CheckVersion tat beim Klicken gar nichts, und könnte die Suite nicht einen Eintrag unter „Programme“ haben? Die Kachel war ein echter Fehler und ein lehrreicher — der Starter verglich den Schlüssel in einer `elif`-Kette, das vierte Werkzeug kam in `TOOLS` und nicht in die Kette, und die Kette endete in einem nackten `return`; sie war also nicht nur untätig, sondern auch stumm. Ein Werkzeug benennt jetzt sein eigenes Fenster. Der abgeschnittene Text war eine feste Kachelhöhe von 190 px gegen eine Beschreibung, die 75 px brauchte und 64 bekam. Und die Suite installiert jetzt ein App-Bundle unter macOS, eine .desktop-Datei unter Linux und eine Startmenü-Verknüpfung unter Windows — jeweils auf die eine Installation zeigend, statt sie zu kopieren. |
| **r33.0.1** | 18.09. |  | Andreas hat seine Bibliotheken in Lightroom aktualisiert, und LR-MetaSearch zeigte weiter den alten Stand — ohne dass sich etwas drücken ließ. Lightroom aktualisiert einen Katalog **an Ort und Stelle** und sagt es niemandem: Alle neun Dateien standen auf 1504001, während der Index bei sechs davon noch 1400000 und 1500000 meldete. Der Reiter liest den Stand jetzt aus dem Katalog — der Index sagt weiterhin, *wo* jede Bibliothek liegt —, weist auf den Unterschied hin und bietet an, sie neu einzulesen. Zwei weitere Funde dabei: Eine Datei, die keine Datenbank ist, riss den Bericht eines ganzen Laufwerks mit (connect ist träge, der Fehler landete außerhalb der Absicherung, und ein Fotolaufwerk ist voller AppleDouble-Beigaben), und die Hinweisspalte verschluckte stillschweigend jeden Befund, den ihre handgepflegte Liste nicht kannte. |
| **r34.0.0** | 18.09. | Nachgereicht | Andreas ging die offenen Punkte durch und bat um den Rest: O-16 richtigstellen, dann O-17, O-18, O-19, O-11 und O-8 -- in jedem Werkzeug, wo es passt. Zwei der sechs waren längst gebaut und nie abgehakt (O-8 Fortsetzen, O-17 Historie), was für sich genommen ein Befund ist: Eine Liste, die niemand schließt, wird irgendwann nicht mehr gelesen. O-16 erwies sich als zwei Dinge unter einer Nummer -- Fotos nach ISO, Brennweite, Bewertung und Farbe *finden* (LR-MetaSearch, seit r28.0.0) und Ordner danach *sortieren* (LR-FolderCraft, hier neu: `{rating}`, `{label}`, `{iso}`, `{focal}`), aus derselben Bereichstabelle, denn eine nach `ISO 800-1599` sortierte Bibliothek muss über die Suche `800-1599` auffindbar sein. O-18 kam in LR-CheckVersion statt als `lrfc doctor`: sechs Prüfungen, Zahlen statt Listen, auf Anforderung statt immer, weil eine davon ans Dateisystem geht -- an Andreas' eigenen Bibliotheken meldete die erste Fassung 14.103 Dateien nicht am verzeichneten Ort, allesamt in der einen, deren Stammordner auf `/Volumes/LR_Andy/` zeigt, während `/Volumes/Extreme Pro/` eingehängt ist -- wahr und nutzlos, also zählt ein Laufwerk im Schrank jetzt als Laufwerk im Schrank. O-19: Profile reisen jetzt als Datei, in beiden Werkzeugen, mit einer Kennung, sodass eine JSON-Datei, die kein Profil ist, abgewiesen wird. O-11: jede Datei gemeldet und eine Volume-übergreifende Kopie über 8 MB mit eigenem Fortschritt in 4-MB-Schritten. |
| **r35.0.0** | 18.09. | Nachgefragt | Andreas ließ seinen Export „lila“ mit angekreuztem Zusammenführen laufen und bekam vier verkleinerte Kopien und keinen zusammengeführten Katalog. Das Zusammenführen hatte verweigert, und das zu Recht: Vier seiner Bibliotheken führen Maskendaten mit, `.lrcat-data` ist ein RocksDB-Speicher, und nur einer kann ganz mitkommen. Doch die Verweigerung landete im Export-Protokoll, und die letzte Zeile des Fensters sagte danach „Export fertig“ — der angekreuzte Schritt sah aus wie einer, der gar nicht gelaufen war. Zweierlei kam dabei heraus: Das Fenster sagt jetzt deutlich, wenn nicht zusammengeführt wurde, und warum; und weil dies die einzige Verweigerung ist, die sich überstimmen lässt — die Masken dreier Bibliotheken zu verlieren kann völlig in Ordnung sein, Fotos und Entwicklungseinstellungen kommen so oder so mit —, fragt es nach, nennt, wessen Masken bleiben und wie viel zu kopieren ist, und nimmt den letzten Schritt auf den bereits geschriebenen Kopien noch einmal. Die Verweigerung wurde außerdem eine eigene Klasse statt einer Meldung, die man an ihren Worten erkennen muss — erst das ließ das Fenster sie unterscheiden. Und O-40 kam in die Liste offener Punkte: Das Zusammenführen erschien in r31 mit seiner Nummer nur in einem Code-Kommentar, sodass der Eintrag, der diese Einschränkung beschrieben hätte, nie existierte. |
| **r36.0.0** | 18.09. | Platzgemacht | Andreas: Ein Export in ein Verzeichnis, in dem schon Dateien gleichen Namens liegen, sollte nachfragen und einen Ausweg anbieten. Die alte Regel verweigerte jeden nicht leeren Ordner und stellte damit gleich doppelt die falsche Frage — ein Ordner mit fremden Notizen steht nicht im Weg, und einer mit dem Export der letzten Woche ist auch kein Grund umzukehren. Jetzt werden die Namen ermittelt, die tatsächlich geschrieben würden, und nur dann gefragt, wenn einer belegt ist; das Fenster listet sie auf und bietet Ersetzen, Anderer Ordner oder Anderer Name — Letzteres fragt je nach Kollision nach dem Suffix oder nach dem Namen des zusammengeführten Katalogs. Ersetzen entfernt diese Kataloge, ihre .lrcat-data-Ordner und die beiden Journal-Begleiter — nie ein Muster, nie ein Durchfegen des Verzeichnisses. Die Namen kommen aus einem neuen `subset.planned()`, das `build()` selbst benutzt: Eine Warnung über einen Namen und der Code, der ihn schreibt, dürfen nicht zwei getrennte Regeln sein. Am `_TEST`-Ordner aus r35 bestätigt: vier Namen im Weg, alle vier genannt. |
| **r36.0.1** | 18.09. |  | Andreas drückte auf „Ersetzen“ und bekam `[Errno 2] No such file or directory: '._meta'`. Die AppleDouble-Falle zum dritten Mal, in dritter Gestalt: macOS legt die Metadaten einer Datei auf exFAT in `._X` neben `X` und entfernt den Begleiter mit seinem Partner, während `shutil.rmtree` das Verzeichnis einmal liest und dann Eintrag für Eintrag löscht — der gelistete Begleiter war also weg, als rmtree ihn erreichte, und weil rmtree ein nicht fertiggestelltes Verzeichnis liegen lässt, blieb der Maskenspeicher halb gelöscht zurück. Seiner Kopie fehlte genau ein leeres Verzeichnis, `meta`; es wurde wiederhergestellt. Das Löschen erträgt den verschwindenden Eintrag jetzt, geht ein zweites Mal durch und fragt anschließend das Dateisystem, ob das Verzeichnis wirklich weg ist, statt es anzunehmen. Die beiden Aufräumpfade des Zusammenführens benutzten `ignore_errors=True` und wären genauso gescheitert, ohne etwas zu sagen; sie teilen sich jetzt denselben Helfer. Auf dem Laufwerk selbst vorher und nachher nachgestellt: Das einfache rmtree scheitert dort an einer Kopie eines echten Speichers, das neue nicht. |
| **r37.0.0** | 18.09. | Ausgenommen | Drei Meldungen von Andreas mit einer gemeinsamen Ursache: Der Export scheiterte mit „unable to open database file“, eine Suche nach 83 lila Fotos lieferte 164, und der Exportordner sollte gar nicht erst durchsucht werden. Sein Suchpfad ist das ganze Laufwerk, und der Exportordner liegt darauf — die verkleinerten Kopien kamen also als eigene Bibliotheken in den Index: jedes Foto doppelt gefunden, und anschließend versuchte der Export, seine eigene Ausgabe erneut in den Ordner hinein zu verkleinern. Mit „Ersetzen“ war damit das Ziel der einen Bibliothek die Quelle der anderen, und der Lauf löschte die Datei, die er gleich lesen wollte. Der Fehler selbst war älter und schlimmer: `Path("")` ist `Path(".")`, wahr und existent — jede Prüfung `if str(result.target)` ließ eine Bibliothek durch, die nichts beigetragen hatte, und das Zusammenführen bekam das Arbeitsverzeichnis gereicht. Ein Exportordner sagt jetzt, was er ist, mit einer Markierungsdatei, die vor der ersten Kopie geschrieben wird; das Einlesen geht daran vorbei, eigene Ausnahmen lassen sich per Pfad oder Muster benennen, und Bibliotheken lassen sich wieder aus dem Index entfernen — was zuvor nichts konnte. Auf seinem Laufwerk von Anfang bis Ende geprüft: 83 Fotos, vier Kopien, ein zusammengeführter Lila.lrcat mit 83 Entwicklungseinstellungen, Integritätsprüfung in Ordnung und 5,7 GB Maskendaten mitgenommen. |
| **r38.0.0** | 18.09. | Namentlich | Andreas fragte, welche Fotos ihre Maskendaten verloren hätten. Die saubere Antwort kehrte die Regel um: Mitgekommen war bisher der *größte* Speicher — in seinem Export 5,7 GB einer Bibliothek, deren vierzehn ausgewählte Fotos überhaupt keine Masken haben (sie hält die Daten für die vierzehntausend, die zurückbleiben) —, während die eine Bibliothek, deren Auswahl Masken trug, ihren Speicher verlor. Jetzt zählt, wie viele der *zusammenzuführenden* Fotos ihn brauchen: Seine vier Bibliotheken werden ohne Verlust und ohne Rückfrage vereint, mit 515 MB aus shootings statt 5,7 GB aus einer Bibliothek ohne etwas zu verlieren. Geht doch etwas verloren, wird es benannt — Datei, Bibliothek und Ordner, als CSV neben dem zusammengeführten Katalog, denn diese Liste arbeitet man später in Lightroom ab, und ein Protokollfenster überlebt das Schließen nicht. Drei Fehler kamen dabei ans Licht: Das Zusammenführen schrieb in seine eigenen Quellen (IDs verschieben und Duplikate falten sind Schreibvorgänge), wodurch einer von ihnen der ID-Zähler fehlte und ein zweiter Lauf an der eigenen Prüfung scheiterte; ein Katalog ohne diesen Zähler bekam nie einen, weil ein UPDATE ohne Treffer erfolgreich ist; und merge.py öffnete Kataloge mit handgeschriebenem `mode=ro`, das exFAT nicht sperren kann — dasselbe „unable to open database file“, das catalog/db.py seit r1.0.4 kennt, jetzt hinter einem gemeinsamen `read_only()`. |
| **r39.0.0** | 18.09. | Wiedergefunden | Andreas, als weitere externe Laufwerke dazukamen: Sollte es je Laufwerk einen Index geben, an dessen ID festgemacht? Nein — ein Index über alle ist gerade der Sinn, denn die Frage, die er beantwortet, wird gestellt, während die Platte im Schrank liegt; ein Index je Laufwerk könnte immer nur durchsuchen, was angeschlossen ist. Sein Rückfallplan traf dagegen ins Schwarze: Es merkte niemand, wenn eine Platte auftaucht. Und beim Nachsehen kam Schlimmeres zutage. Ein Katalog wird mit der Kennung seines Laufwerks und seinem Pfad *unterhalb des Einhängepunkts* gespeichert, „damit er ein Wiederanstecken übersteht“ — und niemals hatte das etwas so gelesen. macOS hängt eine zweite Platte gleichen Namens als /Volumes/Name 1 ein, und schon sah jede Bibliothek darauf verschwunden aus. An seinem eigenen Index gemessen: 0 von 9 Bibliotheken erreichbar, nach dem Reparieren 9 von 9 — ohne einen einzigen Katalog zu öffnen. Das Fenster prüft beim Öffnen, repariert Verschobenes von selbst und erwähnt ein unbekanntes Laufwerk nur: Reparieren ist keine Entscheidung, Einlesen schon. |
| **r39.1.0** | 18.09. |  | Andreas stellte die Frage, die schon einmal eine echte Lücke gefunden hatte: Ist die Dokumentation wirklich aktuell, die Historie eingeschlossen, und der generische Prompt? War sie nicht, an sieben Stellen. Die Architekturkarte kannte weder `bands.py` noch `drives.py` — und sechs Module der obersten Ebene, die seit Dutzenden Revisionen existieren, ebenso wenig. Die Statustabelle begann noch mit „r1.0.0 ist vollständig“ und zählte neun Kommandozeilenbefehle, wo es dreizehn sind, ganz ohne Zeile für LR-CheckVersion. Der Prompt zum Fortsetzen beschrieb weiterhin drei Werkzeuge. Das Versionierungsdokument zeigte in jedem Beispiel r24.0.1. Und weder die Installationstabelle noch die FAQ sagten, wo der Bibliotheksindex liegt — genau das, wonach er hatte fragen müssen. Am schwersten wog: Die Verifikationstabelle, das Verzeichnis dessen, was tatsächlich an echten Bibliotheken nachgewiesen wurde, endete am 15. September, obwohl alles ab r29 an seinen eigenen nachgewiesen worden war. Dreizehn Zeilen ergänzt. Die Karte hat jetzt einen Test, der den Quellbaum fragt, statt der Liste zu glauben. |
| **r40.0.0** | 19.09. | Angelegt | Andreas zum Reiter „Einstellungen“ von LR-MetaSearch: „Aktuell wüsste ich nicht, wie ich das tun soll.“ Zu Recht. Ein Profil ließ sich nur anlegen, indem man *Speichern unter…* drückte und einen zufällig freien Namen eintippte — dieselbe Falle, die das Ordnerfenster bis r19.1.0 hatte, wo das Anlegen genau deshalb eine eigene Schaltfläche bekam; die Lehre stand im generischen Prompt und war auf das zweite Fenster nie angewandt worden. Mehrere Profile über *dieselben* Bibliotheken sind der Normalfall: Die Ordner werden einmal benannt, das eine Profil sucht nach einer Farbe, das nächste nach fünf Sternen. „Neu…“ legt jetzt eines an, „Speichern“ schreibt in das gewählte, und die Liste hat eine Zeile „(kein Profil)“, damit „nichts gewählt“ ein Zustand ist, zu dem das Fenster etwas sagen kann. |
| **r40.0.1** | 19.09. |  | Andreas: Die Sterne-Auswahl im Such-Reiter hat nur eine Checkbox. Eine Werteliste wird unter den übrigen gesetzten Kriterien gezählt und lässt dabei ihre eigene Auswahl außen vor — nicht aber das Feld „mindestens N Sterne“ daneben, das ein Kriterium über genau dasselbe Feld ist. Stand es auf fünf, bot die Liste „5“ und sonst nichts: sechs Werte in seinem Index ohne das Feld, einer mit. Derselbe Fehler steckte in jedem Feld mit getipptem Gegenstück (Kamera, Objektiv, Bibliothek, Dateiendung) und in den ISO- und Brennweitenzahlen neben ihren Bereichslisten. Eine Tabelle nennt jetzt, welche Kriterien dasselbe Feld beschreiben, und ein Test prüft, dass jeder Name darin existiert. |
| **r40.0.2** | 19.09. |  | Andreas nach r40.0.1: Das Häkchensetzen geht immer noch nicht — „ich kann nur alles oder nichts wählen“. Qt setzt ein Häkchen nur, wenn der Klick genau auf dem Kästchen landet, und das ist im macOS-Stil ein Feld von etwa einem Dutzend Pixeln ganz links; ein Klick auf den Wert selbst bewirkte nichts. Auf der echten Cocoa-Plattform mit QTest nachgestellt: Klick auf den Text ohne Wirkung, Klick aufs Kästchen wirksam. Der Dialog schaltet die Zeilen jetzt selbst um, überall auf der Zeile, einmal pro Klick, dazu die Leertaste für die Tastatur — auch im Stichwortbaum. Die Tests laufen offscreen mit einem anderen Stil, deshalb war es keinem aufgefallen. |
| **r40.0.3** | 19.09. |  | Andreas zum dritten Mal: Die Kästchen werden nicht angezeigt, nur das erste jeder Liste. Diesmal auf seinem Mac gerendert statt hergeleitet: Qts macOS-Stil 6.10 zeichnet in einer Liste das Kästchen nur für die erste Zeile, angehakt oder nicht — und eine schlichte QListWidget wie vor allen Änderungen dieser Woche tat genau dasselbe. Es war also von Anfang an seine erste Meldung („nur eine Checkbox“); r40.0.1 und r40.0.2 haben echte Fehler daneben behoben, aber diesen nicht. Die Listen werden jetzt im Fusion-Stil gezeichnet, der der Palette in hell und dunkel folgt. Die Lehre ist die billige: erst das Bild ansehen, dann erklären. |
| **r41.0.0** | 19.09. | Maskiert | Andreas wünschte sich Bearbeitungspunkte als Auswahlkriterium, vor allem KI-Masken. O-36 hatte *ob* ein Foto eine KI-Maske trägt als Schalter auf die Kommandozeile gebracht; das Fenster bot nichts, und *welche* Art, sagte nichts. Jetzt zwei Wertelisten, Masken und Bearbeitungen, mit *keine Maske* darunter — der Antwort darauf, was beim Zusammenführen nicht verloren gehen kann. Was Lightrooms Maskenzahlen bedeuten, wurde an seinen neun Bibliotheken ermittelt, mit Lightrooms Standardnamen für Masken als Beleg und nie als Regel. Der erste Wurf las den Untertyp einer Maske *hinter* ihrem `What`, doch Lightroom schreibt die Felder alphabetisch, er steht also davor; alle 85 KI-Masken landeten unter „sonstige“, bis der Abgleich mit den Namen es zeigte. Eine Spalte, durch eine abgeschnittene Tabelle gelesen (`1:122`, tatsächlich `1:1225` Schwarzweißbilder), hätte beinahe als Fehler in umgekehrter Richtung gegolten. `hasRetouch` erwies sich als Folge von Kennzeichen. In eine Kopie seines Index eingelesen: 64 Fotos mit KI-Maske, 37 davon mit Himmel, in vier Sekunden für neun Bibliotheken. Der Blick auf das fertige Fenster zeigte dann die neue Zeile unterhalb des sichtbaren Rands: Der Kriterienbereich hatte eine feste Höhe von 330 Pixeln aus der Zeit, als das Formular kleiner war. Jetzt wird sie am Formular gemessen. |
| **r42.0.0** | 19.09. | Nachberechnet | Die gute Nachricht brachte Andreas selbst: Lightroom Classic berechnet fehlende KI-Masken neu — Einstellungen > KI-Einstellungen aktualisieren, ⌥⌘U, für ein Foto oder eine ganze Auswahl in der Rasteransicht —, und er hat es an einem zusammengeführten Katalog bestätigt. Jede Warnung dieses Projekts über beim Zusammenführen „verlorene“ KI-Masken hatte den Schaden übertrieben: Die Entwicklungseinstellungen sagen weiterhin, was jede Maske ist, nur ihre Bildpunkte müssen neu berechnet werden. Das Fenster zeigt die Schritte jetzt direkt nach so einem Zusammenführen und jederzeit unter Aktionen, die Kommandozeile gibt sie aus, und aus „verloren“ wurde überall „in Lightroom neu berechnen“. Außerdem wünschte er die verkleinerten Kopien in einem eigenen Ordner, Auswahl-Bibliotheken, damit im Exportordner liegt, was man öffnet; die Markierung bleibt eine Ebene höher, also sucht alles, was wissen will, ob ein Katalog Exportausgabe ist, jetzt in jedem Ordner darüber. |
| **r43.0.0** | 20.09. | Angeklickt | Vier Dinge aus Andreas' Benutzung der Suite: Eine Kachel soll ihr Werkzeug öffnen, wo immer man sie anklickt; ein Rechtsklick auf eine Bibliothek soll sie in Lightroom öffnen; ein Rechtsklick auf einen Ordner ein Finder-Fenster dort; und ein fertiger Export soll anbieten, die Einstellungen zu behalten. Alle vier waren Dinge, die die Oberfläche hätte abnehmen können und nicht abnahm — der Pfad stand auf der Zeile, und ihn aus einer Tabelle abzulesen, um ihn anderswo einzutippen, ist genau das, wofür es Programme gibt. Das Menü liegt in einem Modul statt in jedem Fenster: sechs Listen in drei Fenstern, und drei Fassungen von „Im Finder zeigen“ wären auseinandergelaufen. |
| **r44.0.0** | 20.09. | Eingefärbt | Andreas bat um ein Fensterdesign auf Basis leichter Türkistöne und fragte, ob das Farbschema einstellbar und im Setting hinterlegt sein könnte. Sieben sind es nun, eine Wahl für die ganze Suite, neben der Sprache gemerkt. Voreingestellt dunkel, denn die Suite steht neben Lightroom, und ein helles Fenster neben einem dunklen ist eine Lampe im Augenwinkel, während man eine Belichtung beurteilt. Zwei Dinge wurden dabei gelernt. Qt löscht den Namen eines Stils in dem Moment, in dem dieser Stil der Stil der Anwendung wird — der Weg zurück zum Systemaussehen lässt sich also nicht als ein zu spät gelesener Name aufbewahren, und ein Test, der auf diesen Namen prüfte, bestand oder scheiterte je nachdem, welche Tests vorher gelaufen waren. Und ein Widget, das sich bei Palettenwechsel neu einfärbt, fragt *innerhalb* von ``setPalette`` nach dem geltenden Schema: Es erst danach zu vermerken hieß, dass die Kacheln des Launchers ihre alte Farbe behielten, während der Rest des Fensters wechselte. Der Kontrast jedes Schemas wird von einem Test geprüft, nicht vom Auge; zwei Akzente waren zu blass und wurden beim ersten Lauf nachgedunkelt. Eines fand nur das Hinsehen: Sobald *irgendein* Stylesheet auf der Anwendung liegt, zeichnet Qt jedes Ankreuzfeld selbst — und ohne eigene Regel ist das ein bloßer Haken ohne Kasten, eine nicht angehakte Zeile zeigt also gar nichts. Das ist r40.0.x noch einmal. Das Farbschema zeichnet sie nun selbst: leer als Umriss, angehakt mit dem Akzent gefüllt. |
| **r44.0.1** | 20.09. | — | Andreas: „der Rechtsklick zum Öffnen einer Bibliothek geht bei mir nicht“. Er ging nie. PySide hält eine an ein Signal gebundene Methode nur schwach, und das Objekt mit dem Menü wurde gebaut, verbunden und dann nirgends aufbewahrt — eingesammelt, sobald das Fenster fertig gebaut war, und die Verbindung mit ihm. Alle sechs Listen in drei Fenstern, stumm seit r43.0.0. Es ist jetzt ein `QObject`, das seiner Tabelle gehört. Die nützlichere Hälfte ist, warum es niemandem auffiel: Jeder Test des Menüs rief die Nachschlagemethode direkt auf, bestand also über einer Funktion, die nichts tat. Nun gibt es einen Test über den ganzen Weg — Signal, Nachschlagen, die Einträge, die zurückkommen — geprüft, indem die Reparatur zurückgenommen und sein Scheitern abgewartet wurde. Ein zweiter zählt unter jeder Liste, die eines hat, ein lebendes Menü. |
| **r44.1.0** | 20.09. | — | Andreas bat darum, die Dokumentation für sich zu prüfen. Vier Prüfungen liefen parallel über beide Sprachbäume, den generischen Prompt, die Historie und den Rückstand, und was sie fanden, war größtenteils Arithmetik, die stillschweigend aufgehört hatte zu stimmen: Die englische README sprach von drei Werkzeugen, die deutsche von zweien, beide Vorlagenzahlen sagten zwölf statt vierzehn, die Statustabellen acht Vorabprüfungen statt neun und einer zehnten, die Build-Datum-Abzeichen standen seit r38 auf dem 17. September, und das Kapitel zur Versionierung zitierte r43.0.0, um zu erklären, wo die einzige Quelle der Wahrheit liegt. Sechs `lrms find`-Optionen waren nirgends dokumentiert. Drei Angaben waren in die andere Richtung falsch — die eigenen Worte dieses Projekts über sein Rechtsklick-Menü sprachen von „sieben Listen in vier Fenstern“, wo es sechs in dreien sind, denn LR-FolderCrafts Fenster hat keines (jetzt O-47). Für jede davon gab es einen Test, der sie hätte fangen sollen und nicht konnte: Die Optionsprüfung stieg genau eine Unterbefehlsebene tief, und die Versionsprüfung war von der Revisionskopfzeile derselben Datei befriedigt, deren Beispiel abgedriftet war. Diese beiden sind repariert, drei weitere kamen hinzu — die Revisionszeilen müssen in Reihenfolge stehen, die Werkzeugzahl im Fließtext muss zu `TOOLS` passen, und die Zahl der Rechtsklick-Listen muss dem Code entsprechen. |
| **r44.2.0** | 01.01.2027 | — | Andreas bat darum, das Projekt auf ein anderes MacBook umzuziehen, auf dem es künftig benutzt und gepflegt wird. `CLAUDE.md` hatte behauptet, mehr als das Repository brauche es nicht. Das stimmte für die Arbeit, nicht für die Werkstatt: Einstellungen, Profile, der Index, das Gedächtnis des Assistenten und die Chats aus zwei Tagen Copilot lagen nur auf einem Rechner, und das Repository ist öffentlich. `scripts/move_mac.py` packt sie privat ein, spielt sie ein, ohne zu überschreiben, richtet beide Umgebungen ein und prüft das Ergebnis. Geprobt in einem frischen Klon mit leerem Home-Verzeichnis. |
| **r44.2.1** | 01.01.2027 | — | Die erste Sitzung auf dem neuen Mac prüfte den Umzug, fand ihn vollständig und daneben drei ältere Fehler. `lrms status` warnte vor verschiedenen Lightroom-Versionen und listete darunter neun Bibliotheken auf demselben Stand: Mitgezählt wurde die Datei, die Lightroom nach einer Aktualisierung liegen lässt und die der Index längst als Kopie kannte. Vier Fenstertests bestanden und brachen danach den Prozess ab, weil sie ein Fenster mit laufendem Hintergrund-Thread offen ließen; aufgefallen ist es erst, als die Suite in Teilen lief. Und das Entwicklungskapitel führte zwei Dinge als unerledigt, die Andreas im August erledigt hatte. |
| **r45.0.0** | 01.01.2027 | Griffbereit | O-47: Der Rechtsklick erreicht LR-FolderCraft und funktioniert damit an acht Stellen in vier Fenstern. Im Rückstand stand „ein Einhängen und zwei Nachschlagefunktionen, kein Entwurf“, und das stimmte fast. Dreierlei wäre beim bloßen Einhängen schiefgegangen: Das Katalogfeld hätte Ausschneiden, Kopieren und Einfügen verloren; Lightroom wäre ein Katalog angeboten worden, in den gerade ein Lauf schreibt; und das Menü behielt die Sprache aus dem Augenblick, in dem das Fenster aufging — ein Fehler, den die drei anderen Fenster seit r43.0.0 trugen. |
| **r46.0.0** | 01.01.2027 | Ortswechsel | O-42: Der Ort des Index lässt sich im Fenster und mit `lrms location` ändern, für die ganze Suite auf einmal. Alle Werkzeuge fragten schon eine einzige Funktion, wo der Index liegt; die Einstellung selbst war daher eine Zeile, die Arbeit steckte in dem, was sie zerstören könnte. Markierungen und Gruppen gibt es nur im Index, also wird er kopiert und geprüft, und das Original bleibt; ein Ort, dessen Laufwerk fehlt, wird gemeldet statt mit einem leeren Index gefüllt; und ein offenes Fenster behält den Index, aus dem seine Treffer stammen. Nebenbei fiel auf, dass `lrms gui --index` dokumentiert, aber wirkungslos war. |
| **r47.0.0** | 01.01.2027 | Aufgeräumt | O-44: Beim Ersetzen eines Exports werden die Vorschauordner genannt, die Lightroom neben den alten gelegt hat, samt Größe, und auf Wunsch mitgelöscht. Ein Blick auf das echte Laufwerk zeigte eine dritte Art, die im Rückstand fehlte, *Smart Previews*, und einen Export, neben dem solche Ordner schon liegen. Dabei stellte sich die Frage, die niemand gestellt hatte: Was, wenn Lightroom den Katalog gerade geöffnet hat? „Ersetzen“ hätte ihn trotzdem gelöscht. Jetzt verweigert es. |
| **r48.0.0** | 01.01.2027 | Stichwort | O-50: Ein fünftes Werkzeug, LR-KeywordCraft, macht aus dem, was die Ordnernamen sagen, Stichwörter. Andreas gab die Regel, das Beispiel und zwei Bedingungen vor: eine Bibliothek auf Lightrooms aktuellem Stand, und zuerst eine Kopie. Was Lightroom schreibt, ist nicht geraten, sondern an zwei seiner eigenen Sicherungen abgelesen, zwischen denen 51.165 Zuordnungen lagen: sechs Tabellen, zwei davon abgeleitet, und kein XMP. Das Undo entfernt die Zeilen des Laufs, statt die Kopie einzuspielen, damit bleibt, was seitdem in Lightroom geschah. Auf exFAT lehnte es zunächst sein eigenes Ergebnis ab, weil SQLite dort nach sauberem Schließen eine `-wal` von einem Byte liegen lässt; was kürzer ist als der Kopf dieses Protokolls, gilt jetzt als leer, auch in LR-CheckVersion. Der Rechtsklick funktioniert an neun Stellen in fünf Fenstern. `move_mac.py` hätte die Katalogkopien aus Laufordnern ins kleine Einstellungspaket gelegt; sie reisen jetzt mit den Sicherungen. |
| **r49.0.0** | 01.01.2027 | Ampel | Beim ersten gemeinsamen Test von LR-KeywordCraft wünschte sich Andreas einen Fortschrittsbalken und eine Ampel für die Prüfung am Ende. Der Balken ist gemessen: Kopieren und Vergleichen der Bibliotheksdatei ist der größte Teil des Wartens, also auch des Balkens. Gelb und Rot sind bewusst getrennt, „abgelehnt, nichts angefasst“ ist nicht „Prüfung fehlgeschlagen“. Derselbe Test kostete das Dock sein Symbol: Das Installationsskript löschte die App bei jedem Update und überschreibt sie jetzt. |
| **r50.0.0** | 01.01.2027 | Brücke | Der gemeinsame Test ist bestanden: Lightroom öffnet ohne jede Meldung, was LR-KeywordCraft geschrieben hat. Andreas' nächster Wunsch war ein Knopf dorthin. Er zog etwas Zweites nach sich: Sobald Lightroom die Bibliothek hat, stimmt „Bereit“ nicht mehr, also schaut das Fenster beim Zurückkehren selbst nach und behält die angekreuzten Ordner. |
| **r51.0.0** | 01.01.2027 | Lektorat | Nach dem ersten Lauf auf einer wirklich benutzten Bibliothek fragte Andreas nach Vorschlägen für bessere Namen, bevor sie Stichwörter werden: Tippfehler, lange Namen, und ein Ersatzbegriff für die Bibliothek. Naheliegend war das Wörterbuch von macOS. An den Ordnernamen von neun echten Bibliotheken fand es zwei, drei Fehler und wollte rund zwanzig Orte und Personen in andere Wörter verwandeln. Verglichen wird jetzt mit dem, was die Bibliothek selbst sagt: ihren Stichwörtern und den übrigen Ordnernamen. Nichts ist vorab angekreuzt. |
| **r52.0.0** | 01.01.2027 | Türschild | O-52: Ordner umbenennen, auf der Platte und in der Bibliothek zugleich, von Andreas vorgeschlagen. Was Lightroom dabei ändert, stand schon in seinen eigenen Sicherungen: sechs umbenannte Ordner, und nur ihr Pfad war anders. Dieselben Kataloge zeigten eine Falle: Auf einem exFAT-Laufwerk besteht `ü` aus zwei Zeichen, auf der internen Platte aus einem, und der Katalog folgt immer der Platte; der neue Name wird deshalb von dort zurückgelesen. Ebenfalls auf Andreas' Vorschlag liegen die gemerkten Berichtigungen jetzt neben der Bibliothek statt in den Einstellungen des Rechners. |
| **r53.0.0** | 01.01.2027 | Fahrtenbuch | Das Umbenennen ist in Lightroom bestätigt. Nach dem Zurücknehmen fragte Andreas nach einer Liste der früheren Läufe und der Möglichkeit, einen oder mehrere zurückzunehmen; bis dahin bot das Fenster nur den letzten an. Die Protokolle enthielten schon alles. Mehrere gehen immer vom neuesten zum ältesten, denn ein zweimal umbenannter Ordner findet nur so zu seinem ersten Namen zurück. |
| **r54.0.0** | 01.01.2027 | Sichtung | O-53, erster Schritt: die Stichwörter, die eine Bibliothek schon hat, auf einer eigenen Seite, mit den Ampelfarben, die Andreas sich gewünscht hat. Rot bleibt zwei Fällen vorbehalten, einer Schreibweise mit klarer Mehrheit gegen sich und demselben Wort zweimal an einer Stelle; eine Liste, die überall rot ist, liest niemand. Dasselbe Wort unter einem anderen Oberstichwort war als rot geplant und wurde gelb, denn Lightroom erlaubt es, und manche machen es mit Absicht. |
| **r55.0.0** | 01.01.2027 | Rotstift | O-53, zweiter Schritt: Stichwörter umbenennen und zusammenführen. In 58 Sicherungen von Lightroom war kein einziges umbenanntes oder gelöschtes Stichwort, an dem es sich hätte ablesen lassen; also hat Andreas jeden Schritt an der Testbibliothek von Hand gemacht, und verglichen wurde vorher und nachher. Lightroom lehnt es ab, auf einen vorhandenen Namen umzubenennen; das Zusammenführen bietet also das Werkzeug und Lightroom nicht. Was nicht zu sehen war, wird abgelehnt: Personen, und Zusammenführen bei Synonymen oder Stichwörtern darunter. |
| **r56.0.0** | 02.01.2027 | Wörterbuch | O-54: ein Wörterbuch hinter den Prüfungen. Bisher fiel ein Tippfehler nur auf, wenn das richtige Wort in der Bibliothek häufiger war; war der Tippfehler häufiger, wurde er sogar als besserer Name vorgeschlagen, und so wurden Ordner umbenannt. Die Rechtschreibprüfung von macOS war in r51 verworfen worden, weil sie Orte und Personen in andere Wörter verwandeln will. Jetzt wird sie gehört, aber nur als Zeuge: höchstens gelb, ausgenommen von *Alle ankreuzen*, mit einem Klick je Wort zum Schweigen gebracht, und mit der Macht, einen falschen Vorschlag zu verhindern |
| **r56.0.1** | 02.01.2027 | Wörterbuch | Bei der Prüfung nach den ersten Berichtigungen an einer echten Bibliothek wurde auch gefragt, was der nächste Lauf ergänzen würde, und vier alte Namen wären zurückgekommen. Drei stammten aus früher gemerkten Entscheidungen, in denen das berichtigte Stichwort neben anderen stand. Sie ziehen jetzt mit; was vorher dort stand, wird aufgehoben, denn am neuen Text allein kann ein Undo ein eingesetztes Wort nicht von einem schon vorhandenen unterscheiden |
| **r56.1.0** | 02.01.2027 | Wörterbuch | Bei geöffnetem Lightroom zeigte LR-KeywordCraft zwei leere Seiten, und Andreas hielt es gleich nach einem Update für defekt; die eine Zeile, die es erklärte, fiel nicht auf. Gewünscht hat er einen Warnhinweis. Es ist ein farbiger Hinweis und kein Dialog, denn das Fenster merkt selbst, wann die Bibliothek frei ist, und ein Dialog wäre nur etwas, das man zusätzlich wegklicken muss |

---

## 22.08.2026 — der Auftrag

Andreas Freund bat um ein Werkzeug, das einen Lightroom-Classic-Ordnerbaum
umsortiert — nach Aufnahmedatum, Kamera, Kalenderwoche, in frei kombinierbaren
Ebenen — **ohne die Katalogverbindung zu verlieren**. Entwicklungseinstellungen,
virtuelle Kopien und Sammlungen mussten überleben.

Zu Beginn getroffene Entscheidungen, die alle weiterhin gelten:

| Entscheidung | Warum |
| --- | --- |
| Die Katalogdatenbank direkt bearbeiten | Es gibt keine Alternative. Das Lua-SDK kann ein Foto nicht zwischen Ordnern verschieben; der Finder kann Dateien verschieben, lässt aber jedes Foto als fehlend zurück; das Ziehen im Ordner-Bedienfeld ist korrekt, aber Handarbeit. |
| Kein Kernmodul weiß von einer Oberfläche | Damit Kommandozeile, Text- und grafische Oberfläche drei dünne Aufsätze über denselben drei Aufrufen sind — und eine vierte nichts kostet. |
| Jede Feature-Erweiterung ist eine Hauptversion | Regel des Auftraggebers. Sie lässt die Revisionsnummer sagen, *wie viel sich geändert hat*, statt wie sorgfältig nummeriert wurde. |
| Doppellizenz GPL v3 und MIT | Anforderung des Auftraggebers. |
| Alles auf Englisch und Deutsch dokumentiert | Anforderung des Auftraggebers. Beide Bäume sind vollständig, nicht einer bei Bedarf übersetzt. |
| Jeden Zwischenstand committen und pushen | Anforderung des Auftraggebers — und sie zahlte sich aus: der Zähler-Defekt unten wurde durch Vergleich getaggter Revisionen diagnostiziert. |

### r1.0.0 — der Kern

Katalog-Leser und -Schreiber, Planer, Ausführung, Journal, Vorabprüfungen, CLI.
Die Schreibfläche wurde auf fünf Anweisungen gegen vier Tabellen festgelegt und
ist seither nicht gewachsen; ein Test hält das fest.

---

## 22.08.2026, nachmittags — die erste echte Bibliothek

Testbibliothek: `2019.lrcat`, 9.489 Fotos, 337 GiB, auf einer externen
exFAT-Platte. Auf Initiative des Auftraggebers wurde vorher eine vollständige
Kopie angelegt.

**Der erste Echtlauf brach bei Datei 850 ab.** Ursache: AppleDouble-Begleiter
unter macOS. Auf exFAT verschiebt der Kernel `._X` beim Umbenennen zusammen mit
`X`, und das Werkzeug verschob es ein zweites Mal — auf eine Datei, die schon
dort lag.

Das ging dann **zweimal schief**:

- **r1.0.1** verschob `._X` ausdrücklich. Genau diese Änderung verursachte den
  Abbruch.
- **r1.0.3** maß nach, was der Kernel auf exFAT tatsächlich tut, und machte das
  Verhalten plattformabhängig: unter macOS den Begleiter in Ruhe lassen; sonst
  ist `._X` eine gewöhnliche Datei, die ein Umbenennen zurücklässt und die
  mitgeführt werden muss.

Die im generischen Prompt festgehaltene Lehre: *Erst messen, was die Plattform
tut, dann dafür kompensieren.*

**r1.0.2** reparierte einen Rückfallpfad, der nie gelaufen war.
`sqlite3.connect()` arbeitet verzögert — die `mode=ro`-Verbindung, die exFAT
nicht unterstützt, scheiterte erst bei der ersten Abfrage, und da war der
`immutable=1`-Rückfall längst übersprungen. Behoben mit einer Prüfabfrage.

### r1.0.4 — gefährlicher Rat, zweimal befolgt

Die Vorabprüfung nannte `.lrcat-wal` und `.lrcat-shm` „veraltete Nebendateien",
die zu entfernen seien. Das ist falsch: ein nicht leeres Write-Ahead-Log enthält
festgeschriebene Transaktionen. Das Werkzeug sagte es, und sein eigener Autor
handelte zweimal danach. Prüfung und Dokumentation wurden korrigiert, und die
FAQ sagt jetzt klar, dass ein nicht leeres WAL niemals gelöscht werden darf.

---

## 22.08.2026, abends — Lightroom verweigert den Katalog

Nach einer Migration, die Erfolg meldete und die Prüfung bestand, **öffnete
Lightroom den Katalog nicht**: „kann aufgrund eines unerwarteten Fehlers nicht
geöffnet werden."

Die Diagnose gelang durch drei Versuche des Auftraggebers:

| | Aufbau | Ergebnis |
| --- | --- | --- |
| Test A | Migrierter Katalog, auf APFS kopiert | Lightroom versucht zu reparieren, öffnet nicht |
| Test B | Originalkatalog auf exFAT | Öffnet, findet aber keine Bilder |
| Test C | Migrierter Katalog, ein Wert zurück nach REAL gecastet | **Öffnet, alle Bilder selektierbar** |

Test C benannte die Ursache exakt. `Adobe_variablesTable.Adobe_entityIDCounter`
war als **TEXT** statt als **REAL** geschrieben worden. SQLite speichert eine
Zahl in einer Spalte ohne strengen Typ bereitwillig als Text; Lightroom nicht.
Ein Wert in einer Zeile, in einer Tabelle, die mit Ordnern nichts zu tun hat,
machte den ganzen Katalog unöffenbar.

**r1.0.5** liest den gespeicherten Typ vor dem Schreiben, schreibt in derselben
Speicherklasse zurück und prüft danach, dass sie sich nicht geändert hat — und
bricht ab, wenn doch. Zwei Tests bewachen das: einer den Zähler, einer die
Zusicherung, dass ein ganzer Lauf nirgends die Speicherklasse einer bestehenden
Zeile ändert.

**r1.0.6** ergänzte die Erkennung bereits durch r1.0.0–r1.0.4 beschädigter
Kataloge, damit eine betroffene Bibliothek benannt wird statt nur zu scheitern.

Zwei weitere Funde aus derselben Episode:

- **Die Prüfung war blind.** Sie las mit `immutable=1`, was das Write-Ahead-Log
  ignoriert — sie bestätigte also eine Sicht, die Lightroom nie zu sehen bekommt.
- **Die Tests schrieben in das echte Konfigurationsverzeichnis des Benutzers.**
  Eine autouse-Fixture lenkt jetzt jeden Benutzerpfad um.

### Die Migration, wiederholt und geprüft

Mit r1.0.5 stellte der Auftraggeber aus der Kopie ein frisches Original her, und
der Lauf wurde wiederholt. Danach wurde unabhängig geprüft: Integritätsprüfung,
Fremdschlüssel, Ordnerbaum, jeder Pfad, Speicherklassen-Drift über 272.962
Zeilen, ein Hash über die Entwicklungs-, Stichwort- und Sammlungstabellen, und
das WAL ausgecheckpointet.

**Lightroom öffnete ihn, und die Bilder waren in ihren neuen Ordnern
selektierbar.**

---

## 22.08.2026, nachts — wie eine gewachsene Bibliothek wirklich aussieht

Die nächste Anforderung: echte Bibliotheken haben Unterordner, und ein Ordner,
der bereits ein Datum trägt, darf weder verschoben noch umbenannt werden. Auf
die Frage, ob das globale Schalter sein sollten, lautete die Antwort:
**fallweise Rücksprache mit dem Operator**.

**r2.0.0** brachte die Ordnerklassifikation — datiert gegen thematisch, mit
einer Granularitätsregel, sodass ein Ordner namens `2019` keine Antwort auf die
Bitte um Tagesordner ist — und den Entscheidungs-Callback, den die Oberflächen
liefern. Der Planer selbst fragt nie.

**r3.0.0** brachte die grafische Oberfläche (PySide6/Qt, vom Auftraggeber
gegenüber den Alternativen gewählt) und Läufe über mehrere Wurzelordner hinweg,
nachdem gefragt worden war, ob das Werkzeug über alle erreichbaren Laufwerke
arbeitet und ob Verschieben auch Umkopieren einschließt. Es tut beides: auf
demselben Volume ein atomares Umbenennen, über Volumes hinweg Kopie,
SHA-256-Prüfung, Löschen.

---

## 23.08.2026, morgens — die Installation, aus Anwendersicht

Drei vom Auftraggeber aus einer echten Installation gemeldete Mängel, von denen
kein Test einen hätte finden können:

- **r3.0.1** — `lrfc` lag nach der Installation nicht im `PATH`. Das
  Installationsskript bearbeitet nun die Startdatei der Shell. (Meine erste
  Überprüfung der Behebung war falsch: `zsh -l -c` liest `.zshrc` nicht.)
- **r3.0.2** — das Fenster war höher als ein kleiner Bildschirm. Die
  Einstellungen scrollen jetzt, die Aktionszeile ist verankert.
- **r4.0.0** — das Installationsskript bewarb `lrfc gui`, ohne PySide6
  installiert zu haben. Es prüft nun jede Komponente durch Importieren und
  bewirbt nur, was tatsächlich funktioniert. Eine `components`-Datei hält fest,
  was gewollt war, damit `--check` „nie installiert" von „defekt" unterscheiden
  kann.

**r4.0.1** — die Vorabprüfung schob Rechteprobleme vor, wenn der Wurzelordner
eines Katalogs nicht mehr existiert. Sie benennt jetzt den nicht verbundenen
Pfad, also das eigentliche Problem.

**r4.0.2** — ein wiederholter `new-tree`-Lauf war keine Nulloperation: ob ein
Foto schon am Ziel lag, wurde durch Pfadvergleich *und* die Forderung nach
In-Place-Platzierung entschieden. Dieselbe Migration zweimal zu fahren plante
daher jede Datei als Verschiebung auf sich selbst und rollte den ganzen Lauf
zurück.

### Der zweite echte Test

Der Auftraggeber schickte die 2019er-Bibliothek erneut durch, diesmal über die
GUI nach `Kamera/Jahr/Monat/Tag`. Lightroom öffnete das Ergebnis anstandslos.
Danach bearbeitete er ein Foto, um zu bestätigen, dass die Bibliothek wirklich
arbeitsfähig ist — die Entwicklungshistorie von 2022 war intakt.

---

## 23.08.2026, mittags — der Masterkatalog

Eine zweite Bibliothek, `Masterkatalog.Neu.lrcat`, 51.049 Fotos, auf einem
anderen Laufwerk, mit wirklich komplexer Struktur: 16 thematische Ordner
(`_extern`, `_fineart`, `_in_Arbeit/2020…2026`, `raw2020…raw2026`) und 23
datierte Ordner mit Zusatztext unter `raw2026`.

Zwei Dinge standen fest, bevor irgendetwas lief:

- **Der Katalog ist nicht verbunden.** Er verzeichnet
  `/Volumes/LR_Master/mobileRAW/`, während das Laufwerk als
  `/Volumes/Extreme Pro` eingebunden ist; 0 von 51.049 Pfaden lösen auf. Die
  Kopie selbst wurde als vollständig nachgewiesen — alle 51.049 Dateien unter
  dem ersetzten Pfad vorhanden, eine Stichprobe von 300 Dateien durchweg nicht
  leer. Vor jedem Lauf muss in Lightroom neu verknüpft werden.
- **Fünf der sechs Wurzelordner enthalten überhaupt keine Dateien** —
  Importreste.

Auf die Frage, was mit der Struktur geschehen soll, benannte die Antwort vier
verschiedene Absichten über 39 Ordner. Das vorhandene Vokabular konnte sie nicht
ausdrücken — daraus wurde **r5.0.0**:

- `resort`, eine Aktion, die einen Ordner *an seiner Stelle* neu aufbaut, unter
  seinem eigenen Elternordner — weder `consolidate` noch `sort-inside` konnten
  das sagen;
- `{folder_label}`, der Zusatztext hinter dem Datum eines Ordnernamens, mit
  wegfallenden leeren Ebenen, damit der Platzhalter als eigene Ebene taugt;
- eine geordnete Regelliste, erste passende gewinnt, sodass 39 Ordner fünf
  Zeilen sind;
- das Verschiebeprotokoll neben der Bibliothek (O-24) und die Vorbereitungsseite
  (O-21, O-22).

### Ein Fehler, den die Simulation fing

Die Simulation der neuen Regeln gegen eine Arbeitskopie des Masterkatalogs —
bevor ein einziges Byte geschrieben wurde — zeigte, dass `resort` jedes Foto
nach seinem eigenen Datum einsortierte und damit
`2026-06-27 Test 150mm Spiegelobjektiv` zerriss, weil zwölf Aufnahmen vom
Vorabend stammten. Genau das, was der Auftraggeber ausgeschlossen hatte.

`--mismatch-action leave` regiert jetzt auch `resort`. Vorher 1 von 23 Sessions
aufgesplittet, danach 0. **Der Fehler ist in den Zahlen unsichtbar und tritt in
keinem synthetischen Katalog auf** — nur eine echte Bibliothek hat eine Session
über Mitternacht.

### Und einer, der beim Lesen der Ausgabe auffiel

Beim Prüfen dieses Berichts auf Deutsch zeigte sich, dass
`lrfc --lang de plan X` auf Englisch lief. Jeder Unterbefehl deklariert die
globalen Schalter erneut, und die Vorgabe eines Unterbefehls überschreibt, was
die oberste Ebene bereits geparst hatte. Auch `--debug` vor dem Unterbefehl
wurde stillschweigend ignoriert — seit r1.0.0.

---

## 23.08.2026, nachmittags — Klartext

Zwei Fragen des Auftraggebers, die je eine Lücke trafen.

**„Wird nach dem Plandurchlauf ausgewiesen, welche Ausnahmen gefunden wurden,
damit man darauf seine Präferenzen hinterlegen kann?"** — Nur unzureichend.
Warnungen standen in derselben Zeile wie die Zahlen, und die Ausnahmen waren
*eine* Zahl „Übersprungen". Das ist so gut wie keine Auskunft. **r6.0.0** gibt
jeder Ursache einen eigenen Eintrag mit Dateizahl, Beispielen und der Option,
die sie steuert — in der GUI eine eigene Tabelle, in der CLI eine eigene
Rubrik.

**„Wir haben keine Historie-Datei."** — Stimmte. Dieses Dokument ist die
Antwort darauf.

Beim Prüfen der neuen Ausgabe fielen zwei Altlasten auf: `lrfc --lang de plan X`
lief auf Englisch, weil jeder Unterbefehl die globalen Schalter neu deklariert
und deren Vorgaben überschreiben, was die oberste Ebene bereits geparst hatte
(seit r1.0.0, `--debug` ebenso). Und die deutschen Meldungen benutzten „ue/oe/ae"
statt Umlauten, während die GUI-Texte echte verwendeten — auf dem Bildschirm
standen beide nebeneinander.

**r6.1.0** nummerierte die Dokumente nach Gewichtung, auf Wunsch des
Auftraggebers, in beiden Sprachen mit denselben Nummern.

---

## 23.08.2026, später Nachmittag — die Rückfahrkarte

Zwei weitere Wünsche, und der zweite war der gewichtige.

**„Kann man einen thematischen Ordner unverändert an den neuen Ort
verschieben?"** — Konnte man nicht; jede Aktion sortierte entweder den Inhalt
oder ließ ihn liegen. Die Aktion `relocate` füllt die Lücke, für Material, das
mitkommen soll, ohne angefasst zu werden.

**„Könnten wir eine Roll-Back-Funktion machen?"** — Es gab sie seit r1.0.0, und
erreichbar war sie nur über die Kommandozeile. Eine Rückabwicklung, die der
Anwender aus dem Fenster, das er tatsächlich benutzt, nicht erreicht, ist eine,
die er im Ernstfall nicht hat — also kam **Lauf rückgängig machen…** in die
Menüleiste. Zurücknehmen heißt Dateien und Katalog gemeinsam: die
Verschiebungen in umgekehrter Reihenfolge, die angelegten Ordner entfernt,
sofern leer, und der Katalog aus der Sicherung genau dieses Laufs.

Den ersten `relocate`-Test gegen einen verschachtelten Ordner zu schreiben legte
einen älteren Fehler offen: Ein Regelmuster traf immer nur Ordner direkt
unterhalb der Wurzel, `_extern` also `_extern`, aber nicht `raw2019/_extern`.
Kein Lauf hatte das gezeigt, weil der Masterkatalog `_extern` zufällig ganz oben
führt.

---

## 23.08.2026, Nachmittag bis Nacht — was das Benutzen zutage fördert

Von r7 bis r16 kam kaum eine Revision aus einer Planung. Fast jede entstand,
weil der Auftraggeber das Werkzeug benutzte und etwas nicht stimmte.

**Was die Oberfläche nicht hergab.** Der Zielordner war nicht erreichbar, weil
Feld und Schaltfläche gesperrt *aussahen* (r7.0.0). Die Teiler zwischen den
Bereichen waren praktisch unsichtbar (r7.1.0). Die Menüeinträge fehlten unter
macOS ganz, weil Qt dort keine Aktionen direkt an der Menüleiste unterstützt
— damit war das eben erst eingebaute Rückgängigmachen unerreichbar (r8.0.1).
Und die frisch gewählte Marke war nirgends zu sehen, weil macOS keine Symbole
in Fenstertitelleisten zeigt (r10.1.0). Vier Mal dasselbe Muster: gebaut,
vorhanden, unbenutzbar.

**Was erst echte Daten zeigten.** Ein Regelmuster traf nur Ordner direkt unter
der Wurzel (r8.0.0). `leave` ließ unter `new-tree` nichts liegen, weil es
identisch mit `relocate` war (r13.0.1). Die Laufakte nannte die Regeln nicht,
die den Lauf geformt hatten — das Ergebnis war aus der Aufzeichnung nicht
erklärbar (r13.0.4). Aus `Straße` wurde `Strae`, das ß verschwand ersatzlos
(r14.0.0). Und die Behebung dafür lief ins Leere, weil macOS Dateinamen zerlegt
liefert und die Zeichentabelle nie traf (r14.0.1).

**Zwei Tests, die das Falsche festhielten.** Der ASCII-Test behauptete
`"Grun Strae"` als Sollzustand — er hat den Fehler nicht gefunden, sondern
festgeschrieben. Und der Test zur Umschrift war mit einem Quelltext-Literal
geschrieben, das die zerlegte Form gar nicht erzeugen kann.

**Und Behebungen, die schlimmer waren als der Fehler.** Um einen überholten
Plan abzuweisen, reichte ich eine Kennung per Lambda um den Slot — damit verlor
die Verbindung ihren QObject-Empfänger, Qt machte sie direkt statt eingereiht,
und Widgets entstanden im Arbeitsthread. Die Ordnerentscheidungen funktionierten
danach stumm nicht mehr (r15.0.2). Und der erste Erkenner für abgebrochene Läufe
las den Zustand aus Pfaden; ein späterer Lauf ins selbe Ziel machte daraus einen
Fehlalarm, der gesunde Bibliotheken blockierte (r16.0.1).

**Wächter statt Vorsätze.** Dreimal war die Antwort nicht eine Behebung, sondern
eine Prüfung, die den Rückfall unmöglich macht: dass jede Aktion, jeder
Platzhalter und jeder Schalter in beiden Sprachbäumen steht (r11.0.0); dass
beide Oberflächen dieselben Einstellungen setzen können und jede schreibende
Oberfläche Voraussetzungen, Verlauf und Rückgängig anbietet (r15.0.0); und dass
diese Historie jede ausgelieferte Revision nennt.

**Zuletzt der Abbruch.** Beim automatisierten Steuern der Oberfläche beendete
ich selbst einen Prozess mitten in einer Rücknahme: 27.660 Dateien zurück,
23.050 noch am neuen Ort. Reparabel, weil der Katalog zuletzt zurückgespielt
wird — aber nichts im Werkzeug sagte es oder half. Daraus wurde r16.0.0.


---

## 30.08.2026 — das Fenster passte nicht mehr in ein Fenster

Andreas meldete, die Einstellungen seien zu viele für ein Fenster. Sie waren
es. Alles lag übereinander in einer scrollenden Spalte: Das Fenster zeigte den
Katalog und verbarg Struktur, Optionen und Regeln unterhalb des sichtbaren
Randes, hinter einer Bildlaufleiste, auf die zu kommen niemand Anlass hatte.

Bemerkenswert daran ist die Vorgeschichte. Genau dieses Problem war schon
einmal gemeldet worden — damals als „die aufklappbaren Bereiche sind schwer zu
finden" —, und die Antwort war, die Trenner griffiger zu machen: breiter, mit
Linie, Mauszeiger und Tooltip. Ein besserer Griff an der falschen Form. Erst
r18.0.0 änderte die Form.

**r18.0.0 „Übersicht"** gliederte das Fenster in fünf Reiter, einen je
Arbeitsschritt, und ließ Marke, Profilzeile, Protokoll und Schaltflächen
stehen. Das Protokoll blieb bewusst außerhalb der Reiter: Dort erscheinen
Fehler, und ein Fehler hinter einem Reiter ist ein Fehler, den niemand sieht.
Die Schaltflächen bekamen die Reihenfolge der Arbeit und einen Strich zwischen
Vorwärts und Rückwärts — *Rückgängig* hatte neben *Ausführen* gestanden, als
wäre es der nächste Schritt.

Beim Bauen entstand prompt ein neuer Fall desselben Fehlers: Nach einem Plan
holt das Fenster den Ergebnis-Reiter nach vorn, was sinnvoll ist — nur plant
eine Regeländerung *automatisch* neu, und so hätte es den Anwender bei jeder
Regel aus der Ordnertabelle geworfen. Dasselbe Drängeln in anderem Gewand.

Die Profile wurden im selben Zug geradegezogen. Ein Profil entstand bis dahin
dadurch, dass man einen noch nicht vergebenen Namen eintippte und *Speichern*
drückte — nicht zu erraten, und ein Tippfehler legte stillschweigend ein
zweites an.

Nebenbei: Die Testsuite lief zehn Minuten statt achtzehn Sekunden. Ein Test
hing an einem modalen Warnhinweis, und das war mir als „die GUI-Tests sind eben
langsam" durchgegangen.

## 15.09.2026 — vier Wünsche, und welcher zuerst fallen musste

Andreas kam mit vier Vorhaben: Stichwörter automatisiert bearbeiten, sie aus
Datei- und Ordnernamen ableiten, aus einer Recherche einen neuen Katalog bauen,
und einen Stichwortkatalog über alle Bibliotheken. Ausdrücklich mit der Bitte,
erst abzustimmen und zu dokumentieren.

Die Prüfung vorab an den echten Katalogen entschied drei der vier Punkte:

| Frage | Befund |
| --- | --- |
| Wie viele Bibliotheken? | **48** über mehrere Laufwerke, zusammen ~135.000 Bilder |
| Stichwort-Hierarchie | höchstens zwei Ebenen; `genealogy` ist ein ID-Pfad mit Stellenzahl-Präfix — 577 von 577 lasen sich so |
| Zählerpflege | `imageCountCache` ist `-1`, Lightroom rechnet selbst nach |
| Kopien erkennbar? | ja, über `Adobe_images.id_global` — der Versuch fand ein Paar mit **unterschiedlicher Bildzahl** (3296/3298) |

**Der erste Wunsch wurde ganz zurückgestellt**, auf Andreas' Entscheidung. Der
Grund verdient es, festgehalten zu werden: Das Werkzeug ist deshalb so sicher,
weil es **keine Fotozeile anfasst**. Stichwörter hängen über
`AgLibraryKeywordImage` unmittelbar an den Bildern und brechen mit dieser
Zusage. Der Index dagegen liest nur.

**r19.0.0 „Fundort"** brachte den Index: 47 Bibliotheken, 183.407 Fotos, 1.054
Stichwörter, in 26 Sekunden eingelesen, ohne eine einzige Bilddatei zu öffnen.
Ein Wächtertest sperrt das neue Paket vom Ordner-Pfad ab — `cli.py`,
`planner.py`, `executor.py` und `folders.py` dürfen es nicht einmal
importieren.

Die Kopienerkennung war die lehrreichste Stelle. Der erste Entwurf verglich
einen Hash über eine Stichprobe von Foto-UUIDs. Das funktionierte an den echten
Katalogen — und **nur mit Glück**: Sortiert man nach UUID, verteilen sich
später hinzugekommene Fotos zufällig über die Stichprobe. Ein Test mit einer
Bibliothek aus *drei* Fotos deckte es auf. Aufnahmereihenfolge plus
Überlappungsprüfung statt Gleichheit brachte die Zahl erkannter Kopien von drei
auf sechs, alle echt.

Der Export geht bewusst rückwärts: nicht einen Katalog schreiben, sondern den
vorhandenen kopieren und aus der Kopie entfernen, was nicht gewählt war. Was
übrig bleibt, hat Lightroom selbst geschrieben.

## Was die echten Tests gezeigt haben

Alle Läufe gegen `Masterkatalog.Neu.lrcat`, 51.049 Fotos, 2,36 TB, sofern nicht
anders vermerkt.

| Datum | Bibliothek | Was gefahren wurde | Ergebnis |
| --- | --- | --- | --- |
| 22.08. | `2019.lrcat`, 9.489 | erster Echtlauf | Abbruch bei Datei 850 — AppleDouble-Kollision |
| 22.08. | `2019.lrcat` | Wiederholung | gelaufen und geprüft, **Lightroom verweigerte den Katalog** |
| 22.08. | `2019.lrcat` | nach r1.0.5 | gelaufen, **Lightroom öffnete**, Bilder selektierbar |
| 23.08. | `2019.lrcat` | `Kamera/Jahr/Monat/Tag` über die GUI | geöffnet, danach Foto bearbeitet |
| 23.08. 11:40 | Masterkatalog | `{yyyy}/{mm}/{dd}`, CLI | 51.049 verschoben, Lightroom öffnete, zurückgenommen |
| 23.08. 16:52 | Masterkatalog | kumulative Datumsebenen | geprüft, zurückgenommen |
| 23.08. 17:34 | Masterkatalog | alle vier Ordneraktionen zugleich, Waisen | geprüft, zurückgenommen |
| 23.08. 18:50 | Masterkatalog | GUI mit Einzelentscheidungen | geprüft, zurückgenommen |
| 23.08. 20:25 | Masterkatalog | GUI, ASCII-Namen | zeigte, dass die Umschrift nicht griff |
| 23.08. 21:05 | Masterkatalog | GUI nach r14.0.1 | `Voelki` korrekt, zurückgenommen |
| 23.08. 21:35 | Masterkatalog | **TUI**, schreibend | 50.709 verschoben, über `Strg+Z` zurückgenommen |
| 23.08. 21:40 | Masterkatalog | **CLI**, `{folder_label}` + `refile` | deckte die Verdopplung auf |
| 23.08. 22:24 | Masterkatalog | **GUI** nach r15.0.2 | geprüft, zurückgenommen |
| 23.08. 22:31 | Masterkatalog | CLI, **nach 35 s abgeschossen** | 13.605 bewegt, `resume` stellte alles zurück |
| 23.08. 22:41 | Masterkatalog | **TUI** nach r16.0.1 | geprüft, über `Strg+Z` zurückgenommen |
| 23.08. 22:46 | Masterkatalog | TUI, **nach 45 s abgeschossen** | über `Strg+E` aus der TUI wiederaufgenommen |
| 30.08. | GUI nach r18.0.0 | Fenster in Reitern, Profile anlegen/löschen | 633 Tests, von Andreas im Einsatz bestätigt |
| 15.09. | **48 Kataloge**, mehrere Laufwerke | erster Index-Durchlauf | 43 von 54 scheiterten — Cursor-`lastrowid` nach dem Kind-Insert |
| 15.09. | dieselben | nach der Behebung | 47 Bibliotheken, 183.407 Fotos, 1.054 Stichwörter in 26 s |
| 15.09. | dieselben | Kopienerkennung über Gleichheit | 3 Kopien — wie sich zeigte, mit Glück |
| 15.09. | dieselben | über Überlappung, Aufnahmereihenfolge | **6 Kopien**, alle echt (`_Archiv`, `-v13`) |
| 15.09. | `shootings.lrcat`, 6.043 | Export: Kopie auf 7 Fotos verkleinert | 10,0 MB statt 78,3 MB, Original bitgleich |
| 15.09. | `shootings.lrcat`, 6.043 | Export in Lightroom geöffnet | **7 Fotos samt Bearbeitungen** — O-29 belegt, nach drei Anläufen |
| 17.09. | 9 Bibliotheken, `Extreme Pro` | Index erneut einlesen, Markierungen behalten | Kuratierung über Foto-UUID wieder angehängt — die Kaskade hatte sie seit r21 stillschweigend gefressen |
| 18.09. | 2 verkleinerte Kopien | erstes Zusammenführen, in Lightroom geöffnet | ein Katalog, Bearbeitungen unversehrt — nachdem `owningModule` fast vier Tabellen gekostet hätte |
| 18.09. | 2 Kopien **mit KI-Masken** | Zusammenführen mit Maskendaten | die dateiweise Kopie hatte alle Masken außer denen der ersten Bibliothek stillschweigend verloren; stattdessen verweigert |
| 18.09. | 9 Bibliotheken | `lrcheck report` | drei Lightroom-Stände in einer Sammlung: 1400000, 1500000, 1504001 |
| 18.09. | dieselben, nach der Aktualisierung | Stand aus der Datei statt aus dem Index | alle neun auf 1504001; der Index nannte noch die alten — daher `index_behind` |
| 18.09. | dieselben | `lrcheck report --health` | 14.103 Dateien in einer Bibliothek als fehlend gemeldet — das Laufwerk heißt `/Volumes/LR_Andy/`, eingehängt ist `/Volumes/Extreme Pro/` |
| 18.09. | dieselben | Zustand, nachdem beides unterschieden wird | stattdessen „2 Stammordner nicht erreichbar“: wahr und verwertbar |
| 18.09. | 4 Kopien in `_TEST` | „Ersetzen“ über einen vorhandenen Export | `FileNotFoundError: '._meta'` — macOS entfernt einen AppleDouble mit seinem Partner, mitten im Durchlauf |
| 18.09. | echter Maskenspeicher auf exFAT | `shutil.rmtree` gegen `remove_tree` | das einfache rmtree scheitert dort (`._000028.sst`), das neue räumt ihn ganz ab |
| 18.09. | 4 Bibliotheken, 83 lila Fotos | Export + Zusammenführen, erster vollständiger Lauf | `unable to open database file` — die eigenen Exportkopien waren als Bibliotheken eingelesen worden |
| 18.09. | dieselben, nach r37 | Export + Zusammenführen | 83 Fotos in einem Katalog, 149 Ordner, 13 Sammlungen, 159 Stichwörter, Integrität in Ordnung |
| 18.09. | dieselben, nach r38 | Zusammenführen, Speicher nach Bedarf gewählt | 515 MB aus `shootings` statt 5,7 GB aus einer Bibliothek ohne Masken — **nichts blieb zurück** |
| 18.09. | 9 Bibliotheken, Indexkopie | Laufwerk eine Stelle daneben eingehängt | vor der Reparatur 0 von 9 erreichbar, **danach 9 von 9**, ohne einen Katalog zu öffnen |
| 19.09. | der Wertedialog, Andreas' Mac | auf dem echten macOS-Stil (Qt 6.10) gerendert | ein Kästchen nur in der ersten Zeile; in Fusion in jeder, hell und dunkel |
| 19.09. | 9 Bibliotheken, Entwicklungseinstellungen | Maskeneinträge gegen Lightrooms eigene Namen | Untertyp 1 = *Motiv* (22), 2 = *Himmel* (42), 0 ohne Kategorie = *Objekt* (37), Kategorien 22, 20036, 50005, 50006 — eins zu eins |
| 19.09. | dieselben | erste Erkennung | alle 85 KI-Masken unter „sonstige“: der Untertyp steht *vor* `What` |
| 19.09. | eine Kopie des Index, alle 9 | nach r41.0.0 neu eingelesen | 4 s; 64 Fotos mit KI-Maske, 37 Himmel, 14 Objekt, 8 Motiv; 1.215 Schwarzweiß |
| 19.09. | zusammengeführter Katalog, Lightroom Classic | KI-Einstellungen aktualisieren (⌥⌘U), durch Andreas | **die KI-Masken, deren Daten zurückgeblieben waren, wurden neu berechnet** |
| 20.09. | die Werteliste, mit gesetztem Farbschema gezeichnet | Ankreuzfelder unter einem Anwendungs-Stylesheet | bloße Haken, **gar kein Kasten** — Qt zeichnet das Feld selbst, sobald irgendein Stylesheet existiert |
| 20.09. | jede Liste, die eines anbietet, Andreas' Mac | das mit r43.0.0 ausgelieferte Rechtsklick-Menü | **nirgends geschah etwas** — das tragende Objekt war eingesammelt worden, die Verbindung mit ihm |
| 20.09. | dieselben, nach r44.0.1 | der Rechtsklick, durch Andreas | öffnet die Bibliothek, zeigt sie im Finder — im Gebrauch bestätigt |
| 20.09. | die ganze Suite, durch Andreas | die Farbschemata aus r44.0.0 im täglichen Gebrauch | bestätigt: „das mit den Farben gefällt mir“ |
| 01.01.2027 | synthetischer Katalog, der neue Mac | die Menüs aus r45.0.0 im echten macOS-Stil gezeichnet | Einfügen bleibt, *In Lightroom öffnen* während eines Laufs grau; **von Andreas noch nicht angeklickt** |
| 01.01.2027 | eine Kopie des echten Index, 45.063 Fotos | auf ein exFAT-Abbild kopiert, dort gelesen, Abbild getrennt | gleicher Inhalt; danach als fehlend gemeldet und **kein leerer Index angelegt**; von Andreas noch nicht benutzt |
| 01.01.2027 | eine Kopie der echten Vorschauen des Exports `lila`, auf einem exFAT-Abbild | von r47.0.0 genannt und entfernt | 104 MB in 338 Einträgen weg, die Datei daneben unberührt; die Originale auf dem Laufwerk nur gelesen |
| 01.01.2027 | Kopien zweier echter Bibliotheken | LR-KeywordCraft auf alle Ordner, 20.128 und 34.180 Zuordnungen, danach zurückgenommen | jeweils unter einer Sekunde; nur die sechs erwarteten Tabellen geändert, ein zweiter Plan fand nichts Fehlendes; nach dem Undo weichen nur Id-Zähler, Zeitstempel und Zeilennummern ab |
| 01.01.2027 | dieselben auf einem exFAT-Abbild | geschrieben und zurückgenommen | das Undo lehnte zuerst wegen einer `-wal` von einem Byte ab; behoben, wiederholt, gleiches Ergebnis. **Noch nicht in Lightroom geöffnet** |
| 01.01.2027 | eine Testbibliothek mit 20 kopierten Fotos, durch Andreas | in Lightroom geöffnet, dann LR-KeywordCraft r48.0.0 auf alle Ordner | 61 Zuordnungen und 13 neue Stichwörter, Tabelle für Tabelle mit der Sicherung verglichen: nur die erwarteten sechs Tabellen geändert |
| 01.01.2027 | dieselbe Bibliothek, durch Andreas in Lightroom | nach dem Lauf geöffnet, ein Stichwort von Hand ergänzt, geschlossen, Lauf mit r49.0.0 zurückgenommen, wieder geöffnet | **bestätigt**: keine Meldung, neue Stichwörter da; danach alle 61 Zuordnungen und 13 Stichwörter weg, das von Hand ergänzte geblieben |
| 01.01.2027 | **die erste wirklich benutzte Bibliothek**, durch Andreas | LR-KeywordCraft r50.0.0 auf einen Ordner mit 44 Fotos; danach in Lightroom geöffnet und geschlossen; anschließend nur lesend mit der Sicherung verglichen | genau 220 neue Zuordnungen und 5 neue Stichwörter, keine frühere Zuordnung verändert oder verloren, Katalog unbeschädigt |
| 01.01.2027 | neun echte Bibliotheken, nur gelesen | die Namensprüfung aus r51.0.0 auf alle Ordner | 35 Hinweise bei 113 Texten in der größten Sammlung, darunter mehrere echte Tippfehler; in den übrigen je höchstens einer. Mindestens einmal war das vorhandene Stichwort die falsche Schreibweise. **Von Andreas noch nicht benutzt** |
| 01.01.2027 | zwei Sicherungen einer echten Bibliothek, von Lightroom selbst angelegt, nur gelesen | dazwischen sechs Ordner mit 766 Fotos in Lightroom umbenannt | nur `pathFromRoot` geändert, Zeile und Ids dieselben; an keinem Foto eine Änderung, die vom Umbenennen käme |
| 01.01.2027 | eine Kopie der Testbibliothek samt Fotos auf einem exFAT-Abbild | vier Ordner in einem Lauf umbenannt, ineinander liegende, mit Umlauten und nur in der Großschreibung geändert; danach zurückgenommen | nur `AgLibraryFolder` geändert, Schreibweise in Katalog und Platte gleich, Begleitdateien mitgewandert; danach jede Tabelle und jeder Pfad wie vorher |
| 01.01.2027 | die Testbibliothek, durch Andreas, r52.0.0 | einen Ordner umbenannt, in Lightroom geöffnet, zurückgenommen, wieder in Lightroom geöffnet; danach nur lesend mit beiden Sicherungen verglichen | **bestanden**: vom Werkzeug nur `AgLibraryFolder` geändert, alles andere sind Lightrooms eigene Anzeige-Einstellungen; alle 20 Fotos am verzeichneten Ort, Katalog unbeschädigt |
| 01.01.2027 | neun echte Bibliotheken, nur gelesen | jedes Stichwort von r54.0.0 beurteilt | 3 rot, dem Anschein nach alle echte Tippfehler; 32 gelb, meist an keinem oder nur an einem Foto. Andreas hat die Liste noch nicht durchgesehen |
| 01.01.2027 | die Testbibliothek, durch Andreas in Lightroom | ein Stichwort umbenannt, einen vorhandenen Namen versucht, ein anderes allen 20 Fotos gegeben, eines allen abgenommen; vorher und nachher verglichen | Umbenennen ändert nur die Zeile des Stichworts; ein vorhandener Name wird abgelehnt; Abnehmen entfernt die Zeilen und senkt die abgeleiteten Tabellen. Das Löschen eines Stichworts selbst war nicht zu sehen, seine Zeile stand noch da |
| 01.01.2027 | Kopien zweier echter Bibliotheken und der Testbibliothek, zwei davon auf einem exFAT-Abbild | mit r55.0.0 umbenannt, zusammengeführt und aufgeteilt, bis zu 1.442 Fotos, dann zurückgenommen | nur die sechs erwarteten Tabellen geändert; danach alle Stichwörter und Zuordnungen wie zuvor |
| 01.01.2027 | die Testbibliothek, durch Andreas, r55.0.0 | ein Stichwort umbenannt, ein anderes zusammengeführt, je 20 Fotos; in Lightroom geöffnet, beides zurückgenommen, wieder geöffnet; danach nur lesend verglichen | **bestanden**, keine Meldung von Lightroom; Stichwörter, Zuordnungen, Ordner, Dateien und gespeicherte Metadaten wie vor dem Test |
| 02.01.2027 | eine echte Bibliothek mit 15.555 Fotos, durch Andreas, r55.0.0 | 8 Ordner mit 854 Fotos umbenannt, danach in Lightroom geöffnet; anschließend nur lesend verglichen | jedes Foto am neuen Ort gefunden, Stichwörter und Bearbeitungen unverändert |
| 02.01.2027 | eine zweite echte Bibliothek mit 10.054 Fotos, durch Andreas, r55.0.0 | Stichwörter ergänzt, danach in Lightroom geöffnet; anschließend nur lesend verglichen | 34.180 Zuordnungen und 20 Stichwörter neu, genau die aus dem Journal; nichts verloren |
| 02.01.2027 | Kopien beider, r56.0.0 | das Wörterbuch nach allen Stichwörtern und Ordnernamen gefragt | je unter einer Sekunde; 7 bekannte Tippfehler gefunden, dazu einige Orts- und Personennamen angezweifelt |
| 02.01.2027 | noch einmal die erste davon, durch Andreas, r55.0.0 und r56.0.0 | 13 Stichwörter in sechs Läufen berichtigt, 7 umbenannt oder zusammengeführt und 6 aufgeteilt; die Läufe an einer Kopie nachgerechnet und nur lesend verglichen | jede Zuordnung wie erwartet, nichts doppelt oder verwaist; 8 weitere Ordner umbenannt, jede Datei an ihrem Platz; danach in Lightroom geöffnet, **keine Meldung** |

Jeder Zyklus endete bitidentisch am Ausgangszustand: zehn Katalogtabellen, alle
Pfade und alle 51.063 Dateien auf der Platte.

**Die meisten Fehler, die zählten, fanden echte Läufe, nicht die Testsuite.**
Deren Aufgabe ist es, sie behoben zu halten — inzwischen mit 1.240 Tests. Das
Muster hielt bis zum Schluss: Jeder Eintrag ab dem 17. September begann damit,
dass Andreas das Werkzeug benutzte und berichtete, was er sah.

## Siehe auch

- [CHANGELOG.md](https://gitlab.com/andy-freund/LR-CompanionSuite/-/blob/main/CHANGELOG.md) — was sich je Revision geändert hat
- [13-offene-punkte.md](13-offene-punkte.md) — was bekanntermaßen fehlt
- [14-prompts.md](14-prompts.md) — der ursprüngliche Auftrag und der generische Prompt
- [10-entwicklung.md](10-entwicklung.md) — wie die Arbeit fortgesetzt wird
