"""Move the whole workshop to another Mac: what git carries, and what it must not.

The repository is public. Settings, search profiles, the library index, the
plans and journals, the assistant's memory and the old chat records are not in
it and must never be: they name photographs, places and people. So moving house
takes two things, a ``git clone`` and one private package made by this script.

On the old Mac:

    python3 scripts/move_mac.py pack --out ~/Desktop
    python3 scripts/move_mac.py pack --out ~/Desktop --backups   # the large one

On the new Mac, inside the fresh clone:

    python3 scripts/move_mac.py restore ~/Downloads/LRCS-Umzug-*.zip
    python3 scripts/move_mac.py setup
    python3 scripts/move_mac.py check
    python3 scripts/move_mac.py prompt      # what to tell the assistant first

``restore`` never overwrites: a file that is already there and differs is kept
and reported. ``--replace`` takes the package's version and sets the existing
one aside first. Nothing here opens, moves or writes a Lightroom catalog.

Standard library only, and Python 3.9: it has to run before anything is
installed.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path, PurePosixPath
from typing import Dict, Iterator, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from lrcompanion.config import config_dir, default_backup_dir, default_report_dir  # noqa: E402
from lrcompanion.logging_setup import default_log_dir  # noqa: E402
from lrcompanion.metasearch import default_index_path  # noqa: E402
from lrcompanion.preferences import index_file  # noqa: E402
from lrcompanion.version import __version__  # noqa: E402

FORMAT = 1
MANIFEST = "manifest.json"
INDEX_NAME = "library-index.db"
CHUNK = 1 << 20

#: What the project directory was called before. The assistant files its memory
#: under the directory's path, so the older notes sit under the older name.
FORMER_PROJECT_NAMES = ("LR-FolderCraft",)

README = """# Umzugspaket LR-CompanionSuite

**Privat.** Enthält Pfade, Dateinamen und Chatverläufe. Nicht ins Git-Repository
legen und nicht öffentlich teilen.

Auf dem neuen Mac, im Terminal:

```bash
xcode-select --install        # einmalig: bringt git und Python mit
mkdir -p ~/Projects && cd ~/Projects
git clone https://gitlab.com/andy-freund/LR-CompanionSuite.git
cd LR-CompanionSuite
python3 scripts/move_mac.py restore ~/Downloads/LRCS-Umzug-*.zip
python3 scripts/move_mac.py setup
python3 scripts/move_mac.py check
```

Nichts von Hand entpacken. `restore` prüft jede Datei gegen ihre Prüfsumme und
überschreibt nichts, was schon da ist und abweicht.

Danach ein neues Terminal öffnen und `lrcs` starten. Den Startprompt für Claude
gibt `python3 scripts/move_mac.py prompt` aus.
"""

START_PROMPT = """\
Dieses Projekt ist von einem anderen MacBook hierher umgezogen. Ab jetzt ist
dieser Rechner der Ort, an dem LR-CompanionSuite benutzt und gepflegt wird.

Lies zuerst CLAUDE.md, dann docs/de/10-entwicklung.md und
docs/de/13-offene-punkte.md. Sieh auch in dein Projektgedächtnis: Die Notizen
vom alten Rechner sind übernommen.

Prüfe danach den Umzug, ohne etwas zu verändern:

1. `python3 scripts/move_mac.py check` -- jede Zeile, die nicht "ok" ist,
   erklären.
2. `git status`, `git fetch` und der Vergleich mit origin/main. Prüfe mit
   `git push --dry-run`, ob die Anmeldung bei GitLab steht.
3. Alle Tests und `ruff check` sowie `ruff format --check` über src und tests.
4. `lrcs --version` gegen src/lrcompanion/version.py.
5. `lrms status` -- kennt der Index meine Bibliotheken noch? Sage mir, welche
   Laufwerke ich anschließen soll.

Führe kein apply, kein upgrade und keinen Export gegen meine echten
Bibliotheken aus, ohne mich vorher zu fragen.

