"""LR-CheckVersion: what state every library is in, and which are behind (O-41).

Lightroom upgrades a catalog the first time it opens it, and writes a new file
beside the old one. A library not opened since therefore stays at whatever
version it was last written by -- and a collection that has grown over years
ends up spread across several. Andreas's nine libraries stood at three.

That matters beyond tidiness. Two catalogs at different versions cannot be
merged (see ``metasearch.merge``): columns are matched by name, so whatever a
newer schema holds and an older one does not would be dropped in silence, and
only for the photographs from the wrong side. Refusing is right, and leaves
somebody needing to know *which* library to open, and in what order.

So this tool reads, reports, and asks. It never writes to a catalog. The one
thing it does is **open a library in Lightroom** so the operator can confirm
the upgrade themselves -- the dialog is theirs to accept, and no part of this
clicks it for them. Driving that dialog from code would mean finding buttons
by position, which breaks on the next Lightroom release and breaks silently,
against somebody's real library.

Two ways in, deliberately different:

* from **LR-MetaSearch**, where the index already knows every library and what
  drive it is on -- no scanning, instant;
* as **``lrcheck``**, pointed at a drive or folder, reading the catalogs it
  finds there -- slower, and it finds libraries the index has never seen.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations


class CheckVersionError(RuntimeError):
    """Raised for any problem specific to inspecting or upgrading a library."""
