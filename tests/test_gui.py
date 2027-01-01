"""Smoke tests for the Qt front end.

Skipped when PySide6 is absent, because the GUI is an optional extra. Qt runs
on the offscreen platform so these work in CI without a display.
"""

from __future__ import annotations

import os
import time

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
# Importing the top-level package is not enough: PySide6 is a namespace whose
# submodules pull in the Qt shared libraries, and those are what a bare Linux
# image lacks. Skipping on the submodule turns a missing libglib into a skip
# instead of a collection error.
pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import QCoreApplication  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from lrcompanion.config import Settings, list_profiles  # noqa: E402
from lrcompanion.gui.app import MainWindow, _split_extensions  # noqa: E402
from lrcompanion.gui.i18n import tr  # noqa: E402
from lrcompanion.version import REVISION  # noqa: E402


@pytest.fixture(scope="module")
def qt_app():
    application = QApplication.instance() or QApplication([])
    yield application


def pump(condition, seconds: float = 15.0) -> bool:
    """Run the Qt event loop until *condition* holds or the time runs out."""
    end = time.time() + seconds
    while time.time() < end:
        QCoreApplication.processEvents()
        if condition():
            return True
        time.sleep(0.01)
    return condition()


@pytest.fixture
def mixed_gui_catalog(builder):
    builder.add_photo("FLACH.CR2", "2019-01-03T10:00:00", folder="raw2019/")
    builder.add_photo("U1.CR2", "2019-01-03T11:00:00", folder="raw2019/Urlaub/")
    builder.add_photo("U2.CR2", "2019-05-20T11:00:00", folder="raw2019/Urlaub/")
    builder.add_photo("D1.CR2", "2019-03-10T11:00:00", folder="raw2019/2019-03-10 Fasching/")
    return builder


def test_window_shows_the_revision(qt_app):
    window = MainWindow()
    assert REVISION in window.windowTitle()


def test_option_defaults_match_the_settings_defaults(qt_app):
    """The GUI must not quietly disagree with the CLI and the documentation."""
    window = MainWindow()
    defaults = Settings()
    assert window.conflict_combo.currentText() == defaults.conflict
    assert window.missing_combo.currentText() == defaults.on_missing_date
    assert window.subfolder_combo.currentText() == defaults.subfolder_action
    assert window.dated_combo.currentText() == defaults.dated_folder_action
    assert window.mismatch_combo.currentText() == defaults.mismatch_action
    assert window.sidecars_check.isChecked() == defaults.move_sidecars
    assert window.backup_check.isChecked() == defaults.backup_catalog
    assert window.ascii_check.isChecked() == defaults.ascii_only


def test_live_preview_follows_preset_and_custom_template(qt_app):
    window = MainWindow()
    window.preset_combo.setCurrentText("year/month/day")
    assert window.preview_label.text() == "2019/01/03"
    window.custom_edit.setText("{camera_slug}/{iso_year}-W{iso_week}")
    assert window.preview_label.text() == "canon-eos-70d/2019-W01"
    window.custom_edit.setText("{bogus}")
    assert "unknown token" in window.preview_label.text()


def test_loading_a_catalog_fills_the_summary_and_roots(qt_app, mixed_gui_catalog):
    window = MainWindow(catalog=str(mixed_gui_catalog.catalog_path))
    assert pump(lambda: "files" in window.catalog_info.text())
    assert "4" in window.catalog_info.text()
    assert window.root_combo.count() == 2  # "all" plus the one root


def test_planning_fills_the_folder_table(qt_app, mixed_gui_catalog):
    window = MainWindow(catalog=str(mixed_gui_catalog.catalog_path))
    assert pump(lambda: "files" in window.catalog_info.text())
    window.preset_combo.setCurrentText("day")
    window.do_plan()
    assert pump(lambda: window.plan is not None)

    paths = [c.path_from_root for c in window.cases]
    assert "raw2019/Urlaub/" in paths
    assert "raw2019/2019-03-10 Fasching/" in paths
    assert window.folder_table.rowCount() == len(window.cases)

    anchor_row = paths.index("raw2019/")
    assert window.folder_table.cellWidget(anchor_row, 4) is None  # never decided
    urlaub_row = paths.index("raw2019/Urlaub/")
    assert window.folder_table.cellWidget(urlaub_row, 4).currentData() == "consolidate"


def test_changing_a_decision_replans(qt_app, mixed_gui_catalog):
    window = MainWindow(catalog=str(mixed_gui_catalog.catalog_path))
    assert pump(lambda: "files" in window.catalog_info.text())
    window.preset_combo.setCurrentText("day")
    window.do_plan()
    assert pump(lambda: window.plan is not None)

    paths = [c.path_from_root for c in window.cases]
    combo = window.folder_table.cellWidget(paths.index("raw2019/Urlaub/"), 4)
    combo.setCurrentIndex([combo.itemData(i) for i in range(combo.count())].index("sort-inside"))
    assert pump(lambda: window.plan is not None)

    targets = {m.filename: m.target_segments for m in window.plan.moves}
    assert targets["U1.CR2"] == ("raw2019", "Urlaub", "2019-01-03")
    assert targets["FLACH.CR2"] == ("raw2019", "2019-01-03")


def test_applying_moves_the_files(qt_app, mixed_gui_catalog, tmp_path, monkeypatch):
    monkeypatch.setenv("LRFC_BACKUP_DIR", str(tmp_path / "backups"))
    window = MainWindow(catalog=str(mixed_gui_catalog.catalog_path))
    assert pump(lambda: "files" in window.catalog_info.text())
    window.preset_combo.setCurrentText("day")
    window.do_plan()
    assert pump(lambda: window.plan is not None)

    from PySide6.QtWidgets import QMessageBox

    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: QMessageBox.Yes)
    monkeypatch.setattr(QMessageBox, "information", lambda *a, **k: QMessageBox.Ok)
    # The preconditions dialog is modal; acknowledge it without opening it.
    monkeypatch.setattr(window, "_preconditions_accepted", lambda: True)
    window.do_apply()
    assert pump(lambda: window.plan is None and window.progress.value() == 100)

    images = mixed_gui_catalog.images_dir
    assert (images / "raw2019" / "2019-01-03" / "FLACH.CR2").exists()
    assert (images / "raw2019" / "2019-03-10 Fasching" / "D1.CR2").exists()
    for path in mixed_gui_catalog.catalog_paths():
        assert os.path.exists(path), path


def test_new_tree_target_is_collected(qt_app, mixed_gui_catalog, tmp_path):
    window = MainWindow(catalog=str(mixed_gui_catalog.catalog_path))
    assert pump(lambda: "files" in window.catalog_info.text())
    window.target_new_tree.setChecked(True)
    window.target_edit.setText(str(tmp_path / "Sortiert"))
    settings = window.collect_settings()
    assert settings.placement == "new-tree"
    assert settings.target_root == str(tmp_path / "Sortiert")
    window.wait_for_workers()


def test_closing_while_a_worker_runs_does_not_abort(qt_app, mixed_gui_catalog):
    """Tearing the window down mid-run used to kill the process."""
    window = MainWindow(catalog=str(mixed_gui_catalog.catalog_path))
    window.close()  # immediately, while the catalog worker is starting
    assert not any(thread.isRunning() for thread, _ in window._threads)


