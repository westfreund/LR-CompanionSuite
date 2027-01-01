"""The corrections somebody made, kept for the next run.

Without this, the same folder name would have to be put right every time --
and would go in wrong the one time nobody looked. Kept per library by the name
of its file, so that it survives the library moving to another drive.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Mapping, NamedTuple, Tuple

from ..config import config_dir
from ..logging_setup import get_logger

log = get_logger("keywordcraft.names")

FILE_NAME = "keywordcraft-names.json"


class Names(NamedTuple):
    """What one library's names become."""

    #: The keyword for the library itself. Empty: its file name.
    library: str = ""
    #: Text of a folder name to what it should be; empty for no keyword.
    texts: Mapping[str, str] = {}

    @property
    def renames(self) -> Tuple[Tuple[str, str], ...]:
        return tuple(sorted(self.texts.items()))


def _file() -> Path:
    return config_dir() / FILE_NAME


def _everything() -> Dict[str, dict]:
    try:
        found = json.loads(_file().read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as error:
        log.warning("Could not read %s: %s", _file(), error)
        return {}
    return found if isinstance(found, dict) else {}


def load(catalog: str | Path) -> Names:
    kept = _everything().get(Path(catalog).stem)
    if not isinstance(kept, dict):
        return Names()
    texts = kept.get("texts")
    texts = texts if isinstance(texts, dict) else {}
    return Names(str(kept.get("library") or ""), {str(k): str(v) for k, v in texts.items()})


def save(catalog: str | Path, names: Names) -> None:
    everything = _everything()
    everything[Path(catalog).stem] = {"library": names.library, "texts": dict(names.texts)}
    _file().parent.mkdir(parents=True, exist_ok=True)
    partial = _file().with_suffix(".partial")
    partial.write_text(
        json.dumps(everything, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8"
    )
    partial.replace(_file())


__all__ = ["Names", "load", "save"]
