"""Template rendering, sanitising and structure parsing."""

from __future__ import annotations

from datetime import datetime

import pytest

from lrcompanion.rules import (
    PRESETS,
    RuleError,
    TokenContext,
    describe_structure,
    fold_to_ascii,
    parse_structure,
    render_level,
    render_structure,
    sanitise_segment,
    slugify,
    structure_requires_date,
    template_tokens,
    validate_structure,
    validate_template,
)


def ctx(**kwargs) -> TokenContext:
    defaults = {
        "when": datetime(2019, 1, 3, 17, 42),
        "camera": "Canon EOS 70D",
        "camera_serial": "053022010127",
        "lens": "EF-S18-55mm f/3.5-5.6 IS STM",
        "file_format": "RAW",
        "extension": "CR2",
        "original_folder": "raw2019",
        "language": "en",
    }
    defaults.update(kwargs)
    return TokenContext(**defaults)


@pytest.mark.parametrize(
    "template,expected",
    [
        ("{yyyy}-{mm}-{dd}", "2019-01-03"),
        ("{yy}{mm}{dd}", "190103"),
        ("{d}.{m}.{yyyy}", "3.1.2019"),
        ("{month_name}", "January"),
        ("{month_short} {yyyy}", "Jan 2019"),
        ("{quarter}", "Q1"),
        ("{iso_year}-W{iso_week}", "2019-W01"),
        ("{weekday}", "Thursday"),
        ("{weekday_short}", "Thu"),
        ("{doy}", "003"),
        ("{hh}{mi}", "1742"),
        ("{camera}", "Canon EOS 70D"),
        ("{camera_slug}", "canon-eos-70d"),
        ("{camera_sn}", "053022010127"),
        ("{lens_slug}", "ef-s18-55mm-f-3-5-5-6-is-stm"),
        ("{format}", "RAW"),
        ("{ext}", "CR2"),
        ("{ext_lower}", "cr2"),
        ("{orig_folder}", "raw2019"),
    ],
)
def test_tokens_render(template, expected):
    assert render_level(template, ctx()) == expected


def test_iso_week_year_boundary():
    """2019-12-30 belongs to ISO week 1 of 2020 -- a classic off-by-one trap."""
    context = ctx(when=datetime(2019, 12, 30))
    assert render_level("{iso_year}-W{iso_week}", context) == "2020-W01"
    assert render_level("{yyyy}", context) == "2019"


def test_german_month_and_weekday_names():
    context = ctx(language="de")
    assert render_level("{month_name}", context) == "Januar"
    assert render_level("{weekday}", context) == "Donnerstag"
    assert render_level("{weekday_short}", context) == "Do"


def test_missing_metadata_falls_back():
    context = ctx(camera=None, lens=None, camera_serial=None)
    assert render_level("{camera}", context) == "Unknown Camera"
    assert render_level("{camera_slug}", context) == "unknown-camera"
    assert render_level("{camera_sn}", context) == "unknown-sn"


def test_date_tokens_empty_without_a_date():
    context = ctx(when=None)
    assert render_level("x{yyyy}y", context) == "xy"


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("a/b", "a-b"),
        ("a\\b", "a-b"),
        ('q"uote', "q-uote"),
        ("colon:name", "colon-name"),
        ("  padded  ", "padded"),
        ("trailing...", "trailing"),
        ("", "unnamed"),
        ("CON", "_CON"),
        ("lpt1", "_lpt1"),
        ("multi   space", "multi space"),
    ],
)
def test_sanitise_segment(raw, expected):
    assert sanitise_segment(raw) == expected


def test_sanitise_length_limit():
    assert len(sanitise_segment("x" * 500)) == 100


def test_ascii_folding():
    # This used to assert "Grun Strae": the umlaut was dropped and the sharp s
    # vanished outright, which is not a romanisation of anything.
    assert sanitise_segment("Grün Straße", ascii_only=True) == "Gruen Strasse"
    assert sanitise_segment("Grün Straße") == "Grün Straße"


def test_slugify():
    assert slugify("Canon EOS 5D Mark IV") == "canon-eos-5d-mark-iv"
    assert slugify("!!!") == "unknown"


def test_validate_template_rejects_separators_and_unknown_tokens():
    with pytest.raises(RuleError, match="path separator"):
        validate_template("{yyyy}/{mm}")
    with pytest.raises(RuleError, match="unknown token"):
        validate_template("{nope}")
    with pytest.raises(RuleError):
        validate_template("   ")


def test_validate_structure_requires_a_level():
    with pytest.raises(RuleError):
        validate_structure([])


def test_parse_structure_accepts_presets_and_templates():
    assert parse_structure("year/month/day") == PRESETS["year/month/day"]
    assert parse_structure("{camera_slug}/{yyyy}") == ("{camera_slug}", "{yyyy}")
    with pytest.raises(RuleError):
        parse_structure("")


def test_every_preset_renders():
    for name, structure in PRESETS.items():
        rendered = describe_structure(structure)
        assert rendered and "{" not in rendered, name