def test_finished_threads_are_forgotten(qt_app, mixed_gui_catalog):
    window = MainWindow(catalog=str(mixed_gui_catalog.catalog_path))
    assert pump(lambda: "files" in window.catalog_info.text())
    assert pump(lambda: not window._threads), "thread list keeps growing"


def test_language_can_be_switched(qt_app):
    window = MainWindow(language="en")
    assert window.plan_button.text().startswith("Plan")
    window.toggle_language()
    assert window.language == "de"
    assert window.plan_button.text().startswith("Planen")


@pytest.mark.parametrize(
    "text,expected",
    [
        ("cr2, dng", ("cr2", "dng")),
        (".CR2;.DNG", ("cr2", "dng")),
        ("", ()),
        ("  ", ()),
    ],
)
def test_extension_parsing(text, expected):
    assert _split_extensions(text) == expected


# -- fitting on a small screen ----------------------------------------------


def _bottom_of(window, widget) -> int:
    """Y coordinate of a widget's lower edge, in window coordinates."""
    return widget.mapTo(window, widget.rect().bottomLeft()).y()


def test_the_window_never_opens_larger_than_the_screen(qt_app):
    from PySide6.QtGui import QGuiApplication

    window = MainWindow()
    available = QGuiApplication.primaryScreen().availableGeometry()
    assert window.width() <= available.width()
    assert window.height() <= available.height()


def test_the_minimum_size_fits_a_small_laptop(qt_app):
    """A fixed 1024x860 put the buttons below the bottom edge of a 13-inch."""
    window = MainWindow()
    assert window.minimumWidth() <= 800
    assert window.minimumHeight() <= 500


@pytest.mark.parametrize("height", [900, 700, 560, 480, 420])
def test_the_action_row_stays_visible_at_every_height(qt_app, height):
    window = MainWindow()
    window.show()
    window.resize(900, height)
    for _ in range(20):
        QCoreApplication.processEvents()
    for widget in (window.plan_button, window.apply_button, window.progress):
        assert _bottom_of(window, widget) <= window.height(), (
            "{w} is below the bottom edge at height {h}".format(
                w=widget.objectName() or type(widget).__name__, h=height
            )
        )
    window.close()


def test_the_settings_area_scrolls_when_it_does_not_fit(qt_app):
    """Even one tab's worth of boxes has to be reachable on a short screen."""
    from PySide6.QtWidgets import QScrollArea

    window = MainWindow()
    window.show()
    window.resize(900, 420)
    for _ in range(20):
        QCoreApplication.processEvents()
    page = window.tabs.widget(0)
    assert isinstance(page, QScrollArea), "the library tab should scroll"
    assert page.verticalScrollBar().maximum() > 0, "the settings cannot be reached"
    window.close()


def test_shrinking_below_the_minimum_is_refused(qt_app):
    window = MainWindow()
    window.show()
    window.resize(1, 1)
    for _ in range(20):
        QCoreApplication.processEvents()
    assert window.width() >= window.minimumWidth()
    assert window.height() >= window.minimumHeight()
    assert _bottom_of(window, window.plan_button) <= window.height()
    window.close()


# -- the ordered rule list ---------------------------------------------------


def test_rules_are_carried_into_the_settings(qt_app, mixed_gui_catalog):
    window = MainWindow(catalog=str(mixed_gui_catalog.catalog_path))
    assert pump(lambda: "files" in window.catalog_info.text())
    window.rules = [("_extern", "leave"), ("dated+label", "resort")]
    window._redraw_rules()
    settings = window.collect_settings()
    assert settings.folder_rules == ("_extern=leave", "dated+label=resort")


def test_a_rule_decides_the_folder_and_says_so(qt_app, mixed_gui_catalog):
    window = MainWindow(catalog=str(mixed_gui_catalog.catalog_path))
    assert pump(lambda: "files" in window.catalog_info.text())
    window.preset_combo.setCurrentText("day")
    window.rules = [("Urlaub", "leave"), ("*", "consolidate")]
    window._redraw_rules()
    window.do_plan()
    assert pump(lambda: window.plan is not None)

    paths = [c.path_from_root for c in window.cases]
    row = paths.index("raw2019/Urlaub/")
    assert window.folder_table.cellWidget(row, 4).currentData() == "leave"
    assert window.folder_table.item(row, 3).text() == "1. Urlaub"


def test_reordering_rules_changes_which_one_wins(qt_app, mixed_gui_catalog):
    """Order is the whole point: the first match decides."""
    window = MainWindow(catalog=str(mixed_gui_catalog.catalog_path))
    assert pump(lambda: "files" in window.catalog_info.text())
    window.preset_combo.setCurrentText("day")
    window.rules = [("*", "consolidate"), ("Urlaub", "leave")]
    window._redraw_rules()
    window.do_plan()
    assert pump(lambda: window.plan is not None)
    paths = [c.path_from_root for c in window.cases]
    assert window.folder_table.item(paths.index("raw2019/Urlaub/"), 3).text() == "1. *"

    window.rule_table.selectRow(1)
    window._move_rule(-1)
    assert pump(lambda: window.plan is not None)
    paths = [c.path_from_root for c in window.cases]
    assert window.folder_table.item(paths.index("raw2019/Urlaub/"), 3).text() == "1. Urlaub"


def test_an_empty_pattern_is_dropped_rather_than_breaking_the_run(qt_app, mixed_gui_catalog):
    window = MainWindow(catalog=str(mixed_gui_catalog.catalog_path))
    assert pump(lambda: "files" in window.catalog_info.text())
    window.rules = [("", "leave"), ("*", "consolidate")]
    assert window.collect_settings().folder_rules == ("*=consolidate",)


def test_adding_and_removing_a_rule_keeps_the_table_in_step(qt_app, mixed_gui_catalog):
    window = MainWindow(catalog=str(mixed_gui_catalog.catalog_path))
    assert pump(lambda: "files" in window.catalog_info.text())
    window._add_rule()
    assert pump(lambda: window.plan is not None)
    assert window.rule_table.rowCount() == len(window.rules) == 1
    window.rule_table.selectRow(0)
    window._remove_rule()
    assert pump(lambda: window.plan is not None)
    assert window.rule_table.rowCount() == len(window.rules) == 0


# -- what the plan could not decide alone ------------------------------------


@pytest.fixture
def catalog_with_a_stray_date(builder):
    """A dated folder holding one photo shot on a different day."""
    builder.add_photo("D1.CR2", "2019-03-10T11:00:00", folder="raw2019/2019-03-10 Fasching/")
    builder.add_photo("X1.CR2", "2019-07-07T11:00:00", folder="raw2019/2019-03-10 Fasching/")
    return builder


