"""The launcher and the LR-MetaSearch window.

Skipped when PySide6 is absent, like the folder tool's window tests: the
graphical front ends are an optional extra.
"""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import QCoreApplication, Qt  # noqa: E402
from PySide6.QtGui import QColor  # noqa: E402
from PySide6.QtWidgets import QApplication, QTableWidget  # noqa: E402

from lrcompanion.metasearch.gui.app import MetaSearchWindow  # noqa: E402
from lrcompanion.metasearch.gui.i18n import TEXT as SEARCH_TEXT  # noqa: E402
from lrcompanion.metasearch.scan import scan  # noqa: E402
from lrcompanion.metasearch.store import Index  # noqa: E402
from lrcompanion.metasearch.subset import COPIES_FOLDER  # noqa: E402
from lrcompanion.suite import TOOLS  # noqa: E402
from lrcompanion.suite.i18n import TEXT as SUITE_TEXT  # noqa: E402
from lrcompanion.suite.launcher import Launcher  # noqa: E402


@pytest.fixture(scope="module")
def qt_app():
    application = QApplication.instance() or QApplication([])
    yield application


@pytest.fixture(autouse=True)
def _no_modal_offers(monkeypatch):
    """The two things an export offers by itself are modal boxes.

    Modal means a headless test waits on one for ever -- the suite once ran
    ten minutes for exactly that reason. Recorded instead; a test that wants
    to see one offered patches it again for itself.
    """
    shown = []
    monkeypatch.setattr(MetaSearchWindow, "show_recompute_guide", lambda self, *a: shown.append(a))
    monkeypatch.setattr(
        MetaSearchWindow, "offer_to_save_settings", lambda self: shown.append(("save",))
    )
    return shown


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

    def closed_at_once():
        # What ends the real loop is the window being closed, and closing is
        # what waits for its worker threads. Left open, the test passed and
        # the process aborted afterwards.
        for widget in qt_app.topLevelWidgets():
            if isinstance(widget, MetaSearchWindow):
                widget.close()
        return 0

    monkeypatch.setattr(qt_app, "exec", closed_at_once)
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
    what state they are in, then search.

    CheckVersion sits third rather than last for a reason that is not tidiness:
    a library that is behind cannot be merged with one that is not, and finding
    that out at the export is finding it out too late.
    """
    window = MetaSearchWindow()
    keys = [key for key, _hint, _page in window.tab_pages]
    assert keys == [
        "tab_settings",
        "tab_libraries",
        "tab_checkversion",
        "tab_search",
        "tab_duplicates",
        "tab_export",
    ]
    # The numbers in the labels follow the order, or they are worse than none.
    numbers = [window.tabs.tabText(i).split(" ")[0] for i in range(window.tabs.count())]
    assert numbers == ["1", "2", "3", "4", "5", "6"]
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


# -- the value lists behind every "…" button (O-37) --------------------------


def test_a_value_list_offers_what_the_index_holds(qt_app, index_with_a_library):
    window = MetaSearchWindow(index_path=index_with_a_library)
    offered = {value.value: value.count for value in window._offer("keyword")}
    assert offered == {"Urlaub": 1}
    assert {value.value for value in window._offer("camera")} == {"Canon EOS 70D", "Nikon Z6"}
    window.close()


def test_a_value_list_is_counted_under_the_other_criteria(qt_app, index_with_a_library):
    """What the window asks for is what the search will do, not the whole index."""
    window = MetaSearchWindow(index_path=index_with_a_library)
    assert {v.value for v in window._offer("camera")} == {"Canon EOS 70D", "Nikon Z6"}
    window.picked["keyword"] = ("Urlaub",)
    window.any_keywords_edit.setText("Urlaub")
    assert {v.value for v in window._offer("camera")} == {"Canon EOS 70D"}
    window.close()


def test_picked_values_match_exactly_and_typed_text_does_not(qt_app, index_with_a_library):
    """One box, two honest meanings -- and only ever one of them at a time.

    A value taken from the list came out of the index, so it is matched whole.
    Text somebody typed is a fragment, because a person cannot know how
    Lightroom spelled the camera. Typing into a box drops what the list put
    there, or a stale exact match would silently survive the retyping.
    """
    window = MetaSearchWindow(index_path=index_with_a_library)
    window.picked["camera"] = ("Canon EOS 70D",)
    window.camera_edit.setText("Canon EOS 70D")
    criteria = window.current_filter()
    assert criteria.cameras == ("Canon EOS 70D",)
    assert criteria.camera == ""

    window.camera_edit.setText("Canon")
    window.camera_edit.textEdited.emit("Canon")
    criteria = window.current_filter()
    assert criteria.cameras == ()
    assert criteria.camera == "Canon"
    window.close()


def test_a_field_without_a_contains_reads_its_box_as_exact_values(qt_app, index_with_a_library):
    """There is nothing to guess about a year, so typing one means that year."""
    window = MetaSearchWindow(index_path=index_with_a_library)
    window.year_edit.setText("2019, 2020")
    assert window.current_filter().years == ("2019", "2020")
    window.close()


def test_the_ranged_fields_are_carried_as_bands(qt_app, index_with_a_library):
    window = MetaSearchWindow(index_path=index_with_a_library)
    window.bands["iso"] = ("800-1600",)
    window._retranslate_bands()
    assert window.current_filter().iso_bands == ("800-1600",)
    assert "(1)" in window.band_buttons["iso"].text()
    window.close()


def test_clearing_forgets_the_picked_values_too(qt_app, index_with_a_library):
    """A box emptied while the choice behind it survived would search for it."""
    window = MetaSearchWindow(index_path=index_with_a_library)
    window.picked["camera"] = ("Canon EOS 70D",)
    window.camera_edit.setText("Canon EOS 70D")
    window.bands["iso"] = ("800-1600",)
    window.clear_criteria()
    assert window.picked == {}
    assert window.current_filter().is_empty
    window.close()


def test_the_value_dialog_ticks_what_is_already_chosen(qt_app, index_with_a_library):
    from lrcompanion.metasearch.gui.facets import FacetDialog

    window = MetaSearchWindow(index_path=index_with_a_library)
    dialog = FacetDialog(window, "Keywords", window._offer("keyword"), ("Urlaub",))
    assert dialog.chosen() == ["Urlaub"]
    dialog.filter_edit.setText("nothing-like-this-exists")
    assert all(dialog.list.item(i).isHidden() for i in range(dialog.list.count()))
    # Narrowing the view must not untick what was chosen before it was typed.
    assert dialog.chosen() == ["Urlaub"]
    dialog.filter_edit.setText("")
    dialog._set_all(False)
    assert dialog.chosen() == []
    dialog._set_all(True)
    assert dialog.chosen() == ["Urlaub"]
    dialog.close()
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
    window.close()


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

    # Making one is its own action: "Save" writes into the profile that is
    # chosen, and there is none yet.
    monkeypatch.setattr(
        gui_app.QInputDialog, "getText", staticmethod(lambda *a, **k: ("My profile", True))
    )
    window.new_profile()
    assert window.current_profile() == "My profile"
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


def test_several_profiles_over_the_same_libraries(qt_app, index_with_a_library, monkeypatch):
    """Andreas: "I would not know how to start a new one."

    He was right not to. The only way was to press Save and type a name that
    was not in use -- the same trap the folder window had, and the reason
    making one is its own button there. Two searches over one set of library
    folders is the ordinary case, not an exotic one.
    """
    from lrcompanion.metasearch.gui import app as gui_app
    from lrcompanion.metasearch.gui.profiles import list_profiles, load_profile

    window = MetaSearchWindow(index_path=index_with_a_library)
    window._remember_root("/Volumes/Photos")

    names = iter(["Lila", "Fünf Sterne"])
    monkeypatch.setattr(
        gui_app.QInputDialog, "getText", staticmethod(lambda *a, **k: (next(names), True))
    )

    window.color_edit.setText("Lila")
    window.new_profile()
    window.color_edit.clear()
    window.rating_combo.setCurrentIndex(5)
    window.new_profile()

    assert list_profiles() == ["Fünf Sterne", "Lila"]
    # The library folders were typed once and belong to both.
    assert load_profile("Lila").scan_roots == ["/Volumes/Photos"]
    assert load_profile("Fünf Sterne").scan_roots == ["/Volumes/Photos"]
    assert load_profile("Lila").filter.colors == ("Lila",)
    assert load_profile("Fünf Sterne").filter.min_rating == 5
    window.close()


def test_saving_needs_a_profile_chosen_and_says_which_button_makes_one(
    qt_app, index_with_a_library, monkeypatch
):
    from lrcompanion.metasearch.gui import app as gui_app

    window = MetaSearchWindow(index_path=index_with_a_library)
    window._refresh_profiles()
    assert window.current_profile() == ""
    assert window.profile_new_button.isEnabled()
    for button in (
        window.profile_load_button,
        window.profile_save_button,
        window.profile_delete_button,
        window.profile_export_button,
    ):
        assert not button.isEnabled()

    seen = []
    monkeypatch.setattr(
        gui_app.QMessageBox, "information", staticmethod(lambda *a, **k: seen.append(a[-1]))
    )
    window.save_profile()
    assert seen == [tr_text("profile_pick_first")]
    window.close()


def test_a_new_profile_never_replaces_one_without_asking(qt_app, index_with_a_library, monkeypatch):
    from lrcompanion.metasearch.gui import app as gui_app
    from lrcompanion.metasearch.gui.profiles import SearchProfile, load_profile, save_profile

    save_profile(SearchProfile(name="Vorhanden", export_target="/keep"))
    window = MetaSearchWindow(index_path=index_with_a_library)
    window._refresh_profiles()
    monkeypatch.setattr(
        gui_app.QInputDialog, "getText", staticmethod(lambda *a, **k: ("Vorhanden", True))
    )
    monkeypatch.setattr(
        gui_app.QMessageBox, "question", staticmethod(lambda *a, **k: gui_app.QMessageBox.Cancel)
    )
    window.new_profile()
    assert load_profile("Vorhanden").export_target == "/keep"

    monkeypatch.setattr(
        gui_app.QMessageBox, "question", staticmethod(lambda *a, **k: gui_app.QMessageBox.Yes)
    )
    window.export_edit.setText("/elsewhere")
    window.new_profile()
    assert load_profile("Vorhanden").export_target == "/elsewhere"
    window.close()


def test_deleting_a_profile_removes_it_from_the_list(qt_app, index_with_a_library, monkeypatch):
    from lrcompanion.metasearch.gui import app as gui_app
    from lrcompanion.metasearch.gui.profiles import SearchProfile, save_profile

    save_profile(SearchProfile(name="Temp"))
    window = MetaSearchWindow(index_path=index_with_a_library)
    window.profile_combo.setCurrentText("Temp")
    assert window.current_profile() == "Temp"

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


# -- what only the catalog knows: flags, edits, the keyword tree (O-38) -------


@pytest.fixture
def index_with_decisions(builder, tmp_path):
    nature = builder.add_keyword("Nature")
    bird = builder.add_keyword("Bird", parent=nature)
    kept = builder.add_photo("A0001.CR2", pick=1, edited=True)
    builder.add_photo("A0002.CR2", pick=-1, edited=False)
    builder.tag(kept, bird)
    path = tmp_path / "index.db"
    with Index.open(path) as index:
        scan([builder.catalog_path], index)
    return str(path)


def test_the_flag_is_offered_in_the_reader_s_language(qt_app, index_with_decisions):
    """The filter keeps the word, the reader sees their own."""
    window = MetaSearchWindow(language="de", index_path=index_with_decisions)
    offered = window._readable(window._offer("pick"))
    assert {value.value for value in offered} == {"picked", "rejected"}
    assert {value.label for value in offered} == {"markiert", "abgelehnt"}
    window.close()


def test_searching_by_flag_and_edit_state(qt_app, index_with_decisions):
    window = MetaSearchWindow(index_path=index_with_decisions)
    window.picked["pick"] = ("rejected",)
    window.pick_edit.setText("rejected")
    window.picked["edited"] = ("untouched",)
    window.edited_edit.setText("untouched")
    criteria = window.current_filter()
    assert criteria.picks == ("rejected",)
    assert criteria.edits == ("untouched",)
    window.close()


def test_the_keyword_branch_is_shown_as_a_tree(qt_app, index_with_decisions):
    from lrcompanion.metasearch.gui.facets import FacetDialog

    window = MetaSearchWindow(index_path=index_with_decisions)
    dialog = FacetDialog(
        window, "Branch", window._offer("keyword_path"), ("Nature",), hierarchical=True
    )
    paths = [str(item.data(0, Qt.UserRole)) for item in dialog._nodes()]
    assert sorted(paths) == ["Nature", "Nature|Bird"]
    # Ticking a branch does not tick what is below it: the search already means
    # "here or anywhere below".
    assert dialog.chosen() == ["Nature"]
    # Narrowing keeps the way to a match visible, or the match cannot be seen.
    dialog.filter_edit.setText("Bird")
    shown = {str(i.data(0, Qt.UserRole)) for i in dialog._nodes() if not i.isHidden()}
    assert shown == {"Nature", "Nature|Bird"}
    dialog.close()
    window.close()


def test_a_library_read_before_this_revision_says_so(qt_app, index_with_decisions):
    """An empty list that explains itself beats one that looks like an answer."""
    from lrcompanion.metasearch.store import Index as OpenIndex

    with OpenIndex.open(index_with_decisions, create=False) as index:
        index.db.execute("update catalogs set detail = 1")
        index.db.commit()
    window = MetaSearchWindow(language="de", index_path=index_with_decisions)
    window._warn_if_partly_read("pick")
    assert "Flags" in window.log_view.toPlainText()
    # Every other field is unaffected, and says nothing.
    window.log_view.clear()
    window._warn_if_partly_read("camera")
    assert window.log_view.toPlainText() == ""
    window.close()


# -- keeping the index up to date, from the window (O-39) --------------------


def test_the_window_offers_four_ways_to_keep_the_index_current(qt_app, index_with_a_library):
    window = MetaSearchWindow(language="de", index_path=index_with_a_library)
    assert [
        button.text()
        for button in (
            window.refresh_all_button,
            window.refresh_stale_button,
            window.rebuild_button,
            window.discard_button,
        )
    ] == ["Alles auffrischen", "Nur Veraltete nachholen", "Neu aufbauen…", "Alles verwerfen…"]
    window.close()


def test_refreshing_needs_no_folder_to_be_chosen(qt_app, index_with_a_library):
    """The index already recorded where every library was."""
    from lrcompanion.metasearch.scan import known_catalogs
    from lrcompanion.metasearch.store import Index as OpenIndex

    with OpenIndex.open(index_with_a_library, create=False) as index:
        here, gone = known_catalogs(index)
    assert len(here) == 1 and gone == []


def test_nothing_is_discarded_without_being_asked(qt_app, index_with_a_library, monkeypatch):
    """Both destructive buttons ask, and a "no" changes nothing."""
    from PySide6.QtWidgets import QMessageBox

    from lrcompanion.metasearch.store import Index as OpenIndex

    window = MetaSearchWindow(index_path=index_with_a_library)
    asked = []

    def refuse(*args, **kwargs):
        asked.append(args[2] if len(args) > 2 else "")
        return QMessageBox.No

    monkeypatch.setattr(QMessageBox, "question", staticmethod(refuse))
    window.do_discard()
    window.do_rebuild()
    assert len(asked) == 2
    with OpenIndex.open(index_with_a_library, create=False) as index:
        assert index.counts()["photos"] == 2
    window.close()


# -- the revision, where the eye actually goes (O-40) ------------------------


def test_every_window_shows_the_revision_in_its_masthead(qt_app):
    """It was only ever in the status bar: small, grey, at the very bottom edge.

    True for all four windows, and true enough that Andreas asked for the
    revision to be shown at all. It is now beside the tool's name as well, and
    the status bar keeps it.
    """
    from lrcompanion.gui.app import MainWindow
    from lrcompanion.linkrepair.gui.app import LinkRepairWindow
    from lrcompanion.version import REVISION

    for make in (Launcher, MetaSearchWindow, LinkRepairWindow, MainWindow):
        window = make()
        assert window.revision_label.text() == REVISION
        assert REVISION in window.statusBar().currentMessage()
        # The suite is named in every one of them, so a screenshot says which
        # program it came from.
        assert "LR-CompanionSuite" in window.statusBar().currentMessage()
        window.close()


# -- the export's last step: one catalog instead of several (O-40) ----------


def test_the_merge_step_is_off_until_it_is_asked_for(qt_app, index_with_a_library):
    window = MetaSearchWindow(language="de", index_path=index_with_a_library)
    assert not window.merge_check.isChecked()
    assert not window.merged_name_edit.isEnabled()
    window.merge_check.setChecked(True)
    # Enabled, and pre-filled -- a name is required and an empty box is a trap.
    assert window.merged_name_edit.isEnabled()
    assert window.merged_name_edit.text() == "Auswahl"
    window.close()


def test_the_export_settings_travel_in_a_profile(qt_app, index_with_a_library, tmp_path):
    """Retyping the suffix and the target name every time is the chore a
    profile exists to remove."""
    from lrcompanion.metasearch.gui.profiles import SearchProfile, load_profile, save_profile

    window = MetaSearchWindow(index_path=index_with_a_library)
    window.suffix_edit.setText("-Auslese")
    window.merge_check.setChecked(True)
    window.merged_name_edit.setText("Island")
    saved = SearchProfile(
        name="test",
        filter=window.current_filter(),
        export_target=window.export_edit.text(),
        export_with_data=window.with_data_check.isChecked(),
        export_suffix=window.suffix_edit.text(),
        export_merge=window.merge_check.isChecked(),
        export_merged_name=window.merged_name_edit.text(),
    )
    save_profile(saved, tmp_path)
    back = load_profile("test", tmp_path)
    assert (back.export_suffix, back.export_merge, back.export_merged_name) == (
        "-Auslese",
        True,
        "Island",
    )
    window.close()


# -- every tile opens its tool, and every description fits (O-42) ------------


def test_every_tool_in_the_list_can_actually_be_opened(qt_app):
    """The launcher used to match on the key in a chain of elif.

    A fourth tool was added to TOOLS, the chain was not, and its tile did
    nothing at all when clicked -- silently, because the chain ended in a bare
    return. The tool names its own window now, and this checks that every one
    of them resolves.
    """
    import importlib

    from lrcompanion.suite import TOOLS

    for tool in TOOLS:
        assert tool.window, tool.key
        module_name, _, class_name = tool.window.partition(":")
        assert hasattr(importlib.import_module(module_name), class_name), tool.key


def test_clicking_a_tile_opens_a_window(qt_app):
    window = Launcher()
    for tile in window.tiles:
        window.open_tool(tile.tool.key)
    assert len(window.windows) == len(window.tiles)
    for opened in window.windows:
        opened.close()
    window.close()


def test_a_tool_whose_window_is_missing_says_so_rather_than_nothing(qt_app, monkeypatch):
    """A tile that does nothing is the worst of both worlds."""
    from PySide6.QtWidgets import QMessageBox

    warned = []
    monkeypatch.setattr(
        QMessageBox,
        "warning",
        staticmethod(lambda *a, **k: warned.append(a[2] if len(a) > 2 else "")),
    )
    window = Launcher()
    window.open_tool("no-such-tool")
    assert warned
    assert window.windows == []
    window.close()


def test_every_tile_shows_its_whole_description(qt_app):
    """The tiles had a fixed height, and the fourth tool's description was the
    one that no longer fitted -- cut off after two and a half of three lines."""
    window = Launcher()
    window.show()
    for _ in range(30):
        QCoreApplication.processEvents()
    for tile in window.tiles:
        label = tile.what
        needed = label.heightForWidth(label.width())
        assert label.height() >= needed, tile.tool.name
    window.close()


def test_the_check_tab_can_read_the_index_again(qt_app, index_with_a_library):
    """Andreas upgraded his libraries and the list would not come up to date.

    The tab reads the catalogs, so an upgrade shows at once -- but everything
    else in the window reads the index, which still held the old version, and
    there was no way from that tab to do anything about it.
    """
    from lrcompanion.metasearch.store import Index as OpenIndex

    with OpenIndex.open(index_with_a_library, create=False) as index:
        index.db.execute("update catalogs set schema_version = '1500000'")
        index.db.commit()

    window = MetaSearchWindow(language="de", index_path=index_with_a_library)
    window.do_checkversion()
    assert window.cv_reread_button.isEnabled()
    assert "aktualisiert" in window.cv_summary.text()
    # The note is in the table too, which is where somebody looks first.
    notes = [window.cv_table.item(row, 5).text() for row in range(window.cv_table.rowCount())]
    assert any("Einlesen" in note for note in notes)
    window.close()


def test_the_check_tab_reports_health_only_when_it_is_asked_to(qt_app, index_with_a_library):
    """O-18 in LR-MetaSearch: one of the checks goes to the disk."""
    window = MetaSearchWindow(index_path=index_with_a_library)
    window.do_checkversion()
    assert window.cv_health.text() == ""

    window.cv_health_check.setChecked(True)
    window.do_checkversion()
    assert "nothing to report" in window.cv_health.text()
    window.close()


def test_the_check_tab_adds_the_findings_up_across_libraries(qt_app, index_with_a_library, builder):
    """One line per kind, not per library: which library is in the table."""
    from lrcompanion.checkversion.inspect import Counts, Health, Report

    window = MetaSearchWindow(index_path=index_with_a_library)
    ill = Health(missing_files=7, duplicate_names=1, checked=5)
    reports = [
        Report(builder.catalog_path, "A", "18.0.0", Counts(), health=ill),
        Report(builder.catalog_path, "B", "18.0.0", Counts(), health=ill),
    ]
    said = window._say_health(reports)
    assert "14 files not where the catalog says" in said
    assert "2 duplicate names in one folder" in said
    window.close()


def test_the_search_window_can_hand_a_profile_over_and_take_one_back(
    qt_app, index_with_a_library, tmp_path, monkeypatch
):
    """O-19, through the window: the same two buttons as the folder tool."""
    from lrcompanion.metasearch.gui import app as gui_app
    from lrcompanion.metasearch.gui.profiles import list_profiles, profiles_dir

    window = MetaSearchWindow(index_path=index_with_a_library)
    window.keywords_edit.setText("Urlaub")
    monkeypatch.setattr(
        gui_app.QInputDialog, "getText", staticmethod(lambda *a, **k: ("Reise", True))
    )
    window.new_profile()
    assert "Reise" in list_profiles()

    handed_over = tmp_path / "reise.lrms-profile.json"
    monkeypatch.setattr(
        gui_app.QFileDialog, "getSaveFileName", staticmethod(lambda *a, **k: (str(handed_over), ""))
    )
    window.export_profile()
    assert handed_over.is_file()

    # Arriving somewhere the profile is not yet known.
    for stale in profiles_dir().glob("*.json"):
        stale.unlink()
    window._refresh_profiles()
    monkeypatch.setattr(
        gui_app.QFileDialog, "getOpenFileName", staticmethod(lambda *a, **k: (str(handed_over), ""))
    )
    window.import_profile()
    assert list_profiles() == ["Reise"]
    window.profile_combo.setCurrentText("Reise")
    window.load_profile()
    assert window.keywords_edit.text() == "Urlaub"
    window.close()


# -- the export, when something of that name is already there ----------------


def _occupy(path):
    """Put an older export where this one would write, folder and all."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("an older export", encoding="utf-8")


