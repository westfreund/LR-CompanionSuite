"""The ``lrfc index`` commands.

Kept beside the index rather than in ``cli.py``: the folder tool's command
module has no business growing by three hundred lines for a feature that does
not touch a photograph.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path
from typing import Iterable

from ..logging_setup import get_logger
from ..preferences import language as preferred_language
from . import default_index_path, location, standard_index_path
from .curation import (
    CurationError,
    add_to_group,
    delete_filter_set,
    delete_group,
    group_members,
    labels,
    list_filter_sets,
    list_groups,
    load_filter_set,
    mark,
    remove_from_group,
    save_filter_set,
    unmark,
)
from .duplicates import catalog_copies, identical, near, summary
from .facets import FIELDS as facet_fields
from .facets import UnknownField, choose
from .facets import values as facet_values
from .merge import MaskLossRefused, MergeError, merged_file_name
from .merge import merge as merge_catalogs
from .query import Filter, by_ids, cameras, count, keywords, search
from .scan import known_catalogs, refresh, scan
from .store import Index, IndexError_
from .subset import (
    DEFAULT_SUFFIX,
    SubsetError,
    build,
    clear_the_way,
    in_the_way,
    open_in_lightroom,
    planned,
    previews_beside,
)

log = get_logger("metasearch.cli")

OK, ERROR, USAGE = 0, 1, 2


def _(language: str, english: str, german: str) -> str:
    """Two languages, one line, like the rest of the command line."""
    return german if language == "de" else english


def _n(number: int, language: str) -> str:
    """Group the digits the way the reader's language does.

    ``{:,}`` is English. A German reader sees 183,407 as a decimal.
    """
    grouped = "{n:,}".format(n=int(number))
    return grouped.replace(",", ".") if language == "de" else grouped


def add_filter_flags(parser: argparse.ArgumentParser) -> None:
    """The criteria shared by ``find`` and ``export``."""
    group = parser.add_argument_group("criteria")
    group.add_argument("--keyword", action="append", default=[], help="must carry this keyword")
    group.add_argument(
        "--any-keyword", action="append", default=[], help="carries at least one of these"
    )
    group.add_argument("--text", default="", help="file name or folder contains this")
    group.add_argument("--camera", default="", help="camera model contains this")
    group.add_argument("--lens", default="", help="lens contains this")
    group.add_argument("--catalog", default="", help="catalog name contains this")
    group.add_argument("--ext", default="", help="file extension, e.g. cr3")
    group.add_argument("--since", default="", help="captured on or after YYYY-MM-DD")
    group.add_argument("--until", default="", help="captured on or before YYYY-MM-DD")
    group.add_argument("--min-rating", type=int, default=0, help="at least this many stars")
    group.add_argument("--min-iso", type=int, default=0, help="at least this ISO value")
    group.add_argument("--max-iso", type=int, default=0, help="at most this ISO value")
    group.add_argument(
        "--min-focal", type=float, default=0.0, help="at least this focal length, in mm"
    )
    group.add_argument(
        "--max-focal", type=float, default=0.0, help="at most this focal length, in mm"
    )
    group.add_argument("--with-gps", action="store_true", help="only photographs with a position")
    group.add_argument("--include-copies", action="store_true", help="include virtual copies")
    group.add_argument(
        "--only-copies", action="store_true", help="virtual copies instead of originals"
    )
    group.add_argument(
        "--include-superseded",
        action="store_true",
        help="include catalogs the scan judged to be copies",
    )
    group.add_argument("--mark", action="append", default=[], help="must carry this curation label")
    group.add_argument(
        "--set", default="", help="use a saved filter set instead of the flags above"
    )
    group.add_argument(
        "--has-ai-masks",
        action="store_true",
        help="only photographs with an AI-based mask (Select Sky/Subject, Denoise)",
    )
    group.add_argument(
        "--has-masks", action="store_true", help="only photographs with any local adjustment mask"
    )
    group.add_argument(
        "--group", default="", help="every photograph in this saved group, in addition to the above"
    )
    group.add_argument(
        "--is",
        dest="is_values",
        action="append",
        default=[],
        metavar="FIELD=VALUE",
        help="a value taken from what the index holds, e.g. --is camera='Nikon Z8'. "
        "Repeatable: the same field twice means either of them, two different "
        "fields mean both. 'lrms values FIELD' lists what there is to choose from",
    )


def add_id_flag(parser: argparse.ArgumentParser) -> None:
    """Explicit index row ids, for commands a filter alone cannot drive."""
    parser.add_argument(
        "--id",
        type=int,
        action="append",
        default=[],
        dest="ids",
        help="an index row id, repeatable",
    )


def selected_ids(index: Index, args: argparse.Namespace) -> list[int]:
    """Every photo id a command should act on: the filter's hits plus explicit ids.

    Kept in one place because ``mark``, ``group-add`` and their opposites all
    offer the same two ways in: type criteria, as with ``find``, or name rows
    already known -- typically because a GUI or a previous command printed them.
    A named ``--group`` is a third way in, resolved here rather than as a
    ``Filter`` field: group membership is not a catalog column to match against.
    """
    ids = {int(i) for i in getattr(args, "ids", []) or []}
    group_name = getattr(args, "group", "")
    if group_name:
        ids.update(group_members(index, group_name))
    criteria = resolved_filter(index, args)
    if not criteria.is_empty:
        ids.update(hit.photo_id for hit in search(index, criteria._replace(limit=0)))
    return sorted(ids)


def resolved_filter(index: Index, args: argparse.Namespace) -> Filter:
    """The criteria to search with: a saved set if named, else the typed flags.

    Needs the index open, because that is where a filter set lives -- unlike
    every other flag, which needs nothing but the command line itself.
    """
    name = getattr(args, "set", "")
    if name:
        saved = load_filter_set(index, name)
        return saved.filter._replace(limit=getattr(args, "limit", 0) or 0)
    return filter_from(args)


class BadValue(ValueError):
    """A ``--is FIELD=VALUE`` that cannot be understood."""


def chosen_values(criteria: Filter, pairs: Iterable[str]) -> Filter:
    """Fold every ``--is FIELD=VALUE`` into *criteria*.

    Repeats of one field collect into that field rather than replacing it,
    which is what makes ``--is year=2024 --is year=2025`` mean "either".
    """
    collected: dict = {}
    for pair in pairs or []:
        field, separator, value = str(pair).partition("=")
        field = field.strip()
        if not separator or not field:
            raise BadValue(
                "--is wants FIELD=VALUE, not {p!r}; try --is camera='Nikon Z8'".format(p=pair)
            )
        if field not in facet_fields:
            raise BadValue(
                "no such field: {f!r}; there is {k}".format(f=field, k=", ".join(facet_fields))
            )
        collected.setdefault(field, []).append(value)
    for field, values_for_field in collected.items():
        criteria = choose(criteria, field, values_for_field)
    return criteria


def filter_from(args: argparse.Namespace) -> Filter:
    return chosen_values(
        _typed_filter(args),
        getattr(args, "is_values", []) or [],
    )


def _typed_filter(args: argparse.Namespace) -> Filter:
    return Filter(
        keywords=tuple(args.keyword),
        any_keywords=tuple(args.any_keyword),
        text=args.text,
        camera=args.camera,
        lens=args.lens,
        catalog=args.catalog,
        extension=args.ext,
        since=args.since,
        until=args.until,
        min_rating=args.min_rating,
        min_iso=getattr(args, "min_iso", 0),
        max_iso=getattr(args, "max_iso", 0),
        min_focal_length=getattr(args, "min_focal", 0.0),
        max_focal_length=getattr(args, "max_focal", 0.0),
        with_gps=args.with_gps,
        include_copies=args.include_copies,
        only_copies=getattr(args, "only_copies", False),
        include_superseded=args.include_superseded,
        marks=tuple(getattr(args, "mark", []) or []),
        has_ai_masks=getattr(args, "has_ai_masks", False),
        has_masks=getattr(args, "has_masks", False),
        limit=getattr(args, "limit", 0) or 0,
    )


def add_parser(sub, add_global_flags) -> None:
    """Hang ``index`` and its subcommands off another parser."""
    p_index = sub.add_parser("index", help="an index across every known library (read only)")
    inner = p_index.add_subparsers(dest="index_command", metavar="SUBCOMMAND")
    add_subcommands(inner, add_global_flags)


def add_subcommands(inner, add_global_flags) -> None:
    """The subcommands themselves, so `lrms` and `lrfc index` share them."""

    p_scan = inner.add_parser("scan", help="read catalogs into the index")
    p_scan.add_argument("paths", nargs="*", help="folders or .lrcat files to look in")
    p_scan.add_argument("--index", default="", help="where the index file lives")
    p_scan.add_argument(
        "--exclude",
        action="append",
        default=[],
        metavar="PATH",
        help="a folder to walk past, by path or shell pattern; repeatable."
        " Folders holding an export of this tool's own are walked past anyway",
    )
    p_scan.add_argument(
        "--include-locked", action="store_true", help="read catalogs Lightroom has open"
    )
    add_global_flags(p_scan)

    p_refresh = inner.add_parser(
        "refresh", help="read every library the index already knows, again"
    )
    p_refresh.add_argument("--index", default="")
    p_refresh.add_argument(
        "--stale-only",
        action="store_true",
        help="only libraries read before the current revision knew what it knows",
    )
    p_refresh.add_argument(
        "--include-locked", action="store_true", help="read catalogs Lightroom has open"
    )
    add_global_flags(p_refresh)

    p_rebuild = inner.add_parser(
        "rebuild", help="empty the index and read every known library in again"
    )
    p_rebuild.add_argument("--index", default="")
    p_rebuild.add_argument(
        "--discard",
        action="store_true",
        help="empty it completely instead, marks, groups and saved searches included",
    )
    p_rebuild.add_argument("--yes", action="store_true", help="required for --discard")
    add_global_flags(p_rebuild)

    p_status = inner.add_parser("status", help="what the index holds")
    p_status.add_argument("--index", default="")
    p_status.add_argument("--all", action="store_true", help="list copies too")
    add_global_flags(p_status)

    p_location = inner.add_parser(
        "location", help="where the index is kept, and keep it somewhere else"
    )
    where = p_location.add_mutually_exclusive_group()
    where.add_argument(
        "--copy-to",
        default="",
        metavar="FOLDER",
        help="copy the index into this folder and keep it there from now on",
    )
    where.add_argument("--use", default="", metavar="FILE", help="use an index that already exists")
    where.add_argument(
        "--standard", action="store_true", help="go back to the place beside the profiles"
    )
    add_global_flags(p_location)

    p_drives = inner.add_parser(
        "drives", help="which drives are attached, and what that means for the index"
    )
    p_drives.add_argument("--index", default="")
    p_drives.add_argument(
        "--mend",
        action="store_true",
        help="point the index at drives that came back somewhere else",
    )
    add_global_flags(p_drives)

    p_forget = inner.add_parser(
        "forget", help="take libraries back out of the index (no file is touched)"
    )
    p_forget.add_argument("--index", default="")
    p_forget.add_argument("names", nargs="*", help="library names, as 'status' lists them")
    p_forget.add_argument(
        "--exports",
        action="store_true",
        help="every library the index holds that is this tool's own export output",
    )
    p_forget.add_argument("-y", "--yes", action="store_true", help="do not ask")
    add_global_flags(p_forget)

    p_find = inner.add_parser("find", help="search across every library")
    p_find.add_argument("--index", default="")
    p_find.add_argument("--limit", type=int, default=40)
    p_find.add_argument("--paths", action="store_true", help="print full paths, one per line")
    add_id_flag(p_find)
    add_filter_flags(p_find)
    add_global_flags(p_find)

    p_keywords = inner.add_parser("keywords", help="every keyword, with counts")
    p_keywords.add_argument("--index", default="")
    p_keywords.add_argument("--like", default="", help="only keywords containing this")
    p_keywords.add_argument("--limit", type=int, default=60)
    p_keywords.add_argument("--cameras", action="store_true", help="list cameras instead")
    add_global_flags(p_keywords)

    p_values = inner.add_parser(
        "values", help="what a field holds, and how often, under the criteria given"
    )
    p_values.add_argument("field", nargs="?", default="", help="one of: " + ", ".join(facet_fields))
    p_values.add_argument("--index", default="")
    p_values.add_argument("--like", default="", help="only values containing this")
    p_values.add_argument("--limit", type=int, default=40)
    add_filter_flags(p_values)
    add_global_flags(p_values)

    p_merge = inner.add_parser(
        "merge", help="put reduced catalogs into one, so Lightroom has one to open"
    )
    p_merge.add_argument("catalogs", nargs="+", help="the reduced copies to put together")
    p_merge.add_argument("--to", required=True, help="the catalog to write")
    p_merge.add_argument(
        "--without-data",
        action="store_true",
        help="leave the masking data behind",
    )
    p_merge.add_argument(
        "--accept-mask-loss",
        action="store_true",
        help="accept losing every masking store but the largest",
    )
    add_global_flags(p_merge)

    p_dupes = inner.add_parser("duplicates", help="the same photograph more than once")
    p_dupes.add_argument("--index", default="")
    p_dupes.add_argument("--limit", type=int, default=20)
    p_dupes.add_argument(
        "--across-catalogs", action="store_true", help="only what spans two libraries"
    )
    p_dupes.add_argument(
        "--near", action="store_true", help="bursts and brackets instead of exact copies"
    )
    add_global_flags(p_dupes)

    p_gui = inner.add_parser("gui", help="open the LR-MetaSearch window")
    p_gui.add_argument("--index", default="")
    add_global_flags(p_gui)

    p_tui = inner.add_parser("tui", help="open the LR-MetaSearch terminal interface")
    p_tui.add_argument("--index", default="")
    add_global_flags(p_tui)

    p_export = inner.add_parser(
        "export", help="reduce catalogs to a selection, for Lightroom to merge"
    )
    p_export.add_argument("--index", default="")
    p_export.add_argument("--to", required=True, help="a directory for the result")
    p_export.add_argument(
        "--overwrite",
        action="store_true",
        help="replace catalogs already there under the names this export would write"
        " (their .lrcat-data directories too); nothing else in the folder is touched",
    )
    p_export.add_argument(
        "--overwrite-previews",
        action="store_true",
        help="with --overwrite: also remove the preview folders Lightroom keeps beside"
        " the catalogs being replaced",
    )
    p_export.add_argument("-y", "--yes", action="store_true", help="do not ask")
    p_export.add_argument(
        "--no-relink",
        action="store_true",
        help="keep the stated photo paths even where they no longer exist",
    )
    p_export.add_argument(
        "--without-data",
        action="store_true",
        help="leave the .lrcat-data directory behind (smaller, loses masking data)",
    )
    p_export.add_argument(
        "--suffix",
        default=DEFAULT_SUFFIX,
        help="appended to each copy's name so it cannot be taken for the original"
        " (default: {d}); empty for the plain name".format(d=DEFAULT_SUFFIX),
    )
    p_export.add_argument(
        "--merge-into",
        default="",
        metavar="NAME",
        help="last step: put the reduced copies into one catalog of this name,"
        " so Lightroom has one to open instead of several to import",
    )
    p_export.add_argument(
        "--accept-mask-loss",
        action="store_true",
        help="merge even where more than one library keeps masking data, losing"
        " all but the largest store",
    )
    add_id_flag(p_export)
    add_filter_flags(p_export)
    add_global_flags(p_export)

    # -- curation: marks, saved filters, groups --------------------------

    p_mark = inner.add_parser("mark", help="attach a curation label to a selection")
    p_mark.add_argument("--index", default="")
    p_mark.add_argument("--label", required=True, help="the label to attach, e.g. 'pick'")
    add_id_flag(p_mark)
    add_filter_flags(p_mark)
    add_global_flags(p_mark)

    p_unmark = inner.add_parser("unmark", help="remove a curation label from a selection")
    p_unmark.add_argument("--index", default="")
    p_unmark.add_argument("--label", required=True)
    add_id_flag(p_unmark)
    add_filter_flags(p_unmark)
    add_global_flags(p_unmark)

    p_marks = inner.add_parser("marks", help="every curation label in use, with counts")
    p_marks.add_argument("--index", default="")
    add_global_flags(p_marks)

    p_set_save = inner.add_parser("set-save", help="keep a search under a name")
    p_set_save.add_argument("--index", default="")
    p_set_save.add_argument("name", help="the name to save it under")
    p_set_save.add_argument("--overwrite", action="store_true", help="replace an existing set")
    add_filter_flags(p_set_save)
    add_global_flags(p_set_save)

    p_set_list = inner.add_parser("set-list", help="every saved filter set")
    p_set_list.add_argument("--index", default="")
    add_global_flags(p_set_list)

    p_set_delete = inner.add_parser("set-delete", help="forget a saved filter set")
    p_set_delete.add_argument("--index", default="")
    p_set_delete.add_argument("name")
    add_global_flags(p_set_delete)

    p_group_add = inner.add_parser("group-add", help="add a selection to a free group")
    p_group_add.add_argument("--index", default="")
    p_group_add.add_argument("name", help="the group's name; created if new")
    add_id_flag(p_group_add)
    add_filter_flags(p_group_add)
    add_global_flags(p_group_add)

    p_group_remove = inner.add_parser("group-remove", help="remove a selection from a group")
    p_group_remove.add_argument("--index", default="")
    p_group_remove.add_argument("name")
    add_id_flag(p_group_remove)
    add_filter_flags(p_group_remove)
    add_global_flags(p_group_remove)

    p_group_list = inner.add_parser("group-list", help="every group, with how many photos")
    p_group_list.add_argument("--index", default="")
    add_global_flags(p_group_list)

    p_group_show = inner.add_parser("group-show", help="the photographs in one group")
    p_group_show.add_argument("--index", default="")
    p_group_show.add_argument("name")
    add_global_flags(p_group_show)

    p_group_delete = inner.add_parser("group-delete", help="forget a group (not its photographs)")
    p_group_delete.add_argument("--index", default="")
    p_group_delete.add_argument("name")
    add_global_flags(p_group_delete)


def _open(args) -> Index:
    return Index.open(args.index or None, create=getattr(args, "index_command", "") == "scan")


def cmd_index(args: argparse.Namespace) -> int:
    language = preferred_language(args.lang)
    if not getattr(args, "index_command", None):
        print(
            _(
                language,
                "Say what to do: scan, refresh, rebuild, status, location, find, keywords, values, "
                "duplicates, export, "
                "mark, unmark, marks, set-save, set-list, set-delete, group-add, "
                "group-remove, group-list, group-show, group-delete, gui, tui.",
                "Bitte angeben, was zu tun ist: scan, refresh, rebuild, status, location, find, "
                "keywords, values, duplicates, "
                "export, mark, unmark, marks, set-save, set-list, set-delete, group-add, "
                "group-remove, group-list, group-show, group-delete, gui, tui.",
            )
        )
        return USAGE
    try:
        handler = HANDLERS[args.index_command]
    except KeyError:  # pragma: no cover - argparse rejects unknown names first
        return USAGE
    try:
        return handler(args, language)
    except (BadValue, UnknownField) as exc:
        # A mistyped field name is a usage mistake, not a failure: say what
        # there is instead of a traceback, and exit as argparse would have.
        print(str(exc).strip("'"))
        return USAGE
    except IndexError_ as exc:
        print(str(exc))
        return ERROR
    except CurationError as exc:
        print(str(exc))
        return ERROR


# -- the subcommands ----------------------------------------------------


def _scan(args, language: str) -> int:
    roots = args.paths or _default_roots()
    if not roots:
        print(
            _(
                language,
                "Nothing to look in. Name a folder or a drive.",
                "Es gibt nichts zu durchsuchen. Bitte einen Ordner oder ein Laufwerk nennen.",
            )
        )
        return USAGE
    print(_(language, "Looking in: ", "Es wird gesucht in: ") + ", ".join(str(r) for r in roots))
    with Index.open(args.index or None) as index:
        outcomes = scan(
            roots,
            index,
            progress=lambda n, total, name: print(
                "  [{n}/{t}] {name}".format(n=n, t=total, name=name), flush=True
            ),
            include_locked=args.include_locked,
            exclude=args.exclude,
        )
        counts = index.counts()

    states: dict[str, int] = {}
    for outcome in outcomes:
        states[outcome.state] = states.get(outcome.state, 0) + 1
    print()
    print(
        _(
            language,
            "Read {r} catalog(s); {c} were copies.",
            "{r} Katalog(e) gelesen, {c} davon Kopien.",
        ).format(r=states.get("read", 0), c=states.get("copy", 0))
    )
    for outcome in outcomes:
        if outcome.state in ("failed", "locked"):
            print(
                "  {s:<8} {n}  {d}".format(s=outcome.state, n=outcome.path.name, d=outcome.detail)
            )
    print()
    print(_(language, "The index now holds:", "Der Index enthält jetzt:"))
    print(
        "  {p} {ph}, {k} {kw}, {c} {ca}, {v} {vo}".format(
            p=_n(counts["photos"], language),
            ph=_(language, "photographs", "Fotos"),
            k=_n(counts["keywords"], language),
            kw=_(language, "keywords", "Stichwörter"),
            c=counts["catalogs"],
            ca=_(language, "catalogs", "Kataloge"),
            v=counts["volumes"],
            vo=_(language, "drives", "Laufwerke"),
        )
    )
    print("  " + str(Path(args.index) if args.index else default_index_path()))
    return OK


def _default_roots() -> list[str]:
    """Everywhere a catalog is likely to be, when nobody said."""
    roots = [str(Path.home() / "Pictures")]
    volumes = Path("/Volumes")
    if volumes.is_dir():
        roots += [str(p) for p in volumes.iterdir() if p.is_dir() and not p.is_symlink()]
    return [r for r in roots if Path(r).exists()]


def _say_outcomes(outcomes, unreachable, counts, language: str) -> None:
    read = sum(1 for outcome in outcomes if outcome.state in ("read", "copy"))
    print(
        _(
            language,
            "Read {r} librar(ies) again; {s} could not be reached. The index holds {p}.",
            "{r} Bibliothek(en) erneut gelesen, {s} nicht erreichbar. Der Index enthält {p}.",
        ).format(r=read, s=len(unreachable), p=_n(counts["photos"], language))
    )
    for catalog in unreachable:
        # Named, not counted: which drive to plug in is the useful part.
        print(
            "  ! {n:<40} {p}".format(n=catalog.name[:40], p=catalog.full_path)
            + _(language, "  (drive not attached)", "  (Laufwerk nicht angeschlossen)")
        )
    for outcome in outcomes:
        if outcome.state in ("failed", "locked"):
            print("  {s}: {n} - {d}".format(s=outcome.state, n=outcome.path.name, d=outcome.detail))


def _refresh(args, language: str) -> int:
    """Read the libraries the index already knows, without choosing folders.

    The index records where each catalog was; asking for them again is the
    difference between "read this drive in" and "bring the index up to date".
    """
    with Index.open(args.index or None) as index:
        here, gone = known_catalogs(index, only_stale=args.stale_only)
        if not here:
            print(
                _(
                    language,
                    "Every library is already up to date."
                    if args.stale_only
                    else "The index knows no library yet -- scan one in first.",
                    "Alle Bibliotheken sind bereits auf dem neuesten Stand."
                    if args.stale_only
                    else "Der Index kennt noch keine Bibliothek — bitte zuerst einlesen.",
                )
            )
            return OK
        outcomes, gone = refresh(
            index,
            only_stale=args.stale_only,
            progress=lambda n, total, name: print("  [{n}/{t}] {f}".format(n=n, t=total, f=name)),
            include_locked=args.include_locked,
        )
        _say_outcomes(outcomes, gone, index.counts(), language)
    return OK


def _rebuild(args, language: str) -> int:
    with Index.open(args.index or None) as index:
        counts = index.counts()
        if args.discard:
            if not args.yes:
                # Nothing here can be undone, so it is not done on a typo.
                print(
                    _(
                        language,
                        "This would discard {p} photograph(s) from {c} librar(ies), and every "
                        "mark, group and saved search. Add --yes if that is what you want.",
                        "Das würde {p} Foto(s) aus {c} Bibliothek(en) verwerfen, dazu jede "
                        "Markierung, Gruppe und gespeicherte Suche. Mit --yes bestätigen.",
                    ).format(p=_n(counts["photos"], language), c=counts["catalogs"])
                )
                return USAGE
            index.clear(keep_curation=False)
            print(_(language, "The index is empty.", "Der Index ist leer."))
            return OK

        here, _gone = known_catalogs(index)
        if not here:
            print(
                _(
                    language,
                    "The index knows no library it could read again.",
                    "Der Index kennt keine Bibliothek, die er erneut lesen könnte.",
                )
            )
            return OK
        paths = [catalog.full_path for catalog in here]
        index.clear(keep_curation=True)
        outcomes = scan(
            paths,
            index,
            progress=lambda n, total, name: print("  [{n}/{t}] {f}".format(n=n, t=total, f=name)),
        )
        _say_outcomes(outcomes, [], index.counts(), language)
    return OK


def _status(args, language: str) -> int:
    with _open(args) as index:
        counts = index.counts()
        print(_(language, "Index: {p}", "Index: {p}").format(p=args.index or default_index_path()))
        print(
            "  {c} {ca}, {p} {ph}, {k} {kw}, {v} {vo}, {x} {co}, {a} {am}".format(
                c=counts["catalogs"],
                ca=_(language, "catalogs", "Kataloge"),
                p=_n(counts["photos"], language),
                ph=_(language, "photographs", "Fotos"),
                k=_n(counts["keywords"], language),
                kw=_(language, "keywords", "Stichwörter"),
                v=counts["volumes"],
                vo=_(language, "drives", "Laufwerke"),
                x=counts["copies"],
                co=_(language, "known copies", "erkannte Kopien"),
                a=_n(counts["ai_masks"], language),
                am=_(language, "with AI-based masks", "mit KI-basierten Masken"),
            )
        )
        print(
            "  {p} {pi}, {r} {re}, {e} {ed}".format(
                p=_n(counts["picked"], language),
                pi=_(language, "picked", "markiert"),
                r=_n(counts["rejected"], language),
                re=_(language, "rejected", "abgelehnt"),
                e=_n(counts["edited"], language),
                ed=_(language, "edited", "bearbeitet"),
            )
        )
        if counts["read_before"]:
            # Said plainly rather than left to be inferred from a zero: a
            # library read before r29.0.0 knows none of the three numbers
            # above, and an unexplained zero reads as "none of them".
            print()
            print(
                _(
                    language,
                    "  ! {n} librar(ies) were read before flags, edits and the keyword\n"
                    "    hierarchy were known. Their photographs are counted in the totals\n"
                    "    above but not in the three numbers beside them. Run 'lrms scan'\n"
                    "    again, with the drives attached, to fill them in.",
                    "  ! {n} Bibliothek(en) wurden eingelesen, bevor Flags, Bearbeitungsstand\n"
                    "    und Stichworthierarchie bekannt waren. Ihre Fotos zählen oben mit,\n"
                    "    aber nicht in den drei Zahlen daneben. Mit angeschlossenen Laufwerken\n"
                    "    erneut „lrms scan“ ausführen, um das nachzuholen.",
                ).format(n=counts["read_before"])
            )
        print()
        print(_(language, "Drives:", "Laufwerke:"))
        for row in index.db.execute(
            "select label, kind, mount, identity, last_seen from volumes order by label"
        ):
            attached = bool(row[2]) and os.path.ismount(row[2])
            print(
                "  {mark} {label:<24} {kind:<12} {id}".format(
                    mark="*" if attached else " ",
                    label=(row[0] or "")[:24],
                    kind=_(language, "certain", "eindeutig")
                    if row[1] == "uuid"
                    else _(language, "guessed", "geraten"),
                    id=row[3][:36],
                )
            )
        print("  " + _(language, "* attached right now", "* gerade angeschlossen"))
        print()
        print(_(language, "Catalogs:", "Kataloge:"))
        schemas = {
            row[0]: row[1] for row in index.db.execute("select id, schema_version from catalogs")
        }
        listed = index.catalogs(include_superseded=args.all)
        # Only what is listed below: the file Lightroom leaves behind when it
        # upgrades a library is known as a copy, and is older by definition.
        if len({schemas[c.id] for c in listed if schemas.get(c.id)}) > 1:
            # Worth saying before somebody tries to merge them: a catalog is
            # upgraded when Lightroom first opens it, and one not opened since
            # stays where it was.
            print(
                _(
                    language,
                    "  ! not all of these were written by the same Lightroom version."
                    " Merging across versions is refused; open the older ones once"
                    " in Lightroom and read them in again.",
                    "  ! nicht alle wurden von derselben Lightroom-Version geschrieben."
                    " Über Versionen hinweg wird nicht zusammengeführt; die älteren"
                    " einmal in Lightroom öffnen und erneut einlesen.",
                )
            )
        for catalog in listed:
            mark = " " if catalog.superseded_by is None else "="
            print(
                "  {m} {n:<34} {i:>9} {ph}  {v:<16} {s:<9} {when}".format(
                    m=mark,
                    n=catalog.name[:34],
                    i=_n(catalog.images, language),
                    ph=_(language, "photos", "Fotos"),
                    v=catalog.volume_label[:16],
                    s=str(schemas.get(catalog.id) or "?")[:9],
                    when=catalog.last_read[:16].replace("T", "  "),
                )
            )
        if args.all:
            print("  " + _(language, "= a copy of another", "= Kopie eines anderen"))
    return OK


def _find(args, language: str) -> int:
    with _open(args) as index:
        if getattr(args, "group", "") or getattr(args, "ids", None):
            ids = selected_ids(index, args)
            hits = by_ids(index, ids)
            total = len(hits)
            if args.limit:
                hits = hits[: args.limit]
        else:
            criteria = resolved_filter(index, args)
            if criteria.is_empty:
                print(
                    _(
                        language,
                        "Give at least one criterion.",
                        "Bitte mindestens ein Kriterium angeben.",
                    )
                )
                return USAGE
            total = count(index, criteria._replace(limit=0))
            hits = search(index, criteria)
        if args.paths:
            for hit in hits:
                print(os.path.join(hit.folder, hit.file_name))
            return OK
        print(
            _(
                language,
                "{n} match(es); showing {s}.",
                "{n} Treffer, davon {s} gezeigt.",
            ).format(n=_n(total, language), s=len(hits))
        )
        print()
        for hit in hits:
            print(
                "  {mark} {f:<36} {c:<22} {t:<16} {v}".format(
                    mark=" " if hit.reachable else "!",
                    f=hit.file_name[:36],
                    c=hit.catalog[:22],
                    t=hit.capture_time[:16].replace("T", " "),
                    v=hit.volume[:16],
                )
            )
            if hit.keywords:
                print("      {k}".format(k=hit.keywords[:100]))
        if any(not hit.reachable for hit in hits):
            print()
            print(
                _(
                    language,
                    "! this one is not where the catalog says it is -- the drive "
                    "may be detached, or the library was moved without telling "
                    "Lightroom.",
                    "! dieser Treffer liegt nicht dort, wo der Katalog sagt — das "
                    "Laufwerk ist nicht angeschlossen, oder die Bibliothek wurde "
                    "verschoben, ohne es Lightroom zu sagen.",
                )
            )
    return OK


def _keywords(args, language: str) -> int:
    with _open(args) as index:
        if args.cameras:
            for name, number in cameras(index)[: args.limit or None]:
                print("  {n:<36} {c:>9}".format(n=name[:36], c=_n(number, language)))
            return OK
        rows = keywords(index, like=args.like, limit=args.limit)
        if not rows:
            print(_(language, "No keywords in the index.", "Keine Stichwörter im Index."))
            return OK
        for name, number in rows:
            print("  {n:<40} {c:>9}".format(n=name[:40], c=_n(number, language)))
    return OK


def _values(args, language: str) -> int:
    """What one field holds, counted under whatever else was asked for.

    The same answer the window puts behind its "…" buttons. Given no field it
    names them, because a list of choices is more use than an error.
    """
    if not args.field:
        print(
            _(language, "Which field? There is:", "Welches Feld? Es gibt:")
            + "\n  "
            + ", ".join(facet_fields)
        )
        return USAGE
    with _open(args) as index:
        criteria = resolved_filter(index, args)
        rows = facet_values(index, args.field, criteria, like=args.like, limit=args.limit)
        if not rows:
            print(_(language, "Nothing to choose from.", "Nichts zur Auswahl."))
            return OK
        for value in rows:
            shown = value.label or _(language, "(none)", "(keine)")
            print("  {v:<44} {c:>9}".format(v=shown[:44], c=_n(value.count, language)))
    return OK


#: How to have Lightroom compute AI masks again -- confirmed by Andreas on a
#: merged catalog, 19 September 2026. The window shows the same as a pop-up.
RECOMPUTE_STEPS = (
    "  Nothing is lost: Lightroom computes those masks again.\n"
    "  One photograph: Develop, Settings > Update AI Settings (Cmd+Opt+U / Ctrl+Alt+U).\n"
    "  All at once: Library, Grid (G); Catalog > All Photographs; Cmd+A;\n"
    "  Photo > Stacking > Expand All Stacks;\n"
    "  Photo > Develop Settings > Update AI Settings. Photographs that need\n"
    "  nothing are skipped.",
    "  Verloren ist nichts: Lightroom berechnet diese Masken neu.\n"
    "  Ein Foto: Entwickeln, Einstellungen > KI-Einstellungen aktualisieren "
    "(Cmd+Opt+U / Strg+Alt+U).\n"
    "  Alle auf einmal: Bibliothek, Rasteransicht (G); Katalog > Alle Fotos; Cmd+A;\n"
    "  Foto > Stapeln > Alle Stapel aufklappen;\n"
    "  Foto > Entwicklungseinstellungen > KI-Einstellungen aktualisieren. Fotos, die\n"
    "  nichts brauchen, werden übersprungen.",
)


def _say_merged(merged, language: str) -> None:
    print()
    print(
        _(
            language,
            "  {n} photograph(s) in {t}",
            "  {n} Foto(s) in {t}",
        ).format(n=_n(merged.photographs, language), t=merged.target.name)
    )
    for name, contributed in merged.contributed:
        print("    {n:<40} {c:>8}".format(n=name[:40], c=_n(contributed, language)))
    if merged.folded:
        print(
            _(
                language,
                "  {n} row(s) folded together: the same folder, keyword or collection"
                " in more than one library.",
                "  {n} Zeile(n) zusammengefaltet: derselbe Ordner, dasselbe Stichwort"
                " oder dieselbe Sammlung in mehreren Bibliotheken.",
            ).format(n=_n(merged.folded, language))
        )
    if merged.data_bytes:
        print(
            _(
                language,
                "  Masking data carried across: {m:.0f} MB, from {s}.",
                "  Mitgenommene Maskendaten: {m:.0f} MB, aus {s}.",
            ).format(m=merged.data_bytes / 1e6, s=merged.sources[0].name)
        )
    if merged.masks_left_behind:
        lost = [photo for photo in merged.masks_left_behind if photo.ai]
        print()
        print(
            _(
                language,
                "  Masking data that did not come along: {n} photograph(s) with an AI "
                "mask, {o} with a brush, gradient or radial mask (those live in the "
                "develop settings and did come across):",
                "  Nicht mitgekommene Maskendaten: {n} Foto(s) mit KI-Maske, {o} mit "
                "Pinsel-, Verlaufs- oder Radialmaske (die stecken in den "
                "Entwicklungseinstellungen und sind mitgekommen):",
            ).format(n=len(lost), o=len(merged.masks_left_behind) - len(lost))
        )
        for photo in merged.masks_left_behind[:20]:
            print(
                "    {m} {f:<34} {l}".format(
                    m="!" if photo.ai else " ", f=photo.file_name[:34], l=photo.library
                )
            )
        if len(merged.masks_left_behind) > 20:
            print("    …")
        if merged.masks_report is not None:
            print(
                _(
                    language,
                    "  The whole list is beside the catalog, in {p}.",
                    "  Die vollständige Liste liegt neben dem Katalog, in {p}.",
                ).format(p=merged.masks_report.name)
            )
        if lost:
            print()
            print(_(language, *RECOMPUTE_STEPS))
    print()
    print(
        _(
            language,
            "  Open it in Lightroom. Nothing here has touched your libraries.",
            "  In Lightroom öffnen. Deine Bibliotheken wurden dabei nicht angefasst.",
        )
    )


def _merge(args, language: str) -> int:
    sources = [Path(p).expanduser() for p in args.catalogs]
    if len(sources) < 2:
        print(
            _(
                language,
                "Name at least two catalogs to put together.",
                "Bitte mindestens zwei Kataloge zum Zusammenführen angeben.",
            )
        )
        return USAGE
    try:
        merged = merge_catalogs(
            sources,
            Path(args.to).expanduser(),
            progress=lambda message: print("    {m}".format(m=message), flush=True),
            with_data=not args.without_data,
            accept_mask_loss=args.accept_mask_loss,
        )
    except MergeError as exc:
        print(str(exc))
        if isinstance(exc, MaskLossRefused):
            print(
                _(
                    language,
                    "Add --accept-mask-loss to merge anyway, keeping {k}'s masks.",
                    "Mit --accept-mask-loss trotzdem zusammenführen; die Masken aus {k} bleiben.",
                ).format(k=exc.keeping.name)
            )
        return ERROR
    _say_merged(merged, language)
    return OK


def _duplicates(args, language: str) -> int:
    with _open(args) as index:
        if args.near:
            groups = near(index, limit=args.limit)
            print(
                _(
                    language,
                    "{n} group(s) of frames from the same camera in the same minute.",
                    "{n} Gruppe(n) Aufnahmen derselben Kamera in derselben Minute.",
                ).format(n=len(groups))
            )
        else:
            totals = summary(index)
            print(
                _(
                    language,
                    "{g} group(s) of identical files, {s} surplus copies, "
                    "{a} of them spanning libraries. {c} catalog(s) are copies.",
                    "{g} Gruppe(n) gleicher Dateien, {s} überzählige Kopien, "
                    "davon {a} über Bibliotheken hinweg. {c} Katalog(e) sind Kopien.",
                ).format(
                    g=_n(totals["groups"], language),
                    s=_n(totals["surplus"], language),
                    a=_n(totals["across_catalogs"], language),
                    c=totals["catalog_copies"],
                )
            )
            for name, _path, other, _note in catalog_copies(index):
                # Rendered here rather than read from the stored note: the note
                # was written in one language at scan time, and the reader may
                # want the other one.
                where = Path(other)
                print(
                    "  {n:<30} {d}".format(
                        n=name[:30],
                        d=_(language, "a copy of {o}", "Kopie von {o}").format(
                            o="{p}/{f}".format(p=where.parent.name, f=where.name) if other else "?"
                        ),
                    )
                )
            print()
            groups = identical(index, across_catalogs_only=args.across_catalogs, limit=args.limit)
        for group in groups:
            print("  {f}  ({n}x)".format(f=group.members[0].file_name[:48], n=len(group.members)))
            for member in group.members:
                print("      {c:<22} {f}".format(c=member.catalog[:22], f=member.folder[-60:]))
        print()
        print(
            _(
                language,
                "Nothing was changed. This is a report.",
                "Es wurde nichts verändert. Dies ist ein Bericht.",
            )
        )
    return OK


def _report_data_size(index, hits, args, language: str) -> None:
    """Say how big the blob directories are before copying them.

    Lightroom keeps a `.lrcat-data` directory beside each catalog, and it is
    routinely several times the size of the catalog. Copying it without a word
    turns a seven-photograph export into half a gigabyte.
    """
    from .subset import _directory_size, data_directory, selection_by_catalog

    total = 0
    for catalog_id in selection_by_catalog(index, [hit.photo_id for hit in hits]):
        row = index.db.execute(
            "select full_path from catalogs where id = ?", (catalog_id,)
        ).fetchone()
        if row is None:
            continue
        directory = data_directory(Path(row[0]))
        if directory.is_dir():
            total += _directory_size(directory)
    if not total:
        return
    if args.without_data:
        print(
            _(
                language,
                "  Skipping {s:.1f} GB of .lrcat-data. Lightroom keeps masking data "
                "there; the reduced catalogs will open without it but that work is "
                "not in them.",
                "  {s:.1f} GB .lrcat-data werden ausgelassen. Lightroom legt dort "
                "Maskendaten ab; die verkleinerten Kataloge öffnen auch ohne, aber "
                "diese Arbeit ist dann nicht darin.",
            ).format(s=total / 1e9)
        )
        return
    print(
        _(
            language,
            "  Including {s:.1f} GB of .lrcat-data, which Lightroom needs and which "
            "cannot be reduced. Use --without-data to leave it out.",
            "  Dazu {s:.1f} GB .lrcat-data, die Lightroom braucht und die sich nicht "
            "verkleinern lassen. Mit --without-data bleiben sie weg.",
        ).format(s=total / 1e9)
    )


#: Why a library contributed nothing, in one line. Keyed by what
#: ``subset.Planned.why`` says, so a reason added there cannot be dropped here
#: without a test noticing.
SKIPPED = {
    "unreachable": ("the drive is not attached", "das Laufwerk ist nicht angeschlossen"),
    "inside_the_target": (
        "it lives in the folder this export writes into",
        "sie liegt in dem Ordner, in den dieser Export schreibt",
    ),
}


def _name_previews(stores, size: int, language: str, removing: bool = False) -> None:
    """Lightroom's own folders beside what is in the way: said, not assumed."""
    if not stores:
        return
    print(
        _(
            language,
            "  Lightroom's previews for them ({m} MB) are removed too:"
            if removing
            else "  Lightroom's previews for them ({m} MB) stay, unless you add "
            "--overwrite-previews:",
            "  Lightrooms Vorschauen dazu ({m} MB) werden mit entfernt:"
            if removing
            else "  Lightrooms Vorschauen dazu ({m} MB) bleiben liegen, außer mit "
            "--overwrite-previews:",
        ).format(m=_n(max(1, round(size / 1e6)), language))
    )
    for store in stores:
        print("    {n}".format(n=store.name))


