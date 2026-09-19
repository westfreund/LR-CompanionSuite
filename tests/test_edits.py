"""Which masks and which other edits a photograph carries (r41.0.0).

The develop-settings text below has the shape of a real Lightroom catalog's,
fields in alphabetical order -- which is what the first cut got wrong: it read
``MaskSubType`` *after* ``What``, where it never is, and filed every AI mask in
Andreas's nine libraries under "other".
"""

from __future__ import annotations

from pathlib import Path

import pytest

from lrcompanion.metasearch import facets, query
from lrcompanion.metasearch.edits import (
    AI_KINDS,
    EDIT_ASPECTS,
    MASK_KINDS,
    edit_aspects,
    mask_kinds,
    members,
)
from lrcompanion.metasearch.scan import scan
from lrcompanion.metasearch.store import DETAIL, Index


def _mask(what: str, subtype=None, category=None, name="") -> str:
    """One CorrectionMasks entry, fields in Lightroom's alphabetical order."""
    fields = ["MaskActive = true", 'MaskDigest = "FC6C7BB0300B9DA095A1ECFE84F1255B"']
    if name:
        fields.append('MaskName = "{n}"'.format(n=name))
    if category is not None:
        fields.append("MaskSubCategoryID = {c}".format(c=category))
    if subtype is not None:
        fields.append("MaskSubType = {s}".format(s=subtype))
    fields += ["MaskValue = 1", 'What = "Mask/{w}"'.format(w=what), 'WholeImageArea = "0/1"']
    return "{ " + ",\n".join(fields) + " }"


def _settings(*entries: str) -> str:
    return (
        "s = { MaskGroupBasedCorrections = { { CorrectionMasks = { "
        + ", ".join(entries)
        + " } } } }"
    )


# -- recognising a mask -------------------------------------------------------


@pytest.mark.parametrize(
    "entry, kind",
    [
        (_mask("Image", subtype=1, name="Motiv 1"), "ai_subject"),
        (_mask("Image", subtype=2, name="Himmel 1"), "ai_sky"),
        (_mask("Image", subtype=0, name="Objekt 1"), "ai_object"),
        (_mask("Image", subtype=0, category=22, name="Hintergrund 1"), "ai_background"),
        (_mask("Image", subtype=0, category=20036, name="Person 1"), "ai_people"),
        (_mask("Image", subtype=0, category=4, name="Person 1 - Körperhaut"), "ai_people"),
        (_mask("Image", subtype=0, category=50006, name="Himmel 1"), "ai_sky"),
        (_mask("Image", subtype=0, category=50005, name="Vegetation 1"), "ai_landscape"),
        (_mask("Image", subtype=0, category=31337), "ai_other"),
        (_mask("Paint"), "brush"),
        (_mask("Gradient", name="Linearer Verlauf 1"), "linear"),
        (_mask("CircularGradient", name="Radialer Verlauf 1"), "radial"),
        (_mask("RangeMask"), "other"),
    ],
)
def test_each_kind_is_recognised_by_its_numbers(entry, kind):
    ai = kind in AI_KINDS
    assert members(mask_kinds(_settings(entry), 1, 1 if ai else 0)) == [kind]


def test_the_fields_before_what_belong_to_it_not_the_ones_after():
    """A sky, then a subject: each entry's subtype is the one *before* its What."""
    text = _settings(_mask("Image", subtype=2), _mask("Image", subtype=1))
    assert members(mask_kinds(text, 1, 1)) == ["ai_subject", "ai_sky"]


def test_a_renamed_mask_is_still_recognised():
    """The names were the evidence, never the rule: a person can rename one."""
    assert members(mask_kinds(_settings(_mask("Image", 2, name="Mein Himmel")), 1, 1)) == ["ai_sky"]


def test_a_container_and_a_healing_spot_are_not_masks():
    text = _settings(_mask("Aggregate"), _mask("Paint"), _mask("Ellipse"))
    assert members(mask_kinds(text, 1, 0)) == ["brush"]


def test_lightroom_s_own_flag_wins_where_the_text_says_nothing_known():
    """An AI mask of a kind nobody here has used yet is still an AI mask."""
    assert members(mask_kinds("", 1, 1)) == ["ai_other"]


def test_none_and_not_known_are_different_answers():
    assert mask_kinds(None, 0, 0) == ","
    assert members(",") == []
    assert mask_kinds(None, None, None) is None


def test_several_kinds_are_kept_in_one_order():
    text = _settings(_mask("Paint"), _mask("Image", 2), _mask("Gradient"))
    assert mask_kinds(text, 1, 1) == ",ai_sky,brush,linear,"


# -- the other edits ---------------------------------------------------------


def test_retouch_is_a_string_of_flags_not_a_boolean():
    """Null where there is none, ``00101`` where there is -- seen in a real catalog."""
    assert members(edit_aspects("00101", 0, 0, 0, None, None, None, None)) == ["retouch"]
    assert members(edit_aspects("00000", 0, 0, 0, None, None, None, None)) == []
    assert members(edit_aspects(None, 0, 0, 0, None, None, None, None)) == []


def test_a_crop_is_read_from_the_dimensions_with_a_pixel_of_slack():
    assert "cropped" in members(edit_aspects(None, 0, 0, 0, 5000, 3000, 6000, 4000))
    assert "cropped" not in members(edit_aspects(None, 0, 0, 0, 5999.6, 4000, 6000, 4000))


