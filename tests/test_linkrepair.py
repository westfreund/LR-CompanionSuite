"""LR-LinkRepair (O-34): mending catalog links that lead nowhere.

The whole safety story in three checks: nothing is proposed without proof,
nothing is proposed for a drive marked as a backup, and applying is always
reversible.
"""

from __future__ import annotations

import os
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

from lrcompanion.linkrepair import LinkRepairError
from lrcompanion.linkrepair.apply import apply_plan, undo
from lrcompanion.linkrepair.plan import build_plan
from lrcompanion.metasearch.store import Index, IndexError_
from lrcompanion.metasearch.volumes import Volume

DRIVE = "drive-1234"


def _register(index: Index, catalog_path: Path, is_backup: bool = False) -> None:
    index.remember_volume(
        Volume(
            identity=DRIVE,
            kind="uuid",
            label="Test Drive",
            mount="",
            filesystem="apfs",
            total_bytes=0,
        )
    )
    index.add_catalog(
        volume=DRIVE,
        relative_path="lib/test.lrcat",
        full_path=str(catalog_path),
        name="Test",
        fingerprint="",
        images=1,
        keywords=0,
        schema_version="18.0.0",
    )
    if is_backup:
        index.mark_backup(DRIVE)
    index.db.commit()


def _rename_the_photographs(builder) -> str:
    """Rename the images directory and make the catalog claim a gone path.

    The renamed directory keeps the leaf name the stated path also ends with
    (``photos``), which is exactly how :func:`find_root` recognises a real
    drive rename: the front of the path changes, the tail does not. Returns
    the gone path now stated in the catalog, for assertions.
    """
    gone_path = "/Volumes/Gone/somewhere/photos/"
    new_photos_dir = builder.images_dir.parent / "photos"
    builder.images_dir.rename(new_photos_dir)
    con = sqlite3.connect(str(builder.catalog_path))
    con.execute("update AgLibraryRootFolder set absolutePath = ?", (gone_path,))
    con.commit()
    con.close()
    return gone_path


# -- the drive mark -----------------------------------------------------


def test_a_drive_can_be_marked_and_unmarked_as_a_backup(tmp_path):
    with Index.open(tmp_path / "index.db") as index:
        index.remember_volume(
            Volume(
                identity=DRIVE,
                kind="uuid",
                label="Backup",
                mount="",
                filesystem="apfs",
                total_bytes=0,
            )
        )
        index.db.commit()
        assert index.volumes()[0].is_backup is False

        index.mark_backup(DRIVE)
        index.db.commit()
        assert index.volumes()[0].is_backup is True

        index.mark_backup(DRIVE, is_backup=False)
        index.db.commit()
        assert index.volumes()[0].is_backup is False


def test_marking_an_unknown_drive_is_refused(tmp_path):
    with Index.open(tmp_path / "index.db") as index:
        with pytest.raises(IndexError_):
            index.mark_backup("no-such-drive")


def test_an_index_file_from_before_o_34_gains_the_backup_column(tmp_path):
    """Migrating an existing index must not lose what it already holds."""
    path = tmp_path / "old.db"
    old = sqlite3.connect(str(path))
    old.execute(
        "create table volumes (identity text primary key, kind text, label text,"
        " mount text, filesystem text, total_bytes integer, last_seen text)"
    )
    old.execute("insert into volumes (identity, kind, label) values ('d1', 'uuid', 'Kept')")
    old.execute("create table meta (key text primary key, value text)")
    old.execute("insert into meta (key, value) values ('version', '1')")
    old.commit()
    old.close()

    with Index.open(path) as index:
        volumes = index.volumes()
        assert volumes[0].label == "Kept"
        assert volumes[0].is_backup is False


# -- planning -------------------------------------------------------------


def test_nothing_is_proposed_for_a_drive_marked_as_a_backup(builder, tmp_path):
    _rename_the_photographs(builder)
    with Index.open(tmp_path / "index.db") as index:
        _register(index, Path(builder.catalog_path), is_backup=True)
        plan = build_plan(index, DRIVE)
    assert plan.candidates == []
    assert any("backup" in w for w in plan.warnings)


def test_a_renamed_drive_is_found_and_proven(builder, tmp_path):
    builder.add_photo("A0001.CR2")
    original_stated = _rename_the_photographs(builder)
    with Index.open(tmp_path / "index.db") as index:
        _register(index, Path(builder.catalog_path))
        plan = build_plan(index, DRIVE)

    assert len(plan.candidates) == 1
    candidate = plan.candidates[0]
    assert candidate.was == original_stated
    assert candidate.proven
    assert Path(candidate.proposed).is_dir()
    assert candidate.proposed.endswith(os.sep)
    assert candidate.checked >= 1


def test_a_catalog_that_is_already_right_proposes_nothing(builder, tmp_path):
    with Index.open(tmp_path / "index.db") as index:
        _register(index, Path(builder.catalog_path))
        plan = build_plan(index, DRIVE)
    assert plan.candidates == []


