"""Settings, validation and profiles."""

from __future__ import annotations

import json

import pytest

from lrcompanion.config import ConfigError, Settings, list_profiles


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
