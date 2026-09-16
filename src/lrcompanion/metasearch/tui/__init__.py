"""Textual based interactive front end for LR-MetaSearch.

Kept in its own subpackage with a lazy import so the CLI stays usable when
Textual is not installed -- the same contract LR-FolderCraft's own TUI keeps.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

__all__ = ["run_tui"]


def run_tui(index_path: str = "", language: str = "en") -> int:
    """Start the interactive interface. Imported lazily on purpose."""
    from .app import run_tui as _run

    return _run(index_path=index_path, language=language)
