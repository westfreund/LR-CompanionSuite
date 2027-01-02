# Architektur

**Revision r56.0.0 · Build-Datum 2027-01-02**

## Leitregel

**Kein Kernmodul weiß etwas von einer Benutzeroberfläche.** Alles unterhalb von
`cli.py` und `tui/` ist reine Logik auf Datenobjekten. Genau das macht eine
spätere GUI zu einer Frage des zusätzlichen Frontends, nicht der zweiten
Implementierung.

```
                    ┌──────────┐   ┌──────────┐   ┌──────────┐
   Frontends        │  cli.py  │   │  tui/    │   │  gui/    │
                    └────┬─────┘   └────┬─────┘   └────┬─────┘
                         └──────────────┼──────────────┘
                                        ▼
                    ┌────────────────────────────────────────┐
   Orchestrierung   │  planner.build_plan  →  Plan           │
                    │  safety.preflight    →  PreflightResult│
                    │  executor.execute    →  RunResult      │
                    └───────────────┬────────────────────────┘
                                    ▼
                    ┌───────────────────────────┬────────────┐
   Domäne           │  rules  (Templates)       │  config    │
                    └───────────────┬───────────┴────────────┘
                                    ▼
                    ┌────────────────────────────────────────┐
   Persistenz       │  catalog/  db · model · reader · writer│
                    │  journal · logging_setup               │
                    └────────────────────────────────────────┘
```

Die Daten fließen in eine Richtung: `Settings` → `Plan` → `RunResult`. Jedes
davon ist ein einfaches Datenobjekt, das sich serialisieren, ausgeben,
speichern und vergleichen lässt.

## Verzeichnisaufbau

