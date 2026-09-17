"""What the whole suite remembers about how it should behave.

Distinct from a *profile*, which is a way of working saved under a name and
loaded deliberately, and from the folder window's ``gui-state.json``, which is
one window's own furniture. This is the handful of settings that belong to the
person rather than to a tool: today, which language everything speaks.

Kept in its own small file so that every front end -- three windows, three
command lines, two terminal interfaces and the launcher -- reads the same
answer. Before this, each of them started in English every time and offered a
switch that lasted until it was closed, which is not a setting but a chore.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

import json
import locale
import os
import plistlib
import sys
from pathlib import Path
from typing import Optional

from .config import config_dir
from .logging_setup import get_logger

log = get_logger("preferences")

PREFERENCES_FILE = "preferences.json"

#: The languages the suite is written in. A third one means more than a code
#: here -- see O-20.
LANGUAGES = ("en", "de")


def preferences_path() -> Path:
    return config_dir() / PREFERENCES_FILE


def _read() -> dict:
    """What was last saved, or nothing at all.

    A missing or unreadable file is not an error: a preference nobody has set
    yet is exactly the case this has to handle gracefully.
    """
    try:
        data = json.loads(preferences_path().read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as error:
        log.warning("Ignoring unreadable %s: %s", preferences_path(), error)
        return {}
    return data if isinstance(data, dict) else {}


def _write(data: dict) -> None:
    path = preferences_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2, sort_keys=True), encoding="utf-8")
    except OSError as error:  # pragma: no cover - depends on the filesystem
        # Never fatal: a preference that cannot be stored is a small
        # inconvenience, and refusing to start over it would be a large one.
        log.warning("Could not save %s: %s", path, error)


def _code(value: str) -> str:
    """``de_DE.UTF-8``, ``de-DE`` and ``de`` all mean the same thing here."""
    return str(value or "").split(".")[0].replace("-", "_").split("_")[0].lower()


def _macos_language() -> str:
    """What macOS itself is set to, read from the global preferences.

    Needed because the usual answers are wrong on a Mac: a terminal commonly
    carries ``LANG=C.UTF-8``, and ``locale.getdefaultlocale()`` reported
    ``en_US`` on a machine whose System Settings, and every other application
    on it, are German. A graphical application gets no ``LANG`` at all.

    Read with ``plistlib`` rather than by running ``defaults``: the file is
    the same one either way, and a subprocess per start is a cost with
    nothing to show for it.
    """
    if sys.platform != "darwin":
        return ""
    path = Path.home() / "Library" / "Preferences" / ".GlobalPreferences.plist"
    try:
        with open(path, "rb") as handle:
            settings = plistlib.load(handle)
    except (OSError, ValueError, plistlib.InvalidFileException):
        return ""
    languages = settings.get("AppleLanguages") or []
    if isinstance(languages, list) and languages:
        code = _code(str(languages[0]))
        if code in LANGUAGES:
            return code
    code = _code(str(settings.get("AppleLocale") or ""))
    return code if code in LANGUAGES else ""


def system_language() -> str:
    """The language the computer is set to, as far as it can be told.

    A guess, and treated as one: it decides only what is offered before
    anybody has said otherwise. Anything unrecognised gives English, which is
    what the project is written in.

    The environment is asked first, because a variable set in this shell is
    something somebody did on purpose for this run.
    """
    for variable in ("LC_ALL", "LC_MESSAGES", "LANG", "LANGUAGE"):
        code = _code(os.environ.get(variable) or "")
        if code in LANGUAGES:
            return code
    from_system = _macos_language()
    if from_system:
        return from_system
    try:
        current = locale.getdefaultlocale()[0] or ""
    except (ValueError, TypeError):  # pragma: no cover - a malformed locale
        current = ""
    code = _code(current)
    return code if code in LANGUAGES else "en"


def language(default: Optional[str] = None) -> str:
    """Which language to speak: what was chosen, else what the system says.

    *default* wins over both, and is how a ``--lang`` on a command line keeps
    the last word: an explicit instruction for this one run must not be
    overruled by a setting made weeks ago.
    """
    if default in LANGUAGES:
        return str(default)
    stored = _read().get("language")
    if stored in LANGUAGES:
        return str(stored)
    return system_language()


def set_language(code: str) -> str:
    """Remember *code* as the language everything should speak."""
    if code not in LANGUAGES:
        raise ValueError("language must be one of {ls}".format(ls=", ".join(LANGUAGES)))
    data = _read()
    data["language"] = code
    _write(data)
    log.info("Language preference set to %s", code)
    return code


def is_set() -> bool:
    """Whether anybody has chosen a language, as opposed to it being guessed."""
    return _read().get("language") in LANGUAGES
