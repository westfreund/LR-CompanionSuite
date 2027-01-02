"""Regenerate the screenshots in docs/images from the current code.

The images in the READMEs went stale within one revision because there was no
way to remake them. This script builds a small demonstration catalog, drives
both interfaces against it and writes the four files, so the pictures can be
refreshed as part of a release rather than redrawn by hand.

    python scripts/make_screenshots.py

Needs the tui and gui extras. Run it from the repository root.
"""

from __future__ import annotations

import asyncio
import os
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))

# The window remembers what it was last set to, and this script sets it to a
# throwaway catalog in a temporary directory. Left alone it would write that
# path into the real configuration and the operator's next start would point at
# a catalog that no longer exists -- so the whole run gets its own config home.
_CONFIG_HOME = tempfile.mkdtemp(prefix="lrfc-screenshots-")
os.environ["LRFC_CONFIG_DIR"] = _CONFIG_HOME

IMAGES = ROOT / "docs" / "images"
LANGUAGES = ("en", "de")


def build_demo_catalog(directory: Path):
    """A library with the shapes the screenshots should show off."""
    from conftest import CatalogBuilder

    builder = CatalogBuilder(directory, catalog_name="Beispiel.lrcat")
    for day, name in (("01-03", "A0001"), ("01-03", "A0002"), ("02-14", "A0003")):
        builder.add_photo(
            "{n}.CR2".format(n=name), "2019-{d}T11:00:00".format(d=day), folder="raw2019/"
        )
    builder.add_photo("U1.CR2", "2019-05-20T11:00:00", folder="raw2019/Urlaub/")
    builder.add_photo("U2.CR2", "2019-05-21T11:00:00", folder="raw2019/Urlaub/")
    builder.add_photo("D1.CR2", "2019-03-10T11:00:00", folder="raw2019/2019-03-10 Fasching/")
    # A photo whose own date disagrees with the folder naming the session --
    # this is what puts a row in the findings table.
    builder.add_photo("D2.CR2", "2019-07-07T11:00:00", folder="raw2019/2019-03-10 Fasching/")
    # Keywords, so the search window has something to find. Lightroom users
    # keep them; a demonstration catalog without any shows an empty table.
    holiday = builder.add_keyword("Urlaub")
    carnival = builder.add_keyword("Fasching")
    for file_id in builder.query("SELECT id_local FROM AgLibraryFile ORDER BY id_local"):
        builder.tag(file_id[0], holiday if file_id[0] % 2 else carnival)
    return builder


def shoot_tui(catalog: Path) -> None:
    from lrcompanion.tui.app import LRFolderCraftApp

    async def run(language: str) -> None:
        app = LRFolderCraftApp(catalog=str(catalog), language=language)
        async with app.run_test(size=(150, 42)) as pilot:
            await pilot.pause()
            await asyncio.sleep(0.5)
            target = IMAGES / "tui-{lang}.svg".format(lang=language)
            app.save_screenshot(str(target))
            print("  wrote {p}".format(p=target.relative_to(ROOT)))

    for language in LANGUAGES:
        asyncio.run(run(language))


def shoot_gui(catalog: Path) -> None:
    """Two pictures per language: what you meet, and what you work in.

    One shot cannot do both since the window went to tabs -- the first tab is
    where a reader starts, and the folder table is where the tool earns its
    keep.
    """
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication

    from lrcompanion.gui.app import MainWindow

    app = QApplication.instance() or QApplication([])
    for language in LANGUAGES:
        window = MainWindow(catalog=str(catalog), language=language)
        window.resize(1180, 820)
        window.show()
        for _ in range(80):  # let the catalog worker finish and the plan land
            app.processEvents()
        window.do_plan()
        for _ in range(200):
            app.processEvents()
            if window.plan is not None:
                break
        for _ in range(20):
            app.processEvents()
        for tab, suffix in ((0, ""), (3, "-folders")):
            window.tabs.setCurrentIndex(tab)
            for _ in range(20):
                app.processEvents()
            target = IMAGES / "gui-{lang}{s}.png".format(lang=language, s=suffix)
            window.grab().save(str(target))
            print("  wrote {p}".format(p=target.relative_to(ROOT)))
        window.close()
        app.processEvents()