```
LR-FolderCraft/
├── README.md  README.de.md          Projektstartseiten, EN und DE
├── CHANGELOG.md                     Revisionshistorie
├── LICENSE  LICENSE-MIT  LICENSE-GPL-3.0
├── pyproject.toml                   Paketierung, Einstiegspunkte, ruff, pytest
├── requirements.txt requirements-dev.txt
├── .gitlab-ci.yml                   Lint, Tests auf 3.9-3.13, Build
│
├── src/lrcompanion/
│   ├── version.py                   Revision, Build-Datum, Banner  (einzige Quelle)
│   ├── logging_setup.py             Logdatei, --debug, nummerierte STEP-Spur
│   ├── config.py                    Settings, Validierung, JSON-Profile
│   ├── rules.py                     Platzhalter, Vorlagen, Namensbereinigung
│   ├── folders.py                   erkennt vorhandene Ordner und ihre Art
│   ├── planner.py                   Plan, PlannedMove, Anker, Konflikte
│   ├── safety.py                    Vorprüfungen
│   ├── executor.py                  Backup, Transaktion, Bewegungen, Rollback, Undo
│   ├── journal.py                   Append-only-Journal im JSON-Lines-Format
│   ├── resume.py                    Fortsetzen eines Laufs, den der Prozess nicht überlebte
│   ├── runs.py                      die neben einem Katalog vermerkten Läufe
│   ├── movelog.py                   das lesbare Protokoll neben der Bibliothek
│   ├── orphans.py                   Dateien unter einem Stammordner, die der Katalog nie kannte
│   ├── exceptions_report.py         alles, was ein Lauf nicht tun konnte, an einer Stelle
│   ├── report.py                    Text-/JSON-/CSV-Ausgabe, zweisprachig
│   ├── cli.py                       argparse-Frontend
│   ├── catalog/
│   │   ├── db.py                    Verbindungen, Validierung, ID-Vergabe
│   │   ├── model.py                 RootFolder, Folder, Photo, CatalogInfo
│   │   ├── reader.py                sämtliche Leseabfragen
│   │   └── writer.py                sämtliche Schreibanweisungen
│   ├── tui/
│   │   ├── app.py                   die Textual-Anwendung
│   │   └── app.tcss                 deren Stylesheet
│   ├── preferences.py               was sich die Suite merkt: Sprache, Farben, Ort des Index
│   ├── colours.py                   die Farbschemata als Daten — kein Qt darin
│   ├── reveal.py                    einen Pfad ans System geben: öffnen, zeigen
│   ├── bands.py                     ISO-, Brennweiten- und Blendenbereiche, geteilt
│   ├── metasearch/                  LR-MetaSearch, streng getrennt
│   │   ├── store.py                die Indexdatei und ihr Schema
│   │   ├── scan.py                 Kataloge finden und lesen
│   │   ├── query.py                Suche
│   │   ├── facets.py               was ein Feld enthält, und wie oft
│   │   ├── edits.py                welche Masken und welche Bearbeitungen ein Foto trägt
│   │   ├── curation.py             Markierungen, Filter-Sets, freie Gruppen
│   │   ├── duplicates.py           Gleichheit und Nähe
│   │   ├── subset.py               Kataloge kopieren und verkleinern
│   │   ├── merge.py                die verkleinerten Kopien in einen Katalog
│   │   ├── volumes.py              Laufwerkskennung je Betriebssystem
│   │   ├── location.py             wo der Index liegt, und ihn woandershin kopieren
│   │   ├── drives.py               welche Laufwerke da sind und was sich bewegt hat
│   │   ├── relink.py               beweisen, wo eine verschobene Bibliothek wirklich liegt
│   │   ├── main.py                 der Befehl `lrms`
│   │   ├── cli.py                  dessen Unterbefehle
│   │   ├── gui/                    das LR-MetaSearch-Fenster
│   │   └── tui/                    die LR-MetaSearch-Terminaloberfläche
│   ├── linkrepair/                  LR-LinkRepair, Root-Ordner, die ins Leere zeigen
│   │   ├── plan.py                 welche Root-Ordner ins Leere zeigen, und wohin
│   │   ├── apply.py                geprüfte Sicherung, Journal, Ein-Spalten-Schreiben, Undo
│   │   ├── main.py                 der Befehl `lrlink`
│   │   ├── cli.py                  dessen Unterbefehle
│   │   └── gui/                    das LR-LinkRepair-Fenster
│   ├── checkversion/                LR-CheckVersion, liest ausschließlich
│   │   ├── inspect.py               Stand, Zustand und Inhalt einer Bibliothek
│   │   ├── main.py                  der Befehl `lrcheck`
│   │   ├── cli.py                   seine Unterbefehle
│   │   └── gui/                     das LR-CheckVersion-Fenster
│   ├── keywordcraft/                LR-KeywordCraft, Stichwörter aus Ordnernamen
│   │   ├── words.py                 was ein Pfad aussagt; ohne Katalog
│   │   ├── hints.py                 was vor dem Übernehmen auffällt: Tippfehler, lange Namen
│   │   ├── names.py                 die gemerkten Berichtigungen je Bibliothek
│   │   ├── spelling.py              fragt das Wörterbuch von macOS, einmal je Bibliothek
│   │   ├── review.py                die vorhandenen Stichwörter, jedes mit Farbe und Grund
│   │   ├── correct.py               Stichwörter umbenennen und zusammenführen, und zurück
│   │   ├── plan.py                  welchem Foto welches Stichwort fehlt
│   │   ├── apply.py                 Sicherung, Journal, Schreiben, Prüfen, Undo je Zeile
│   │   ├── rename.py                Ordner umbenennen, Platte und Katalog zugleich
│   │   ├── main.py                  der Befehl `lrkey`
│   │   ├── cli.py                   seine Unterbefehle
│   │   └── gui/                     das LR-KeywordCraft-Fenster, seine Ampel, die Listen, der Verlauf
│   ├── suite/                       der Startbildschirm über allen fünfen
│   │   ├── __init__.py             die Liste der Werkzeuge
│   │   ├── launcher.py             das Fenster mit den Kacheln
│   │   ├── i18n.py                 die Texte des Startbildschirms, EN und DE
│   │   └── cli.py                  der Befehl `lrcs`
│   └── gui/
│       ├── app.py                   das Qt-Hauptfenster, in fünf Reitern
│       ├── workers.py               Katalog / Plan / Ausführung in Threads
│       ├── menus.py                 das Rechtsklick-Menü, das alle Listen teilen
│       ├── theme.py                 ein Schema als Qt-Palette und das Menü dazu
│       ├── state.py                 was sich das Fenster zwischen Sitzungen merkt
│       └── i18n.py                  Oberflächentexte, EN und DE
│
├── tests/                           1.233 Tests, synthetischer Katalog als Fixture
├── install/                         Installationsskripte für macOS, Linux, Windows
└── docs/  en/  de/  images/         diese Dokumentation, in beiden Sprachen
```

