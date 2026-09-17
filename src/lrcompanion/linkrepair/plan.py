"""Building a plan: which catalogs on a drive point nowhere, and where to.

Nothing here writes anything. A :class:`LinkRepairPlan` is a report -- exactly
what LR-FolderCraft's own ``Plan`` is -- so a front end can show it before
:mod:`.apply` is ever called.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Iterable, List, NamedTuple, Optional

from ..catalog.db import CatalogError, CatalogLockedError, open_catalog
from ..logging_setup import get_logger
from ..metasearch.relink import find_root, samples_for_root
from ..metasearch.store import Index
from . import LinkRepairError

log = get_logger("linkrepair.plan")


class Candidate(NamedTuple):
    """One root folder whose stated path could not be found."""

    catalog_id: int
    catalog_name: str
    catalog_path: str
    volume: str
    root_id: int
    was: str
    proposed: Optional[str]
    checked: int

    @property
    def proven(self) -> bool:
        return self.proposed is not None


class LinkRepairPlan(NamedTuple):
    """What a run over one drive found -- nothing has happened yet."""

    drive: str
    candidates: List[Candidate]
    warnings: List[str]

    @property
    def actionable(self) -> List[Candidate]:
        return [c for c in self.candidates if c.proven]


def _matches_scope(directory: str, include: Iterable[str], exclude: Iterable[str]) -> bool:
    """Whether *directory* (a catalog's own folder) is in scope.

    Nothing selected by default is the caller's job (an empty *include* means
    "the whole drive", not "nothing"); this only applies the choices actually
    made.
    """
    normalised = os.path.normpath(directory)
    if include and not any(
        normalised == os.path.normpath(i) or normalised.startswith(os.path.normpath(i) + os.sep)
        for i in include
    ):
        return False
    if exclude and any(
        normalised == os.path.normpath(e) or normalised.startswith(os.path.normpath(e) + os.sep)
        for e in exclude
    ):
        return False
    return True


def build_plan(
    index: Index,
    drive: str,
    include: Iterable[str] = (),
    exclude: Iterable[str] = (),
    only: Iterable[str] = (),
) -> LinkRepairPlan:
    """What would be repointed on *drive* -- a volume identity from the index.

    *include*/*exclude* are directories (a catalog's own folder must sit under
    an included one and not under an excluded one); *only* names individual
    catalogs, by name or index row id. Nothing is proposed for a drive marked
    as a backup target -- that is not this function guessing, it is the
    operator's own mark from a previous ``mark-backup`` being honoured.
    """
    volumes = {v.identity: v for v in index.volumes()}
    volume = volumes.get(drive)
    if volume is None:
        raise LinkRepairError("no known drive with identity {i}".format(i=drive))
    if volume.is_backup:
        return LinkRepairPlan(
            drive=drive,
            candidates=[],
            warnings=[
                "{l} is marked as a backup target -- nothing is proposed. "
                "A catalog here that points at its source drive is correct "
                "as it is.".format(l=volume.label or drive)
            ],
        )

    only_set = {str(o) for o in only}
    include = list(include)
    exclude = list(exclude)
    candidates: List[Candidate] = []
    warnings: List[str] = []

    for row in index.catalogs():
        if row.volume != drive:
            continue
        if only_set and row.name not in only_set and str(row.id) not in only_set:
            continue
        catalog_path = Path(row.full_path)
        if not _matches_scope(str(catalog_path.parent), include, exclude):
            continue
        try:
            with open_catalog(catalog_path, writable=False) as conn:
                roots = conn.query("select id_local, absolutePath from AgLibraryRootFolder")
                for root in roots:
                    stated = root["absolutePath"]
                    if stated and os.path.isdir(stated):
                        continue
                    samples = samples_for_root(conn.connection, int(root["id_local"]))
                    found = find_root(stated or "", catalog_path, samples) if stated else None
                    proposed: Optional[str] = None
                    if found is not None:
                        proposed = str(found)
                        if not proposed.endswith(os.sep):
                            proposed += os.sep
                    candidates.append(
                        Candidate(
                            catalog_id=row.id,
                            catalog_name=row.name,
                            catalog_path=str(catalog_path),
                            volume=drive,
                            root_id=int(root["id_local"]),
                            was=stated or "",
                            proposed=proposed,
                            checked=len(samples),
                        )
                    )
        except CatalogLockedError as exc:
            warnings.append(str(exc))
        except CatalogError as exc:
            warnings.append("{n}: {e}".format(n=row.name, e=exc))

    return LinkRepairPlan(drive=drive, candidates=candidates, warnings=warnings)
