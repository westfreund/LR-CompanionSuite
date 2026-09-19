"""Putting reduced catalogs back together, and proving it against subtraction.

Merging is the riskiest thing in this project: rows from one catalog
transplanted into another, in a schema that declares no foreign keys at all
and where a reference column cannot be told from an ordinary number by looking
at the values. So it is not enough for the result to open — it has to be shown
to be the *same library* the trusted path produces.

The trusted path is the export's own reduction, which only ever deletes:
whatever survives was written by Lightroom. So reducing one catalog to A ∪ B
and merging the reductions of A and B must come out the same, table by table.
That equivalence is the point of this file. It is also how the list of
reference columns in ``merge.REFERENCE_COLUMNS`` was found rather than guessed:
a column missing from it shows up here as a table whose contents differ.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from lrcompanion.metasearch.merge import (
    REFERENCE_COLUMNS,
    MergeError,
    mask_store_size,
    merge,
    shiftable,
)
from lrcompanion.metasearch.subset import reduce_catalog


@pytest.fixture
def library(builder):
    """Six photographs, keywords across them, two folders."""
    holiday = builder.add_keyword("Urlaub")
    portrait = builder.add_keyword("Portrait", parent=holiday)
    ids = []
    for number in range(1, 7):
        photo = builder.add_photo(
            "A{n:04d}.CR2".format(n=number),
            "2019-01-0{n}T11:00:00".format(n=number),
            camera="Canon EOS 70D" if number % 2 else "Nikon Z6",
            folder="" if number < 4 else "later/",
        )
        builder.set_size(photo, 6000, 4000)
        ids.append(photo)
    builder.tag(ids[0], holiday)
    builder.tag(ids[1], portrait)
    builder.tag(ids[4], holiday)
    return builder


def _image_ids(catalog: Path) -> list:
    db = sqlite3.connect(str(catalog))
    try:
        return [row[0] for row in db.execute("select id_local from Adobe_images order by id_local")]
    finally:
        db.close()


def _local_ids_for(catalog: Path, names: list) -> set:
    db = sqlite3.connect(str(catalog))
    try:
        marks = ",".join("?" for _ in names)
        return {
            int(row[0])
            for row in db.execute(
                "select i.id_local from Adobe_images i"
                " join AgLibraryFile f on f.id_local = i.rootFile"
                " where f.baseName in ({m})".format(m=marks),
                names,
            )
        }
    finally:
        db.close()


def _contents(catalog: Path) -> dict:
    """Every table's rows with the id columns left out.

    Ids are expected to differ -- the merge moves them on purpose -- so what is
    compared is everything else: the file names, the keywords, the EXIF, the
    develop settings. Sorted, because insertion order is not meaning.
    """
    db = sqlite3.connect(str(catalog))
    db.text_factory = bytes  # some columns hold blobs that are not UTF-8
    try:
        found = {}
        for (table,) in db.execute(
            "select name from sqlite_master where type = 'table' and name not like 'sqlite_%'"
        ).fetchall():
            table = table.decode()
            columns = [
                row[1].decode() for row in db.execute('pragma table_info("{t}")'.format(t=table))
            ]
            plain = [c for c in columns if c != "id_local" and c not in REFERENCE_COLUMNS]
            if not plain:
                found[table] = int(
                    db.execute('select count(*) from "{t}"'.format(t=table)).fetchone()[0]
                )
                continue
            names = ", ".join('"{c}"'.format(c=c) for c in plain)
            where = ""
            if table == "Adobe_variablesTable":
                # The id counter is *meant* to differ: the merge raises it past
                # every id it moved.
                where = " where name <> 'Adobe_entityIDCounter'"
            rows = db.execute(
                'select {n} from "{t}"{w}'.format(n=names, t=table, w=where)
            ).fetchall()
            found[table] = sorted(repr(row) for row in rows)
        return found
    finally:
        db.close()


def test_merging_two_reductions_equals_reducing_once(library, tmp_path):
    """The check that makes the whole thing believable.

    Reduce to the first three photographs, reduce to the last three, merge the
    two — and it must hold exactly what reducing to all six produces, which is
    the path that only ever deletes.
    """
    source = Path(library.catalog_path)
    first = _local_ids_for(source, ["A0001", "A0002", "A0003"])
    second = _local_ids_for(source, ["A0004", "A0005", "A0006"])

    one = tmp_path / "one.lrcat"
    two = tmp_path / "two.lrcat"
    reduce_catalog(source, one, first, repoint=False)
    reduce_catalog(source, two, second, repoint=False)

    merged = merge([one, two], tmp_path / "merged.lrcat")
    assert merged.photographs == 6

    expected = tmp_path / "expected.lrcat"
    reduce_catalog(source, expected, first | second, repoint=False)

    difference = {
        table: (contents, _contents(expected).get(table))
        for table, contents in _contents(merged.target).items()
        if _contents(expected).get(table) != contents
    }
    assert not difference, sorted(difference)


def test_every_id_moves_including_the_base(library, tmp_path):
    """A reference this module was not told about must point at *nothing*.

    Leaving the base catalog's ids where they are would let such a column keep
    pointing at a real row -- the wrong one. A photograph missing a keyword is
    a nuisance; a photograph carrying somebody else's keyword is a lie.
    """
    source = Path(library.catalog_path)
    one = tmp_path / "one.lrcat"
    reduce_catalog(source, one, _local_ids_for(source, ["A0001", "A0002"]), repoint=False)
    before = _image_ids(one)

    merged = merge([one], tmp_path / "merged.lrcat")
    after = _image_ids(merged.target)
    assert len(after) == len(before)
    assert min(after) > max(before)


def test_the_keyword_tree_survives_the_merge(library, tmp_path):
    source = Path(library.catalog_path)
    one = tmp_path / "one.lrcat"
    two = tmp_path / "two.lrcat"
    reduce_catalog(source, one, _local_ids_for(source, ["A0001"]), repoint=False)
    reduce_catalog(source, two, _local_ids_for(source, ["A0005"]), repoint=False)
    merged = merge([one, two], tmp_path / "merged.lrcat")

    db = sqlite3.connect(str(merged.target))
    try:
        tagged = db.execute(
            "select f.baseName, k.name from AgLibraryKeywordImage ki"
            " join AgLibraryKeyword k on k.id_local = ki.tag"
            " join Adobe_images i on i.id_local = ki.image"
            " join AgLibraryFile f on f.id_local = i.rootFile"
            " order by f.baseName"
        ).fetchall()
        # Both photographs keep the keyword they had, and neither picks up the
        # other's: that is what a wrong offset would produce.
        assert tagged == [("A0001", "Urlaub"), ("A0005", "Urlaub")]
        # The child keyword still hangs under its parent.
        parents = db.execute(
            "select c.name, p.name from AgLibraryKeyword c"
            " join AgLibraryKeyword p on p.id_local = c.parent"
            " where c.name = 'Portrait'"
        ).fetchall()
        assert parents == [("Portrait", "Urlaub")]
    finally:
        db.close()


def test_the_same_root_folder_is_not_carried_in_twice(library, tmp_path):
    """Two libraries on one drive name the same root folder.

    Carried in as they are, Lightroom shows the folder twice -- which is not
    what somebody asking for one catalog asked for.
    """
    source = Path(library.catalog_path)
    one = tmp_path / "one.lrcat"
    two = tmp_path / "two.lrcat"
    reduce_catalog(source, one, _local_ids_for(source, ["A0001"]), repoint=False)
    reduce_catalog(source, two, _local_ids_for(source, ["A0004"]), repoint=False)
    merged = merge([one, two], tmp_path / "merged.lrcat")
    # The root folder, the folders below it and the keywords they share.
    assert merged.folded >= 1

    db = sqlite3.connect(str(merged.target))
    try:
        roots = db.execute("select count(*) from AgLibraryRootFolder").fetchone()[0]
        assert roots == 1
        # ... and every folder still reaches it.
        orphans = db.execute(
            "select count(*) from AgLibraryFolder fo"
            " left join AgLibraryRootFolder rf on rf.id_local = fo.rootFolder"
            " where rf.id_local is null"
        ).fetchone()[0]
        assert orphans == 0
    finally:
        db.close()


def test_the_id_counter_ends_up_above_everything_and_stays_a_real(library, tmp_path):
    """r1.0.5 again: written as TEXT, Lightroom repairs the catalog for ever."""
    source = Path(library.catalog_path)
    one = tmp_path / "one.lrcat"
    reduce_catalog(source, one, _local_ids_for(source, ["A0001"]), repoint=False)
    merged = merge([one], tmp_path / "merged.lrcat")

    db = sqlite3.connect(str(merged.target))
    try:
        value, kind = db.execute(
            "select value, typeof(value) from Adobe_variablesTable"
            " where name = 'Adobe_entityIDCounter'"
        ).fetchone()
        assert kind == "real"
        assert float(value) > max(_image_ids(merged.target))
    finally:
        db.close()


def test_nothing_is_handed_over_that_cannot_be_verified(library, tmp_path, monkeypatch):
    """A merged catalog that fails its checks is deleted, not offered."""
    from lrcompanion.metasearch import merge as merge_module

    source = Path(library.catalog_path)
    one = tmp_path / "one.lrcat"
    reduce_catalog(source, one, _local_ids_for(source, ["A0001"]), repoint=False)

    def refuse(target, expected):
        raise MergeError("pretend the checks failed")

    monkeypatch.setattr(merge_module, "verify", refuse)
    target = tmp_path / "merged.lrcat"
    with pytest.raises(MergeError):
        merge_module.merge([one], target)
    assert not target.exists()


def test_an_existing_file_is_never_overwritten(library, tmp_path):
    source = Path(library.catalog_path)
    one = tmp_path / "one.lrcat"
    reduce_catalog(source, one, _local_ids_for(source, ["A0001"]), repoint=False)
    existing = tmp_path / "taken.lrcat"
    existing.write_text("not a catalog", encoding="utf-8")
    with pytest.raises(MergeError):
        merge([one], existing)
    assert existing.read_text(encoding="utf-8") == "not a catalog"


def test_a_missing_source_is_refused_before_anything_is_written(tmp_path):
    with pytest.raises(MergeError):
        merge([tmp_path / "not-here.lrcat"], tmp_path / "merged.lrcat")
    assert not (tmp_path / "merged.lrcat").exists()


def test_which_columns_hold_an_id():
    assert shiftable(["id_local", "image", "rating", "folder"]) == ["id_local", "image", "folder"]
    # The dangerous ones, named so the reason is not lost: every value of these
    # is a valid id in a real catalog, and none of them points at anything.
    for innocent in ("rating", "fileHeight", "dateYear", "isoSpeedRating", "bitDepth"):
        assert innocent not in REFERENCE_COLUMNS


def test_a_column_named_like_a_reference_but_holding_text_is_left_alone(library, tmp_path):
    """Found on a real catalog, and it would have destroyed the column.

    ``AgSpecialSourceContent.owningModule`` is named like a reference and holds
    ``com.adobe.ag.library.filter``. SQLite adds a number to text by treating
    the text as zero, so shifting it would have turned every value into the
    offset. One of the four tables carrying that column has a unique index and
    raised; the other three would have taken it silently.
    """
    source = Path(library.catalog_path)
    one = tmp_path / "one.lrcat"
    reduce_catalog(source, one, _local_ids_for(source, ["A0001"]), repoint=False)

    db = sqlite3.connect(str(one))
    db.execute("create table AgFolderContent (id_local integer primary key, owningModule, folder)")
    db.execute(
        "insert into AgFolderContent (id_local, owningModule, folder)"
        " values (1, 'com.adobe.ag.library.filter', 1)"
    )
    db.commit()
    db.close()

    merged = merge([one], tmp_path / "merged.lrcat")
    db = sqlite3.connect(str(merged.target))
    try:
        value = db.execute("select owningModule from AgFolderContent").fetchone()[0]
        assert value == "com.adobe.ag.library.filter"
    finally:
        db.close()


def test_catalogs_from_different_lightroom_versions_are_refused(library, tmp_path):
    """Raised by Andreas before it could bite, and true of his own libraries.

    Nine of them stand at three different ``Adobe_DBVersion`` values, because
    Lightroom upgrades a catalog the first time it opens it and one not opened
    since stays where it was. A merge across versions does not fail loudly:
    columns are matched by name, so whatever the newer schema has and the
    older one lacks is dropped in silence, and only for the photographs from
    the wrong side.
    """
    source = Path(library.catalog_path)
    one = tmp_path / "one.lrcat"
    two = tmp_path / "two.lrcat"
    reduce_catalog(source, one, _local_ids_for(source, ["A0001"]), repoint=False)
    reduce_catalog(source, two, _local_ids_for(source, ["A0002"]), repoint=False)

    older = sqlite3.connect(str(two))
    older.execute(
        "update Adobe_variablesTable set value = '1400000' where name = 'Adobe_DBVersion'"
    )
    older.commit()
    older.close()

    with pytest.raises(MergeError) as raised:
        merge([one, two], tmp_path / "merged.lrcat")
    message = str(raised.value)
    # The remedy is named, and so is which catalog is the odd one out.
    assert "two.lrcat" in message
    assert "Open the older" in message
    assert not (tmp_path / "merged.lrcat").exists()


def test_the_sources_are_not_written_to(library, tmp_path):
    """They were. Shifting and folding wrote into the catalog being read.

    A merge left its sources with shifted ids and one of them without its
    ``Adobe_entityIDCounter`` -- folded away against the base's -- so running
    it a second time produced a catalog that failed its own verification with
    "the id counter (0) is not above the highest id". Found on Andreas's own
    four copies.
    """
    source = Path(library.catalog_path)
    one = tmp_path / "one.lrcat"
    two = tmp_path / "two.lrcat"
    reduce_catalog(source, one, _local_ids_for(source, ["A0001"]), repoint=False)
    reduce_catalog(source, two, _local_ids_for(source, ["A0002"]), repoint=False)
    before = (one.read_bytes(), two.read_bytes())

    merge([one, two], tmp_path / "merged.lrcat")
    assert (one.read_bytes(), two.read_bytes()) == before

    # And merging the same copies again gives the same result, which is the
    # thing that was actually broken.
    second = merge([one, two], tmp_path / "again.lrcat")
    assert second.photographs == 2
    # No scratch copy is left lying about.
    assert sorted(p.name for p in tmp_path.glob("*.incoming-*")) == []


def test_a_catalog_without_an_id_counter_is_given_one(library, tmp_path):
    """Three of Andreas's four copies had none -- the merge had taken them."""
    source = Path(library.catalog_path)
    one = tmp_path / "one.lrcat"
    two = tmp_path / "two.lrcat"
    reduce_catalog(source, one, _local_ids_for(source, ["A0001"]), repoint=False)
    reduce_catalog(source, two, _local_ids_for(source, ["A0002"]), repoint=False)
    db = sqlite3.connect(str(one))
    db.execute("delete from Adobe_variablesTable where name = 'Adobe_entityIDCounter'")
    db.commit()
    db.close()

    merged = merge([one, two], tmp_path / "merged.lrcat")
    db = sqlite3.connect(str(merged.target))
    kind, value = db.execute(
        "select typeof(value), value from Adobe_variablesTable where name = 'Adobe_entityIDCounter'"
    ).fetchone()
    highest = db.execute("select max(id_local) from Adobe_images").fetchone()[0]
    db.close()
    # REAL, or Lightroom repairs the catalog over and over (r1.0.5).
    assert kind == "real"
    assert value > highest


