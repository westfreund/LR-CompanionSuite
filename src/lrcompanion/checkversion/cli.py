"""``lrcheck`` and its subcommands.

Reads and reports. The one thing it does beyond that is hand a library to
Lightroom so the operator can confirm the upgrade themselves.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import List, Sequence

from ..logging_setup import get_logger
from ..metasearch.store import Index, IndexError_
from ..preferences import language as preferred_language
from . import CheckVersionError
from .inspect import (
    HEALTH_CHECKS,
    Report,
    behind,
    findings,
    from_index,
    look_over,
    reference_version,
    totals,
)

log = get_logger("checkversion.cli")

OK, ERROR, USAGE = 0, 1, 2


def _(language: str, english: str, german: str) -> str:
    return german if language == "de" else english


def _n(number: int, language: str) -> str:
    grouped = "{n:,}".format(n=int(number))
    return grouped.replace(",", ".") if language == "de" else grouped


#: One line each, in both languages, for what a report can say about a library.
NOTE_TEXT = {
    "unreachable": ("drive not attached", "Laufwerk nicht angeschlossen"),
    "unreadable": ("cannot be read", "nicht lesbar"),
    "in_use": ("Lightroom has it open", "von Lightroom geöffnet"),
    "unwritten_changes": ("unwritten changes beside it", "ungeschriebene Änderungen daneben"),
    "behind": ("behind", "zurückliegend"),
    "flags_unknown": ("flags not read yet", "Flags noch nicht gelesen"),
    "masks": ("masking data", "Maskendaten"),
    "index_behind": ("read in again: the file is newer", "neu einlesen: Datei ist neuer"),
    "unsound": ("something to look at", "etwas zu prüfen"),
}

#: One line each for the O-18 checks. The order comes from HEALTH_CHECKS, so
#: every surface says them in the same order without being told twice.
HEALTH_TEXT = {
    "offline_roots": (
        "root folder(s) not attached -- a drive in a cupboard",
        "Stammordner nicht erreichbar — ein Laufwerk im Schrank",
    ),
    "missing_files": ("files not where the catalog says", "Dateien nicht am verzeichneten Ort"),
    "orphan_photographs": ("photos whose folder is gone", "Fotos ohne Ordner im Katalog"),
    "duplicate_names": ("duplicate names in one folder", "doppelte Namen in einem Ordner"),
    "future_dates": ("capture times in the future", "Aufnahmezeiten in der Zukunft"),
    "without_date": ("no capture time at all", "ohne Aufnahmezeit"),
    "empty_folders": ("folders holding nothing", "Ordner ohne Fotos"),
}


def say_notes(report: Report, reference: str, language: str) -> str:
    return ", ".join(
        _(language, *NOTE_TEXT[note]) for note in findings(report, reference) if note in NOTE_TEXT
    )


def say_health(health, language: str) -> str:
    """The O-18 checks in one line: what is wrong, or that nothing is.

    Only what is non-zero. A library with nothing wrong deserves one short
    sentence, not six zeros somebody has to read to find that out.
    """
    found = [
        "{n} {w}".format(n=_n(getattr(health, name), language), w=_(language, *HEALTH_TEXT[name]))
        for name in HEALTH_CHECKS
        if getattr(health, name)
    ]
    if not found:
        return _(
            language,
            "nothing to report ({c} checks)",
            "nichts zu melden ({c} Prüfungen)",
        ).format(c=health.checked + 2)  # the two that ask the filesystem
    return "; ".join(found)


def gather(args, language: str) -> List[Report]:
    """The libraries to look at: from the index, or read where they lie.

    Which one is not a preference but a consequence of where the question came
    from. Asked inside LR-MetaSearch, the index already knows every library and
    answers at once. Asked of a drive, there may be libraries the index has
    never seen, and the only way to find those is to look.
    """
    health = bool(getattr(args, "health", False))
    if getattr(args, "paths", None):
        print(
            _(language, "Looking in: ", "Es wird gesucht in: ")
            + ", ".join(str(p) for p in args.paths)
        )
        return look_over(args.paths, health=health)
    with Index.open(getattr(args, "index", "") or None, create=False) as index:
        return from_index(index, health=health)


def _report(args, language: str) -> int:
    try:
        reports = gather(args, language)
    except IndexError_ as exc:
        print(str(exc))
        print(
            _(
                language,
                "Name a drive or a folder to look in instead.",
                "Stattdessen ein Laufwerk oder einen Ordner zum Durchsuchen angeben.",
            )
        )
        return ERROR
    if not reports:
        print(_(language, "No libraries found.", "Keine Bibliotheken gefunden."))
        return OK

    reference = reference_version(reports)
    summary = totals(reports)
    print()
    print(
        _(
            language,
            "{n} librar(ies), {p} photographs, {f} folders. Newest version: {v}",
            "{n} Bibliothek(en), {p} Fotos, {f} Ordner. Neuester Stand: {v}",
        ).format(
            n=summary["libraries"],
            p=_n(summary["photographs"], language),
            f=_n(summary["folders"], language),
            v=reference or "?",
        )
    )
    print()
    for report in sorted(reports, key=lambda r: (r.version, r.name)):
        print(
            "  {n:<24} {v:<9} {p:>8} {ph} {f:>5} {fo}".format(
                n=report.name[:24],
                v=report.version or "?",
                p=_n(report.counts.photographs, language),
                ph=_(language, "photos", "Fotos"),
                f=_n(report.counts.folders, language),
                fo=_(language, "folders", "Ordner"),
            )
        )
        if args.statistics:
            counts = report.counts
            if counts.knows_flags:
                print(
                    "      {p} {pi}, {r} {re}, {u} {un}, {e} {ed}".format(
                        p=_n(counts.picked, language),
                        pi=_(language, "picked", "markiert"),
                        r=_n(counts.rejected, language),
                        re=_(language, "rejected", "abgelehnt"),
                        u=_n(counts.unflagged, language),
                        un=_(language, "unflagged", "unmarkiert"),
                        e=_n(counts.edited, language),
                        ed=_(language, "edited", "bearbeitet"),
                    )
                )
            print(
                "      {s}: {stars}".format(
                    s=_(language, "stars 0 to 5", "Sterne 0 bis 5"),
                    stars="  ".join(_n(n, language) for n in counts.stars),
                )
            )
            if counts.colours:
                print(
                    "      {c}: {colours}".format(
                        c=_(language, "colours", "Farben"),
                        colours=", ".join(
                            "{n} {c}".format(n=name, c=_n(count, language))
                            for name, count in counts.colours
                        ),
                    )
                )
        if report.health is not None:
            print("      " + say_health(report.health, language))
        notes = say_notes(report, reference, language)
        if notes:
            print("      ! {n}".format(n=notes))

    older = behind(reports, reference)
    if older:
        print()
        print(
            _(
                language,
                "{n} librar(ies) are behind {v}. Lightroom upgrades one when it first "
                "opens it; run 'lrcheck upgrade' to be walked through them.",
                "{n} Bibliothek(en) liegen hinter {v} zurück. Lightroom aktualisiert eine "
                "beim ersten Öffnen; „lrcheck upgrade“ führt der Reihe nach hindurch.",
            ).format(n=len(older), v=reference)
        )
    return OK


def _upgrade(args, language: str) -> int:
    """Hand each outdated library to Lightroom, one at a time, on confirmation."""
    try:
        reports = gather(args, language)
    except IndexError_ as exc:
        print(str(exc))
        return ERROR
    reference = reference_version(reports)
    older = behind(reports, reference)
    if not older:
        print(
            _(
                language,
                "Every library is already at {v}.",
                "Alle Bibliotheken stehen bereits auf {v}.",
            ).format(v=reference or "?")
        )
        return OK

    print()
    print(
        _(
            language,
            "{n} librar(ies) are behind {v}:",
            "{n} Bibliothek(en) liegen hinter {v} zurück:",
        ).format(n=len(older), v=reference)
    )
    for report in older:
        print("  {n:<24} {v}".format(n=report.name[:24], v=report.version))
    print()
    print(
        _(
            language,
            "Each one is handed to Lightroom in turn. Lightroom asks whether to "
            "upgrade it and writes a new file beside the old one; the old one is "
            "left alone. Nothing here answers that dialog for you.",
            "Jede wird der Reihe nach an Lightroom übergeben. Lightroom fragt, ob es "
            "sie aktualisieren soll, und legt eine neue Datei neben die alte; die alte "
            "bleibt unangetastet. Diesen Dialog beantwortet hier nichts für dich.",
        )
    )
    if not args.yes:
        answer = input(_(language, "Go ahead? [y/N] ", "Fortfahren? [j/N] ")).strip().lower()
        if answer not in ("y", "yes", "j", "ja"):
            print(_(language, "Nothing was done.", "Es wurde nichts getan."))
            return OK

    from .inspect import open_in_lightroom

    for number, report in enumerate(older, start=1):
        print()
        print(
            _(language, "[{i}/{t}] Opening {n}…", "[{i}/{t}] Öffne {n}…").format(
                i=number, t=len(older), n=report.name
            )
        )
        try:
            open_in_lightroom(report.path)
        except CheckVersionError as exc:
            print("  {e}".format(e=exc))
            continue
        if number < len(older):
            input(
                _(
                    language,
                    "  Confirm the upgrade in Lightroom, close the catalog, "
                    "then press Enter for the next one. ",
                    "  Die Aktualisierung in Lightroom bestätigen, den Katalog schließen, "
                    "dann Enter für die nächste. ",
                )
            )
    print()
    print(
        _(
            language,
            "Read the libraries in again afterwards, so the index knows the new files.",
            "Danach die Bibliotheken erneut einlesen, damit der Index die neuen Dateien kennt.",
        )
    )
    return OK


HANDLERS = {"report": _report, "upgrade": _upgrade}


def add_source_flags(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "paths",
        nargs="*",
        help="drives or folders to look in; without them the LR-MetaSearch index is used",
    )
    parser.add_argument("--index", default="", help="a different index file")


def add_subcommands(inner, add_global_flags) -> None:
    p_report = inner.add_parser("report", help="what state every library is in")
    add_source_flags(p_report)
    p_report.add_argument(
        "--statistics",
        action="store_true",
        help="flags, star ratings and colour labels per library",
    )
    p_report.add_argument(
        "--health",
        action="store_true",
        help="missing files, duplicate names, orphan photos, odd dates (slower: it asks the disk)",
    )
    add_global_flags(p_report)

    p_upgrade = inner.add_parser(
        "upgrade", help="hand each outdated library to Lightroom, one at a time"
    )
    add_source_flags(p_upgrade)
    p_upgrade.add_argument("-y", "--yes", action="store_true", help="do not ask first")
    p_upgrade.add_argument("--statistics", action="store_true", help=argparse.SUPPRESS)
    p_upgrade.add_argument("--health", action="store_true", help=argparse.SUPPRESS)
    add_global_flags(p_upgrade)

    p_gui = inner.add_parser("gui", help="open the LR-CheckVersion window")
    p_gui.add_argument("--index", default="")
    add_global_flags(p_gui)


def cmd_check(args) -> int:
    language = preferred_language(getattr(args, "lang", None))
    command = getattr(args, "check_command", None)
    if command == "gui":
        try:
            from .gui.app import run
        except ImportError:
            print(
                _(
                    language,
                    "The window needs the graphical extra:\n"
                    "  pip install 'lr-companion-suite[gui]'",
                    "Das Fenster braucht das GUI-Extra:\n  pip install 'lr-companion-suite[gui]'",
                )
            )
            return ERROR
        return run(index_path=getattr(args, "index", "") or "")
    handler = HANDLERS.get(command or "")
    if handler is None:
        return USAGE
    try:
        return handler(args, language)
    except CheckVersionError as exc:
        print(str(exc))
        return ERROR


def _paths(values: Sequence[str]) -> List[Path]:  # pragma: no cover - kept for symmetry
    return [Path(value).expanduser() for value in values]