def _tab(window, key: str) -> int:
    """Which tab carries *key*, by name rather than by position."""
    for position, (name, _hint, _page) in enumerate(window.tab_pages):
        if name == key:
            return position
    raise SystemExit("no tab called {k}".format(k=key))


def shoot_checkversion(catalog: Path) -> None:
    """The LR-CheckVersion window, looking over a folder of libraries."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication

    from lrcompanion.checkversion.gui.app import CheckVersionWindow

    app = QApplication.instance() or QApplication([])
    for language in LANGUAGES:
        window = CheckVersionWindow(language=language)
        window.resize(1000, 660)
        window.show()
        # The folder the demonstration catalog sits in, read now: the index is
        # not something a screenshot should depend on.
        window.source_combo.setCurrentIndex(1)
        window.folder_edit.setText(str(catalog.parent))
        for _ in range(40):
            app.processEvents()
        window.do_look()
        for _ in range(40):
            app.processEvents()
        target = IMAGES / "checkversion-{lang}.png".format(lang=language)
        window.grab().save(str(target))
        print("  wrote {p}".format(p=target.relative_to(ROOT)))
        window.close()
        app.processEvents()


def shoot_keywordcraft(directory: Path) -> None:
    """The LR-KeywordCraft window, with a library of its own.

    Not the demonstration catalog of the others: this one is about what the
    folders are called, so it needs folders that say something.
    """
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QApplication

    from conftest import CatalogBuilder
    from lrcompanion.keywordcraft import spelling
    from lrcompanion.keywordcraft.gui.app import KeywordCraftWindow

    # Invented as well: the dictionary of this computer may say something else tomorrow.
    said = {"Leuchturm": ["Leuchtturm"], "Herbstreisse": ["Herbstreise"], "Bilderschule": []}
    spelling.ask_macos = lambda words: {word: said[word] for word in words if word in said}

    builder = CatalogBuilder(directory / "keywords", "Fujifilm.lrcat").with_keyword_list()
    year = builder.add_keyword("2026", parent=builder.root_keyword)
    number = 0
    for folder, count in (
        ("2026-09/2026-09-07 Hafen - Nacht/", 12),
        ("2026-10/2026-10-19...26 Herbstreisse/", 31),
        ("2026-11/2026-11-20 Bilderschule/", 24),
        ("2026-11/2026-11-21 Weihnachtsmarkt/", 18),
        ("2026-12/2026-12-05 Weinachtsmarkt/", 14),
        ("2026-12/2026-12-12 Hafen mit Bilderschule/", 22),
        ("2026-12/2026-12-24 Ein langer Abend bei Freunden am See/", 27),
        ("Portfolio/", 9),
    ):
        for _ in range(count):
            number += 1
            photo = builder.add_photo("F{n:04d}.RAF".format(n=number), folder=folder)
            if number % 3:
                builder.tag(photo, year)
    _existing_keywords(builder)
    builder.close()

    app = QApplication.instance() or QApplication([])
    for language in LANGUAGES:
        window = KeywordCraftWindow(language=language, catalog=str(builder.catalog_path))
        window.resize(1060, 720)
        window.show()
        for ready in (
            lambda w=window: w.opened is not None and not w.threads,
            lambda w=window: w.plan is not None,
        ):
            for _ in range(2000):
                app.processEvents()
                if ready():
                    break
                time.sleep(0.005)
            for item in window._items():  # noqa: SLF001 - there is no public way to tick
                if item.text(0) == "2026-11":
                    item.setCheckState(0, Qt.Checked)
        target = IMAGES / "keywordcraft-{lang}.png".format(lang=language)
        window.grab().save(str(target))
        print("  wrote {p}".format(p=target.relative_to(ROOT)))
        window.tabs.setCurrentIndex(1)
        for _ in range(20):
            app.processEvents()
        target = IMAGES / "keywordcraft-keywords-{lang}.png".format(lang=language)
        window.grab().save(str(target))
        print("  wrote {p}".format(p=target.relative_to(ROOT)))
        window.tabs.setCurrentIndex(0)
        _shoot_names(window, language)
        window.close()
        app.processEvents()


def _existing_keywords(builder) -> None:
    """Invented ones, with a few slips among them for the page that finds them."""
    photos = [row[0] for row in builder.query("select rootFile from Adobe_images order by 1")]
    places = builder.add_keyword("Orte", parent=builder.root_keyword)
    for name, count, parent in (
        ("Stockholm", 64, places),
        ("Stokholm", 3, places),
        ("Hafen", 41, builder.root_keyword),
        ("Hafen", 6, places),
        ("Portrait", 38, builder.root_keyword),
        ("Portraits", 5, builder.root_keyword),
        ("Langzeitbelichtung", 22, builder.root_keyword),
        ("Leuchturm", 17, builder.root_keyword),
        ("Nebel", 0, builder.root_keyword),
    ):
        keyword = builder.add_keyword(name, parent=parent)
        for photo in photos[:count]:
            builder.tag(photo, keyword)


def _shoot_names(window, language: str) -> None:
    """Both lists to work through, over every folder of the library."""
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QApplication

    window._tick_all(Qt.Checked)  # noqa: SLF001
    for _ in range(2000):
        QApplication.processEvents()
        if window.plan is not None:
            break
        time.sleep(0.005)
    for name, height, action in (
        ("names", 330, window.do_names),
        ("folders", 290, window.do_rename),
        ("correct", 220, window.do_correct),
    ):
        target = IMAGES / "keywordcraft-{n}-{lang}.png".format(n=name, lang=language)

        def photograph(dialog, target=target, height=height) -> bool:
            dialog.resize(900, height)
            dialog.show()
            dialog._tick_proposals()  # noqa: SLF001
            for _ in range(20):
                QApplication.processEvents()
            dialog.grab().save(str(target))
            dialog.close()
            return False

        window.show_names = photograph
        action()
        print("  wrote {p}".format(p=target.relative_to(ROOT)))
    _shoot_history(window, language)


def _shoot_history(window, language: str) -> None:
    """The log, with invented runs: nothing is written for a picture."""
    import json

    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QApplication

    from lrcompanion.keywordcraft.apply import Run
    from lrcompanion.keywordcraft.gui.history import WHEN, HistoryDialog

    journal = Path(window.catalog).with_name("run.jsonl")
    steps = (
        ("2026-12/2026-12-05 Weinachtsmarkt/", "2026-12/2026-12-05 Weihnachtsmarkt/"),
        ("2026-09/2026-09-07 Hafen - Nacht/", "2026-09/2026-09-07 Hafen bei Nacht/"),
    )
    journal.write_text(
        "".join(
            json.dumps({"event": "folder-begin", "old": old, "new": new}) + "\n"
            for old, new in steps
        ),
        encoding="utf-8",
    )
    runs = [
        Run(str(journal), "2026-12-28T19:42", window.catalog, 0, 26, True, False, 2),
        Run(str(journal), "2026-12-28T19:30", window.catalog, 182, 42, True, False),
        Run(str(journal), "2026-12-27T11:05", window.catalog, 54, 18, True, True),
    ]
    dialog = HistoryDialog(runs, lambda _run: True, language, window)
    dialog.resize(820, 400)
    dialog.show()
    dialog.table.item(0, WHEN).setCheckState(Qt.Checked)
    for _ in range(20):
        QApplication.processEvents()
    target = IMAGES / "keywordcraft-history-{lang}.png".format(lang=language)
    dialog.grab().save(str(target))
    dialog.close()
    print("  wrote {p}".format(p=target.relative_to(ROOT)))


def shoot_metasearch(catalog: Path) -> None:
    """The LR-MetaSearch window, with a small index behind it."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication

    from lrcompanion.metasearch.gui.app import MetaSearchWindow
    from lrcompanion.metasearch.scan import scan
    from lrcompanion.metasearch.store import Index

    # In the standard place, which is this run's own: named explicitly, the
    # window would grey out the button that changes it.
    with Index.open() as index:
        scan([catalog], index)

    app = QApplication.instance() or QApplication([])
    for language in LANGUAGES:
        window = MetaSearchWindow(language=language)
        window.resize(1100, 860)
        window.show()
        for _ in range(60):
            app.processEvents()
        # The window opens on the Settings tab -- loadable before anything else
        # -- but the picture that has always illustrated the docs is the search.
        # Chosen by name: the tab order has changed twice, and a number here
        # silently photographs whatever moved into that position.
        window.tabs.setCurrentIndex(_tab(window, "tab_search"))
        window.keywords_edit.setText("Urlaub")
        window.do_search()
        for _ in range(400):
            app.processEvents()
            if window.hits:
                break
        for _ in range(20):
            app.processEvents()
        _anonymous(window)
        target = IMAGES / "metasearch-{lang}.png".format(lang=language)
        window.grab().save(str(target))
        print("  wrote {p}".format(p=target.relative_to(ROOT)))
        # And the Libraries tab, where the index is kept current (O-39): four
        # buttons that are the answer to "how do I update this thing?", and
        # invisible in a picture of the search.
        window.tabs.setCurrentIndex(_tab(window, "tab_libraries"))
        for _ in range(60):
            app.processEvents()
        _anonymous(window)
        libraries = IMAGES / "metasearch-{lang}-libraries.png".format(lang=language)
        window.grab().save(str(libraries))
        print("  wrote {p}".format(p=libraries.relative_to(ROOT)))
        window.close()
        app.processEvents()