def test_nothing_is_proposed_without_proof(builder, tmp_path):
    """A stated path that is simply gone, with nothing matching nearby."""
    con = sqlite3.connect(str(builder.catalog_path))
    con.execute("update AgLibraryRootFolder set absolutePath = ?", ("/Volumes/Gone/nowhere/",))
    con.commit()
    con.close()

    with Index.open(tmp_path / "index.db") as index:
        _register(index, Path(builder.catalog_path))
        plan = build_plan(index, DRIVE)

    assert len(plan.candidates) == 1
    assert not plan.candidates[0].proven
    assert plan.actionable == []


def test_an_unknown_drive_is_refused(tmp_path):
    with Index.open(tmp_path / "index.db") as index:
        with pytest.raises(LinkRepairError):
            build_plan(index, "no-such-drive")


def test_a_locked_catalog_is_reported_not_opened(builder, tmp_path):
    _rename_the_photographs(builder)
    lock = Path(str(builder.catalog_path) + ".lock")
    lock.write_text("")
    try:
        with Index.open(tmp_path / "index.db") as index:
            _register(index, Path(builder.catalog_path))
            plan = build_plan(index, DRIVE)
        assert plan.candidates == []
        assert any("lock" in w.lower() for w in plan.warnings)
    finally:
        lock.unlink()


# -- applying and undoing --------------------------------------------------


def test_applying_repoints_the_real_catalog_and_backs_it_up_first(builder, tmp_path):
    builder.add_photo("A0001.CR2")
    _rename_the_photographs(builder)
    with Index.open(tmp_path / "index.db") as index:
        _register(index, Path(builder.catalog_path))
        plan = build_plan(index, DRIVE)

    result = apply_plan(plan, tmp_path / "runs")

    assert not result.errors
    assert len(result.relinked) == 1
    assert len(result.backup_paths) == 1
    assert Path(result.backup_paths[0]).is_file()

    con = sqlite3.connect(str(builder.catalog_path))
    now = con.execute("select absolutePath from AgLibraryRootFolder").fetchone()[0]
    con.close()
    assert now == plan.candidates[0].proposed


def test_only_proven_candidates_are_ever_written(builder, tmp_path):
    """A candidate the plan could not prove is left exactly as it was."""
    con = sqlite3.connect(str(builder.catalog_path))
    con.execute("update AgLibraryRootFolder set absolutePath = ?", ("/Volumes/Gone/nowhere/",))
    con.commit()
    con.close()

    with Index.open(tmp_path / "index.db") as index:
        _register(index, Path(builder.catalog_path))
        plan = build_plan(index, DRIVE)

    result = apply_plan(plan, tmp_path / "runs")
    assert result.relinked == []
    assert result.backup_paths == []

    con = sqlite3.connect(str(builder.catalog_path))
    now = con.execute("select absolutePath from AgLibraryRootFolder").fetchone()[0]
    con.close()
    assert now == "/Volumes/Gone/nowhere/"


def test_an_applied_run_can_be_undone(builder, tmp_path):
    builder.add_photo("A0001.CR2")
    original_stated = _rename_the_photographs(builder)
    with Index.open(tmp_path / "index.db") as index:
        _register(index, Path(builder.catalog_path))
        plan = build_plan(index, DRIVE)

    result = apply_plan(plan, tmp_path / "runs")
    restored = undo(result.journal_paths[0])

    assert restored == Path(builder.catalog_path)
    con = sqlite3.connect(str(builder.catalog_path))
    now = con.execute("select absolutePath from AgLibraryRootFolder").fetchone()[0]
    con.close()
    assert now == original_stated


def test_undoing_an_incomplete_journal_is_refused(tmp_path):
    journal = tmp_path / "empty.jsonl"
    journal.write_text("")
    with pytest.raises(LinkRepairError):
        undo(journal)


def test_applying_to_a_locked_catalog_changes_nothing(builder, tmp_path):
    builder.add_photo("A0001.CR2")
    _rename_the_photographs(builder)
    with Index.open(tmp_path / "index.db") as index:
        _register(index, Path(builder.catalog_path))
        plan = build_plan(index, DRIVE)

    lock = Path(str(builder.catalog_path) + ".lock")
    lock.write_text("")
    try:
        result = apply_plan(plan, tmp_path / "runs")
        assert result.relinked == []
        assert len(result.errors) == 1
    finally:
        lock.unlink()

    con = sqlite3.connect(str(builder.catalog_path))
    now = con.execute("select absolutePath from AgLibraryRootFolder").fetchone()[0]
    con.close()
    assert now == "/Volumes/Gone/somewhere/photos/"


# -- the command line ------------------------------------------------------


