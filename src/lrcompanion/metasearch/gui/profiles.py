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
from ...version import REVISION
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
    #: Folders inside those roots that a scan walks past, by path or by shell
    #: pattern. An export folder is walked past without being listed here --
    #: it says so itself, with a marker file -- but a folder somebody simply
    #: does not want looked at has to be nameable.
    scan_excludes: List[str] = field(default_factory=list)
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
            "scan_excludes": list(self.scan_excludes),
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
            scan_excludes=[str(r) for r in (data.get("scan_excludes") or [])],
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


#: What marks a handed-over file as one of ours. Plain JSON is what a dozen
#: other programs write too; the marker is what lets an import say "that is
#: not a profile" rather than build an empty search out of something else.
PROFILE_MARKER = "lrms_profile"

#: The suffix an exported profile gets by default, so a folder of them reads
#: as what it is.
PROFILE_SUFFIX = ".lrms-profile.json"


def export_profile(
    name: str, target: Path, directory: Optional[Path] = None, overwrite: bool = False
) -> Path:
    """Write a saved profile to *target*, ready to hand to somebody else (O-19).

    Library folders travel with it. They are paths on the machine that saved
    it and will usually be wrong on the machine that opens it -- but a search
    profile whose roots were stripped would arrive unable to say what it was
    ever meant to look at, and a wrong path is visible where a missing one is
    not.
    """
    profile = load_profile(name, directory)
    payload = profile.to_dict()
    payload[PROFILE_MARKER] = REVISION
    path = Path(target).expanduser()
    if path.is_dir():
        path = path / "{n}{s}".format(n=_safe_name(name), s=PROFILE_SUFFIX)
    if path.exists() and not overwrite:
        raise ProfileError("already there: {p}".format(p=path))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    log.info("Exported LR-MetaSearch profile %r to %s", name, path)
    return path


def read_profile_file(source: Path) -> SearchProfile:
    """Read an exported profile without saving it, name and all."""
    path = Path(source).expanduser()
    if not path.is_file():
        raise ProfileError("no file at {p}".format(p=path))
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ProfileError("{p} cannot be read: {e}".format(p=path, e=exc)) from exc
    if not isinstance(data, dict) or PROFILE_MARKER not in data:
        raise ProfileError("{p} is not an exported profile".format(p=path))
    name = str(data.get("name") or path.stem.split(".")[0])
    return SearchProfile.from_dict(name, data)


def import_profile(
    source: Path,
    name: str = "",
    directory: Optional[Path] = None,
    overwrite: bool = False,
) -> Path:
    """Save an exported profile under *name*, or under the one it carries."""
    profile = read_profile_file(source)
    if name:
        profile.name = name
    if profile.name in list_profiles(directory) and not overwrite:
        raise ProfileError("a profile called {n!r} is already saved".format(n=profile.name))
    return save_profile(profile, directory)


def delete_profile(name: str, directory: Optional[Path] = None) -> Path:
    """Remove a saved profile and return the path that is gone."""
    source_dir = Path(directory) if directory else profiles_dir()
    path = source_dir / "{n}.json".format(n=_safe_name(name))
    if path.exists():
        path.unlink()
        log.info("Deleted LR-MetaSearch profile %r (%s)", name, path)
    return path
