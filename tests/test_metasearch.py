"""The index across libraries: it reads, and it must never do anything else.

The folder tool earns its safety by touching two columns and no photo row. The
index earns its safety more simply: it opens catalogs read-only and writes only
into a file of its own. The one place it writes a catalog at all is a *copy* it
made itself, and that is checked here against the original's bytes.
"""

from __future__ import annotations

import os
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

from lrcompanion.metasearch import curation, duplicates, facets, query, subset
from lrcompanion.metasearch.scan import find_catalogs, scan
from lrcompanion.metasearch.store import Index, IndexError_
from lrcompanion.metasearch.volumes import BY_FINGERPRINT, BY_UUID, describe


@pytest.fixture
def library(builder):
    """A small catalog with keywords, sizes and two cameras."""
    holiday = builder.add_keyword("Urlaub")
    portrait = builder.add_keyword("Portrait")
    first = builder.add_photo("A0001.CR2", "2019-01-03T11:00:00", camera="Canon EOS 70D")
    second = builder.add_photo("A0002.CR2", "2019-01-03T11:05:00", camera="Canon EOS 70D")
    third = builder.add_photo("B0001.CR2", "2020-06-08T09:00:00", camera="Nikon Z6")
    builder.tag(first, holiday)
    builder.tag(first, portrait)
    builder.tag(second, holiday)
    builder.set_size(first, 6000, 4000)
    builder.set_exif(first, isoSpeedRating=800, focalLength=50, aperture=2.0, shutterSpeed=5.0)
    builder.set_size(second, 6000, 4000)
    builder.set_size(third, 6000, 4000)
    builder._conn.execute("UPDATE Adobe_images SET rating = 4 WHERE rootFile = ?", (first,))
    builder._conn.commit()
    return builder


@pytest.fixture
def filled(library, tmp_path):
    index = Index.open(tmp_path / "index.db")
    scan([library.catalog_path], index)
    yield index
    index.close()


# -- reading only ------------------------------------------------------------


def test_a_scan_leaves_the_catalog_byte_for_byte_as_it_was(library, tmp_path):
    """The whole promise of the index in one check."""
    before = Path(library.catalog_path).read_bytes()
    with Index.open(tmp_path / "index.db") as index:
        scan([library.catalog_path], index)
    assert Path(library.catalog_path).read_bytes() == before


def test_the_folder_tool_does_not_import_the_index():
    """The guard that keeps a fault here away from the photographs.

    Importing the command line must not drag the index in: a bug in this
    package cannot then reach the code that moves files, however badly it
    misbehaves.
    """
    code = (
        "import sys; import lrcompanion.cli, lrcompanion.planner, "
        "lrcompanion.executor, lrcompanion.folders; "
        "print([m for m in sys.modules if m.startswith('lrcompanion.metasearch')])"
    )
    # Point the subprocess at the working tree rather than at whatever happens
    # to be installed. Relying on an editable install broke the day the project
    # directory was renamed: the guard failed for a reason that had nothing to
    # do with what it guards, which is the least useful way for a test to fail.
    source = str(Path(__file__).resolve().parents[1] / "src")
    out = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        check=True,
        env=dict(os.environ, PYTHONPATH=source),
    )
    assert out.stdout.strip() == "[]", out.stdout


# -- what the scan records ---------------------------------------------------


def test_the_scan_records_photographs_keywords_and_exif(filled):
    counts = filled.counts()
    assert counts["catalogs"] == 1
    assert counts["photos"] == 3
    assert counts["keywords"] == 2

    row = filled.db.execute(
        "select camera, iso, aperture, shutter, width, rating from photos where base_name = 'A0001'"
    ).fetchone()
    assert row["camera"] == "Canon EOS 70D"
    assert row["iso"] == 800
    # APEX in the catalog, f-numbers and seconds for people.
    assert row["aperture"] == pytest.approx(2.0, abs=0.01)
    assert row["shutter"] == pytest.approx(1 / 32, abs=0.001)
    assert row["width"] == 6000
    assert row["rating"] == 4


def test_every_keyword_of_a_photograph_is_kept(filled):
    """Regression: the second keyword of any photograph used to be lost.

    The photo's row id was read from the cursor *after* the first keyword had
    been inserted, by which time it named the keyword row instead -- so every
    catalog that used keywords failed on a foreign key, which was all of them.
    """
    rows = filled.db.execute(
        "select k.keyword from photo_keywords k join photos p on p.id = k.photo"
        " where p.base_name = 'A0001' order by k.keyword"
    ).fetchall()
    assert [r[0] for r in rows] == ["Portrait", "Urlaub"]


def test_a_catalog_that_cannot_be_read_leaves_nothing_behind(tmp_path):
    """Half a library in the index is worse than none: the gap is invisible."""
    broken = tmp_path / "broken.lrcat"
    broken.write_bytes(b"this is not a database")
    with Index.open(tmp_path / "index.db") as index:
        outcomes = scan([broken], index)
        assert [o.state for o in outcomes] == ["failed"]
        assert index.counts()["catalogs"] == 0


def test_an_index_from_another_revision_is_refused(tmp_path):
    path = tmp_path / "old.db"
    with Index.open(path) as index:
        index.db.execute("update meta set value = '999' where key = 'version'")
        index.db.commit()
    with pytest.raises(IndexError_):
        Index.open(path)


# -- copies of catalogs ------------------------------------------------------


def test_a_copy_of_a_catalog_is_recognised_as_one(library, tmp_path):
    """By the photo UUIDs it carries, not by its name, size or count."""
    original = Path(library.catalog_path)
    elsewhere = tmp_path / "backup"
    elsewhere.mkdir()
    copy = elsewhere / "quite-different-name.lrcat"
    shutil.copy2(original, copy)

    with Index.open(tmp_path / "index.db") as index:
        outcomes = scan([original, copy], index)
        states = sorted(o.state for o in outcomes)
        assert states == ["copy", "read"]
        assert index.counts()["catalogs"] == 1
        assert len(duplicates.catalog_copies(index)) == 1


def test_a_copy_that_has_since_grown_is_still_matched(library, tmp_path):
    """The fingerprint is a sample in a stable order, on purpose.

    Two real catalogs differed by two photographs out of 3,296 and were the
    same library; comparing everything would have called them unrelated.
    """
    original = Path(library.catalog_path)
    copy = tmp_path / "older.lrcat"
    shutil.copy2(original, copy)
    library.add_photo("C0001.CR2", "2021-02-02T12:00:00")

    with Index.open(tmp_path / "index.db") as index:
        outcomes = scan([original, copy], index)
        assert sorted(o.state for o in outcomes) == ["copy", "read"]
        # The one with more photographs is the surviving state of the two.
        kept = index.catalogs()[0]
        assert kept.images == 4


# -- searching ---------------------------------------------------------------


def test_searching_by_keyword_and_rating(filled):
    hits = query.search(filled, query.Filter(keywords=("Urlaub",)))
    assert sorted(h.file_name for h in hits) == ["A0001.CR2", "A0002.CR2"]

    starred = query.search(filled, query.Filter(keywords=("Urlaub",), min_rating=4))
    assert [h.file_name for h in starred] == ["A0001.CR2"]


def test_searching_by_camera_and_date(filled):
    assert len(query.search(filled, query.Filter(camera="Nikon"))) == 1
    assert len(query.search(filled, query.Filter(since="2020-01-01"))) == 1
    assert len(query.search(filled, query.Filter(until="2019-12-31"))) == 2


def test_searching_by_iso_and_focal_length(filled):
    """Only the one photo that had its EXIF actually harvested."""
    assert [h.file_name for h in query.search(filled, query.Filter(min_iso=500))] == ["A0001.CR2"]
    assert query.search(filled, query.Filter(min_iso=1000)) == []
    assert [h.file_name for h in query.search(filled, query.Filter(max_focal_length=60))] == [
        "A0001.CR2"
    ]
    assert query.search(filled, query.Filter(min_focal_length=100)) == []


def test_originals_copies_and_both_are_three_different_answers(builder, tmp_path):
    """``include_copies`` widens the search; ``only_copies`` narrows it the other way."""
    builder.add_photo("A0001.CR2", virtual_copies=1)
    index = Index.open(tmp_path / "index.db")
    scan([builder.catalog_path], index)

    assert len(query.search(index, query.Filter())) == 1
    assert len(query.search(index, query.Filter(include_copies=True))) == 2
    assert len(query.search(index, query.Filter(only_copies=True))) == 1
    index.close()


def test_lenses_are_listed_with_counts(filled):
    assert dict(query.lenses(filled)) == {"EF 50mm": 3}


# -- named profiles: libraries, criteria and export together, saveable -----


def test_a_profile_survives_a_save_and_load_round_trip(tmp_path):
    from lrcompanion.metasearch.gui.profiles import SearchProfile, load_profile, save_profile

    profile = SearchProfile(
        name="Wedding season",
        scan_roots=["/Volumes/Photos/2019", "/Volumes/Photos/2020"],
        filter=query.Filter(keywords=("Hochzeit",), any_keywords=("Portrait", "Feier")),
        export_target="/Users/andy/Desktop/out",
        export_with_data=False,
        duplicates_across_only=True,
        show_copies=True,
    )
    save_profile(profile, directory=tmp_path)
    loaded = load_profile("Wedding season", directory=tmp_path)

    assert loaded.scan_roots == profile.scan_roots
    assert loaded.filter == profile.filter
    assert loaded.export_target == profile.export_target
    assert loaded.export_with_data is False
    assert loaded.duplicates_across_only is True
    assert loaded.show_copies is True


def test_profiles_are_listed_and_can_be_deleted(tmp_path):
    from lrcompanion.metasearch.gui.profiles import (
        SearchProfile,
        delete_profile,
        list_profiles,
        save_profile,
    )

    save_profile(SearchProfile(name="One"), directory=tmp_path)
    save_profile(SearchProfile(name="Two"), directory=tmp_path)
    assert list_profiles(directory=tmp_path) == ["One", "Two"]

    delete_profile("One", directory=tmp_path)
    assert list_profiles(directory=tmp_path) == ["Two"]


def test_a_search_profile_survives_the_trip_to_a_file_and_back(tmp_path):
    """O-19: what gets handed over has to be the whole profile, not its name."""
    from lrcompanion.metasearch.gui.profiles import (
        SearchProfile,
        export_profile,
        import_profile,
        list_profiles,
        load_profile,
        save_profile,
    )

    store = tmp_path / "store"
    save_profile(
        SearchProfile(
            name="Weddings",
            scan_roots=["/Volumes/Photos"],
            filter=query.Filter(cameras=("X100VI",), min_rating=3, picks=("picked",)),
            export_target="/tmp/out",
            export_suffix="-Auswahl",
            export_merge=True,
            export_merged_name="Season.lrcat",
        ),
        directory=store,
    )

    outbox = tmp_path / "out"
    outbox.mkdir()
    handed_over = export_profile("Weddings", outbox, directory=store)
    assert handed_over.name == "Weddings.lrms-profile.json"

    elsewhere = tmp_path / "other"
    import_profile(handed_over, directory=elsewhere)
    assert list_profiles(directory=elsewhere) == ["Weddings"]
    there = load_profile("Weddings", directory=elsewhere)
    assert there.scan_roots == ["/Volumes/Photos"]
    assert there.filter.cameras == ("X100VI",)
    assert there.filter.min_rating == 3
    assert there.filter.picks == ("picked",)
    assert there.export_merge is True
    assert there.export_merged_name == "Season.lrcat"


