"""Background work for the LR-MetaSearch window.

Reading forty libraries takes half a minute, and a window that freezes for half
a minute looks broken. Each long job runs on a worker thread and reports back
through Qt signals; the folder tool's helpers move them there and, crucially,
wait for them when the window closes.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

import traceback
from pathlib import Path
from typing import NamedTuple, Optional, Tuple

from PySide6.QtCore import QObject, Signal

from ...logging_setup import get_logger
from ..duplicates import identical, near, summary
from ..merge import MaskLossRefused, MergeError, mask_store_size, merge, merged_file_name
from ..query import search
from ..scan import known_catalogs, refresh, scan
from ..store import Index
from ..subset import DEFAULT_SUFFIX, build, clear_the_way

log = get_logger("metasearch.gui.workers")


class ScanWorker(QObject):
    """Reads catalogs into the index."""

    progress = Signal(int, int, str)
    finished = Signal(object, object)  # outcomes, counts
    failed = Signal(str)

    def __init__(self, roots, index_path: str, exclude=()):
        super().__init__()
        self.roots = list(roots)
        self.index_path = index_path
        self.exclude = list(exclude)

    def run(self) -> None:
        try:
            with Index.open(self.index_path or None) as index:
                outcomes = scan(
                    self.roots, index, progress=self.progress.emit, exclude=self.exclude
                )
                counts = index.counts()
            self.finished.emit(outcomes, counts)
        except Exception as exc:  # noqa: BLE001 - reported in the window
            log.error("Scan failed: %s", traceback.format_exc())
            self.failed.emit(str(exc))


class RefreshWorker(QObject):
    """Reads every library the index already knows, again.

    Needs no folder to be chosen: the index records where each catalog was.
    A drive in a cupboard is reported, never dropped.
    """

    progress = Signal(int, int, str)
    finished = Signal(object, object, object)  # outcomes, counts, unreachable
    failed = Signal(str)

    def __init__(self, index_path: str, only_stale: bool = False, rebuild: bool = False):
        super().__init__()
        self.index_path = index_path
        self.only_stale = only_stale
        self.rebuild = rebuild

    def run(self) -> None:
        try:
            with Index.open(self.index_path or None) as index:
                if self.rebuild:
                    # The paths are read *before* the index is emptied, or
                    # there would be nothing left to say where to look.
                    here, gone = known_catalogs(index)
                    index.clear(keep_curation=True)
                    outcomes = scan([c.full_path for c in here], index, self.progress.emit)
                else:
                    outcomes, gone = refresh(index, self.only_stale, self.progress.emit)
                counts = index.counts()
            self.finished.emit(outcomes, counts, gone)
        except Exception as exc:  # noqa: BLE001 - reported in the window
            log.error("Refresh failed: %s", traceback.format_exc())
            self.failed.emit(str(exc))


class DiscardWorker(QObject):
    """Empties the index completely -- curation included."""

    finished = Signal(object, object, object)
    failed = Signal(str)

    def __init__(self, index_path: str):
        super().__init__()
        self.index_path = index_path

    def run(self) -> None:
        try:
            with Index.open(self.index_path or None) as index:
                index.clear(keep_curation=False)
                counts = index.counts()
            self.finished.emit([], counts, [])
        except Exception as exc:  # noqa: BLE001 - reported in the window
            log.error("Discarding the index failed: %s", traceback.format_exc())
            self.failed.emit(str(exc))


class LocationWorker(QObject):
    """Copies the index into another folder and keeps it there from now on."""

    finished = Signal(object)  # location.Contents
    failed = Signal(str)

    def __init__(self, source: str, folder: str, replace: bool = False):
        super().__init__()
        self.source = source
        self.folder = folder
        self.replace = replace

    def run(self) -> None:
        try:
            from ..location import copy_to

            self.finished.emit(copy_to(Path(self.source), Path(self.folder), self.replace))
        except Exception as exc:  # noqa: BLE001 - reported in the window
            log.error("Moving the index failed: %s", traceback.format_exc())
            self.failed.emit(str(exc))


class DriveWorker(QObject):
    """Asks the platform which drives are attached, and mends what moved.

    On a thread because each drive costs a call to ``diskutil`` or its like,
    and a window that stops for a second every time it opens looks broken.
    """

    finished = Signal(object, int)  # survey, catalogs mended
    failed = Signal(str)

    def __init__(self, index_path: str, mend_moved: bool = True):
        super().__init__()
        self.index_path = index_path
        self.mend_moved = mend_moved

    def run(self) -> None:
        from ..drives import mend, survey

        try:
            with Index.open(self.index_path or None, create=False) as index:
                found = survey(index)
                mended = mend(index, found.moved) if (self.mend_moved and found.moved) else 0
                if mended:
                    found = survey(index)
            self.finished.emit(found, mended)
        except Exception as exc:  # noqa: BLE001 - reported in the window
            log.info("Could not look at the drives: %s", exc)
            self.failed.emit(str(exc))


class SearchWorker(QObject):
    """Answers one search."""

    finished = Signal(object, int)  # hits, total
    failed = Signal(str)

    def __init__(self, criteria, index_path: str, limit: int):
        super().__init__()
        self.criteria = criteria
        self.index_path = index_path
        self.limit = limit

    def run(self) -> None:
        try:
            from ..query import count

            with Index.open(self.index_path or None, create=False) as index:
                total = count(index, self.criteria._replace(limit=0))
                hits = search(index, self.criteria._replace(limit=self.limit))
            self.finished.emit(hits, total)
        except Exception as exc:  # noqa: BLE001 - reported in the window
            log.error("Search failed: %s", traceback.format_exc())
            self.failed.emit(str(exc))


class DuplicateWorker(QObject):
    """Builds the duplicate report."""

    finished = Signal(object, object)  # groups, totals
    failed = Signal(str)

    def __init__(self, index_path: str, across_only: bool, use_near: bool, limit: int):
        super().__init__()
        self.index_path = index_path
        self.across_only = across_only
        self.use_near = use_near
        self.limit = limit

    def run(self) -> None:
        try:
            with Index.open(self.index_path or None, create=False) as index:
                totals = summary(index)
                if self.use_near:
                    groups = near(index, limit=self.limit)
                else:
                    groups = identical(
                        index, across_catalogs_only=self.across_only, limit=self.limit
                    )
            self.finished.emit(groups, totals)
        except Exception as exc:  # noqa: BLE001 - reported in the window
            log.error("Duplicate report failed: %s", traceback.format_exc())
            self.failed.emit(str(exc))


class Unmerged(NamedTuple):
    """Why the last step did not happen, so the window can say so.

    The reduced copies are written either way, which is what makes this a
    disappointment rather than a loss -- but a window that ends on "export
    finished" after silently skipping the step somebody ticked has told them
    the wrong thing.
    """

    #: ``"one"`` (only one library contributed), ``"masks"`` (several keep
    #: masking data and only one store can come along) or ``"failed"``.
    reason: str
    #: What went wrong, in the merge's own words. Empty for ``"one"``.
    message: str = ""
    #: For ``"masks"``: the copies that could still be merged on request, the
    #: one whose masks would survive, and where the result would go.
    sources: Tuple[Path, ...] = ()
    keeping: str = ""
    #: How large that store is. Carrying it across is a file copy, and five
    #: gigabytes over a cable is a wait somebody should be told about before
    #: they say yes, not after.
    keeping_bytes: int = 0
    target: Optional[Path] = None
    #: For ``"masks"``: the photographs that would lose their masking data,
    #: by name. What somebody actually wants to know before saying yes.
    losing: Tuple = ()


class ExportWorker(QObject):
    """Copies each library and reduces the copy to the selection."""

    progress = Signal(str)
    finished = Signal(object)  # (reduced results, merged or None, Unmerged or None)
    failed = Signal(str)

    def __init__(
        self,
        photo_ids,
        target: str,
        index_path: str,
        with_data: bool = True,
        suffix: str = DEFAULT_SUFFIX,
        merged_name: str = "",
        accept_mask_loss: bool = False,
        overwrite: bool = False,
        previews: bool = False,
    ):
        super().__init__()
        self.photo_ids = list(photo_ids)
        self.target = target
        self.index_path = index_path
        self.with_data = with_data
        self.suffix = suffix
        self.merged_name = merged_name
        self.accept_mask_loss = accept_mask_loss
        self.overwrite = overwrite
        self.previews = previews

    def run(self) -> None:
        try:
            with Index.open(self.index_path or None, create=False) as index:
                results = build(
                    index,
                    self.photo_ids,
                    self.target,
                    progress=self.progress.emit,
                    with_data=self.with_data,
                    suffix=self.suffix,
                    overwrite=self.overwrite,
                    previews=self.previews,
                )
            merged = None
            unmerged = None
            made = [result.target for result in results if result.written]
            if self.merged_name and len(made) < 2:
                unmerged = Unmerged("one")
            elif self.merged_name:
                # The last step, and the only optional one. A failure here is a
                # disappointment rather than a loss: the reduced copies are
                # written, and Lightroom can still import them one by one.
                target = Path(self.target) / merged_file_name(self.merged_name)
                if self.overwrite:
                    clear_the_way(target, previews=self.previews)
                try:
                    merged = merge(
                        made,
                        target,
                        progress=self.progress.emit,
                        with_data=self.with_data,
                        accept_mask_loss=self.accept_mask_loss,
                    )
                except MaskLossRefused as exc:
                    self.progress.emit(str(exc))
                    unmerged = Unmerged(
                        "masks",
                        str(exc),
                        tuple(made),
                        exc.keeping.name,
                        mask_store_size(exc.keeping),
                        target,
                        tuple(photo for photo in exc.left_behind if photo.ai),
                    )
                except MergeError as exc:
                    self.progress.emit(str(exc))
                    unmerged = Unmerged("failed", str(exc))
            self.finished.emit((results, merged, unmerged))
        except Exception as exc:  # noqa: BLE001 - reported in the window
            log.error("Export failed: %s", traceback.format_exc())
            self.failed.emit(str(exc))


class MergeWorker(QObject):
    """Puts reduced copies that are already written into one catalog.

    Its own worker because the export's last step can be taken a second time:
    refused over masking data, answered, and then done -- without copying and
    reducing forty libraries again.
    """

    progress = Signal(str)
    finished = Signal(object)  # Merged
    failed = Signal(str)

    def __init__(self, sources, target, with_data: bool = True, accept_mask_loss: bool = False):
        super().__init__()
        self.sources = [Path(source) for source in sources]
        self.target = Path(target)
        self.with_data = with_data
        self.accept_mask_loss = accept_mask_loss

    def run(self) -> None:
        try:
            merged = merge(
                self.sources,
                self.target,
                progress=self.progress.emit,
                with_data=self.with_data,
                accept_mask_loss=self.accept_mask_loss,
            )
        except MergeError as exc:
            self.failed.emit(str(exc))
            return
        except Exception as exc:  # noqa: BLE001 - reported in the window
            log.error("Merge failed: %s", traceback.format_exc())
            self.failed.emit(str(exc))
            return
        self.finished.emit(merged)