Fasse zum Schluss in wenigen Sätzen zusammen, was funktioniert und was fehlt,
und schlage aus den offenen Punkten den nächsten sinnvollen Schritt vor. Fang
damit erst an, wenn ich zugestimmt habe.
"""


# -- where things are -----------------------------------------------------------


def claude_memory(project: Path) -> Path:
    """Where Claude Code keeps its memory for the project at *project*."""
    key = re.sub(r"[^A-Za-z0-9]", "-", str(project))
    return Path.home() / ".claude" / "projects" / key / "memory"


def _code_storage() -> Path:
    return Path.home() / "Library/Application Support/Code/User/workspaceStorage"


def targets() -> Dict[str, Path]:
    """The package's sections, and where each one lives on *this* machine."""
    return {
        "config": config_dir(),
        "backups": default_backup_dir(),
        "reports": default_report_dir(),
        "logs": default_log_dir(),
        "memory": claude_memory(ROOT),
        "history": config_dir() / "history",
    }


def _is_a_run(relative: str) -> bool:
    """Whether a file in the configuration directory belongs to a tool's run."""
    return PurePosixPath(relative).parts[0].endswith("-runs")


def _files(directory: Path) -> Iterator[Tuple[str, Path]]:
    if not directory.is_dir():
        return
    for path in sorted(directory.rglob("*")):
        if path.is_symlink() or not path.is_file():
            continue
        if path.name == ".DS_Store" or path.name.startswith("._"):
            continue
        yield path.relative_to(directory).as_posix(), path


def _chats() -> Iterator[Tuple[str, Path]]:
    """Copilot's chat records for this project, under either of its names."""
    names = (ROOT.name,) + FORMER_PROJECT_NAMES
    for marker in sorted(_code_storage().glob("*/workspace.json")):
        try:
            folder = json.loads(marker.read_text(encoding="utf-8")).get("folder", "")
        except (OSError, ValueError, AttributeError):
            continue
        name = str(folder).rstrip("/").rsplit("/", 1)[-1]
        if name in names:
            for relative, path in _files(marker.parent / "chatSessions"):
                yield "copilot-chats/{n}/{r}".format(n=name, r=relative), path


def _memory() -> Tuple[List[Tuple[str, Path]], str]:
    """Every note, and one index over both generations of them."""
    notes: Dict[str, Path] = {}
    lines: List[str] = []
    for project in [ROOT] + [ROOT.parent / name for name in FORMER_PROJECT_NAMES]:
        for relative, path in _files(claude_memory(project)):
            if relative == "MEMORY.md":
                for line in path.read_text(encoding="utf-8").splitlines():
                    if line.strip() and line not in lines:
                        lines.append(line)
            else:
                notes.setdefault(relative, path)
    return sorted(notes.items()), "\n".join(lines) + "\n" if lines else ""


def _git(*arguments: str) -> str:
    result = subprocess.run(("git", "-C", str(ROOT)) + arguments, capture_output=True, text=True)
    return result.stdout.strip() if result.returncode == 0 else ""


def _git_facts() -> dict:
    remotes = {}
    for name in _git("remote").split():
        # A token can be written into a remote's address. It stays behind.
        remotes[name] = re.sub(r"(?<=://)[^/@]*@", "", _git("remote", "get-url", name))
    return {
        "commit": _git("rev-parse", "HEAD"),
        "user.name": _git("config", "user.name"),
        "user.email": _git("config", "user.email"),
        "remotes": remotes,
    }


# -- pack -------------------------------------------------------------------------


class Package:
    """A zip of contents by checksum, and a manifest saying where each belongs.

    By checksum because the backups repeat themselves: a dry run before every
    real one left a dozen identical copies of the same 740 MB catalog.
    """

    def __init__(self, path: Path) -> None:
        self.zip = zipfile.ZipFile(
            str(path), "w", zipfile.ZIP_DEFLATED, allowZip64=True, compresslevel=1
        )
        self.entries: List[dict] = []
        self._stored: set = set()

    def add(self, section: str, relative: str, source: Path) -> None:
        digest = _digest(source)
        stat = source.stat()
        if digest not in self._stored:
            self.zip.write(str(source), "blobs/" + digest)
            self._stored.add(digest)
        self.entries.append(
            {
                "section": section,
                "path": relative,
                "sha256": digest,
                "size": stat.st_size,
                "mtime": int(stat.st_mtime),
            }
        )

    def close(self, facts: dict) -> None:
        facts = dict(facts, format=FORMAT, files=self.entries)
        self.zip.writestr(MANIFEST, json.dumps(facts, indent=1, ensure_ascii=False))
        self.zip.writestr("LIESMICH.md", README)
        self.zip.writestr("STARTPROMPT.md", START_PROMPT)
        self.zip.close()