def _export(args, language: str) -> int:
    # A folder that merely holds *something* is no longer refused: what
    # matters is whether a name this export would write is already taken, and
    # that cannot be known until the selection is. See further down.
    target = Path(args.to).expanduser()
    with _open(args) as index:
        if getattr(args, "group", "") or getattr(args, "ids", None):
            ids = selected_ids(index, args)
            hits = by_ids(index, ids)
        else:
            criteria = resolved_filter(index, args)
            if criteria.is_empty:
                print(
                    _(
                        language,
                        "Give at least one criterion.",
                        "Bitte mindestens ein Kriterium angeben.",
                    )
                )
                return USAGE
            hits = search(index, criteria._replace(limit=0))
        if not hits:
            print(_(language, "Nothing matches.", "Nichts gefunden."))
            return OK
        libraries = sorted({hit.catalog for hit in hits})
        print(
            _(
                language,
                "{n} photograph(s) from {c} librar(ies):",
                "{n} Foto(s) aus {c} Bibliothek(en):",
            ).format(n=_n(len(hits), language), c=len(libraries))
        )
        for name in libraries:
            print("  {n}".format(n=name))
        print()
        print(
            _(
                language,
                "Each library is copied and the copy reduced to these photographs. "
                "The originals are only read.",
                "Jede Bibliothek wird kopiert und die Kopie auf diese Fotos verkleinert. "
                "Die Originale werden nur gelesen.",
            )
        )
        _report_data_size(index, hits, args, language)
        # What is already there under the names this export would take. A
        # folder that merely holds *something* is not this command's business;
        # a file it is about to write over is.
        photo_ids = [hit.photo_id for hit in hits]
        would_write = [
            step.target for step in planned(index, photo_ids, target, args.suffix) if step.reachable
        ]
        if args.merge_into:
            would_write.append(target / merged_file_name(args.merge_into))
        clashing = in_the_way(would_write)
        stores, size = previews_beside(clashing)
        if clashing and not args.overwrite:
            print()
            print(
                _(
                    language,
                    "{n} file(s) in {p} already carry the names this export would write:",
                    "{n} Datei(en) in {p} tragen bereits die Namen, die dieser Export "
                    "schreiben würde:",
                ).format(n=len(clashing), p=target)
            )
            for name in clashing:
                print("    {n}".format(n=name.name))
            _name_previews(stores, size, language)
            print(
                _(
                    language,
                    "Pass --overwrite to replace them, --to for another folder, or "
                    "--suffix / --merge-into for other names.",
                    "Mit --overwrite ersetzen, mit --to einen anderen Ordner wählen "
                    "oder mit --suffix / --merge-into andere Namen vergeben.",
                )
            )
            return ERROR
        busy = open_in_lightroom(clashing)
        if busy:
            print()
            print(
                _(
                    language,
                    "Open in Lightroom, so nothing was replaced: {n}. Close it there first. "
                    "If Lightroom is not running, the .lock file beside it is a leftover.",
                    "In Lightroom geöffnet, daher wurde nichts ersetzt: {n}. Bitte dort zuerst "
                    "schließen. Läuft Lightroom nicht, ist die .lock-Datei daneben ein "
                    "Überbleibsel.",
                ).format(n=", ".join(path.name for path in busy))
            )
            return ERROR
        if clashing:
            print()
            print(
                _(
                    language,
                    "Replacing {n} file(s) already there.",
                    "{n} bereits vorhandene Datei(en) werden ersetzt.",
                ).format(n=len(clashing))
            )
            _name_previews(stores, size, language, removing=args.overwrite_previews)
        if not args.yes:
            answer = input(_(language, "Go ahead? [y/N] ", "Fortfahren? [j/N] ")).strip().lower()
            if answer not in ("y", "yes", "j", "ja"):
                print(_(language, "Nothing was done.", "Es wurde nichts getan."))
                return OK
        try:
            results = build(
                index,
                photo_ids,
                target,
                progress=lambda message: print("    {m}".format(m=message), flush=True),
                with_data=not args.without_data,
                repoint=not args.no_relink,
                suffix=args.suffix,
                overwrite=args.overwrite,
                previews=args.overwrite_previews,
            )
        except SubsetError as exc:
            print(str(exc))
            return ERROR

    print()
    for result in results:
        if not result.written:
            print(
                "  {s} {n}: {w}".format(
                    s=_(language, "skipped", "übersprungen"),
                    n=result.source.name,
                    w=_(language, *SKIPPED[result.skipped]),
                )
            )
            continue
        for was, now in result.relinked:
            print(
                _(
                    language,
                    "  Photographs are not at {w} any more; pointed at {n}",
                    "  Die Fotos liegen nicht mehr unter {w}; verwiesen auf {n}",
                ).format(w=was, n=now)
            )
        print(
            "  {n:<34} {k} {of} {t}  ({a:.1f} MB{d})".format(
                n=result.target.name[:34],
                k=_n(result.kept, language),
                of=_(language, "of", "von"),
                t=_n(result.kept + result.removed, language),
                a=result.bytes_after / 1e6,
                # The catalog is the small half; saying only its size when half
                # a gigabyte of blobs went with it is a number that misleads.
                d=" + {b:.1f} GB .lrcat-data".format(b=result.data_bytes / 1e9)
                if result.data_bytes
                else "",
            )
        )
    made = [result.target for result in results if result.written]
    if not args.merge_into:
        print()
        print(
            _(
                language,
                "Open each in Lightroom, then use File > Import from Another Catalog "
                "to merge them into the catalog you want. Or run this again with "
                "--merge-into NAME and get one catalog instead of several.",
                "Jeden in Lightroom öffnen und über Datei > Aus anderem Katalog "
                "importieren in den gewünschten Katalog zusammenführen. Oder erneut "
                "mit --merge-into NAME aufrufen und einen einzigen Katalog erhalten.",
            )
        )
        return OK

    if len(made) < 2:
        # One library in, one catalog out: there is nothing to put together,
        # and saying so beats writing a second identical file.
        print()
        print(
            _(
                language,
                "Only one library was exported, so there is nothing to merge.",
                "Es wurde nur eine Bibliothek exportiert, da gibt es nichts zusammenzuführen.",
            )
        )
        return OK

    name = merged_file_name(args.merge_into)
    print()
    print(_(language, "Putting them together:", "Zusammenführen:"))
    try:
        if args.overwrite:
            clear_the_way(target / name, previews=args.overwrite_previews)
        merged = merge_catalogs(
            made,
            target / name,
            progress=lambda message: print("    {m}".format(m=message), flush=True),
            with_data=not args.without_data,
            accept_mask_loss=args.accept_mask_loss,
        )
    except (MergeError, SubsetError) as exc:
        # The reduced copies are still there and still usable the old way, so
        # this is a disappointment rather than a failure.
        print(str(exc))
        if isinstance(exc, MaskLossRefused):
            print(
                _(
                    language,
                    "Run it again with --accept-mask-loss to merge anyway: {k}'s masks "
                    "come along, and Lightroom computes the others again (Update AI "
                    "Settings, Cmd+Opt+U).",
                    "Mit --accept-mask-loss erneut aufrufen, um trotzdem "
                    "zusammenzuführen: Die Masken aus {k} kommen mit, die übrigen "
                    "berechnet Lightroom neu (KI-Einstellungen aktualisieren, "
                    "Cmd+Opt+U).",
                ).format(k=exc.keeping.name)
            )
        print(
            _(
                language,
                "The reduced catalogs above are untouched and can still be imported one by one.",
                "Die verkleinerten Kataloge oben sind unberührt und lassen sich weiter "
                "einzeln importieren.",
            )
        )
        return ERROR
    _say_merged(merged, language)
    return OK