def test_the_findings_table_names_the_setting_to_change(qt_app, catalog_with_a_stray_date):
    """The point of the panel: an exception and its remedy in the same row."""
    window = MainWindow(catalog=str(catalog_with_a_stray_date.catalog_path))
    assert pump(lambda: "files" in window.catalog_info.text())
    window.preset_combo.setCurrentText("day")
    window.do_plan()
    assert pump(lambda: window.plan is not None)

    rows = {
        window.findings_table.item(r, 2).text(): r for r in range(window.findings_table.rowCount())
    }
    assert rows, "a grown library always has something worth reporting"
    mismatch = [r for text, r in rows.items() if "folder name" in text]
    assert mismatch, rows
    assert window.findings_table.item(mismatch[0], 3).text() == "--mismatch-action"
    assert window.findings_table.item(mismatch[0], 4).text() == "move-out"


def test_selecting_a_finding_shows_which_files_it_concerns(qt_app, mixed_gui_catalog):
    window = MainWindow(catalog=str(mixed_gui_catalog.catalog_path))
    assert pump(lambda: "files" in window.catalog_info.text())
    window.preset_combo.setCurrentText("day")
    window.do_plan()
    assert pump(lambda: window.plan is not None)

    for row in range(window.findings_table.rowCount()):
        if window.findings[row].samples:
            window.findings_table.selectRow(row)
            assert window.findings[row].samples[0] in window.findings_detail.text()
            return
    pytest.fail("no finding carried examples")


def test_the_summary_line_no_longer_carries_the_detail(qt_app, mixed_gui_catalog):
    """Warnings used to be crammed into the counts line; they have their own place now."""
    window = MainWindow(catalog=str(mixed_gui_catalog.catalog_path))
    assert pump(lambda: "files" in window.catalog_info.text())
    window.preset_combo.setCurrentText("day")
    window.do_plan()
    assert pump(lambda: window.plan is not None)
    assert "\n" not in window.summary_label.text()


# -- naming a target folder --------------------------------------------------


def test_the_target_field_is_usable_without_selecting_the_radio_first(qt_app, mixed_gui_catalog):
    """A greyed-out field beside a greyed-out button reads as "impossible"."""
    window = MainWindow(catalog=str(mixed_gui_catalog.catalog_path))
    assert pump(lambda: "files" in window.catalog_info.text())
    assert window.target_edit.isEnabled()
    assert window.target_browse.isEnabled()


def test_naming_a_target_folder_selects_the_new_tree_mode(qt_app, mixed_gui_catalog, tmp_path):
    """Typing a path while 'in place' is selected cannot mean anything else."""
    window = MainWindow(catalog=str(mixed_gui_catalog.catalog_path))
    assert pump(lambda: "files" in window.catalog_info.text())
    assert window.target_in_place.isChecked()

    target = tmp_path / "Neu"
    target.mkdir()
    window.target_edit.setText(str(target))
    window._target_named(str(target))

    assert window.target_new_tree.isChecked()
    settings = window.collect_settings()
    assert settings.placement == "new-tree"
    assert settings.target_root == str(target)


def test_choosing_in_place_again_ignores_the_leftover_path(qt_app, mixed_gui_catalog, tmp_path):
    window = MainWindow(catalog=str(mixed_gui_catalog.catalog_path))
    assert pump(lambda: "files" in window.catalog_info.text())
    window.target_edit.setText(str(tmp_path))
    window._target_named(str(tmp_path))
    window.target_in_place.setChecked(True)

    settings = window.collect_settings()
    assert settings.placement == "in-place"
    assert settings.target_root is None


# -- remembering the settings ------------------------------------------------


def test_the_language_survives_a_restart(qt_app, mixed_gui_catalog):
    window = MainWindow(catalog=str(mixed_gui_catalog.catalog_path))
    assert pump(lambda: "files" in window.catalog_info.text())
    assert window.language == "en"
    window.toggle_language()
    assert window.language == "de"
    window.close()

    again = MainWindow()
    assert again.language == "de"
    again.close()


def test_an_explicit_language_beats_the_remembered_one(qt_app, mixed_gui_catalog):
    window = MainWindow(catalog=str(mixed_gui_catalog.catalog_path))
    assert pump(lambda: "files" in window.catalog_info.text())
    window.toggle_language()  # remembers German
    window.close()

    again = MainWindow(language="en")
    assert again.language == "en"
    again.close()


def test_the_settings_come_back(qt_app, mixed_gui_catalog, tmp_path):
    target = tmp_path / "Ziel"
    target.mkdir()
    window = MainWindow(catalog=str(mixed_gui_catalog.catalog_path))
    assert pump(lambda: "files" in window.catalog_info.text())
    window.preset_combo.setCurrentText("day")
    window.target_edit.setText(str(target))
    window._target_named(str(target))
    window.mismatch_combo.setCurrentText("leave")
    window.subfolder_combo.setCurrentText("sort-inside")
    window.exclude_edit.setText("tif")
    window.sidecars_check.setChecked(False)
    window.close()

    again = MainWindow()
    assert again.catalog_edit.text() == str(mixed_gui_catalog.catalog_path)
    assert again.target_new_tree.isChecked()
    assert again.target_edit.text() == str(target)
    assert again.preset_combo.currentText() == "day"
    assert again.mismatch_combo.currentText() == "leave"
    assert again.subfolder_combo.currentText() == "sort-inside"
    assert again.exclude_edit.text() == "tif"
    assert again.sidecars_check.isChecked() is False
    again.close()


def test_the_rule_list_is_not_carried_into_the_next_library(qt_app, mixed_gui_catalog):
    """Rules name folders of one library; the next one has different folders."""
    window = MainWindow(catalog=str(mixed_gui_catalog.catalog_path))
    assert pump(lambda: "files" in window.catalog_info.text())
    window.rules = [("_extern", "leave")]
    assert "folder_rules" not in window.collect_state()
    window.close()

    again = MainWindow()
    assert again.rules == []
    again.close()


def test_the_backup_switch_is_never_restored(qt_app, mixed_gui_catalog):
    """Turning the safety net off must be decided for the run at hand."""
    window = MainWindow(catalog=str(mixed_gui_catalog.catalog_path))
    assert pump(lambda: "files" in window.catalog_info.text())
    window.backup_check.setChecked(False)
    window.close()

    again = MainWindow()
    assert again.backup_check.isChecked() is True
    again.close()


def test_per_folder_decisions_are_never_restored(qt_app, mixed_gui_catalog):
    """They are catalog folder ids; another catalog would reuse the numbers."""
    window = MainWindow(catalog=str(mixed_gui_catalog.catalog_path))
    assert pump(lambda: "files" in window.catalog_info.text())
    window.folder_decisions = {4711: "leave"}
    window.close()

    assert "folder_decisions" not in window.collect_state()
    again = MainWindow()
    assert again.folder_decisions == {}
    again.close()


def test_a_remembered_value_a_later_revision_dropped_is_ignored(qt_app):
    """An unknown action must leave the default standing, not empty the combo."""
    from lrcompanion.gui.state import save_state

    save_state({"language": "de", "subfolder_action": "teleport", "preset": "nonsense"})
    window = MainWindow()
    assert window.language == "de"
    assert window.subfolder_combo.currentText() == Settings().subfolder_action
    assert window.preset_combo.currentText() != "nonsense"
    window.close()