def _anonymous(window) -> None:
    """Put example values where the computer's name and its disk's id stand.

    The pictures are published. Both were in them until r46.0.0.
    """
    for table, column, text in (
        (window.drive_table, 0, "Fotos"),
        (window.drive_table, 2, "00000000-0000-0000-0000-000000000000"),
        (window.library_table, 2, "Fotos"),
        (window.result_table, 7, "Fotos"),
    ):
        for row in range(table.rowCount()):
            table.item(row, column).setText(text)
        table.resizeColumnToContents(column)


def shoot_launcher() -> None:
    """The suite's launcher, which is the first thing anybody sees."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication

    from lrcompanion.suite.launcher import Launcher

    app = QApplication.instance() or QApplication([])
    for language in LANGUAGES:
        window = Launcher(language=language)
        window.resize(760, 540)
        window.show()
        for _ in range(40):
            app.processEvents()
        target = IMAGES / "launcher-{lang}.png".format(lang=language)
        window.grab().save(str(target))
        print("  wrote {p}".format(p=target.relative_to(ROOT)))
        window.close()
        app.processEvents()


def dress_the_windows() -> None:
    """Take the pictures in the scheme the suite actually starts in.

    Without this the screenshots show whatever the machine running the script
    is set to, which is how a documentation picture stops matching the
    program: from r44.0.0 the suite opens dark, and a page of light windows
    would be describing a version nobody has.
    """
    from PySide6.QtWidgets import QApplication

    from lrcompanion import colours
    from lrcompanion.gui import theme

    application = QApplication.instance() or QApplication([])
    theme.remember_style()
    theme.apply(application, colours.DEFAULT)


def main() -> int:
    IMAGES.mkdir(parents=True, exist_ok=True)
    dress_the_windows()
    with tempfile.TemporaryDirectory() as tmp:
        builder = build_demo_catalog(Path(tmp))
        catalog = builder.catalog_path
        print("Demonstration catalog: {c}".format(c=catalog))
        print("TUI:")
        shoot_tui(catalog)
        print("GUI:")
        shoot_gui(catalog)
        # Inside the temporary directory: the catalog it reads is in there.
        print("LR-MetaSearch:")
        shoot_metasearch(catalog)
        print("LR-CheckVersion:")
        shoot_checkversion(catalog)
        print("LR-KeywordCraft:")
        shoot_keywordcraft(Path(tmp))
    print("Launcher:")
    shoot_launcher()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