def test_black_and_white_point_colour_and_hdr():
    assert members(edit_aspects(None, 1, 1, 1, None, None, None, None)) == [
        "grayscale",
        "point_color",
        "hdr",
    ]


def test_an_older_catalog_says_nothing_rather_than_none():
    assert edit_aspects(None, None, None, None, None, None, None, None) is None


def test_every_kind_and_edit_has_words_in_the_window():
    """A value without a label shows its internal name to somebody."""
    from lrcompanion.metasearch.gui.i18n import TEXT

    for kind in MASK_KINDS:
        assert "mask_" + kind in TEXT, kind
    for aspect in EDIT_ASPECTS:
        assert "aspect_" + aspect in TEXT, aspect


# -- through the index -------------------------------------------------------


@pytest.fixture
def edited_index(builder, tmp_path):
    builder.with_edit_columns()
    sky = builder.add_photo("SKY.CR2", has_ai_masks=True)
    builder.set_develop(sky, text=_settings(_mask("Image", 2), _mask("Paint")))
    person = builder.add_photo("PERSON.CR2", has_ai_masks=True)
    builder.set_develop(person, text=_settings(_mask("Image", 0, 20036)), hasRetouch="00101")
    plain = builder.add_photo("PLAIN.CR2")
    builder.set_develop(
        plain,
        hasMasks=0,
        hasAIMasks=0,
        grayscale=1,
        croppedWidth=4000,
        croppedHeight=3000,
        fileWidth=6000,
        fileHeight=4000,
    )
    path = tmp_path / "edits.db"
    with Index.open(path) as index:
        scan([builder.catalog_path], index)
    return path


def test_a_search_finds_a_mask_kind_and_only_that(edited_index):
    with Index.open(edited_index, create=False) as index:
        names = {h.file_name for h in query.search(index, query.Filter(mask_kinds=("ai_sky",)))}
        assert names == {"SKY.CR2"}
        either = query.Filter(mask_kinds=("ai_sky", "ai_people"))
        assert {h.file_name for h in query.search(index, either)} == {"SKY.CR2", "PERSON.CR2"}


def test_no_mask_is_a_value_that_can_be_searched_for(edited_index):
    """The photographs a merge cannot lose anything from."""
    with Index.open(edited_index, create=False) as index:
        hits = query.search(index, query.Filter(mask_kinds=("none",)))
        assert {h.file_name for h in hits} == {"PLAIN.CR2"}


def test_other_is_not_found_inside_ai_other(edited_index):
    """``,other,`` must not match ``,ai_other,`` -- the commas are the guard."""
    with Index.open(edited_index, create=False) as index:
        index.db.execute("update photos set mask_kinds = ',ai_other,' where base_name = 'SKY'")
        assert query.count(index, query.Filter(mask_kinds=("other",))) == 0


def test_edits_are_searched_and_counted(edited_index):
    with Index.open(edited_index, create=False) as index:
        assert {
            h.file_name for h in query.search(index, query.Filter(edit_aspects=("retouch",)))
        } == {"PERSON.CR2"}
        offered = {v.value: v.count for v in facets.values(index, "edit")}
        assert offered == {"retouch": 1, "cropped": 1, "grayscale": 1}


def test_the_mask_list_counts_each_kind_and_the_ones_with_none(edited_index):
    with Index.open(edited_index, create=False) as index:
        offered = [(v.value, v.count) for v in facets.values(index, "mask")]
    assert offered == [("ai_sky", 1), ("ai_people", 1), ("brush", 1), ("none", 1)]


def test_a_library_read_before_this_is_not_counted_as_having_no_masks(edited_index):
    """Null is "not known", as everywhere in the index -- never a confident none."""
    with Index.open(edited_index, create=False) as index:
        index.db.execute("update photos set mask_kinds = null, edit_aspects = null")
        assert facets.values(index, "mask") == []
        assert query.count(index, query.Filter(mask_kinds=("none",))) == 0


def test_an_older_catalog_without_the_columns_still_reads(builder, tmp_path):
    """The default fixture has no edit columns -- a Lightroom from before them."""
    builder.add_photo("OLD.CR2", has_ai_masks=True)
    with Index.open(tmp_path / "old.db") as index:
        outcomes = scan([builder.catalog_path], index)
        assert outcomes[0].state == "read"
        row = index.db.execute("select mask_kinds, edit_aspects from photos").fetchone()
    assert members(row[0]) == ["ai_other"]
    assert row[1] is None


def test_an_index_from_before_gains_the_columns_and_says_it_is_behind(tmp_path):
    import sqlite3

    path = tmp_path / "old-index.db"
    with Index.open(path):
        pass
    db = sqlite3.connect(str(path))
    db.execute("alter table photos drop column mask_kinds")
    db.execute("alter table photos drop column edit_aspects")
    db.commit()
    db.close()
    with Index.open(path) as index:
        columns = {row[1] for row in index.db.execute("pragma table_info(photos)")}
    assert {"mask_kinds", "edit_aspects"} <= columns
    assert DETAIL == 3


def test_the_command_line_lists_and_finds_masks(edited_index, capsys):
    from lrcompanion.metasearch.main import main

    assert main(["values", "mask", "--index", str(edited_index)]) == 0
    assert "ai_sky" in capsys.readouterr().out
    assert main(["find", "--index", str(edited_index), "--is", "mask=ai_people"]) == 0
    assert "PERSON.CR2" in capsys.readouterr().out
    assert Path(edited_index).exists()