def test_an_unreadable_state_file_is_shrugged_off(qt_app):
    from lrcompanion.gui.state import state_path

    state_path().parent.mkdir(parents=True, exist_ok=True)
    state_path().write_text("{not json", encoding="utf-8")
    window = MainWindow()  # must not raise
    assert window.language == "en"
    window.close()


# -- the dividers between the sections ---------------------------------------


def test_every_splitter_section_gets_a_size(qt_app):
    """Qt calls a short size list undefined, and the log section was the loser."""
    window = MainWindow()
    assert len(window.SPLITTER_SHARES) == window.splitter.count()
    window._balance_splitter(900)
    assert len(window.splitter.sizes()) == window.splitter.count()
    assert all(size > 0 for size in window.splitter.sizes())
    window.close()


def test_the_dividers_say_what_they_are(qt_app):
    window = MainWindow()
    handles = [window.splitter.handle(i) for i in range(1, window.splitter.count())]
    assert handles and all(h is not None for h in handles)
    assert all(h.toolTip() for h in handles)
    window.close()


def test_the_divider_tooltip_follows_the_language(qt_app):
    window = MainWindow(language="de")
    assert "Ziehen" in window.splitter.handle(1).toolTip()
    window.toggle_language()
    assert "Drag" in window.splitter.handle(1).toolTip()
    window.close()


# -- reversing a run from the window -----------------------------------------


def test_the_window_offers_to_undo_a_run(qt_app):
    window = MainWindow()
    assert window.undo_action is not None
    assert window.undo_action.text()
    window.close()


def test_the_undo_entry_follows_the_language(qt_app):
    window = MainWindow(language="de")
    assert "rückgängig" in window.undo_action.text()
    window.toggle_language()
    assert "Undo" in window.undo_action.text()
    window.close()


def _library_files(builder):
    return sorted(
        str(p.relative_to(builder.images_dir))
        for p in builder.images_dir.rglob("*")
        if p.is_file() and not p.name.startswith(".")
    )


def test_undoing_puts_the_library_back(qt_app, mixed_gui_catalog, monkeypatch):
    """End to end through the window: apply, then undo, and nothing has moved."""
    from PySide6.QtWidgets import QMessageBox

    before = _library_files(mixed_gui_catalog)
    before_catalog = mixed_gui_catalog.catalog_paths()

    window = MainWindow(catalog=str(mixed_gui_catalog.catalog_path))
    assert pump(lambda: "files" in window.catalog_info.text())
    window.preset_combo.setCurrentText("day")
    window.do_plan()
    assert pump(lambda: window.plan is not None)

    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: QMessageBox.Yes)
    monkeypatch.setattr(QMessageBox, "information", lambda *a, **k: QMessageBox.Ok)
    # The preconditions dialog is modal; acknowledge it without opening it.
    monkeypatch.setattr(window, "_preconditions_accepted", lambda: True)
    window.do_apply()
    assert pump(lambda: window.plan is None and window.progress.value() == 100)
    assert window.last_journal, "the run must record where it can be undone from"
    assert _library_files(mixed_gui_catalog) != before  # something really moved

    monkeypatch.setattr(window, "_choose_journal", lambda: window.last_journal)
    window.do_undo()
    # Wait on the outcome itself: "busy" leaves the progress bar indeterminate,
    # so its value says nothing about whether the work has finished.
    assert pump(lambda: _library_files(mixed_gui_catalog) == before)
    window.wait_for_workers()

    assert mixed_gui_catalog.catalog_paths() == before_catalog
    window.close()


def test_menu_entries_live_inside_a_menu_not_on_the_bar(qt_app):
    """Qt does not support bare actions on the menu bar on macOS.

    Both entries were invisible there, which is how an undo nobody could reach
    shipped in r8.0.0.
    """
    window = MainWindow()
    # Every top-level entry on the bar must open a menu; a bare action there
    # is what macOS silently drops.
    top_level = window.menuBar().actions()
    assert top_level
    assert all(action.menu() is not None for action in top_level)

    entries = [entry.text() for entry in window.actions_menu.actions()]
    assert window.undo_action.text() in entries
    assert window.language_action.text() in entries
    window.close()


def test_undo_is_also_a_button_beside_apply(qt_app):
    """A rollback reachable only through a menu is one nobody finds in time."""
    window = MainWindow()
    assert window.undo_button.text()
    assert window.undo_button.isEnabled()
    window.close()


def test_undo_cannot_be_started_while_something_is_running(qt_app):
    window = MainWindow()
    window._busy(True, "…")
    assert not window.undo_button.isEnabled()
    assert not window.undo_action.isEnabled()
    window._busy(False)
    assert window.undo_button.isEnabled()
    window.close()


# -- sweeping files the catalog does not know --------------------------------


def test_the_sweep_is_off_until_it_is_asked_for(qt_app, mixed_gui_catalog):
    window = MainWindow(catalog=str(mixed_gui_catalog.catalog_path))
    assert pump(lambda: "files" in window.catalog_info.text())
    assert window.orphans_check.isChecked() is False
    assert window.orphan_edit.isEnabled() is False
    assert window.collect_settings().collect_orphans is False
    window.close()


def test_switching_the_sweep_on_enables_its_folder_name(qt_app, mixed_gui_catalog):
    window = MainWindow(catalog=str(mixed_gui_catalog.catalog_path))
    assert pump(lambda: "files" in window.catalog_info.text())
    window.orphans_check.setChecked(True)
    assert window.orphan_edit.isEnabled()
    settings = window.collect_settings()
    assert settings.collect_orphans
    assert settings.orphan_folder == Settings().orphan_folder
    window.close()


def test_an_empty_folder_name_falls_back_to_the_default(qt_app, mixed_gui_catalog):
    """An empty name would be refused by validation; the window must not send one."""
    window = MainWindow(catalog=str(mixed_gui_catalog.catalog_path))
    assert pump(lambda: "files" in window.catalog_info.text())
    window.orphans_check.setChecked(True)
    window.orphan_edit.setText("   ")
    assert window.collect_settings().orphan_folder == Settings().orphan_folder
    window.close()


def test_the_sweep_setting_is_remembered(qt_app):
    window = MainWindow()
    window.orphans_check.setChecked(True)
    window.orphan_edit.setText("_ohne_Katalog")
    window.close()

    again = MainWindow()
    assert again.orphans_check.isChecked()
    assert again.orphan_edit.text() == "_ohne_Katalog"
    assert again.orphan_edit.isEnabled()
    again.close()


# -- the preconditions, acknowledged before the first run --------------------


def _preconditions_for(catalog):
    from pathlib import Path as _Path

    from lrcompanion.safety import preconditions

    return preconditions(_Path(catalog), Settings(catalog=str(catalog)))


def test_the_dialog_cannot_be_confirmed_without_ticking(qt_app, mixed_gui_catalog):
    """A confirmation given by reflex is not a confirmation."""
    from lrcompanion.gui.app import PreconditionDialog

    result = _preconditions_for(mixed_gui_catalog.catalog_path)
    dialog = PreconditionDialog(result, "en")
    assert dialog.ok_button.isEnabled() is False
    dialog.acknowledge.setChecked(True)
    assert dialog.ok_button.isEnabled() is True