def _print_hits(hits, language: str) -> None:
    """The one-line-per-photo listing ``find``, ``group-show`` and friends share."""
    for hit in hits:
        print(
            "  {mark} {f:<36} {c:<22} {t:<16} {v}".format(
                mark=" " if hit.reachable else "!",
                f=hit.file_name[:36],
                c=hit.catalog[:22],
                t=hit.capture_time[:16].replace("T", " "),
                v=hit.volume[:16],
            )
        )


def _mark(args, language: str) -> int:
    with _open(args) as index:
        ids = selected_ids(index, args)
        if not ids:
            print(_(language, "Nothing selected.", "Nichts ausgewählt."))
            return USAGE
        added = mark(index, ids, args.label)
        index.db.commit()
    print(
        _(
            language,
            "{n} of {t} photograph(s) newly labelled {l!r}.",
            "{n} von {t} Foto(s) neu mit {l!r} markiert.",
        ).format(n=added, t=len(ids), l=args.label)
    )
    return OK


def _unmark(args, language: str) -> int:
    with _open(args) as index:
        ids = selected_ids(index, args)
        if not ids:
            print(_(language, "Nothing selected.", "Nichts ausgewählt."))
            return USAGE
        removed = unmark(index, ids, args.label)
        index.db.commit()
    print(
        _(
            language,
            "{n} label(s) {l!r} removed.",
            "{n} Markierung(en) {l!r} entfernt.",
        ).format(n=removed, l=args.label)
    )
    return OK