## Zuständigkeiten der Module

### `version.py`

Die einzige Quelle für Revision, Build-Datum, Codename und die
Katalogschemaversionen, gegen die diese Revision verifiziert wurde. Jede
Oberfläche und jeder Logkopf liest von hier — nirgends steht eine Version fest
verdrahtet.

### `logging_setup.py`

Konfiguriert einen Paketlogger mit zwei Handlern: einem Datei-Handler, der ab
INFO immer alles bekommt (mit `--debug` ab DEBUG, inklusive Quellorten und
SQL), und einem Konsolen-Handler, der standardmäßig still ist. `step()` gibt
nummerierte `STEP nnn`-Zeilen aus, die die Prüfspur eines Laufs bilden.

### `config.py` — `Settings`

Eine Dataclass, die alles enthält, was einen Lauf bestimmt. `validate()` wirft
einen `ConfigError`, der das erste Problem beschreibt. Profile sind schlichtes
JSON — kein Fremdparser auf der 3.9-Basis. Ein Profil speichert bewusst nie
`dry_run`, sodass sein Laden keinen scharfen Lauf starten kann.

### `rules.py`

Reine Funktionen, keine Ein-/Ausgabe. Platzhalterdefinitionen mit
zweisprachigen Beschreibungen, zwölf Vorlagen, Template-Validierung, Rendering
und portable Namensbereinigung. Dieses Modul erweitert man für ein neues
Gruppierungskriterium.

### `folders.py`

Reine Klassifikation, ohne Ein-/Ausgabe und ohne Politik. Erkennt ein Datum am
Anfang eines Ordnernamens, vergleicht es mit der von der Struktur verlangten
Granularität und hält das Vokabular der möglichen Entscheidungen samt
zweisprachiger Beschriftung bereit. Entschieden wird hier nie — das ist Sache
des Aufrufers.

### `catalog/`

- `db.py` — Öffnen (lesend vs. schreibend), Schemavalidierung,
  Sperrerkennung, ID-Vergabe aus `Adobe_entityIDCounter`, der
  exFAT-Lesefallback.
- `model.py` — `RootFolder`, `Folder`, `Photo`, `CatalogInfo` und der Parser
  für Aufnahmezeiten, der Lightrooms Formatvarianten toleriert.
- `reader.py` — sämtliche Leseabfragen, mit sanftem Rückfall, wenn einem
  älteren Schema eine Tabelle fehlt.
- `writer.py` — der einzige Ort, der schreibt: `ensure_folder`, `move_row`,
  `rename_file`, `prune_empty_folders`, `ensure_root_folder`.

### `planner.py`

Das Herzstück. Aus Reader und Einstellungen entsteht ein `Plan`: ein
`PlannedMove` je Datei mit Status (`move`, `renamed`, `stay`, `skip-*`),
Zielpfad, Sidecars, Größe und der Angabe, ob eine Volume-Grenze überschritten
wird. Es löst außerdem den Anker auf, erkennt Konflikte
groß-/kleinschreibungsunabhängig und aggregiert die Statistik. Liest das
Dateisystem, schreibt nichts.

### `safety.py`

Unabhängige Prüfungen, die zweisprachige `Check`-Objekte liefern. Vom Planer
getrennt, damit ein Frontend sie schon während der Auswahl anzeigen kann.

### `executor.py`

