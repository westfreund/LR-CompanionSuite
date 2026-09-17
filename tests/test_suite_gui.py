"""The launcher and the LR-MetaSearch window.

Skipped when PySide6 is absent, like the folder tool's window tests: the
graphical front ends are an optional extra.
"""

from __future__ import annotations

import os
import time

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import QCoreApplication, Qt  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from lrcompanion.metasearch.gui.app import MetaSearchWindow  # noqa: E402
from lrcompanion.metasearch.gui.i18n import TEXT as SEARCH_TEXT  # noqa: E402
from lrcompanion.metasearch.scan import scan  # noqa: E402
from lrcompanion.metasearch.store import Index  # noqa: E402
from lrcompanion.suite import TOOLS  # noqa: E402
from lrcompanion.suite.i18n import TEXT as SUITE_TEXT  # noqa: E402
from lrcompanion.suite.launcher import Launcher  # noqa: E402


@pytest.fixture(scope="module")
def qt_app():
    application = QApplication.instance() or QApplication([])
    yield application


def pump(condition, seconds: float = 20.0) -> bool:
    end = time.time() + seconds
    while time.time() < end:
        QCoreApplication.processEvents()
        if condition():
            return True
        time.sleep(0.01)
    return condition()


@pytest.fixture
def index_with_a_library(builder, tmp_path):
    holiday = builder.add_keyword("Urlaub")
    first = builder.add_photo("A0001.CR2", "2019-01-03T11:00:00", camera="Canon EOS 70D")
    builder.tag(first, holiday)
    builder.set_size(first, 6000, 4000)
    builder.add_photo("B0001.CR2", "2020-06-08T09:00:00", camera="Nikon Z6")
    path = tmp_path / "index.db"
    with Index.open(path) as index:
        scan([builder.catalog_path], index)
    return str(path)


# -- the launcher ------------------------------------------------------------


def test_the_launcher_offers_every_tool(qt_app):
    window = Launcher()
    assert [tile.tool.name for tile in window.tiles] == [tool.name for tool in TOOLS]
    window.close()


def test_running_the_launcher_sets_the_application_icon(qt_app, monkeypatch):
    """setWindowIcon on the window is not what the Dock or task bar reads."""
    from lrcompanion.suite import launcher as launcher_module

    monkeypatch.setattr(qt_app, "exec", lambda: 0)
    launcher_module.run([])
    icon = qt_app.windowIcon()
    assert not icon.isNull()
    assert {size.width() for size in icon.availableSizes()} >= {16, 256}


def test_running_the_search_window_sets_the_application_icon(qt_app, monkeypatch):
    from lrcompanion.metasearch.gui import app as search_app

    monkeypatch.setattr(qt_app, "exec", lambda: 0)
    search_app.run(["lrms"])
    icon = qt_app.windowIcon()
    assert not icon.isNull()
    assert {size.width() for size in icon.availableSizes()} >= {16, 256}


def test_a_tile_opens_its_own_tool(qt_app):
    """Each tile must open the tool it names.

    A lambda over the loop variable would give every tile the last tool, which
    nobody notices while there are two and everybody notices at three.
    """
    window = Launcher()
    opened = []
    window.open_tool = opened.append
    for tile in window.tiles:
        tile.open_button.click()
    assert opened == [tool.key for tool in TOOLS]
    window.close()


def test_the_launcher_speaks_both_languages(qt_app):
    window = Launcher(language="de")
    german = window.purpose.text()
    window.toggle_language()
    assert window.purpose.text() != german
    window.close()


def test_every_tool_has_a_description_in_both_languages():
    """A tile with no text is a tile nobody presses."""
    for tool in TOOLS:
        key = "{k}_what".format(k=tool.key)
        assert key in SUITE_TEXT, key
        english, german = SUITE_TEXT[key]
        assert english and german and english != german


# -- the search window -------------------------------------------------------


def test_the_tabs_follow_the_workflow_not_the_alphabet(qt_app):
    """Settings first (loadable before anything else), then libraries, then
    search -- read the library before searching it, not the other way round."""
    window = MetaSearchWindow()
    keys = [key for key, _hint, _page in window.tab_pages]
    assert keys == ["tab_settings", "tab_libraries", "tab_search", "tab_duplicates", "tab_export"]
    window.close()