def test_an_imported_search_profile_never_replaces_one_silently(tmp_path):
    from lrcompanion.metasearch.gui.profiles import (
        ProfileError,
        SearchProfile,
        export_profile,
        import_profile,
        list_profiles,
        save_profile,
    )

    store = tmp_path / "store"
    save_profile(SearchProfile(name="Weddings"), directory=store)
    handed_over = export_profile("Weddings", tmp_path / "w.json", directory=store)

    with pytest.raises(ProfileError, match="already saved"):
        import_profile(handed_over, directory=store)

    import_profile(handed_over, "Weddings 2", directory=store)
    assert list_profiles(directory=store) == ["Weddings", "Weddings 2"]

    with pytest.raises(ProfileError, match="already there"):
        export_profile("Weddings", tmp_path / "w.json", directory=store)


def test_a_json_file_that_is_not_a_search_profile_is_refused(tmp_path):
    from lrcompanion.metasearch.gui.profiles import ProfileError, read_profile_file

    stranger = tmp_path / "settings.json"
    stranger.write_text('{"name": "something else"}', encoding="utf-8")
    with pytest.raises(ProfileError, match="not an exported profile"):
        read_profile_file(stranger)


def test_loading_an_unknown_profile_is_refused(tmp_path):
    from lrcompanion.metasearch.gui.profiles import ProfileError, load_profile

    with pytest.raises(ProfileError):
        load_profile("does not exist", directory=tmp_path)


def test_a_profile_without_a_name_is_refused(tmp_path):
    from lrcompanion.metasearch.gui.profiles import ProfileError, SearchProfile, save_profile

    with pytest.raises(ProfileError):
        save_profile(SearchProfile(name=""), directory=tmp_path)


def test_an_empty_filter_is_recognisable_as_empty(filled):
    assert query.Filter().is_empty
    assert not query.Filter(camera="x").is_empty
    assert not query.Filter(has_ai_masks=True).is_empty
    assert not query.Filter(has_masks=True).is_empty
    assert not query.Filter(min_iso=100).is_empty
    assert not query.Filter(only_copies=True).is_empty


def test_the_keyword_list_counts_photographs(filled):
    assert dict(query.keywords(filled)) == {"Urlaub": 2, "Portrait": 1}


# -- value lists, counted under the criteria already set (O-37) ---------------


def _values(index, field, criteria=None, **rest):
    return {value.value: value.count for value in facets.values(index, field, criteria, **rest)}


def test_a_value_list_counts_what_is_there(filled):
    """The plain case: every camera, with how many photographs used it."""
    assert _values(filled, "camera") == {"Canon EOS 70D": 2, "Nikon Z6": 1}


def test_a_value_list_is_counted_under_the_other_criteria(filled):
    """The whole point of the lists: they answer for the search being built.

    Two of the three photographs carry "Urlaub", and both came from the Canon.
    The Nikon is therefore not among the cameras still worth choosing, and
    saying "Nikon Z6 (1)" there would be a promise of a result that is not
    there.
    """
    under_holiday = query.Filter(any_keywords=("Urlaub",))
    assert _values(filled, "camera", under_holiday) == {"Canon EOS 70D": 2}


def test_a_field_does_not_count_itself(filled):
    """A chosen camera must not reduce the camera list to that camera.

    Otherwise every other value reads as nothing and the list can only ever be
    narrowed, never changed -- and the one value left cannot be compared with
    what it was chosen over.
    """
    with_canon = query.Filter(cameras=("Canon EOS 70D",))
    assert _values(filled, "camera", with_canon) == {"Canon EOS 70D": 2, "Nikon Z6": 1}
    # ... while it does count against every *other* list.
    assert _values(filled, "keyword", with_canon) == {"Urlaub": 2, "Portrait": 1}


def test_a_chosen_value_stays_in_the_list_even_at_nothing(filled):
    """Ticking a value must never make it vanish, or it cannot be unticked."""
    impossible = query.Filter(cameras=("Nikon Z6",), any_keywords=("Portrait",))
    offered = _values(filled, "camera", impossible)
    assert offered["Nikon Z6"] == 0
    assert offered["Canon EOS 70D"] == 1


def test_choosing_several_values_means_either_of_them(filled):
    both = query.Filter(cameras=("Canon EOS 70D", "Nikon Z6"))
    assert query.count(filled, both) == 3
    assert query.count(filled, query.Filter(cameras=("Nikon Z6",))) == 1


def test_a_value_list_can_be_narrowed_and_cut_short(filled):
    assert _values(filled, "camera", like="nikon") == {"Nikon Z6": 1}
    assert len(facets.values(filled, "camera", limit=1)) == 1


def test_the_year_comes_from_the_capture_time(filled):
    assert _values(filled, "year") == {"2019": 2, "2020": 1}
    assert query.count(filled, query.Filter(years=("2020",))) == 1


def test_stars_and_colours_include_having_none(filled):
    """ "No stars" and "no colour label" are answers, not missing data.

    Unlike a camera, where an empty value only means Lightroom did not record
    one, and offering it for choosing would be offering a hole.
    """
    assert _values(filled, "rating") == {"0": 2, "4": 1}
    assert query.count(filled, query.Filter(ratings=(0,))) == 2
    assert "" in _values(filled, "color")
    assert "" not in _values(filled, "camera")


def test_the_star_list_is_not_narrowed_by_the_at_least_box_beside_it(filled):
    """Andreas: the star list offered one checkbox.

    With "at least 4 stars" set in the box next to it, every other value had
    been counted away by a criterion about the very field the list is for. The
    list already ignored the stars ticked in it; it has to ignore the box too.
    """
    assert _values(filled, "rating", query.Filter(min_rating=4)) == {"0": 2, "4": 1}


def test_a_typed_camera_does_not_hide_the_other_cameras_from_the_list(filled):
    everything = _values(filled, "camera")
    assert len(everything) > 1
    assert _values(filled, "camera", query.Filter(camera="Canon")) == everything


def test_typed_ranges_do_not_narrow_their_own_band_lists(filled):
    assert _values(filled, "iso", query.Filter(min_iso=100000)) == _values(filled, "iso")
    assert _values(filled, "focal_length", query.Filter(max_focal_length=1)) == _values(
        filled, "focal_length"
    )


def test_every_same_field_rule_names_fields_that_exist():
    """A rule naming a field that is not there would silently do nothing."""
    fills = {entry.fills for entry in facets.FACETS.values()}
    for list_field, others in facets.SAME_FIELD.items():
        assert list_field in fills, list_field
        for name in others:
            assert name in query.Filter._fields, name


def test_a_folder_name_is_a_whole_segment_not_a_fragment(builder, tmp_path):
    """Asking for "RAW" must not also answer with "RAW-Archiv".

    And an underscore in a folder name is a character, not the "any character"
    that SQLite's ``like`` would otherwise read it as.
    """
    builder.add_photo("A.CR2", folder="RAW/")
    builder.add_photo("B.CR2", folder="RAW-Archiv/")
    builder.add_photo("C.CR2", folder="LR_Master/")
    builder.add_photo("D.CR2", folder="LRxMaster/")
    with Index.open(tmp_path / "index.db") as index:
        scan([builder.catalog_path], index)
        offered = _values(index, "folder_part")
        assert offered["RAW"] == 1
        assert offered["RAW-Archiv"] == 1
        assert query.count(index, query.Filter(folder_parts=("RAW",))) == 1
        assert query.count(index, query.Filter(folder_parts=("LR_Master",))) == 1


def test_a_file_name_offers_its_letters_not_its_numbers(builder, tmp_path):
    """``DSC_4711`` is offered as ``DSC``: the digits are what make it unique."""
    builder.add_photo("DSC_4711.CR2")
    builder.add_photo("DSC_4712.CR2")
    builder.add_photo("IMG_0001.CR2")
    with Index.open(tmp_path / "index.db") as index:
        scan([builder.catalog_path], index)
        offered = _values(index, "name_part")
        assert offered == {"DSC": 2, "IMG": 1}
        assert query.count(index, query.Filter(name_parts=("DSC",))) == 2


def test_a_ranged_field_is_offered_in_steps(filled):
    """ISO, focal length and aperture are bands, and the bands are half-open.

    f/2.0 is stored as 2.0 and belongs to the f/2 step, which runs from 1.7 to
    below 2.4 -- a table written in nominal f-numbers would drop the f/1.41
    that Lightroom records for an f/1.4 lens.
    """
    offered = {value.label: value.count for value in facets.values(filled, "iso")}
    assert offered == {"800–1599": 1}
    assert query.count(filled, query.Filter(iso_bands=("800-1600",))) == 1
    assert query.count(filled, query.Filter(iso_bands=("1600-3200",))) == 0
    stops = {value.label: value.count for value in facets.values(filled, "aperture")}
    assert stops == {"f/2": 1}


def test_an_unknown_field_says_what_there_is(filled):
    with pytest.raises(facets.UnknownField) as raised:
        facets.values(filled, "kamera")
    assert "camera" in str(raised.value)


def test_a_filter_survives_being_written_down_and_read_back():
    """Every multi-value field has to come back a tuple, or an ``in`` fails.

    The list of which fields those are used to be written out by hand in two
    places, and a field added to only one of them came back as a list.
    """
    import json

    criteria = query.Filter(
        cameras=("Canon EOS 70D",),
        folder_parts=("RAW",),
        ratings=(0, 4),
        iso_bands=("800-1600",),
    )
    back = query.restore(json.loads(json.dumps(criteria._asdict())))
    assert back == criteria
    for name in query.TUPLE_FIELDS:
        assert isinstance(getattr(back, name), tuple)


# -- AI-based masks (O-36) ----------------------------------------------------


def test_a_scan_records_which_photographs_carry_ai_masks(builder, tmp_path):
    """``hasAIMasks``/``hasMasks`` come straight from Lightroom's own columns.

    No attempt is made to look inside ``.lrcat-data`` itself -- see O-36. The
    catalog already knows, per photograph, whether an AI-based mask (Select
    Sky, Select Subject, Denoise) or any local adjustment mask is present.
    """
    builder.add_photo("A0001.CR2", has_ai_masks=True)
    builder.add_photo("A0002.CR2", has_masks=True)
    builder.add_photo("A0003.CR2")

    index = Index.open(tmp_path / "index.db")
    scan([builder.catalog_path], index)

    rows = {
        row[0]: (row[1], row[2])
        for row in index.db.execute("select base_name, has_ai_masks, has_masks from photos")
    }
    assert rows["A0001"] == (1, 1)  # an AI mask is a mask too
    assert rows["A0002"] == (0, 1)
    assert rows["A0003"] == (0, 0)
    index.close()


def test_searching_by_ai_masks(builder, tmp_path):
    builder.add_photo("A0001.CR2", has_ai_masks=True)
    builder.add_photo("A0002.CR2", has_masks=True)
    builder.add_photo("A0003.CR2")

    index = Index.open(tmp_path / "index.db")
    scan([builder.catalog_path], index)

    assert [h.file_name for h in query.search(index, query.Filter(has_ai_masks=True))] == [
        "A0001.CR2"
    ]
    assert sorted(h.file_name for h in query.search(index, query.Filter(has_masks=True))) == [
        "A0001.CR2",
        "A0002.CR2",
    ]
    index.close()