def _digest(path: Path) -> str:
    sha = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(CHUNK), b""):
            sha.update(block)
    return sha.hexdigest()


def _within(path: Path, parent: Path) -> bool:
    try:
        path.resolve().relative_to(parent.resolve())
    except ValueError:
        return False
    return True


def _snapshot(index: Path, target: Path) -> None:
    """A copy of the index that is whole even if a window is writing to it."""
    source = sqlite3.connect(index.resolve().as_uri() + "?mode=ro", uri=True)
    copy = sqlite3.connect(str(target))
    try:
        source.backup(copy)
        answer = copy.execute("pragma integrity_check").fetchone()[0]
    finally:
        copy.close()
        source.close()
    if answer != "ok":
        raise SystemExit("The library index is damaged: {a}".format(a=answer))


def _without_the_place(preferences: Path, scratch: Path) -> Path:
    data = json.loads(preferences.read_text(encoding="utf-8"))
    data.pop("index_file", None)
    copy = scratch / "preferences.json"
    copy.write_text(json.dumps(data, indent=2, sort_keys=True), encoding="utf-8")
    return copy


def pack(out: Path, backups: bool) -> Path:
    """Write one package into *out* and return its path."""
    out = out.expanduser().resolve()
    if _within(out, ROOT):
        raise SystemExit("Not into the repository: it is public and the package is not.")
    out.mkdir(parents=True, exist_ok=True)
    kind = "Sicherungen" if backups else "Einstellungen"
    target = out / "LRCS-Umzug-{k}-{t}.zip".format(k=kind, t=time.strftime("%Y%m%d-%H%M%S"))
    partial = target.with_suffix(".partial")
    places = targets()
    package = Package(partial)
    os.chmod(str(partial), 0o600)
    with tempfile.TemporaryDirectory() as scratch:
        if backups:
            for relative, path in _files(places["backups"]):
                package.add("backups", relative, path)
            # LR-LinkRepair and LR-KeywordCraft keep a copy of the catalog
            # beside each run's journal. Just as large, so they go here too.
            for relative, path in _files(places["config"]):
                if _is_a_run(relative):
                    package.add("config", relative, path)
        else:
            elsewhere = [places["backups"], places["reports"], places["history"]]
            for relative, path in _files(places["config"]):
                if any(_within(path, other) for other in elsewhere):
                    continue
                if _is_a_run(relative) or relative.startswith(INDEX_NAME):
                    continue
                if relative == "preferences.json" and index_file():
                    # The index travels to the standard place, so the note of
                    # where it is kept on *this* Mac would only mislead.
                    path = _without_the_place(path, Path(scratch))
                package.add("config", relative, path)
            index = default_index_path()
            if not index.is_file() and index_file():
                raise SystemExit(
                    "The index is kept at {p}, which is not there: attach its drive.".format(
                        p=index
                    )
                )
            if index.is_file():
                copy = Path(scratch) / INDEX_NAME
                _snapshot(index, copy)
                package.add("config", INDEX_NAME, copy)
            for section in ("reports", "logs", "history"):
                for relative, path in _files(places[section]):
                    package.add(section, relative, path)
            for relative, path in _chats():
                package.add("history", relative, path)
            notes, listing = _memory()
            for relative, path in notes:
                package.add("memory", relative, path)
            if listing:
                merged = Path(scratch) / "MEMORY.md"
                merged.write_text(listing, encoding="utf-8")
                package.add("memory", "MEMORY.md", merged)
    package.close({"revision": __version__, "git": _git_facts()})
    partial.rename(target)
    _count(package.entries)
    print("{p}  ({s:.0f} MB)".format(p=target, s=target.stat().st_size / 1e6))
    return target


