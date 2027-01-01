# Installation

**Revision r54.0.0 · Build-Datum 2027-01-01**

LR-FolderCraft ist ein Python-Paket. Die Installationsskripte legen eine
isolierte virtuelle Umgebung an, sodass am System-Python nichts verändert wird.

## Voraussetzungen

| | |
| --- | --- |
| Python | 3.9 oder neuer, mit `sqlite3` und `venv` |
| Speicherplatz | 5 MB nur Kommandozeile, 60 MB mit TUI, 380 MB mit Qt-Oberfläche |
| Lightroom Classic | muss **geschlossen** sein, während das Werkzeug läuft |
| Katalogschema | 11.x–19.x, verifiziert gegen 18.0.0 (Lightroom Classic 14) |

macOS 12 und neuer bringen unter `/usr/bin/python3` bereits ein passendes
Python mit.

## macOS

```bash
git clone https://gitlab.com/andy-freund/LR-CompanionSuite.git
cd LR-CompanionSuite
./install/install-macos.sh
```

Das Skript:

1. sucht das neueste Python ≥ 3.9 (`python3.13` … `python3`),
2. prüft, ob `venv` und `sqlite3` vorhanden sind,
3. legt `~/.local/share/lr-companion-suite/venv` an,
4. installiert LR-FolderCraft samt TUI,
5. schreibt die Starter `lrcs`, `lrfc`, `lrms`, `lrlink`, `lrcheck` und `lrkey` nach
   `~/.local/bin` (dazu einen Alias `lr-companion-suite`),
6. **nimmt dieses Verzeichnis in den PATH auf**, indem es eine Zeile an die
   Startdatei anhängt, die Ihre Shell tatsächlich liest (`~/.zshrc` bei zsh,
   `~/.bash_profile` oder `~/.bashrc` bei bash,
   `~/.config/fish/config.fish` bei fish) — sofern sie nicht schon dort steht,
7. ruft `lrfc --version` auf, um die Installation zu belegen.

**Danach ein neues Terminalfenster öffnen.** Eine bereits laufende Shell behält
den PATH, mit dem sie gestartet ist, dort bleibt `lrfc` also unauffindbar. Oder
ohne Neustart nachladen: `source ~/.zshrc`.

Optionen:

| Schalter | Wirkung |
| --- | --- |
| `--no-tui` | nur Kommandozeile, ohne Textual |
| `--with-gui` | zusätzlich PySide6 für `lrfc gui` (rund 100 MB) |
| `--no-gui` | nicht nach der grafischen Oberfläche fragen |
| `--check` | Installation prüfen und Fehlendes nachinstallieren |
| `--recreate` | Umgebung von Grund auf neu bauen |
| `--prefix VERZ` | anderes Installationsverzeichnis |
| `--bin VERZ` | anderes Starterverzeichnis |
| `--no-path` | die Shell-Startdatei nicht anfassen |
| `--uninstall` | Umgebung, Starter und PATH-Zeile entfernen |

Mit `--no-path` gibt das Skript die Zeile nur aus, statt sie selbst zu setzen.

### Was das Installationsskript prüft

Es installiert nicht nur, es verifiziert — und nennt nur Oberflächen, die
tatsächlich funktionieren:

1. sucht ein Python ≥ 3.9 und stellt sicher, dass `venv` und `sqlite3` da sind,
2. verwendet eine vorhandene Umgebung weiter oder legt eine an (`--recreate`
   erzwingt einen Neuaufbau),
3. installiert LR-FolderCraft und **aktualisiert** dabei alles bereits
   Vorhandene, das veraltet ist,
4. installiert jede gewünschte Oberfläche und **importiert sie anschließend**,
   um zu belegen, dass sie läuft,
5. merkt sich, welche Oberflächen zu dieser Installation gehören, damit eine
   spätere Reparatur „nie gewollt" von „kaputt" unterscheiden kann,