def test_an_index_file_from_before_r22_gains_the_mask_columns():
    """Opening an older index file must not lose what it already holds.

    ``CREATE TABLE IF NOT EXISTS`` only helps a brand new table; a ``photos``
    table written before these two columns existed has to be migrated by hand.
    """
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "old.db"
        old = sqlite3.connect(str(path))
        old.execute(
            "create table photos (id integer primary key, catalog integer, local_id integer,"
            " uuid text, folder text, base_name text, extension text, capture_time text,"
            " camera text, lens text, iso integer, focal_length real, aperture real,"
            " shutter real, width integer, height integer, file_format text, rating integer,"
            " color_label text, latitude real, longitude real, is_copy integer default 0,"
            " sameness text)"
        )
        old.execute(
            "insert into photos (id, catalog, local_id, base_name) values (1, 1, 1, 'kept')"
        )
        old.execute("create table meta (key text primary key, value text)")
        old.execute("insert into meta (key, value) values ('version', '1')")
        old.commit()
        old.close()

        with Index.open(path) as index:
            row = index.db.execute(
                "select base_name, has_ai_masks, has_masks from photos where id = 1"
            ).fetchone()
            assert tuple(row) == ("kept", 0, 0)


def test_a_catalog_without_the_develop_settings_table_still_scans(builder, tmp_path):
    """Older catalogs may not have this table at all.

    Referencing ``hasAIMasks``/``hasMasks`` unconditionally aborted the whole
    read on such a catalog -- a real regression, found scanning a real, older
    library -- rather than just leaving those two columns at their default.
    """
    builder.add_photo("A0001.CR2")
    con = sqlite3.connect(str(builder.catalog_path))
    con.execute("drop table Adobe_imageDevelopSettings")
    con.commit()
    con.close()

    with Index.open(tmp_path / "index.db") as index:
        outcomes = scan([builder.catalog_path], index)
        assert outcomes[0].state == "read"
        row = index.db.execute("select has_ai_masks, has_masks from photos").fetchone()
        assert tuple(row) == (0, 0)


def test_a_catalog_with_an_older_develop_settings_table_still_scans(builder, tmp_path):
    """The table can also predate the two columns, without being absent."""
    builder.add_photo("A0001.CR2")
    con = sqlite3.connect(str(builder.catalog_path))
    con.execute("drop table Adobe_imageDevelopSettings")
    con.execute(
        "create table Adobe_imageDevelopSettings (id_local integer primary key, image integer)"
    )
    con.commit()
    con.close()

    with Index.open(tmp_path / "index.db") as index:
        outcomes = scan([builder.catalog_path], index)
        assert outcomes[0].state == "read"


# -- sameness ----------------------------------------------------------------


def test_the_same_file_in_two_libraries_is_found(builder, tmp_path):
    second = tmp_path / "other"
    second.mkdir()
    from conftest import CatalogBuilder

    other = CatalogBuilder(second, catalog_name="second.lrcat")
    for catalog in (builder, other):
        file_id = catalog.add_photo("SHARED.CR2", "2019-05-05T10:00:00", camera="Canon EOS 70D")
        catalog.set_size(file_id, 6000, 4000)
    other.close()

    with Index.open(tmp_path / "index.db") as index:
        scan([builder.catalog_path, other.catalog_path], index)
        groups = duplicates.identical(index, across_catalogs_only=True)
        assert len(groups) == 1
        assert groups[0].spans_catalogs
        assert groups[0].wasted == 1


def test_a_virtual_copy_is_not_reported_as_a_duplicate(builder, tmp_path):
    """It shares its file with its master; counting it would report every edit."""
    file_id = builder.add_photo("V0001.CR2", "2019-05-05T10:00:00", virtual_copies=2)
    builder.set_size(file_id, 6000, 4000)
    with Index.open(tmp_path / "index.db") as index:
        scan([builder.catalog_path], index)
        assert duplicates.identical(index) == []


# -- reducing a catalog ------------------------------------------------------


def test_a_reduced_catalog_keeps_only_the_selection(filled, library, tmp_path):
    hits = query.search(filled, query.Filter(keywords=("Portrait",)))
    assert len(hits) == 1
    target = tmp_path / "out"
    results = subset.build(filled, [h.photo_id for h in hits], target)

    assert len(results) == 1
    assert results[0].kept == 1
    assert results[0].removed == 2

    made = sqlite3.connect(str(results[0].target))
    names = [r[0] for r in made.execute("select baseName from AgLibraryFile")]
    made.close()
    assert names == ["A0001"]


def test_reducing_never_writes_to_the_original(filled, library, tmp_path):
    before = Path(library.catalog_path).read_bytes()
    hits = query.search(filled, query.Filter(keywords=("Portrait",)))
    subset.build(filled, [h.photo_id for h in hits], tmp_path / "out")
    assert Path(library.catalog_path).read_bytes() == before


def test_a_reduced_catalog_is_one_file_and_not_three(filled, tmp_path):
    """A stray -wal beside it makes the result look unfinished, and can be."""
    hits = query.search(filled, query.Filter(keywords=("Portrait",)))
    target = tmp_path / "out"
    subset.build(filled, [h.photo_id for h in hits], target)
    # The export marker is not a journal; everything else has to be the one file.
    # The export folder holds the marker and the copies' folder; the copies
    # folder holds the one file, not three.
    assert sorted(p.name for p in target.iterdir()) == [
        subset.EXPORT_MARKER,
        subset.COPIES_FOLDER,
    ]
    copies = target / subset.COPIES_FOLDER
    assert sorted(p.name for p in copies.iterdir()) == ["test-Auswahl.lrcat"]


def test_a_copy_is_named_so_it_cannot_be_taken_for_the_original(filled, tmp_path):
    """They are otherwise identical in name.

    One of them is a whole photographic archive and the other is the handful
    of photographs a search found, and the only thing telling them apart was
    which folder they were in.
    """
    hits = query.search(filled, query.Filter(keywords=("Portrait",)))
    target = tmp_path / "out"
    results = subset.build(filled, [h.photo_id for h in hits], target, suffix="-Auslese")
    assert [r.target.name for r in results] == ["test-Auslese.lrcat"]
    # ... and it can be turned off for somebody who wants the plain name back.
    plain = subset.build(filled, [h.photo_id for h in hits], tmp_path / "plain", suffix="")
    assert [r.target.name for r in plain] == ["test.lrcat"]


def test_reducing_refuses_to_overwrite(filled, tmp_path):
    hits = query.search(filled, query.Filter(keywords=("Portrait",)))
    target = tmp_path / "out"
    subset.build(filled, [h.photo_id for h in hits], target)
    with pytest.raises(subset.SubsetError):
        subset.build(filled, [h.photo_id for h in hits], target)


def test_what_an_export_would_be_called_is_asked_not_guessed(filled, tmp_path):
    """The names come from one place, or the warning and the writer disagree."""
    hits = query.search(filled, query.Filter(keywords=("Portrait",)))
    ids = [h.photo_id for h in hits]
    target = tmp_path / "out"

    steps = subset.planned(filled, ids, target, suffix="-Auslese")
    expected = [step.target for step in steps if step.reachable]
    assert [p.name for p in expected] == ["test-Auslese.lrcat"]

    results = subset.build(filled, ids, target, suffix="-Auslese")
    assert [r.target for r in results] == expected


def test_only_a_name_the_export_would_take_stands_in_the_way(filled, tmp_path):
    """A folder that merely holds something is nobody's business but theirs."""
    hits = query.search(filled, query.Filter(keywords=("Portrait",)))
    ids = [h.photo_id for h in hits]
    target = tmp_path / "out"
    target.mkdir()
    (target / "notes.txt").write_text("unrelated", encoding="utf-8")

    would_write = [s.target for s in subset.planned(filled, ids, target) if s.reachable]
    assert subset.in_the_way(would_write) == []

    subset.build(filled, ids, target)
    assert subset.in_the_way(would_write) == would_write

    # A catalog deleted by hand leaves its blob directory, and the export
    # refuses on that alone -- so it counts as in the way.
    would_write[0].unlink()
    from lrcompanion.metasearch.subset import data_directory

    data_directory(would_write[0]).mkdir(exist_ok=True)
    assert subset.in_the_way(would_write) == would_write


def test_clearing_the_way_takes_the_catalog_and_nothing_else(filled, tmp_path):
    from lrcompanion.metasearch.subset import clear_the_way, data_directory

    hits = query.search(filled, query.Filter(keywords=("Portrait",)))
    ids = [h.photo_id for h in hits]
    target = tmp_path / "out"
    results = subset.build(filled, ids, target)
    catalog = results[0].target
    bystander = target / "somebody-elses.lrcat"
    bystander.write_text("not ours", encoding="utf-8")
    notes = target / "notes.txt"
    notes.write_text("keep me", encoding="utf-8")
    catalog.with_name(catalog.name + "-wal").write_bytes(b"journal")

    clear_the_way(catalog)
    assert not catalog.exists()
    assert not data_directory(catalog).exists()
    assert not catalog.with_name(catalog.name + "-wal").exists()
    assert bystander.exists()
    assert notes.exists()

    # And it is happy to be asked about something that is not there.
    clear_the_way(catalog)


def _previews(catalog, *suffixes):
    made = []
    for suffix in suffixes:
        store = catalog.with_name(catalog.stem + suffix)
        store.mkdir(parents=True)
        (store / "x").write_bytes(b"12345")
        made.append(store)
    return made


def test_lightrooms_previews_are_found_by_name_and_only_for_that_catalog(tmp_path):
    catalog = tmp_path / "lila.lrcat"
    catalog.write_bytes(b"c")
    mine = _previews(catalog, " Previews.lrdata", " Smart Previews.lrdata", " Helper.lrdata")
    _previews(tmp_path / "lila2.lrcat", " Previews.lrdata")
    assert subset.previews_of(catalog) == mine
    assert subset.previews_beside([catalog]) == (mine, 15)

    # The same folder name, but a catalog called "lila Smart" has the claim.
    (tmp_path / "lila Smart.lrcat").write_bytes(b"c")
    assert mine[1] not in subset.previews_of(catalog)

    subset.clear_the_way(catalog, previews=True)
    assert sorted(p.name for p in tmp_path.iterdir()) == [
        "lila Smart Previews.lrdata",
        "lila Smart.lrcat",
        "lila2 Previews.lrdata",
    ]


def test_nothing_is_replaced_while_lightroom_has_one_of_them_open(filled, tmp_path):
    ids = [h.photo_id for h in query.search(filled, query.Filter(keywords=("Portrait",)))]
    target = tmp_path / "out"
    catalog = subset.build(filled, ids, target)[0].target
    (store,) = _previews(catalog, " Previews.lrdata")
    before = catalog.read_bytes()
    catalog.with_name(catalog.name + ".lock").write_bytes(b"")
    with pytest.raises(subset.SubsetError, match="open in Lightroom"):
        subset.clear_the_way(catalog, previews=True)
    with pytest.raises(subset.SubsetError, match="nothing was replaced"):
        subset.build(filled, ids, target, overwrite=True, previews=True)
    assert catalog.read_bytes() == before
    assert store.is_dir()