def _count(entries: List[dict]) -> None:
    for section in targets():
        sizes = [e["size"] for e in entries if e["section"] == section]
        if sizes:
            print(
                "  {s:8} {n:4} files {m:9.1f} MB".format(
                    s=section, n=len(sizes), m=sum(sizes) / 1e6
                )
            )


# -- restore ------------------------------------------------------------------------


def _destination(entry: dict, places: Dict[str, Path]) -> Path:
    """Where an entry goes, refusing one that would leave its section."""
    relative = PurePosixPath(entry["path"])
    if entry["section"] not in places or relative.is_absolute() or ".." in relative.parts:
        raise SystemExit("Refusing an unexpected path: {p}".format(p=entry["path"]))
    return places[entry["section"]].joinpath(*relative.parts)


def _unpack(archive: zipfile.ZipFile, entry: dict, target: Path) -> None:
    """Write beside the target, check it, and only then give it its name."""
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + ".partial")
    sha = hashlib.sha256()
    try:
        with archive.open("blobs/" + entry["sha256"]) as source, partial.open("wb") as handle:
            for block in iter(lambda: source.read(CHUNK), b""):
                sha.update(block)
                handle.write(block)
        if sha.hexdigest() != entry["sha256"]:
            raise SystemExit("Damaged in transit: {p}".format(p=entry["path"]))
        os.utime(str(partial), (entry["mtime"], entry["mtime"]))
        os.replace(str(partial), str(target))
    finally:
        if partial.exists():
            partial.unlink()


def restore(packages: List[Path], replace: bool) -> int:
    """Put every file where this machine keeps it. Returns how many were kept."""
    places = targets()
    aside = config_dir() / "before-move-{t}".format(t=time.strftime("%Y%m%d-%H%M%S"))
    kept: List[Path] = []
    for path in packages:
        with zipfile.ZipFile(str(path.expanduser())) as archive:
            facts = json.loads(archive.read(MANIFEST).decode("utf-8"))
            if facts.get("format") != FORMAT:
                raise SystemExit("This package needs a newer checkout: git pull")
            plan = [(entry, _destination(entry, places)) for entry in facts["files"]]
            written = same = 0
            for entry, target in plan:
                if target.exists():
                    if _digest(target) == entry["sha256"]:
                        same += 1
                        continue
                    if not replace:
                        kept.append(target)
                        continue
                    old = aside.joinpath(entry["section"], *PurePosixPath(entry["path"]).parts)
                    old.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(target), str(old))
                _unpack(archive, entry, target)
                written += 1
        print("{n}: {w} written, {s} already there".format(n=path.name, w=written, s=same))
        _restore_git(facts.get("git", {}))
    if aside.exists():
        print("Set aside: {p}".format(p=aside))
    for target in kept:
        print("KEPT, differs from the package: {p}".format(p=target))
    if kept:
        print("Use --replace to take the package's version; the existing one is set aside.")
    return len(kept)


def _restore_git(facts: dict) -> None:
    """The identity and the extra remotes, for this clone, where not set yet."""
    if not _git("rev-parse", "--git-dir"):
        return
    for key in ("user.name", "user.email"):
        if facts.get(key) and not _git("config", key):
            _git("config", key, facts[key])
            print("git {k} set for this clone".format(k=key))
    present = _git("remote").split()
    for name, url in facts.get("remotes", {}).items():
        if name not in present:
            _git("remote", "add", name, url)
            print("git remote {n} added".format(n=name))


# -- setup and check --------------------------------------------------------------------