def test_a_blocking_finding_cannot_be_acknowledged_away(qt_app, mixed_gui_catalog):
    from lrcompanion.gui.app import PreconditionDialog
    from lrcompanion.safety import ERROR, Check, PreflightResult

    blocked = PreflightResult(
        checks=[Check("folders-connected", ERROR, "root folder missing", "Wurzel fehlt")]
    )
    dialog = PreconditionDialog(blocked, "de")
    assert dialog.acknowledge.isEnabled() is False
    dialog.acknowledge.setChecked(True)  # cannot take effect
    assert dialog.ok_button.isEnabled() is False


def test_the_dialog_reports_what_was_actually_found(qt_app, mixed_gui_catalog):
    """The point of it: real numbers, not three recited rules."""
    result = _preconditions_for(mixed_gui_catalog.catalog_path)
    names = {check.name for check in result.checks}
    assert names == {
        "lightroom-closed",
        "catalog-version",
        "folders-connected",
        "backup-present",
    }
    connected = next(c for c in result.checks if c.name == "folders-connected")
    assert connected.level == "ok"
    assert "4" in connected.message("en")  # the fixture's four photos


def test_apply_stops_when_the_preconditions_are_declined(qt_app, mixed_gui_catalog, monkeypatch):
    from PySide6.QtWidgets import QMessageBox

    window = MainWindow(catalog=str(mixed_gui_catalog.catalog_path))
    assert pump(lambda: "files" in window.catalog_info.text())
    window.preset_combo.setCurrentText("day")
    window.do_plan()
    assert pump(lambda: window.plan is not None)

    before = sorted(p.name for p in mixed_gui_catalog.images_dir.rglob("*") if p.is_file())
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: QMessageBox.Yes)
    monkeypatch.setattr(window, "_preconditions_accepted", lambda: False)
    window.do_apply()
    window.wait_for_workers()

    after = sorted(p.name for p in mixed_gui_catalog.images_dir.rglob("*") if p.is_file())
    assert after == before, "declining the preconditions must not start the run"
    window.close()


def test_the_preconditions_are_asked_once_per_catalog(qt_app, mixed_gui_catalog):
    window = MainWindow(catalog=str(mixed_gui_catalog.catalog_path))
    assert pump(lambda: "files" in window.catalog_info.text())
    window._acknowledged = str(mixed_gui_catalog.catalog_path)
    assert window._preconditions_accepted() is True  # no dialog, already given
    window.close()


# -- saying what the tool is -------------------------------------------------


def test_the_window_states_its_purpose_without_opening_anything(qt_app):
    window = MainWindow()
    text = window.purpose_label.text()
    assert "Lightroom" in text and "catalog" in text.lower()
    window.close()


def test_the_purpose_line_follows_the_language(qt_app):
    window = MainWindow(language="de")
    assert "Bibliothek" in window.purpose_label.text()
    window.toggle_language()
    assert "library" in window.purpose_label.text()
    window.close()


def test_about_says_the_revision_and_the_promise(qt_app):
    window = MainWindow()
    text = window.about_html()
    assert REVISION in text
    assert "MIT" in text
    assert "gitlab.com" in text
    assert "folder column" in text  # the promise that matters
    assert window.about_action.isEnabled()
    window.close()


def test_the_window_carries_the_mark(qt_app):
    window = MainWindow()
    icon = window.windowIcon()
    assert not icon.isNull()
    # Both cuts are in it, so a 16 px request gets the one drawn for 16 px.
    assert {size.width() for size in icon.availableSizes()} >= {16, 32, 256}
    window.close()


# -- the mark, where it can actually be seen ---------------------------------


def test_the_mark_is_inside_the_window_not_only_in_the_icon(qt_app):
    """macOS shows no icon in a title bar, so the window icon alone is invisible."""
    window = MainWindow()
    pixmap = window.logo_label.pixmap()
    assert pixmap is not None and not pixmap.isNull()
    assert pixmap.width() >= 44
    window.close()


def test_the_masthead_names_the_tool_and_says_what_it_does(qt_app):
    window = MainWindow(language="de")
    assert window.wordmark_label.text() == "LR-FolderCraft"
    assert "Bibliothek" in window.purpose_label.text()
    window.toggle_language()
    assert "library" in window.purpose_label.text()
    window.close()


def test_the_mark_takes_the_text_colour(qt_app):
    """Single-colour by design: it must follow the theme, not fight it."""
    window = MainWindow()
    first = window.logo_label.pixmap().toImage()
    window._tint_logo()
    assert window.logo_label.pixmap().toImage() == first
    window.close()


def test_the_application_carries_the_icon_for_the_dock(qt_app):
    """setWindowIcon on the window is not what the Dock or task bar reads."""
    from lrcompanion.gui.app import window_icon

    icon = window_icon()
    assert not icon.isNull()
    assert {size.width() for size in icon.availableSizes()} >= {16, 256}


# -- date levels that name the whole date ------------------------------------


def test_the_preview_shows_the_cumulative_form(qt_app):
    """The preview has to show what will be built, not what was typed."""
    window = MainWindow()
    window.preset_combo.setCurrentText("year/month/day")
    plain = window.preview_label.text()
    window.cumulative_check.setChecked(True)
    cumulative = window.preview_label.text()
    assert plain != cumulative
    assert "2019-01-03" in cumulative
    window.close()


def test_the_option_reaches_the_settings_and_is_remembered(qt_app, mixed_gui_catalog):
    window = MainWindow(catalog=str(mixed_gui_catalog.catalog_path))
    assert pump(lambda: "files" in window.catalog_info.text())
    window.cumulative_check.setChecked(True)
    assert window.collect_settings().cumulative_dates is True
    window.close()

    again = MainWindow()
    assert again.cumulative_check.isChecked()
    again.close()


# -- one way of working, several libraries -----------------------------------


def test_the_shortcut_sets_the_dated_folder_default(qt_app, mixed_gui_catalog):
    """One click instead of a rule the operator has to know how to write."""
    window = MainWindow(catalog=str(mixed_gui_catalog.catalog_path))
    assert pump(lambda: "files" in window.catalog_info.text())
    assert window.dated_refile_check.isChecked() is False

    window.dated_refile_check.setChecked(True)
    assert window.dated_combo.currentText() == "refile"
    assert window.collect_settings().dated_folder_action == "refile"
    window.close()


def test_the_shortcut_and_the_box_below_stay_in_step(qt_app, mixed_gui_catalog):
    """Two controls, one setting -- they must never disagree."""
    window = MainWindow(catalog=str(mixed_gui_catalog.catalog_path))
    assert pump(lambda: "files" in window.catalog_info.text())
    window.dated_combo.setCurrentText("refile")
    assert window.dated_refile_check.isChecked()
    window.dated_combo.setCurrentText("keep")
    assert window.dated_refile_check.isChecked() is False
    window.close()


