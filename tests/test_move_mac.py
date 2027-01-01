"""Moving to another Mac: the package has to arrive whole, or say that it did not."""

from __future__ import annotations

import importlib.util
import json
import sqlite3
import zipfile
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "move_mac.py"


@pytest.fixture()
def move(tmp_path, monkeypatch):
    """The script, with a home of its own and a checkout called as it is called."""
    spec = importlib.util.spec_from_file_location("move_mac", str(SCRIPT))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    _machine(module, monkeypatch, tmp_path / "old")
    return module


def _machine(move, monkeypatch, home: Path) -> Path:
    root = home / "Projects" / "LR-CompanionSuite"
    root.mkdir(parents=True)
    config = home / "config"
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("LRFC_CONFIG_DIR", str(config))
    monkeypatch.setenv("LRFC_BACKUP_DIR", str(config / "backups"))
    monkeypatch.setenv("LRFC_REPORT_DIR", str(config / "reports"))
    monkeypatch.setenv("LRFC_LOG_DIR", str(home / "logs"))
    monkeypatch.setattr(move, "ROOT", root)
    return config


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _furnish(move, config: Path) -> None:
    _write(config / "preferences.json", '{"language": "de"}')
    _write(config / "metasearch-profiles" / "Grün.json", "{}")
    _write(config / "reports" / "plan.csv", "a,b")
    _write(config / "backups" / "one.lrcat", "same bytes")
    _write(config / "backups" / "two.lrcat", "same bytes")
    _write(config / "backups" / "one.lrfc-journal.jsonl", "{}")
    _write(config / "keywordcraft-runs" / "a" / "a.lrcat", "same bytes")
    db = sqlite3.connect(str(config / move.INDEX_NAME))
    db.executescript(
        "create table catalogs(id); create table photos(id); create table volumes(label);"
        "insert into photos values (1); insert into volumes values ('Platte');"
    )
    db.close()
    memory = move.claude_memory(move.ROOT)
    _write(memory / "MEMORY.md", "- new\n")
    _write(memory / "new.md", "new")
    older = move.claude_memory(move.ROOT.parent / "LR-FolderCraft")
    _write(older / "MEMORY.md", "- old\n")
    _write(older / "old.md", "old")
    storage = move._code_storage() / "abc"  # noqa: SLF001
    _write(storage / "workspace.json", '{"folder": "file:///x/LR-FolderCraft"}')
    _write(storage / "chatSessions" / "1.jsonl", "chat")


def test_everything_arrives_on_the_other_machine(move, tmp_path, monkeypatch):
    _furnish(move, move.config_dir())
    packages = [move.pack(tmp_path / "out", backups=flag) for flag in (False, True)]
    config = _machine(move, monkeypatch, tmp_path / "new")

    assert move.restore(packages, replace=False) == 0

    assert (config / "metasearch-profiles" / "Grün.json").is_file()
    assert (config / "reports" / "plan.csv").read_text() == "a,b"
    assert (config / "backups" / "two.lrcat").read_text() == "same bytes"
    assert (config / "backups" / "one.lrfc-journal.jsonl").is_file()
    assert (config / "keywordcraft-runs" / "a" / "a.lrcat").is_file()
    assert (config / "history/copilot-chats/LR-FolderCraft/1.jsonl").read_text() == "chat"
    assert move._index_says(config / move.INDEX_NAME) == (  # noqa: SLF001
        True,
        "0 libraries, 1 photographs, drives: Platte",
    )
    memory = move.claude_memory(move.ROOT)
    assert "new-Projects" in str(memory)
    assert (memory / "MEMORY.md").read_text() == "- new\n- old\n"
    assert (memory / "old.md").is_file()


def test_the_small_package_says_nothing_of_the_backups(move, tmp_path):
    _furnish(move, move.config_dir())
    with zipfile.ZipFile(str(move.pack(tmp_path / "out", backups=False))) as archive:
        files = json.loads(archive.read(move.MANIFEST).decode("utf-8"))["files"]
    assert not [f for f in files if f["path"].endswith((".lrcat", "journal.jsonl"))]


def test_identical_backups_are_stored_once(move, tmp_path):
    _furnish(move, move.config_dir())
    with zipfile.ZipFile(str(move.pack(tmp_path / "out", backups=True))) as archive:
        blobs = [n for n in archive.namelist() if n.startswith("blobs/")]
        files = json.loads(archive.read(move.MANIFEST).decode("utf-8"))["files"]
    assert (len(files), len(blobs)) == (4, 2)


def test_a_file_that_differs_is_kept_unless_told_otherwise(move, tmp_path, monkeypatch, capsys):
    _furnish(move, move.config_dir())
    package = move.pack(tmp_path / "out", backups=False)
    config = _machine(move, monkeypatch, tmp_path / "new")
    _write(config / "preferences.json", "mine")

    assert move.restore([package], replace=False) == 1
    assert (config / "preferences.json").read_text() == "mine"
    assert "KEPT" in capsys.readouterr().out

    assert move.restore([package], replace=True) == 0
    assert (config / "preferences.json").read_text() == '{"language": "de"}'
    aside = list(config.glob("before-move-*/config/preferences.json"))
    assert [p.read_text() for p in aside] == ["mine"]


def _tamper(move, package: Path, target: Path, path=None, blob=None) -> Path:
    with zipfile.ZipFile(str(package)) as old, zipfile.ZipFile(str(target), "w") as new:
        for name in old.namelist():
            data = old.read(name)
            if name == move.MANIFEST and path:
                facts = json.loads(data.decode("utf-8"))
                facts["files"][0]["path"] = path
                data = json.dumps(facts).encode("utf-8")
            if name.startswith("blobs/") and blob:
                data = blob
            new.writestr(name, data)
    return target


def test_damage_and_escapes_are_refused(move, tmp_path, monkeypatch):
    _furnish(move, move.config_dir())
    package = move.pack(tmp_path / "out", backups=False)
    config = _machine(move, monkeypatch, tmp_path / "new")

    for path in ("../outside", "/outside"):
        with pytest.raises(SystemExit, match="unexpected path"):
            move.restore([_tamper(move, package, tmp_path / "bad.zip", path=path)], False)
    with pytest.raises(SystemExit, match="Damaged"):
        move.restore([_tamper(move, package, tmp_path / "bad.zip", blob=b"x")], False)
    assert not [p for p in config.rglob("*") if p.is_file()]


def test_the_package_may_not_be_put_into_the_public_repository(move):
    with pytest.raises(SystemExit, match="public"):
        move.pack(move.ROOT / "out", backups=False)


def test_an_index_kept_elsewhere_travels_and_its_place_does_not(move, tmp_path, monkeypatch):
    import json

    config = move.config_dir()
    _furnish(move, config)
    elsewhere = tmp_path / "drive" / "library-index.db"
    elsewhere.parent.mkdir()
    (config / move.INDEX_NAME).rename(elsewhere)
    _write(
        config / "preferences.json", json.dumps({"language": "de", "index_file": str(elsewhere)})
    )
    package = move.pack(tmp_path / "out", backups=False)
    elsewhere.unlink()
    with pytest.raises(SystemExit):
        move.pack(tmp_path / "out2", backups=False)

    config = _machine(move, monkeypatch, tmp_path / "new")
    assert move.restore([package], replace=False) == 0
    assert json.loads((config / "preferences.json").read_text()) == {"language": "de"}
    assert (config / move.INDEX_NAME).is_file()