def test_the_command_line_names_the_previews_and_removes_them_on_request(filled, tmp_path, capsys):
    from lrcompanion.metasearch.main import main

    photo = query.search(filled, query.Filter(keywords=("Portrait",)))[0].photo_id
    target = tmp_path / "again"
    where = ["export", "--index", str(filled.path), "--id", str(photo), "--to", str(target), "-y"]
    assert main(where) == 0
    catalog = target / subset.COPIES_FOLDER / "test-Auswahl.lrcat"
    (store,) = _previews(catalog, " Previews.lrdata")
    capsys.readouterr()

    assert main(where) == 1
    printed = capsys.readouterr().out
    assert store.name in printed and "--overwrite-previews" in printed
    assert main(where + ["--overwrite"]) == 0
    assert store.is_dir()

    lock = catalog.with_name(catalog.name + ".lock")
    lock.write_bytes(b"")
    assert main(where + ["--overwrite", "--overwrite-previews"]) == 1
    assert store.is_dir()
    lock.unlink()
    assert main(where + ["--overwrite", "--overwrite-previews"]) == 0
    assert not store.exists() and catalog.exists()


def test_removing_a_store_survives_an_entry_that_vanishes_under_it(tmp_path, monkeypatch):
    """Andreas's drive is exFAT, and macOS deletes ``._X`` with ``X``.

    ``shutil.rmtree`` lists a directory once and then deletes entry by entry,
    so a companion it listed can be gone by the time it reaches it. Answering
    "Replace" gave him ``FileNotFoundError: '._meta'`` and a half-deleted mask
    store. Simulated here rather than waited for: the filesystem under the
    tests is not exFAT, so the coupling is the thing that has to be faked.
    """
    import os

    from lrcompanion.metasearch.subset import remove_tree

    store = tmp_path / "x.lrcat-data"
    store.mkdir()
    for name in ("meta", "._meta", "000001.blob", "._000001.blob"):
        (store / name).write_bytes(b"x")

    real_unlink = os.unlink

    def coupled(path, *args, **rest):
        """Deleting X takes ._X with it, as the exFAT driver does.

        Through the same ``dir_fd`` rmtree used, because that is how it walks
        a tree -- and the companion has to vanish from the directory rmtree is
        actually working in, not from a remembered one.
        """
        real_unlink(path, *args, **rest)
        name = os.path.basename(str(path))
        if name.startswith("._"):
            return
        companion = os.path.join(os.path.dirname(str(path)), "._" + name)
        try:
            if rest.get("dir_fd") is None:
                real_unlink(companion)
            else:
                real_unlink("._" + name, dir_fd=rest["dir_fd"])
        except FileNotFoundError:
            pass

    monkeypatch.setattr(os, "unlink", coupled)

    # Plain rmtree is what broke, and it has to break here too, or this test
    # is not testing the thing that went wrong.
    import shutil

    plain = tmp_path / "plain.lrcat-data"
    shutil.copytree(str(store), str(plain))
    with pytest.raises(FileNotFoundError):
        shutil.rmtree(str(plain))

    remove_tree(store)
    assert not store.exists()


def test_a_directory_that_really_will_not_go_is_still_an_error(tmp_path, monkeypatch):
    """Tolerating the race must not turn into tolerating a failure."""
    import shutil as real_shutil

    from lrcompanion.metasearch import subset as subset_module

    store = tmp_path / "y.lrcat-data"
    store.mkdir()
    (store / "kept").write_bytes(b"x")
    monkeypatch.setattr(subset_module.shutil, "rmtree", lambda *a, **k: None)
    with pytest.raises(subset.SubsetError, match="could not remove"):
        subset_module.remove_tree(store)
    assert real_shutil is not None


def test_an_export_can_replace_what_is_there_when_told_to(filled, tmp_path):
    hits = query.search(filled, query.Filter(keywords=("Portrait",)))
    ids = [h.photo_id for h in hits]
    target = tmp_path / "out"
    first = subset.build(filled, ids, target)
    with pytest.raises(subset.SubsetError):
        subset.build(filled, ids, target)

    again = subset.build(filled, ids, target, overwrite=True)
    assert [r.target for r in again] == [r.target for r in first]
    assert again[0].kept == first[0].kept


def test_a_library_a_scan_would_reach_through_its_own_export_is_left_alone(filled, tmp_path):
    """Andreas's 83 lila photographs came back as 164.

    His scan root is the whole drive, and the export folder is on it -- so the
    reduced copies were read in as libraries of their own, every photograph in
    them counted a second time, and the next export then tried to reduce its
    own output back into the folder it was in. The folder says what it is now,
    and the scan walks past it.
    """
    from lrcompanion.metasearch.scan import find_catalogs
    from lrcompanion.metasearch.subset import EXPORT_MARKER, is_export_folder

    hits = query.search(filled, query.Filter(keywords=("Portrait",)))
    target = tmp_path / "out"
    subset.build(filled, [h.photo_id for h in hits], target)

    assert (target / EXPORT_MARKER).is_file()
    assert is_export_folder(target)
    assert find_catalogs([target]) == []

    # Delete the marker and it is an ordinary folder again, which is the right
    # way round: the tool never decides a folder is off limits for ever.
    (target / EXPORT_MARKER).unlink()
    assert [p.name for p in find_catalogs([target])] == ["test-Auswahl.lrcat"]


def test_the_copies_go_into_a_folder_of_their_own(filled, tmp_path):
    """Andreas: the merged catalog, its mask list and four copies with four data
    folders side by side was a mess. The copies go one level down now."""
    hits = query.search(filled, query.Filter(keywords=("Portrait",)))
    target = tmp_path / "out"
    results = subset.build(filled, [h.photo_id for h in hits], target)
    assert [r.target.parent for r in results] == [target / subset.COPIES_FOLDER]
    assert (target / subset.EXPORT_MARKER).is_file()


def test_a_copy_in_that_folder_is_still_known_as_export_output(filled, tmp_path):
    """The marker is one level up from the copies; asking the copy's own folder
    would no longer find it."""
    from lrcompanion.metasearch.scan import find_catalogs

    hits = query.search(filled, query.Filter(keywords=("Portrait",)))
    target = tmp_path / "out"
    copy = subset.build(filled, [h.photo_id for h in hits], target)[0].target
    assert subset.inside_export_folder(copy.parent)
    assert not subset.is_export_folder(copy.parent)
    # Walked past, and not let in when named outright either.
    assert all(subset.COPIES_FOLDER not in str(p) for p in find_catalogs([tmp_path]))
    assert find_catalogs([copy]) == []


def test_folders_can_be_excluded_by_path_and_by_pattern(tmp_path):
    from lrcompanion.metasearch.scan import find_catalogs

    for folder in ("keep", "_TEST", "Archiv-Auswahl"):
        (tmp_path / folder).mkdir()
        (tmp_path / folder / "Lib.lrcat").write_bytes(b"")

    assert len(find_catalogs([tmp_path])) == 3
    assert len(find_catalogs([tmp_path], [str(tmp_path / "_TEST")])) == 2
    assert len(find_catalogs([tmp_path], ["_TEST", "*-Auswahl"])) == 1
    assert find_catalogs([tmp_path], ["*"]) == []


def test_an_export_never_reduces_a_library_out_of_its_own_target(filled, tmp_path):
    """Which is how a run came to delete the file it was about to read.

    With "Replace" the target of one library was the source of another, and
    the second one found its own catalog gone: "unable to open database file".
    """
    hits = query.search(filled, query.Filter(keywords=("Portrait",)))
    ids = [h.photo_id for h in hits]
    target = tmp_path / "out"
    subset.build(filled, ids, target)

    # Read the copy in as a library of its own, as an older index would hold it.
    (target / subset.EXPORT_MARKER).unlink()
    from lrcompanion.metasearch.scan import scan as read_in

    read_in([target], filled)
    # A *reduced* copy is usually not recognised as a copy of its source: the
    # fingerprint is a sample of the oldest photographs, and a reduction that
    # kept twenty out of six thousand overlaps it hardly at all. That is why
    # Andreas's export copies came into the index as libraries in their own
    # right, and why 83 photographs came back as 164. Here the library is
    # small enough to still be recognised, so the search is asked for both.
    again = query.search(filled, query.Filter(keywords=("Portrait",), include_superseded=True))
    assert len(again) > len(hits)

    steps = subset.planned(filled, [h.photo_id for h in again], target)
    inside = [s for s in steps if not s.reachable]
    assert inside and all(s.why == "inside_the_target" for s in inside)
    assert all(s.target == subset.NOWHERE for s in inside)

    results = subset.build(filled, [h.photo_id for h in again], target, overwrite=True)
    skipped = [r for r in results if not r.written]
    assert skipped and skipped[0].skipped == "inside_the_target"
    # And what was skipped never reaches a merge as a path. It used to arrive
    # as Path(""), which is Path("."), which is truthy and exists.
    assert all(r.target == subset.NOWHERE for r in skipped)


def test_nothing_written_is_never_the_working_directory(filled, tmp_path):
    """``Path("")`` is ``Path(".")``: truthy, existing, and a database to open.

    Every ``if str(result.target)`` let a skipped library through, and the
    merge was handed the working directory -- "unable to open database file".
    """
    from pathlib import Path as P

    assert subset.NOWHERE != P("")
    assert str(P("")) == "."
    assert not subset.NOWHERE.exists()
    assert subset.in_the_way([subset.NOWHERE]) == []


def test_export_copies_already_in_the_index_can_be_found_and_forgotten(filled, tmp_path):
    from lrcompanion.metasearch.scan import exports_in_the_index, forget
    from lrcompanion.metasearch.scan import scan as read_in

    hits = query.search(filled, query.Filter(keywords=("Portrait",)))
    target = tmp_path / "out"
    subset.build(filled, [h.photo_id for h in hits], target)
    (target / subset.EXPORT_MARKER).unlink()
    read_in([target], filled)
    subset.mark_as_export(target)

    found = exports_in_the_index(filled)
    assert [c.name for c in found] == ["test-Auswahl"]
    assert forget(filled, found) == 1
    assert exports_in_the_index(filled) == []
    # The file itself is untouched; only the index forgot it.
    assert (target / subset.COPIES_FOLDER / "test-Auswahl.lrcat").is_file()


# -- drives ------------------------------------------------------------------


def test_a_drive_that_came_back_somewhere_else_is_found_again(builder, tmp_path):
    """macOS mounts a second disk of the same name at "… 1", and everything
    on it looked gone.

    The index had all it needed: the drive's own id, and each catalog's path
    *below* the mount point, stored for exactly this and used for nothing.
    """
    from lrcompanion.metasearch.drives import mend, survey
    from lrcompanion.metasearch.scan import known_catalogs
    from lrcompanion.metasearch.volumes import Volume

    builder.add_photo("A0001.CR2", "2019-01-03T10:00:00")
    here_now = Path(builder.catalog_path).parent
    with Index.open(tmp_path / "i.db") as index:
        scan([builder.catalog_path], index)
        row = index.volumes()[0]

        # Written down as if the drive had been read while mounted one place
        # to the side. Everything under tmp_path is on the same mount here, so
        # the move is set up rather than staged.
        index.db.execute("update volumes set mount = ?", (str(here_now) + " 1",))
        index.db.execute(
            "update catalogs set relative_path = ?, full_path = ?",
            ("test.lrcat", str(here_now) + " 1/test.lrcat"),
        )
        index.db.commit()
        assert known_catalogs(index) == ([], list(index.catalogs()))

        back = Volume(row.identity, row.kind, row.label, str(here_now), "exfat", 0)
        found = survey(index, [back])
        assert len(found.moved) == 1
        assert found.moved[0].remounted
        assert mend(index, found.moved) == 1

        reachable, gone = known_catalogs(index)
        assert (len(reachable), len(gone)) == (1, 0)
        assert index.db.execute("select full_path from catalogs").fetchone()[0] == str(
            here_now / "test.lrcat"
        )


