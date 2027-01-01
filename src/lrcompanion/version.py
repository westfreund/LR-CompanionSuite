"""Single source of truth for revision information.

Versioning policy (see docs/en/11-versioning.md):
  MAJOR  -- every feature extension is a major change (project rule).
  MINOR  -- behaviour-preserving improvements, docs, refactors.
  PATCH  -- bug fixes only.

``BUILD_DATE`` is the release date of the current revision and is shown in
every UI surface (TUI header, CLI banner, log header, reports).
"""

from __future__ import annotations

__version__ = "53.0.0"
__build_date__ = "2027-01-01"
__codename__ = "Fahrtenbuch"

#: Human readable revision tag, e.g. ``r1.0.0 (2026-08-22)``.
REVISION = "r{v} ({d})".format(v=__version__, d=__build_date__)

#: The suite, and the tools inside it. One version covers all of them: they
#: ship together, and two numbers to keep in step would be one too many.
SUITE_NAME = "LR-CompanionSuite"
SUITE_SLUG = "lr-companion-suite"
SUITE_URL = "https://gitlab.com/andy-freund/LR-CompanionSuite"

#: Tool one: the folder reorganiser, which is where this began.
APP_NAME = "LR-FolderCraft"
APP_SLUG = "lr-foldercraft"
APP_URL = SUITE_URL

#: Tool two: the index across libraries.
METASEARCH_NAME = "LR-MetaSearch"
METASEARCH_SLUG = "lr-metasearch"

#: Tool three: mending catalog links that lead nowhere.
LINKREPAIR_NAME = "LR-LinkRepair"
LINKREPAIR_SLUG = "lr-linkrepair"

#: Tool four: what state every library is in, and which are behind.
CHECKVERSION_NAME = "LR-CheckVersion"
CHECKVERSION_SLUG = "lr-checkversion"

#: Tool five: keywords out of the folder name.
KEYWORDCRAFT_NAME = "LR-KeywordCraft"
KEYWORDCRAFT_SLUG = "lr-keywordcraft"

#: Lightroom Classic catalog schema versions this revision was verified against.
VERIFIED_CATALOG_VERSIONS = ("18.0.0",)

#: Catalog schema versions that are accepted without an explicit warning.
SUPPORTED_CATALOG_VERSION_RANGE = (11, 19)


def banner() -> str:
    """Return the one-line identification banner used across all front ends."""
    return "{name} {rev} - {codename}".format(name=APP_NAME, rev=REVISION, codename=__codename__)


def long_banner() -> str:
    """Return a multi-line banner including licence and project URL."""
    return "\n".join(
        [
            banner(),
            "Lightroom Classic folder re-organiser / Ordner-Reorganisation",
            "SPDX-License-Identifier: MIT OR GPL-3.0-or-later",
            APP_URL,
        ]
    )