6. nimmt den Starter in den PATH auf,
7. listet die wirklich verfügbaren Oberflächen auf und gibt für fehlende den
   genauen Befehl zum Nachrüsten aus.

Scheitert ein Bestandteil, nennt das Skript welcher, warum, und was von Hand zu
tun ist — statt Erfolg zu melden und Sie es bei `lrfc gui` herausfinden zu
lassen.

### Eine Installation reparieren

```bash
./install/install-macos.sh --check
```

Prüft die Umgebung und installiert nach, was fehlt, ohne Funktionierendes
anzufassen. Es meldet auch, wenn von einem Bestandteil eine neuere Fassung
vorliegt; ohne `--check` erneut ausführen, um sie zu übernehmen.

Das Skript erneut auszuführen ist immer unbedenklich: Es verwendet die
Umgebung weiter, hebt Veraltetes an und dupliziert nichts.

### Kein Python vorhanden?

```bash
xcode-select --install       # Apples Kommandozeilenwerkzeuge, enthält Python 3
# oder
brew install python@3.12
```

## Windows

```powershell
git clone https://gitlab.com/andy-freund/LR-CompanionSuite.git
cd LR-CompanionSuite
powershell -ExecutionPolicy Bypass -File .\install\install-windows.ps1
```

`-ExecutionPolicy Bypass` gilt nur für diesen einen Aufruf und ändert die
Systemrichtlinie nicht.

Das Skript legt `%LOCALAPPDATA%\LR-CompanionSuite\venv` an, schreibt `lrcs.cmd`,
`lrfc.cmd`, `lrms.cmd`, `lrlink.cmd`, `lrcheck.cmd`, `lrkey.cmd` und
`lr-companion-suite.cmd` nach `%LOCALAPPDATA%\Programs\bin` und ergänzt dieses Verzeichnis im
**Benutzer**-PATH (nicht im System-PATH). **Danach ein neues Terminalfenster
öffnen**, damit die PATH-Änderung wirkt.

Optionen: `-NoTui`, `-WithGui`, `-NoGui`, `-NoApp`, `-Check`, `-Recreate`,
`-Prefix VERZ`,
`-BinDir VERZ`, `-Uninstall`. Es prüft und repariert genauso wie das
macOS-Skript.

### Kein Python vorhanden?