def test_structure_requires_date():
    assert structure_requires_date(("{yyyy}",))
    assert not structure_requires_date(("{camera_slug}",))


def test_template_tokens():
    assert template_tokens("{yyyy}-{mm} x {camera}") == ["yyyy", "mm", "camera"]


def test_render_structure_returns_one_segment_per_level():
    assert render_structure(("{yyyy}", "{mm}", "{dd}"), ctx()) == ("2019", "01", "03")


# -- romanising names for the ASCII option -----------------------------------


@pytest.mark.parametrize(
    "text,expected",
    [
        # German, where dropping the mark makes a different word
        ("Völki", "Voelki"),
        ("Tabaksmühle", "Tabaksmuehle"),
        ("Straße", "Strasse"),
        ("Größe", "Groesse"),
        ("Bärbel Müller-Weiß", "Baerbel Mueller-Weiss"),
        # case follows the neighbour, so an all-caps word stays all caps
        ("MÜNCHEN", "MUENCHEN"),
        ("München", "Muenchen"),
        ("Öl", "Oel"),
        ("ÖL", "OEL"),
        # Nordic and French
        ("Ærø", "Aeroe"),
        ("Œuvre", "Oeuvre"),
        # dropping the accent is right here, and still happens
        ("Café", "Cafe"),
        ("Señor", "Senor"),
        ("Ostern in Tirol", "Ostern in Tirol"),
    ],
)
def test_ascii_folding_spells_out_what_an_accent_cannot_carry(text, expected):
    assert fold_to_ascii(text) == expected


def test_the_ascii_option_uses_it(tmp_path):
    assert sanitise_segment("2026-06-18 Völki", ascii_only=True) == "2026-06-18 Voelki"
    # and leaves the name alone when the option is off
    assert sanitise_segment("2026-06-18 Völki") == "2026-06-18 Völki"


def test_slugs_are_romanised_the_same_way():
    assert slugify("Bärbel Müller-Weiß") == "baerbel-mueller-weiss"


def test_folding_is_stable_when_run_twice():
    """A second run must not turn Voelki into something else again."""
    once = fold_to_ascii("Völki Straße MÜNCHEN")
    assert fold_to_ascii(once) == once


def test_folding_handles_the_decomposed_form_macos_stores():
    """A catalog on macOS gives back "o" plus a combining diaeresis, not "ö".

    A per-character map never matches that; the mark is then dropped by the
    fold and Völki quietly becomes Volki. This is how the first version of the
    transliteration shipped, and it only showed up on a real library.
    """
    import unicodedata

    for form in ("NFC", "NFD"):
        text = unicodedata.normalize(form, "2026-06-18 Völki")
        assert sanitise_segment(text, ascii_only=True) == "2026-06-18 Voelki"
    assert fold_to_ascii(unicodedata.normalize("NFD", "Straße Größe")) == "Strasse Groesse"


# -- grouping by what the photographer decided (O-16) -------------------------


def _context(**rest):
    from lrcompanion.rules import TokenContext

    fields = {
        "when": None,
        "camera": "Canon EOS R5",
        "camera_serial": None,
        "lens": None,
        "file_format": "RAW",
        "extension": "CR3",
        "original_folder": "raw2019",
    }
    fields.update(rest)
    return TokenContext(**fields)


def test_a_photograph_can_be_grouped_by_what_was_decided_about_it():
    values = _context(rating=4, colour_label="Rot", iso=1250, focal_length=28.0).values()
    assert values["rating"] == "4"
    assert values["label"] == "Rot"
    # The bands are the ones a photographer thinks in, and ISO 1250 is in the
    # 800 stop rather than in a band of its own.
    assert values["iso"] == "800-1599"
    assert values["focal"] == "24-34"


def test_no_stars_is_zero_and_no_label_is_not_an_empty_folder_name():
    """A rating of nothing means nothing; a label of nothing means unlabelled.

    They look alike and are not: a folder called "" is not a folder.
    """
    values = _context().values()
    assert values["rating"] == "0"
    assert values["label"] == "no-label"
    assert values["iso"] == "unknown"
    assert values["focal"] == "unknown"


def test_the_bands_are_the_same_ones_the_search_offers():
    """Sorted into 800-1599 and searched for 800-1599 must be the same thing.

    Two tables drifting apart would be a bug invisible from either side, so
    there is one table and both tools read it.
    """
    from lrcompanion.bands import ISO_BANDS
    from lrcompanion.metasearch.facets import BANDS

    assert BANDS["iso_bands"] is ISO_BANDS


def test_a_band_is_half_open_so_nothing_falls_between_two_of_them():
    from lrcompanion.bands import APERTURE_BANDS, band_for

    # f/1.4 is stored as 1.41 after the APEX conversion, and a table written in
    # nominal f-numbers drops it.
    assert band_for(1.41, APERTURE_BANDS).label == "f/1.4"
    assert band_for(5.66, APERTURE_BANDS).label == "f/5.6"
    assert band_for(None, APERTURE_BANDS) is None
