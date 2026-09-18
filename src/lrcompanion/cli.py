"""Command line front end.

    lrfc info      CATALOG                 summarise a catalog
    lrfc folders   CATALOG                 list the folder tree
    lrfc plan      CATALOG --structure ... show what would happen (read only)
    lrfc apply     CATALOG --structure ... actually do it
    lrfc undo      JOURNAL                 reverse a completed run
    lrfc profiles / tokens / presets       help surfaces
    lrfc tui       [CATALOG]               start the interactive interface

Every command accepts ``--debug`` and ``--lang {en,de}``. Nothing is ever
written unless the command is ``apply`` (or ``undo``).
"""

from __future__ import annotations

import argparse
import sys
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional, Sequence

from .catalog.db import CatalogError, open_catalog
from .catalog.reader import CatalogReader
from .config import (
    CONFLICT_MODES,
    DATE_SOURCES,
    MISSING_DATE_MODES,
    PLACEMENT_MODES,
    ConfigError,
    Settings,
    default_report_dir,
    export_profile,
    import_profile,
    list_profiles,
    profiles_dir,
)
from .executor import ExecutionError, execute, undo
from .folders import (
    DATED_FOLDER_ACTIONS,
    MISMATCH_ACTIONS,
    RULE_KEYWORDS,
    SUBFOLDER_ACTIONS,
    FolderCase,
    FolderRuleError,
    parse_rules,
)
from .folders import (
    label as action_label,
)
from .journal import JOURNAL_SUFFIX
from .logging_setup import get_logger, setup_logging, step
from .planner import PlanError, build_plan
from .preferences import language as preferred_language
from .report import (
    render_info,
    render_plan,
    render_plan_csv,
    render_plan_json,
    render_preflight,
    render_presets,
    render_result,
    render_tokens,
    write_plan_files,
)
from .resume import NEEDS_RECORD, NEEDS_UNDO, inspect, remove_created_directories, revert_files
from .rules import RuleError, parse_structure
from .runs import directory_of, history, journal_of, runs_directory
from .safety import preflight
from .version import REVISION, long_banner

log = get_logger("cli")

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_USAGE = 2
EXIT_PREFLIGHT = 3
EXIT_VERIFY = 4
EXIT_ABORTED = 5


