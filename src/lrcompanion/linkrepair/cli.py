"""The ``lrlink`` commands.

Kept apart from ``main.py`` the same way every other command line front end in
the suite is: the module that builds the argument parser stays short, the
module that does the work grows instead.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

import argparse
import os

from ..catalog.db import CatalogError
from ..logging_setup import get_logger
from ..metasearch.store import Index, IndexError_
from . import LinkRepairError, default_journal_dir
from .apply import apply_plan
from .apply import undo as undo_run
from .plan import build_plan

log = get_logger("linkrepair.cli")

OK, ERROR, USAGE = 0, 1, 2


def _(language: str, english: str, german: str) -> str:
    return german if language == "de" else english


def add_subcommands(inner, add_global_flags) -> None:
    p_drives = inner.add_parser("drives", help="every drive the index knows, and its libraries")
    p_drives.add_argument("--index", default="")
    add_global_flags(p_drives)

    p_mark = inner.add_parser(
        "mark-backup", help="record that a drive is a backup target -- leave it alone"
    )
    p_mark.add_argument("identity", help="a drive identity, as `drives` prints it")
    p_mark.add_argument("--index", default="")
    p_mark.add_argument("--unmark", action="store_true", help="undo a previous mark-backup")
    add_global_flags(p_mark)

    p_plan = inner.add_parser("plan", help="show what would be repointed -- changes nothing")
    p_plan.add_argument("--drive", required=True, help="a drive identity, as `drives` prints it")
    p_plan.add_argument("--index", default="")
    p_plan.add_argument("--include", action="append", default=[], help="only this directory")
    p_plan.add_argument("--exclude", action="append", default=[], help="never this directory")
    p_plan.add_argument("--catalog", action="append", default=[], help="only this library")
    add_global_flags(p_plan)

    p_apply = inner.add_parser("apply", help="repoint what the plan proved -- backed up first")
    p_apply.add_argument("--drive", required=True)
    p_apply.add_argument("--index", default="")
    p_apply.add_argument("--include", action="append", default=[])
    p_apply.add_argument("--exclude", action="append", default=[])
    p_apply.add_argument("--catalog", action="append", default=[])
    p_apply.add_argument("--journal-dir", default="", help="where backups and journals go")
    p_apply.add_argument("-y", "--yes", action="store_true", help="do not ask")
    add_global_flags(p_apply)

    p_undo = inner.add_parser("undo", help="restore a catalog to before an apply run")
    p_undo.add_argument("journal", help="the journal file the run wrote")
    add_global_flags(p_undo)

    p_gui = inner.add_parser("gui", help="open the LR-LinkRepair window")
    p_gui.add_argument("--index", default="")
    add_global_flags(p_gui)


def cmd_link(args: argparse.Namespace) -> int:
    language = args.lang or "en"
    if not getattr(args, "link_command", None):
        print(
            _(
                language,
                "Say what to do: drives, mark-backup, plan, apply, undo, gui.",
                "Bitte angeben, was zu tun ist: drives, mark-backup, plan, apply, undo, gui.",
            )
        )
        return USAGE
    try:
        return HANDLERS[args.link_command](args, language)
    except IndexError_ as exc:
        print(str(exc))
        return ERROR
    except LinkRepairError as exc:
        print(str(exc))
        return ERROR
    except CatalogError as exc:
        print(str(exc))
        return ERROR


def _drives(args, language: str) -> int:
    with Index.open(args.index or None, create=False) as index:
        counts: dict = {}
        for row in index.catalogs():
            counts[row.volume] = counts.get(row.volume, 0) + 1
        volumes = index.volumes()
        if not volumes:
            print(
                _(
                    language,
                    "The index knows no drives yet.",
                    "Der Index kennt noch keine Laufwerke.",
                )
            )
            return OK
        for volume in volumes:
            attached = bool(volume.mount) and os.path.ismount(volume.mount)
            print(
                "  {a}{b} {label:<24} {n:>3} {lib}  {id}".format(
                    a="*" if attached else " ",
                    b="[backup]" if volume.is_backup else "        ",
                    label=(volume.label or "")[:24],
                    n=counts.get(volume.identity, 0),
                    lib=_(language, "librar(ies)", "Bibliothek(en)"),
                    id=volume.identity[:36],
                )
            )
        print(
            "  "
            + _(
                language,
                "* attached right now -- [backup] drives are never touched by `plan`/`apply`",
                "* gerade angeschlossen -- [backup]-Laufwerke werden von plan/apply nie angefasst",
            )
        )
    return OK


def _mark_backup(args, language: str) -> int:
    with Index.open(args.index or None, create=False) as index:
        index.mark_backup(args.identity, is_backup=not args.unmark)
        index.db.commit()
    if args.unmark:
        print(_(language, "Unmarked as a backup target.", "Backup-Markierung entfernt."))
    else:
        print(
            _(
                language,
                "Marked as a backup target -- plan/apply will leave it alone.",
                "Als Backup-Ziel markiert -- plan/apply lassen es unangetastet.",
            )
        )
    return OK


def _render_plan(plan, language: str) -> None:
    for warning in plan.warnings:
        print("  ! {w}".format(w=warning))
    if not plan.candidates:
        print(_(language, "Nothing to repoint.", "Nichts umzubiegen."))
        return
    print(
        _(
            language,
            "A library below is only proposed a new location once every one of "
            "a handful of its own sample photographs was found there, file for "
            "file -- that count is what '(N photo(s) proven)' means.",
            "Eine Bibliothek unten bekommt nur dann einen neuen Ort "
            "vorgeschlagen, wenn wirklich jedes einer Handvoll ihrer eigenen "
            "Beispiel-Fotos dort gefunden wurde -- das ist die Zahl in "
            "'(N Foto(s) bestätigt)'.",
        )
    )
    print()
    for candidate in plan.candidates:
        if candidate.proven:
            print(
                "  {c:<30} {was}\n{i}-> {now}  ({n} {p})".format(
                    c=candidate.catalog_name[:30],
                    was=candidate.was,
                    i=" " * 33,
                    now=candidate.proposed,
                    n=candidate.checked,
                    p=_(language, "photo(s) proven", "Foto(s) bestätigt"),
                )
            )
        else:
            print(
                "  {c:<30} {was}\n{i}   {m}".format(
                    c=candidate.catalog_name[:30],
                    was=candidate.was,
                    i=" " * 33,
                    m=_(
                        language,
                        "could not confirm where this really is",
                        "konnte nicht bestätigen, wo dies wirklich liegt",
                    ),
                )
            )
    print()
    print(
        _(
            language,
            "Nothing was changed. This is a report.",
            "Es wurde nichts verändert. Dies ist ein Bericht.",
        )
    )


def _plan(args, language: str) -> int:
    with Index.open(args.index or None, create=False) as index:
        plan = build_plan(
            index, args.drive, include=args.include, exclude=args.exclude, only=args.catalog
        )
    _render_plan(plan, language)
    return OK


def _apply(args, language: str) -> int:
    with Index.open(args.index or None, create=False) as index:
        plan = build_plan(
            index, args.drive, include=args.include, exclude=args.exclude, only=args.catalog
        )
    _render_plan(plan, language)
    if not plan.actionable:
        return OK
    if not args.yes:
        answer = input(_(language, "Go ahead? [y/N] ", "Fortfahren? [j/N] ")).strip().lower()
        if answer not in ("y", "yes", "j", "ja"):
            print(_(language, "Nothing was done.", "Es wurde nichts getan."))
            return OK
    journal_dir = args.journal_dir or str(default_journal_dir())
    result = apply_plan(plan, journal_dir)
    for relinked in result.relinked:
        print(
            "  {c}  root {r} -> {n}".format(
                c=relinked.catalog_path, r=relinked.root_id, n=relinked.now
            )
        )
    for error in result.errors:
        print("  ! {e}".format(e=error))
    if result.journal_paths:
        print()
        print(_(language, "Journal(s):", "Journal(e):"))
        for path in result.journal_paths:
            print("  " + path)
    return OK if not result.errors else ERROR


def _undo(args, language: str) -> int:
    restored = undo_run(args.journal)
    print(
        _(
            language, "Restored {c} from its backup.", "{c} aus dem Backup wiederhergestellt."
        ).format(c=restored)
    )
    return OK


def _gui(args, language: str) -> int:
    try:
        from PySide6.QtWidgets import QApplication

        from .gui.app import LinkRepairWindow
    except ImportError as exc:
        print(
            _(
                language,
                "This tool needs the graphical extra: pip install 'lr-companion-suite[gui]' ({e})",
                "Dieses Werkzeug braucht das grafische Extra: "
                "pip install 'lr-companion-suite[gui]' ({e})",
            ).format(e=exc)
        )
        return ERROR
    application = QApplication.instance() or QApplication([])
    window = LinkRepairWindow(language=language, index_path=args.index or "")
    window.show()
    if QApplication.instance() is application:
        application.exec()
    return OK


HANDLERS = {
    "drives": _drives,
    "mark-backup": _mark_backup,
    "plan": _plan,
    "apply": _apply,
    "undo": _undo,
    "gui": _gui,
}

__all__ = ["add_subcommands", "cmd_link"]
