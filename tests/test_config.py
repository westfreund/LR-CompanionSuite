"""Settings, validation and profiles."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from lrcompanion.config import (
    ConfigError,
    Settings,
    export_profile,
    import_profile,
    list_profiles,
    read_profile_file,
)


def test_defaults_are_safe():
    settings = Settings(catalog="x.lrcat")
    assert settings.dry_run is True
    assert settings.backup_catalog is True
    assert settings.verify_after is True
    assert settings.placement == "in-place"
    assert settings.move_sidecars is True
    # the file date must not silently stand in for a capture date
    assert "file-mtime" not in settings.date_source


def test_validate_accepts_a_sane_configuration():
    Settings(catalog="x.lrcat", structure=("{yyyy}", "{mm}")).validate()


@pytest.mark.parametrize(
    "kwargs,message",
    [
        ({"catalog": ""}, "no catalog"),
        ({"structure": ("{nope}",)}, "unknown token"),
        ({"structure": ()}, "at least one level"),
        ({"placement": "sideways"}, "placement must be"),
        ({"placement": "new-tree"}, "requires --target-root"),
        ({"on_missing_date": "panic"}, "on-missing-date must be"),
        ({"conflict": "explode"}, "conflict must be"),
        ({"date_source": ("stars",)}, "unknown date source"),
        ({"date_source": ()}, "must not be empty"),
        ({"language": "fr"}, "language must be"),
        ({"unsorted_folder": "  "}, "must not be empty"),
        (
            {"include_extensions": ("cr2",), "exclude_extensions": ("cr2",)},
            "both included and excluded",
        ),
    ],
)
def test_validation_errors(kwargs, message):
    base = {"catalog": "x.lrcat"}
    base.update(kwargs)
    with pytest.raises(ConfigError, match=message):
        Settings(**base).validate()


def test_extension_filters_normalise_dots_and_case():
    settings = Settings(catalog="x", include_extensions=(".CR2", "Dng"))
    assert settings.include_extensions == ("cr2", "dng")
    assert settings.accepts_extension("cr2")
    assert settings.accepts_extension(".DNG")
    assert not settings.accepts_extension("jpg")


def test_profile_roundtrip(tmp_path):
    settings = Settings(
        catalog="/x/y.lrcat",
        structure=("{camera_slug}", "{yyyy}-{mm}-{dd}"),
        conflict="skip",
        language="de",
    )
    settings.save_profile("My Profile", tmp_path)
    assert list_profiles(tmp_path) == ["My-Profile"]

    loaded = Settings.load_profile("My-Profile", tmp_path)
    assert loaded.structure == ("{camera_slug}", "{yyyy}-{mm}-{dd}")
    assert loaded.conflict == "skip"
    assert loaded.language == "de"
    # a profile describes how to sort, never that a run was live
    assert loaded.dry_run is True


def test_unknown_keys_in_a_profile_are_ignored(tmp_path):
    path = tmp_path / "old.json"
    path.write_text(
        json.dumps({"catalog": "c.lrcat", "structure": ["{yyyy}"], "legacy_flag": 1}),
        encoding="utf-8",
    )
    settings = Settings.load_file(path)
    assert settings.structure == ("{yyyy}",)


def test_a_profile_survives_the_trip_to_a_file_and_back(tmp_path):
    """O-19: export and import have to agree on every option, not most."""
    store = tmp_path / "profiles"
    Settings(
        catalog="/x/y.lrcat",
        structure=("{camera_slug}", "{yyyy}"),
        conflict="skip",
        language="de",
        move_sidecars=False,
    ).save_profile("Season", store)

    outbox = tmp_path / "out"
    outbox.mkdir()
    # A folder as the target names the file after the profile.
    handed_over = export_profile("Season", outbox, directory=store)
    assert handed_over.name == "Season.lrfc-profile.json"

    elsewhere = tmp_path / "other"
    import_profile(handed_over, directory=elsewhere)
    assert list_profiles(elsewhere) == ["Season"]
    there = Settings.load_profile("Season", elsewhere)
    assert there.structure == ("{camera_slug}", "{yyyy}")
    assert there.conflict == "skip"
    assert there.language == "de"
    assert there.move_sidecars is False
    # What belongs to one library stays behind.
    assert there.catalog == ""


def test_an_imported_profile_can_be_renamed_and_never_replaces_silently(tmp_path):
    store = tmp_path / "profiles"
    Settings(structure=("{yyyy}",)).save_profile("Season", store)
    handed_over = export_profile("Season", tmp_path / "s.json", directory=store)

    with pytest.raises(ConfigError, match="already saved"):
        import_profile(handed_over, directory=store)

    import_profile(handed_over, "Season 2", directory=store)
    assert list_profiles(store) == ["Season", "Season-2"]

    import_profile(handed_over, directory=store, overwrite=True)
    assert list_profiles(store) == ["Season", "Season-2"]


def test_export_does_not_overwrite_unless_told_to(tmp_path):
    store = tmp_path / "profiles"
    Settings(structure=("{yyyy}",)).save_profile("Season", store)
    target = tmp_path / "s.json"
    export_profile("Season", target, directory=store)
    with pytest.raises(ConfigError, match="already there"):
        export_profile("Season", target, directory=store)
    export_profile("Season", target, directory=store, overwrite=True)


def test_a_json_file_that_is_not_a_profile_is_refused(tmp_path):
    """Plain JSON is what half the world writes; the marker is what decides."""
    stranger = tmp_path / "package.json"
    stranger.write_text(json.dumps({"name": "something-else"}), encoding="utf-8")
    with pytest.raises(ConfigError, match="not an exported profile"):
        read_profile_file(stranger)
    with pytest.raises(ConfigError, match="no file at"):
        read_profile_file(tmp_path / "gone.json")


def test_missing_profile_raises(tmp_path):
    with pytest.raises(ConfigError, match="profile not found"):
        Settings.load_profile("nope", tmp_path)


def test_with_structure_uses_presets():
    settings = Settings(catalog="x").with_structure("year/month/day")
    assert settings.structure == ("{yyyy}", "{mm}", "{dd}")


# -- the language the whole suite speaks (O-39) ------------------------------


def test_a_chosen_language_outlives_the_window(monkeypatch, tmp_path):
    """Switching the language in every tool at every start is a chore.

    Before r30.0.0 each front end began in English and offered a switch that
    lasted until it was closed, which is not a setting.
    """
    from lrcompanion import preferences

    monkeypatch.setenv("LRFC_CONFIG_DIR", str(tmp_path / "cfg"))
    assert not preferences.is_set()
    preferences.set_language("de")
    assert preferences.is_set()
    assert preferences.language() == "de"
    # An explicit --lang still has the last word: an instruction for this one
    # run must not be overruled by a setting made weeks ago.
    assert preferences.language("en") == "en"


def test_an_unknown_language_is_refused(monkeypatch, tmp_path):
    from lrcompanion import preferences

    monkeypatch.setenv("LRFC_CONFIG_DIR", str(tmp_path / "cfg"))
    with pytest.raises(ValueError):
        preferences.set_language("fr")


def test_the_language_is_guessed_before_anybody_has_chosen(monkeypatch, tmp_path):
    from lrcompanion import preferences

    monkeypatch.setenv("LRFC_CONFIG_DIR", str(tmp_path / "cfg"))
    monkeypatch.setenv("LC_ALL", "de_DE.UTF-8")
    assert preferences.system_language() == "de"
    assert preferences.language() == "de"
    monkeypatch.setenv("LC_ALL", "en_GB.UTF-8")
    assert preferences.language() == "en"
    # Anything the suite is not written in falls back to what it is written in.
    monkeypatch.setenv("LC_ALL", "fr_FR.UTF-8")
    monkeypatch.setattr(preferences, "_macos_language", lambda: "")
    monkeypatch.setattr(preferences.locale, "getdefaultlocale", lambda: ("fr_FR", "UTF-8"))
    assert preferences.system_language() == "en"


def test_an_unreadable_preferences_file_is_not_fatal(monkeypatch, tmp_path):
    """A preference that cannot be read is a small inconvenience.

    Refusing to start over one would be a large one.
    """
    from lrcompanion import preferences

    monkeypatch.setenv("LRFC_CONFIG_DIR", str(tmp_path / "cfg"))
    path = preferences.preferences_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("{not json at all", encoding="utf-8")
    assert preferences.language() in ("en", "de")
    assert not preferences.is_set()


# -- the colour schemes (r44.0.0) --------------------------------------------


def test_every_scheme_can_be_read_off_the_screen():
    """A scheme nobody can read is not a scheme, it is a mistake shipped.

    Checked as contrast rather than by eye because there are seven of them
    and there will be more: the writing against what it is written on, and
    the writing on the accent against the accent. The thresholds are WCAG's
    -- 4.5:1 for ordinary text, 3:1 for the muted secondary writing, which is
    units and counts rather than anything you have to read closely.
    """
    from lrcompanion import colours

    def luminance(value: str) -> float:
        parts = [int(value[i : i + 2], 16) / 255 for i in (1, 3, 5)]
        channels = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in parts]
        return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]

    def contrast(one: str, two: str) -> float:
        first, second = luminance(one), luminance(two)
        lighter, darker = max(first, second), min(first, second)
        return (lighter + 0.05) / (darker + 0.05)

    for key in colours.names():
        scheme = colours.scheme(key)
        if scheme.key == colours.SYSTEM:
            continue  # it has no colours of its own; that is the point of it
        for behind in (scheme.window, scheme.base):
            assert contrast(scheme.text, behind) >= 4.5, "{k}: text on {b}".format(k=key, b=behind)
            assert contrast(scheme.muted, behind) >= 3.0, "{k}: muted on {b}".format(
                k=key, b=behind
            )
        assert contrast(scheme.on_accent, scheme.accent) >= 4.5, "{k}: on the accent".format(k=key)
        # A dark scheme whose window is lighter than its writing is not dark.
        assert (luminance(scheme.window) < luminance(scheme.text)) == scheme.dark


def test_a_colour_scheme_is_remembered_and_an_unknown_one_is_not_fatal(monkeypatch, tmp_path):
    from lrcompanion import colours, preferences

    monkeypatch.setenv("LRFC_CONFIG_DIR", str(tmp_path / "cfg"))
    assert preferences.colour_scheme() == colours.DEFAULT
    assert preferences.set_colour_scheme("amber-dark") == "amber-dark"
    assert preferences.colour_scheme() == "amber-dark"
    # An explicit choice for this one run still wins.
    assert preferences.colour_scheme("paper") == "paper"

    with pytest.raises(ValueError):
        preferences.set_colour_scheme("chartreuse")

    # A file from a later revision, or from somebody having a look inside it.
    path = preferences.preferences_path()
    path.write_text('{"colour_scheme": "from-a-later-revision"}', encoding="utf-8")
    assert preferences.colour_scheme() == colours.DEFAULT


def test_the_colours_are_data_and_know_nothing_about_qt():
    """The rule that no core module knows about a user interface.

    Colours are data: the command lines name a scheme without Qt being
    importable at all, and only ``gui/theme.py`` turns one into a palette.
    """
    code = (
        "import sys; import lrcompanion.colours, lrcompanion.preferences; "
        "print([m for m in sys.modules if m.startswith(('PySide6', 'lrcompanion.gui'))])"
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