def test_mending_only_believes_a_file_that_is_really_there(builder, tmp_path):
    """Arithmetic is not evidence. A path that leads nowhere is left alone."""
    from lrcompanion.metasearch.drives import Moved, mend
    from lrcompanion.metasearch.volumes import Volume

    builder.add_photo("A0001.CR2", "2019-01-03T10:00:00")
    with Index.open(tmp_path / "i.db") as index:
        scan([builder.catalog_path], index)
        row = index.volumes()[0]
        before = index.db.execute("select full_path from catalogs").fetchone()[0]
        nowhere = Volume(row.identity, row.kind, row.label, str(tmp_path / "gone"), "exfat", 0)
        assert mend(index, [Moved(row, nowhere)]) == 0
        assert index.db.execute("select full_path from catalogs").fetchone()[0] == before


def test_a_renamed_drive_keeps_its_libraries(builder, tmp_path):
    """The name is not the identity -- that was the point of the UUID."""
    from lrcompanion.metasearch.drives import mend, survey
    from lrcompanion.metasearch.volumes import Volume

    builder.add_photo("A0001.CR2", "2019-01-03T10:00:00")
    with Index.open(tmp_path / "i.db") as index:
        scan([builder.catalog_path], index)
        row = index.volumes()[0]
        renamed = Volume(row.identity, row.kind, "Neuer Name", row.mount, "exfat", 0)
        found = survey(index, [renamed])
        assert len(found.moved) == 1
        assert found.moved[0].renamed and not found.moved[0].remounted
        mend(index, found.moved)
        assert index.volumes()[0].label == "Neuer Name"
        assert len(list(index.volumes())) == 1


def test_a_drive_nobody_has_read_is_reported_and_one_in_a_cupboard_too(builder, tmp_path):
    from lrcompanion.metasearch.drives import survey
    from lrcompanion.metasearch.volumes import Volume

    builder.add_photo("A0001.CR2", "2019-01-03T10:00:00")
    with Index.open(tmp_path / "i.db") as index:
        scan([builder.catalog_path], index)
        known = index.volumes()[0]

        stranger = Volume("no-such-id", "uuid", "Neue Platte", "/Volumes/Neu", "exfat", 0)
        found = survey(index, [stranger])
        assert [v.label for v in found.unknown] == ["Neue Platte"]
        # The known drive is not attached in this survey, which is not a fault.
        assert [v.identity for v in found.absent] == [known.identity]
        assert found.worth_saying


def test_the_boot_volume_is_not_offered_as_a_new_drive(builder, tmp_path):
    """Offering to read in somebody's whole home disk on every start is noise."""
    import platform

    from lrcompanion.metasearch.drives import is_boot, survey
    from lrcompanion.metasearch.volumes import Volume

    root = "C:\\" if platform.system() == "Windows" else "/"
    boot = Volume("boot-id", "uuid", "Macintosh HD", root, "apfs", 0)
    assert is_boot(boot)
    builder.add_photo("A0001.CR2", "2019-01-03T10:00:00")
    with Index.open(tmp_path / "i.db") as index:
        scan([builder.catalog_path], index)
        assert survey(index, [boot]).unknown == ()


def test_the_command_line_says_what_is_attached(builder, tmp_path, capsys):
    from lrcompanion.metasearch.main import main

    index_path = tmp_path / "i.db"
    with Index.open(index_path) as index:
        scan([builder.catalog_path], index)
    capsys.readouterr()
    assert main(["drives", "--index", str(index_path)]) == 0
    assert capsys.readouterr().out.strip()


def test_a_drive_is_identified_by_something_other_than_its_name(tmp_path):
    volume = describe(tmp_path)
    assert volume.identity
    assert volume.kind in (BY_UUID, BY_FINGERPRINT)
    # Whatever it is, it must not simply be the label.
    assert volume.identity != volume.label


def test_finding_catalogs_ignores_appledouble_companions(tmp_path):
    (tmp_path / "real.lrcat").write_bytes(b"")
    (tmp_path / "._real.lrcat").write_bytes(b"")
    found = find_catalogs([tmp_path])
    assert [p.name for p in found] == ["real.lrcat"]


# -- the companion directory -------------------------------------------------


def test_a_reduced_catalog_takes_the_data_directory_with_it(filled, library, tmp_path):
    """Reported from Lightroom: "<name>.lrcat-data could not be opened".

    Lightroom Classic 11 and later keeps a directory of blobs beside the
    catalog -- masking data among them. The first cut of the export copied the
    .lrcat and its write-ahead log and left that behind, and Lightroom refused
    the result. It is not optional, and it cannot be reduced: the store is
    keyed by things this tool has no business guessing at.
    """
    from lrcompanion.metasearch.subset import data_directory

    source_data = data_directory(Path(library.catalog_path))
    source_data.mkdir()
    (source_data / "000001.blob").write_bytes(b"pretend this is a mask")

    hits = query.search(filled, query.Filter(keywords=("Portrait",)))
    results = subset.build(filled, [h.photo_id for h in hits], tmp_path / "out")

    made = data_directory(results[0].target)
    assert made.is_dir(), "the .lrcat-data directory did not come along"
    assert (made / "000001.blob").read_bytes() == b"pretend this is a mask"
    assert results[0].data_bytes > 0


def test_the_data_directory_can_be_left_behind_deliberately(filled, library, tmp_path):
    """Half a gigabyte for seven photographs is a choice somebody may not want."""
    from lrcompanion.metasearch.subset import data_directory

    source_data = data_directory(Path(library.catalog_path))
    source_data.mkdir()
    (source_data / "000001.blob").write_bytes(b"x" * 1024)

    hits = query.search(filled, query.Filter(keywords=("Portrait",)))
    results = subset.build(filled, [h.photo_id for h in hits], tmp_path / "out", with_data=False)
    assert not data_directory(results[0].target).exists()
    assert results[0].data_bytes == 0


def test_a_catalog_without_a_data_directory_still_reduces(filled, tmp_path):
    """Older catalogs have none, and that is not an error."""
    hits = query.search(filled, query.Filter(keywords=("Portrait",)))
    results = subset.build(filled, [h.photo_id for h in hits], tmp_path / "out")
    assert results[0].kept == 1
    assert results[0].data_bytes == 0


def test_a_failed_reduction_leaves_no_data_directory_behind(filled, library, tmp_path):
    """The half-made copy is cleared away, blobs included."""
    from lrcompanion.metasearch import subset as subset_module
    from lrcompanion.metasearch.subset import data_directory

    source_data = data_directory(Path(library.catalog_path))
    source_data.mkdir()
    (source_data / "000001.blob").write_bytes(b"x")

    hits = query.search(filled, query.Filter(keywords=("Portrait",)))
    original = subset_module._tables_referring_to_images

    def explode(_db):
        raise RuntimeError("pretend the schema surprised us")

    subset_module._tables_referring_to_images = explode
    try:
        with pytest.raises(subset.SubsetError):
            subset.build(filled, [h.photo_id for h in hits], tmp_path / "out")
    finally:
        subset_module._tables_referring_to_images = original
    # The marker saying "this is an export folder" is written before the first
    # copy, so an interrupted run still leaves a folder a scan walks past.
    left = sorted(p.name for p in (tmp_path / "out").iterdir())
    assert left in ([subset.EXPORT_MARKER], [subset.EXPORT_MARKER, subset.COPIES_FOLDER])
    copies = tmp_path / "out" / subset.COPIES_FOLDER
    assert not copies.exists() or list(copies.iterdir()) == []


def test_the_scan_does_not_walk_into_the_blob_directory(tmp_path):
    """It holds hundreds of megabytes and not one catalog."""
    library = tmp_path / "Lib.lrcat"
    library.write_bytes(b"")
    blobs = tmp_path / "Lib.lrcat-data"
    blobs.mkdir()
    (blobs / "stray.lrcat").write_bytes(b"")
    assert [p.name for p in find_catalogs([tmp_path])] == ["Lib.lrcat"]


def test_the_export_command_runs_end_to_end(filled, library, tmp_path, monkeypatch, capsys):
    """Through the command line, not around it.

    The size report was written with one `..` too many and reached Lightroom
    users before any test: every unit test called the library directly, so the
    command's own path had never once been walked.
    """
    from lrcompanion.metasearch.main import main
    from lrcompanion.metasearch.subset import data_directory

    source_data = data_directory(Path(library.catalog_path))
    source_data.mkdir()
    (source_data / "000001.blob").write_bytes(b"x" * 2048)

    target = tmp_path / "exported"
    code = main(
        [
            "export",
            "--index",
            str(filled.path),
            "--keyword",
            "Portrait",
            "--to",
            str(target),
            "--yes",
        ]
    )
    assert code == 0
    printed = capsys.readouterr().out
    assert ".lrcat-data" in printed, printed
    assert data_directory(next((target / subset.COPIES_FOLDER).glob("*.lrcat"))).is_dir()


# -- pointing a copy at the photographs --------------------------------------


def _move_the_photographs(builder, tmp_path):
    """Make the catalog name a drive that no longer exists, as real ones do.

    A renamed or replaced drive changes the *front* of the path; the folders
    below it keep their names, which is the whole reason the real location can
    be found again.
    """
    import sqlite3 as sql

    catalog = Path(builder.catalog_path)
    db = sql.connect(str(catalog))
    stated = db.execute("select absolutePath from AgLibraryRootFolder").fetchone()[0]
    leaf = Path(stated.rstrip("/")).name
    db.execute(
        "update AgLibraryRootFolder set absolutePath = ?",
        (str(tmp_path / "Foto_extern" / leaf) + "/",),
    )
    db.commit()
    db.close()
    return stated


def test_a_copy_is_pointed_at_where_the_photographs_really_are(filled, library, tmp_path):
    """Reported from Lightroom: the catalog opened, the photographs were gone.

    A catalog stores an absolute path, drives get renamed, and the catalog does
    not notice. Carried faithfully into an export that is not a nuisance but a
    dead end.
    """
    _move_the_photographs(library, tmp_path)
    hits = query.search(filled, query.Filter(keywords=("Urlaub",)))
    results = subset.build(filled, [h.photo_id for h in hits], tmp_path / "out")

    assert results[0].relinked, "the copy was left pointing at a drive that is gone"
    was, now = results[0].relinked[0]
    assert "Foto_extern" in was
    assert Path(now).is_dir()

    made = sqlite3.connect(str(results[0].target))
    root = made.execute("select absolutePath from AgLibraryRootFolder").fetchone()[0]
    made.close()
    assert root.endswith(os.sep), "Lightroom needs the trailing separator"
    assert Path(root).is_dir()