def _marks(args, language: str) -> int:
    with _open(args) as index:
        rows = labels(index)
    if not rows:
        print(_(language, "Nothing is marked yet.", "Es ist noch nichts markiert."))
        return OK
    for label, number in rows:
        print("  {l:<24} {n:>9}".format(l=label[:24], n=_n(number, language)))
    return OK


def _set_save(args, language: str) -> int:
    with _open(args) as index:
        criteria = filter_from(args)
        if criteria.is_empty:
            print(
                _(
                    language,
                    "Give at least one criterion to save.",
                    "Bitte mindestens ein Kriterium zum Speichern angeben.",
                )
            )
            return USAGE
        save_filter_set(index, args.name, criteria, overwrite=args.overwrite)
        index.db.commit()
    print(_(language, "Saved as {n!r}.", "Als {n!r} gespeichert.").format(n=args.name))
    return OK


def _set_list(args, language: str) -> int:
    with _open(args) as index:
        rows = list_filter_sets(index)
    if not rows:
        print(_(language, "No filter sets saved yet.", "Noch keine Filter-Sets gespeichert."))
        return OK
    for saved in rows:
        print("  {n:<24} {u}".format(n=saved.name[:24], u=saved.updated[:16].replace("T", " ")))
    return OK


def _set_delete(args, language: str) -> int:
    with _open(args) as index:
        delete_filter_set(index, args.name)
        index.db.commit()
    print(_(language, "Forgotten: {n!r}.", "Vergessen: {n!r}.").format(n=args.name))
    return OK


