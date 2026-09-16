"""The Textual application for LR-MetaSearch.

Four tabs, the same steps and the same order as the window (O-33): searching,
the libraries the index knows, curating a search into marks, saved sets and
groups, and exporting a selection into catalogs Lightroom can merge. Nothing
here writes to a catalog -- the one thing that writes anything at all is the
export, and it writes into copies it made itself.

Long operations (scanning, exporting) run on a worker thread so the interface
stays responsive; everything else against the index's own small file is fast
enough to run on the main thread, the same distinction the folder tool's TUI
draws between its own workers and ``_update_preview``.
"""

from __future__ import annotations

from typing import Optional

from textual import on, work
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, ScrollableContainer, Vertical
from textual.widgets import (
    Button,
    Checkbox,
    DataTable,
    Footer,
    Header,
    Input,
    Label,
    RichLog,
    Select,
    Static,
    TabbedContent,
    TabPane,
)

from ...logging_setup import setup_logging
from ...version import METASEARCH_NAME, REVISION, __build_date__
from .. import default_index_path
from ..curation import (
    CurationError,
    add_to_group,
    labels,
    list_filter_sets,
    list_groups,
    load_filter_set,
    mark,
    remove_from_group,
    save_filter_set,
    unmark,
)
from ..query import Filter, Hit, by_ids, search
from ..scan import scan
from ..store import Index, IndexError_
from ..subset import SubsetError, build

TEXT = {
    "tab_search": ("1 · Search", "1 · Suche"),
    "tab_libraries": ("2 · Libraries", "2 · Bibliotheken"),
    "tab_curating": ("3 · Curating", "3 · Kuratieren"),
    "tab_export": ("4 · Export", "4 · Export"),
    "keywords": ("Keywords (all)", "Stichwörter (alle)"),
    "any_keywords": ("Keywords (any)", "Stichwörter (eines)"),
    "text": ("File name / folder", "Dateiname / Ordner"),
    "camera": ("Camera", "Kamera"),
    "lens": ("Lens", "Objektiv"),
    "catalog": ("Library", "Bibliothek"),
    "extension": ("Extension", "Dateiendung"),
    "since": ("Since (YYYY-MM-DD)", "Ab (JJJJ-MM-TT)"),
    "until": ("Until (YYYY-MM-DD)", "Bis (JJJJ-MM-TT)"),
    "rating": ("Min. rating", "Mind. Bewertung"),
    "with_gps": ("Only with a position", "Nur mit Position"),
    "include_copies": ("Include virtual copies", "Virtuelle Kopien einschließen"),
    "has_ai_masks": ("Has an AI-based mask", "Hat KI-basierte Maske"),
    "has_masks": ("Has any mask", "Hat irgendeine Maske"),
    "marks": ("Marks (comma separated)", "Markierungen (kommagetrennt)"),
    "saved_set": ("Saved set (instead of the above)", "Gespeichertes Set (statt der Kriterien)"),
    "search": ("Search", "Suchen"),
    "no_criteria": ("Give at least one criterion.", "Bitte mindestens ein Kriterium angeben."),
    "no_hits": ("Nothing matches.", "Nichts gefunden."),
    "hits": ("{n} match(es)", "{n} Treffer"),
    "col_file": ("File", "Datei"),
    "col_catalog": ("Library", "Bibliothek"),
    "col_captured": ("Captured", "Aufnahme"),
    "col_camera": ("Camera", "Kamera"),
    "col_rating": ("★", "★"),
    "col_drive": ("Drive", "Laufwerk"),
    "col_folder": ("Folder", "Ordner"),
    "scan_where": ("Folders or drives to read in", "Ordner oder Laufwerke zum Einlesen"),
    "scan": ("Scan", "Einlesen"),
    "scan_done": ("Read {r} librar(ies).", "{r} Bibliothek(en) gelesen."),
    "col_label": ("Label", "Kürzel"),
    "col_kind": ("Kind", "Art"),
    "col_attached": ("Attached", "Angeschlossen"),
    "col_name": ("Name", "Name"),
    "col_photos": ("Photographs", "Fotos"),
    "col_volume": ("Drive", "Laufwerk"),
    "col_read": ("Last read", "Zuletzt gelesen"),
    "curate_hint": (
        "Marks, sets and groups act on the current search on the Search tab.",
        "Markierungen, Sets und Gruppen wirken auf die aktuelle Suche im Reiter „Suche“.",
    ),
    "label": ("Label", "Kürzel"),
    "mark_btn": ("Mark search", "Suche markieren"),
    "unmark_btn": ("Unmark search", "Markierung entfernen"),
    "refresh": ("Refresh", "Aktualisieren"),
    "col_count": ("Count", "Anzahl"),
    "set_name": ("Set name", "Name des Sets"),
    "overwrite": ("Overwrite", "Überschreiben"),
    "set_save_btn": ("Save search as set", "Suche als Set speichern"),
    "set_load_btn": ("Load set && search", "Set laden && suchen"),
    "col_created": ("Created", "Erstellt"),
    "col_updated": ("Updated", "Aktualisiert"),
    "group_name": ("Group name", "Gruppenname"),
    "group_add_btn": ("Add search to group", "Suche zur Gruppe hinzufügen"),
    "group_remove_btn": ("Remove search from group", "Suche aus Gruppe entfernen"),
    "group_show_btn": ("Show group", "Gruppe anzeigen"),
    "export_summary": (
        "{n} photograph(s) from the current search will be exported.",
        "{n} Foto(s) aus der aktuellen Suche werden exportiert.",
    ),
    "export_target": ("Target folder (must be empty)", "Zielordner (muss leer sein)"),
    "with_data": ("Take .lrcat-data along", ".lrcat-data mitnehmen"),
    "relink": ("Point at photographs that moved", "Auf verschobene Fotos zeigen"),
    "export_btn": ("Export", "Exportieren"),
    "no_search_yet": ("Search something first.", "Bitte zuerst suchen."),
    "quit": ("Quit", "Beenden"),
    "lang": ("EN/DE", "DE/EN"),
}