def test_a_profile_carries_the_options_and_no_library(qt_app, mixed_gui_catalog, tmp_path):
    window = MainWindow(catalog=str(mixed_gui_catalog.catalog_path))
    assert pump(lambda: "files" in window.catalog_info.text())
    window.preset_combo.setCurrentText("year/month/day")
    window.cumulative_check.setChecked(True)
    window.dated_refile_check.setChecked(True)
    window.mismatch_combo.setCurrentText("leave")
    window.exclude_edit.setText("tif")
    window.rules = [("_extern", "leave")]
    window.target_edit.setText(str(tmp_path / "Neu"))
    window._target_named(str(tmp_path / "Neu"))

    # What New does once the name has been given.
    window._write_profile("Meine Arbeitsweise")
    window.close()

    stored = Settings.load_profile("Meine Arbeitsweise")
    assert stored.cumulative_dates is True
    assert stored.dated_folder_action == "refile"
    assert stored.mismatch_action == "leave"
    assert stored.exclude_extensions == ("tif",)
    # nothing belonging to that one library
    assert stored.catalog == ""
    assert stored.target_root is None
    assert stored.folder_rules == ()
    assert stored.folder_actions == {}


def test_loading_a_profile_leaves_this_library_alone(qt_app, mixed_gui_catalog, tmp_path):
    """The options change; the catalog, the target and the rules do not."""
    Settings(
        structure=("{yyyy}", "{mm}", "{dd}"),
        cumulative_dates=True,
        dated_folder_action="refile",
        conflict="skip",
    ).save_profile("Standard")

    window = MainWindow(catalog=str(mixed_gui_catalog.catalog_path))
    assert pump(lambda: "files" in window.catalog_info.text())
    target = str(tmp_path / "Ziel")
    window.target_edit.setText(target)
    window._target_named(target)
    window.rules = [("Urlaub", "leave")]

    window._refresh_profiles("Standard")
    assert window.current_profile() == "Standard"
    window.load_profile()
    assert pump(lambda: window.plan is not None)

    assert window.cumulative_check.isChecked()
    assert window.dated_combo.currentText() == "refile"
    assert window.conflict_combo.currentText() == "skip"
    assert window.catalog_edit.text() == str(mixed_gui_catalog.catalog_path)
    assert window.target_edit.text() == target
    assert window.rules == [("Urlaub", "leave")]
    window.close()


def test_a_profile_never_carries_a_safety_override(qt_app, tmp_path):
    """ "Ignore the lock" must not travel to the next library unnoticed."""
    Settings(
        catalog="x.lrcat", ignore_lock=True, backup_catalog=False, allow_unsupported_catalog=True
    ).save_profile("Riskant")
    back = Settings.load_profile("Riskant")
    assert back.ignore_lock is False
    assert back.backup_catalog is True
    assert back.allow_unsupported_catalog is False


def test_the_profile_buttons_need_a_profile_to_act_on(qt_app):
    """All but New. Making one is the only thing that works from nothing."""
    window = MainWindow()
    window._refresh_profiles()
    assert window.current_profile() == ""
    assert window.profile_new.isEnabled()
    for button in (window.profile_load, window.profile_save, window.profile_delete):
        assert not button.isEnabled()

    Settings().save_profile("Vorhanden")
    window._refresh_profiles("Vorhanden")
    assert window.current_profile() == "Vorhanden"
    for button in (window.profile_load, window.profile_save, window.profile_delete):
        assert button.isEnabled()
    window.close()


def test_saving_without_a_profile_chosen_says_so_instead_of_writing_one(qt_app):
    """The old window let a name typed into the box become a new profile.

    Which is how somebody ends up with a profile they never meant to make, and
    why making one is now a button of its own.
    """
    from lrcompanion.gui import app as gui_app

    window = MainWindow()
    window._refresh_profiles()
    seen = []
    original = gui_app.QMessageBox.information
    gui_app.QMessageBox.information = staticmethod(lambda *a, **k: seen.append(a[-1]))
    try:
        window.save_profile()
    finally:
        gui_app.QMessageBox.information = original
    assert seen == [tr("profile_pick_first", window.language)]
    assert window.current_profile() == ""
    window.close()


def test_a_profile_can_be_handed_over_and_taken_back_in(qt_app, tmp_path, monkeypatch):
    """O-19 through the window: the file goes where the operator says."""
    from lrcompanion.config import profiles_dir
    from lrcompanion.gui import app as gui_app

    Settings(structure=("{camera_slug}",), conflict="skip").save_profile("Weitergabe")
    window = MainWindow()
    window._refresh_profiles("Weitergabe")
    assert window.profile_export.isEnabled()

    handed_over = tmp_path / "weitergabe.lrfc-profile.json"
    monkeypatch.setattr(
        gui_app.QFileDialog,
        "getSaveFileName",
        staticmethod(lambda *a, **k: (str(handed_over), "")),
    )
    window.export_profile()
    assert handed_over.is_file()

    # Arriving somewhere that has never seen it.
    (profiles_dir() / "Weitergabe.json").unlink()
    window._refresh_profiles()
    monkeypatch.setattr(
        gui_app.QFileDialog,
        "getOpenFileName",
        staticmethod(lambda *a, **k: (str(handed_over), "")),
    )
    window.import_profile()
    assert "Weitergabe" in list_profiles()
    assert Settings.load_profile("Weitergabe").conflict == "skip"
    window.close()


def test_exporting_needs_a_profile_chosen(qt_app):
    from lrcompanion.gui import app as gui_app

    window = MainWindow()
    window._refresh_profiles()
    seen = []
    original = gui_app.QMessageBox.information
    gui_app.QMessageBox.information = staticmethod(lambda *a, **k: seen.append(a[-1]))
    try:
        window.export_profile()
    finally:
        gui_app.QMessageBox.information = original
    assert seen == [tr("profile_pick_first", window.language)]
    window.close()


def test_a_profile_can_be_taken_away_again(qt_app):
    from lrcompanion.gui import app as gui_app

    # Written directly: making one through the window needs a catalog, and
    # this is about taking one away.
    Settings().save_profile("Wegdamit")
    window = MainWindow()
    window._refresh_profiles("Wegdamit")
    assert window.current_profile() == "Wegdamit"

    original = gui_app.QMessageBox.question
    gui_app.QMessageBox.question = staticmethod(lambda *a, **k: gui_app.QMessageBox.Yes)
    try:
        window.remove_profile()
    finally:
        gui_app.QMessageBox.question = original
    assert "Wegdamit" not in list_profiles()
    assert window.current_profile() == ""
    window.close()


def test_a_superseded_plan_never_becomes_the_one_that_would_run(qt_app, mixed_gui_catalog):
    """Two plans can overlap on a large catalog; the older must not win.

    Without this the slower, earlier plan lands last and Apply runs something
    that does not match the settings on screen.
    """
    window = MainWindow(catalog=str(mixed_gui_catalog.catalog_path))
    assert pump(lambda: "files" in window.catalog_info.text())
    window.preset_combo.setCurrentText("day")
    window.do_plan()
    assert pump(lambda: window.plan is not None)
    current = window.plan

    # A result arriving from an earlier request must be ignored.
    stale_ticket = window._plan_ticket - 1
    window._plan_ready("not a plan", None, stale_ticket)
    assert window.plan is current

    # while the newest one is accepted
    window._plan_ready(current, None, window._plan_ticket)
    assert window.plan is current
    window.close()