def test_the_command_line_plans_and_applies(builder, tmp_path, capsys):
    from lrcompanion.linkrepair.main import main

    builder.add_photo("A0001.CR2")
    _rename_the_photographs(builder)
    index_path = tmp_path / "index.db"
    with Index.open(index_path) as index:
        _register(index, Path(builder.catalog_path))

    assert main(["drives", "--index", str(index_path)]) == 0
    drives_out = capsys.readouterr().out
    assert "Test Drive" in drives_out

    assert main(["plan", "--drive", DRIVE, "--index", str(index_path)]) == 0
    plan_out = capsys.readouterr().out
    assert "photo(s) proven" in plan_out

    assert (
        main(
            [
                "apply",
                "--drive",
                DRIVE,
                "--index",
                str(index_path),
                "--journal-dir",
                str(tmp_path / "runs"),
                "--yes",
            ]
        )
        == 0
    )
    apply_out = capsys.readouterr().out
    assert "Journal(s):" in apply_out


def test_mark_backup_from_the_command_line(tmp_path, capsys):
    from lrcompanion.linkrepair.main import main

    index_path = tmp_path / "index.db"
    with Index.open(index_path) as index:
        index.remember_volume(
            Volume(
                identity=DRIVE,
                kind="uuid",
                label="Test Drive",
                mount="",
                filesystem="apfs",
                total_bytes=0,
            )
        )
        index.db.commit()

    assert main(["mark-backup", DRIVE, "--index", str(index_path)]) == 0
    with Index.open(index_path, create=False) as index:
        assert index.volumes()[0].is_backup is True

    assert main(["mark-backup", DRIVE, "--index", str(index_path), "--unmark"]) == 0
    with Index.open(index_path, create=False) as index:
        assert index.volumes()[0].is_backup is False


# -- staying apart from the folder tool, like LR-MetaSearch does ------------


def test_the_folder_tool_does_not_import_linkrepair():
    code = (
        "import sys; import lrcompanion.cli, lrcompanion.planner, "
        "lrcompanion.executor, lrcompanion.folders; "
        "print([m for m in sys.modules if m.startswith('lrcompanion.linkrepair')])"
    )
    source = str(Path(__file__).resolve().parents[1] / "src")
    out = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        check=True,
        env=dict(os.environ, PYTHONPATH=source),
    )
    assert out.stdout.strip() == "[]", out.stdout


def test_the_suite_offers_the_third_tool():
    from lrcompanion.resources import FAMILIES
    from lrcompanion.suite import TOOLS

    tool = next(t for t in TOOLS if t.key == "linkrepair")
    assert tool.command == "lrlink gui"
    assert tool.family in FAMILIES


# -- the window explains itself, not just the machinery ---------------------


def test_every_gui_string_exists_in_both_languages():
    from lrcompanion.linkrepair.gui.i18n import TEXT

    for key, (english, german) in TEXT.items():
        assert english, key
        assert german, key


def test_the_window_explains_what_proof_means():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6.QtWidgets")
    from PySide6.QtWidgets import QApplication

    from lrcompanion.linkrepair.gui.app import COLUMNS, LinkRepairWindow

    application = QApplication.instance() or QApplication([])
    window = LinkRepairWindow()
    try:
        assert "sample photograph" in window.explain_label.text()
        proof_column = COLUMNS.index("col_proof")
        header = window.table.horizontalHeaderItem(proof_column)
        assert header.text() == "Proof"
        assert "byte for byte" in header.toolTip()
    finally:
        window.close()
    del application


def test_the_plan_table_spells_out_the_proof_instead_of_a_bare_number(builder, tmp_path):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6.QtWidgets")
    from PySide6.QtWidgets import QApplication

    from lrcompanion.linkrepair.gui.app import COLUMNS, LinkRepairWindow

    application = QApplication.instance() or QApplication([])
    builder.add_photo("A0001.CR2")
    _rename_the_photographs(builder)
    with Index.open(tmp_path / "index.db") as index:
        _register(index, Path(builder.catalog_path))
        plan = build_plan(index, DRIVE)

    window = LinkRepairWindow()
    try:
        window._plan_ready(plan)
        proof_column = COLUMNS.index("col_proof")
        cell = window.table.item(0, proof_column).text()
        assert "matched" in cell and cell[0].isdigit()
    finally:
        window.close()
    del application


def test_running_the_window_sets_the_application_icon(monkeypatch):
    """setWindowIcon on the window is not what the Dock or task bar reads."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6.QtWidgets")
    from PySide6.QtWidgets import QApplication

    from lrcompanion.linkrepair.gui import app as linkrepair_app

    application = QApplication.instance() or QApplication([])
    # Close the window as a person would: that is what waits for the thread
    # reading the drives. Left open, it took the interpreter down with it
    # whenever this file ran on its own.
    monkeypatch.setattr(application, "exec", lambda: application.closeAllWindows() or 0)
    linkrepair_app.run([])
    icon = application.windowIcon()
    assert not icon.isNull()
    assert {size.width() for size in icon.availableSizes()} >= {16, 256}