def setup() -> None:
    """Both installations: the one that is used, and the one that is worked in."""
    subprocess.run([str(ROOT / "install" / "install-macos.sh"), "--with-gui"], check=True)
    python = ROOT / ".venv" / "bin" / "python"
    if not python.exists():
        subprocess.run([sys.executable, "-m", "venv", str(ROOT / ".venv")], check=True)
    # The pip that comes with macOS is too old for an editable install from a
    # pyproject.toml alone, so it goes first and on its own.
    pip = [str(python), "-m", "pip", "install", "--quiet", "--upgrade"]
    subprocess.run(pip + ["pip"], check=True)
    subprocess.run(pip + ["-e", ".[dev,gui]"], check=True, cwd=str(ROOT))
    print("Both installations are ready. Open a new terminal window, then: lrcs")


def _index_says(index: Path) -> Tuple[bool, str]:
    if not index.is_file():
        return False, "missing"
    db = sqlite3.connect(index.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        sound = db.execute("pragma quick_check").fetchone()[0] == "ok"
        catalogs = db.execute("select count(*) from catalogs").fetchone()[0]
        photos = db.execute("select count(*) from photos").fetchone()[0]
        drives = [row[0] for row in db.execute("select label from volumes order by label")]
    except sqlite3.Error as error:
        return False, str(error)
    finally:
        db.close()
    return sound, "{c} libraries, {p} photographs, drives: {d}".format(
        c=catalogs, p=photos, d=", ".join(drives) or "none"
    )


def _version_of(command: Path) -> Optional[str]:
    try:
        result = subprocess.run([str(command), "--version"], capture_output=True, text=True)
    except OSError:
        return None
    found = re.search(r"\br(\d+\.\d+\.\d+)", result.stdout)
    return found.group(1) if found else None


def check() -> bool:
    """Look at everything, change nothing, and say what is not as it should be."""
    places = targets()
    rows: List[Tuple[bool, str, str]] = []
    config = places["config"]
    rows.append((config.is_dir(), "settings", str(config)))
    for name in ("preferences.json", "profiles", "metasearch-profiles"):
        rows.append(((config / name).exists(), name, ""))
    sound, said = _index_says(default_index_path())
    rows.append((sound, "index", said))
    notes = sum(1 for _ in _files(places["memory"]))
    rows.append((notes > 0, "assistant memory", "{n} files".format(n=notes)))
    backups = sum(1 for _ in _files(places["backups"]))
    rows.append((backups > 0, "backups and journals", "{n} files".format(n=backups)))
    bin_dir = Path(os.environ.get("LRFC_BIN", str(Path.home() / ".local" / "bin")))
    for command in ("lrcs", "lrfc", "lrms", "lrlink", "lrcheck", "lrkey"):
        version = _version_of(bin_dir / command)
        rows.append((version == __version__, command, version or "does not start"))
    rows.append((shutil.which("lrcs") is not None, "PATH", "lrcs found by name"))
    rows.append(((ROOT / ".venv/bin/pytest").exists(), "development environment", ".venv"))
    for key in ("user.name", "user.email"):
        rows.append((bool(_git("config", key)), "git " + key, ""))
    for good, name, detail in rows:
        print("{g:8} {n:24} {d}".format(g="ok" if good else "MISSING", n=name, d=detail).rstrip())
    return all(row[0] for row in rows)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Move LR-CompanionSuite to another Mac.")
    commands = parser.add_subparsers(dest="command", required=True)
    packing = commands.add_parser("pack", help="make the private package, on the old Mac")
    packing.add_argument("--out", required=True, type=Path, help="a folder outside the repository")
    packing.add_argument(
        "--backups", action="store_true", help="package the catalog backups and journals instead"
    )
    restoring = commands.add_parser("restore", help="unpack it, on the new Mac")
    restoring.add_argument("packages", nargs="+", type=Path)
    restoring.add_argument("--replace", action="store_true", help="set differing files aside")
    commands.add_parser("setup", help="install the suite and the development environment")
    commands.add_parser("check", help="say what is in place and what is missing")
    commands.add_parser("prompt", help="print the first prompt for the assistant")
    options = parser.parse_args(argv)
    if options.command == "pack":
        pack(options.out, options.backups)
    elif options.command == "restore":
        return 1 if restore(options.packages, options.replace) else 0
    elif options.command == "setup":
        setup()
    elif options.command == "check":
        return 0 if check() else 1
    else:
        print(START_PROMPT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