def _group_add(args, language: str) -> int:
    with _open(args) as index:
        ids = selected_ids(index, args)
        if not ids:
            print(_(language, "Nothing selected.", "Nichts ausgewählt."))
            return USAGE
        added = add_to_group(index, args.name, ids)
        index.db.commit()
    print(
        _(
            language,
            "{n} of {t} photograph(s) newly in {g!r}.",
            "{n} von {t} Foto(s) neu in {g!r}.",
        ).format(n=added, t=len(ids), g=args.name)
    )
    return OK


def _group_remove(args, language: str) -> int:
    with _open(args) as index:
        ids = selected_ids(index, args)
        if not ids:
            print(_(language, "Nothing selected.", "Nichts ausgewählt."))
            return USAGE
        removed = remove_from_group(index, args.name, ids)
        index.db.commit()
    print(
        _(language, "{n} removed from {g!r}.", "{n} aus {g!r} entfernt.").format(
            n=removed, g=args.name
        )
    )
    return OK


def _group_list(args, language: str) -> int:
    with _open(args) as index:
        rows = list_groups(index)
    if not rows:
        print(_(language, "No groups yet.", "Noch keine Gruppen."))
        return OK
    for group in rows:
        print(
            "  {n:<24} {c:>9} {ph}".format(
                n=group.name[:24],
                c=_n(group.photos, language),
                ph=_(language, "photos", "Fotos"),
            )
        )
    return OK


