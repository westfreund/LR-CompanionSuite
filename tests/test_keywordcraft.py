"""LR-KeywordCraft: keywords out of the folder name (O-50)."""

from __future__ import annotations

import json
import os
import re
import shutil
import sqlite3
import sys
import time
import unicodedata
from dataclasses import replace
from pathlib import Path

import pytest

from lrcompanion.catalog.db import open_catalog
from lrcompanion.keywordcraft import CheckFailed, KeywordCraftError, default_runs_dir
from lrcompanion.keywordcraft import apply as writing
from lrcompanion.keywordcraft import rename as renaming
from lrcompanion.keywordcraft.apply import _recount, apply_plan, genealogy_step, runs, undo
from lrcompanion.keywordcraft.correct import apply_corrections, plan_corrections
from lrcompanion.keywordcraft.hints import hints_for, library_names
from lrcompanion.keywordcraft.main import main
from lrcompanion.keywordcraft.plan import (
    blocking,
    build_plan,
    check_library,
    choose,
    folders_of,
    newest_version,
    texts_in,
    words_of,
)
from lrcompanion.keywordcraft.rename import (
    apply_renames,
    plan_renames,
    take_back,
    take_back_all,
)
from lrcompanion.keywordcraft.review import Keyword, read_keywords, review, write_csv
from lrcompanion.keywordcraft.spelling import SILENT, Spelling, ask_macos, look_up
from lrcompanion.keywordcraft.words import KINDS, Options, read_path

ROOT = "/Volumes/Bilder/Fujifilm/"


def words(path: str, root: str = ROOT, **options) -> list:
    options.setdefault("library", "Fujifilm")
    return [fact.text for fact in read_path(root, path, Options(**options)).facts]


# -- what a path states -------------------------------------------------------


def test_the_example_this_was_asked_for_with():
    assert words("2026-11/2026-11-20 Bilderschule/") == [
        "Bilderschule",
        "2026-11-20",
        "2026",
        "November",
        "Fujifilm",
    ]


@pytest.mark.parametrize(
    "path, expected",
    [
        # however the date is written, the keyword has one form
        ("2026.06.06 BoundCon/", ["BoundCon", "2026-06-06", "2026", "Juni"]),
        ("20261120 Zoo/", ["Zoo", "2026-11-20", "2026", "November"]),
        ("20.11.2026 Zoo/", ["Zoo", "2026-11-20", "2026", "November"]),
        ("2026-12-24/", ["2026-12-24", "2026", "Dezember"]),
        # a period states what is true of all of it, and no single day
        ("2025-10-19...26 Herbst/", ["Herbst", "2025", "Oktober"]),
        ("2025-10-19-26 Herbst/", ["Herbst", "2025", "Oktober"]),
        ("2025-10-28 bis 2025-11-02 Herbst/", ["Herbst", "2025"]),
        ("2025-12-30...2026-01-02 Silvester/", ["Silvester"]),
        # a hyphen between words separates two keywords, not two days
        ("2026-09-07 - 12 Freunde/", ["12 Freunde", "2026-09-07", "2026", "September"]),
        ("2026-09-07 Hafen - Nacht/", ["Hafen", "Nacht", "2026-09-07", "2026", "September"]),
        ("2026-09-07 Graz-Umgebung/", ["Graz-Umgebung", "2026-09-07", "2026", "September"]),
        # Lightroom reads a comma as the end of a keyword
        ("2025-05-31 Yvonne, Ori/", ["Yvonne", "Ori", "2025-05-31", "2025", "Mai"]),
        # nothing is made up where nothing is stated
        ("Portfolio/", ["Portfolio"]),
        ("2026-13-45 Zoo/", ["2026-13-45 Zoo"]),
        ("2026-02-30 Zoo/", ["2026-02-30 Zoo"]),
        # how a photograph is stored says nothing about it
        ("RAW/2026-09-11 Perdika /", ["Perdika", "2026-09-11", "2026", "September"]),
        ("_Neu/", []),
        # a counter is not a keyword
        ("2026-09-07 (2)/", ["2026-09-07", "2026", "September"]),
        # the layouts LR-FolderCraft itself makes
        ("2019/01/03/", ["2019-01-03", "2019", "Januar"]),
        ("2019/2019-W01/", ["2019"]),
        ("2026/11 November/", ["2026", "November"]),
        ("2026 Sommerurlaub/Strand/", ["Sommerurlaub", "Strand", "2026"]),
        # the innermost date wins whole
        ("2026-10/2026-11-01 Zoo/", ["Zoo", "2026-11-01", "2026", "November"]),
    ],
)
def test_what_a_folder_name_yields(path, expected):
    assert words(path, library="") == expected


def test_a_root_folder_counts_only_when_it_is_a_shooting_of_its_own():
    """Added to Lightroom by itself, the shooting's folder is the root."""
    assert words("", root="/Volumes/X/RAW/2026.01.17 Mandy Versuch/", library="") == [
        "Mandy Versuch",
        "2026-01-17",
        "2026",
        "Januar",
    ]
    assert words("", root="/Volumes/X/Griechenland Segeln 2026/", library="") == []


def test_a_name_stored_decomposed_gives_a_composed_keyword():
    """Folder names from a Mac can carry the two dots as their own character."""
    stored = unicodedata.normalize("NFD", "2025-05-30 München/")
    assert stored != "2025-05-30 München/"
    assert words(stored, library="")[0] == unicodedata.normalize("NFC", "München")


def test_every_choice_changes_what_comes_out():
    path = "Reise/2026-11-20 Hafen - Nacht/"
    assert "Hafen - Nacht" in words(path, split=False)
    assert "Reise" in words(path)
    assert "Reise" not in words(path, parents=False)
    assert "Reise" not in words(path, storage=("reise",))
    assert "20.11.2026" in words(path, date_style="german")
    assert "2026.11.20" in words(path, date_style="dots")
    assert "November" in words(path, month_language="en")
    assert words("2026-03-01/", month_language="en", library="") == ["2026-03-01", "2026", "March"]
    for kind in KINDS:
        left = read_path(ROOT, path, Options(kinds=frozenset(KINDS) - {kind}, library="L")).facts
        assert kind not in {fact.kind for fact in left}
        assert left


# -- the plan -----------------------------------------------------------------


@pytest.fixture
def library(builder):
    """Three days, one undated folder, and some keywords there already."""
    builder.with_keyword_list()
    day = "2026-11/2026-11-20 Bilderschule/"
    first = builder.add_photo("A1.CR2", folder=day, virtual_copies=1)
    builder.add_photo("A2.CR2", folder=day)
    builder.add_photo("B1.CR2", folder="2026-11/2026-11-21 Hafen - Nacht/")
    builder.add_photo("C1.CR2", folder="Portfolio/")
    top = builder.root_keyword
    builder.tag(first, builder.add_keyword("november", parent=top))
    builder.tag(first, builder.add_keyword("Eigenes", parent=top))
    return builder


OPTIONS = Options(library="Fujifilm")


def plan_for(builder, *wanted, options=OPTIONS, left_out=()):
    folders = folders_of(builder.catalog_path)
    chosen = choose(folders, wanted) if wanted else folders
    return build_plan(builder.catalog_path, [f.id for f in chosen], options, left_out)


def keywords_by_photo(builder) -> dict:
    found: dict = {}
    for name, image, word in builder.query(
        "select f.idx_filename, i.id_local, k.name from Adobe_images i"
        " join AgLibraryFile f on f.id_local = i.rootFile"
        " left join AgLibraryKeywordImage ki on ki.image = i.id_local"
        " left join AgLibraryKeyword k on k.id_local = ki.tag"
    ):
        found.setdefault((name, image), set()).update({word} if word else ())
    return found


def everything(path) -> dict:
    """Every row of every table."""
    db = sqlite3.connect(str(path))
    try:
        names = [r[0] for r in db.execute("select name from sqlite_master where type = 'table'")]
        return {n: sorted(map(repr, db.execute('select * from "{n}"'.format(n=n)))) for n in names}
    finally:
        db.close()


def test_the_plan_counts_what_is_missing_and_writes_nothing(library):
    before = Path(library.catalog_path).read_bytes()
    plan = plan_for(library, "2026-11")
    rows = {word.text: word for word in words_of(plan)}
    # Two files, one of them with a virtual copy: three photographs.
    assert rows["Bilderschule"].missing == 3
    # Already there in lower case, which is the same keyword to Lightroom.
    assert (rows["November"].missing, rows["November"].already) == (3, 1)
    assert not rows["November"].is_new
    assert rows["Fujifilm"].missing == 4
    assert "Portfolio" not in rows
    assert plan.photographs == 4
    assert Path(library.catalog_path).read_bytes() == before


def test_a_keyword_hanging_deeper_is_used_rather_than_doubled(library):
    months = library.add_keyword("Orte", parent=library.root_keyword)
    deeper = library.add_keyword("Hafen", parent=months)
    plan = plan_for(library, "2026-11")
    assert {a.tag for a in plan.additions if a.text == "Hafen"} == {deeper}


def test_two_deeper_keywords_of_one_name_are_not_guessed_between(library):
    for above in ("Orte", "Menschen"):
        parent = library.add_keyword(above, parent=library.root_keyword)
        library.add_keyword("Hafen", parent=parent)
    plan = plan_for(library, "2026-11")
    assert {a.tag for a in plan.additions if a.text == "Hafen"} == {None}


def test_a_folder_that_is_not_there_is_an_error_not_an_empty_run(library):
    with pytest.raises(KeywordCraftError, match="no folder called"):
        plan_for(library, "2026-12")
    # and a name that is only the beginning of another one does not count
    with pytest.raises(KeywordCraftError):
        plan_for(library, "Port")


# -- writing ------------------------------------------------------------------


def test_every_photograph_gets_what_it_lacked_and_keeps_what_it_had(library, tmp_path):
    result = apply_plan(plan_for(library, "2026-11"), tmp_path / "runs")
    found = keywords_by_photo(library)
    full = {"Bilderschule", "2026-11-20", "2026", "november", "Fujifilm"}
    for (name, _image), carried in found.items():
        if name == "A2.CR2":
            assert carried == full
        if name == "B1.CR2":
            assert carried == {"Hafen", "Nacht", "2026-11-21", "2026", "november", "Fujifilm"}
        if name == "C1.CR2":
            assert carried == set()
    # the master kept its own keyword; the virtual copy never had it
    both = [carried for (name, _image), carried in found.items() if name == "A1.CR2"]
    assert sorted(map(sorted, both)) == sorted(map(sorted, [full, full | {"Eigenes"}]))
    assert result.photographs == 4
    # A second look finds nothing left to do.
    assert not plan_for(library, "2026-11").wanted


def test_only_the_tables_lightroom_writes_are_touched(library, tmp_path):
    before = everything(library.catalog_path)
    apply_plan(plan_for(library, "2026-11"), tmp_path / "runs")
    after = everything(library.catalog_path)
    assert {name for name in before if before[name] != after[name]} == {
        "Adobe_images",
        "Adobe_variablesTable",
        "AgLibraryKeyword",
        "AgLibraryKeywordCooccurrence",
        "AgLibraryKeywordImage",
        "AgLibraryKeywordPopularity",
    }


def test_a_new_keyword_looks_like_one_lightroom_made(library, tmp_path):
    apply_plan(plan_for(library, "2026-11"), tmp_path / "runs")
    root = library.root_keyword
    row = library.query(
        "select id_local, lc_name, genealogy, parent, imageCountCache, keywordType,"
        " includeOnExport, includeParents, includeSynonyms, typeof(dateCreated),"
        " typeof(lastApplied), dateCreated from AgLibraryKeyword where name = 'Bilderschule'"
    )[0]
    tag = row[0]
    assert row[1:9] == (
        "bilderschule",
        genealogy_step(root) + genealogy_step(tag),
        root,
        None,
        None,
        1,
        1,
        1,
    )
    assert row[9:11] == ("real", "real")
    # seconds since 2001, so neither the Unix clock nor nothing
    assert abs(row[11] - (time.time() - 978307200)) < 300


def test_the_way_down_carries_the_number_of_digits():
    assert genealogy_step(94387) + genealogy_step(161297) == "/594387/6161297"