# ---------------------------------------------------------------------------
# Argument parsing
# ---------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="lrfc",
        description="LR-FolderCraft {r} -- reorganise Lightroom Classic folders "
        "without losing the catalog connection.".format(r=REVISION),
        epilog="Run 'lrfc presets' and 'lrfc tokens' to see the available "
        "structures and template placeholders.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--version", action="version", version=long_banner())
    _add_global_flags(parser)

    sub = parser.add_subparsers(dest="command", metavar="COMMAND")

    p_info = sub.add_parser("info", help="summarise a catalog (read only)")
    p_info.add_argument("catalog", help="path to the .lrcat file")
    _add_global_flags(p_info)
    _add_catalog_flags(p_info)

    p_folders = sub.add_parser("folders", help="list the catalog folder tree")
    p_folders.add_argument("catalog")
    p_folders.add_argument(
        "--counts", action="store_true", help="include the file count per folder"
    )
    _add_global_flags(p_folders)
    _add_catalog_flags(p_folders)

    p_plan = sub.add_parser("plan", help="show what a run would do (read only)")
    p_plan.add_argument("catalog")
    _add_plan_flags(p_plan)
    _add_global_flags(p_plan)
    _add_catalog_flags(p_plan)
    p_plan.add_argument("--json", action="store_true", help="print the plan as JSON")
    p_plan.add_argument("--csv", action="store_true", help="print the plan as CSV")
    p_plan.add_argument("--out", metavar="DIR", help="also write plan.json and plan.csv into DIR")
    p_plan.add_argument("--all", action="store_true", help="do not truncate the folder listing")

    p_apply = sub.add_parser("apply", help="move the files and update the catalog")
    p_apply.add_argument("catalog")
    _add_plan_flags(p_apply)
    _add_global_flags(p_apply)
    _add_catalog_flags(p_apply)
    p_apply.add_argument("-y", "--yes", action="store_true", help="do not ask for confirmation")
    p_apply.add_argument(
        "--no-backup",
        action="store_true",
        help="skip the catalog backup (strongly discouraged)",
    )
    p_apply.add_argument("--no-verify", action="store_true", help="skip the post-run verification")
    p_apply.add_argument(
        "--keep-empty-folders",
        action="store_true",
        help="keep folder entries that fall empty",
    )
    p_apply.add_argument("--out", metavar="DIR", help="write the plan and result into DIR")

    p_undo = sub.add_parser("undo", help="reverse a run using its journal")
    p_undo.add_argument("journal", help="path to a *{s} file".format(s=JOURNAL_SUFFIX))
    p_undo.add_argument("--catalog-backup", help="explicit catalog backup to restore")
    p_undo.add_argument("-y", "--yes", action="store_true")
    p_undo.add_argument(
        "--force",
        action="store_true",
        help="undo a run that is already recorded as undone -- almost never right",
    )
    _add_global_flags(p_undo)

    p_resume = sub.add_parser("resume", help="finish a run that was cut short")
    p_resume.add_argument("journal", help="path to the interrupted run's journal")
    p_resume.add_argument("-y", "--yes", action="store_true")
    _add_global_flags(p_resume)

    p_history = sub.add_parser("history", help="list the runs recorded beside a catalog")
    p_history.add_argument("catalog", help="path to the .lrcat file")
    _add_global_flags(p_history)

    p_profiles = sub.add_parser("profiles", help="list, export or import saved profiles")
    p_profiles.add_argument(
        "--export",
        metavar="NAME",
        default="",
        help="write this profile to a file, to hand to somebody else",
    )
    p_profiles.add_argument(
        "--import",
        dest="import_from",
        metavar="FILE",
        default="",
        help="read a profile from a file somebody handed you",
    )
    p_profiles.add_argument(
        "--as",
        dest="saved_as",
        metavar="NAME",
        default="",
        help="the name to save an imported profile under (default: the file's own)",
    )
    p_profiles.add_argument("--to", metavar="FILE", default="", help="where an export goes")
    p_profiles.add_argument("--force", action="store_true", help="replace a profile of that name")
    _add_global_flags(p_profiles)

    p_tokens = sub.add_parser("tokens", help="list template placeholders")
    _add_global_flags(p_tokens)

    p_presets = sub.add_parser("presets", help="list ready made structures")
    _add_global_flags(p_presets)

    # The index is a world of its own -- its subcommands, its flags and its
    # store. It hangs off here and lives in its own package, which is also what
    # keeps it out of the folder tool: a test checks that nothing on the path
    # that moves photographs imports it.
    from .metasearch.cli import add_parser as add_index_parser

    add_index_parser(sub, _add_global_flags)

    p_tui = sub.add_parser("tui", help="start the interactive interface")
    p_tui.add_argument("catalog", nargs="?", help="optional catalog to preload")
    _add_global_flags(p_tui)

    p_gui = sub.add_parser("gui", help="start the graphical interface")
    p_gui.add_argument("catalog", nargs="?", help="optional catalog to preload")
    _add_global_flags(p_gui)

    return parser


#: What each global flag means when it is given nowhere. They cannot be normal
#: argparse defaults: every sub-parser declares the same flags, and a sub-parser
#: default overwrites what the top level already parsed -- so `lrfc --lang de
#: plan X` silently lost its language, and `lrfc --debug plan X` its debug mode.
#: With SUPPRESS the attribute is set only where the flag actually appears.
GLOBAL_FLAG_DEFAULTS = {
    "debug": False,
    "verbose": False,
    "quiet": False,
    "lang": None,
    "log_file": None,
    "log_dir": None,
}