def _press(monkeypatch, label_key):
    """Make the clash dialog answer with the button carrying that label.

    By its label rather than its position: the dialog is built with
    addButton, and a test that picked buttons[1] would go on passing while
    somebody reordered them.
    """
    from lrcompanion.metasearch.gui import app as gui_app

    wanted = SEARCH_TEXT[label_key][0] if label_key else ""
    pressed = {}

    def fake_exec(self):
        pressed["button"] = None
        for button in self.buttons():
            if button.text().replace("&", "") == wanted:
                pressed["button"] = button
        return 0

    monkeypatch.setattr(gui_app.QMessageBox, "exec", fake_exec, raising=False)
    monkeypatch.setattr(
        gui_app.QMessageBox, "clickedButton", lambda self: pressed.get("button"), raising=False
    )
    return pressed


def test_a_folder_that_merely_holds_something_is_no_longer_refused(
    qt_app, index_with_a_library, tmp_path
):
    """It used to refuse any non-empty folder, which is not the question.

    What matters is whether a *name this export would take* is already there.
    A folder with somebody's notes in it is nobody's business but theirs.
    """
    window = MetaSearchWindow(index_path=index_with_a_library)
    window.keywords_edit.setText("Urlaub")
    window.do_search()
    assert pump(lambda: bool(window.hits))

    out = tmp_path / "out"
    out.mkdir()
    (out / "notes.txt").write_text("unrelated", encoding="utf-8")
    window.export_edit.setText(str(out))
    assert window._make_room(window._all_matching_ids()) == (out, False, False)
    window.close()


