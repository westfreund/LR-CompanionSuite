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
    wal.write_bytes(b"not empty")
    try:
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


def test_a_catalog_read_only_is_never_written_to(library):
    """The whole promise, in one check."""
    before = Path(library.catalog_path).read_bytes()
    check.look_at(library.catalog_path)
    assert Path(library.catalog_path).read_bytes() == before


def test_the_tool_is_in_the_suite():
    from lrcompanion.suite import TOOLS

    assert [t.key for t in TOOLS] == ["foldercraft", "metasearch", "linkrepair", "checkversion"]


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