def test_the_version_is_read_from_the_catalog(library, tmp_path):
    from lrcompanion.metasearch.merge import schema_version

    source = Path(library.catalog_path)
    one = tmp_path / "one.lrcat"
    reduce_catalog(source, one, _local_ids_for(source, ["A0001"]), repoint=False)
    assert schema_version(one) == "18.0.0"


def _mask_store(catalog: Path, *names: str) -> None:
    """A stand-in for Lightroom's ``.lrcat-data``: a RocksDB store's own files."""
    directory = catalog.with_name(catalog.name + "-data")
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "CURRENT").write_text("MANIFEST-000001\n", encoding="utf-8")
    (directory / "MANIFEST-000001").write_text(" ".join(names), encoding="utf-8")
    for name in names:
        (directory / name).write_bytes(b"mask data for " + name.encode())


def _mark_as_ai_masked(catalog: Path, *file_names: str) -> None:
    """Tell the catalog these photographs carry an AI mask, as Lightroom would."""
    db = sqlite3.connect(str(catalog))
    for name in file_names:
        row = db.execute(
            "select i.id_local from Adobe_images i join AgLibraryFile f"
            " on f.id_local = i.rootFile where f.idx_filename = ?",
            (name,),
        ).fetchone()
        assert row is not None, name
        db.execute(
            "insert into Adobe_imageDevelopSettings (id_local, image, hasAIMasks, hasMasks)"
            " values ((select coalesce(max(id_local), 0) + 1 from"
            " Adobe_imageDevelopSettings), ?, 1, 1)",
            (row[0],),
        )
    db.commit()
    db.close()