def test_an_export_over_a_catalog_of_that_name_asks_first(
    qt_app, index_with_a_library, tmp_path, monkeypatch
):
    """Andreas: a folder already holding files of the same name should ask."""

    window = MetaSearchWindow(index_path=index_with_a_library)
    window.keywords_edit.setText("Urlaub")
    window.do_search()
    assert pump(lambda: bool(window.hits))

    out = tmp_path / "out"
    out.mkdir()
    window.export_edit.setText(str(out))
    ids = window._all_matching_ids()
    taken = window._would_write(ids, out)
    assert taken
    _occupy(taken[0])

    # Cancelled: nothing is decided and nothing is touched.
    _press(monkeypatch, None)
    assert window._make_room(ids) is None
    assert taken[0].read_text(encoding="utf-8") == "an older export"

    # Replaced: the export is told it may, and the file is still there to be
    # cleared by the run itself rather than behind the operator's back.
    _press(monkeypatch, "export_overwrite")
    assert window._make_room(ids) == (out, True, False)
    assert taken[0].exists()
    window.close()


def test_lightrooms_previews_go_only_when_ticked(
    qt_app, index_with_a_library, tmp_path, monkeypatch
):
    """Named in the dialog, kept by default, and the tick reaches the disk (O-44)."""
    from lrcompanion.metasearch.gui import app as gui_app

    window = MetaSearchWindow(index_path=index_with_a_library)
    window.keywords_edit.setText("Urlaub")
    window.do_search()
    assert pump(lambda: bool(window.hits))
    out = tmp_path / "out"
    out.mkdir()
    window.export_edit.setText(str(out))
    catalog = window._would_write(window._all_matching_ids(), out)[0]
    _occupy(catalog)
    store = catalog.with_name(catalog.stem + " Previews.lrdata")
    store.mkdir()
    (store / "one.lrprev").write_bytes(b"picture")

    _press(monkeypatch, "export_overwrite")
    answer = gui_app.QMessageBox.exec
    seen = []

    def run(tick):
        def fake(box):
            seen.append((box.informativeText(), box.checkBox().isChecked()))
            box.checkBox().setChecked(tick)
            return answer(box)

        monkeypatch.setattr(gui_app.QMessageBox, "exec", fake, raising=False)
        monkeypatch.setattr(
            gui_app.QMessageBox, "question", staticmethod(lambda *a, **k: gui_app.QMessageBox.Yes)
        )
        before = len(window.export_view.toPlainText())
        window.do_export()
        assert pump(lambda: window.export_button.isEnabled())
        assert len(window.export_view.toPlainText()) >= before

    run(False)
    assert store.name in seen[0][0]
    assert seen[0][1] is False, "kept unless somebody says otherwise"
    assert store.is_dir()
    assert catalog.stat().st_size > 1000, "the catalog itself was replaced"
    run(True)
    assert not store.exists()
    assert catalog.exists()
    window.close()


