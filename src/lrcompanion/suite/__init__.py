"""The roof over the tools: a launcher that offers each of them.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

from typing import NamedTuple


class Tool(NamedTuple):
    """One tool the suite offers, as the launcher needs to know it."""

    key: str
    name: str
    family: str  # which cut of the mark to draw
    command: str  # what to type instead, for people who prefer typing
    #: The window this tool opens, as "module:class". Named here rather than
    #: matched in the launcher: a chain of ``elif key ==`` there fell out of
    #: step with this list the moment a fourth tool was added, and its tile
    #: did nothing at all when clicked -- silently, because the chain ended in
    #: a bare ``return``.
    window: str = ""
    available: bool = True


#: The tools, in the order a newcomer meets them. A tool is added here and the
#: launcher grows a tile that opens it; there is deliberately nothing else to
#: change, and a test holds that promise.
TOOLS = [
    Tool(
        "foldercraft",
        "LR-FolderCraft",
        "foldercraft",
        "lrfc gui",
        "lrcompanion.gui.app:MainWindow",
    ),
    Tool(
        "metasearch",
        "LR-MetaSearch",
        "metasearch",
        "lrms gui",
        "lrcompanion.metasearch.gui.app:MetaSearchWindow",
    ),
    Tool(
        "linkrepair",
        "LR-LinkRepair",
        "linkrepair",
        "lrlink gui",
        "lrcompanion.linkrepair.gui.app:LinkRepairWindow",
    ),
    Tool(
        "checkversion",
        "LR-CheckVersion",
        "checkversion",
        "lrcheck gui",
        "lrcompanion.checkversion.gui.app:CheckVersionWindow",
    ),
    Tool(
        "keywordcraft",
        "LR-KeywordCraft",
        "keywordcraft",
        "lrkey gui",
        "lrcompanion.keywordcraft.gui.app:KeywordCraftWindow",
    ),
]