def test_plan_results_are_handled_on_the_main_thread(qt_app, mixed_gui_catalog):
    """Connect a bound method, never a lambda.

    A lambda has no QObject receiver, so Qt makes the connection direct instead
    of queued and the slot runs on the worker thread -- where building the
    folder table's combo boxes is illegal. Qt says so on stderr and then hands
    back widgets whose signals never fire again, which looks like the interface
    ignoring the operator.

    The override has to be a real method of a QObject subclass: assigning a
    plain function to the instance recreates the very bug being tested for.
    """
    import threading

    seen = {}

    class Watched(MainWindow):
        def _plan_ready(self, plan, checks, ticket):
            seen["thread"] = threading.current_thread()
            super()._plan_ready(plan, checks, ticket)

    window = Watched(catalog=str(mixed_gui_catalog.catalog_path))
    assert pump(lambda: "files" in window.catalog_info.text())
    window.do_plan()
    assert pump(lambda: window.plan is not None)
    assert seen["thread"] is threading.main_thread()
    window.close()


def test_the_run_list_reads_properly(qt_app, mixed_gui_catalog, tmp_path):
    """It showed a column of raw placeholders and a truncated clock."""
    from pathlib import Path as _Path

    from lrcompanion.catalog import CatalogReader, open_catalog
    from lrcompanion.executor import execute
    from lrcompanion.gui.app import RunPickerDialog
    from lrcompanion.planner import build_plan
    from lrcompanion.runs import history

    settings = Settings(
        catalog=str(mixed_gui_catalog.catalog_path),
        dry_run=False,
        structure=("{yyyy}", "{mm}", "{dd}"),
        cumulative_dates=True,
        backup_dir=str(tmp_path / "backups"),
    )
    with open_catalog(mixed_gui_catalog.catalog_path) as conn:
        plan = build_plan(CatalogReader(conn), settings)
    execute(plan, settings)

    records = history(_Path(mixed_gui_catalog.catalog_path))
    dialog = RunPickerDialog(records, "de")
    table = dialog.table

    import re as _re

    when = table.item(0, 0).text()
    # date, two spaces, HH:MM -- it used to print "06:1", because the wider
    # separator was inserted before the text was cut to length.
    assert _re.fullmatch(r"\d{4}-\d{2}-\d{2} {2}\d{2}:\d{2}", when), when

    shown = table.item(0, 1).text()
    assert "{" not in shown, "placeholders are not what a reader wants"
    assert shown == "2019/2019-01/2019-01-03"
    assert table.item(0, 1).toolTip() == "{yyyy}/{yyyy}-{mm}/{yyyy}-{mm}-{dd}"


def test_geometry_from_a_window_that_was_never_shown_is_not_saved(qt_app):
    """It came back as a 640x480 window with two panes collapsed to nothing.

    Read before the window has been laid out, Qt hands back its defaults and
    zero-height sections. Saving that and restoring it made the page look
    broken -- which is what the user saw after a dialog appeared on startup.
    """
    window = MainWindow()
    assert window._was_shown is False
    state = window.collect_state()
    assert "window" not in state and "splitter" not in state
    window.close()


def test_geometry_is_saved_once_the_window_has_been_shown(qt_app):
    window = MainWindow()
    window.show()
    qt_app.processEvents()
    state = window.collect_state()
    assert state["window"][0] >= 720 and state["window"][1] >= 420
    assert len(state["splitter"]) == window.splitter.count()
    assert sum(state["splitter"]) > 0
    window.close()


def test_a_saved_page_layout_survives_the_round_trip(qt_app):
    from PySide6.QtGui import QGuiApplication

    # Never larger than the screen, so pick something that fits this one.
    bounds = QGuiApplication.primaryScreen().availableGeometry()
    wanted = (min(900, bounds.width()), min(700, bounds.height()))

    window = MainWindow()
    window.show()
    qt_app.processEvents()
    window.resize(*wanted)
    qt_app.processEvents()
    window.close()

    again = MainWindow()
    assert (again.width(), again.height()) == wanted
    again.close()


def test_without_a_catalog_the_runs_are_not_reported_as_none(qt_app, tmp_path):
    """The journals live beside the catalog, so an unnamed catalog is its own case.

    Reporting "no runs recorded" there sends the user hunting for a file that
    is not missing -- which is exactly what happened once the remembered
    catalog was lost.
    """
    from lrcompanion.gui.i18n import tr

    window = MainWindow()
    window.catalog_edit.setText("")
    assert window._nothing_recorded() == tr("no_catalog_for_runs", window.language)

    catalog = tmp_path / "Library.lrcat"
    catalog.write_bytes(b"")
    window.catalog_edit.setText(str(catalog))
    assert window._nothing_recorded() == tr("history_empty", window.language)
    window.close()


def test_undo_without_a_catalog_offers_no_file_chooser(qt_app):
    """Rather than open one at a folder that has held no journal for revisions."""
    window = MainWindow()
    window.catalog_edit.setText("")
    seen = []
    from lrcompanion.gui import app as gui_app

    original = gui_app.QMessageBox.information
    gui_app.QMessageBox.information = staticmethod(lambda *a, **k: seen.append(a[-1]))
    try:
        assert window._choose_journal() == ""
    finally:
        gui_app.QMessageBox.information = original
    from lrcompanion.gui.i18n import tr

    assert seen == [tr("no_catalog_for_runs", window.language)]
    window.close()


# -- the tabbed window -------------------------------------------------------


def test_every_setting_lives_in_a_tab_that_can_be_reached(qt_app):
    """Nothing may be stranded outside the five tabs.

    The window this replaced stacked everything in one scrolling column, and
    the structure, the options and the rules were below the visible edge on a
    normal screen. That is the failure this checks against.
    """
    window = MainWindow()
    assert window.tabs.count() == 5
    boxes = {
        window.catalog_group,
        window.source_group,
        window.target_group,
        window.structure_group,
        window.options_group,
        window.folders_group,
        window.findings_group,
    }
    reachable = set()
    for index in range(window.tabs.count()):
        page = window.tabs.widget(index)
        for box in boxes:
            if box.isAncestorOf(page) or page.isAncestorOf(box):
                reachable.add(box)
    assert boxes - reachable == set()
    window.close()


def test_a_finished_plan_brings_the_result_forward(qt_app, mixed_gui_catalog):
    window = MainWindow(catalog=str(mixed_gui_catalog.catalog_path))
    assert pump(lambda: "files" in window.catalog_info.text())
    window.tabs.setCurrentIndex(2)
    window.plan_and_review()
    assert pump(lambda: window.plan is not None)
    assert window.tabs.currentIndex() == window.RESULT_TAB
    window.close()


