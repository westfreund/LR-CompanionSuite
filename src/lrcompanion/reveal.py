"""Handing a path to the operating system: open it, or show where it is.

Two things, and nothing clever. Opening a catalog means asking the system to
open it, which starts Lightroom and lets *the person* answer whatever it asks
(see ``checkversion.inspect.open_in_lightroom``, which is this with a check in
front of it). Showing a path means a Finder or Explorer window with the file
selected -- the answer to "yes, but where *is* that?", which until r43.0.0
meant copying a path out of a table by hand.

No Qt in here: what the platform does with a path is not a question about
windows, and the command line may want it too.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from .logging_setup import get_logger

log = get_logger("reveal")


class RevealError(RuntimeError):
    """The system could not be asked to open or show this path."""


def open_with_system(path: str | Path) -> None:
    """Open *path* with whatever the system uses for it."""
    _run(_open_command(Path(path).expanduser()), path)


def show_in_file_manager(path: str | Path) -> None:
    """Open a file manager window showing *path*.

    A file is *selected* in its folder rather than opened -- opening a
    photograph launches whatever edits photographs, which is not what "show me
    where this is" means. A folder is opened.
    """
    _run(_show_command(Path(path).expanduser()), path)


def file_manager(language: str = "en") -> str:
    """What the file manager is called here, for a menu that offers it."""
    if sys.platform == "darwin":
        return "Finder"
    if os.name == "nt":  # pragma: no cover - platform
        return "Explorer"
    return "Dateimanager" if language == "de" else "file manager"


def _open_command(path: Path) -> list:
    if sys.platform == "darwin":
        return ["open", str(path)]
    if os.name == "nt":  # pragma: no cover - platform
        return ["cmd", "/c", "start", "", str(path)]
    return ["xdg-open", str(path)]  # pragma: no cover - platform


def _show_command(path: Path) -> list:
    if sys.platform == "darwin":
        # -R reveals: the folder opens with the file selected.
        return ["open", "-R", str(path)] if not path.is_dir() else ["open", str(path)]
    if os.name == "nt":  # pragma: no cover - platform
        if path.is_dir():
            return ["explorer", str(path)]
        # One argument, comma and all: explorer's own spelling.
        return ["explorer", "/select,{p}".format(p=path)]
    # No agreed way to select a file, so the folder is opened.
    return ["xdg-open", str(path if path.is_dir() else path.parent)]  # pragma: no cover


def _run(command: list, path) -> None:
    log.info("Asking the system: %s", " ".join(command))
    try:
        subprocess.run(command, check=True)
    except (OSError, subprocess.CalledProcessError) as error:
        raise RevealError("could not open {p}: {e}".format(p=path, e=error)) from error