def test_the_search_window_lists_what_the_index_holds(qt_app, index_with_a_library):
    window = MetaSearchWindow(index_path=index_with_a_library)
    assert pump(lambda: window.library_table.rowCount() == 1)
    assert window.drive_table.rowCount() == 1
    window.close()


def test_searching_fills_the_table(qt_app, index_with_a_library):
    window = MetaSearchWindow(index_path=index_with_a_library)
    window.keywords_edit.setText("Urlaub")
    window.do_search()
    assert pump(lambda: bool(window.hits))
    assert window.result_table.rowCount() == 1
    assert window.result_table.item(0, 1).text() == "A0001.CR2"
    window.close()


def test_a_search_without_criteria_is_refused(qt_app, index_with_a_library):
    """Rather than returning every photograph in every library."""
    from lrcompanion.metasearch.gui import app as gui_app

    window = MetaSearchWindow(index_path=index_with_a_library)
    seen = []
    original = gui_app.QMessageBox.information
    gui_app.QMessageBox.information = staticmethod(lambda *a, **k: seen.append(a[-1]))
    try:
        window.do_search()
    finally:
        gui_app.QMessageBox.information = original
    assert len(seen) == 1
    assert window.hits == []
    window.close()


def test_clearing_puts_every_criterion_back(qt_app, index_with_a_library):
    window = MetaSearchWindow(index_path=index_with_a_library)
    window.keywords_edit.setText("Urlaub")
    window.camera_edit.setText("Nikon")
    window.rating_combo.setCurrentIndex(3)
    window.do_search()
    pump(lambda: window.hits is not None)
    window.clear_criteria()
    assert window.current_filter().is_empty
    assert window.result_table.rowCount() == 0
    window.close()


# -- the two-column layout: a keyword picker and live suggestions -----------


def test_the_keyword_picker_lists_what_the_index_has(qt_app, index_with_a_library):
    window = MetaSearchWindow(index_path=index_with_a_library)
    assert pump(lambda: window.keyword_list.count() >= 1)
    words = [
        window.keyword_list.item(i).data(Qt.UserRole) for i in range(window.keyword_list.count())
    ]
    assert "Urlaub" in words
    window.close()


def test_checking_a_keyword_and_inserting_fills_any_of_them(qt_app, index_with_a_library):
    window = MetaSearchWindow(index_path=index_with_a_library)
    assert pump(lambda: window.keyword_list.count() >= 1)
    window.keyword_list.item(0).setCheckState(Qt.Checked)
    window._insert_checked_keywords()
    assert "Urlaub" in window.any_keywords_edit.text()
    # Checked boxes are consumed, not left ticked for a second, different search.
    assert window.keyword_list.item(0).checkState() == Qt.Unchecked
    window.close()


def test_the_keyword_filter_hides_what_does_not_match(qt_app, index_with_a_library):
    window = MetaSearchWindow(index_path=index_with_a_library)
    assert pump(lambda: window.keyword_list.count() >= 1)
    window.keyword_filter_edit.setText("nothing-like-this-exists")
    assert window.keyword_list.item(0).isHidden()
    window.keyword_filter_edit.setText("")
    assert not window.keyword_list.item(0).isHidden()
    window.close()


def test_the_camera_and_lens_completers_offer_real_values(qt_app, index_with_a_library):
    window = MetaSearchWindow(index_path=index_with_a_library)
    assert pump(lambda: window.camera_completer.model().rowCount() >= 2)
    cameras_offered = [
        window.camera_completer.model().index(i, 0).data()
        for i in range(window.camera_completer.model().rowCount())
    ]
    assert {"Canon EOS 70D", "Nikon Z6"} <= set(cameras_offered)
    assert window.lens_completer.model().rowCount() >= 1


def test_the_copies_combo_chooses_between_originals_and_copies(qt_app, index_with_a_library):
    window = MetaSearchWindow(index_path=index_with_a_library)
    assert window.current_filter().include_copies is False
    assert window.current_filter().only_copies is False
    window.copies_combo.setCurrentIndex(1)
    criteria = window.current_filter()
    assert criteria.include_copies is True
    assert criteria.only_copies is False
    window.copies_combo.setCurrentIndex(2)
    assert window.current_filter().only_copies is True
    window.close()


