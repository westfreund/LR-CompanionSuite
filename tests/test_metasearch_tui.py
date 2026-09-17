"""Smoke tests for the LR-MetaSearch Textual front end (O-33).

Skipped automatically when Textual is not installed, because the TUI is an
optional extra -- the same contract the folder tool's own TUI tests keep.
"""

from __future__ import annotations

import asyncio

import pytest

textual = pytest.importorskip("textual")

from textual.widgets import DataTable, Input, TabbedContent  # noqa: E402

from lrcompanion.metasearch.scan import scan  # noqa: E402
from lrcompanion.metasearch.store import Index  # noqa: E402
from lrcompanion.metasearch.tui.app import MetaSearchTuiApp  # noqa: E402
from lrcompanion.version import REVISION  # noqa: E402


@pytest.fixture
def scanned_index(builder, tmp_path):
    """An index file already scanned from a small catalog, ready to reopen."""
    holiday = builder.add_keyword("Urlaub")
    first = builder.add_photo("A0001.CR2", "2019-01-03T11:00:00", camera="Canon EOS 70D")
    builder.add_photo("A0002.CR2", "2019-01-03T11:05:00", camera="Nikon Z6")
    builder.tag(first, holiday)
    builder._conn.execute("UPDATE Adobe_images SET rating = 4 WHERE rootFile = ?", (first,))
    builder._conn.commit()

    path = tmp_path / "index.db"
    with Index.open(path) as index:
        scan([builder.catalog_path], index)
    return path


async def _drive(app, steps):
    async with app.run_test(size=(160, 60)) as pilot:
        await pilot.pause()
        return await steps(app, pilot)


def test_header_shows_the_revision():
    app = MetaSearchTuiApp()
    assert REVISION in app.SUB_TITLE


def test_searching_fills_the_results_table(scanned_index):
    async def steps(app, pilot):
        app.query_one("#kw-keywords", Input).value = "Urlaub"
        await pilot.pause()
        app._search_pressed()
        for _ in range(80):
            await pilot.pause(0.05)
            if app.current_hits:
                break
        assert len(app.current_hits) == 1
        table = app.query_one("#results", DataTable)
        assert table.row_count == 1
        return True

    app = MetaSearchTuiApp(index_path=str(scanned_index))
    assert asyncio.run(_drive(app, steps))


def test_an_empty_search_is_refused(scanned_index):
    async def steps(app, pilot):
        app._search_pressed()
        await pilot.pause()
        assert app.current_hits == []
        return True

    app = MetaSearchTuiApp(index_path=str(scanned_index))
    assert asyncio.run(_drive(app, steps))


def test_marking_a_search_shows_up_in_the_label_table(scanned_index):
    async def steps(app, pilot):
        app.query_one("#kw-keywords", Input).value = "Urlaub"
        app._search_pressed()
        for _ in range(80):
            await pilot.pause(0.05)
            if app.current_hits:
                break
        app.query_one("#tabs", TabbedContent).active = "pane-curating"
        await pilot.pause()
        app.query_one("#mark-label", Input).value = "pick"
        app._mark_or_unmark(True)
        await pilot.pause()
        table = app.query_one("#labels", DataTable)
        assert table.row_count == 1
        return True

    app = MetaSearchTuiApp(index_path=str(scanned_index))
    assert asyncio.run(_drive(app, steps))


def test_saving_and_loading_a_filter_set(scanned_index):
    async def steps(app, pilot):
        app.query_one("#kw-keywords", Input).value = "Urlaub"
        app._search_pressed()
        for _ in range(80):
            await pilot.pause(0.05)
            if app.current_hits:
                break
        app.query_one("#tabs", TabbedContent).active = "pane-curating"
        await pilot.pause()
        app.query_one("#set-name", Input).value = "holidays"
        app._set_save_pressed()
        await pilot.pause()
        assert app.query_one("#filtersets", DataTable).row_count == 1

        app.query_one("#kw-keywords", Input).value = ""
        app.current_hits = []
        app._set_load_pressed()
        for _ in range(80):
            await pilot.pause(0.05)
            if app.current_hits:
                break
        assert len(app.current_hits) == 1
        return True

    app = MetaSearchTuiApp(index_path=str(scanned_index))
    assert asyncio.run(_drive(app, steps))