def _add_global_flags(parser: argparse.ArgumentParser) -> None:
    group = parser.add_argument_group("general")
    group.add_argument(
        "--debug",
        action="store_true",
        default=argparse.SUPPRESS,
        help="verbose logging with source locations",
    )
    group.add_argument(
        "--verbose",
        action="store_true",
        default=argparse.SUPPRESS,
        help="show progress messages on the console",
    )
    group.add_argument(
        "--quiet",
        action="store_true",
        default=argparse.SUPPRESS,
        help="console output only for errors",
    )
    group.add_argument(
        "--lang",
        choices=("en", "de"),
        default=argparse.SUPPRESS,
        help="output language",
    )
    group.add_argument(
        "--log-file",
        metavar="PATH",
        default=argparse.SUPPRESS,
        help="explicit log file path",
    )
    group.add_argument(
        "--log-dir",
        metavar="DIR",
        default=argparse.SUPPRESS,
        help="directory for the auto-named log file",
    )


def _add_catalog_flags(parser: argparse.ArgumentParser) -> None:
    group = parser.add_argument_group("catalog access")
    group.add_argument(
        "--allow-unsupported-catalog",
        action="store_true",
        help="accept a catalog schema version outside the tested range",
    )
    group.add_argument(
        "--ignore-lock",
        action="store_true",
        help="proceed even though Lightroom seems to have the catalog open",
    )


def _add_plan_flags(parser: argparse.ArgumentParser) -> None:
    group = parser.add_argument_group("structure")
    group.add_argument(
        "-s",
        "--structure",
        help="preset name (see 'lrfc presets') or a template such as "
        "'{camera_slug}/{yyyy}-{mm}-{dd}'",
    )
    group.add_argument("--profile", help="load a saved profile as the basis")
    group.add_argument("--config", help="load settings from a JSON file")
    group.add_argument("--save-profile", metavar="NAME", help="store these settings as a profile")
    group.add_argument(
        "--placement",
        choices=PLACEMENT_MODES,
        help="in-place: create folders below the current folder (default); "
        "new-tree: build a fresh tree at --target-root",
    )
    group.add_argument("--target-root", metavar="DIR", help="target tree for --placement new-tree")
    group.add_argument(
        "--anchor-folder", type=int, metavar="ID", help="explicit catalog folder id to build below"
    )

    selection = parser.add_argument_group("selection")
    selection.add_argument("--root-folder", type=int, metavar="ID", help="limit to one root folder")
    selection.add_argument(
        "--folder",
        type=int,
        action="append",
        metavar="ID",
        help="limit to a catalog folder id (repeatable)",
    )
    selection.add_argument(
        "--include-ext", action="append", metavar="EXT", help="only these extensions (repeatable)"
    )
    selection.add_argument(
        "--exclude-ext", action="append", metavar="EXT", help="skip these extensions (repeatable)"
    )

    existing = parser.add_argument_group("existing folder structure")
    existing.add_argument(
        "--subfolder-action",
        choices=SUBFOLDER_ACTIONS,
        help="what to do with a subfolder that has no date in its name, e.g. "
        "'Urlaub' (default: consolidate)",
    )
    existing.add_argument(
        "--dated-folder-action",
        choices=DATED_FOLDER_ACTIONS,
        help="what to do with a folder whose name starts with a date, e.g. "
        "'2019-04-15 Ostern in Tirol' (default: keep)",
    )
    existing.add_argument(
        "--mismatch-action",
        choices=MISMATCH_ACTIONS,
        help="what to do with a photo in a kept dated folder whose capture date "
        "does not match the folder name (default: move-out)",
    )
    existing.add_argument(
        "--rule",
        action="append",
        metavar="PATTERN=ACTION",
        help="ordered folder rule, repeatable, first match wins, e.g. "
        "--rule '_extern=leave' --rule 'dated+label=resort' --rule '*=sort-inside'. "
        "PATTERN is a path glob (matching the folder and everything below it) or "
        "one of: " + ", ".join(RULE_KEYWORDS) + ". Beats the defaults above and "
        "answers for whole classes of folders at once.",
    )
    existing.add_argument(
        "--folder-action",
        action="append",
        metavar="ID=ACTION",
        help="decide one catalog folder explicitly, repeatable, e.g. "
        "--folder-action 4711=sort-inside. Beats the defaults above.",
    )
    existing.add_argument(
        "-i",
        "--interactive",
        action="store_true",
        help="ask about every folder that could reasonably go either way",
    )

    behaviour = parser.add_argument_group("behaviour")
    behaviour.add_argument(
        "--cumulative-dates",
        action="store_true",
        help="repeat the coarser date parts in every date level, so "
        "'{yyyy}/{mm}/{dd}' gives 2019/2019-01/2019-01-03 instead of "
        "2019/01/03 -- every folder name then says the whole date",
    )
    behaviour.add_argument(
        "--collect-orphans",
        action="store_true",
        help="sweep files that are on disk but not in the catalog into one "
        "folder below each source root (nothing is deleted, and undo puts "
        "them back)",
    )
    behaviour.add_argument(
        "--orphan-folder",
        metavar="NAME",
        help="name of that folder (default: _not-in-catalog)",
    )
    behaviour.add_argument(
        "--no-move-log",
        action="store_true",
        help="do not write the human readable record of the run beside the library",
    )
    behaviour.add_argument(
        "--move-log-dir",
        metavar="DIR",
        help="write that record here instead of beside the .lrcat file",
    )
    behaviour.add_argument(
        "--date-source",
        action="append",
        choices=DATE_SOURCES,
        help="timestamp priority, repeatable (default: capture, "
        "exif-fields). Add file-mtime only if you accept "
        "the file date as a stand-in for the capture date.",
    )
    behaviour.add_argument(
        "--on-missing-date",
        choices=MISSING_DATE_MODES,
        help="what to do without a capture date (default: unsorted)",
    )
    behaviour.add_argument(
        "--unsorted-folder",
        metavar="NAME",
        help="folder name for undated files (default: _unsorted)",
    )
    behaviour.add_argument(
        "--conflict", choices=CONFLICT_MODES, help="name collision handling (default: rename)"
    )
    behaviour.add_argument(
        "--no-sidecars", action="store_true", help="do not move XMP and other sidecar files"
    )
    behaviour.add_argument("--ascii", action="store_true", help="fold folder names to plain ASCII")