def test_ids_come_from_the_one_counter_and_it_stays_a_number(library, tmp_path):
    before = library.query(
        "select value from Adobe_variablesTable where name = 'Adobe_entityIDCounter'"
    )[0][0]
    apply_plan(plan_for(library, "2026-11"), tmp_path / "runs")
    after, kind = library.query(
        "select value, typeof(value) from Adobe_variablesTable where name = 'Adobe_entityIDCounter'"
    )[0]
    assert kind == "real"
    fresh = [r[0] for r in library.query("select id_local from AgLibraryKeywordImage")]
    fresh += [r[0] for r in library.query("select id_local from AgLibraryKeyword")]
    fresh += [r[0] for r in library.query("select id_local from AgLibraryKeywordPopularity")]
    fresh = [number for number in fresh if number >= before]
    assert fresh and len(fresh) == len(set(fresh)) and max(fresh) < after


def derived_tables_agree(builder) -> bool:
    pairs = {
        (a, b): n
        for a, b, n in builder.query("select tag1, tag2, value from AgLibraryKeywordCooccurrence")
    }
    counted = {
        (float(a), float(b)): float(n)
        for a, b, n in builder.query(
            "select a.tag, b.tag, count(*) from AgLibraryKeywordImage a"
            " join AgLibraryKeywordImage b on a.image = b.image and a.tag <> b.tag group by 1, 2"
        )
    }
    used = dict(builder.query("select tag, occurrences from AgLibraryKeywordPopularity"))
    really = dict(builder.query("select tag, count(*) from AgLibraryKeywordImage group by 1"))
    touched = {tag for pair in pairs for tag in pair}
    return (
        pairs == {p: n for p, n in counted.items() if set(p) & touched}
        and bool(pairs)
        and all(used[float(tag)] == n for tag, n in really.items() if float(tag) in used)
        and bool(used)
    )


def test_the_tables_behind_the_suggestions_agree_with_the_assignments(library, tmp_path):
    result = apply_plan(plan_for(library, "2026-11"), tmp_path / "runs")
    assert derived_tables_agree(library)
    kept = library.query("select tag from AgLibraryKeywordPopularity")
    undo(result.journal)
    gone = library.query("select tag from AgLibraryKeywordPopularity")
    assert len(gone) < len(kept)
    assert not library.query(
        "select 1 from AgLibraryKeywordPopularity where tag not in"
        " (select id_local from AgLibraryKeyword)"
    )


def test_a_keyword_left_out_is_not_written(library, tmp_path):
    plan = plan_for(library, "2026-11").without(["bilderschule"])
    apply_plan(plan, tmp_path / "runs")
    assert not library.query("select 1 from AgLibraryKeyword where name = 'Bilderschule'")
    assert library.query("select 1 from AgLibraryKeyword where name = '2026-11-20'")


def test_the_backup_is_the_library_as_it_was(library, tmp_path):
    before = Path(library.catalog_path).read_bytes()
    result = apply_plan(plan_for(library, "2026-11"), tmp_path / "runs")
    assert Path(result.backup).read_bytes() == before


def test_the_journal_names_each_row_before_it_is_written(library, tmp_path, monkeypatch):
    """Cut short in the middle, the journal still says what was being done."""
    seen = {}
    original = writing._recount

    def stop(conn, tags):
        journal = next((tmp_path / "runs").glob("*/*.jsonl"))
        seen["events"] = [json.loads(line) for line in journal.read_text("utf-8").splitlines()]
        seen["rows"] = conn.scalar("select count(*) from AgLibraryKeywordImage")
        raise RuntimeError("power cut")

    before = everything(library.catalog_path)
    plan = plan_for(library, "2026-11")
    monkeypatch.setattr(writing, "_recount", stop)
    with pytest.raises(RuntimeError, match="power cut"):
        apply_plan(plan, tmp_path / "runs")
    announced = sum(len(e["rows"]) for e in seen["events"] if e["event"] == "assign-begin")
    assert announced == plan.assignments == seen["rows"] - 2
    # One transaction: none of it is in the catalog.
    assert everything(library.catalog_path) == before
    run = runs(tmp_path / "runs")[0]
    assert not run.finished
    with pytest.raises(KeywordCraftError, match="never changed"):
        undo(run.journal)
    monkeypatch.setattr(writing, "_recount", original)
    apply_plan(plan_for(library, "2026-11"), tmp_path / "runs")


def test_a_failed_check_afterwards_puts_the_backup_back(library, tmp_path, monkeypatch):
    before = everything(library.catalog_path)
    plan = plan_for(library, "2026-11")
    monkeypatch.setattr(writing, "_problem_after", lambda *_: "row counts")
    with pytest.raises(KeywordCraftError, match="put back"):
        apply_plan(plan, tmp_path / "runs")
    assert everything(library.catalog_path) == before
    assert not runs(tmp_path / "runs")[0].finished


def test_the_check_afterwards_notices_a_missing_row(library, tmp_path, monkeypatch):
    plan = plan_for(library, "2026-11")
    seen = []
    original = writing._problem_after

    def spoil(catalog, expected):
        db = sqlite3.connect(str(catalog))
        db.execute("delete from AgLibraryKeywordImage where id_local = ?", (expected.rows[0][0],))
        db.execute(
            "insert into AgLibraryKeywordImage values (?, ?, ?)", (999999, *expected.rows[0][1:])
        )
        db.commit()
        db.close()
        seen.append(original(catalog, expected))
        return seen[0]

    monkeypatch.setattr(writing, "_problem_after", spoil)
    with pytest.raises(KeywordCraftError):
        apply_plan(plan, tmp_path / "runs")
    assert seen == ["assignments"]


# -- when a run must not begin ------------------------------------------------


def names(checks) -> list:
    return [check.name for check in blocking(checks)]


def test_a_library_open_in_lightroom_is_refused(library, tmp_path):
    plan = plan_for(library, "2026-11")
    before = Path(library.catalog_path).read_bytes()
    lock = Path(str(library.catalog_path) + ".lock")
    lock.write_text("")
    assert names(check_library(library.catalog_path, tmp_path)) == ["lightroom-closed"]
    with pytest.raises(KeywordCraftError, match="Quit Lightroom"):
        apply_plan(plan, tmp_path / "runs")
    lock.unlink()
    assert Path(library.catalog_path).read_bytes() == before
    assert not (tmp_path / "runs").exists()


def test_changes_lying_beside_the_catalog_are_refused(library, tmp_path):
    """The backup is the one file; it would silently lack them."""
    plan = plan_for(library, "2026-11")
    side = Path(str(library.catalog_path) + "-wal")
    side.write_bytes(b"something" * 9)
    checks = check_library(library.catalog_path, tmp_path)
    assert names(checks) == ["changes-in-catalog"]
    assert "nicht löschen" in blocking(checks)[0].message("de")
    with pytest.raises(KeywordCraftError):
        apply_plan(plan, tmp_path / "runs")
    # What SQLite leaves on exFAT after a clean close: a log, and nothing in it.
    side.write_bytes(b"x")
    assert not names(check_library(library.catalog_path, tmp_path))
    apply_plan(plan, tmp_path / "runs")
    assert not side.exists()


def test_an_older_library_is_refused_until_lightroom_has_upgraded_it(library, tmp_path):
    db = sqlite3.connect(str(library.catalog_path))
    db.execute("update Adobe_variablesTable set value='1400000' where name='Adobe_DBVersion'")
    db.commit()
    db.close()
    assert names(check_library(library.catalog_path, tmp_path)) == ["current-version"]
    with pytest.raises(KeywordCraftError, match="upgrade"):
        apply_plan(plan_for(library, "2026-11"), tmp_path / "runs")


def test_current_means_what_the_newest_library_says(library, tmp_path):
    assert newest_version(["1400000"]) == "1504001"
    assert newest_version(["1400000", "1600000"]) == "1600000"
    checks = check_library(library.catalog_path, tmp_path, "1600000")
    assert names(checks) == ["current-version"]


def test_a_catalog_without_these_tables_is_refused(builder, tmp_path):
    builder.add_photo("A1.CR2", folder="2026-11-20 Zoo/")
    # Without a single keyword there is nothing to hang one on, and it says so.
    assert "keyword-list" in names(check_library(builder.catalog_path, tmp_path))
    with sqlite3.connect(builder.catalog_path) as conn:
        conn.execute("drop table AgLibraryKeywordImage")
    assert "keyword-tables" in names(check_library(builder.catalog_path, tmp_path))


def test_a_damaged_id_counter_stops_a_run(library, tmp_path):
    db = sqlite3.connect(str(library.catalog_path))
    db.execute(
        "update Adobe_variablesTable set value = cast(value as text)"
        " where name = 'Adobe_entityIDCounter'"
    )
    db.commit()
    db.close()
    assert names(check_library(library.catalog_path, tmp_path)) == ["id-counter-type"]


def test_a_library_changed_since_the_preview_is_not_written(library, tmp_path):
    plan = plan_for(library, "2026-11")
    library.add_photo("A3.CR2", folder="2026-11/2026-11-20 Bilderschule/")
    before = everything(library.catalog_path)
    with pytest.raises(KeywordCraftError, match="changed since") as caught:
        apply_plan(plan, tmp_path / "runs")
    assert "seit der Vorschau" in caught.value.message("de")
    assert everything(library.catalog_path) == before


# -- taking a run back --------------------------------------------------------


def test_undo_leaves_the_library_as_it_was(library, tmp_path):
    before = keywords_by_photo(library)
    words_before = library.query("select name from AgLibraryKeyword order by 1")
    result = apply_plan(plan_for(library, "2026-11"), tmp_path / "runs")
    assert keywords_by_photo(library) != before
    taken = undo(result.journal)
    assert taken.removed == result.assignments and not taken.gone_already
    assert keywords_by_photo(library) == before
    assert library.query("select name from AgLibraryKeyword order by 1") == words_before
    with pytest.raises(KeywordCraftError, match="already"):
        undo(result.journal)
    assert runs(tmp_path / "runs")[0].undone


def test_undo_keeps_what_was_done_in_lightroom_since(library, tmp_path):
    result = apply_plan(plan_for(library, "2026-11"), tmp_path / "runs")
    # An evening in Lightroom: a new keyword of one's own, one of the run's
    # keywords used on another photograph, and one taken off again.
    db = sqlite3.connect(str(library.catalog_path))
    used = db.execute("select id_local from AgLibraryKeyword where name='Hafen'").fetchone()[0]
    other = db.execute(
        "select i.id_local from Adobe_images i join AgLibraryFile f on f.id_local = i.rootFile"
        " where f.idx_filename = 'C1.CR2'"
    ).fetchone()[0]
    db.execute("insert into AgLibraryKeywordImage values (888881, ?, ?)", (other, used))
    db.execute(
        "delete from AgLibraryKeywordImage where tag ="
        " (select id_local from AgLibraryKeyword where name = 'Nacht')"
    )
    db.execute("update Adobe_images set rating = 5 where id_local = ?", (other,))
    db.commit()
    db.close()

    taken = undo(result.journal)
    assert taken.gone_already == 1
    assert taken.keywords_kept == ("Hafen",)
    assert "Nacht" in taken.keywords_removed
    found = {name: carried for (name, _image), carried in keywords_by_photo(library).items()}
    assert found["C1.CR2"] == {"Hafen"}
    assert found["B1.CR2"] == set()
    assert library.query("select rating from Adobe_images where id_local = ?", (other,)) == [(5,)]


def test_undo_refuses_a_journal_of_another_tool(tmp_path):
    journal = tmp_path / "x.jsonl"
    journal.write_text('{"event": "run-start", "catalog": "x", "plan": {}}\n')
    with pytest.raises(KeywordCraftError, match="not the journal"):
        undo(journal)


def test_two_runs_in_one_second_keep_their_own_backups(library, tmp_path):
    first = apply_plan(plan_for(library, "2026-11/2026-11-20 Bilderschule"), tmp_path / "runs")
    second = apply_plan(plan_for(library, "2026-11"), tmp_path / "runs")
    assert Path(first.backup).parent != Path(second.backup).parent
    assert [run.journal for run in runs(tmp_path / "runs")][0] == second.journal