def test_masking_data_from_two_libraries_is_refused_not_lost(library, tmp_path):
    """Raised by Andreas asking for a test with AI-edited photographs in it.

    ``.lrcat-data`` is a RocksDB store: ``CURRENT`` names a ``MANIFEST`` that
    lists the files belonging to the database. Copying a second store's files
    in beside them adds nothing -- the manifest has never heard of them -- and
    the names collide anyway. The first cut did exactly that and would have
    handed over a catalog that opens, shows every photograph, and has silently
    lost every AI mask but the first library's.
    """
    source = Path(library.catalog_path)
    one = tmp_path / "one.lrcat"
    two = tmp_path / "two.lrcat"
    reduce_catalog(source, one, _local_ids_for(source, ["A0001"]), repoint=False)
    reduce_catalog(source, two, _local_ids_for(source, ["A0002"]), repoint=False)
    _mask_store(one, "000001.blob")
    _mask_store(two, "000001.blob")
    # What is refused is *photographs losing their masks*, not the existence of
    # a store -- so the photographs have to carry one.
    _mark_as_ai_masked(one, "A0001.CR2")
    _mark_as_ai_masked(two, "A0002.CR2")

    with pytest.raises(MergeError) as raised:
        merge([one, two], tmp_path / "merged.lrcat")
    assert "masking data" in str(raised.value)
    assert not (tmp_path / "merged.lrcat").exists()

    # The one refusal a person can overturn, so it is its own class rather
    # than a message an interface has to recognise by its words.
    from lrcompanion.metasearch.merge import MaskLossRefused

    assert isinstance(raised.value, MaskLossRefused)
    assert set(raised.value.carrying) == {one, two}
    assert raised.value.keeping in (one, two)
    # And it names the photographs, which is what somebody has to act on.
    assert [p.file_name for p in raised.value.left_behind] in (
        ["A0001.CR2"],
        ["A0002.CR2"],
    )

    # Said deliberately, it goes ahead -- and writes down which photographs
    # lost their masks, beside the catalog, because that list is worked
    # through in Lightroom afterwards and a log pane does not survive.
    merged = merge([one, two], tmp_path / "anyway.lrcat", accept_mask_loss=True)
    assert merged.target.exists()
    assert merged.data_bytes > 0
    assert merged.masks_from in ("one", "two")
    assert len(merged.masks_left_behind) == 1
    assert merged.masks_report is not None and merged.masks_report.is_file()
    report = merged.masks_report.read_text(encoding="utf-8")
    assert "AI mask (recompute in Lightroom" in report
    assert merged.masks_left_behind[0].file_name in report


