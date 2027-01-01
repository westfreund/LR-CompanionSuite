"""LR-KeywordCraft: keywords out of the folder name (O-50)."""

from __future__ import annotations

import json
import os
import re
import sqlite3
import time
import unicodedata
from dataclasses import replace
from pathlib import Path

import pytest

from lrcompanion.keywordcraft import KeywordCraftError, default_runs_dir
from lrcompanion.keywordcraft import apply as writing
from lrcompanion.keywordcraft.apply import apply_plan, genealogy_step, runs, undo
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


def test_a_broken_memory_is_an_empty_one(tmp_path):
    from lrcompanion.keywordcraft import names

    names.save("/a/One.lrcat", names.Names("Eins", {"Alt": "Neu"}))
    names.save("/b/Two.lrcat", names.Names("Zwei"))
    assert names.load("/elsewhere/One.lrcat") == names.Names("Eins", {"Alt": "Neu"})
    names._file().write_text("{", encoding="utf-8")
    assert names.load("/a/One.lrcat") == names.Names()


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
    until(application, lambda: "Quit Lightroom" in window.state_label.text())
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
    until(application, lambda: "Quit Lightroom" in window.state_label.text())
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