Das einzige Modul, das etwas verändert. Verantwortlich für die in
[08-funktionsweise.md](08-funktionsweise.md#die-ausführungsreihenfolge) beschriebene
Reihenfolge, den Rollback, die verifizierte Volume-übergreifende Kopie und
`undo`.

### `report.py`

Sämtliche Ausgabe, ohne Abhängigkeiten. Text (EN/DE), JSON und CSV.

## Zentrale Datenobjekte

```python
Settings      # was zu tun ist       -> config.py
Plan          # was geschehen würde  -> planner.py
  .moves      #   List[PlannedMove]
  .stats      #   PlanStats
  .warnings   #   List[str]
RunResult     # was geschehen ist    -> executor.py
PreflightResult
CatalogInfo
```

## Erwähnenswerte Entwurfsentscheidungen

| Entscheidung | Begründung |
| --- | --- |
| Keine Abhängigkeit für die CLI | läuft auf einem nackten Python; die TUI ist ein Extra |
| Python-3.9-Basis | macOS liefert 3.9 mit; `from __future__ import annotations` schließt die Syntaxlücke |
| `str.format()` statt f-Strings in Meldungen | hält Logaufrufe lazy und das 3.9-Ziel ehrlich |
| Trennung von Plan und Ausführung | der Plan ist prüfbar, exportierbar und testbar, ohne Nebenwirkungen |
| Journal vor der Aktion | ein Absturz hinterlässt eine brauchbare Aufzeichnung |
| Katalog zuletzt bestätigen | die Datenbank ist der Platte nie voraus |
| IDs aus `Adobe_entityIDCounter` | alles andere kollidiert irgendwann mit Lightrooms eigener Vergabe |
| Pfadschlüssel ohne Groß-/Kleinschreibung | macOS, Windows und exFAT unterscheiden sie nicht |
| Zweisprachigkeit auf Datenebene | `Check` und `TokenSpec` tragen beide Sprachen, eine Übersetzungsschicht entfällt |

## Ein neues Gruppierungskriterium ergänzen

1. `TokenSpec` in `TOKEN_SPECS` in `rules.py` ergänzen, mit beiden
   Beschreibungen.
2. Den Wert in `TokenContext.values()` erzeugen.
3. Werden neue Katalogdaten gebraucht: `Photo` und die Abfrage in `reader.py`
   erweitern.
4. Optional eine Vorlage in `PRESETS` und `PRESET_DESCRIPTIONS` ergänzen.
5. Einen Fall in `tests/test_rules.py::test_tokens_render` ergänzen.
6. Die **Hauptversion** erhöhen — siehe [11-versionierung.md](11-versionierung.md).

Mehr ist nicht nötig: CLI, TUI, die Tabellen in der Dokumentation und die
Hilfeausgabe werden alle aus `TOKEN_SPECS` erzeugt.

## Die drei Frontends

`cli.py`, `tui/` und `gui/` erreichen den Kern über dieselben drei Aufrufe und
sonst nichts:

```python
with open_catalog(pfad) as conn:
    plan = build_plan(CatalogReader(conn), settings, decide=frage_zu_ordner)
checks = preflight(plan)
result = execute(plan, settings, progress=callback)
```

`decide` ist optional und der Weg, auf dem ein Frontend den Operator zu einem
Ordner befragt, ohne dass der Planer von einer Oberfläche wüsste. Es bekommt
einen `FolderCase` und liefert eine Aktion oder `None` für „Vorgabe". `progress`
wird als `progress(done, total, message)` während des Verschiebens aufgerufen.

### `metasearch/`

Der Index über alle Bibliotheken, bewusst abseits. Er öffnet Kataloge nur
lesend und schreibt ausschließlich in seine eigene Datei — und beim Export in
eine *Kopie*, die er zuvor selbst angelegt hat. Ein Test prüft, dass `cli.py`,
`planner.py`, `executor.py` und `folders.py` dieses Paket nicht einmal
importieren: Ein Fehler hier kann den Teil, der Fotos bewegt, nicht erreichen.

`facets.py` beantwortet eine einzige Frage: Welche Werte enthält ein Feld, und
für wie viele Fotos — **unter den bereits gesetzten Kriterien**. Es ist die
zählende Hälfte jeder Werteliste der Suite: der „…“-Knöpfe im Fenster, von
`lrms values` und des Bildschirms „Werte“ im Terminal. So kommen alle drei auf
dieselbe Zahl. Die `where`-Klausel stammt aus `query.conditions`, derselben,
die auch die Suche benutzt — eine Liste, die anders zählte als die Suche, die
sie füttert, wäre schlimmer als gar keine Liste.

`store.DETAIL` lässt den Index eine Revision überleben, die Neues liest. Er
wird angehoben, sobald ein Scan eine weitere Spalte liest, auf jede gelesene
Katalogzeile geschrieben und von `Index.read_before` verglichen — so bleibt eine
früher gelesene Bibliothek benutzbar, und jede Oberfläche kann sagen, was sie
nicht weiß, statt dass der Index verworfen und neu gebaut wird. Ein Neuaufbau
verlangt, jedes Laufwerk wieder anzustecken — genau das, was der Index
ersparen soll.

`gui/profiles.py` gehört dem Fenster, nicht dem Index: ein benanntes Bündel
aus einzulesenden Ordnern, Suchkriterien und Exporteinstellungen, gespeichert
als eine kleine JSON-Datei je Profil neben dem Index statt als Zeile darin —
der Index ist eine gemeinsame Datei, in der die Scans aller landen, ein
Profil gehört dem, der es gespeichert hat. Die Reiter des Fensters folgen der
Reihenfolge, die dieses Bündel vorgibt: Einstellungen (vor allem anderen
ladbar), dann Bibliotheken, dann Suche, dann Dubletten, dann Export.

Siehe [15-bibliotheksindex.md](15-bibliotheksindex.md).

### `linkrepair/`

Schreibt in einen *lebenden* Katalog statt in eine Kopie (O-34). `plan.py` liest nur: Es fragt den Index von LR-MetaSearch, welche
Bibliotheken auf einem gewählten Laufwerk liegen, nutzt
`metasearch.relink.find_root` erneut, um einen neuen Ort für einen Root-Ordner
mit verschwundenem Pfad zu beweisen, und schlägt für ein als Backup markiertes
Laufwerk grundsätzlich nichts vor. `apply.py` ist die einzige Stelle, die etwas
ändert: eine geprüfte Sicherung (`executor.backup_catalog`, unverändert
wiederverwendet), ein Journal-Eintrag vor jedem Schreiben, eine Aktualisierung
von `AgLibraryRootFolder.absolutePath` je bewiesenem Kandidaten, und ein Commit
erst, wenn jeder Kandidat eines Katalogs geglückt ist — dieselbe
Zuletzt-Committen-Disziplin, die `executor.py` für einen ganzen Ordnerbaum
nutzt, hier angewandt auf eine einzelne Spalte. `apply.undo` macht einen Lauf
rückgängig, indem es die geprüfte Sicherung als Ganzes zurückspielt — einfacher
als das Zurücknehmen einer einzelnen Spalte und genauso korrekt, weil sich am
Katalog zwischen Sicherung und Commit sonst nichts ändert.

### `checkversion/`

Das einzige Werkzeug, das überhaupt nichts schreibt — nicht einmal in eine
Kopie. Es öffnet einen Katalog mit ``immutable=1`` und liest; die eine Frage,
die sich so nicht beantworten lässt — ob Lightroom den Katalog geöffnet hat —,
beantwortet es über die Lock-Datei statt über einen Versuch.

Seine zwei Quellen sind keine Vorliebe, sondern eine Folge dessen, woher die
Frage kam. Innerhalb von LR-MetaSearch ist der Index ohnehin offen und kennt
jede Bibliothek, also antwortet ``from_index`` sofort. Auf ein Laufwerk
gerichtet liest ``look_over`` die Kataloge, wo sie liegen; das dauert länger
und findet Bibliotheken, die der Index nie gesehen hat.

Seine einzige Handlung, ``open_in_lightroom``, übergibt einen Katalog an das
Betriebssystem und hört auf. Warum der folgende Dialog bewusst nicht von hier
beantwortet wird, steht in O-41.

Siehe [index.md](../index.md).

### `keywordcraft/`

Schreibt ebenfalls in einen lebenden Katalog, und zwar an die Zeilen der Fotos
selbst (O-50). `words.py` macht aus einem Pfad Angaben und kennt weder SQLite
noch ein Fenster, sodass jeder seltsame Ordnername ein einzeiliger Test wird.
`plan.py` liest nur und beantwortet, welchem Foto welches Stichwort fehlt.
`apply.py` plant noch einmal gegen den Katalog, wie er in diesem Moment ist, und
bricht ab, wenn die Antwort sich geändert hat; dann sichert es, schreibt in
einer Transaktion und prüft das Ergebnis.

Sein Undo weicht bewusst von dem in LR-LinkRepair ab: Es löscht die Zeilen, die
das Journal nennt, statt die Sicherung zurückzukopieren, denn zwischen Lauf und
Rücknahme kann ein Abend Arbeit in Lightroom liegen.

`hints.py` vergleicht die Texte mit den Stichwörtern der Bibliothek und den
übrigen Ordnernamen, erst danach mit einem Wörterbuch, und schlägt nur vor. Was jemand
entscheidet, steht in `names.py` und erreicht `words.py` als `Options.renames`;
Vorschau und Schreiben gehen also denselben Weg.

`review.py` beurteilt mit denselben Vergleichen die Stichwörter, die eine Bibliothek schon
hat (O-53). Es liest nur, und es sagt Rot, Gelb oder Grün, ohne eine Farbe zu kennen: Danach
fragt `gui/keywords.py` das Farbschema.

`spelling.py` fragt das Wörterbuch (O-54), über `osascript` und ohne weiteres Paket. Antwortet
es nicht, läuft alles wie ohne. Heraus kommt ein einfacher Wert, `Spelling`, den `hints.py`,
`review.py` und `rename.py` übergeben bekommen: Keiner von ihnen startet selbst etwas. Das
Fenster holt ihn in `OpenWorker`, außerhalb seines eigenen Threads.

`correct.py` benennt sie um und führt sie zusammen. Als einziger Teil entfernt es
Zuordnungen, die nicht von ihm selbst stammen. Deshalb hält das Journal die ganze Zeile eines
zusammengeführten Stichworts und jede seiner Zuordnungen fest; das Zurücknehmen setzt sie
unter ihren alten Ids wieder ein.

`rename.py` ist der einzige Teil, der Platte und Katalog zusammen ändert (O-52). Die
Verzeichnisse werden innerhalb der offenen Katalogtransaktion umbenannt, und die wird
zuletzt abgeschlossen. Weil der Katalog sich ganz oder gar nicht ändert, genügt nach
einem Abbruch ein Blick hinein, um zu wissen, in welche Richtung die Verzeichnisse
gehören. In den Katalog kommt die Schreibweise, die die Platte zurückgibt.

### `suite/`

Der Startbildschirm. Seine ganze Aufgabe ist zu sagen, was die Suite enthält,
und aus dem Weg zu gehen — und eine offensichtliche Stelle zu haben, an die das
nächste Werkzeug kommt. Ein Werkzeug wird in `suite/__init__.py` in eine Liste
eingetragen, und die Kachel entsteht. Die ganze Kachel öffnet ihr Werkzeug,
nicht nur ihre Schaltfläche: Eine Karte mit Zeichen, Namen und Beschreibung
liest sich als etwas zum Anklicken.

### `gui/`

PySide6, ein optionales Extra, von `cli.cmd_gui` verzögert importiert — eine
fehlende Abhängigkeit erzeugt also eine Erklärung statt eines Tracebacks.

- `app.py` baut ein Fenster und sammelt daraus ein `Settings`. Die Vorgabewerte
  der Optionen stammen aus einem frischen `Settings()` statt aus dem ersten
  Listeneintrag, damit die Oberfläche nicht von den dokumentierten Vorgaben
  abdriften kann — ein Test prüft das.
- `workers.py` führt Katalog lesen, Planen und Ausführen in `QThread`s aus und
  meldet über Signale zurück. Dort steht auch die Regel, dass ein Thread
  abgewartet und nicht fallen gelassen wird: Ein laufender `QThread`, der
  zerstört wird, bricht den Prozess ab — genau das passiert beim Schließen des
  Fensters während eines Laufs.
- `i18n.py` hält alle Oberflächentexte in beiden Sprachen.
- `state.py` merkt sich die Einstellungen zwischen Sitzungen — bewusst *ohne*
  die Entscheidungen zu einzelnen Ordnern, die Regelliste und den
  Sicherungsschalter.

## Stammordner und Scopes

Ein Katalog kann mehrere Stammordner enthalten, auch auf verschiedenen
Laufwerken. Jeder wird zu einem `RootScope` mit eigenem Anker, denn „der
Ordner, unter dem alle ausgewählten Fotos liegen" ergibt nur innerhalb eines
Stammordners einen Sinn. Jede `PlannedMove` trägt den Index ihres Scopes, und
der Executor legt Ordnerzeilen und Verzeichnisse je Scope an — alles in
derselben Transaktion und demselben Journal.

Bei `new-tree` teilen sich alle Quell-Stammordner einen einzigen Scope: Es wird
alles in den neuen Baum zusammengeführt, unabhängig von der Herkunft.