def test_a_catalog_in_wal_mode_is_one_whole_file_afterwards(library, tmp_path):
    """Every real catalog is in this mode."""
    library.close()
    db = sqlite3.connect(str(library.catalog_path))
    assert db.execute("pragma journal_mode = wal").fetchone()[0] == "wal"
    db.close()
    library._conn = sqlite3.connect(":memory:")  # what the fixture closes
    result = apply_plan(plan_for(library, "2026-11"), tmp_path / "runs")
    side = Path(str(library.catalog_path) + "-wal")
    assert not side.exists()
    copy = tmp_path / "only-the-one-file.lrcat"
    copy.write_bytes(Path(library.catalog_path).read_bytes())
    db = sqlite3.connect("file:{p}?immutable=1".format(p=copy), uri=True)
    count = db.execute("select count(*) from AgLibraryKeywordImage").fetchone()[0]
    db.close()
    assert count == result.assignments + 2


# -- the command line ---------------------------------------------------------


def test_the_command_line_from_check_to_undo(library, capsys):
    catalog = str(library.catalog_path)
    assert main(["check", catalog]) == 0
    assert main(["folders", catalog]) == 0
    assert "2026-11/2026-11-20 Bilderschule/" in capsys.readouterr().out
    assert main(["plan", catalog]) == 1
    assert "--folder" in capsys.readouterr().out

    before = Path(catalog).read_bytes()
    assert main(["plan", catalog, "--all", "--library-name", "Fujifilm"]) == 0
    shown = capsys.readouterr().out
    assert "Nothing was changed" in shown
    assert "Portfolio" in shown.split("No date")[1]
    assert Path(catalog).read_bytes() == before

    arguments = ["apply", catalog, "--folder", "2026-11", "--without", "Nacht", "--yes"]
    assert main(arguments + ["--leave-out", "library", "--month-language", "de"]) == 0
    journal = re.search(r"lrkey undo '([^']+)'", capsys.readouterr().out).group(1)
    assert Path(journal).is_relative_to(default_runs_dir())
    everything_there = set().union(*keywords_by_photo(library).values())
    assert "Hafen" in everything_there and "Nacht" not in everything_there

    assert main(["runs"]) == 0
    assert journal in capsys.readouterr().out
    assert main(["undo", journal, "--lang", "de"]) == 0
    assert "entfernt" in capsys.readouterr().out


def test_saying_no_changes_nothing(library, monkeypatch):
    before = Path(library.catalog_path).read_bytes()
    monkeypatch.setattr("builtins.input", lambda _prompt: "")
    assert main(["apply", str(library.catalog_path), "--all"]) == 0
    assert Path(library.catalog_path).read_bytes() == before


def test_there_is_no_way_round_a_lock(library, capsys):
    """Nothing that writes here offers to ignore it."""
    from lrcompanion.keywordcraft.main import build_parser

    with pytest.raises(SystemExit):
        build_parser().parse_args(["apply", "x.lrcat", "--all", "--ignore-lock"])


# -- names worth a second look ------------------------------------------------


@pytest.mark.parametrize(
    "text, proposal",
    [
        ("Stokholm", "Stockholm"),  # the library spells it otherwise
        ("Weihnachten am Marktplaz", "Weihnachten am Marktplatz"),  # so do other folders
        ("Botanischer Garten mit Alma", "Botanischer Garten, Alma"),
        ("Nationalpark Triglva", "Nationalpark, Triglav"),
        ("Der lange Abend als wir alle im Regen standen", ""),
    ],
)
def test_what_is_pointed_out(text, proposal):
    existing = {"Stockholm": 252, "Botanischer Garten": 374, "Alma": 9, "Nationalpark": 70}
    existing["Triglav"] = 70
    texts = {text: 3, "Weihnachten am Marktplatz": 454}
    assert [h.proposal for h in hints_for(texts, existing) if h.text == text] == [proposal]


@pytest.mark.parametrize(
    "text", ["Landau", "Botanischen Garten", "Jena", "Stockholm", "Almas Garten", "Versuch 2"]
)
def test_what_is_left_in_peace(text):
    """Names are not slips, grammar is not one, and a keyword is a decision."""
    existing = {"Lindau": 50, "Botanischer Garten": 374, "Gera": 9, "Stockholm": 2, "Versuch 1": 4}
    existing.update({"Stockholn": 900, "Alma": 9})
    assert not [h for h in hints_for({text: 3}, existing) if h.proposal]


def test_a_library_can_go_by_another_keyword():
    existing = {"Fujifilm": 257, "Leipzig": 1000, "Fujifilm Workshop": 3}
    assert library_names("Fujifilm X100VI", existing) == [
        "Fujifilm X100VI",
        "Fujifilm",
        "Fujifilm Workshop",
    ]


def test_a_correction_finds_the_keyword_that_is_there(library):
    """No second one beside it, which is the point of correcting."""
    options = replace(OPTIONS, renames=(("bilderschule", "November, Neu"),))
    plan = plan_for(library, "2026-11", options=options)
    texts = [a.text for a in plan.additions if a.kind == "text"]
    assert "Neu" in texts and "Bilderschule" not in texts
    assert "Bilderschule" in texts_in(plan.folders, options)


def test_corrections_lie_beside_the_library_and_travel_with_it(tmp_path):
    from lrcompanion.keywordcraft import names

    wanted = names.Names("Eins", {"Alt": "Neu"})
    here, there = tmp_path / "here", tmp_path / "there"
    here.mkdir()
    assert names.save(here / "One.lrcat", wanted) == here / "One.lrkey.json"
    assert json.loads((here / "One.lrkey.json").read_text("utf-8"))["texts"] == {"Alt": "Neu"}
    here.rename(there)
    assert names.load(there / "One.lrcat") == wanted
    # Broken by hand: no use, and not thrown away either.
    (there / "One.lrkey.json").write_text("{", encoding="utf-8")
    assert names.load(there / "One.lrcat") == names.Names()
    names.save(there / "One.lrcat", wanted)
    assert (there / "One.lrkey.json.unreadable").read_text("utf-8") == "{"


def test_corrections_go_elsewhere_where_the_library_cannot_be_written_to(tmp_path, monkeypatch):
    from lrcompanion.keywordcraft import names

    catalog = tmp_path / "One.lrcat"
    names.save(catalog, names.Names("Alt"))
    original = names._write

    def closed(path, content):
        if path == names.beside(catalog):
            raise PermissionError("read-only")
        original(path, content)

    monkeypatch.setattr(names, "_write", closed)
    names.save(catalog, names.Names("Neu"))
    assert names.load(catalog).library == "Neu"
    monkeypatch.undo()
    names.save(catalog, names.Names("Neuer"))
    assert names.load(catalog).library == "Neuer"


def test_what_r51_remembered_is_still_known(tmp_path):
    from lrcompanion.keywordcraft import names

    names._write(names._fallback(), {"One": {"library": "Eins", "texts": {"Alt": "Neu"}}})
    assert names.load(tmp_path / "One.lrcat") == names.Names("Eins", {"Alt": "Neu"})


def test_names_on_the_command_line(library, capsys):
    from lrcompanion.keywordcraft import names

    catalog = str(library.catalog_path)
    names.save(catalog, names.Names("Kamera", {"Bilderschule": "Schule"}))
    assert main(["plan", catalog, "--all", "--rename", "Hafen=Port", "--lang", "en"]) == 0
    said = capsys.readouterr().out
    assert all(word in said for word in ("Kamera", "Schule", "Port"))
    assert main(["plan", catalog, "--all", "--ignore-names", "--lang", "en"]) == 0
    assert "Kamera" not in capsys.readouterr().out
    assert main(["names", catalog, "--all", "--lang", "en"]) == 0
    assert "texts to look at" in capsys.readouterr().out
    assert main(["plan", catalog, "--all", "--rename", "nonsense", "--lang", "en"]) == 1


# -- renaming folders (O-52) --------------------------------------------------


def folder_id(builder, path: str) -> int:
    return next(f.id for f in folders_of(builder.catalog_path) if f.path == path)


def paths(builder) -> list:
    return sorted(f.path for f in folders_of(builder.catalog_path) if f.path)


def on_disk(builder) -> list:
    root = builder.images_dir
    return sorted(str(p.relative_to(root)) + "/" for p in root.rglob("*") if p.is_dir())


def rename(builder, tmp_path, **wanted_by_path):
    wanted = {folder_id(builder, p): n for p, n in wanted_by_path["wanted"].items()}
    plan = plan_renames(builder.catalog_path, wanted)
    return apply_renames(plan, tmp_path / "runs")


def test_disk_and_catalog_get_the_new_name_and_nothing_else_changes(library, tmp_path):
    """What Lightroom itself does: one column, on the folder and those below."""
    before = everything(library.catalog_path)
    number = folder_id(library, "2026-11/")
    result = rename(library, tmp_path, wanted={"2026-11/": "2026 November"})
    after = everything(library.catalog_path)
    assert {name for name in before if before[name] != after[name]} == {"AgLibraryFolder"}
    assert folder_id(library, "2026 November/") == number
    assert paths(library) == on_disk(library)
    assert "2026 November/2026-11-20 Bilderschule/" in paths(library)
    assert (library.images_dir / "2026 November/2026-11-20 Bilderschule/A1.CR2").is_file()
    assert result.photographs == 4  # three files, one of them with a virtual copy


def test_a_folder_and_the_one_it_lies_in_at_once_and_back(library, tmp_path):
    before = everything(library.catalog_path), on_disk(library)
    wanted = {"2026-11/": "Herbst", "2026-11/2026-11-20 Bilderschule/": "2026-11-20 Schule"}
    result = rename(library, tmp_path, wanted=wanted)
    assert "Herbst/2026-11-20 Schule/" in paths(library) == on_disk(library)
    (run,) = runs(tmp_path / "runs", library.catalog_path)
    assert (run.folders, run.finished, run.undone, run.interrupted) == (2, True, False, False)
    take_back(result.journal)
    assert (everything(library.catalog_path), on_disk(library)) == before
    assert runs(tmp_path / "runs")[0].undone
    with pytest.raises(KeywordCraftError, match="already"):
        take_back(result.journal)


def test_only_capitals_can_be_changed(library, tmp_path):
    rename(library, tmp_path, wanted={"Portfolio/": "PORTFOLIO"})
    assert "PORTFOLIO/" in paths(library) == on_disk(library)


@pytest.mark.skipif(sys.platform != "darwin", reason="needs a disk that takes both spellings")
def test_the_catalog_gets_the_spelling_the_disk_gives_back(library, tmp_path, monkeypatch):
    """An exFAT drive on a Mac hands back an umlaut as two characters."""
    original = renaming._name_on_disk

    def exfat(parent, name):
        found = original(parent, name)
        return unicodedata.normalize("NFD", found) if found else found

    monkeypatch.setattr(renaming, "_name_on_disk", exfat)
    rename(library, tmp_path, wanted={"Portfolio/": "München"})
    assert unicodedata.normalize("NFD", "München") + "/" in paths(library)


@pytest.mark.parametrize(
    "folder, name, said",
    [
        ("Portfolio/", "", "cannot be"),
        ("Portfolio/", "a/b", "cannot be"),
        ("Portfolio/", "a:b", "cannot be"),
        ("Portfolio/", ".versteckt", "cannot be"),
        ("Portfolio/", "ü" * 200, "cannot be"),
        ("Portfolio/", "Portfolio", "already"),
        ("Portfolio/", "2026-11", "not merged"),
        ("Portfolio/", "Nur auf der Platte", "not merged"),
        ("", "Anders", "begins"),
    ],
)
def test_what_is_refused_before_anything_happens(library, folder, name, said):
    (library.images_dir / "Nur auf der Platte").mkdir()
    before = everything(library.catalog_path), on_disk(library)
    with pytest.raises(KeywordCraftError, match=said):
        plan_renames(library.catalog_path, {folder_id(library, folder): name})
    assert (everything(library.catalog_path), on_disk(library)) == before


def test_a_drive_that_is_not_there_is_refused(library):
    (library.images_dir / "Portfolio").rename(library.root / "elsewhere")
    with pytest.raises(KeywordCraftError, match="drive"):
        plan_renames(library.catalog_path, {folder_id(library, "Portfolio/"): "Neu"})