# ---------------------------------------------------------------------------
# Settings assembly
# ---------------------------------------------------------------------------


def settings_from_args(args: argparse.Namespace) -> Settings:
    """Build a :class:`Settings` from profile, config file and flags."""
    if getattr(args, "config", None):
        settings = Settings.load_file(args.config)
    elif getattr(args, "profile", None):
        settings = Settings.load_profile(args.profile)
    else:
        settings = Settings()

    settings.catalog = str(Path(args.catalog).expanduser())
    if getattr(args, "structure", None):
        settings.structure = parse_structure(args.structure)
    if getattr(args, "placement", None):
        settings.placement = args.placement
    if getattr(args, "target_root", None):
        settings.target_root = str(Path(args.target_root).expanduser())
        if not getattr(args, "placement", None):
            settings.placement = "new-tree"
    if getattr(args, "anchor_folder", None) is not None:
        settings.anchor_folder_id = args.anchor_folder
    if getattr(args, "root_folder", None) is not None:
        settings.root_folder_id = args.root_folder
    if getattr(args, "folder", None):
        settings.folder_ids = tuple(args.folder)
    if getattr(args, "include_ext", None):
        settings.include_extensions = tuple(args.include_ext)
    if getattr(args, "exclude_ext", None):
        settings.exclude_extensions = tuple(args.exclude_ext)
    if getattr(args, "date_source", None):
        settings.date_source = tuple(args.date_source)
    if getattr(args, "on_missing_date", None):
        settings.on_missing_date = args.on_missing_date
    if getattr(args, "unsorted_folder", None):
        settings.unsorted_folder = args.unsorted_folder
    if getattr(args, "conflict", None):
        settings.conflict = args.conflict
    if getattr(args, "subfolder_action", None):
        settings.subfolder_action = args.subfolder_action
    if getattr(args, "dated_folder_action", None):
        settings.dated_folder_action = args.dated_folder_action
    if getattr(args, "mismatch_action", None):
        settings.mismatch_action = args.mismatch_action
    if getattr(args, "rule", None):
        try:
            parse_rules(args.rule)
        except FolderRuleError as error:
            raise ConfigError(str(error)) from error
        settings.folder_rules = tuple(args.rule)
    if getattr(args, "folder_action", None):
        for entry in args.folder_action:
            folder_id, _, action = entry.partition("=")
            if not action:
                raise ConfigError("--folder-action expects ID=ACTION, got {e!r}".format(e=entry))
            try:
                settings.folder_actions[int(folder_id)] = action
            except ValueError:
                raise ConfigError(
                    "--folder-action folder id must be a number, got {f!r}".format(f=folder_id)
                ) from None
    if getattr(args, "interactive", False):
        settings.interactive_folders = True
    if getattr(args, "cumulative_dates", False):
        settings.cumulative_dates = True
    if getattr(args, "collect_orphans", False):
        settings.collect_orphans = True
    if getattr(args, "orphan_folder", None):
        settings.orphan_folder = args.orphan_folder
    if getattr(args, "no_move_log", False):
        settings.move_log = False
    if getattr(args, "move_log_dir", None):
        settings.move_log_dir = args.move_log_dir
    if getattr(args, "no_sidecars", False):
        settings.move_sidecars = False
    if getattr(args, "ascii", False):
        settings.ascii_only = True
    if getattr(args, "lang", None):
        settings.language = args.lang
    if getattr(args, "no_backup", False):
        settings.backup_catalog = False
    if getattr(args, "no_verify", False):
        settings.verify_after = False
    if getattr(args, "keep_empty_folders", False):
        settings.prune_empty_folders = False
    settings.allow_unsupported_catalog = bool(getattr(args, "allow_unsupported_catalog", False))
    settings.ignore_lock = bool(getattr(args, "ignore_lock", False))
    settings.__post_init__()
    return settings


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------


