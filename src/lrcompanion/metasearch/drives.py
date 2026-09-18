"""Which drives are attached now, and what that means for the index.

The index spans drives on purpose: the question it exists to answer -- *where
is this photograph?* -- is asked while the drive is in a cupboard. So a
library whose drive is absent is kept and marked, never dropped, and there is
one index rather than one per drive.

What was missing is the other half of that: noticing when a drive turns up. A
drive that has never been read in is invisible until somebody thinks to scan
it, and a drive that comes back at a different mount point used to look as
though every library on it had vanished -- macOS mounts a second disk of the
same name at ``/Volumes/Extreme Pro 1``, and the index only ever looked at the
absolute path it had written down.

It had everything needed to do better. A catalog is stored with its volume's
identity and its path *below the mount point*, precisely "so it survives
remounting"; nothing used it that way. This module does.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

import os
import platform
import string
from pathlib import Path
from typing import List, NamedTuple, Sequence, Tuple

from ..logging_setup import get_logger
from .store import Index, VolumeRow
from .volumes import Volume, describe

log = get_logger("metasearch.drives")

#: Where each platform puts removable media. The boot volume is included
#: deliberately: a library on the internal disk is still a library.
MOUNT_ROOTS = {
    "Darwin": ("/Volumes",),
    "Linux": ("/media", "/mnt", "/run/media"),
}


class Moved(NamedTuple):
    """A drive the index knows, now somewhere else or under another name."""

    known: VolumeRow
    now: Volume

    @property
    def remounted(self) -> bool:
        return (self.known.mount or "") != self.now.mount

    @property
    def renamed(self) -> bool:
        return (self.known.label or "") != self.now.label


class Survey(NamedTuple):
    """What the drives currently attached mean for the index."""

    #: Attached and already read in, in the place the index expects.
    known: Tuple[Volume, ...] = ()
    #: Attached and never read in. Nothing of these is in the index.
    unknown: Tuple[Volume, ...] = ()
    #: Attached, known, but moved or renamed since -- paths to mend.
    moved: Tuple[Moved, ...] = ()
    #: Known and not attached. Not a fault: that is what the index is for.
    absent: Tuple[VolumeRow, ...] = ()

    @property
    def worth_saying(self) -> bool:
        return bool(self.unknown or self.moved)


def is_boot(volume: Volume) -> bool:
    """Is this the disk the computer starts from?

    Left out of "a drive turned up", which means removable media: the boot
    volume has always been there, and offering on every start to read in
    somebody's whole home disk is noise rather than help. Scan it by name and
    it becomes an ordinary known drive like any other.
    """
    root = "C:\\" if platform.system() == "Windows" else "/"
    return str(volume.mount) == root


def _candidates() -> List[Path]:
    """Every mount point worth asking about on this platform."""
    system = platform.system()
    if system == "Windows":  # pragma: no cover - platform
        return [
            Path("{d}:\\".format(d=letter))
            for letter in string.ascii_uppercase
            if os.path.exists("{d}:\\".format(d=letter))
        ]
    found = [Path("/")]
    for root in MOUNT_ROOTS.get(system, ()):
        base = Path(root)
        if not base.is_dir():
            continue
        for entry in sorted(base.iterdir()):
            try:
                if entry.is_dir() and os.path.ismount(str(entry)):
                    found.append(entry)
            except OSError:  # pragma: no cover - a mount that went away
                continue
    return found


def attached() -> List[Volume]:
    """Describe every drive mounted right now.

    Each one costs a call to the platform (``diskutil`` and friends), so this
    is worth doing on a worker thread and not in a loop.
    """
    seen = {}
    for mount in _candidates():
        try:
            volume = describe(mount)
        except OSError as exc:  # pragma: no cover - a mount that went away
            log.debug("Could not describe %s: %s", mount, exc)
            continue
        seen.setdefault(volume.identity, volume)
    return list(seen.values())


def survey(index: Index, now: Sequence[Volume] = ()) -> Survey:
    """Compare the drives attached with the drives the index knows."""
    present = list(now) if now else attached()
    by_identity = {volume.identity: volume for volume in present}
    known: List[Volume] = []
    moved: List[Moved] = []
    absent: List[VolumeRow] = []
    recorded = set()

    for row in index.volumes():
        recorded.add(row.identity)
        here = by_identity.get(row.identity)
        if here is None:
            absent.append(row)
            continue
        change = Moved(row, here)
        if change.remounted or change.renamed:
            moved.append(change)
        else:
            known.append(here)

    unknown = [
        volume
        for identity, volume in by_identity.items()
        if identity not in recorded and not is_boot(volume)
    ]
    return Survey(tuple(known), tuple(unknown), tuple(moved), tuple(absent))


def mend(index: Index, moved: Sequence[Moved]) -> int:
    """Point the index at where these drives actually are now.

    Only the *catalog's* own path is corrected -- rebuilt from the drive's
    current mount point and the path below it that was stored for exactly this
    purpose -- and only where the file is really there. Where the photographs
    are is a different question with a different answer: the catalog's own
    claim, mended on evidence by :mod:`.relink`, never by arithmetic here.
    """
    corrected = 0
    for change in moved:
        index.remember_volume(change.now)
        rows = index.db.execute(
            "select id, relative_path, full_path from catalogs where volume = ?",
            (change.known.identity,),
        ).fetchall()
        for row in rows:
            wanted = Path(change.now.mount) / str(row[1])
            if str(wanted) == str(row[2]):
                continue
            if not wanted.is_file():
                log.info("Not mending %s: nothing at %s", row[2], wanted)
                continue
            index.db.execute(
                "update catalogs set full_path = ? where id = ?", (str(wanted), row[0])
            )
            log.info("Mended %s -> %s", row[2], wanted)
            corrected += 1
    index.db.commit()
    return corrected
