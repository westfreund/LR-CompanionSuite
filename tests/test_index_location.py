"""Where the index is kept, and moving it without losing anything (O-42)."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from lrcompanion import preferences
from lrcompanion.metasearch import default_index_path, location, standard_index_path
from lrcompanion.metasearch.main import main
from lrcompanion.metasearch.scan import scan
from lrcompanion.metasearch.store import Index, IndexError_


@pytest.fixture
def index(builder):
    """An index in the standard place, with something in it."""
    builder.add_photo("A0001.CR2", "2019-01-03T11:00:00")
    with Index.open() as opened:
        scan([builder.catalog_path], opened)
        opened.db.execute(
            "insert into filter_sets (name, filter, created, updated) values ('x','{}','','')"
        )
    return standard_index_path()


@pytest.fixture
def folder(tmp_path):
    place = tmp_path / "elsewhere"
    place.mkdir()
    return place


def test_the_index_is_copied_checked_and_used_from_then_on(index, folder):
    before = index.read_bytes()
    found = location.copy_to(index, folder)
    assert found.photos == 1
    assert default_index_path() == folder / "library-index.db"
    assert index.read_bytes() == before, "the original stays, untouched"
    with Index.open() as opened:
        assert opened.path == folder / "library-index.db"
        assert opened.db.execute("select count(*) from filter_sets").fetchone()[0] == 1
    assert [p.name for p in folder.iterdir()] == ["library-index.db"]


def test_an_index_already_there_is_never_overwritten(index, folder):
    with Index.open(folder / "library-index.db"):
        pass
    with pytest.raises(IndexError_):
        location.copy_to(index, folder)
    assert preferences.index_file() is None
    location.copy_to(index, folder, replace=True)
    aside = [p for p in folder.iterdir() if "-before-" in p.name]
    assert len(aside) == 1
    assert location.inspect(aside[0]).photos == 0
    assert location.inspect(default_index_path()).photos == 1


def test_a_place_that_is_gone_is_not_quietly_started_afresh(index, folder):
    location.copy_to(index, folder)
    (folder / "library-index.db").unlink()
    with pytest.raises(IndexError_, match="not there right now"):
        Index.open()
    assert list(folder.iterdir()) == []
    assert location.missing() == folder / "library-index.db"
    assert main(["location", "--standard"]) == 0
    assert location.missing() is None
    with Index.open(create=False) as opened:
        assert opened.counts()["photos"] == 1


def test_a_lightroom_catalog_is_not_taken_for_an_index(builder, index):
    before = Path(builder.catalog_path).read_bytes()
    with pytest.raises(IndexError_):
        location.use(builder.catalog_path)
    with pytest.raises(IndexError_, match="Lightroom catalog"):
        Index.open(builder.catalog_path)
    assert Path(builder.catalog_path).read_bytes() == before
    assert preferences.index_file() is None


def test_a_failed_copy_changes_nothing(index, folder, monkeypatch):
    def half(_source, target):
        sqlite3.connect(str(target)).close()
        raise OSError("drive full")

    monkeypatch.setattr(location, "_snapshot", half)
    with pytest.raises(IndexError_, match="drive full"):
        location.copy_to(index, folder)
    assert list(folder.iterdir()) == []
    assert default_index_path() == index


def test_the_command_says_where_and_moves(index, folder, capsys):
    assert main(["location"]) == 0
    assert "the standard place" in capsys.readouterr().out
    assert main(["location", "--copy-to", str(folder)]) == 0
    assert "was left where it is" in capsys.readouterr().out
    assert main(["status"]) == 0
    assert str(folder) in capsys.readouterr().out
    assert main(["location", "--use", str(index)]) == 0
    assert preferences.index_file() is None, "the standard place is no special choice"