def cmd_info(args: argparse.Namespace) -> int:
    language = preferred_language(args.lang)
    with open_catalog(
        args.catalog,
        allow_unsupported=args.allow_unsupported_catalog,
        ignore_lock=args.ignore_lock,
    ) as conn:
        print(render_info(CatalogReader(conn).info(), language))
    return EXIT_OK


def cmd_folders(args: argparse.Namespace) -> int:
    with open_catalog(
        args.catalog,
        allow_unsupported=args.allow_unsupported_catalog,
        ignore_lock=args.ignore_lock,
    ) as conn:
        reader = CatalogReader(conn)
        counts = reader.folder_file_counts() if args.counts else {}
        for root in reader.root_folders():
            print("[{i}] {p}".format(i=root.id_local, p=root.absolute_path))
            for folder in reader.folders(root.id_local):
                indent = "    " * (folder.depth + 1)
                label = folder.name or "."
                suffix = (
                    "  ({n:,} files)".format(n=counts.get(folder.id_local, 0))
                    if args.counts
                    else ""
                )
                print("{i}[{d}] {l}{s}".format(i=indent, d=folder.id_local, l=label, s=suffix))
    return EXIT_OK


def cmd_plan(args: argparse.Namespace) -> int:
    settings = settings_from_args(args)
    settings.dry_run = True
    language = settings.language
    decide = _folder_prompt(language) if settings.interactive_folders else None
    with open_catalog(
        settings.catalog,
        allow_unsupported=settings.allow_unsupported_catalog,
        ignore_lock=settings.ignore_lock,
    ) as conn:
        plan = build_plan(CatalogReader(conn), settings, decide=decide)

    if args.json:
        print(render_plan_json(plan))
    elif args.csv:
        print(render_plan_csv(plan))
    else:
        print(render_plan(plan, language, show_all=args.all))
        print()
        print(render_preflight(preflight(plan), language))

    if args.out:
        paths = write_plan_files(plan, Path(args.out).expanduser(), _stamp("plan"))
        print("\nWritten: " + ", ".join(str(p) for p in paths))
    if args.save_profile:
        print("Profile saved: " + str(settings.save_profile(args.save_profile)))
    return EXIT_OK


