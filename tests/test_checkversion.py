"""LR-CheckVersion: what state a library is in, and which are behind.

The tool reads and reports. The one thing it does to a catalog is hand it to
Lightroom so the operator can confirm the upgrade themselves, and that is
checked here as a call that is *made*, never as a dialog that is answered.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from lrcompanion.checkversion import CheckVersionError
from lrcompanion.checkversion import inspect as check
from lrcompanion.metasearch.scan import scan
from lrcompanion.metasearch.store import Index


@pytest.fixture
def library(builder):
    holiday = builder.add_keyword("Urlaub")
    first = builder.add_photo("A0001.CR2", pick=1, edited=True)
    builder.add_photo("A0002.CR2", pick=-1, edited=False)
    builder.add_photo("A0003.CR2", pick=0)
    builder.tag(first, holiday)
    builder._conn.execute("UPDATE Adobe_images SET rating = 4 WHERE rootFile = ?", (first,))
    builder._conn.execute(
        "UPDATE Adobe_images SET colorLabels = 'Rot' WHERE rootFile = ?", (first,)
    )
    builder._conn.commit()
    return builder


def test_a_library_says_what_state_it_is_in(library):
    report = check.look_at(library.catalog_path)
    assert report.version == "18.0.0"
    assert report.counts.photographs == 3
    assert report.counts.picked == 1
    assert report.counts.rejected == 1
    assert report.counts.unflagged == 1
    assert report.counts.stars == (2, 0, 0, 0, 1, 0)
    assert report.counts.colours == (("Rot", 1),)
    assert report.counts.edited == 1


def test_a_catalog_that_is_not_there_is_reported_not_raised(tmp_path):
    report = check.look_at(tmp_path / "gone.lrcat")
    assert not report.reachable
    assert "unreachable" in report.notes


def test_the_newest_version_present_is_the_one_to_reach(library, tmp_path):
    """Derived, not asked for.

    A library Lightroom opened recently carries the version it writes, so the
    highest one present is the target -- and opening any library raises it by
    itself after a Lightroom update.
    """
    newer = check.Report(Path("a.lrcat"), "a", "1504001", check.Counts())
    older = check.Report(Path("b.lrcat"), "b", "1400000", check.Counts())
    middle = check.Report(Path("c.lrcat"), "c", "1500000", check.Counts())
    reports = [older, newer, middle]
    assert check.reference_version(reports) == "1504001"
    assert [r.name for r in check.behind(reports, "1504001")] == ["b", "c"]


def test_versions_in_two_spellings_do_not_confuse_the_comparison():
    """ "1504001" and "18.0.0" have both been seen in the wild."""
    reports = [
        check.Report(Path("a.lrcat"), "a", "18.0.0", check.Counts()),
        check.Report(Path("b.lrcat"), "b", "17.0.0", check.Counts()),
    ]
    assert check.reference_version(reports) == "18.0.0"


def test_a_library_lightroom_has_open_says_so(library):
    lock = Path(library.catalog_path).with_name(Path(library.catalog_path).name + ".lock")
    lock.write_text("", encoding="utf-8")
    try:
        report = check.look_at(library.catalog_path)
        assert report.in_use
        assert "in_use" in check.findings(report)
    finally:
        lock.unlink()


def test_unwritten_changes_beside_a_catalog_are_worth_saying(library):
    """A copy taken now would silently lack whatever was done last."""
    wal = Path(library.catalog_path).with_name(Path(library.catalog_path).name + "-wal")
    try:
        # What SQLite leaves on exFAT after a clean close: a side file of one
        # byte. Shorter than the log's own header, so nothing can be in it.
        wal.write_bytes(b"\0")
        assert not check.look_at(library.catalog_path).unwritten_changes

        wal.write_bytes(b"not empty" * 8)
        report = check.look_at(library.catalog_path)
        assert report.unwritten_changes
        assert "unwritten_changes" in check.findings(report)
    finally:
        wal.unlink()


def test_the_index_answers_without_opening_anything(library, tmp_path):
    """The way in from LR-MetaSearch: it already knows every library."""
    with Index.open(tmp_path / "index.db") as index:
        scan([library.catalog_path], index)
        reports = check.from_index(index)
    assert len(reports) == 1
    assert reports[0].counts.photographs == 3
    assert reports[0].counts.picked == 1
    assert reports[0].counts.stars == (2, 0, 0, 0, 1, 0)


def test_an_index_read_before_flags_existed_says_so_rather_than_zero(library, tmp_path):
    """Nought picked and nought rejected is an answer; not knowing is not."""
    with Index.open(tmp_path / "index.db") as index:
        scan([library.catalog_path], index)
        index.db.execute("update photos set pick = null, edited = null")
        index.db.commit()
        reports = check.from_index(index)
    assert not reports[0].counts.knows_flags
    assert "flags_unknown" in check.findings(reports[0])


def test_looking_over_a_folder_finds_every_library(library, tmp_path):
    reports = check.look_over([Path(library.catalog_path).parent])
    assert [r.name for r in reports] == [Path(library.catalog_path).stem]


def test_totals_add_up(library, tmp_path):
    reports = check.look_over([Path(library.catalog_path).parent])
    assert check.totals(reports)["photographs"] == 3


def test_opening_a_library_that_is_not_there_is_refused(tmp_path):
    with pytest.raises(CheckVersionError):
        check.open_in_lightroom(tmp_path / "nowhere.lrcat")


def test_handing_a_library_to_lightroom_asks_the_system_and_stops(library, monkeypatch):
    """The dialog that follows is the operator's to answer.

    Clicking it from code would mean finding a button by position, which
    breaks on the next Lightroom release, breaks silently, and breaks against
    a real library.
    """
    import subprocess

    called = []

    def remember(command, **rest):
        called.append(command)

        class Done:
            returncode = 0

        return Done()

    monkeypatch.setattr(subprocess, "run", remember)
    assert check.open_in_lightroom(library.catalog_path)
    assert len(called) == 1
    assert str(library.catalog_path) in called[0]


def test_the_command_line_reports(library, capsys):
    from lrcompanion.checkversion.main import main

    assert main(["report", str(Path(library.catalog_path).parent), "--statistics"]) == 0
    printed = capsys.readouterr().out
    assert "photos" in printed
    assert "stars 0 to 5" in printed


# -- O-18: the health checks -------------------------------------------------


def test_a_healthy_library_reports_nothing_wrong(library):
    report = check.look_at(library.catalog_path, health=True)
    assert report.health is not None
    assert report.health.sound
    assert report.health.missing_files == 0
    # Every check that could be answered was: a schema without a table would
    # be fewer, and fewer is not the same as clean.
    assert report.health.checked == 5


def test_health_is_not_asked_for_unless_it_is_asked_for(library):
    """One of the checks goes to the disk, so it is never done by default."""
    assert check.look_at(library.catalog_path).health is None


def test_photographs_whose_folder_is_gone_are_counted(library):
    """The slow check, and the one people actually have: a folder that moved."""
    import shutil

    library.add_photo("B0001.CR2", folder="raw2019/")
    library.add_photo("B0002.CR2", folder="raw2019/")
    shutil.rmtree(Path(library.images_dir) / "raw2019")
    report = check.look_at(library.catalog_path, health=True)
    assert report.health.missing_files == 2
    assert report.health.offline_roots == 0
    assert not report.health.sound
    assert "unsound" in report.notes


def test_a_drive_in_a_cupboard_is_not_fourteen_thousand_missing_files(library):
    """Andreas's own libraries, where this was found.

    Three of his nine reported every photograph as missing, because the
    catalogs name ``/Volumes/LR_Andy/`` while ``/Volumes/Extreme Pro/`` is what
    is plugged in. True, and useless: the answer is "attach the drive", and
    burying it under a five-figure count of lost files hides it.
    """
    library._conn.execute("UPDATE AgLibraryRootFolder SET absolutePath = '/Volumes/gone/'")
    library._conn.commit()
    report = check.look_at(library.catalog_path, health=True)
    assert report.health.offline_roots == 1
    assert report.health.missing_files == 0
    assert not report.health.sound


def test_a_capture_time_in_the_future_and_one_missing_are_both_noticed(library):
    library.add_photo("A0004.CR2", capture_time="2999-01-01T12:00:00")
    library.add_photo("A0005.CR2", capture_time=None)
    report = check.look_at(library.catalog_path, health=True)
    assert report.health.future_dates == 1
    assert report.health.without_date == 1
    # A missing capture time is untidy, not broken.
    assert not report.health.sound  # the future date is what makes it unsound


def test_the_index_route_can_ask_for_health_too(library, tmp_path):
    """From LR-MetaSearch the counts come from the index; health cannot."""
    with Index.open(tmp_path / "i.db") as index:
        scan([Path(library.catalog_path)], index)
        plain = check.from_index(index)
        checked = check.from_index(index, health=True)
    assert plain[0].health is None
    assert checked[0].health is not None
    assert checked[0].health.sound


def test_health_of_a_library_that_cannot_be_read_is_nothing_not_zero(tmp_path):
    assert check.health_of(tmp_path / "gone.lrcat") is None
    stranger = tmp_path / "not-a-catalog.lrcat"
    stranger.write_bytes(b"this is not a database")
    assert check.health_of(stranger) is None


def test_the_command_line_can_ask_for_health(library, capsys):
    from lrcompanion.checkversion.main import main

    assert main(["report", str(Path(library.catalog_path).parent), "--health"]) == 0
    assert "nothing to report" in capsys.readouterr().out


def test_the_command_line_says_what_is_wrong(library, capsys):
    import shutil

    from lrcompanion.checkversion.main import main

    library.add_photo("B0001.CR2", folder="raw2019/")
    shutil.rmtree(Path(library.images_dir) / "raw2019")
    assert main(["report", str(Path(library.catalog_path).parent), "--health"]) == 0
    printed = capsys.readouterr().out
    assert "1 files not where the catalog says" in printed
    assert "something to look at" in printed


def test_every_health_check_has_words_in_every_surface():
    """The lesson this project has learnt three times: derive, do not remember.

    A check added to ``Health`` and forgotten in one of the three interfaces
    shows up as a KeyError in front of somebody, months later.
    """
    from lrcompanion.checkversion.cli import HEALTH_TEXT
    from lrcompanion.checkversion.gui.i18n import TEXT as CV_TEXT
    from lrcompanion.metasearch.gui.i18n import TEXT as MS_TEXT

    assert set(check.HEALTH_CHECKS) <= set(check.Health._fields)
    for name in check.HEALTH_CHECKS:
        assert name in HEALTH_TEXT, name
        assert "health_{n}".format(n=name) in CV_TEXT, name
        assert "cv_health_{n}".format(n=name) in MS_TEXT, name


def test_every_note_has_words_in_every_surface():
    from lrcompanion.checkversion.cli import NOTE_TEXT
    from lrcompanion.checkversion.gui.i18n import TEXT as CV_TEXT
    from lrcompanion.metasearch.gui.i18n import TEXT as MS_TEXT

    for note in check.NOTES:
        assert note in NOTE_TEXT, note
        assert "note_{n}".format(n=note) in CV_TEXT, note
        assert "note_{n}".format(n=note) in MS_TEXT, note


def test_the_window_asks_for_health_only_when_the_box_is_ticked(library, tmp_path):
    """O-18 in the window, and the reason it is a box rather than always on."""
    import os

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6.QtWidgets")
    from PySide6.QtWidgets import QApplication

    from lrcompanion.checkversion.gui.app import CheckVersionWindow

    application = QApplication.instance() or QApplication([])
    assert application is not None
    window = CheckVersionWindow()
    window.source_combo.setCurrentIndex(1)
    window.folder_edit.setText(str(Path(library.catalog_path).parent))

    window.do_look()
    assert window.reports and window.reports[0].health is None
    window.table.selectRow(0)
    assert "Not checked" in window.statistics_label.text()

    window.health_check.setChecked(True)
    window.do_look()
    assert window.reports[0].health is not None
    window.table.selectRow(0)
    assert "Nothing to report" in window.statistics_label.text()
    window.close()


def test_a_catalog_read_only_is_never_written_to(library):
    """The whole promise, in one check."""
    before = Path(library.catalog_path).read_bytes()
    check.look_at(library.catalog_path)
    assert Path(library.catalog_path).read_bytes() == before


def test_the_tool_is_in_the_suite():
    from lrcompanion.suite import TOOLS

    assert [t.key for t in TOOLS][:4] == [
        "foldercraft",
        "metasearch",
        "linkrepair",
        "checkversion",
    ]


def test_both_cuts_of_the_mark_are_shipped():
    from lrcompanion.resources import logo_for

    assert logo_for(16, "checkversion").name == "checkversion-small.svg"
    assert logo_for(64, "checkversion").name == "checkversion.svg"
    for size in (16, 64):
        text = logo_for(size, "checkversion").read_text(encoding="utf-8")
        assert "currentColor" in text
        # A double hyphen inside an XML comment renders an empty image and
        # reports nothing anywhere.
        assert "--" not in text.split("<!--", 1)[1].split("-->", 1)[0]


def test_the_shipped_mark_matches_the_one_in_the_documentation():
    from lrcompanion.resources import RESOURCES

    brand = Path(__file__).resolve().parent.parent / "docs" / "images" / "brand"
    for name in ("checkversion.svg", "checkversion-small.svg"):
        assert (RESOURCES / name).read_bytes() == (brand / name).read_bytes()


# -- an index that is behind the file it read (O-43) -------------------------


def test_the_version_comes_from_the_file_not_from_the_index(library, tmp_path):
    """Lightroom upgrades a catalog in place, and says nothing to anybody.

    The index then holds 1500000 about a file that holds 1504001 -- which
    looks like the upgrade not having worked, and is the one thing about a
    library that changes without this program's knowledge.
    """
    with Index.open(tmp_path / "index.db") as index:
        scan([library.catalog_path], index)
        index.db.execute("update catalogs set schema_version = '1500000'")
        index.db.commit()
        reports = check.from_index(index)
    assert reports[0].version == "18.0.0"  # what the file says now
    assert reports[0].recorded_version == "1500000"  # what the index wrote down
    assert "index_behind" in check.findings(reports[0])


def test_the_index_is_believed_when_the_drive_is_gone(library, tmp_path):
    """Which is the whole point of having an index."""
    with Index.open(tmp_path / "index.db") as index:
        scan([library.catalog_path], index)
        index.db.execute("update catalogs set full_path = '/nowhere/gone.lrcat'")
        index.db.commit()
        reports = check.from_index(index)
    assert reports[0].version == "18.0.0"
    assert "index_behind" not in check.findings(reports[0])


def test_asking_only_the_index_is_still_possible(library, tmp_path):
    with Index.open(tmp_path / "index.db") as index:
        scan([library.catalog_path], index)
        index.db.execute("update catalogs set schema_version = '1500000'")
        index.db.commit()
        reports = check.from_index(index, live=False)
    assert reports[0].version == "1500000"


def test_a_file_that_is_not_a_database_is_reported_not_raised(tmp_path):
    """A photo drive is full of them.

    macOS leaves an AppleDouble companion beside every file on exFAT, and
    ``._Name.lrcat`` looks like a catalog and is not one. ``connect`` is lazy,
    so the failure came at the first query -- outside the guard that was meant
    to catch it, taking a whole drive's report down with it.
    """
    pretender = tmp_path / "._Name.lrcat"
    pretender.write_bytes(b"Mac OS X            \x00\x02")
    report = check.look_at(pretender)
    assert report.version == ""
    assert "unreadable" in report.notes