def test_the_store_that_comes_along_is_the_one_its_photographs_need(library, tmp_path):
    """Andreas's own export, and why "keep the largest" was the wrong rule.

    His biggest store was 5.7 GB and belonged to a library whose fourteen
    selected photographs had no masks at all -- it keeps that data for the
    fourteen thousand staying behind. The one library whose selection *did*
    carry masks had its store dropped. What matters is how many of the
    photographs being merged need the store, not how much the library keeps.
    """
    source = Path(library.catalog_path)
    big = tmp_path / "big.lrcat"
    small = tmp_path / "small.lrcat"
    reduce_catalog(source, big, _local_ids_for(source, ["A0001"]), repoint=False)
    reduce_catalog(source, small, _local_ids_for(source, ["A0002"]), repoint=False)
    # A large store whose photographs need none of it, and a small one whose
    # single photograph does.
    _mask_store(big, *["{n:06d}.blob".format(n=n) for n in range(1, 40)])
    _mask_store(small, "000001.blob")
    _mark_as_ai_masked(small, "A0002.CR2")
    assert mask_store_size(big) > mask_store_size(small)

    merged = merge([big, small], tmp_path / "merged.lrcat")
    assert merged.masks_from == "small"
    assert merged.masks_left_behind == ()
    assert merged.masks_report is None