def cmd_apply(args: argparse.Namespace) -> int:
    settings = settings_from_args(args)
    settings.dry_run = False
    language = settings.language

    decide = _folder_prompt(language) if settings.interactive_folders else None
    with open_catalog(
        settings.catalog,
        allow_unsupported=settings.allow_unsupported_catalog,
        ignore_lock=settings.ignore_lock,
    ) as conn:
        plan = build_plan(CatalogReader(conn), settings, decide=decide)

    print(render_plan(plan, language))
    checks = preflight(plan)
    print()
    print(render_preflight(checks, language))
    if not checks.ok:
        print("\nPre-flight failed -- nothing was changed.", file=sys.stderr)
        return EXIT_PREFLIGHT
    if not plan.has_work:
        print("\nNothing to do.")
        return EXIT_OK

    out_dir = Path(args.out).expanduser() if args.out else default_report_dir()
    write_plan_files(plan, out_dir, _stamp("plan"))

    if not args.yes and not _confirm(plan, language):
        print("Aborted.")
        return EXIT_ABORTED

    try:
        result = execute(plan, settings, progress=_console_progress, skip_preflight=True)
    except ExecutionError as exc:
        print("\nFAILED: {e}".format(e=exc), file=sys.stderr)
        return EXIT_ERROR
    print()
    print(render_result(result, language))
    if args.save_profile:
        print("Profile saved: " + str(settings.save_profile(args.save_profile)))
    return EXIT_VERIFY if result.verification else EXIT_OK


def cmd_undo(args: argparse.Namespace) -> int:
    language = preferred_language(args.lang)
    if not args.yes:
        answer = (
            input("Reverse the run recorded in {j}? [y/N] ".format(j=args.journal)).strip().lower()
        )
        if answer not in ("y", "yes", "j", "ja"):
            print("Aborted.")
            return EXIT_ABORTED
    result = undo(args.journal, args.catalog_backup, force=getattr(args, "force", False))
    print(render_result(result, language))
    return EXIT_OK if result.success else EXIT_ERROR


def cmd_resume(args: argparse.Namespace) -> int:
    """Finish what an interrupted run left half done."""
    language = preferred_language(args.lang)
    found = inspect(args.journal)
    print(found.describe(language))
    if not found.needs_work:
        return EXIT_OK

    if found.state == NEEDS_RECORD:
        print(
            "Nichts zu bewegen. Der Katalog und die Dateien stimmen überein."
            if language == "de"
            else "Nothing to move. The catalog and the files agree."
        )
        return EXIT_OK

    if found.state == NEEDS_UNDO:
        print(
            "Bitte die Rücknahme fortsetzen: lrfc undo {j}".format(j=args.journal)
            if language == "de"
            else "Continue the reversal instead: lrfc undo {j}".format(j=args.journal)
        )
        return EXIT_OK

    if not args.yes:
        question = (
            "{n} Datei(en) zurückstellen? [y/N] "
            if language == "de"
            else "Put {n} file(s) back? [y/N] "
        ).format(n=len(found.to_revert))
        if input(question).strip().lower() not in ("y", "yes", "j", "ja"):
            print("Aborted." if language != "de" else "Abgebrochen.")
            return EXIT_ABORTED

    restored, errors = revert_files(found)
    removed = remove_created_directories(found)
    print(
        "{r} Datei(en) zurückgestellt, {d} Ordner entfernt.".format(r=restored, d=removed)
        if language == "de"
        else "{r} file(s) put back, {d} directory/directories removed.".format(
            r=restored, d=removed
        )
    )
    for error in errors:
        print("  " + error, file=sys.stderr)
    return EXIT_OK if not errors else EXIT_ERROR


def cmd_history(args: argparse.Namespace) -> int:
    """What has been done to this catalog, newest first."""
    language = preferred_language(args.lang)
    records = history(Path(args.catalog))
    if not records:
        print(
            "Keine Läufe für diesen Katalog aufgezeichnet."
            if language == "de"
            else "No runs recorded for this catalog."
        )
        print("  {d}".format(d=runs_directory(Path(args.catalog))))
        return EXIT_OK
    print(
        "{n} Lauf/Läufe, neueste zuerst:".format(n=len(records))
        if language == "de"
        else "{n} run(s), newest first:".format(n=len(records))
    )
    for record in records:
        print("  " + record.describe(language))
        if record.structure:
            print(
                "    {w} {s}".format(
                    w="Struktur:" if language == "de" else "Structure:", s=record.structure
                )
            )
        print("    {d}".format(d=directory_of(record)))
        journal = journal_of(record)
        if journal.exists():
            found = inspect(journal)
            if found.needs_work:
                print("    [!] " + found.describe(language))
                print("        lrfc resume {j}".format(j=journal))
        if record.can_be_undone:
            print(
                "    {w} lrfc undo {j}".format(
                    w="rückgängig:" if language == "de" else "undo:", j=journal_of(record)
                )
            )
    return EXIT_OK