def test_a_catalog_open_in_lightroom_cannot_be_replaced(
    qt_app, index_with_a_library, tmp_path, monkeypatch
):
    window = MetaSearchWindow(index_path=index_with_a_library)
    window.keywords_edit.setText("Urlaub")
    window.do_search()
    assert pump(lambda: bool(window.hits))
    out = tmp_path / "out"
    out.mkdir()
    window.export_edit.setText(str(out))
    ids = window._all_matching_ids()
    catalog = window._would_write(ids, out)[0]
    _occupy(catalog)
    catalog.with_name(catalog.name + ".lock").write_text("", encoding="utf-8")
    _press(monkeypatch, "export_overwrite")
    assert window._make_room(ids) is None
    assert catalog.exists()
    window.close()


def test_the_operator_can_send_the_export_somewhere_else(
    qt_app, index_with_a_library, tmp_path, monkeypatch
):
    window = MetaSearchWindow(index_path=index_with_a_library)
    window.keywords_edit.setText("Urlaub")
    window.do_search()
    assert pump(lambda: bool(window.hits))

    out = tmp_path / "out"
    out.mkdir()
    window.export_edit.setText(str(out))
    ids = window._all_matching_ids()
    _occupy(window._would_write(ids, out)[0])

    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    _press(monkeypatch, "export_other_folder")
    monkeypatch.setattr(
        MetaSearchWindow,
        "pick_export_folder",
        lambda self: self.export_edit.setText(str(elsewhere)),
    )
    assert window._make_room(ids) == (elsewhere, False, False)
    window.close()


def test_the_operator_can_call_the_copies_something_else(
    qt_app, index_with_a_library, tmp_path, monkeypatch
):
    from lrcompanion.metasearch.gui import app as gui_app

    window = MetaSearchWindow(index_path=index_with_a_library)
    window.keywords_edit.setText("Urlaub")
    window.do_search()
    assert pump(lambda: bool(window.hits))

    out = tmp_path / "out"
    out.mkdir()
    window.export_edit.setText(str(out))
    ids = window._all_matching_ids()
    _occupy(window._would_write(ids, out)[0])

    _press(monkeypatch, "export_other_name")
    monkeypatch.setattr(
        gui_app.QInputDialog, "getText", staticmethod(lambda *a, **k: ("-zweiter-Versuch", True))
    )
    assert window._make_room(ids) == (out, False, False)
    assert window.suffix_edit.text() == "-zweiter-Versuch"
    window.close()


# -- the export's last step, when it does not happen -------------------------


@pytest.fixture
def index_with_two_libraries(builder, tmp_path):
    """Two libraries, both with a photograph the same search finds."""
    from conftest import CatalogBuilder

    # Both carry an AI mask, so a merge really does have something to lose --
    # which is what the export's last step has to ask about.
    builder.add_photo("A0001.CR2", "2019-03-03T10:00:00", camera="Canon EOS 70D", has_ai_masks=True)
    second = tmp_path / "other"
    second.mkdir()
    other = CatalogBuilder(second, catalog_name="second.lrcat")
    other.add_photo("B0001.CR2", "2019-03-04T10:00:00", camera="Canon EOS 70D", has_ai_masks=True)
    other.close()
    path = tmp_path / "two.db"
    with Index.open(path) as index:
        scan([builder.catalog_path, other.catalog_path], index)
    return str(path)


def _mask_store(catalog, *names):
    """A stand-in for Lightroom's ``.lrcat-data``, as in test_merge.py."""
    from pathlib import Path as P

    directory = P(str(catalog) + "-data")
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "CURRENT").write_text("MANIFEST-000001\n", encoding="utf-8")
    for name in names:
        (directory / name).write_bytes(b"mask data")


def test_a_merge_that_did_not_happen_is_never_reported_as_a_finished_export(
    qt_app, index_with_two_libraries, tmp_path, monkeypatch
):
    """Andreas ticked the merge, ran his "lila" export, and got four copies.

    Four of his libraries keep masking data, only one such store can come
    along, and the merge refused -- correctly. But the refusal went into the
    log pane and the window then said "export finished", so the step he had
    asked for looked as though it had simply not run.
    """
    from lrcompanion.metasearch.gui import app as gui_app

    window = MetaSearchWindow(index_path=index_with_two_libraries)
    window.camera_edit.setText("Canon")
    window.do_search()
    assert pump(lambda: window.total == 2)

    out = tmp_path / "out"
    window.export_edit.setText(str(out))
    window.merge_check.setChecked(True)
    window.merged_name_edit.setText("Zusammen")
    monkeypatch.setattr(
        gui_app.QMessageBox, "question", staticmethod(lambda *a, **k: gui_app.QMessageBox.Yes)
    )
    window.do_export()
    assert pump(lambda: "Auswahl" in window.export_view.toPlainText())
    assert pump(lambda: (out / "Zusammen.lrcat").exists())
    window.close()