def tr(key: str, language: str) -> str:
    en, de = TEXT[key]
    return de if language == "de" else en


def _split(text: str) -> tuple:
    return tuple(part.strip() for part in text.split(",") if part.strip())


class MetaSearchTuiApp(App[int]):
    """Interactive front end for LR-MetaSearch."""

    CSS_PATH = "app.tcss"
    TITLE = METASEARCH_NAME
    SUB_TITLE = "{r} - build {d}".format(r=REVISION, d=__build_date__)
    ENABLE_COMMAND_PALETTE = False

    BINDINGS = [
        Binding("f1", "toggle_language", "EN/DE", priority=True),
        Binding("ctrl+q", "quit", "Quit", priority=True),
    ]

    def __init__(self, index_path: str = "", language: str = "en"):
        super().__init__()
        self.language = language if language in ("en", "de") else "en"
        self.index_path = index_path or str(default_index_path())
        self.index: Optional[Index] = None
        self.current_filter = Filter()
        self.current_hits: list[Hit] = []

    # -- layout -----------------------------------------------------------

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with TabbedContent(id="tabs"):
            with TabPane(tr("tab_search", self.language), id="pane-search"):
                yield from self._search_widgets()
            with TabPane(tr("tab_libraries", self.language), id="pane-libraries"):
                yield from self._libraries_widgets()
            with TabPane(tr("tab_curating", self.language), id="pane-curating"):
                yield from self._curating_widgets()
            with TabPane(tr("tab_export", self.language), id="pane-export"):
                yield from self._export_widgets()
        yield Footer()

    def _search_widgets(self) -> ComposeResult:
        with Horizontal(id="search-body"):
            with ScrollableContainer(id="search-criteria"):
                yield Label(tr("keywords", self.language), classes="hint")
                yield Input(id="kw-keywords")
                yield Label(tr("any_keywords", self.language), classes="hint")
                yield Input(id="kw-any")
                yield Label(tr("text", self.language), classes="hint")
                yield Input(id="kw-text")
                yield Label(tr("camera", self.language), classes="hint")
                yield Input(id="kw-camera")
                yield Label(tr("lens", self.language), classes="hint")
                yield Input(id="kw-lens")
                yield Label(tr("catalog", self.language), classes="hint")
                yield Input(id="kw-catalog")
                yield Label(tr("extension", self.language), classes="hint")
                yield Input(id="kw-ext")
                yield Label(tr("since", self.language), classes="hint")
                yield Input(id="kw-since")
                yield Label(tr("until", self.language), classes="hint")
                yield Input(id="kw-until")
                yield Label(tr("rating", self.language), classes="hint")
                yield Select(
                    [(str(n), str(n)) for n in range(6)],
                    value="0",
                    allow_blank=False,
                    id="kw-rating",
                )
                yield Checkbox(tr("with_gps", self.language), id="kw-gps")
                yield Checkbox(tr("include_copies", self.language), id="kw-copies")
                yield Checkbox(tr("has_ai_masks", self.language), id="kw-ai")
                yield Checkbox(tr("has_masks", self.language), id="kw-masks")
                yield Label(tr("marks", self.language), classes="hint")
                yield Input(id="kw-marks")
                yield Label(tr("saved_set", self.language), classes="hint")
                yield Input(id="kw-set")
                yield Button(tr("search", self.language), id="btn-search", variant="primary")
            with Vertical(id="search-results"):
                yield Static("", id="search-summary")
                yield DataTable(id="results", zebra_stripes=True, cursor_type="row")

    def _libraries_widgets(self) -> ComposeResult:
        with Horizontal(id="scan-row"):
            yield Input(placeholder=tr("scan_where", self.language), id="scan-path")
            yield Button(tr("scan", self.language), id="btn-scan", variant="primary")
        yield Static("", id="scan-summary")
        yield Label(tr("col_drive", self.language), classes="section")
        yield DataTable(id="drives", zebra_stripes=True)
        yield Label(tr("catalog", self.language), classes="section")
        yield DataTable(id="catalogs", zebra_stripes=True)

    def _curating_widgets(self) -> ComposeResult:
        yield Static(tr("curate_hint", self.language), classes="hint")
        with Horizontal(id="mark-row"):
            yield Input(placeholder=tr("label", self.language), id="mark-label")
            yield Button(tr("mark_btn", self.language), id="btn-mark")
            yield Button(tr("unmark_btn", self.language), id="btn-unmark")
            yield Button(tr("refresh", self.language), id="btn-refresh-labels")
        yield DataTable(id="labels", zebra_stripes=True)
        with Horizontal(id="set-row"):
            yield Input(placeholder=tr("set_name", self.language), id="set-name")
            yield Checkbox(tr("overwrite", self.language), id="set-overwrite")
            yield Button(tr("set_save_btn", self.language), id="btn-set-save")
            yield Button(tr("set_load_btn", self.language), id="btn-set-load")
        yield DataTable(id="filtersets", zebra_stripes=True)
        with Horizontal(id="group-row"):
            yield Input(placeholder=tr("group_name", self.language), id="group-name")
            yield Button(tr("group_add_btn", self.language), id="btn-group-add")
            yield Button(tr("group_remove_btn", self.language), id="btn-group-remove")
            yield Button(tr("group_show_btn", self.language), id="btn-group-show")
        yield DataTable(id="groups", zebra_stripes=True)

    def _export_widgets(self) -> ComposeResult:
        yield Static("", id="export-summary")
        yield Label(tr("export_target", self.language), classes="hint")
        yield Input(id="export-target")
        yield Checkbox(tr("with_data", self.language), value=True, id="export-data")
        yield Checkbox(tr("relink", self.language), value=True, id="export-relink")
        yield Button(tr("export_btn", self.language), id="btn-export", variant="warning")
        yield RichLog(id="export-log", markup=True, wrap=True)

    # -- lifecycle ----------------------------------------------------------

    def on_mount(self) -> None:
        self.query_one("#results", DataTable).add_columns(
            tr("col_file", self.language),
            tr("col_catalog", self.language),
            tr("col_captured", self.language),
            tr("col_camera", self.language),
            tr("col_rating", self.language),
            tr("col_drive", self.language),
            tr("col_folder", self.language),
        )
        self.query_one("#drives", DataTable).add_columns(
            tr("col_attached", self.language),
            tr("col_label", self.language),
            tr("col_kind", self.language),
        )
        self.query_one("#catalogs", DataTable).add_columns(
            tr("col_name", self.language),
            tr("col_photos", self.language),
            tr("col_volume", self.language),
            tr("col_read", self.language),
        )
        self.query_one("#labels", DataTable).add_columns(
            tr("col_label", self.language), tr("col_count", self.language)
        )
        self.query_one("#filtersets", DataTable).add_columns(
            tr("col_name", self.language),
            tr("col_created", self.language),
            tr("col_updated", self.language),
        )
        self.query_one("#groups", DataTable).add_columns(
            tr("col_name", self.language),
            tr("col_photos", self.language),
            tr("col_created", self.language),
        )
        try:
            self.index = Index.open(self.index_path, create=True)
        except IndexError_ as exc:
            self.notify(str(exc), severity="error", timeout=10)
            return
        self._refresh_libraries()
        self._refresh_curating()

    def on_unmount(self) -> None:
        if self.index is not None:
            self.index.close()

    # -- actions ------------------------------------------------------------

    def action_toggle_language(self) -> None:
        self.language = "de" if self.language == "en" else "en"
        self.notify("Language: {l}".format(l=self.language.upper()))

    # -- search ---------------------------------------------------------------

    def _collect_filter(self) -> Filter:
        rating = int(str(self.query_one("#kw-rating", Select).value or "0"))
        return Filter(
            keywords=_split(self.query_one("#kw-keywords", Input).value),
            any_keywords=_split(self.query_one("#kw-any", Input).value),
            text=self.query_one("#kw-text", Input).value.strip(),
            camera=self.query_one("#kw-camera", Input).value.strip(),
            lens=self.query_one("#kw-lens", Input).value.strip(),
            catalog=self.query_one("#kw-catalog", Input).value.strip(),
            extension=self.query_one("#kw-ext", Input).value.strip(),
            since=self.query_one("#kw-since", Input).value.strip(),
            until=self.query_one("#kw-until", Input).value.strip(),
            min_rating=rating,
            with_gps=self.query_one("#kw-gps", Checkbox).value,
            include_copies=self.query_one("#kw-copies", Checkbox).value,
            has_ai_masks=self.query_one("#kw-ai", Checkbox).value,
            has_masks=self.query_one("#kw-masks", Checkbox).value,
            marks=_split(self.query_one("#kw-marks", Input).value),
        )

    def _apply_filter_to_widgets(self, criteria: Filter) -> None:
        self.query_one("#kw-keywords", Input).value = ", ".join(criteria.keywords)
        self.query_one("#kw-any", Input).value = ", ".join(criteria.any_keywords)
        self.query_one("#kw-text", Input).value = criteria.text
        self.query_one("#kw-camera", Input).value = criteria.camera
        self.query_one("#kw-lens", Input).value = criteria.lens
        self.query_one("#kw-catalog", Input).value = criteria.catalog
        self.query_one("#kw-ext", Input).value = criteria.extension
        self.query_one("#kw-since", Input).value = criteria.since
        self.query_one("#kw-until", Input).value = criteria.until
        self.query_one("#kw-rating", Select).value = str(criteria.min_rating)
        self.query_one("#kw-gps", Checkbox).value = criteria.with_gps
        self.query_one("#kw-copies", Checkbox).value = criteria.include_copies
        self.query_one("#kw-ai", Checkbox).value = criteria.has_ai_masks
        self.query_one("#kw-masks", Checkbox).value = criteria.has_masks
        self.query_one("#kw-marks", Input).value = ", ".join(criteria.marks)

    @on(Button.Pressed, "#btn-search")
    def _search_pressed(self) -> None:
        criteria = self._collect_filter()
        if criteria.is_empty:
            self.notify(tr("no_criteria", self.language), severity="warning")
            return
        self._search_worker(criteria)

    @work(thread=True, exclusive=True, group="index")
    def _search_worker(self, criteria: Filter) -> None:
        with Index.open(self.index_path, create=False) as index:
            hits = search(index, criteria)
        self.call_from_thread(self._show_hits, criteria, hits)

    def _show_hits(self, criteria: Filter, hits: list[Hit]) -> None:
        self.current_filter = criteria
        self.current_hits = hits
        table = self.query_one("#results", DataTable)
        table.clear()
        for hit in hits:
            mark_ = "" if hit.reachable else "!"
            table.add_row(
                mark_ + hit.file_name,
                hit.catalog,
                hit.capture_time[:10],
                hit.camera,
                str(hit.rating),
                hit.volume,
                hit.folder,
            )
        summary = (
            tr("hits", self.language).format(n=len(hits)) if hits else tr("no_hits", self.language)
        )
        self.query_one("#search-summary", Static).update(summary)
        self.query_one("#export-summary", Static).update(
            tr("export_summary", self.language).format(n=len(hits))
        )

    # -- libraries ------------------------------------------------------------

    def _refresh_libraries(self) -> None:
        assert self.index is not None
        drives = self.query_one("#drives", DataTable)
        drives.clear()
        for row in self.index.db.execute("select label, kind, mount from volumes order by label"):
            import os as _os

            attached = bool(row[2]) and _os.path.ismount(row[2])
            drives.add_row("*" if attached else "", row[0] or "", row[1])
        catalogs = self.query_one("#catalogs", DataTable)
        catalogs.clear()
        for catalog in self.index.catalogs():
            catalogs.add_row(
                catalog.name,
                "{n:,}".format(n=catalog.images),
                catalog.volume_label,
                catalog.last_read[:16].replace("T", " "),
            )

    @on(Button.Pressed, "#btn-scan")
    def _scan_pressed(self) -> None:
        text = self.query_one("#scan-path", Input).value.strip()
        roots = [p.strip() for p in text.split(",") if p.strip()]
        self._scan_worker(roots)

    @work(thread=True, exclusive=True, group="index")
    def _scan_worker(self, roots: list[str]) -> None:
        from ..cli import _default_roots

        with Index.open(self.index_path, create=True) as index:
            outcomes = scan(roots or _default_roots(), index)
        self.call_from_thread(self._scan_done, outcomes)

    def _scan_done(self, outcomes) -> None:
        read = sum(1 for o in outcomes if o.state == "read")
        self.query_one("#scan-summary", Static).update(
            tr("scan_done", self.language).format(r=read)
        )
        self._refresh_libraries()

    # -- curating ---------------------------------------------------------------

    def _refresh_curating(self) -> None:
        assert self.index is not None
        table = self.query_one("#labels", DataTable)
        table.clear()
        for label, count in labels(self.index):
            table.add_row(label, str(count))
        sets = self.query_one("#filtersets", DataTable)
        sets.clear()
        for saved in list_filter_sets(self.index):
            sets.add_row(saved.name, saved.created[:16], saved.updated[:16])
        groups = self.query_one("#groups", DataTable)
        groups.clear()
        for group in list_groups(self.index):
            groups.add_row(group.name, str(group.photos), group.created[:16])

    @on(Button.Pressed, "#btn-refresh-labels")
    def _refresh_labels_pressed(self) -> None:
        self._refresh_curating()

    @on(Button.Pressed, "#btn-mark")
    def _mark_pressed(self) -> None:
        self._mark_or_unmark(True)

    @on(Button.Pressed, "#btn-unmark")
    def _unmark_pressed(self) -> None:
        self._mark_or_unmark(False)

    def _mark_or_unmark(self, attach: bool) -> None:
        assert self.index is not None
        if not self.current_hits:
            self.notify(tr("no_search_yet", self.language), severity="warning")
            return
        label = self.query_one("#mark-label", Input).value.strip()
        if not label:
            return
        ids = [h.photo_id for h in self.current_hits]
        try:
            if attach:
                mark(self.index, ids, label)
            else:
                unmark(self.index, ids, label)
        except CurationError as exc:
            self.notify(str(exc), severity="error", timeout=10)
            return
        self.index.db.commit()
        self._refresh_curating()

    @on(Button.Pressed, "#btn-set-save")
    def _set_save_pressed(self) -> None:
        assert self.index is not None
        name = self.query_one("#set-name", Input).value.strip()
        if not name:
            return
        overwrite = self.query_one("#set-overwrite", Checkbox).value
        try:
            save_filter_set(self.index, name, self.current_filter, overwrite=overwrite)
        except CurationError as exc:
            self.notify(str(exc), severity="error", timeout=10)
            return
        self.index.db.commit()
        self._refresh_curating()

    @on(Button.Pressed, "#btn-set-load")
    def _set_load_pressed(self) -> None:
        assert self.index is not None
        name = self.query_one("#set-name", Input).value.strip()
        if not name:
            return
        try:
            saved = load_filter_set(self.index, name)
        except CurationError as exc:
            self.notify(str(exc), severity="error", timeout=10)
            return
        self._apply_filter_to_widgets(saved.filter)
        self.query_one("#tabs", TabbedContent).active = "pane-search"
        self._search_worker(saved.filter)

    @on(Button.Pressed, "#btn-group-add")
    def _group_add_pressed(self) -> None:
        assert self.index is not None
        name = self.query_one("#group-name", Input).value.strip()
        if not name or not self.current_hits:
            if not self.current_hits:
                self.notify(tr("no_search_yet", self.language), severity="warning")
            return
        add_to_group(self.index, name, [h.photo_id for h in self.current_hits])
        self.index.db.commit()
        self._refresh_curating()

    @on(Button.Pressed, "#btn-group-remove")
    def _group_remove_pressed(self) -> None:
        assert self.index is not None
        name = self.query_one("#group-name", Input).value.strip()
        if not name or not self.current_hits:
            return
        try:
            remove_from_group(self.index, name, [h.photo_id for h in self.current_hits])
        except CurationError as exc:
            self.notify(str(exc), severity="error", timeout=10)
            return
        self.index.db.commit()
        self._refresh_curating()

    @on(Button.Pressed, "#btn-group-show")
    def _group_show_pressed(self) -> None:
        assert self.index is not None
        from ..curation import group_members

        name = self.query_one("#group-name", Input).value.strip()
        if not name:
            return
        try:
            ids = group_members(self.index, name)
        except CurationError as exc:
            self.notify(str(exc), severity="error", timeout=10)
            return
        hits = by_ids(self.index, ids)
        self._show_hits(Filter(), hits)
        self.query_one("#tabs", TabbedContent).active = "pane-search"

    # -- export ---------------------------------------------------------------

    @on(Button.Pressed, "#btn-export")
    def _export_pressed(self) -> None:
        if not self.current_hits:
            self.notify(tr("no_search_yet", self.language), severity="warning")
            return
        target = self.query_one("#export-target", Input).value.strip()
        if not target:
            return
        with_data = self.query_one("#export-data", Checkbox).value
        relink = self.query_one("#export-relink", Checkbox).value
        self._export_worker(target, with_data, relink)

    @work(thread=True, exclusive=True, group="index")
    def _export_worker(self, target: str, with_data: bool, relink: bool) -> None:
        log_widget = self.query_one("#export-log", RichLog)
        ids = [h.photo_id for h in self.current_hits]
        try:
            with Index.open(self.index_path, create=False) as index:
                results = build(
                    index,
                    ids,
                    target,
                    progress=lambda m: self.call_from_thread(log_widget.write, m),
                    with_data=with_data,
                    repoint=relink,
                )
        except SubsetError as exc:
            self.call_from_thread(log_widget.write, "[red]{e}[/red]".format(e=exc))
            return
        for result in results:
            self.call_from_thread(
                log_widget.write,
                "{n}: {k} kept, {r} removed".format(
                    n=result.target.name if str(result.target) else result.source.name,
                    k=result.kept,
                    r=result.removed,
                ),
            )


def run_tui(index_path: str = "", language: str = "en") -> int:
    """Entry point used by ``lrms tui`` / ``lrfc index tui``."""
    setup_logging(quiet=True, tag="metasearch-tui")
    app = MetaSearchTuiApp(index_path=index_path, language=language)
    app.run()
    return 0