def cmd_profiles(args: argparse.Namespace) -> int:
    """List the saved profiles, or move one in or out of a file (O-19).

    A profile has always been one small JSON file. What was missing was a way
    to hand one to somebody -- or to take one -- without first knowing where
    the tool keeps them, which is a different folder on every platform.
    """
    if getattr(args, "export", ""):
        try:
            written = export_profile(args.export, Path(args.to or "."), overwrite=args.force)
        except ConfigError as exc:
            print(str(exc))
            if "already there" in str(exc):
                print("Pass --force to replace it.")
            return EXIT_USAGE
        print("Exported profile {n!r} to {p}".format(n=args.export, p=written))
        return EXIT_OK

    if getattr(args, "import_from", ""):
        try:
            written = import_profile(Path(args.import_from), args.saved_as, overwrite=args.force)
        except ConfigError as exc:
            print(str(exc))
            if "already saved" in str(exc):
                print("Pass --force to replace it, or --as NAME to keep both.")
            return EXIT_USAGE
        print("Saved as {p}".format(p=written))
        return EXIT_OK

    names = list_profiles()
    if not names:
        print("No profiles saved yet. Use --save-profile NAME with 'plan' or 'apply'.")
        print("Profile directory: {d}".format(d=profiles_dir()))
        return EXIT_OK
    print("Profiles in {d}:".format(d=profiles_dir()))
    for name in names:
        settings = Settings.load_profile(name)
        print("  {n:<24} {s}".format(n=name, s="/".join(settings.structure)))
    return EXIT_OK


def cmd_tokens(args: argparse.Namespace) -> int:
    print(render_tokens(preferred_language(args.lang)))
    return EXIT_OK


def cmd_presets(args: argparse.Namespace) -> int:
    print(render_presets(preferred_language(args.lang)))
    return EXIT_OK


def cmd_tui(args: argparse.Namespace) -> int:
    try:
        from .tui.app import run_tui
    except ImportError as exc:
        print(
            "The TUI needs Textual. Install it with:\n"
            "    python3 -m pip install 'lr-companion-suite[tui]'\n"
            "or\n"
            "    python3 -m pip install textual\n"
            "({e})".format(e=exc),
            file=sys.stderr,
        )
        return EXIT_ERROR
    return run_tui(catalog=args.catalog, language=preferred_language(args.lang), debug=args.debug)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _folder_prompt(language: str) -> Callable[[FolderCase], Optional[str]]:
    """Build the per-folder question the planner calls back into.

    The planner never prompts on its own -- it hands each folder that could
    reasonably go either way to this callback and takes the answer. Returning
    ``None`` accepts the configured default, so pressing Enter is always safe.

    Everything is written to stderr: the prompt is interface, not output, and
    ``plan --json --interactive`` has to stay machine readable.
    """

    def say(text: str = "") -> None:
        print(text, file=sys.stderr)

    def ask(case: FolderCase) -> Optional[str]:
        choices = DATED_FOLDER_ACTIONS if case.is_dated else SUBFOLDER_ACTIONS
        say()
        say("-" * 78)
        say(case.describe(language))
        if case.is_dated and case.mismatched_photos:
            say(
                (
                    "  davon {n} mit abweichendem Aufnahmedatum"
                    if language == "de"
                    else "  of which {n} have a different capture date"
                ).format(n=case.mismatched_photos)
            )
        for number, action in enumerate(choices, start=1):
            marker = " *" if action == case.action else "  "
            say(
                "  {m}{n}) {a:<14} {d}".format(
                    m=marker, n=number, a=action, d=action_label(action, language)
                )
            )
        question = (
            "  Auswahl [Enter = {d}]: " if language == "de" else "  Choice [Enter = {d}]: "
        ).format(d=case.action)
        while True:
            sys.stderr.write(question)
            sys.stderr.flush()
            try:
                answer = input().strip()
            except (EOFError, KeyboardInterrupt):
                say()
                return None
            if not answer:
                return None
            if answer in choices:
                return answer
            if answer.isdigit() and 1 <= int(answer) <= len(choices):
                return choices[int(answer) - 1]
            say("  ?")

    return ask