def _group_show(args, language: str) -> int:
    with _open(args) as index:
        ids = group_members(index, args.name)
        hits = by_ids(index, ids)
    print(
        _(language, "{n} photograph(s) in {g!r}:", "{n} Foto(s) in {g!r}:").format(
            n=len(hits), g=args.name
        )
    )
    _print_hits(hits, language)
    return OK


def _group_delete(args, language: str) -> int:
    with _open(args) as index:
        delete_group(index, args.name)
        index.db.commit()
    print(_(language, "Forgotten: {n!r}.", "Vergessen: {n!r}.").format(n=args.name))
    return OK


def _gui(args, language: str) -> int:
    """Open the window, explaining rather than failing if Qt is absent."""
    try:
        from .gui.app import run
    except ImportError:
        print(
            _(
                language,
                "The window needs the graphical extra:\n  pip install 'lr-companion-suite[gui]'",
                "Das Fenster braucht das grafische Extra:\n  pip install 'lr-companion-suite[gui]'",
            )
        )
        return ERROR
    return run(["lrms"] + (["--lang=de"] if language == "de" else []), index_path=args.index or "")


def _tui(args, language: str) -> int:
    """Open the terminal interface, explaining rather than failing if Textual is absent."""
    try:
        from .tui.app import run_tui
    except ImportError:
        print(
            _(
                language,
                "The terminal interface needs the tui extra:\n"
                "  pip install 'lr-companion-suite[tui]'",
                "Die Terminaloberfläche braucht das tui-Extra:\n"
                "  pip install 'lr-companion-suite[tui]'",
            )
        )
        return ERROR
    return run_tui(index_path=args.index or "", language=language)