def test_a_merge_that_loses_nothing_asks_nothing(library, tmp_path):
    """Two stores used to be refused on sight. Only a real loss is refused."""
    source = Path(library.catalog_path)
    one = tmp_path / "one.lrcat"
    two = tmp_path / "two.lrcat"
    reduce_catalog(source, one, _local_ids_for(source, ["A0001"]), repoint=False)
    reduce_catalog(source, two, _local_ids_for(source, ["A0002"]), repoint=False)
    _mask_store(one, "000001.blob")
    _mask_store(two, "000002.blob")

    merged = merge([one, two], tmp_path / "merged.lrcat")
    assert merged.photographs == 2
    assert merged.masks_left_behind == ()


def test_a_local_adjustment_is_listed_but_not_called_lost(library, tmp_path):
    """A brush stroke lives in the develop settings and travels with the row.

    Reported all the same: a photograph with a mask of any kind is one to look
    at, and quietly leaving it out would be the tool deciding for somebody
    what they need to check.
    """
    from lrcompanion.metasearch.merge import masked_photographs

    source = Path(library.catalog_path)
    one = tmp_path / "one.lrcat"
    two = tmp_path / "two.lrcat"
    reduce_catalog(source, one, _local_ids_for(source, ["A0001"]), repoint=False)
    reduce_catalog(source, two, _local_ids_for(source, ["A0002", "A0003"]), repoint=False)
    _mask_store(one, "000001.blob")
    _mark_as_ai_masked(one, "A0001.CR2")

    db = sqlite3.connect(str(two))
    row = db.execute(
        "select i.id_local from Adobe_images i join AgLibraryFile f"
        " on f.id_local = i.rootFile where f.idx_filename = 'A0002.CR2'"
    ).fetchone()
    db.execute(
        "insert into Adobe_imageDevelopSettings (id_local, image, hasAIMasks, hasMasks)"
        " values (9001, ?, 0, 1)",
        (row[0],),
    )
    db.commit()
    db.close()

    carried = masked_photographs(two)
    assert [(p.file_name, p.ai, p.any_masks) for p in carried] == [("A0002.CR2", False, True)]

    # No AI mask is lost, so nothing is refused -- but the photograph is named.
    merged = merge([one, two], tmp_path / "merged.lrcat")
    assert merged.masks_from == "one"
    assert [p.file_name for p in merged.masks_left_behind] == ["A0002.CR2"]
    assert "local adjustment (kept)" in merged.masks_report.read_text(encoding="utf-8")