def _stamp(prefix: str) -> str:
    return "{p}-{s}".format(p=prefix, s=datetime.now().strftime("%Y%m%d-%H%M%S"))


def _confirm(plan, language: str) -> bool:
    question = (
        "\n{n:,} Datei(en) verschieben und den Katalog ändern? [y/N] "
        if language == "de"
        else "\nMove {n:,} file(s) and modify the catalog? [y/N] "
    ).format(n=plan.stats.touched)
    try:
        answer = input(question).strip().lower()
    except (EOFError, KeyboardInterrupt):
        return False
    return answer in ("y", "yes", "j", "ja")


def _console_progress(done: int, total: int, message: str) -> None:
    percent = 100.0 * done / total if total else 100.0
    sys.stderr.write(
        "\r  {d:,}/{t:,} ({p:5.1f}%) {m:<50}".format(
            d=done, t=total, p=percent, m=Path(message).name[:50]
        )
    )
    sys.stderr.flush()
    if done >= total:
        sys.stderr.write("\n")


def cmd_gui(args: argparse.Namespace) -> int:
    try:
        from .gui.app import run_gui
    except ImportError as exc:
        print(
            "The graphical interface needs PySide6. Install it with:\n"
            "    python3 -m pip install 'lr-companion-suite[gui]'\n"
            "or\n"
            "    python3 -m pip install PySide6-Essentials\n"
            "({e})".format(e=exc),
            file=sys.stderr,
        )
        return EXIT_ERROR
    return run_gui(catalog=args.catalog or "", language=args.lang, debug=args.debug)


def _cmd_index(args: argparse.Namespace) -> int:
    """Hand over to the index package, imported only when it is asked for."""
    from .metasearch.cli import cmd_index

    return cmd_index(args)


DISPATCH = {
    "info": cmd_info,
    "folders": cmd_folders,
    "plan": cmd_plan,
    "apply": cmd_apply,
    "undo": cmd_undo,
    "resume": cmd_resume,
    "history": cmd_history,
    "profiles": cmd_profiles,
    "tokens": cmd_tokens,
    "presets": cmd_presets,
    "tui": cmd_tui,
    "gui": cmd_gui,
    "index": _cmd_index,
}


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    # Fill in the flags nobody passed; see GLOBAL_FLAG_DEFAULTS for why they
    # cannot simply be argparse defaults.
    for name, fallback in GLOBAL_FLAG_DEFAULTS.items():
        if not hasattr(args, name):
            setattr(args, name, fallback)
    if not args.command:
        parser.print_help()
        return EXIT_USAGE

    setup_logging(
        debug=args.debug,
        log_file=Path(args.log_file) if args.log_file else None,
        log_dir=Path(args.log_dir) if args.log_dir else None,
        quiet=args.quiet,
        verbose=args.verbose,
        tag=args.command,
    )
    step("Command: %s", args.command)

    try:
        return DISPATCH[args.command](args)
    except (CatalogError, ConfigError, PlanError, RuleError, ExecutionError) as exc:
        # These are the refusals the tool makes on purpose -- a locked catalog,
        # a bad structure, a run that has already been undone. Reporting them
        # through the unhandled-error path printed a traceback and called them
        # "unexpected", which is exactly what they are not.
        log.error("%s", exc)
        print("Error: {e}".format(e=exc), file=sys.stderr)
        return EXIT_ERROR
    except KeyboardInterrupt:
        log.warning("Interrupted by user")
        print("\nInterrupted.", file=sys.stderr)
        return EXIT_ABORTED
    except Exception as exc:  # noqa: BLE001 - top level guard
        log.exception("Unhandled error: %s", exc)
        print("Unexpected error: {e}".format(e=exc), file=sys.stderr)
        return EXIT_ERROR


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