def test_nothing_is_repointed_without_proof(library, tmp_path, filled):
    """A candidate counts only when the catalog's folders are really in it.

    Repointing to somewhere merely plausible would be guessing about where
    somebody's photographs are, which is not this tool's business.
    """
    from lrcompanion.metasearch.relink import find_root

    empty = tmp_path / "looks-right"
    (empty / "Foto_extern").mkdir(parents=True)
    assert find_root("/Volumes/Gone/lib/", empty / "Foto_extern", ["A0001.CR2"]) is None


def test_a_catalog_that_is_already_right_is_left_alone(filled, tmp_path):
    hits = query.search(filled, query.Filter(keywords=("Urlaub",)))
    results = subset.build(filled, [h.photo_id for h in hits], tmp_path / "out")
    assert results[0].relinked == ()


def test_repointing_can_be_declined(filled, library, tmp_path):
    _move_the_photographs(library, tmp_path)
    hits = query.search(filled, query.Filter(keywords=("Urlaub",)))
    results = subset.build(filled, [h.photo_id for h in hits], tmp_path / "out", repoint=False)
    assert results[0].relinked == ()


def test_reachability_is_judged_by_the_folder_not_the_catalog_drive(library, tmp_path):
    """The catalog's own drive being attached says nothing about the photographs.

    The first cut marked a hit as reachable when the drive holding the catalog
    was mounted -- which for a library whose volume was renamed is exactly when
    the answer is wrong.
    """
    _move_the_photographs(library, tmp_path)
    with Index.open(tmp_path / "second.db") as index:
        scan([library.catalog_path], index)
        hits = query.search(index, query.Filter(keywords=("Urlaub",)))
        assert hits
        assert all(not hit.reachable for hit in hits)


def test_the_folder_tree_survives_the_reduction(filled, library, tmp_path):
    """Every folder row of the original is still there, the root's included.

    Two rounds of "Lightroom cannot find the photographs" came from tidying
    these away. A catalog carries a row for the root folder itself -- empty
    pathFromRoot, no files in it -- and pruning folders with no files took it.
    An empty folder is untidy; a tree without its root is broken.
    """
    import sqlite3 as sql

    before = sql.connect(str(library.catalog_path))
    original = sorted(r[0] for r in before.execute("select id_local from AgLibraryFolder"))
    roots = before.execute("select count(*) from AgLibraryRootFolder").fetchone()[0]
    before.close()

    hits = query.search(filled, query.Filter(keywords=("Portrait",)))
    results = subset.build(filled, [h.photo_id for h in hits], tmp_path / "out")

    after = sql.connect(str(results[0].target))
    kept = sorted(r[0] for r in after.execute("select id_local from AgLibraryFolder"))
    kept_roots = after.execute("select count(*) from AgLibraryRootFolder").fetchone()[0]
    after.close()

    assert kept == original, "folder rows went missing"
    assert kept_roots == roots


# -- curation: marks, saved filters, groups ----------------------------------


def _photo_id(index, base_name: str) -> int:
    return int(
        index.db.execute("select id from photos where base_name = ?", (base_name,)).fetchone()[0]
    )


def test_a_mark_can_be_attached_and_removed(filled):
    photo = _photo_id(filled, "A0001")
    added = curation.mark(filled, [photo], "pick")
    assert added == 1
    assert curation.marks_of(filled, photo) == ("pick",)
    # Attaching the same label twice is not two marks.
    assert curation.mark(filled, [photo], "pick") == 0
    assert curation.labels(filled) == [("pick", 1)]

    removed = curation.unmark(filled, [photo], "pick")
    assert removed == 1
    assert curation.marks_of(filled, photo) == ()


def test_a_mark_is_a_search_criterion(filled):
    first = _photo_id(filled, "A0001")
    curation.mark(filled, [first], "pick")
    hits = query.search(filled, query.Filter(marks=("pick",)))
    assert [h.file_name for h in hits] == ["A0001.CR2"]


def test_a_filter_set_round_trips_through_json(filled):
    criteria = query.Filter(keywords=("Urlaub",), min_rating=4)
    curation.save_filter_set(filled, "starred holidays", criteria)
    saved = curation.load_filter_set(filled, "starred holidays")
    assert saved.filter == criteria


def test_a_filter_set_is_not_overwritten_by_accident(filled):
    curation.save_filter_set(filled, "mine", query.Filter(camera="Canon"))
    with pytest.raises(curation.CurationError):
        curation.save_filter_set(filled, "mine", query.Filter(camera="Nikon"))
    curation.save_filter_set(filled, "mine", query.Filter(camera="Nikon"), overwrite=True)
    assert curation.load_filter_set(filled, "mine").filter.camera == "Nikon"


def test_a_saved_filter_set_can_be_deleted(filled):
    curation.save_filter_set(filled, "temp", query.Filter(camera="Canon"))
    curation.delete_filter_set(filled, "temp")
    assert curation.list_filter_sets(filled) == []
    with pytest.raises(curation.CurationError):
        curation.delete_filter_set(filled, "temp")


def test_a_group_collects_photos_from_anywhere_in_the_index(filled):
    first = _photo_id(filled, "A0001")
    third = _photo_id(filled, "B0001")
    curation.add_to_group(filled, "favourites", [first, third])
    groups = curation.list_groups(filled)
    assert [(g.name, g.photos) for g in groups] == [("favourites", 2)]
    assert sorted(curation.group_members(filled, "favourites")) == sorted([first, third])

    curation.remove_from_group(filled, "favourites", [first])
    assert curation.group_members(filled, "favourites") == [third]


def test_by_ids_returns_rows_in_the_order_asked(filled):
    first = _photo_id(filled, "A0001")
    second = _photo_id(filled, "A0002")
    hits = query.by_ids(filled, [second, first])
    assert [h.photo_id for h in hits] == [second, first]


# -- curation through the command line ---------------------------------------


def test_marking_through_the_command_line(filled, capsys):
    from lrcompanion.metasearch.main import main

    code = main(["mark", "--index", str(filled.path), "--label", "pick", "--keyword", "Urlaub"])
    assert code == 0
    assert "2 of 2" in capsys.readouterr().out

    code = main(["marks", "--index", str(filled.path)])
    assert code == 0
    assert "pick" in capsys.readouterr().out


def test_finding_ai_masked_photographs_through_the_command_line(builder, tmp_path, capsys):
    from lrcompanion.metasearch.main import main

    builder.add_photo("A0001.CR2", has_ai_masks=True)
    builder.add_photo("A0002.CR2")

    index_path = tmp_path / "index.db"
    assert main(["scan", str(builder.catalog_path), "--index", str(index_path)]) == 0
    capsys.readouterr()

    assert main(["find", "--index", str(index_path), "--has-ai-masks"]) == 0
    printed = capsys.readouterr().out
    assert "A0001.CR2" in printed and "A0002.CR2" not in printed

    assert main(["status", "--index", str(index_path)]) == 0
    assert "1" in capsys.readouterr().out


def test_a_copy_left_behind_does_not_raise_the_version_warning(builder, tmp_path, capsys):
    """Lightroom keeps the old file when it upgrades a library.

    The index knows that file as a copy and leaves it out of the list, so a
    warning about it contradicts everything printed below it.
    """
    from lrcompanion.metasearch.main import main

    builder.add_photo("A0001.CR2")
    index_path = tmp_path / "index.db"
    status = ["status", "--index", str(index_path), "--lang", "en"]
    assert main(["scan", str(builder.catalog_path), "--index", str(index_path)]) == 0
    with Index.open(index_path) as index:
        index.db.execute("update catalogs set schema_version = '1504001'")
        index.db.execute(
            "insert into catalogs (volume, relative_path, full_path, name, schema_version,"
            " last_read, superseded_by) select volume, 'old/' || relative_path,"
            " 'old/' || full_path, name, '1500000', last_read, id from catalogs"
        )
        index.db.commit()
    capsys.readouterr()

    warning = "not all of these were written by the same Lightroom version"
    assert main(status) == 0
    assert warning not in capsys.readouterr().out
    # Listed, the copy is part of what the reader sees, and the warning is true.
    assert main([*status, "--all"]) == 0
    assert warning in capsys.readouterr().out
    # And two current libraries that differ are what it was written for.
    with Index.open(index_path) as index:
        index.db.execute("update catalogs set superseded_by = null")
        index.db.commit()
    assert main(status) == 0
    assert warning in capsys.readouterr().out


def test_finding_by_iso_focal_length_and_copies_through_the_command_line(builder, tmp_path, capsys):
    from lrcompanion.metasearch.main import main

    telephoto = builder.add_photo("A0001.CR2", virtual_copies=1)
    builder.set_exif(telephoto, isoSpeedRating=3200, focalLength=200)
    wide = builder.add_photo("A0002.CR2")
    builder.set_exif(wide, isoSpeedRating=100, focalLength=24)

    index_path = tmp_path / "index.db"
    assert main(["scan", str(builder.catalog_path), "--index", str(index_path)]) == 0
    capsys.readouterr()

    assert main(["find", "--index", str(index_path), "--min-iso", "1000"]) == 0
    printed = capsys.readouterr().out
    assert "A0001.CR2" in printed and "A0002.CR2" not in printed

    assert main(["find", "--index", str(index_path), "--max-focal", "50"]) == 0
    printed = capsys.readouterr().out
    assert "A0002.CR2" in printed and "A0001.CR2" not in printed

    assert main(["find", "--index", str(index_path), "--only-copies"]) == 0
    printed = capsys.readouterr().out
    assert "1 match" in printed


def test_saving_and_loading_a_filter_set_through_the_command_line(filled, capsys):
    from lrcompanion.metasearch.main import main

    assert main(["set-save", "--index", str(filled.path), "holidays", "--keyword", "Urlaub"]) == 0
    capsys.readouterr()

    assert main(["find", "--index", str(filled.path), "--set", "holidays"]) == 0
    printed = capsys.readouterr().out
    assert "A0001.CR2" in printed and "A0002.CR2" in printed

    assert main(["set-list", "--index", str(filled.path)]) == 0
    assert "holidays" in capsys.readouterr().out


def test_grouping_through_the_command_line(filled, capsys):
    from lrcompanion.metasearch.main import main

    assert (
        main(["group-add", "--index", str(filled.path), "favourites", "--keyword", "Portrait"]) == 0
    )
    capsys.readouterr()

    assert main(["group-show", "--index", str(filled.path), "favourites"]) == 0
    assert "A0001.CR2" in capsys.readouterr().out

    assert main(["group-list", "--index", str(filled.path)]) == 0
    assert "favourites" in capsys.readouterr().out


def test_finding_and_exporting_a_named_group(filled, tmp_path, capsys):
    """The dedicated route from a curated selection to a new library.

    ``--group`` is not a ``Filter`` field -- membership is not a catalog
    column to match against -- so it is resolved the same way ``--id`` is,
    through ``selected_ids()``.
    """
    from lrcompanion.metasearch.main import main

    assert (
        main(["group-add", "--index", str(filled.path), "favourites", "--keyword", "Portrait"]) == 0
    )
    capsys.readouterr()

    assert main(["find", "--index", str(filled.path), "--group", "favourites"]) == 0
    assert "A0001.CR2" in capsys.readouterr().out

    target = tmp_path / "out"
    code = main(
        [
            "export",
            "--index",
            str(filled.path),
            "--group",
            "favourites",
            "--to",
            str(target),
            "-y",
        ]
    )
    assert code == 0
    assert any(target.iterdir())