def test_a_folder_holding_the_library_or_another_root_is_refused(library):
    library._conn.execute(
        "insert into AgLibraryRootFolder (id_local, id_global, absolutePath, name)"
        " values (999999, 'x', ?, 'Hafen')",
        (str(library.images_dir) + "/2026-11/2026-11-21 Hafen - Nacht/",),
    )
    library._conn.commit()
    with pytest.raises(KeywordCraftError, match="another root"):
        plan_renames(library.catalog_path, {folder_id(library, "2026-11/"): "Neu"})
    library._conn.execute(
        "update AgLibraryRootFolder set absolutePath = ? where id_local <> 999999",
        (str(library.root.parent) + "/",),
    )
    library._conn.execute(
        "update AgLibraryFolder set pathFromRoot = ? where pathFromRoot = 'Portfolio/'",
        (library.root.name + "/",),
    )
    library._conn.commit()
    with pytest.raises(KeywordCraftError, match="library file itself"):
        number = folder_id(library, library.root.name + "/")
        plan_renames(library.catalog_path, {number: "Neu"})


def test_an_open_library_is_refused_for_renaming_too(library, tmp_path):
    plan = plan_renames(library.catalog_path, {folder_id(library, "Portfolio/"): "Neu"})
    library.catalog_path.with_name(library.catalog_path.name + ".lock").write_text("")
    with pytest.raises(KeywordCraftError):
        apply_renames(plan, tmp_path / "runs")
    assert "Portfolio/" in on_disk(library)


@pytest.mark.parametrize("fails", ["between", "afterwards"])
def test_an_error_puts_disk_and_catalog_back(library, tmp_path, monkeypatch, fails):
    before = everything(library.catalog_path), on_disk(library)
    if fails == "afterwards":
        monkeypatch.setattr(renaming, "_problem_after", lambda *_: "folder paths")
    else:
        # The second directory of two does not want to.
        original = os.rename

        def rename_or_not(old, new):
            if str(new).rstrip("/").endswith("Herbst"):
                raise PermissionError("in use")
            original(old, new)

        monkeypatch.setattr(renaming.os, "rename", rename_or_not)
    wanted = {"2026-11/": "Herbst", "2026-11/2026-11-20 Bilderschule/": "2026-11-20 Schule"}
    with pytest.raises((CheckFailed, PermissionError)):
        rename(library, tmp_path, wanted=wanted)
    assert (everything(library.catalog_path), on_disk(library)) == before
    assert not runs(tmp_path / "runs")[0].finished


def cut_after(journal, event: str) -> None:
    """Leave the journal as a power failure right after *event* would."""
    lines = Path(journal).read_text("utf-8").splitlines(keepends=True)
    last = max(n for n, line in enumerate(lines) if json.loads(line)["event"] == event)
    Path(journal).write_text("".join(lines[: last + 1]), encoding="utf-8")


def test_a_run_cut_short_is_recognised_and_put_right(library, tmp_path):
    """Directories renamed, catalog not: the one state nobody may be left in."""
    before = everything(library.catalog_path), on_disk(library)
    wanted = {"2026-11/": "Herbst", "2026-11/2026-11-20 Bilderschule/": "2026-11-20 Schule"}
    result = rename(library, tmp_path, wanted=wanted)
    shutil.copy2(result.backup, library.catalog_path)
    cut_after(result.journal, "folder-done")
    (run,) = runs(tmp_path / "runs")
    assert run.interrupted and run.finished
    take_back(result.journal)
    assert (everything(library.catalog_path), on_disk(library)) == before


def test_an_undo_cut_short_can_be_repeated(library, tmp_path):
    before = everything(library.catalog_path), on_disk(library)
    result = rename(library, tmp_path, wanted={"2026-11/": "Herbst"})
    again = take_back(result.journal)
    shutil.copy2(again.backup, library.catalog_path)
    cut_after(result.journal, "undo-folder-done")
    take_back(result.journal)
    assert (everything(library.catalog_path), on_disk(library)) == before


def test_undo_takes_later_folders_along_and_respects_a_later_name(library, tmp_path):
    result = rename(library, tmp_path, wanted={"2026-11/": "Herbst", "Portfolio/": "Mappe"})
    (library.images_dir / "Herbst/Später").mkdir()
    library._conn.execute(
        "insert into AgLibraryFolder (id_local, id_global, pathFromRoot, rootFolder)"
        " select 888888, 'later', 'Herbst/Später/', rootFolder from AgLibraryFolder limit 1"
    )
    library._conn.commit()
    other = plan_renames(library.catalog_path, {folder_id(library, "Mappe/"): "Auswahl"})
    second = apply_renames(other, tmp_path / "more")
    with pytest.raises(KeywordCraftError, match="renamed again"):
        take_back(result.journal)
    assert "Herbst/" in on_disk(library)
    take_back(second.journal)
    take_back(result.journal)
    assert "2026-11/Später/" in paths(library) == on_disk(library)


def test_libraries_looking_into_the_same_folder_are_named(library, tmp_path):
    shutil.copy2(library.catalog_path, tmp_path / "Other.lrcat")
    plan = plan_renames(library.catalog_path, {folder_id(library, "Portfolio/"): "Neu"})
    known = [("Self", str(library.catalog_path)), ("Other", str(tmp_path / "Other.lrcat"))]
    known.append(("Gone", str(tmp_path / "Gone.lrcat")))
    assert renaming.used_elsewhere(plan, known) == (("Other",), ("Gone",))


def test_folder_names_proposed_are_spelling_only(builder):
    builder.add_photo("A.CR2", folder="2026-11-20 Weihnachtsmarkt/")
    builder.add_photo("B.CR2", folder="2026-11-21 Weihnachtsmarkt/")
    builder.add_photo("C.CR2", folder="2026-12-05 Weinachtsmarkt/")
    builder.add_photo("D.CR2", folder="2026-12-06 Hafn/")
    builder.add_photo("E.CR2", folder="2026-12-07 Hafn mit Weihnachtsmarkt/")
    found = renaming.proposals(
        folders_of(builder.catalog_path), OPTIONS, {}, {"Hafn": "Hafen", "Weihnachtsmarkt": "A, B"}
    )
    assert sorted(found.values()) == [
        "2026-12-05 Weihnachtsmarkt",
        "2026-12-06 Hafen",
        "2026-12-07 Hafen mit Weihnachtsmarkt",
    ]


def test_renaming_on_the_command_line(library, capsys, monkeypatch):
    catalog = str(library.catalog_path)
    ask = ["rename", catalog, "--folder", "Portfolio", "--to", "Mappe", "--lang", "en"]
    monkeypatch.setattr("builtins.input", lambda _question: "n")
    assert main(ask) == 0
    assert "Nothing was done" in capsys.readouterr().out
    assert main([*ask, "--yes"]) == 0
    assert "Mappe/" in on_disk(library)
    capsys.readouterr()
    assert main(["runs", "--lang", "en"]) == 0
    assert "1 folder(s) renamed" in capsys.readouterr().out
    assert main(["undo", runs(default_runs_dir())[0].journal, "--lang", "en"]) == 0
    assert "Portfolio/" in on_disk(library)
    # What only leads to a folder is not one to be renamed.
    assert main(["rename", catalog, "--folder", "2026", "--to", "X", "--yes"]) == 1
    assert main([*ask, "--folder", "2026-11", "--yes"]) == 1


# -- the history ---------------------------------------------------------------


def test_several_runs_are_taken_back_newest_first(library, tmp_path):
    """A folder renamed twice can only go back in that order, however asked."""
    before = keywords_by_photo(library), paths(library), on_disk(library)
    first = rename(library, tmp_path, wanted={"Portfolio/": "Mappe"})
    second = rename(library, tmp_path, wanted={"Mappe/": "Auswahl"})
    third = apply_plan(plan_for(library, "2026-11"), tmp_path / "runs")
    shares = []
    taken = take_back_all(
        [first.journal, third.journal, second.journal],
        progress=lambda _step, share: shares.append(share),
    )
    assert (len(taken.results), taken.asked, taken.error) == (3, 3, None)
    assert shares == sorted(shares) and shares[-1] <= 1
    assert (keywords_by_photo(library), paths(library), on_disk(library)) == before


def test_taking_back_stops_where_it_cannot_go_on(library, tmp_path):
    first = rename(library, tmp_path, wanted={"Portfolio/": "Mappe"})
    rename(library, tmp_path, wanted={"Mappe/": "Auswahl"})
    third = rename(library, tmp_path, wanted={"2026-11/": "Herbst"})
    taken = take_back_all([first.journal, third.journal])
    assert len(taken.results) == 1 and "renamed again" in str(taken.error)
    assert {"Auswahl/", "2026-11/"} <= set(on_disk(library))


def test_the_log_says_what_a_run_did(library, tmp_path):
    result = apply_plan(plan_for(library, "2026-11/2026-11-20 Bilderschule"), tmp_path / "runs")
    told = writing.details(result.journal)
    assert ("Bilderschule", 3, True) in told.keywords
    assert ("November", 2, False) in told.keywords
    assert told.folders[0].endswith("2026-11-20 Bilderschule/") and not told.renamed
    renamed = rename(library, tmp_path, wanted={"Portfolio/": "Mappe"})
    assert writing.details(renamed.journal).renamed == (("Portfolio/", "Mappe/"),)


def test_the_history_on_the_command_line(library, capsys):
    catalog = str(library.catalog_path)
    for old, new in (("Portfolio", "Mappe"), ("Mappe", "Auswahl")):
        assert main(["rename", catalog, "--folder", old, "--to", new, "--yes"]) == 0
    capsys.readouterr()
    assert main(["runs", "--details", "--lang", "en"]) == 0
    assert "Mappe/ -> Auswahl/" in capsys.readouterr().out
    newest, oldest = (run.journal for run in runs(default_runs_dir()))
    assert main(["undo", oldest, "--lang", "en"]) == 1
    assert main(["undo", oldest, newest, "--lang", "en"]) == 0
    assert "Portfolio/" in on_disk(library)


# -- the keywords that are there (O-53) ----------------------------------------


def judged(*keywords) -> dict:
    """Name to verdict, for ``(name, photographs)`` or ``(name, photographs, above)``."""
    listed = [Keyword(n, k[0], tuple(k[2:]), k[1], 0) for n, k in enumerate(keywords, start=1)]
    return {v.keyword.path: v for v in review(listed)}


def whys(verdict) -> list:
    return [reason.why for reason in verdict.reasons]


def test_a_rare_spelling_beside_a_frequent_one_is_red():
    found = judged(("Stockholm", 90), ("Stokholm", 4), ("Altstadt Stokholm", 2))
    assert (found["Stokholm"].level, found["Stokholm"].proposal) == ("red", "Stockholm")
    assert found["Altstadt Stokholm"].proposal == "Altstadt Stockholm"
    assert found["Stockholm"].level == "green"


def test_where_neither_spelling_is_clearly_used_more_nobody_is_called_wrong():
    found = judged(("Stockholm", 9), ("Stokholm", 8))
    assert (found["Stokholm"].level, found["Stokholm"].proposal) == ("yellow", "")


@pytest.mark.parametrize(
    "keyword, level, why",
    [
        (("Hafen", 5, "Orte"), "yellow", "elsewhere"),  # the same word in two places
        (("hafen ", 5), "red", "twice"),  # and twice in one
        (("Portraits", 5), "yellow", "form"),
        (("Alma und Hafen", 5), "yellow", "parts"),
        (("Der lange Abend bei uns daheim", 5), "yellow", "long"),
        (("Leuchtturm", 0), "yellow", "unused"),
        (("Leuchtturm", 1), "yellow", "once"),
    ],
)
def test_what_stands_out_and_why(keyword, level, why):
    found = judged(("Hafen", 50), ("Portrait", 50), ("Alma", 50), keyword)
    verdict = next(v for v in found.values() if v.keyword.id == 4)
    assert verdict.level == level and why in whys(verdict)


def test_names_dates_and_branches_are_left_in_peace():
    listed = [("Landau", 5), ("Lindau", 90), ("2026-11-20", 5), ("2026-11-21", 90), ("Jena", 3)]
    assert {v.level for v in judged(*listed).values()} == {"green"}
    branch = Keyword(1, "Orte", (), 0, 7)  # holds others, so it is not "unused"
    assert review([branch])[0].level == "green"