def test_the_window_offers_to_merge_anyway_when_masks_are_in_the_way(
    qt_app, index_with_two_libraries, tmp_path, monkeypatch
):
    """The one refusal a person can overturn, so the window has to ask.

    Losing one library's masks may be perfectly acceptable -- the photographs,
    develop settings, keywords and collections all come across either way --
    but it is not a decision this can take on somebody's behalf.
    """
    from lrcompanion.metasearch.gui import app as gui_app
    from lrcompanion.metasearch.gui.workers import ExportWorker, Unmerged
    from lrcompanion.metasearch.merge import MaskedPhoto

    out = tmp_path / "out"
    window = MetaSearchWindow(index_path=index_with_two_libraries)
    window.export_edit.setText(str(out))
    window.with_data_check.setChecked(True)

    # Write the reduced copies the way an export would, then give both a mask
    # store, as Andreas's libraries have.
    ExportWorker(_every_photo(index_with_two_libraries), str(out), index_with_two_libraries).run()
    copies = sorted((out / COPIES_FOLDER).glob("*.lrcat"))
    assert len(copies) == 2
    for copy in copies:
        _mask_store(copy, "000001.blob")

    asked = []

    def question(_window, _title, text, *rest):
        asked.append(text)
        return gui_app.QMessageBox.Yes

    monkeypatch.setattr(gui_app.QMessageBox, "question", staticmethod(question))
    # The merge that follows loses AI mask data, so the window shows how to
    # compute it again -- a modal box, which a headless test must not wait on.
    guided = []
    monkeypatch.setattr(MetaSearchWindow, "show_recompute_guide", lambda self, *a: guided.append(a))
    window._merge_skipped(
        Unmerged(
            "masks",
            "several keep masking data",
            tuple(copies),
            copies[0].name,
            9,
            out / "Zusammen.lrcat",
            (MaskedPhoto("second-Auswahl", "B0001.CR2", "/photos/", True, True),),
        )
    )
    assert asked and "Zusammen.lrcat" in asked[0]
    assert copies[0].name in asked[0]
    assert pump(lambda: (out / "Zusammen.lrcat").exists())
    assert tr_text("merge_not_done") in window.export_view.toPlainText()
    assert pump(lambda: bool(guided)), "the recompute guide was not offered"
    window.close()


def test_declining_the_merge_leaves_the_copies_and_says_what_to_do(
    qt_app, index_with_two_libraries, tmp_path, monkeypatch
):
    from lrcompanion.metasearch.gui import app as gui_app
    from lrcompanion.metasearch.gui.workers import Unmerged

    out = tmp_path / "out"
    out.mkdir()
    window = MetaSearchWindow(index_path=index_with_two_libraries)
    monkeypatch.setattr(
        gui_app.QMessageBox, "question", staticmethod(lambda *a, **k: gui_app.QMessageBox.Cancel)
    )
    window._merge_skipped(
        Unmerged(
            "masks", "several keep masking data", (), "one.lrcat", 0, out / "Zusammen.lrcat", ()
        )
    )
    assert not (out / "Zusammen.lrcat").exists()
    assert tr_text("merge_masks_declined") in window.export_view.toPlainText()
    window.close()


def test_the_worker_reports_the_mask_refusal_rather_than_swallowing_it(
    qt_app, index_with_two_libraries, tmp_path
):
    """End to end on the worker: the export finishes, the merge does not.

    The export copies each library's whole ``.lrcat-data`` beside the reduced
    copy, so two libraries with masks give two copies with masks -- which is
    exactly Andreas's case, four times over.
    """
    from lrcompanion.metasearch.gui.workers import ExportWorker
    from lrcompanion.metasearch.store import Index as OpenIndex

    with OpenIndex.open(index_with_two_libraries, create=False) as index:
        for catalog in index.catalogs():
            _mask_store(catalog.full_path, "000001.blob")

    out = tmp_path / "out"
    worker = ExportWorker(
        _every_photo(index_with_two_libraries),
        str(out),
        index_with_two_libraries,
        merged_name="Zusammen",
    )
    outcome = []
    worker.finished.connect(outcome.append)
    worker.run()

    assert outcome
    results, merged, unmerged = outcome[0]
    assert len([r for r in results if str(r.target)]) == 2
    assert merged is None
    assert not (out / "Zusammen.lrcat").exists()
    assert unmerged is not None and unmerged.reason == "masks"
    assert len(unmerged.sources) == 2
    assert unmerged.target.name == "Zusammen.lrcat"


def test_the_worker_merges_anyway_when_the_loss_is_accepted(
    qt_app, index_with_two_libraries, tmp_path
):
    from lrcompanion.metasearch.gui.workers import ExportWorker
    from lrcompanion.metasearch.store import Index as OpenIndex

    with OpenIndex.open(index_with_two_libraries, create=False) as index:
        for catalog in index.catalogs():
            _mask_store(catalog.full_path, "000001.blob")

    out = tmp_path / "out"
    worker = ExportWorker(
        _every_photo(index_with_two_libraries),
        str(out),
        index_with_two_libraries,
        merged_name="Zusammen",
        accept_mask_loss=True,
    )
    outcome = []
    worker.finished.connect(outcome.append)
    worker.run()

    _results, merged, unmerged = outcome[0]
    assert unmerged is None
    assert merged is not None and merged.photographs == 2
    assert (out / "Zusammen.lrcat").exists()


def test_a_merge_of_one_library_says_so_rather_than_nothing(
    qt_app, index_with_a_library, tmp_path, monkeypatch
):
    from lrcompanion.metasearch.gui import app as gui_app

    window = MetaSearchWindow(index_path=index_with_a_library)
    seen = []
    monkeypatch.setattr(
        gui_app.QMessageBox, "information", staticmethod(lambda *a, **k: seen.append(a[-1]))
    )
    from lrcompanion.metasearch.gui.workers import Unmerged

    window._merge_skipped(Unmerged("one"))
    assert seen and tr_text("merge_only_one") in seen[0]
    assert tr_text("merge_not_done") in window.export_view.toPlainText()
    window.close()


def _every_photo(index_path):
    from lrcompanion.metasearch.query import Filter, search

    with Index.open(index_path, create=False) as index:
        return [hit.photo_id for hit in search(index, Filter(cameras=("Canon EOS 70D",)))]


def tr_text(key, language="en"):
    from lrcompanion.metasearch.gui.i18n import tr

    return tr(key, language)


def _stars_dialog():
    from lrcompanion.metasearch.facets import Value
    from lrcompanion.metasearch.gui.facets import FacetDialog

    dialog = FacetDialog(
        None, "Sterne", [Value(str(n), str(n), 10) for n in range(6)], language="de"
    )
    dialog.show()
    QCoreApplication.processEvents()
    return dialog


def test_a_click_on_the_row_ticks_it_not_only_on_the_box(qt_app):
    """Andreas: "I can only choose all or nothing."

    Qt toggles a row only when the click lands on the indicator, which in the
    macOS style is a dozen pixels at the far left. Anybody clicks the text,
    and nothing happened -- so only "all" and "none" did anything.
    """
    from PySide6.QtCore import QPoint
    from PySide6.QtTest import QTest

    dialog = _stars_dialog()
    row = dialog.list.item(2)
    where = dialog.list.visualItemRect(row)

    QTest.mouseClick(dialog.list.viewport(), Qt.LeftButton, Qt.NoModifier, where.center())
    QCoreApplication.processEvents()
    assert dialog.chosen() == ["2"]

    # On the box itself it toggles exactly once -- not once by Qt and once
    # more by the dialog, which would cancel out and look like the same bug.
    box = QPoint(where.left() + 8, where.center().y())
    QTest.mouseClick(dialog.list.viewport(), Qt.LeftButton, Qt.NoModifier, box)
    QCoreApplication.processEvents()
    assert dialog.chosen() == []

    for number in (1, 4, 5):
        rect = dialog.list.visualItemRect(dialog.list.item(number))
        QTest.mouseClick(dialog.list.viewport(), Qt.LeftButton, Qt.NoModifier, rect.center())
    QCoreApplication.processEvents()
    assert dialog.chosen() == ["1", "4", "5"]
    dialog.close()


def test_the_space_bar_ticks_the_current_row(qt_app):
    from PySide6.QtTest import QTest

    dialog = _stars_dialog()
    dialog.list.setCurrentRow(3)
    QTest.keyClick(dialog.list, Qt.Key_Space)
    QCoreApplication.processEvents()
    assert dialog.chosen() == ["3"]
    dialog.close()


def test_the_tick_box_is_still_drawn(qt_app):
    """Qt no longer toggles the rows itself; it still has to show the box."""
    from PySide6.QtWidgets import QStyleOptionViewItem

    dialog = _stars_dialog()
    item = dialog.list.item(0)
    option = QStyleOptionViewItem()
    dialog.list.itemDelegate().initStyleOption(option, dialog.list.indexFromItem(item))
    assert option.features & QStyleOptionViewItem.HasCheckIndicator
    dialog.close()