def test_a_re_plan_leaves_the_operator_where_they_are(qt_app, mixed_gui_catalog):
    """Changing a rule re-plans. Being thrown to another tab for it would be
    the crowding problem again in a different coat."""
    window = MainWindow(catalog=str(mixed_gui_catalog.catalog_path))
    assert pump(lambda: "files" in window.catalog_info.text())
    window.plan_and_review()
    assert pump(lambda: window.plan is not None)

    window.tabs.setCurrentIndex(3)
    window.rules = [("Urlaub", "leave")]
    window._rules_changed()
    assert pump(lambda: window.plan is not None)
    for _ in range(30):
        QCoreApplication.processEvents()
    assert window.tabs.currentIndex() == 3, "a re-plan moved the window"
    window.close()


def test_the_open_tab_survives_a_restart(qt_app):
    window = MainWindow()
    window.show()
    QCoreApplication.processEvents()
    window.tabs.setCurrentIndex(3)
    state = window.collect_state()
    window.close()
    assert state["tab"] == 3

    again = MainWindow()
    again.state = state
    again._apply_state()
    assert again.tabs.currentIndex() == 3
    again.close()


def test_the_buttons_run_from_looking_to_acting_to_taking_back(qt_app):
    """Order is the point: Undo must not read as the step after Apply."""
    window = MainWindow()
    order = [window.plan_button, window.apply_button, window.undo_button, window.history_button]
    positions = [button.mapTo(window, button.rect().topLeft()).x() for button in order]
    assert positions == sorted(positions), "the buttons are out of order"

    # And a rule between the two groups, actually painted rather than merely
    # added: a one-pixel sunken VLine drew nothing in several styles, and the
    # gap then reads as a spacing mistake.
    window.resize(1180, 820)
    window.show()
    QCoreApplication.processEvents()
    image = window.grab().toImage()
    middle = window.plan_button.mapTo(window, window.plan_button.rect().center()).y()
    start = window.apply_button.mapTo(window, window.apply_button.rect().topRight()).x()
    end = window.undo_button.mapTo(window, window.undo_button.rect().topLeft()).x()
    drawn = [x for x in range(start + 4, end - 4) if image.pixelColor(x, middle).lightness() < 200]
    assert drawn, "no rule is drawn between the two groups of buttons"
    window.close()


# -- the right click (O-47) --------------------------------------------------


@pytest.fixture
def menus_shown(monkeypatch):
    """Every menu a right click builds, caught just short of the modal step."""
    from lrcompanion.gui import menus

    shown = []
    monkeypatch.setattr(menus.Reveal, "show_menu", lambda self, menu, where: shown.append(menu))
    return shown


def _entry(menu, key, language):
    from lrcompanion.gui.menus import tr as menu_text
    from lrcompanion.reveal import file_manager

    wanted = menu_text(key, language).format(f=file_manager(language))
    return next((a for a in menu.actions() if a.text() == wanted), None)


def test_a_right_click_on_the_catalog_field_offers_lightroom_and_keeps_paste(
    qt_app, mixed_gui_catalog, menus_shown
):
    import gc

    window = MainWindow()
    gc.collect()
    field = window.catalog_edit
    middle = field.rect().center()

    field.clear()
    field.customContextMenuRequested.emit(middle)
    own = [a.text() for a in menus_shown[-1].actions() if a.text()]
    assert own, "an empty field lost the menu it came with"
    assert _entry(menus_shown[-1], "open_library", window.language) is None

    field.setText(str(mixed_gui_catalog.catalog_path))
    field.customContextMenuRequested.emit(middle)
    texts = [a.text() for a in menus_shown[-1].actions() if a.text()]
    assert texts[: len(own)] == own
    assert _entry(menus_shown[-1], "open_library", window.language).isEnabled()
    assert _entry(menus_shown[-1], "show_library", window.language) is not None

    # A folder in the field is shown, never handed to Lightroom.
    field.setText(str(mixed_gui_catalog.images_dir))
    field.customContextMenuRequested.emit(middle)
    assert _entry(menus_shown[-1], "open_library", window.language) is None
    assert _entry(menus_shown[-1], "show_folder", window.language) is not None
    window.close()


def test_lightroom_is_not_offered_the_catalog_while_it_is_being_written(
    qt_app, mixed_gui_catalog, menus_shown
):
    window = MainWindow()
    window.catalog_edit.setText(str(mixed_gui_catalog.catalog_path))
    for busy in (True, False):
        window._busy(busy)
        window.catalog_edit.customContextMenuRequested.emit(window.catalog_edit.rect().center())
        assert _entry(menus_shown[-1], "open_library", window.language).isEnabled() is not busy
        assert _entry(menus_shown[-1], "show_library", window.language).isEnabled()
    window.close()


def test_the_menu_follows_the_window_into_the_other_language(
    qt_app, mixed_gui_catalog, menus_shown
):
    window = MainWindow(language="en")
    window.catalog_edit.setText(str(mixed_gui_catalog.catalog_path))
    window.toggle_language()
    window.catalog_edit.customContextMenuRequested.emit(window.catalog_edit.rect().center())
    assert _entry(menus_shown[-1], "open_library", "de") is not None
    assert _entry(menus_shown[-1], "open_library", "en") is None
    window.close()


def test_a_right_click_on_a_folder_shows_the_one_on_disk(
    qt_app, builder, tmp_path, menus_shown, monkeypatch
):
    """Two root folders can both hold a ``2019/``; each row knows its own.

    Clicked on the dropdown's column as well, which has no table item.
    """
    from lrcompanion import reveal
    from lrcompanion.gui import menus

    asked = []
    monkeypatch.setattr(reveal.subprocess, "run", lambda command, **k: asked.append(command[-1]))
    # A wrong path ends in a modal "not there any more", which would hang here.
    gone = []
    monkeypatch.setattr(
        menus.QMessageBox, "information", staticmethod(lambda *a, **k: gone.append(a[-1]))
    )
    second = builder.add_root_folder(tmp_path / "second", "second")
    for name in ("A", "B"):
        builder.add_photo(name + ".CR2", "2019-01-03T10:00:00", folder="2019/Urlaub/")
        builder.add_photo_to_root(
            second, name + "2.CR2", "2019-01-03T10:00:00", folder="2019/Urlaub/"
        )
    # A second folder in each, or the only one is the anchor and has no dropdown.
    builder.add_photo("C.CR2", "2019-04-21T10:00:00", folder="Ostern/")
    builder.add_photo_to_root(second, "C2.CR2", "2019-04-21T10:00:00", folder="Ostern/")
    window = MainWindow(catalog=str(builder.catalog_path))
    assert pump(lambda: "files" in window.catalog_info.text())
    window.do_plan()
    assert pump(lambda: window.plan is not None)

    table = window.folder_table
    rows = [r for r, c in enumerate(window.cases) if c.path_from_root == "2019/Urlaub/"]
    assert len(rows) == 2
    for column in (0, 4):
        asked.clear()
        for row in rows:
            where = table.visualRect(table.model().index(row, column)).center()
            assert (table.cellWidget(row, column) is not None) is (column == 4)
            table.customContextMenuRequested.emit(where)
            _entry(menus_shown.pop(), "show_folder", window.language).trigger()
        assert not gone
        assert set(asked) == {
            str(builder.images_dir / "2019" / "Urlaub"),
            str(tmp_path / "second" / "2019" / "Urlaub"),
        }
    window.close()