def test_finding_and_exporting_explicit_ids(filled, tmp_path, capsys):
    """``--id`` reaches ``find``/``export`` too, not only ``mark``/``group-add``."""
    from lrcompanion.metasearch.main import main

    hits = query.search(filled, query.Filter(keywords=("Portrait",)))
    photo_id = hits[0].photo_id
    capsys.readouterr()

    assert main(["find", "--index", str(filled.path), "--id", str(photo_id)]) == 0
    assert "A0001.CR2" in capsys.readouterr().out

    target = tmp_path / "out-ids"
    code = main(
        ["export", "--index", str(filled.path), "--id", str(photo_id), "--to", str(target), "-y"]
    )
    assert code == 0
    assert any(target.iterdir())


def test_the_command_line_names_what_is_in_the_way_and_offers_the_way_out(filled, tmp_path, capsys):
    """Refusing is right; refusing without saying which files is not."""
    from lrcompanion.metasearch.main import main

    hits = query.search(filled, query.Filter(keywords=("Portrait",)))
    photo_id = hits[0].photo_id
    target = tmp_path / "again"
    where = ["export", "--index", str(filled.path), "--id", str(photo_id), "--to", str(target)]

    assert main(where + ["-y"]) == 0
    capsys.readouterr()

    assert main(where + ["-y"]) == 1
    printed = capsys.readouterr().out
    assert "test-Auswahl.lrcat" in printed
    assert "--overwrite" in printed

    assert main(where + ["-y", "--overwrite"]) == 0
    assert (target / subset.COPIES_FOLDER / "test-Auswahl.lrcat").exists()


def test_an_unrelated_file_in_the_folder_does_not_stop_the_command_line(filled, tmp_path, capsys):
    from lrcompanion.metasearch.main import main

    hits = query.search(filled, query.Filter(keywords=("Portrait",)))
    target = tmp_path / "busy"
    target.mkdir()
    (target / "notes.txt").write_text("unrelated", encoding="utf-8")
    code = main(
        [
            "export",
            "--index",
            str(filled.path),
            "--id",
            str(hits[0].photo_id),
            "--to",
            str(target),
            "-y",
        ]
    )
    assert code == 0
    assert (target / "notes.txt").exists()


def test_the_command_line_forgets_libraries_and_finds_the_export_copies(filled, tmp_path, capsys):
    from lrcompanion.metasearch.main import main
    from lrcompanion.metasearch.scan import scan as read_in

    hits = query.search(filled, query.Filter(keywords=("Portrait",)))
    target = tmp_path / "out"
    subset.build(filled, [h.photo_id for h in hits], target)
    (target / subset.EXPORT_MARKER).unlink()
    read_in([target], filled)
    subset.mark_as_export(target)
    filled.db.commit()
    capsys.readouterr()

    assert main(["forget", "--index", str(filled.path), "--exports", "-y"]) == 0
    printed = capsys.readouterr().out
    assert "test-Auswahl" in printed
    assert (target / subset.COPIES_FOLDER / "test-Auswahl.lrcat").is_file()

    assert main(["forget", "--index", str(filled.path), "nope", "-y"]) == 1
    assert "nope" in capsys.readouterr().out

    assert main(["forget", "--index", str(filled.path), "-y"]) == 2


def test_the_command_line_can_walk_past_a_folder(filled, tmp_path, capsys):
    from lrcompanion.metasearch.main import main

    skip = tmp_path / "_TEST"
    skip.mkdir()
    (skip / "Whatever.lrcat").write_bytes(b"")
    capsys.readouterr()

    assert (
        main(["scan", "--index", str(tmp_path / "i.db"), str(tmp_path), "--exclude", "_TEST"]) == 0
    )
    assert "Whatever" not in capsys.readouterr().out


# -- the same lists from the command line ------------------------------------


def test_the_command_line_lists_a_field(filled, capsys):
    from lrcompanion.metasearch.main import main

    assert main(["values", "camera", "--index", str(filled.path)]) == 0
    printed = capsys.readouterr().out
    assert "Canon EOS 70D" in printed and "Nikon Z6" in printed


def test_the_command_line_counts_a_list_under_the_criteria_given(filled, capsys):
    """``lrms values`` is the same answer the window's "…" button shows."""
    from lrcompanion.metasearch.main import main

    assert main(["values", "camera", "--index", str(filled.path), "--is", "year=2020"]) == 0
    printed = capsys.readouterr().out
    assert "Nikon Z6" in printed
    assert "Canon EOS 70D" not in printed


def test_a_picked_value_narrows_a_search(filled, capsys):
    from lrcompanion.metasearch.main import main

    assert main(["find", "--index", str(filled.path), "--is", "camera=Nikon Z6"]) == 0
    printed = capsys.readouterr().out
    assert "B0001.CR2" in printed
    assert "A0001.CR2" not in printed


def test_the_same_field_twice_means_either_of_them(filled, capsys):
    from lrcompanion.metasearch.main import main

    assert (
        main(
            [
                "find",
                "--index",
                str(filled.path),
                "--is",
                "camera=Nikon Z6",
                "--is",
                "camera=Canon EOS 70D",
            ]
        )
        == 0
    )
    printed = capsys.readouterr().out
    assert "B0001.CR2" in printed and "A0001.CR2" in printed


def test_a_mistyped_field_is_a_usage_mistake_not_a_traceback(filled, capsys):
    from lrcompanion.metasearch.main import main

    assert main(["find", "--index", str(filled.path), "--is", "kamera=x"]) == 2
    assert "camera" in capsys.readouterr().out


def test_asking_for_values_without_a_field_names_them(filled, capsys):
    from lrcompanion.metasearch.main import main

    assert main(["values", "--index", str(filled.path)]) == 2
    printed = capsys.readouterr().out
    assert "folder_part" in printed and "aperture" in printed


# -- what only the catalog knows: flags, edits, the keyword tree (O-38) ------


@pytest.fixture
def decided(builder, tmp_path):
    """A library where Lightroom's own decisions have been made."""
    nature = builder.add_keyword("Nature")
    animals = builder.add_keyword("Animals", parent=nature)
    bird = builder.add_keyword("Bird", parent=animals)
    kept = builder.add_photo("A0001.CR2", pick=1, edited=True)
    builder.add_photo("A0002.CR2", pick=-1, edited=False)
    builder.add_photo("A0003.CR2", pick=0, edited=True)
    builder.add_photo("A0004.CR2")  # nothing decided at all
    builder.tag(kept, bird)
    index = Index.open(tmp_path / "index.db")
    scan([builder.catalog_path], index)
    yield index
    index.close()


def test_a_scan_records_the_flag_and_whether_it_was_edited(decided):
    rows = {
        row[0]: (row[1], row[2])
        for row in decided.db.execute("select base_name, pick, edited from photos")
    }
    assert rows["A0001"] == (1, 1)
    assert rows["A0002"] == (-1, 0)
    assert rows["A0003"] == (0, 1)
    # Nothing was decided, so nothing is claimed -- not "unflagged, untouched".
    assert rows["A0004"] == (None, None)


def test_searching_by_flag_and_by_edit_state(decided):
    assert query.count(decided, query.Filter(picks=("rejected",))) == 1
    assert query.count(decided, query.Filter(picks=("picked", "unflagged"))) == 2
    assert query.count(decided, query.Filter(edits=("edited",))) == 2
    assert query.count(decided, query.Filter(edits=("untouched",))) == 1


def test_a_photograph_whose_flag_is_unknown_matches_no_flag(decided):
    """Not knowing is not the same as knowing there is none.

    A0004 has no develop-settings row and no pick, exactly like every
    photograph in an index built before r29.0.0. Counting it as "unflagged"
    would be a confident answer to a question nobody can answer yet.
    """
    every_flag = query.Filter(picks=("picked", "unflagged", "rejected"))
    assert query.count(decided, every_flag) == 3
    assert query.count(decided, query.Filter()) == 4


def test_the_lists_offer_words_not_numbers(decided):
    assert _values(decided, "pick") == {"picked": 1, "unflagged": 1, "rejected": 1}
    assert _values(decided, "edited") == {"edited": 2, "untouched": 1}


def test_the_keyword_hierarchy_is_read_and_kept(decided):
    paths = [row[0] for row in decided.db.execute("select path from photo_keywords")]
    assert paths == ["Nature|Animals|Bird"]
    # The leaf name is kept beside it: the flat list is what most searches want.
    names = [row[0] for row in decided.db.execute("select keyword from photo_keywords")]
    assert names == ["Bird"]


def test_a_keyword_path_finds_everything_below_it(decided):
    """Choosing "Nature" has to find the bird filed three levels down.

    Any other reading makes a hierarchy pointless.
    """
    assert query.count(decided, query.Filter(keyword_paths=("Nature",))) == 1
    assert query.count(decided, query.Filter(keyword_paths=("Nature|Animals",))) == 1
    assert query.count(decided, query.Filter(keyword_paths=("Nature|Animals|Bird",))) == 1
    assert query.count(decided, query.Filter(keyword_paths=("Animals",))) == 0
    # The list offers every level, not only the leaf that was actually applied
    # -- a hierarchy nobody can choose a branch of is a list with extra
    # punctuation.
    assert _values(decided, "keyword_path") == {
        "Nature": 1,
        "Nature|Animals": 1,
        "Nature|Animals|Bird": 1,
    }


def test_a_branch_counts_photographs_and_not_keywords(builder, tmp_path):
    """One photograph under two keywords of the same branch is one photograph.

    Adding the children up would say two, and the number beside "Nature" is
    meant to be what choosing it would find.
    """
    nature = builder.add_keyword("Nature")
    bird = builder.add_keyword("Bird", parent=nature)
    oak = builder.add_keyword("Oak", parent=nature)
    both = builder.add_photo("A0001.CR2")
    builder.tag(both, bird)
    builder.tag(both, oak)
    with Index.open(tmp_path / "index.db") as index:
        scan([builder.catalog_path], index)
        assert _values(index, "keyword_path")["Nature"] == 1
        assert query.count(index, query.Filter(keyword_paths=("Nature",))) == 1


def test_the_unnamed_root_keyword_is_not_part_of_a_path(builder, tmp_path):
    """Lightroom hangs every keyword under one nameless container.

    It is not a keyword, and a path beginning with an empty segment would sort
    and display as one.
    """
    from lrcompanion.catalog.db import open_catalog
    from lrcompanion.metasearch.scan import keyword_paths

    root = builder.add_keyword("Nature")
    builder._conn.execute("UPDATE AgLibraryKeyword SET name = NULL WHERE id_local = ?", (root,))
    builder._conn.commit()
    child = builder.add_keyword("Animals", parent=root)
    with open_catalog(builder.catalog_path, writable=False, allow_unsupported=True) as catalog:
        assert keyword_paths(catalog)[child] == ("Animals", "Animals")