def _location(args, language: str) -> int:
    """Say where the index is, or keep it somewhere else. Deletes nothing."""
    before = default_index_path()
    if args.copy_to:
        location.copy_to(before, Path(args.copy_to))
    elif args.use:
        location.use(Path(args.use))
    elif args.standard:
        location.use_standard()
    now_at = default_index_path()
    print(_(language, "Index: {p}", "Index: {p}").format(p=now_at))
    if now_at == standard_index_path():
        print(_(language, "  the standard place", "  der Standardort"))
    if now_at.is_file():
        found = location.inspect(now_at)
        print(
            _(
                language,
                "  {c} libraries, {p} photographs, last read {d}",
                "  {c} Bibliotheken, {p} Fotos, zuletzt gelesen {d}",
            ).format(
                c=found.catalogs,
                p=_n(found.photos, language),
                d=found.last_read[:16].replace("T", " ") or "–",
            )
        )
    else:
        print(_(language, "  not there right now", "  zurzeit nicht vorhanden"))
    if now_at != before and before.is_file():
        print(
            _(
                language,
                "  The index at {p} was left where it is and is no longer used.",
                "  Der Index unter {p} bleibt liegen und wird nicht mehr benutzt.",
            ).format(p=before)
        )
    return OK


def _drives(args, language: str) -> int:
    """What the drives attached right now mean for the index."""
    from .drives import mend, survey

    with Index.open(args.index or None, create=False) as index:
        found = survey(index)
        print()
        for volume in found.known:
            print(
                "  + {l:<24} {m}".format(l=volume.label[:24], m=volume.mount)
                + ("" if volume.is_certain else _(language, "   (no id)", "   (ohne ID)"))
            )
        for change in found.moved:
            print(
                "  ~ {l:<24} {m}".format(l=change.now.label[:24], m=change.now.mount)
                + _(language, "   was: ", "   vorher: ")
                + "{l} {m}".format(l=change.known.label, m=change.known.mount or "?")
            )
        for volume in found.unknown:
            print(
                "  ? {l:<24} {m}".format(l=volume.label[:24], m=volume.mount)
                + _(language, "   not read in yet", "   noch nicht eingelesen")
            )
        for row in found.absent:
            print(
                "  - {l:<24} {s}".format(
                    l=(row.label or row.identity)[:24],
                    s=_(language, "not attached", "nicht angeschlossen"),
                )
                + _(language, ", last seen {d}", ", zuletzt gesehen {d}").format(
                    d=(row.last_seen or "?")[:10]
                )
            )
        if not (found.known or found.moved or found.unknown or found.absent):
            print(_(language, "  No drives found.", "  Keine Laufwerke gefunden."))
        print()

        if found.moved and args.mend:
            corrected = mend(index, found.moved)
            print(
                _(
                    language,
                    "{n} librar(ies) found again where the drive actually is.",
                    "{n} Bibliothek(en) dort wiedergefunden, wo das Laufwerk wirklich ist.",
                ).format(n=corrected)
            )
        elif found.moved:
            print(
                _(
                    language,
                    "A drive came back somewhere else. Run 'lrms drives --mend' and the "
                    "libraries on it are found again without reading anything.",
                    "Ein Laufwerk ist an anderer Stelle zurück. „lrms drives --mend“ "
                    "findet die Bibliotheken darauf wieder, ohne etwas einzulesen.",
                )
            )
        if found.unknown:
            print(
                _(
                    language,
                    "A drive the index has never read: 'lrms scan {m}'.",
                    "Ein vom Index nie gelesenes Laufwerk: „lrms scan {m}“.",
                ).format(m=found.unknown[0].mount)
            )
    return OK