def test_iso_and_focal_length_fields_reach_the_filter(qt_app, index_with_a_library):
    window = MetaSearchWindow(index_path=index_with_a_library)
    window.iso_min_edit.setText("400")
    window.focal_max_edit.setText("85")
    criteria = window.current_filter()
    assert criteria.min_iso == 400
    assert criteria.max_focal_length == 85.0
    window.clear_criteria()
    assert window.current_filter().is_empty
    window.close()


# -- settings: profiles and remembered library roots -------------------------


def test_adding_and_removing_scan_roots(qt_app, index_with_a_library):
    window = MetaSearchWindow(index_path=index_with_a_library)
    window._remember_root("/Volumes/A")
    window._remember_root("/Volumes/B")
    window._remember_root("/Volumes/A")  # a duplicate is not added twice
    assert window.scan_roots == ["/Volumes/A", "/Volumes/B"]
    assert window.roots_list.count() == 2

    window.roots_list.item(0).setSelected(True)
    window.remove_selected_roots()
    assert window.scan_roots == ["/Volumes/B"]
    assert window.roots_list.count() == 1
    window.close()


def test_saving_and_loading_a_profile_round_trips_through_the_window(
    qt_app, index_with_a_library, monkeypatch
):
    from lrcompanion.metasearch.gui import app as gui_app

    window = MetaSearchWindow(index_path=index_with_a_library)
    window._remember_root("/Volumes/Photos")
    window.camera_edit.setText("Nikon")
    window.iso_min_edit.setText("400")
    window.export_edit.setText("/Users/andy/Desktop/out")
    window.with_data_check.setChecked(False)
    window.copies_combo.setCurrentIndex(2)

    monkeypatch.setattr(
        gui_app.QInputDialog, "getText", staticmethod(lambda *a, **k: ("My profile", True))
    )
    window.save_profile()
    assert "My profile" in [
        window.profile_combo.itemText(i) for i in range(window.profile_combo.count())
    ]

    # Reset every field a profile touches, to prove loading restores them.
    window.clear_criteria()
    window.export_edit.clear()
    window.scan_roots = []
    window._refresh_roots_list()

    window.profile_combo.setCurrentText("My profile")
    window.load_profile()

    assert window.scan_roots == ["/Volumes/Photos"]
    assert window.camera_edit.text() == "Nikon"
    assert window.current_filter().min_iso == 400
    assert window.export_edit.text() == "/Users/andy/Desktop/out"
    assert window.with_data_check.isChecked() is False
    assert window.copies_combo.currentIndex() == 2
    window.close()


def test_deleting_a_profile_removes_it_from_the_list(qt_app, index_with_a_library, monkeypatch):
    from lrcompanion.metasearch.gui import app as gui_app
    from lrcompanion.metasearch.gui.profiles import SearchProfile, save_profile

    save_profile(SearchProfile(name="Temp"))
    window = MetaSearchWindow(index_path=index_with_a_library)
    window.profile_combo.setCurrentText("Temp")

    monkeypatch.setattr(
        gui_app.QMessageBox, "question", staticmethod(lambda *a, **k: gui_app.QMessageBox.Yes)
    )
    window.delete_profile()
    assert "Temp" not in [
        window.profile_combo.itemText(i) for i in range(window.profile_combo.count())
    ]
    window.close()


def test_the_window_speaks_both_languages(qt_app, index_with_a_library):
    window = MetaSearchWindow(language="de", index_path=index_with_a_library)
    german = window.tabs.tabText(0)
    window.toggle_language()
    assert window.tabs.tabText(0) != german
    window.close()


def test_every_string_exists_in_both_languages():
    for key, (english, german) in SEARCH_TEXT.items():
        assert english, key
        assert german, key


def test_the_buttons_do_not_lie_about_the_commands():
    """The launcher tells people what to type; it had better work."""
    from lrcompanion.metasearch.main import build_parser

    choices = build_parser()._subparsers._group_actions[0].choices
    for tool in TOOLS:
        command, _, subcommand = tool.command.partition(" ")
        if command == "lrms":
            assert subcommand in choices, tool.command
