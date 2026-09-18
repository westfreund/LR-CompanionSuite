"""Named bundles of library roots, search criteria and export settings.

A profile is what turns a repeated way of using the window -- "last year's
wedding season", say -- into something loaded by name rather than
reassembled by hand every time: which folders to scan, what to search for,
and where an export goes. It is deliberately its own small file format
rather than a row in the index: the index is one shared file everybody's
scans land in, and a profile is personal to whoever saved it.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from ...config import config_dir
from ...logging_setup import get_logger
from ..query import Filter, restore
from ..subset import DEFAULT_SUFFIX

log = get_logger("metasearch.gui.profiles")


class ProfileError(RuntimeError):
    """Raised for any problem with a named profile."""


def profiles_dir() -> Path:
    return config_dir() / "metasearch-profiles"


def _safe_name(name: str) -> str:
    cleaned = "".join(c if c.isalnum() or c in "-_" else "-" for c in name).strip("-")
    if not cleaned:
        raise ProfileError("invalid profile name: {n!r}".format(n=name))
    return cleaned


@dataclass
class SearchProfile:
    """Everything a search-and-export workflow needs to start again."""

    name: str = ""
    scan_roots: List[str] = field(default_factory=list)
    filter: Filter = field(default_factory=Filter)
    export_target: str = ""
    export_with_data: bool = True
    #: What is appended to each reduced copy's name, so it cannot be taken for
    #: the library it came from.
    export_suffix: str = DEFAULT_SUFFIX
    #: Whether the last step puts the copies into one catalog, and what to
    #: call it.
    export_merge: bool = False
    export_merged_name: str = ""
    duplicates_across_only: bool = False
    duplicates_near: bool = False
    show_copies: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "scan_roots": list(self.scan_roots),
            "filter": self.filter._asdict(),
            "export_target": self.export_target,
            "export_with_data": self.export_with_data,
            "export_suffix": self.export_suffix,
            "export_merge": self.export_merge,
            "export_merged_name": self.export_merged_name,
            "duplicates_across_only": self.duplicates_across_only,
            "duplicates_near": self.duplicates_near,
            "show_copies": self.show_copies,
        }

    @classmethod
    def from_dict(cls, name: str, data: Dict[str, Any]) -> SearchProfile:
        raw_filter = dict(data.get("filter") or {})
        unknown = set(raw_filter) - set(Filter._fields)
        if unknown:
            log.warning("Ignoring unknown filter field(s) in profile: %s", ", ".join(unknown))
        # ``restore`` drops what it does not know and turns every JSON array
        # back into a tuple -- a profile written by an older revision loads,
        # and one written by a newer one loads as far as it can be understood.
        criteria = restore(raw_filter)
        return cls(
            name=name,
            scan_roots=[str(r) for r in (data.get("scan_roots") or [])],
            filter=criteria,
            export_target=str(data.get("export_target") or ""),
            export_with_data=bool(data.get("export_with_data", True)),
            export_suffix=str(data.get("export_suffix", DEFAULT_SUFFIX)),
            export_merge=bool(data.get("export_merge", False)),
            export_merged_name=str(data.get("export_merged_name") or ""),
            duplicates_across_only=bool(data.get("duplicates_across_only", False)),
            duplicates_near=bool(data.get("duplicates_near", False)),
            show_copies=bool(data.get("show_copies", False)),
        )


def save_profile(profile: SearchProfile, directory: Optional[Path] = None) -> Path:
    if not profile.name.strip():
        raise ProfileError("a profile needs a name")
    target_dir = Path(directory) if directory else profiles_dir()
    target_dir.mkdir(parents=True, exist_ok=True)
    path = target_dir / "{n}.json".format(n=_safe_name(profile.name))
    path.write_text(json.dumps(profile.to_dict(), indent=2, sort_keys=True), encoding="utf-8")
    log.info("Saved LR-MetaSearch profile %r to %s", profile.name, path)
    return path


def load_profile(name: str, directory: Optional[Path] = None) -> SearchProfile:
    source_dir = Path(directory) if directory else profiles_dir()
    path = source_dir / "{n}.json".format(n=_safe_name(name))
    if not path.exists():
        raise ProfileError("profile not found: {p}".format(p=path))
    data = json.loads(path.read_text(encoding="utf-8"))
    profile = SearchProfile.from_dict(name, data)
    log.info("Loaded LR-MetaSearch profile %r from %s", name, path)
    return profile


def list_profiles(directory: Optional[Path] = None) -> List[str]:
    """Return the names of all saved profiles, as the operator typed them.

    Read from each file's own ``name`` field rather than its filename: the
    filename is sanitised for the filesystem (spaces become hyphens, say),
    and showing that instead would quietly rename every profile with a space
    in it the moment it round-trips through this list.
    """
    source_dir = Path(directory) if directory else profiles_dir()
    if not source_dir.exists():
        return []
    names = []
    for path in source_dir.glob("*.json"):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            names.append(str(data.get("name") or path.stem))
        except (OSError, json.JSONDecodeError) as exc:
            log.warning("Could not read profile %s: %s", path, exc)
    return sorted(names)


def delete_profile(name: str, directory: Optional[Path] = None) -> Path:
    """Remove a saved profile and return the path that is gone."""
    source_dir = Path(directory) if directory else profiles_dir()
    path = source_dir / "{n}.json".format(n=_safe_name(name))
    if path.exists():
        path.unlink()
        log.info("Deleted LR-MetaSearch profile %r (%s)", name, path)
    return path