def test_the_library_that_has_the_masks_becomes_the_base(library, tmp_path):
    """One store can come along, so it is the one worth keeping."""
    source = Path(library.catalog_path)
    plain = tmp_path / "plain.lrcat"
    masked = tmp_path / "masked.lrcat"
    reduce_catalog(source, plain, _local_ids_for(source, ["A0001"]), repoint=False)
    reduce_catalog(source, masked, _local_ids_for(source, ["A0002"]), repoint=False)
    _mask_store(masked, "000001.blob", "000002.blob")

    merged = merge([plain, masked], tmp_path / "merged.lrcat")
    assert merged.photographs == 2
    assert merged.data_bytes > 0
    carried = (merged.target.with_name(merged.target.name + "-data") / "CURRENT").read_text(
        encoding="utf-8"
    )
    assert carried.strip() == "MANIFEST-000001"


def test_an_empty_mask_store_does_not_stand_in_the_way(library, tmp_path):
    """A library that never had a mask still has the store's bookkeeping.

    One measured 36 files -- CURRENT, LOCK, LOG, MANIFEST, OPTIONS and index
    files -- and not a single blob. Counting bytes rather than blobs made it
    look like a library whose masks were about to be lost, and refused a merge
    that had nothing to lose.
    """
    source = Path(library.catalog_path)
    one = tmp_path / "one.lrcat"
    two = tmp_path / "two.lrcat"
    reduce_catalog(source, one, _local_ids_for(source, ["A0001"]), repoint=False)
    reduce_catalog(source, two, _local_ids_for(source, ["A0002"]), repoint=False)
    _mask_store(one, "000001.blob")
    # Bookkeeping, no blobs.
    empty = two.with_name(two.name + "-data")
    empty.mkdir(parents=True, exist_ok=True)
    (empty / "CURRENT").write_text("MANIFEST-000001\n", encoding="utf-8")
    (empty / "LOCK").write_text("", encoding="utf-8")

    merged = merge([two, one], tmp_path / "merged.lrcat")
    assert merged.photographs == 2
    # ... and the one with the masks became the base, whichever order it came in.
    assert merged.sources[0].name == "one.lrcat"