def test_a_keyword_whose_parents_loop_does_not_hang_the_scan(builder, tmp_path):
    """It cannot happen in a sound catalog, which is why a broken one matters."""
    from lrcompanion.catalog.db import open_catalog
    from lrcompanion.metasearch.scan import keyword_paths

    first = builder.add_keyword("One")
    second = builder.add_keyword("Two", parent=first)
    builder._conn.execute(
        "UPDATE AgLibraryKeyword SET parent = ? WHERE id_local = ?", (second, first)
    )
    builder._conn.commit()
    with open_catalog(builder.catalog_path, writable=False, allow_unsupported=True) as catalog:
        paths = keyword_paths(catalog)
    assert set(paths) == {first, second}


def test_a_catalog_without_the_edit_column_still_scans(builder, tmp_path):
    """The column is newer than the table it sits in."""
    builder.add_photo("A0001.CR2", has_masks=True)
    con = sqlite3.connect(str(builder.catalog_path))
    con.execute("alter table Adobe_imageDevelopSettings rename to old_settings")
    con.execute(
        "create table Adobe_imageDevelopSettings (id_local integer primary key, image integer,"
        " hasAIMasks integer, hasMasks integer, text)"
    )
    con.execute(
        "insert into Adobe_imageDevelopSettings select id_local, image, hasAIMasks, hasMasks, text"
        " from old_settings"
    )
    con.execute("drop table old_settings")
    con.commit()
    con.close()

    with Index.open(tmp_path / "index.db") as index:
        assert scan([builder.catalog_path], index)[0].state == "read"
        row = index.db.execute("select has_masks, edited from photos").fetchone()
        assert tuple(row) == (1, None)


def test_a_catalog_without_the_pick_column_still_scans(builder, tmp_path):
    """Written without ``drop column``, which wants a newer SQLite than CI has."""
    builder.add_photo("A0001.CR2")
    con = sqlite3.connect(str(builder.catalog_path))
    con.execute("alter table Adobe_images rename to old_images")
    con.execute(
        "create table Adobe_images (id_local integer primary key, id_global unique not null,"
        " captureTime, copyName, copyReason, fileFormat not null default 'unset',"
        " masterImage integer, rating, rootFile integer not null default 0,"
        " fileHeight, fileWidth, colorLabels)"
    )
    con.execute(
        "insert into Adobe_images select id_local, id_global, captureTime, copyName, copyReason,"
        " fileFormat, masterImage, rating, rootFile, fileHeight, fileWidth, colorLabels"
        " from old_images"
    )
    con.execute("drop table old_images")
    con.commit()
    con.close()

    with Index.open(tmp_path / "index.db") as index:
        assert scan([builder.catalog_path], index)[0].state == "read"
        assert index.db.execute("select pick from photos").fetchone()[0] is None


def test_an_index_says_which_libraries_were_read_before_all_this(decided, builder):
    """An index built with the drives attached must not be thrown away.

    Two new columns are not worth losing an index that can only be rebuilt
    when every drive is plugged back in. Instead each catalog records what it
    was read for, so an interface can say what it does not know.
    """
    from lrcompanion.metasearch.store import DETAIL

    assert decided.read_before(DETAIL) == []
    decided.db.execute("update catalogs set detail = 1")
    decided.db.commit()
    stale = decided.read_before(DETAIL)
    assert [row.name for row in stale] == [Path(builder.catalog_path).stem]
    assert decided.counts()["read_before"] == 1


def test_an_index_file_from_before_r29_gains_the_new_columns():
    """The migration has to reach a file that is already on a disk somewhere."""
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "old.db"
        old = sqlite3.connect(str(path))
        old.execute(
            "create table photos (id integer primary key, catalog integer, local_id integer,"
            " uuid text, folder text, base_name text, extension text, capture_time text,"
            " camera text, lens text, iso integer, focal_length real, aperture real,"
            " shutter real, width integer, height integer, file_format text, rating integer,"
            " color_label text, latitude real, longitude real, is_copy integer default 0,"
            " sameness text, has_ai_masks integer default 0, has_masks integer default 0)"
        )
        old.execute("insert into photos (id, catalog, local_id, base_name) values (1,1,1,'kept')")
        old.execute("create table photo_keywords (photo integer, keyword text)")
        old.execute("insert into photo_keywords (photo, keyword) values (1, 'Urlaub')")
        old.execute("create table meta (key text primary key, value text)")
        old.execute("insert into meta (key, value) values ('version', '1')")
        old.commit()
        old.close()

        with Index.open(path) as index:
            row = index.db.execute("select base_name, pick, edited from photos").fetchone()
            assert tuple(row) == ("kept", None, None)
            kept = index.db.execute("select keyword, path from photo_keywords").fetchone()
            assert tuple(kept) == ("Urlaub", None)


def test_the_command_line_searches_by_flag(decided, capsys):
    from lrcompanion.metasearch.main import main

    assert main(["find", "--index", str(decided.path), "--is", "pick=rejected"]) == 0
    printed = capsys.readouterr().out
    assert "A0002.CR2" in printed
    assert "A0001.CR2" not in printed


def test_the_command_line_lists_flags_as_words(decided, capsys):
    from lrcompanion.metasearch.main import main

    assert main(["values", "pick", "--index", str(decided.path)]) == 0
    printed = capsys.readouterr().out
    assert "rejected" in printed and "picked" in printed


def test_status_says_which_libraries_know_nothing_of_flags(decided, capsys):
    """A zero nobody can explain is worse than a sentence."""
    from lrcompanion.metasearch.main import main

    decided.db.execute("update catalogs set detail = 1")
    decided.db.commit()
    assert main(["status", "--index", str(decided.path)]) == 0
    printed = capsys.readouterr().out
    assert "read before flags" in printed


# -- keeping the index up to date, without losing the curation (O-39) --------


@pytest.fixture
def curated(library, tmp_path):
    """An index with a library in it, and an opinion about one photograph."""
    index = Index.open(tmp_path / "index.db")
    scan([library.catalog_path], index)
    first = index.db.execute("select id from photos order by id").fetchone()[0]
    curation.mark(index, [first], "pick")
    curation.add_to_group(index, "Best of", [first])
    index.db.commit()
    yield index
    index.close()


def _curation(index):
    return (
        index.db.execute("select count(*) from marks").fetchone()[0],
        index.db.execute("select count(*) from group_photos").fetchone()[0],
    )


def test_reading_a_library_again_keeps_its_marks_and_groups(curated, library):
    """Until r30.0.0 this silently deleted both.

    ``marks`` and ``group_photos`` hang on the index's own row ids, which do
    not survive a re-read -- so they cascaded away with the photographs, and
    the group was left as an empty shell with its name intact. Nobody notices
    until they look, which is the worst kind of data loss.
    """
    assert _curation(curated) == (1, 1)
    scan([library.catalog_path], curated)
    assert _curation(curated) == (1, 1)
    # ... and on the same photograph, not just on any photograph.
    marked = curated.db.execute(
        "select p.base_name from marks m join photos p on p.id = m.photo"
    ).fetchone()[0]
    assert marked == "A0001"


def test_emptying_the_index_and_reading_it_again_keeps_the_curation(curated, library):
    curated.clear(keep_curation=True)
    assert curated.db.execute("select count(*) from photos").fetchone()[0] == 0
    assert curated.stashed() == 2
    scan([library.catalog_path], curated)
    assert _curation(curated) == (1, 1)
    assert curated.stashed() == 0


def test_discarding_the_index_discards_the_curation_too(curated, library):
    """The one operation here that cannot be undone, and says so."""
    curated.clear(keep_curation=False)
    assert curated.stashed() == 0
    assert curated.db.execute("select count(*) from groups").fetchone()[0] == 0
    assert curated.db.execute("select count(*) from filter_sets").fetchone()[0] == 0
    scan([library.catalog_path], curated)
    assert _curation(curated) == (0, 0)


def test_curation_waits_for_a_library_that_could_not_be_read(curated, tmp_path):
    """A drive in a cupboard must not cost somebody their marks.

    The stash keeps what it cannot place, so the marks come back when the
    library does -- rather than being thrown away because the drive was
    unplugged on the day of the rebuild.
    """
    curated.clear(keep_curation=True)
    assert curated.stashed() == 2
    scan([tmp_path / "nothing-here"], curated)
    assert curated.stashed() == 2


def test_the_index_can_read_again_what_it_already_knows(curated, library):
    """No folder to choose: the index recorded where each catalog was."""
    from lrcompanion.metasearch.scan import known_catalogs, refresh

    here, gone = known_catalogs(curated)
    assert [c.name for c in here] == [Path(library.catalog_path).stem]
    assert gone == []
    outcomes, gone = refresh(curated)
    assert [o.state for o in outcomes] == ["read"]
    assert gone == []


def test_a_library_whose_drive_is_gone_is_named_not_dropped(curated, library, tmp_path):
    """Dropping it would destroy the one thing the index is for."""
    from lrcompanion.metasearch.scan import known_catalogs, refresh

    was_called = Path(library.catalog_path).stem
    Path(library.catalog_path).rename(tmp_path / "somewhere-else.lrcat")
    here, gone = known_catalogs(curated)
    assert here == []
    # Still named as the index knew it, so a person can tell which drive.
    assert [c.name for c in gone] == [was_called]
    outcomes, gone = refresh(curated)
    assert outcomes == []
    assert len(gone) == 1
    # The entry is still there, with everything it knew.
    assert curated.db.execute("select count(*) from photos").fetchone()[0] == 3


def test_only_the_libraries_left_behind(curated):
    from lrcompanion.metasearch.scan import known_catalogs

    assert known_catalogs(curated, only_stale=True)[0] == []
    curated.db.execute("update catalogs set detail = 1")
    curated.db.commit()
    assert len(known_catalogs(curated, only_stale=True)[0]) == 1


def test_the_command_line_reads_everything_again(curated, capsys):
    from lrcompanion.metasearch.main import main

    assert main(["refresh", "--index", str(curated.path)]) == 0
    assert "1" in capsys.readouterr().out


def test_discarding_from_the_command_line_needs_saying_so_twice(curated, capsys):
    from lrcompanion.metasearch.main import main

    assert main(["rebuild", "--index", str(curated.path), "--discard"]) == 2
    assert "--yes" in capsys.readouterr().out
    # Nothing was touched by the refusal.
    assert curated.db.execute("select count(*) from photos").fetchone()[0] == 3


def test_every_copy_gets_the_suffix_not_only_the_first(filled, library, tmp_path):
    """The collision counter used to be called ``suffix`` as well.

    The parameter of that name was therefore overwritten after the first
    catalog, and the second came out as ``bottom_up2.lrcat`` -- carrying
    neither the suffix nor a name anybody would recognise.
    """
    from conftest import CatalogBuilder

    second = CatalogBuilder(tmp_path / "second", "other.lrcat")
    holiday = second.add_keyword("Urlaub")
    photo = second.add_photo("B0001.CR2")
    second.tag(photo, holiday)
    with Index.open(tmp_path / "two.db") as index:
        scan([library.catalog_path, second.catalog_path], index)
        hits = query.search(index, query.Filter(keywords=("Urlaub",)))
        results = subset.build(index, [h.photo_id for h in hits], tmp_path / "out")
    assert sorted(r.target.name for r in results) == ["other-Auswahl.lrcat", "test-Auswahl.lrcat"]
    second.close()