def test_every_row_can_show_its_tick_box(qt_app):
    """The macOS style of Qt 6.10 drew the box for the first row and no other.

    Every list offered one box above a column of bare values -- Andreas's
    "only one checkbox" -- and nothing a headless test sees, because the tests
    run in the Fusion style already. So what is checked here is the decision:
    the value lists are drawn in Fusion on every platform, and the style object
    stays alive as long as the dialog does.
    """
    from lrcompanion.metasearch.facets import Value
    from lrcompanion.metasearch.gui.facets import FacetDialog

    dialog = _stars_dialog()
    # Checked as the decision, not as what ``style()`` happens to return. Two
    # things get in the way of the obvious assertion. Qt clears a style's
    # objectName once that style becomes the application's, so the *name* was
    # "fusion" or "" depending on which tests had run before this one. And an
    # application stylesheet -- which a colour scheme sets -- makes Qt wrap
    # each widget's style in a proxy at polish time, so the *object* is no
    # longer the one that was handed over. The Fusion drawing survives both:
    # the proxy sits on top of the style the widget was given.
    assert dialog.list.testAttribute(Qt.WA_SetStyle)
    assert dialog._plain_style.objectName().lower() == "fusion"
    dialog.close()

    tree = FacetDialog(None, "K", [Value("A", "A", 1)], language="de", hierarchical=True)
    assert tree.tree.testAttribute(Qt.WA_SetStyle)
    assert tree._plain_style.objectName().lower() == "fusion"
    tree.close()


def test_a_click_on_a_keyword_branch_ticks_it(qt_app):
    from PySide6.QtTest import QTest

    from lrcompanion.metasearch.facets import Value
    from lrcompanion.metasearch.gui.facets import FacetDialog

    dialog = FacetDialog(
        None,
        "Stichwörter",
        [Value(p, p, 3) for p in ("Reisen", "Reisen|Italien")],
        language="de",
        hierarchical=True,
    )
    dialog.show()
    QCoreApplication.processEvents()
    top = dialog.tree.topLevelItem(0)
    QTest.mouseClick(
        dialog.tree.viewport(),
        Qt.LeftButton,
        Qt.NoModifier,
        dialog.tree.visualItemRect(top).center(),
    )
    QCoreApplication.processEvents()
    assert dialog.chosen() == ["Reisen"]
    dialog.close()


def test_masks_and_edits_are_chosen_in_the_search_tab(qt_app, index_with_a_library, monkeypatch):
    """Andreas: a selection criterion for what was done to a photograph.

    Chosen from the list only -- the box shows the words and takes no typing,
    because "Himmel" typed by hand would mean nothing to a search that keeps
    ``ai_sky``.
    """
    from lrcompanion.metasearch.gui import app as gui_app

    window = MetaSearchWindow(language="de", index_path=index_with_a_library)
    assert window.mask_edit.isReadOnly()
    assert window.edit_aspect_edit.isReadOnly()

    answers = iter([["ai_sky", "ai_subject"], ["grayscale"]])
    monkeypatch.setattr(gui_app, "pick_values", lambda *a, **k: next(answers))
    window._pick("mask", window.mask_edit)
    window._pick("edit", window.edit_aspect_edit)

    criteria = window.current_filter()
    assert criteria.mask_kinds == ("ai_sky", "ai_subject")
    assert criteria.edit_aspects == ("grayscale",)
    assert window.mask_edit.text() == "KI: Himmel, KI: Motiv"
    assert window.edit_aspect_edit.text() == "Schwarzweiß"

    # And back out of a profile the same way.
    window.clear_criteria()
    assert window.current_filter().mask_kinds == ()
    window._apply_filter(criteria)
    assert window.current_filter().mask_kinds == ("ai_sky", "ai_subject")
    assert window.mask_edit.text() == "KI: Himmel, KI: Motiv"
    window.close()


@pytest.mark.parametrize("language", ["de", "en"])
def test_every_search_criterion_is_visible_without_scrolling(qt_app, language):
    """The Masks / Edits row Andreas asked for sat below the visible edge.

    The area's height was a number, 330, set when the form was smaller. It is
    asked of the form now, and again once the window is shown, when the style
    and the fonts have settled -- 358 pixels before, 373 after.
    """
    window = MetaSearchWindow(language=language)
    window.tabs.setCurrentIndex(3)
    window.show()
    QCoreApplication.processEvents()
    area = window.criteria_area
    assert not area.verticalScrollBar().isVisible()
    assert area.viewport().height() >= window.criteria_group.sizeHint().height()
    window.close()


def test_the_mask_list_speaks_the_reader_s_language(qt_app, index_with_a_library):
    from lrcompanion.metasearch.facets import Value

    window = MetaSearchWindow(language="de", index_path=index_with_a_library)
    spoken = window._readable([Value("ai_sky", "ai_sky", 3), Value("none", "none", 9)])
    assert [v.label for v in spoken] == ["KI: Himmel", "Keine Maske"]
    window.close()


def test_the_recompute_guide_says_how_in_both_languages(qt_app, monkeypatch):
    """Andreas found it: Update AI Settings brings missing AI masks back.

    Shown after a merge that left mask data behind, and on the menu any time.
    The real method is called here, with only the modal step taken away.
    """
    from lrcompanion.metasearch.gui import app as gui_app

    seen = []

    def exec_(box):
        seen.append((box.text(), box.informativeText()))
        return 0

    # Undo the autouse stand-in, so the real method runs; only the modal step
    # is taken away.
    monkeypatch.undo()
    monkeypatch.setattr(gui_app.QMessageBox, "exec", exec_)
    for language, words in (("de", "KI-Einstellungen aktualisieren"), ("en", "Update AI Settings")):
        window = MetaSearchWindow(language=language)
        assert window.recompute_action.text()
        window.recompute_action.trigger()
        text, steps = seen[-1]
        assert words in steps
        assert "⌥⌘U" in steps
        window.close()


def test_the_guide_after_a_merge_names_the_catalog_and_the_list(qt_app, monkeypatch, tmp_path):
    from pathlib import Path as P

    from lrcompanion.metasearch.gui import app as gui_app
    from lrcompanion.metasearch.merge import Merged

    seen = []
    monkeypatch.undo()
    monkeypatch.setattr(gui_app.QMessageBox, "exec", lambda box: seen.append(box.text()) or 0)
    window = MetaSearchWindow(language="de")
    merged = Merged(P("Lila.lrcat"), (), 83, (), 0, masks_report=P("Lila-masks-left-behind.csv"))
    window.show_recompute_guide(merged, 2)
    assert "Lila.lrcat" in seen[0] and "Lila-masks-left-behind.csv" in seen[0]
    assert "Verloren ist nichts" in seen[0]
    window.close()


# -- a click on the tile, a right click on a row (r43.0.0) --------------------


def test_a_click_on_the_tile_opens_the_tool(qt_app, monkeypatch):
    """Andreas: the tile should start the tool, not only its button.

    A card with a mark, a name and a description reads as something to click.
    """
    from PySide6.QtCore import QPointF
    from PySide6.QtGui import QMouseEvent

    opened = []
    monkeypatch.setattr(Launcher, "open_tool", lambda self, key: opened.append(key))
    launcher = Launcher()
    tile = launcher.tiles[0]
    middle = QPointF(tile.rect().center())

    def release(button):
        return QMouseEvent(
            QMouseEvent.MouseButtonRelease,
            middle,
            tile.mapToGlobal(middle),
            button,
            button,
            Qt.NoModifier,
        )

    tile.mouseReleaseEvent(release(Qt.LeftButton))
    QCoreApplication.processEvents()
    assert opened == [TOOLS[0].key]

    tile.open_button.click()
    QCoreApplication.processEvents()
    assert opened == [TOOLS[0].key] * 2

    # A right click is for the menu, not for opening.
    tile.mouseReleaseEvent(release(Qt.RightButton))
    QCoreApplication.processEvents()
    assert len(opened) == 2
    launcher.close()