def test_exporting_the_current_search(scanned_index, tmp_path):
    async def steps(app, pilot):
        app.query_one("#kw-keywords", Input).value = "Urlaub"
        app._search_pressed()
        for _ in range(80):
            await pilot.pause(0.05)
            if app.current_hits:
                break
        app.query_one("#tabs", TabbedContent).active = "pane-export"
        await pilot.pause()
        target = tmp_path / "out"
        app.query_one("#export-target", Input).value = str(target)
        app._export_pressed()
        for _ in range(80):
            await pilot.pause(0.05)
            if target.exists() and any(target.iterdir()):
                break
        assert any(target.iterdir())
        return True

    app = MetaSearchTuiApp(index_path=str(scanned_index))
    assert asyncio.run(_drive(app, steps))


def test_language_toggle(scanned_index):
    async def steps(app, pilot):
        assert app.language == "en"
        await pilot.press("f1")
        await pilot.pause()
        assert app.language == "de"
        return True

    app = MetaSearchTuiApp(index_path=str(scanned_index))
    assert asyncio.run(_drive(app, steps))


# -- picked values in the terminal (O-37) ------------------------------------


def test_a_picked_value_narrows_a_search(scanned_index):
    """The terminal reaches the same criteria the window does, by one line."""

    async def steps(app, pilot):
        app.query_one("#kw-is", Input).value = "camera=Nikon Z6"
        await pilot.pause()
        app._search_pressed()
        for _ in range(80):
            await pilot.pause(0.05)
            if app.current_hits:
                break
        assert [hit.file_name for hit in app.current_hits] == ["A0002.CR2"]
        return True

    app = MetaSearchTuiApp(index_path=str(scanned_index))
    assert asyncio.run(_drive(app, steps))


def test_a_line_that_cannot_be_read_stops_the_search(scanned_index):
    """Quietly ignoring a criterion would answer a question nobody asked."""

    async def steps(app, pilot):
        app.query_one("#kw-is", Input).value = "kamera=Nikon"
        await pilot.pause()
        app._search_pressed()
        await pilot.pause()
        assert not app.current_hits
        return True

    app = MetaSearchTuiApp(index_path=str(scanned_index))
    assert asyncio.run(_drive(app, steps))


def test_the_value_screen_offers_what_the_index_holds(scanned_index):
    from lrcompanion.metasearch.query import Filter
    from lrcompanion.metasearch.tui.app import ValuesScreen

    async def steps(app, pilot):
        screen = ValuesScreen(str(scanned_index), Filter(), "", "en")
        app.push_screen(screen)
        await pilot.pause()
        assert {value.value for value in screen.offered} == {"Urlaub"}
        # ... and the same screen answers for every other field in turn.
        screen.field = "camera"
        screen._reload()
        await pilot.pause()
        assert {value.value for value in screen.offered} == {"Canon EOS 70D", "Nikon Z6"}
        return True

    app = MetaSearchTuiApp(index_path=str(scanned_index))
    assert asyncio.run(_drive(app, steps))


def test_the_terminal_searches_by_flag(builder, tmp_path):
    """The same criteria as the window, reached the same way."""
    builder.add_photo("A0001.CR2", pick=1)
    builder.add_photo("A0002.CR2", pick=-1)
    path = tmp_path / "index.db"
    with Index.open(path) as index:
        scan([builder.catalog_path], index)

    async def steps(app, pilot):
        app.query_one("#kw-is", Input).value = "pick=rejected"
        await pilot.pause()
        app._search_pressed()
        for _ in range(80):
            await pilot.pause(0.05)
            if app.current_hits:
                break
        assert [hit.file_name for hit in app.current_hits] == ["A0002.CR2"]
        return True

    app = MetaSearchTuiApp(index_path=str(path))
    assert asyncio.run(_drive(app, steps))