def test_a_large_list_does_not_take_forever():
    letters = "abcdefghijklmnopqrstuvwxyz"
    listed = [
        (letters[n % 26] + letters[n * 7 % 26] + letters[n // 26 % 26] + f"wort{n}", n)
        for n in range(4000)
    ]
    begun = time.monotonic()
    judged(*listed)
    assert time.monotonic() - begun < 15


@pytest.fixture
def words_there(library):
    """A library with a slip among its keywords, a branch, and a double name."""
    top = library.root_keyword
    images = [row[0] for row in library.query("select id_local from Adobe_images order by 1")]
    right, slip = (library.add_keyword(n, parent=top) for n in ("Stockholm", "Stokholm"))
    place = library.add_keyword("Orte", parent=top)
    library.add_keyword("Stockholm", parent=place)
    for image in images[:4]:
        library._conn.execute(
            "insert into AgLibraryKeywordImage (id_local, image, tag) values (?, ?, ?)",
            (library._new_id(), image, right),
        )
    library._conn.execute(
        "insert into AgLibraryKeywordImage (id_local, image, tag) values (?, ?, ?)",
        (library._new_id(), images[4], slip),
    )
    library._conn.commit()
    return library


def test_the_list_is_read_with_its_branches_and_counts(words_there):
    before = everything(words_there.catalog_path)
    found = {k.path: k for k in read_keywords(words_there.catalog_path)}
    assert found["Stockholm"].photos == 4 and found["Orte > Stockholm"].photos == 0
    assert found["Orte"].children == 1
    assert all(k.name for k in found.values())
    assert everything(words_there.catalog_path) == before


def test_the_list_on_the_command_line_and_as_a_file(words_there, tmp_path, capsys):
    target = tmp_path / "liste.csv"
    catalog = str(words_there.catalog_path)
    assert main(["keywords", catalog, "--csv", str(target), "--lang", "de"]) == 0
    said = capsys.readouterr().out
    assert "Stokholm" in said and "1 rot" in said and "Eigenes" in said  # on one photo only
    assert main(["keywords", catalog, "--all", "--lang", "en"]) == 0
    assert "nothing found" in capsys.readouterr().out
    text = target.read_text("utf-8-sig")
    assert "Stokholm;;1;Fehler?;" in text and text.splitlines()[0].startswith("Stichwort;Unter;")


# -- putting them right (O-53, second step) -----------------------------------


def tag_of(builder, path: str) -> int:
    return next(k.id for k in read_keywords(builder.catalog_path) if k.path == path)


def counted(builder) -> dict:
    return {k.path: k.photos for k in read_keywords(builder.catalog_path)}


def correct(builder, tmp_path, **wanted):
    """Keyword to new name; a double underscore stands for a space."""
    by_id = {tag_of(builder, old.replace("__", " ")): new for old, new in wanted.items()}
    plan = plan_corrections(builder.catalog_path, by_id)
    return apply_corrections(plan, tmp_path / "runs")


def without_clocks(path) -> dict:
    """Everything but the two columns that say when a photograph was touched."""
    found = everything(path)
    with sqlite3.connect(str(path)) as db:
        found["Adobe_images"] = db.execute(
            "select id_local, rootFile, masterImage from Adobe_images order by 1"
        ).fetchall()
        found["AgLibraryKeyword"] = db.execute(
            "select id_local, id_global, name, lc_name, genealogy, parent from AgLibraryKeyword"
            " order by 1"
        ).fetchall()
        found["AgLibraryKeywordCooccurrence"] = sorted(
            db.execute("select tag1, tag2, value from AgLibraryKeywordCooccurrence")
        )
        found["Adobe_variablesTable"] = []  # the id counter only ever goes up
    return found


def settled(builder) -> None:
    """Have the derived tables agree from the start, as Lightroom's do."""
    with open_catalog(builder.catalog_path, writable=True) as conn:
        _recount(conn, {k.id for k in read_keywords(builder.catalog_path)})
        conn.connection.commit()


def test_renaming_changes_two_columns_of_one_row(words_there, tmp_path):
    settled(words_there)
    before = everything(words_there.catalog_path)
    row = "select * from AgLibraryKeyword where name = '{n}'"
    (old,) = words_there.query(row.format(n="Stokholm"))
    result = correct(words_there, tmp_path, Stokholm="Göteborg")
    (new,) = words_there.query(row.format(n="Göteborg"))
    assert sum(a != b for a, b in zip(old, new)) == 2
    after = everything(words_there.catalog_path)
    assert {t for t in before if before[t] != after[t]} == {"AgLibraryKeyword"}
    assert words_there.query("select lc_name from AgLibraryKeyword where name = 'Göteborg'") == [
        ("göteborg",)
    ]
    take_back(result.journal)
    assert everything(words_there.catalog_path) == before


def test_merging_moves_the_photographs_and_back(words_there, tmp_path):
    settled(words_there)
    shared = words_there.query(
        "select image from AgLibraryKeywordImage where tag = ? limit 1",
        (tag_of(words_there, "Stockholm"),),
    )[0][0]
    words_there._conn.execute(  # one photograph carries both already
        "insert into AgLibraryKeywordImage (id_local, image, tag) values (?, ?, ?)",
        (words_there._new_id(), shared, tag_of(words_there, "Stokholm")),
    )
    words_there._conn.commit()
    settled(words_there)
    before = without_clocks(words_there.catalog_path)
    assert counted(words_there)["Stokholm"] == 2
    result = correct(words_there, tmp_path, Stokholm="Stockholm")
    found = counted(words_there)
    assert "Stokholm" not in found and found["Stockholm"] == 5
    assert found["Orte > Stockholm"] == 0  # the one beside it is meant, not any
    assert derived_tables_agree(words_there)
    double = "select 1 from AgLibraryKeywordImage group by image, tag having count(*) > 1"
    assert not words_there.query(double)
    take_back(result.journal)
    assert without_clocks(words_there.catalog_path) == before


def test_one_keyword_becomes_several_and_back(words_there, tmp_path):
    settled(words_there)
    before = without_clocks(words_there.catalog_path)
    result = correct(words_there, tmp_path, Stokholm="Stockholm, Schären")
    found = counted(words_there)
    assert (found["Stockholm"], found["Schären"]) == (5, 1) and "Stokholm" not in found
    assert derived_tables_agree(words_there)
    take_back(result.journal)
    assert without_clocks(words_there.catalog_path) == before


def test_two_that_become_the_same_new_word_end_as_one(words_there, tmp_path):
    settled(words_there)
    before = without_clocks(words_there.catalog_path)
    result = correct(words_there, tmp_path, Stokholm="Göteborg", Stockholm="Göteborg")
    found = counted(words_there)
    assert found["Göteborg"] == 5 and not {"Stokholm", "Stockholm"} & set(found)
    take_back(result.journal)
    assert without_clocks(words_there.catalog_path) == before


def test_a_keyword_elsewhere_in_the_list_is_named_by_its_path(words_there, tmp_path):
    correct(words_there, tmp_path, Stokholm="Orte > Stockholm")
    assert counted(words_there)["Orte > Stockholm"] == 1


def test_only_the_capitals_can_be_changed(words_there, tmp_path):
    correct(words_there, tmp_path, Stokholm="STOKHOLM")
    assert counted(words_there)["STOKHOLM"] == 1


@pytest.mark.parametrize(
    "wanted, said",
    [
        ({"Stokholm": ""}, "needs a new name"),
        ({"Stokholm": "Stokholm"}, "already"),
        ({"Stokholm": "Nir > gends"}, "neither"),
        ({"Stokholm": "a|b"}, "neither"),
        ({"Stokholm": "Stokholm, Hafen"}, "itself"),
        ({"Stokholm": "Stockholm", "Stockholm": "Göteborg"}, "two runs"),
        ({"Orte": "Stockholm"}, "below it"),
    ],
)
def test_what_cannot_be_corrected_is_said_beforehand(words_there, wanted, said):
    by_id = {tag_of(words_there, old): new for old, new in wanted.items()}
    with pytest.raises(KeywordCraftError, match=said):
        plan_corrections(words_there.catalog_path, by_id)


def test_synonyms_and_people_are_left_to_lightroom(words_there):
    tag = tag_of(words_there, "Stokholm")
    words_there._conn.execute(
        "insert into AgLibraryKeywordSynonym (id_local, keyword, name) values (1, ?, 'x')", (tag,)
    )
    words_there._conn.commit()
    with pytest.raises(KeywordCraftError, match="synonyms"):
        plan_corrections(words_there.catalog_path, {tag: "Stockholm"})
    plan_corrections(words_there.catalog_path, {tag: "Göteborg"})  # keeps its row, and them
    words_there._conn.execute("create table AgLibraryKeywordFace (id_local, tag)")
    words_there._conn.execute("insert into AgLibraryKeywordFace values (1, ?)", (tag,))
    words_there._conn.commit()
    with pytest.raises(KeywordCraftError, match="person"):
        plan_corrections(words_there.catalog_path, {tag: "Göteborg"})


def test_a_smart_collection_with_the_old_word_is_named(words_there):
    words_there._conn.executescript(
        "create table AgLibraryCollection (id_local integer primary key, name);"
        "create table AgLibraryCollectionContent"
        " (id_local integer primary key, collection, content, owningModule);"
    )
    for number, (name, word) in enumerate((("Reise", "Stokholm"), ("Meer", "Stokholmer"))):
        rules = 's = {{ criteria = "keywords", value = "{w}" }}'.format(w=word)
        words_there._conn.execute("insert into AgLibraryCollection values (?, ?)", (number, name))
        words_there._conn.execute(
            "insert into AgLibraryCollectionContent values (?, ?, ?, 'x')", (number, number, rules)
        )
    words_there._conn.commit()
    tag = tag_of(words_there, "Stokholm")
    assert plan_corrections(words_there.catalog_path, {tag: "Stockholm"}).smart == ("Reise",)


def test_an_error_half_way_leaves_the_library_as_it_was(words_there, tmp_path, monkeypatch):
    from lrcompanion.keywordcraft import correct as module

    before = everything(words_there.catalog_path)

    def breaks(*_ignored):
        raise OSError("disk full")

    with monkeypatch.context() as patch:
        patch.setattr(module, "_delete_keywords", breaks)
        with pytest.raises(OSError):
            correct(words_there, tmp_path, Stokholm="Stockholm")
    assert everything(words_there.catalog_path) == before
    monkeypatch.setattr(module, "_problem_after", lambda *_ignored: "made up")
    with pytest.raises(CheckFailed):
        correct(words_there, tmp_path, Stokholm="Stockholm")
    assert everything(words_there.catalog_path) == before
    assert not [run for run in runs(tmp_path / "runs") if run.finished]


def test_the_check_notices_a_keyword_that_did_not_go(words_there, tmp_path, monkeypatch):
    from lrcompanion.keywordcraft import correct as module

    monkeypatch.setattr(module, "_delete_keywords", lambda *_ignored: None)
    with pytest.raises(CheckFailed):
        correct(words_there, tmp_path, Stokholm="Stockholm")


def test_a_library_changed_since_the_question_is_not_corrected(words_there, tmp_path):
    plan = plan_corrections(words_there.catalog_path, {tag_of(words_there, "Stokholm"): "X"})
    words_there.add_keyword("X", parent=words_there.root_keyword)
    with pytest.raises(KeywordCraftError, match="changed in the meantime"):
        apply_corrections(plan, tmp_path / "runs")


def test_taking_back_keeps_what_lightroom_did_since(words_there, tmp_path):
    result = correct(words_there, tmp_path, Stokholm="Stockholm")
    newest = words_there.query("select max(id_local) from AgLibraryKeywordImage")[0][0]
    words_there._conn.execute("delete from AgLibraryKeywordImage where id_local = ?", (newest,))
    words_there._conn.commit()
    take_back(result.journal)
    found = counted(words_there)
    assert (found["Stokholm"], found["Stockholm"]) == (0, 4)
    with pytest.raises(KeywordCraftError, match="already"):
        take_back(result.journal)


def test_taking_back_refuses_where_the_old_word_exists_again(words_there, tmp_path):
    result = correct(words_there, tmp_path, Stokholm="Stockholm")
    words_there.add_keyword("Stokholm", parent=words_there.root_keyword)
    before = everything(words_there.catalog_path)
    with pytest.raises(KeywordCraftError, match="changed again"):
        take_back(result.journal)
    assert everything(words_there.catalog_path) == before


def test_an_open_library_is_refused_for_correcting_too(words_there, tmp_path):
    plan = plan_corrections(words_there.catalog_path, {tag_of(words_there, "Stokholm"): "X"})
    lock = words_there.catalog_path.with_name(words_there.catalog_path.name + ".lock")
    lock.write_text("", encoding="utf-8")
    with pytest.raises(KeywordCraftError):
        apply_corrections(plan, tmp_path / "runs")


def test_the_old_word_does_not_come_back_out_of_a_folder(tmp_path):
    from lrcompanion.keywordcraft.names import Names, follow, unfollow

    kept = Names("", {"Hafn": "Hafen"})
    pairs = [("Stokholm", "Stockholm"), ("Hafn", "Anderes")]
    after = follow(kept, tmp_path / "stokholm.lrcat", pairs, ["Stokholm", "Hafn", "Nacht"])
    assert after.texts == {"Hafn": "Hafen", "Stokholm": "Stockholm"}  # decided stays decided
    assert after.library == "Stockholm"
    assert unfollow(after, [("Stockholm", "Stokholm")]).texts == kept.texts


def test_a_decision_follows_the_keyword_it_names(tmp_path):
    """Decided before the correction, it brought the old word back."""
    from lrcompanion.keywordcraft import names

    catalog = tmp_path / "Fujifilm.lrcat"
    decided = {
        "Reise nach Stokholm": "Reise, Stokholm, Hafen",
        "Stokholm und Stockholm": "Stokholm, Stockholm",
        "Insel Stokholm": "Insel Stokholm",  # a keyword of its own
        "Hafn": "Hafen",
        "Nichts": "",
    }
    kept = names.Names("", decided)
    after = names.follow(kept, catalog, [("Stokholm", "Stockholm")], [])
    assert after.texts == {
        **decided,
        "Reise nach Stokholm": "Reise, Stockholm, Hafen",
        "Stokholm und Stockholm": "Stockholm",
    }
    names.save(catalog, after)
    assert names.load(catalog) == after

    # Corrected again, this time into two; then both taken back, newest first.
    twice = names.follow(after, catalog, [("Stockholm", "Stockholm, Schweden")], [])
    assert twice.texts["Reise nach Stokholm"] == "Reise, Stockholm, Schweden, Hafen"
    once = names.unfollow(twice, [("Stockholm, Schweden", "Stockholm")])
    assert once.texts == after.texts
    back = names.unfollow(once, [("Stockholm", "Stokholm")])
    assert back.texts == decided and not back.followed

    # What somebody decided in between stands.
    changed = after._replace(texts={**after.texts, "Reise nach Stokholm": "Reise"})
    back = names.unfollow(changed, [("Stockholm", "Stokholm")])
    assert back.texts["Reise nach Stokholm"] == "Reise"


def test_a_word_made_by_correcting_can_be_corrected_again(tmp_path):
    from lrcompanion.keywordcraft.names import Names, follow, unfollow

    catalog, texts = tmp_path / "x.lrcat", ["Urlaub Madrit"]
    first = follow(Names(), catalog, [("Urlaub Madrit", "Urlaub Madrid")], texts)
    second = follow(first, catalog, [("Urlaub Madrid", "Urlaub, Madrid")], texts)
    assert second.texts == {"Urlaub Madrit": "Urlaub, Madrid"}
    back = unfollow(second, [("Urlaub, Madrid", "Urlaub Madrid")])
    assert back == first and not unfollow(back, [("Urlaub Madrid", "Urlaub Madrit")]).texts


def test_a_decision_follows_on_the_command_line(words_there, capsys):
    from lrcompanion.keywordcraft import names

    catalog = str(words_there.catalog_path)
    names.save(catalog, names.Names("", {"Reise": "Reise, Stokholm"}))
    asked = ["correct", catalog, "--keyword", "Stokholm", "--to", "Orte > Stockholm", "--yes"]
    assert main(asked) == 0
    assert names.load(catalog).texts == {"Reise": "Reise, Stockholm"}
    assert main(["undo", runs(default_runs_dir())[0].journal]) == 0
    assert names.load(catalog).texts == {"Reise": "Reise, Stokholm"}


def test_correcting_on_the_command_line(words_there, capsys, monkeypatch):
    catalog = str(words_there.catalog_path)
    asked = ["correct", catalog, "--keyword", "stokholm", "--to", "Stockholm", "--lang", "en"]
    monkeypatch.setattr("builtins.input", lambda _question: "n")
    assert main(asked) == 0
    assert "Nothing was done" in capsys.readouterr().out and "Stokholm" in counted(words_there)
    assert main([*asked, "--yes"]) == 0
    assert "merged" in capsys.readouterr().out and "Stokholm" not in counted(words_there)
    assert main(["runs", "--details", "--lang", "en"]) == 0
    said = capsys.readouterr().out
    assert "1 keyword(s) corrected" in said and "Stokholm -> Stockholm" in said
    journal = runs(default_runs_dir())[0].journal
    assert main(["undo", journal, "--lang", "en"]) == 0
    assert "as they were" in capsys.readouterr().out and counted(words_there)["Stokholm"] == 1
    assert main([*asked[:3], "Stockholm", *asked[4:], "--yes"]) != 0  # two of that name


def test_a_cell_is_never_a_formula(tmp_path):
    write_csv(tmp_path / "x.csv", review([Keyword(1, "=1+1", (), 9, 0)]))
    assert "'=1+1" in (tmp_path / "x.csv").read_text("utf-8-sig")


# -- the window ---------------------------------------------------------------


@pytest.fixture
def application():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6.QtWidgets")
    from PySide6.QtWidgets import QApplication

    return QApplication.instance() or QApplication([])


def until(application, condition, seconds: float = 10.0) -> None:
    end = time.time() + seconds
    while time.time() < end:
        application.processEvents()
        if condition():
            return
        time.sleep(0.005)
    raise AssertionError("waited in vain")


@pytest.fixture
def window(application, library):
    from lrcompanion.keywordcraft.gui.app import KeywordCraftWindow

    window = KeywordCraftWindow(catalog=str(library.catalog_path))
    until(application, lambda: window.opened is not None and not window.threads)
    yield window
    window.close()


def row_of(window, text: str) -> int:
    for row in range(window.table.rowCount()):
        if window.table.item(row, 0).text() == text:
            return row
    raise AssertionError("no row {t}".format(t=text))


def tick(window, name: str) -> None:
    from PySide6.QtCore import Qt

    item = next(i for i in window._items() if i.text(0) == name)
    item.setCheckState(0, Qt.Checked)


def test_the_window_previews_writes_and_takes_back(application, library, window):
    from PySide6.QtCore import Qt

    assert "Ready" in window.state_label.text()
    assert not window.apply_button.isEnabled()
    before = keywords_by_photo(library)
    assert window.lamp.lit == ""

    tick(window, "2026-11")  # the parent takes its two days along
    assert len(window.ticked_folders()) == 3
    until(application, lambda: window.plan is not None)
    window.table.item(row_of(window, "Nacht"), 0).setCheckState(Qt.Unchecked)
    window.library_edit.setText("Kamera")
    assert not window.apply_button.isEnabled()  # what is shown is out of date
    until(application, lambda: window.plan is not None)
    assert window.table.item(row_of(window, "Nacht"), 0).checkState() == Qt.Unchecked
    assert keywords_by_photo(library) == before

    asked = []
    window.ask = lambda *words: asked.append(words) or True
    window.apply_button.click()
    until(application, lambda: not window.busy and window.opened.last_run is not None)
    assert (window.lamp.lit, window.progress.value()) == ("ok", 100)
    assert "Check passed" in window.verdict_label.text()
    assert "Working…" not in window.summary_label.text()
    window.toggle_language()
    assert "Prüfung bestanden" in window.verdict_label.text()
    window.toggle_language()
    there = set().union(*keywords_by_photo(library).values())
    assert "Kamera" in there and "Nacht" not in there
    assert "copy of the library file" in asked[0][1]

    until(application, lambda: window.undo_button.isEnabled())
    window.undo_button.click()
    until(application, lambda: not window.busy and keywords_by_photo(library) == before)
    assert window.lamp.lit == "ok" and "removed" in window.verdict_label.text()
    window.choose_library("")  # the lamp was earned on the other library
    assert (window.lamp.lit, window.progress.value()) == ("", 0)


def test_a_refusal_is_yellow_and_a_failed_check_red(application, library, window, monkeypatch):
    window.ask = lambda *_: True
    tick(window, "Portfolio")
    until(application, lambda: window.apply_button.isEnabled())
    lock = Path(str(library.catalog_path) + ".lock")
    lock.write_text("")  # Lightroom was opened after the preview
    window.apply_button.click()
    until(application, lambda: not window.busy and not window.threads)
    assert window.lamp.lit == "warning" and "unchanged" in window.verdict_label.text()

    lock.unlink()
    window.recheck_button.click()
    until(application, lambda: "Ready" in window.state_label.text())
    until(application, lambda: window.apply_button.isEnabled())
    monkeypatch.setattr(writing, "_problem_after", lambda *_: "row counts")
    window.apply_button.click()
    until(application, lambda: not window.busy and not window.threads)
    assert window.lamp.lit == "error" and "went wrong" in window.verdict_label.text()


def test_each_lamp_lights_in_its_own_place(application):
    from lrcompanion.gui.theme import level_ink
    from lrcompanion.keywordcraft.gui.lamp import LAMPS, TrafficLight

    light = TrafficLight()
    light.resize(light.sizeHint())
    for position, lamp in enumerate(LAMPS):
        light.show_lamp(lamp)
        image = light.grab().toImage()
        scale = image.width() / light.width()
        at = [image.pixelColor(int((15 + 24 * n) * scale), int(15 * scale)) for n in range(3)]
        lit = [n for n in range(3) if at[n].rgb() == level_ink(lamp, light).rgb()]
        assert lit == [position]


def test_the_bar_moves_with_the_copy_and_never_back(library, tmp_path, monkeypatch):
    from lrcompanion import executor

    monkeypatch.setattr(executor, "WORTH_WATCHING", 0)
    monkeypatch.setattr(executor, "COPY_CHUNK", 16 * 1024)
    said = []
    plan = plan_for(library, "2026-11")
    result = apply_plan(plan, tmp_path / "runs", progress=lambda *step: said.append(step))
    shares = [share for _step, share in said]
    assert shares == sorted(shares) and shares[0] == 0 and shares[-1] < 1
    assert len({share for step, share in said if step == "backup"}) > 4
    assert list(dict.fromkeys(step for step, _share in said)) == ["backup", "write", "check"]
    said.clear()
    undo(result.journal, progress=lambda *step: said.append(step))
    assert [step for step, _ in said][-2:] == ["write", "check"]


def test_saying_no_in_the_window_changes_nothing(application, library, window):
    tick(window, "Portfolio")
    until(application, lambda: window.apply_button.isEnabled())
    before = Path(library.catalog_path).read_bytes()
    window.ask = lambda *_: False
    window.apply_button.click()
    assert not window.busy
    assert Path(library.catalog_path).read_bytes() == before


def test_a_locked_library_is_shown_as_such_and_can_be_looked_at_again(application, library, window):
    tick(window, "Portfolio")
    until(application, lambda: window.apply_button.isEnabled())
    lock = Path(str(library.catalog_path) + ".lock")
    lock.write_text("")
    window.recheck_button.click()
    until(application, lambda: "Quit Lightroom" in window.notice.label.text())
    assert not window.apply_button.isEnabled()
    lock.unlink()
    window.recheck_button.click()
    until(application, lambda: "Ready" in window.state_label.text())


def test_opening_in_lightroom_and_coming_back(application, library, window, monkeypatch):
    """The button hands it over, and the window notices both ways by itself."""
    from PySide6.QtCore import QEvent

    from lrcompanion.gui import menus

    tick(window, "Portfolio")
    until(application, lambda: window.apply_button.isEnabled())
    ticked = window.ticked_folders()
    lock = Path(str(library.catalog_path) + ".lock")
    handed = []
    monkeypatch.setattr(
        menus, "open_with_system", lambda path: handed.append(path) or lock.write_text("")
    )
    window.lightroom_button.click()
    assert handed == [Path(library.catalog_path)]

    monkeypatch.setattr(window, "isActiveWindow", lambda: True)
    application.sendEvent(window, QEvent(QEvent.ActivationChange))
    until(application, lambda: "Quit Lightroom" in window.notice.label.text())
    assert not window.apply_button.isEnabled()

    lock.unlink()
    application.sendEvent(window, QEvent(QEvent.ActivationChange))
    until(application, lambda: window.apply_button.isEnabled())
    assert window.ticked_folders() == ticked

    reads = []
    monkeypatch.setattr(window, "_open_library", lambda: reads.append(1))
    application.sendEvent(window, QEvent(QEvent.ActivationChange))
    assert not reads  # nothing has changed, so nothing is read again


def test_no_library_no_button_and_a_missing_one_is_said(application, library, window, monkeypatch):
    from lrcompanion.gui import menus

    said = []
    monkeypatch.setattr(menus.QMessageBox, "information", lambda *words: said.append(words[-1]))
    monkeypatch.setattr(menus, "open_with_system", lambda path: said.append("opened"))
    Path(library.catalog_path).rename(str(library.catalog_path) + ".away")
    window.lightroom_button.click()
    assert len(said) == 1 and "Not there any more" in said[0]
    window.choose_library("")
    assert not window.lightroom_button.isEnabled()


def test_the_list_of_names_is_worked_through_and_remembered(application, library, window):
    """From the button to the catalog, and still there in the next window."""
    from PySide6.QtCore import Qt

    from lrcompanion.keywordcraft.gui.app import KeywordCraftWindow
    from lrcompanion.keywordcraft.gui.names import BECOMES, TEXT

    tick(window, "2026-11")
    until(application, lambda: window.plan is not None)
    seen = []

    def work_through(dialog):
        table = dialog.table
        rows = {table.item(r, TEXT).text(): r for r in range(table.rowCount())}
        seen.extend(rows)
        assert not dialog.answers()  # nothing is decided beforehand
        table.item(rows["Bilderschule"], BECOMES).setText("Schule, Bilder")
        table.item(rows["Hafen"], TEXT).setCheckState(Qt.Checked)  # left empty
        return True

    window.show_names = work_through
    window.names_button.click()
    assert window.plan is None  # what was shown is out of date
    until(application, lambda: window.plan is not None)
    window.ask = lambda *_: True
    window.apply_button.click()
    until(application, lambda: not window.busy and window.opened.last_run is not None)
    there = set().union(*keywords_by_photo(library).values())
    assert {"Schule", "Bilder", "Nacht"} <= there
    assert not {"Bilderschule", "Hafen"} & there

    window.library_edit.setText("Kamera")
    until(application, lambda: window.plan is not None)
    again = KeywordCraftWindow(catalog=str(library.catalog_path))
    until(application, lambda: again.opened is not None and not again.threads)
    assert dict(again.names.texts) == {"Bilderschule": "Schule, Bilder", "Hafen": ""}
    assert again.library_edit.text() == "Kamera"
    again.close()


def test_a_folder_is_renamed_from_the_window_and_gets_its_name_back(application, library, window):
    from lrcompanion.keywordcraft.gui.names import BECOMES, TEXT

    asked = []
    window.ask = lambda *words: asked.append(words) or True
    item = next(i for i in window._items() if i.text(0) == "Portfolio")
    window.tree.setCurrentItem(item)

    def choose_a_name(dialog):
        assert dialog.table.item(0, TEXT).text() == "Portfolio/"  # the selected one first
        assert not dialog.answers()
        dialog.table.item(0, BECOMES).setText("Mappe")
        return True

    window.show_names = choose_a_name
    window.rename_button.click()
    until(application, lambda: window.verdict[1] == "outcome_renamed" and not window.threads)
    assert "Mappe/" in on_disk(library) == paths(library)
    assert "Portfolio → Mappe" in asked[0][1]
    assert window.verdict[0] == "ok"
    window.undo_button.click()
    until(application, lambda: window.verdict[1] == "outcome_renamed_back" and not window.threads)
    assert "Portfolio/" in on_disk(library) == paths(library)


def test_the_history_takes_back_what_is_ticked(application, library, window):
    from PySide6.QtCore import Qt

    from lrcompanion.keywordcraft.gui.history import WHEN

    assert not window.history_button.isEnabled()  # nothing has happened yet
    for old, new in (("Portfolio/", "Mappe"), ("Mappe/", "Auswahl"), ("2026-11/", "Herbst")):
        plan = plan_renames(library.catalog_path, {folder_id(library, old): new})
        apply_renames(plan, default_runs_dir())
    window.recheck_button.click()
    until(application, lambda: window.history_button.isEnabled() and not window.threads)
    window.ask = lambda *_: True

    def tick_rows(*rows):
        def answer(dialog):
            assert not dialog.undo_button.isEnabled()
            assert "Herbst/" in dialog.details_view.toPlainText() or len(rows) == 1
            for row in rows:
                dialog.table.item(row, WHEN).setCheckState(Qt.Checked)
            assert dialog.undo_button.isEnabled()
            return True

        return answer

    window.show_names = tick_rows(0, 2)  # the first renaming, but not the one after it
    window.history_button.click()
    until(application, lambda: window.verdict[1] == "outcome_history_part" and not window.threads)
    assert window.verdict[0] == "warning"
    assert {"Auswahl/", "2026-11/"} <= set(on_disk(library))

    window.show_names = tick_rows(1, 2)
    window.history_button.click()
    until(application, lambda: window.verdict[1] == "outcome_history" and not window.threads)
    assert window.verdict[0] == "ok"
    assert "Portfolio/" in on_disk(library) == paths(library)

    def all_taken_back(dialog):
        boxes = [dialog.table.item(r, WHEN).flags() & Qt.ItemIsUserCheckable for r in range(3)]
        assert not any(boxes)
        return False

    window.show_names = all_taken_back
    window.history_button.click()


def test_the_page_of_keywords(application, words_there, window, tmp_path):
    from lrcompanion.keywordcraft import names
    from lrcompanion.keywordcraft.gui.keywords import NAME, PHOTOS

    page, table = window.keywords_page, window.keywords_page.table

    def shown() -> list:
        return [v.keyword.path for v in page._shown()]

    def row_of(name: str) -> int:
        return next(r for r in range(table.rowCount()) if table.item(r, NAME).text() == name)

    assert shown()[0] == "Stokholm"  # red first
    assert "1 red" in window.tabs.tabText(1)
    page.level_box.setCurrentIndex(2)
    assert shown() == ["Stokholm"]
    page.level_box.setCurrentIndex(0)
    page.search_edit.setText("orte")
    assert shown() == ["Orte", "Orte > Stockholm"] or shown() == ["Orte > Stockholm", "Orte"]
    page.where = lambda _proposed: str(tmp_path / "list.csv")
    page.save_button.click()
    assert len((tmp_path / "list.csv").read_text("utf-8-sig").splitlines()) == 3
    page.search_edit.clear()
    table.sortByColumn(PHOTOS, descending())
    assert shown()[0] == "Stockholm"  # as numbers, and the verdict moved along

    assert not page.confirm_button.isEnabled()
    table.selectRow(row_of("Stokholm"))
    page.confirm_button.click()
    assert "red" not in window.tabs.tabText(1)
    assert names.load(words_there.catalog_path).confirmed == ("Stokholm",)
    window.recheck_button.click()
    until(application, lambda: not window.threads)
    assert "red" not in window.tabs.tabText(1)  # remembered
    table.selectRow(row_of("Stokholm"))
    assert page.confirm_button.text() == "Point out again"
    page.confirm_button.click()
    assert "1 red" in window.tabs.tabText(1)
    window.toggle_language()
    assert (
        "1 rot" in window.tabs.tabText(1) and table.horizontalHeaderItem(NAME).text() == "Stichwort"
    )


def test_keywords_are_corrected_from_the_window(application, words_there, window):
    from lrcompanion.keywordcraft.gui.names import BECOMES, TEXT

    page, seen = window.keywords_page, []
    page.table.selectRow(0)  # the red one

    def answer(dialog) -> bool:
        shown = [r for r in range(dialog.table.rowCount()) if not dialog.table.isRowHidden(r)]
        seen.append([dialog.table.item(r, TEXT).text() for r in shown])
        assert dialog.answers() == {}  # nothing is ticked beforehand
        assert dialog.table.item(0, BECOMES).text() == "Stockholm"
        dialog.tick_button.click()
        return True

    window.show_names = answer
    window.ask = lambda title, text, yes: seen.append(text) or False
    page.correct_button.click()
    until(application, lambda: len(seen) == 2 and not window.threads)
    assert seen[0] == ["Stokholm"] and "1 photos get “Stockholm”" in seen[1]
    assert "Stokholm" in counted(words_there)  # said no

    window.ask = lambda title, text, yes: True
    page.correct_button.click()
    until(application, lambda: "Stokholm" not in counted(words_there) and not window.threads)
    assert window.verdict[:2] == ("ok", "outcome_corrected")
    assert "red" not in window.tabs.tabText(1)
    assert all(v.keyword.name != "Stokholm" for v in page.verdicts)

    window.undo_button.click()
    until(application, lambda: "Stokholm" in counted(words_there) and not window.threads)
    assert window.verdict[:2] == ("ok", "outcome_corrected_back")
    assert "1 red" in window.tabs.tabText(1)


def descending():
    from PySide6.QtCore import Qt

    return Qt.DescendingOrder


def test_a_name_that_cannot_be_is_a_yellow_lamp(application, library, window):
    from lrcompanion.keywordcraft.gui.names import BECOMES

    window.ask = lambda *_: pytest.fail("asked although it cannot be done")
    window.show_names = lambda d: d.table.item(0, BECOMES).setText("a/b") or True
    window.rename_button.click()
    until(application, lambda: window.verdict[0] == "warning" and not window.threads)
    assert "cannot be a folder name" in window.log_view.toPlainText()


def test_cancelling_the_list_changes_nothing(application, library, window):
    tick(window, "2026-11")
    until(application, lambda: window.plan is not None)
    window.show_names = lambda dialog: dialog._tick_proposals() and False
    window.names_button.click()
    assert window.plan is not None and not window.names.texts


def test_switching_the_language_reaches_every_part(application, library, window):
    tick(window, "2026-11")
    until(application, lambda: window.plan is not None)
    window.toggle_language()
    until(application, lambda: window.plan is not None)
    assert window.apply_button.text() == "Stichwörter ergänzen…"
    assert window.table.item(row_of(window, "Bilderschule"), 4).text() == "neu"
    assert window.plan.options.month_language == "de"


def test_a_right_click_on_a_folder_offers_it(application, library, window):
    """Through the signal the tree emits, not by calling the lookup."""
    from lrcompanion.gui.menus import Reveal

    shown = []
    reveal = window.tree.findChild(Reveal)
    reveal.show_menu = lambda menu, _position: shown.append([a.text() for a in menu.actions()])
    item = window.tree.topLevelItem(0)
    window.tree.customContextMenuRequested.emit(window.tree.visualItemRect(item).center())
    assert shown and any("folder" in entry.lower() for entry in shown[0])


def test_every_string_exists_in_both_languages():
    from lrcompanion.keywordcraft.gui.i18n import TEXT

    for key, (english, german) in TEXT.items():
        assert english and german, key
        assert set(re.findall(r"{\w+}", english)) == set(re.findall(r"{\w+}", german)), key


def test_running_the_window_sets_the_application_icon(application, monkeypatch):
    from lrcompanion.keywordcraft.gui import app as keyword_app

    monkeypatch.setattr(application, "exec", lambda: application.closeAllWindows() or 0)
    keyword_app.run([])
    icon = application.windowIcon()
    assert {size.width() for size in icon.availableSizes()} >= {16, 256}


# -- its place in the suite ---------------------------------------------------


def test_no_core_module_imports_it():
    source = Path(__file__).resolve().parents[1] / "src" / "lrcompanion"
    own = {"keywordcraft", "suite"}
    for path in source.rglob("*.py"):
        if path.relative_to(source).parts[0] in own:
            continue
        assert not re.search(r"(from|import) .*keywordcraft", path.read_text("utf-8")), path


def test_the_suite_offers_the_fifth_tool():
    from lrcompanion.resources import logo_for
    from lrcompanion.suite import TOOLS

    tool = next(tool for tool in TOOLS if tool.key == "keywordcraft")
    assert (tool.name, tool.command) == ("LR-KeywordCraft", "lrkey gui")
    assert logo_for(16, tool.family).name == "keywordcraft-small.svg"
    brand = Path(__file__).resolve().parents[1] / "docs" / "images" / "brand"
    for name in ("keywordcraft.svg", "keywordcraft-small.svg"):
        assert (brand / name).read_bytes() == (logo_for(64, tool.family).parent / name).read_bytes()


# -- what a dictionary adds ----------------------------------------------------

DOUBTS = {"madrit": "Madrid", "helsinky": "Helsinki", "vardoe": "", "kessler": "Kesseler"}
WITNESS = Spelling(DOUBTS)


def dictionary(monkeypatch, found) -> None:
    """In place of the one macOS has: only the words that were asked about."""
    monkeypatch.setattr(
        "lrcompanion.keywordcraft.spelling.ask_macos",
        lambda words: {word: found[word] for word in words if word in found},
    )


@pytest.mark.parametrize(
    "word, guesses, doubts",
    [
        ("Madrit", ["Madrid"], {"madrit": "Madrid"}),
        ("Helsinky", ["Held", "Helsingin", "Helsinki"], {"helsinky": "Helsinki"}),
        ("Hafens", ["Rafens", "Hafene"], {"hafens": ""}),  # grammar, or another word
        ("Mirka", ["Mirika"], {"mirka": ""}),  # too short to propose anything
        ("Morgent", ["Mor gent", "Borgent"], {"morgent": ""}),
        ("hafenfest", ["Hafenfest"], {}),  # only the capital
        ("Anna's", ["Annas"], {}),
        ("X100VI", ["X"], {}),
    ],
)
def test_what_is_made_of_the_dictionary(monkeypatch, word, guesses, doubts):
    dictionary(monkeypatch, {word: guesses})
    assert look_up([word]).doubts == doubts


def test_a_word_called_right_is_not_doubted_again():
    assert WITNESS.guess("Madrit") == "Madrid" and WITNESS.unknown_in("Vardoe") == ["Vardoe"]
    from lrcompanion.keywordcraft.names import Names

    knowing = WITNESS.knowing(["MADRIT", "Vardoe"])
    assert not knowing.guess("Madrit") and not knowing.unknown_in("Vardoe")
    kept = Names(confirmed=("Orte > Haus Kessler",), words=("Madrit",))
    assert set(kept.right) == {"Madrit", "Orte", "Haus", "Kessler"}


@pytest.mark.skipif(sys.platform != "darwin", reason="the dictionary of macOS")
def test_macos_answers():
    found = ask_macos(["Spatziergang", "Spaziergang", "Lighthouse", "Regenbohgen"])
    if not found:
        pytest.skip("this computer has no German or English dictionary")
    assert "Spaziergang" in found["Spatziergang"] and "Regenbogen" in found["Regenbohgen"]
    assert set(found) == {"Spatziergang", "Regenbohgen"}


def test_without_an_answer_everything_goes_on(monkeypatch):
    import subprocess

    def hangs(*_args, **_kwargs):
        raise subprocess.TimeoutExpired("osascript", 1)

    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.setattr(subprocess, "run", hangs)
    assert ask_macos(["Madrit"]) == {}
    monkeypatch.setattr(sys, "platform", "linux")
    assert ask_macos(["Madrit"]) == {}


def seen_with(spelling, *keywords) -> dict:
    listed = [Keyword(n, k[0], (), k[1], 0, *k[2:]) for n, k in enumerate(keywords, start=1)]
    return {v.keyword.name: v for v in review(listed, (), spelling)}


def test_the_dictionary_makes_yellow_and_never_red():
    found = seen_with(
        WITNESS, ("Urlaub Madrit", 95), ("Vardoe", 9), ("Kessler", 4, True), ("Hafen", 7)
    )
    assert (found["Urlaub Madrit"].level, found["Urlaub Madrit"].proposal) == (
        "yellow",
        "Urlaub Madrid",
    )
    assert (found["Vardoe"].level, found["Vardoe"].unknown) == ("green", ("Vardoe",))
    assert found["Kessler"].level == "green"  # a person
    assert found["Hafen"].reasons == ()


def test_a_slip_made_often_is_no_model_for_the_right_word():
    """480 photographs said ``Helsinky``, so the right spelling was called wrong."""
    often = (("Helsinky", 480), ("Helsinki", 38))
    assert seen_with(SILENT, *often)["Helsinki"].proposal == "Helsinky"
    found = seen_with(WITNESS, *often)
    assert (found["Helsinky"].level, found["Helsinky"].proposal) == ("yellow", "Helsinki")
    right = found["Helsinki"]
    assert (right.level, right.proposal, right.reasons[0].why) == ("yellow", "", "disputed")

    texts, existing = {"Helsinki": 60}, {"Helsinky": 480}
    assert hints_for(texts, existing)[0].proposal == "Helsinky"
    hint = hints_for(texts, existing, WITNESS)[0]
    assert (hint.why, hint.proposal, hint.other) == ("disputed", "Helsinki", "Helsinky")


def test_two_words_the_dictionary_never_heard_of_are_compared_as_before():
    witness = Spelling({"oberwiesel": "", "oberweisel": ""})
    found = seen_with(witness, ("Oberwiesel", 115), ("Oberweisel", 7))
    assert (found["Oberweisel"].level, found["Oberweisel"].proposal) == ("red", "Oberwiesel")


def test_the_library_is_heard_before_the_dictionary():
    witness = Spelling({"stokholm": "Stockheim"})
    assert hints_for({"Stokholm": 3}, {"Stockholm": 9}, witness)[0].proposal == "Stockholm"
    assert not hints_for({"Stokholm": 3}, {"Stockholm": 9}, witness.knowing(["Stokholm"]))


def test_folder_names_are_held_against_the_dictionary(builder):
    builder.add_photo("A.CR2", folder="2026-07-27 Urlaub Madrit/")
    builder.add_photo("B.CR2", folder="2026-07-28 Helsinky/")
    builder.add_photo("C.CR2", folder="2026-07-29 Vardoe/")
    folders = folders_of(builder.catalog_path)
    # Also where the keyword is there already, as wrong as the folder.
    found = renaming.proposals(folders, OPTIONS, {"Helsinky": 7}, {}, WITNESS)
    assert sorted(found.values()) == ["2026-07-27 Urlaub Madrid", "2026-07-28 Helsinki"]
    decided = {"Helsinky": "Helsinky"}
    found = renaming.proposals(folders, OPTIONS, {"Helsinky": 7}, decided, WITNESS)
    assert list(found.values()) == ["2026-07-27 Urlaub Madrid"]  # somebody decided


def test_the_dictionary_on_the_command_line(library, capsys, monkeypatch):
    dictionary(monkeypatch, {"Bilderschule": ["Bilderschulen", "Bildersuche"], "Portfolio": []})
    assert main(["names", str(library.catalog_path), "--all", "--lang", "en"]) == 0
    assert "Not in the dictionary: " in capsys.readouterr().out


def test_the_dictionary_in_the_window(application, words_there, window, monkeypatch):
    from lrcompanion.keywordcraft import names as kept
    from lrcompanion.keywordcraft.gui.keywords import NAME, UNKNOWN
    from lrcompanion.keywordcraft.gui.names import BECOMES, TEXT, WHY

    words_there.add_photo("Z.CR2", folder="2026-07-27 Madrit/")
    words_there.add_photo("Y.CR2", folder="2026-07-28 Vardoe/")
    words_there._conn.commit()
    dictionary(monkeypatch, {"Madrit": ["Madrid"], "Vardoe": [], "Stockholm": []})
    window.recheck_button.click()
    until(application, lambda: window.opened is not None and not window.threads)
    until(application, lambda: window.opened.spelling.doubts and not window.threads)

    page = window.keywords_page
    page.level_box.setCurrentIndex(UNKNOWN)
    table = page.table
    shown = [r for r in range(table.rowCount()) if not table.isRowHidden(r)]
    assert {table.item(r, NAME).text() for r in shown} == {"Stockholm"}

    seen = []

    def answer(dialog) -> bool:
        cells = dialog.table
        rows = {cells.item(r, TEXT).text(): r for r in range(cells.rowCount())}
        row = next(r for text, r in rows.items() if "Madrit" in text)
        unknown = next(r for text, r in rows.items() if "Vardoe" in text)
        assert cells.item(row, BECOMES).text().endswith("Madrid")
        assert "dictionary" in cells.item(row, WHY).text()
        assert cells.isRowHidden(unknown) and "Vardoe" in cells.item(unknown, WHY).text()
        dialog.tick_button.click()
        assert not any("Madrit" in str(dialog.rows[r].shown) for r in checked(dialog))
        assert not dialog.right_button.isEnabled()
        cells.selectRow(row)
        dialog.right_button.click()
        assert not cells.item(row, BECOMES).text().endswith("Madrid")
        seen.append(True)
        return False  # cancelled, and remembered all the same

    window.show_names = answer
    window.rename_button.click()
    assert seen and kept.load(words_there.catalog_path).words == ("Madrit",)
    spelling = window.opened.spelling.knowing(window.names.right)
    assert not spelling.guess("Madrit")


def checked(dialog) -> list:
    from PySide6.QtCore import Qt

    table = dialog.table
    return [r for r in range(table.rowCount()) if table.item(r, 0).checkState() == Qt.Checked]


# -- a library that cannot be used ----------------------------------------------


def test_a_library_in_lightroom_is_said_loudly_and_comes_back(application, library, window):
    """Two empty pages and a quiet line read as if everything were gone."""
    assert not window.notice.warning and not window.waiting.isActive()
    lock = Path(str(library.catalog_path) + ".lock")
    Path(str(library.catalog_path) + "-wal").write_bytes(b"x" * 64)
    lock.write_text("")
    window.recheck_button.click()
    until(application, lambda: window.notice.warning and not window.threads)
    assert not window.notice.headline.isHidden() and not window.notice.sign.pixmap().isNull()
    assert "Lightroom has this library open" in window.notice.headline.text()
    assert "-wal" not in window.notice.label.text()  # part of it, not a second problem
    assert "notice" in window.keywords_page.count_label.text()
    assert not window.summary_label.text()  # no folder there to tick
    window.toggle_language()
    assert "Lightroom hat diese Bibliothek geöffnet" in window.notice.headline.text()
    from lrcompanion.gui.theme import level_ink

    for _ in range(2):  # its own colour must not turn the next one round
        window.notice.repaint_sign()
        assert level_ink("warning", window).name() in window.notice.styleSheet()

    # Lightroom is gone; nobody clicks anything and the window stays where it is.
    Path(str(library.catalog_path) + "-wal").unlink()
    lock.unlink()
    assert window.waiting.isActive()
    window.waiting.setInterval(1)
    until(application, lambda: not window.notice.warning and not window.threads)
    assert window.notice.headline.isHidden() and window.tree.topLevelItemCount()
    assert not window.waiting.isActive()


def test_a_library_not_closed_cleanly_says_what_to_do(application, library, window):
    Path(str(library.catalog_path) + "-wal").write_bytes(b"x" * 64)
    window.recheck_button.click()
    until(application, lambda: window.notice.warning and not window.threads)
    assert "not closed cleanly" in window.notice.headline.text()
    assert "Do not delete" in window.notice.label.text()


def test_a_drive_that_went_away_is_said(application, library, window):
    path = Path(library.catalog_path)
    away = path.with_name("away")
    path.rename(away)
    window.recheck_button.click()
    until(application, lambda: window.notice.warning and not window.threads)
    assert "cannot be found" in window.notice.headline.text()
    away.rename(path)
    window.waiting.setInterval(1)
    until(application, lambda: not window.notice.warning and not window.threads)


def test_an_error_while_reading_does_not_stay_at_reading(application, window, monkeypatch):
    from lrcompanion.keywordcraft.gui import workers

    def broken(_catalog):
        raise OSError("the drive does not answer")

    monkeypatch.setattr(workers, "folders_of", broken)
    window.recheck_button.click()
    until(application, lambda: window.notice.warning and not window.threads)
    assert "could not be read" in window.notice.headline.text()
    assert "does not answer" in window.notice.label.text()
    assert not window.apply_button.isEnabled() and not window.tree.topLevelItemCount()