def test_a_right_click_really_reaches_the_menu(qt_app, index_with_a_library, monkeypatch):
    """The whole path: the signal, the lookup, the menu that is built.

    This is the test that was missing. r43.0.0 shipped a right-click menu that
    never appeared, and every test of it called the lookup method directly --
    so all of them passed while the feature did nothing at all. PySide holds a
    bound method connected to a signal only weakly, and the menu object,
    stored nowhere, was collected as soon as the window was built.

    Two things are therefore checked here and nowhere else: that the table
    asks at all when it is right-clicked, and that something is still alive to
    answer after a garbage collection.
    """
    import gc

    from lrcompanion.gui import menus

    shown = []
    monkeypatch.setattr(
        menus.Reveal,
        "show_menu",
        lambda self, menu, where: shown.append([a.text() for a in menu.actions()]),
    )
    window = MetaSearchWindow(index_path=index_with_a_library)
    assert pump(lambda: window.library_table.rowCount() == 1)
    gc.collect()  # the collection that used to take the menu with it

    table = window.library_table
    assert table.contextMenuPolicy() == Qt.CustomContextMenu
    where = table.visualItemRect(table.item(0, 0)).center()
    table.customContextMenuRequested.emit(where)

    assert shown, "a right click on a library built no menu"
    entries = shown[0]
    assert any("Lightroom" in e for e in entries)
    assert any(e for e in entries if "Finder" in e or "Explorer" in e or "file manager" in e)
    assert entries[-1] == menus.tr("copy_path", window.language)
    window.close()


def test_every_list_keeps_its_menu_alive(qt_app, index_with_a_library, tmp_path):
    """Each place that offers a right click still owns a live menu after a
    collection -- in all four windows, not only the one that was looked at.

    Counted as Qt children of the table, which is what "owned by its table"
    means: a menu that is not a child of something is a menu waiting to be
    collected.
    """
    import gc

    from lrcompanion.checkversion.gui.app import CheckVersionWindow
    from lrcompanion.gui.app import MainWindow
    from lrcompanion.gui.menus import Reveal
    from lrcompanion.linkrepair.gui.app import LinkRepairWindow

    folders = MainWindow()
    search = MetaSearchWindow(index_path=index_with_a_library)
    check = CheckVersionWindow(index_path=index_with_a_library)
    link = LinkRepairWindow(index_path=index_with_a_library)
    gc.collect()

    lists = [
        search.library_table,
        search.cv_table,
        search.result_table,
        search.roots_list,
        check.table,
        link.table,
        folders.catalog_edit,
        folders.folder_table,
    ]
    for widget in lists:
        assert widget.contextMenuPolicy() == Qt.CustomContextMenu
        assert widget.findChildren(Reveal), widget.objectName() or type(widget).__name__
    for window in (search, check, link, folders):
        window.close()


def test_a_library_row_knows_where_it_is(qt_app, index_with_a_library):
    """Wherever a library is shown, the row carries its path."""
    window = MetaSearchWindow(index_path=index_with_a_library)
    assert pump(lambda: window.library_table.rowCount() == 1)
    where = window.library_table.visualItemRect(window.library_table.item(0, 0)).center()
    found = window._library_at(where, window.library_table)
    assert found["library"].endswith(".lrcat")
    assert Path(found["library"]).is_file()
    assert found["folder"] == str(Path(found["library"]).parent)
    window.close()


def test_a_search_hit_knows_its_library_its_folder_and_itself(qt_app, index_with_a_library):
    window = MetaSearchWindow(index_path=index_with_a_library)
    window.keywords_edit.setText("Urlaub")
    window.do_search()
    assert pump(lambda: bool(window.hits))
    where = window.result_table.visualItemRect(window.result_table.item(0, 1)).center()
    found = window._hit_at(where)
    hit = window.hits[0]
    assert found["library"] == hit.catalog_path
    assert found["folder"] == hit.folder
    assert found["file"].endswith(hit.file_name)
    window.close()


def test_the_menu_hands_the_path_to_the_system_and_to_nothing_else(qt_app, tmp_path, monkeypatch):
    from lrcompanion import reveal as reveal_module
    from lrcompanion.gui.menus import Reveal

    asked = []
    monkeypatch.setattr(reveal_module.subprocess, "run", lambda cmd, **k: asked.append(cmd))
    catalog = tmp_path / "Lib.lrcat"
    catalog.write_bytes(b"")

    entry = Reveal(QTableWidget(1, 1), lambda _p: {"library": str(catalog)})
    entry._open(catalog)
    entry._show(catalog)
    assert str(catalog) in " ".join(asked[0])
    assert str(catalog) in " ".join(asked[1])
    if sys.platform == "darwin":
        # A photograph is shown in its folder, never opened as one.
        assert asked[0] == ["open", str(catalog)]
        assert asked[1] == ["open", "-R", str(catalog)]
        entry._show(tmp_path)
        assert asked[2] == ["open", str(tmp_path)]


def test_a_library_whose_drive_is_in_a_cupboard_says_so(qt_app, tmp_path, monkeypatch):
    from lrcompanion import reveal as reveal_module
    from lrcompanion.gui import menus as menus_module
    from lrcompanion.gui.menus import Reveal

    asked, said = [], []
    monkeypatch.setattr(reveal_module.subprocess, "run", lambda cmd, **k: asked.append(cmd))
    monkeypatch.setattr(
        menus_module.QMessageBox, "information", staticmethod(lambda *a, **k: said.append(a[-1]))
    )
    entry = Reveal(QTableWidget(1, 1), lambda _p: {})
    entry._open(tmp_path / "Cupboard" / "Lib.lrcat")
    assert asked == []
    assert said and "Cupboard" in said[0]


def test_the_settings_are_offered_for_keeping_after_an_export(
    qt_app, index_with_a_library, monkeypatch
):
    """Andreas: an export is where a way of working proves itself."""
    from lrcompanion.metasearch.gui import app as gui_app
    from lrcompanion.metasearch.gui.profiles import list_profiles, load_profile, save_profile

    monkeypatch.undo()  # the autouse stand-in, so the real offer runs
    window = MetaSearchWindow(index_path=index_with_a_library)
    asked = []
    monkeypatch.setattr(
        gui_app.QMessageBox,
        "question",
        staticmethod(lambda *a, **k: asked.append(a[-3]) or gui_app.QMessageBox.Yes),
    )
    monkeypatch.setattr(
        gui_app.QInputDialog, "getText", staticmethod(lambda *a, **k: ("Nach dem Export", True))
    )

    # Nothing chosen: it offers to make one.
    window.keywords_edit.setText("Urlaub")
    window.offer_to_save_settings()
    assert "Nach dem Export" in list_profiles()
    assert asked

    # Chosen and unchanged: nothing to keep, so nothing is asked.
    save_profile(window._as_profile("Gleich"))
    window._refresh_profiles("Gleich")
    before = len(asked)
    window.offer_to_save_settings()
    assert len(asked) == before

    # Chosen and changed: asked, and the change goes into that profile.
    window.camera_edit.setText("Nikon")
    window.offer_to_save_settings()
    assert len(asked) == before + 1
    assert load_profile("Gleich").filter.camera == "Nikon"
    window.close()


def test_a_finding_without_words_is_left_out_rather_than_shown_raw(qt_app):
    """The list of findings the tab has words for used to be kept by hand.

    A finding was added, the list was not, and the column silently dropped it
    -- the same shape of mistake as the launcher's chain of keys.
    """
    from lrcompanion.metasearch.gui.app import _note

    assert _note("index_behind", "de") == "seit dem Einlesen aktualisiert"
    assert _note("no-such-finding", "de") == ""


# -- the colours (r44.0.0) ----------------------------------------------------


@pytest.fixture(autouse=True)
def _colours_put_back(qt_app):
    """Whatever a test chooses, the next one starts from the same window.

    The palette goes on the QApplication, which the whole module shares: a
    test that left it turquoise would hand the next one a different window to
    look at, and the failure would land in the wrong test.
    """
    from lrcompanion import colours
    from lrcompanion.gui import theme

    theme.remember_style()
    before = theme.current()
    yield
    # Put back by applying, not by saving the objects: the application owns
    # its style and deletes the one it replaces, so a saved pointer is a
    # dangling one. The system scheme is what a fresh application looks like.
    theme.apply(qt_app, colours.SYSTEM if before == colours.SYSTEM else before)
    if before == colours.SYSTEM:
        theme._current = ""