Von [python.org](https://www.python.org/downloads/windows/) oder aus dem
Microsoft Store installieren und bei der Einrichtung **„Add python.exe to
PATH“** ankreuzen.

## Linux

Dasselbe Skript wie unter macOS, es ist dieselbe Datei:

```bash
./install/install-linux.sh
```

Unter Debian und Ubuntu ist unter Umständen vorher
`sudo apt install python3-venv` nötig.

## Installation mit pip

```bash
# nur Kommandozeile -- ganz ohne Abhängigkeiten
python3 -m pip install --user 'git+https://gitlab.com/andy-freund/LR-CompanionSuite.git'
# mit Textoberfläche
python3 -m pip install --user 'git+https://gitlab.com/andy-freund/LR-CompanionSuite.git#egg=lr-companion-suite[tui]'
# mit grafischer Oberfläche
python3 -m pip install --user 'git+https://gitlab.com/andy-freund/LR-CompanionSuite.git#egg=lr-companion-suite[gui]'
```

Oder aus einem Klon heraus, für die Entwicklung:

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -e '.[dev,gui]'
pytest
```

## Überprüfen

```bash
lrfc --version
lrfc presets
lrfc info /pfad/zu/einem.lrcat
```

`lrfc info` liest ausschließlich. Es ist der sichere Weg, vor jeder Planung zu
bestätigen, dass das Werkzeug den Katalog öffnen kann.

## Wo was abgelegt wird

| | macOS | Windows | Linux |
| --- | --- | --- | --- |
| Profile | `~/Library/Application Support/LR-CompanionSuite` | `%APPDATA%\LR-CompanionSuite` | `~/.config/lr-companion-suite` |
| Bibliotheksindex | `<Profile>/library-index.db` | `<Profile>\library-index.db` | `<Profile>/library-index.db` |
| Logdateien | `~/Library/Logs/LR-CompanionSuite` | `%LOCALAPPDATA%\LR-CompanionSuite\logs` | `~/.local/state/lr-companion-suite/logs` |
| Backups & Journale | `<Profile>/backups` | `<Profile>\backups` | `<Profile>/backups` |
| Berichte | `<Profile>/reports` | `<Profile>\reports` | `<Profile>/reports` |

Überschreibbar über die Umgebungsvariablen `LRFC_CONFIG_DIR`, `LRFC_LOG_DIR`,
`LRFC_BACKUP_DIR` und `LRFC_REPORT_DIR`.

Der Bibliotheksindex lässt sich auch für sich allein woanders führen, mit *Ort
ändern …* in LR-MetaSearch oder `lrms location --copy-to ORDNER`. `--index PFAD`
bei jedem `lrms`-Befehl, auch bei `lrms gui`, nennt eine andere Datei für diesen
einen Aufruf.

Backups nach Möglichkeit auf einen **anderen Datenträger** als den Katalog
legen:

```bash
export LRFC_BACKUP_DIR=/Volumes/Backup/lrfc
```

## Start über „Programme“ oder das Menü

Das Installationsskript legt zusätzlich einen Eintrag dort an, wo das
Betriebssystem seine Programme führt — mit der Marke der Suite:

| | Wo |
| --- | --- |
| macOS | `~/Applications/LR-CompanionSuite.app` — auch über Spotlight zu finden |
| Linux | im Anwendungsmenü unter Grafik |
| Windows | im Startmenü |

Er zeigt auf den Starter innerhalb der virtuellen Umgebung; es gibt also
weiterhin genau eine Installation, und der Eintrag ist ein Zugang, keine
Kopie. Beim Deinstallieren verschwindet er wieder.

Überspringen mit `--no-app` (macOS, Linux) oder `-NoApp` (Windows). Angelegt
wird er nur, wenn die grafische Oberfläche installiert ist — ein Symbol, das
nichts öffnet, ist schlimmer als keines.

## Die Sprache

Jedes Werkzeug der Suite — die drei Fenster, die Terminaloberflächen und die
Kommandozeilen — spricht dieselbe Sprache und merkt sie sich:

```bash
lrcs --set-language de       # ab jetzt ist alles deutsch
lrcs --set-language en
lrms --lang en find …        # nur für diesen einen Aufruf, egal was gesetzt ist
```

Der Umschalter im Menü **Aktionen** jedes Fensters setzt sie ebenfalls für
alle. Solange niemand gewählt hat, entscheidet die Einstellung des Rechners —
auf macOS also, was in den Systemeinstellungen steht, und nicht, was `LANG` im
Terminal gerade behauptet.

Abgelegt wird sie in `preferences.json` neben den Profilen.


### Die Farben

Dieselbe Datei merkt sich, in welchem Farbschema alle Fenster gezeichnet
werden. Gewählt wird es in jedem Fenster unter **Aktionen → Farben** oder im
Terminal:

```bash
lrcs --colours teal-dark       # die Voreinstellung: Türkis auf Lightrooms Grau
lrcs --colours system          # was das Betriebssystem zeichnet
lrcs --list                    # nennt eingestellte Sprache und Farben
```

Sieben Schemata stehen zur Wahl; die [Bedienung](04-bedienung.md#die-farben)
beschreibt sie.

## Deinstallation

```bash
./install/install-macos.sh --uninstall
# Windows: powershell -File .\install\install-windows.ps1 -Uninstall
```

Die Deinstallation nimmt auch ihre eigene PATH-Zeile zurück und lässt den Rest
Ihrer Startdatei unangetastet.

Kataloge, Fotos, Profile, Logdateien und Backups werden nie entfernt. Das
Konfigurationsverzeichnis gegebenenfalls von Hand löschen.