def _forget(args, language: str) -> int:
    """Take libraries out of the index. Their files are never touched.

    An index that can take a library in but not let it go turns every mistake
    into a permanent one -- and an export folder read in by accident is a
    mistake that shows up as every photograph being found twice.
    """
    from .scan import exports_in_the_index, forget

    with Index.open(args.index or None, create=False) as index:
        if args.exports:
            chosen = exports_in_the_index(index)
        else:
            wanted = set(args.names)
            if not wanted:
                print(
                    _(
                        language,
                        "Name a library, or use --exports.",
                        "Bitte eine Bibliothek nennen oder --exports benutzen.",
                    )
                )
                return USAGE
            chosen = [c for c in index.catalogs(include_superseded=True) if c.name in wanted]
            missing = wanted - {c.name for c in chosen}
            if missing:
                print(
                    _(language, "Not in the index: {n}", "Nicht im Index: {n}").format(
                        n=", ".join(sorted(missing))
                    )
                )
                return ERROR
        if not chosen:
            print(_(language, "Nothing to forget.", "Nichts zu vergessen."))
            return OK
        print(
            _(
                language,
                "{n} librar(ies) would be taken out of the index:",
                "{n} Bibliothek(en) würden aus dem Index entfernt:",
            ).format(n=len(chosen))
        )
        for catalog in chosen:
            print("  {n:<30} {p}".format(n=catalog.name[:30], p=catalog.full_path))
        print(
            _(
                language,
                "No file is touched. Reading them in again brings them back.",
                "Es wird keine Datei angefasst. Erneutes Einlesen holt sie zurück.",
            )
        )
        if not args.yes:
            answer = input(_(language, "Go ahead? [y/N] ", "Fortfahren? [j/N] ")).strip().lower()
            if answer not in ("y", "yes", "j", "ja"):
                print(_(language, "Nothing was done.", "Es wurde nichts getan."))
                return OK
        gone = forget(index, chosen)
    print(_(language, "{n} removed.", "{n} entfernt.").format(n=gone))
    return OK


HANDLERS = {
    "gui": _gui,
    "tui": _tui,
    "scan": _scan,
    "status": _status,
    "location": _location,
    "drives": _drives,
    "forget": _forget,
    "find": _find,
    "keywords": _keywords,
    "refresh": _refresh,
    "rebuild": _rebuild,
    "values": _values,
    "duplicates": _duplicates,
    "merge": _merge,
    "export": _export,
    "mark": _mark,
    "unmark": _unmark,
    "marks": _marks,
    "set-save": _set_save,
    "set-list": _set_list,
    "set-delete": _set_delete,
    "group-add": _group_add,
    "group-remove": _group_remove,
    "group-list": _group_list,
    "group-show": _group_show,
    "group-delete": _group_delete,
}