def test_a_chosen_colour_scheme_reaches_every_window(qt_app, monkeypatch, tmp_path):
    """One choice, the whole suite -- the same promise the language makes.

    The palette is set on the application rather than on a window, so a tool
    opened from the launcher, a dialog and a message box are all the colour
    that was chosen. A window that themed only itself would be worse than one
    that themed nothing.
    """
    from lrcompanion import colours, preferences
    from lrcompanion.gui import theme

    monkeypatch.setenv("LRFC_CONFIG_DIR", str(tmp_path / "cfg"))
    launcher = Launcher()
    launcher.colour_menu.choose("amber-dark")

    assert preferences.colour_scheme() == "amber-dark"
    assert theme.current() == "amber-dark"
    amber = colours.scheme("amber-dark")
    assert qt_app.palette().window().color().name() == amber.window
    # A chosen row is tinted, not painted over: the highlight lies between the
    # accent and the field it sits in, and the writing on it stays the
    # ordinary text colour rather than becoming a second thing to read.
    highlight = qt_app.palette().highlight().color()
    assert highlight.name() not in (amber.accent, amber.base)
    for channel in ("red", "green", "blue"):
        accent = getattr(QColor(amber.accent), channel)()
        base = getattr(QColor(amber.base), channel)()
        assert min(accent, base) <= getattr(highlight, channel)() <= max(accent, base)
    assert qt_app.palette().highlightedText().color().name() == amber.text
    # A window built afterwards is that colour without being told.
    other = MetaSearchWindow()
    assert other.palette().window().color().name() == amber.window
    assert other.colour_menu.actions_by_key["amber-dark"].isChecked()
    other.close()
    launcher.close()


def test_the_system_colours_are_a_way_back_and_not_a_seventh_colour(qt_app, monkeypatch, tmp_path):
    from lrcompanion import colours
    from lrcompanion.gui import theme

    monkeypatch.setenv("LRFC_CONFIG_DIR", str(tmp_path / "cfg"))
    theme.remember_style()
    window = MetaSearchWindow()
    window.colour_menu.choose("lilac-dark")
    assert qt_app.styleSheet()
    window.colour_menu.choose(colours.SYSTEM)
    assert qt_app.styleSheet() == ""
    assert theme.current() == colours.SYSTEM
    window.close()


def test_a_mark_is_re_tinted_when_the_colours_change_under_it(qt_app, monkeypatch, tmp_path):
    """The one thing a palette cannot reach: a picture drawn in a colour.

    The marks are single-colour SVGs tinted with the text colour when they
    are built. Without this they keep the colour they were born in, and a
    dark window gets a mark nobody can see.
    """
    monkeypatch.setenv("LRFC_CONFIG_DIR", str(tmp_path / "cfg"))
    window = MetaSearchWindow()
    window.colour_menu.choose("paper")
    QCoreApplication.processEvents()
    light = window.mark.pixmap().toImage()
    window.colour_menu.choose("teal-dark")
    QCoreApplication.processEvents()
    dark = window.mark.pixmap().toImage()
    assert light != dark
    window.close()


def test_every_tile_re_tints_with_the_window(qt_app, monkeypatch, tmp_path):
    monkeypatch.setenv("LRFC_CONFIG_DIR", str(tmp_path / "cfg"))
    launcher = Launcher()
    launcher.colour_menu.choose("paper")
    QCoreApplication.processEvents()
    before = [tile.mark.pixmap().toImage() for tile in launcher.tiles]
    launcher.colour_menu.choose("teal-dark")
    QCoreApplication.processEvents()
    after = [tile.mark.pixmap().toImage() for tile in launcher.tiles]
    assert all(one != two for one, two in zip(before, after))
    assert len(after) == len(TOOLS)
    launcher.close()


def test_the_scheme_names_are_offered_in_both_languages(qt_app):
    from lrcompanion import colours

    window = MetaSearchWindow(language="de")
    assert window.colour_menu.actions_by_key["teal-dark"].text() == "Türkis, dunkel"
    window.colour_menu.retranslate("en")
    assert window.colour_menu.actions_by_key["teal-dark"].text() == "Turquoise, dark"
    # Every scheme is offered, and none is offered twice.
    assert list(window.colour_menu.actions_by_key) == list(colours.names())
    window.close()


def test_a_warning_stays_readable_on_a_dark_window(qt_app, monkeypatch, tmp_path):
    """A deep red reads on paper and vanishes on Lightroom's grey.

    Which would make the pre-flight warnings -- the ones that say a catalog is
    open, or a drive is a backup -- the least readable text in the window, at
    the moment they matter most.
    """
    from lrcompanion.gui import theme

    monkeypatch.setenv("LRFC_CONFIG_DIR", str(tmp_path / "cfg"))

    def contrast(ink, behind) -> float:
        def luminance(colour):
            parts = [c / 255 for c in (colour.red(), colour.green(), colour.blue())]
            bits = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in parts]
            return 0.2126 * bits[0] + 0.7152 * bits[1] + 0.0722 * bits[2]

        first, second = luminance(ink), luminance(behind)
        return (max(first, second) + 0.05) / (min(first, second) + 0.05)

    for scheme in ("teal-dark", "paper"):
        theme.apply(qt_app, scheme)
        window = qt_app.palette().window().color()
        assert theme.on_a_dark_window() == (scheme == "teal-dark")
        for level in ("error", "warning", "exception", "note", "ok"):
            assert contrast(theme.level_ink(level), window) >= 3.0, "{s}: {l}".format(
                s=scheme, l=level
            )


# -- where the index is kept (O-42, r46.0.0) -----------------------------------


@pytest.fixture
def standard_index(index_with_a_library):
    """The same small index, in the standard place a tile's window opens."""
    import shutil

    from lrcompanion.metasearch import standard_index_path

    place = standard_index_path()
    place.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(index_with_a_library, place)
    return place


def _choose(monkeypatch, folder, answer):
    from PySide6.QtWidgets import QFileDialog

    asked = []
    monkeypatch.setattr(
        QFileDialog, "getExistingDirectory", staticmethod(lambda *a, **k: str(folder))
    )
    monkeypatch.setattr(
        MetaSearchWindow, "_ask_about_index", lambda self, *a: asked.append(a) or answer
    )
    return asked


def test_the_index_moves_from_the_window_and_back(qt_app, standard_index, tmp_path, monkeypatch):
    from lrcompanion.metasearch import default_index_path

    folder = tmp_path / "place"
    folder.mkdir()
    asked = _choose(monkeypatch, folder, "copy")
    window = MetaSearchWindow()
    assert window.index_standard_button.isHidden()
    window.keywords_edit.setText("Urlaub")
    window.do_search()
    assert pump(lambda: bool(window.hits))

    window.index_place_button.click()
    new = folder / "library-index.db"
    assert pump(lambda: window.index_path == str(new))
    assert len(asked) == 1
    assert default_index_path() == new
    assert str(new) in window.index_label.text()
    assert window.hits == [] and window.result_table.rowCount() == 0
    assert window.library_table.rowCount() == 1
    assert standard_index.is_file()

    assert not window.index_standard_button.isHidden()
    monkeypatch.setattr(MetaSearchWindow, "_ask_about_index", lambda self, *a: "use")
    window.index_standard_button.click()
    assert window.index_path == str(standard_index)
    assert default_index_path() == standard_index
    window.close()


def test_saying_no_leaves_the_index_alone(qt_app, standard_index, tmp_path, monkeypatch):
    from lrcompanion.metasearch import default_index_path

    folder = tmp_path / "place"
    folder.mkdir()
    _choose(monkeypatch, folder, "")
    window = MetaSearchWindow()
    window.index_place_button.click()
    assert list(folder.iterdir()) == []
    assert default_index_path() == standard_index
    window.close()


def test_an_open_window_keeps_the_index_its_hits_came_from(qt_app, standard_index, tmp_path):
    from lrcompanion.metasearch import location

    folder = tmp_path / "place"
    folder.mkdir()
    window = MetaSearchWindow()
    location.copy_to(standard_index, folder)
    assert window.index_path == str(standard_index)
    window.close()


def test_an_index_out_of_reach_is_not_called_empty(qt_app, standard_index, tmp_path):
    from lrcompanion.metasearch import location

    folder = tmp_path / "place"
    folder.mkdir()
    location.copy_to(standard_index, folder)
    (folder / "library-index.db").unlink()
    window = MetaSearchWindow()
    said = window.log_view.toPlainText()
    assert "not there right now" in said
    assert "The index is empty" not in said
    window.close()


def test_gui_takes_the_index_named_on_the_command_line(qt_app, index_with_a_library, monkeypatch):
    """Documented since r19.0.0, and dropped on the way to the window."""
    from lrcompanion.metasearch.gui import app
    from lrcompanion.metasearch.main import main

    opened = []
    monkeypatch.setattr(app, "run", lambda argv=None, index_path="": opened.append(index_path) or 0)
    assert main(["gui", "--index", index_with_a_library]) == 0
    assert opened == [index_with_a_library]
    window = MetaSearchWindow(index_path=index_with_a_library)
    assert not window.index_place_button.isEnabled()
    window.close()
