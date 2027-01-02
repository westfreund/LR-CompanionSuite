"""The ``lrkey`` commands.

SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""

from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path

from ..catalog.db import CatalogError
from ..executor import ExecutionError
from ..preferences import language as preferred_language
from ..rules import MONTH_NAMES
from . import KeywordCraftError, default_runs_dir
from .apply import apply_plan, details, runs
from .correct import CorrectionResult, apply_corrections, plan_corrections
from .hints import DICTIONARY, DISPUTED, LONG, PARTS, SIMILAR, hints_for
from .names import Names, follow, load, save, unfollow
from .plan import (
    KeywordPlan,
    blocking,
    build_plan,
    check_library,
    choose,
    folders_of,
    keywords_of,
    reference_from_index,
    texts_in,
    words_of,
)
from .rename import (
    ONLY_FOR_KEYWORDS,
    RenameResult,
    apply_renames,
    plan_renames,
    take_back_all,
    used_elsewhere,
)
from .review import (
    GREEN,
    LEVEL_TEXT,
    RED,
    YELLOW,
    count_levels,
    explain,
    read_keywords,
    review,
    write_csv,
)
from .spelling import look_up
from .words import DATE_STYLES, KINDS, Options, key_of

OK, ERROR, USAGE = 0, 1, 2

KIND_TEXT = {
    "text": ("text", "Text"),
    "date": ("date", "Datum"),
    "year": ("year", "Jahr"),
    "month": ("month", "Monat"),
    "library": ("library", "Bibliothek"),
}


def _(language: str, english: str, german: str) -> str:
    return german if language == "de" else english


def _add_what(parser: argparse.ArgumentParser) -> None:
    """Which photographs, and what should become a keyword."""
    parser.add_argument("catalog", help="the library's .lrcat file")
    parser.add_argument(
        "--folder",
        action="append",
        default=[],
        metavar="FOLDER",
        help="a folder as `folders` prints it, with everything below it; may be repeated",
    )
    parser.add_argument("--all", action="store_true", help="every folder of the library")
    parser.add_argument(
        "--library-name", metavar="TEXT", help="the library's keyword (default: its file name)"
    )
    parser.add_argument(
        "--leave-out", action="append", default=[], choices=KINDS, help="no keyword of this kind"
    )
    parser.add_argument(
        "--without", action="append", default=[], metavar="KEYWORD", help="not this keyword"
    )
    parser.add_argument(
        "--rename",
        action="append",
        default=[],
        metavar="OLD=NEW",
        help="write NEW for this text; commas make several keywords, nothing makes none",
    )
    parser.add_argument(
        "--ignore-names",
        action="store_true",
        help="do not use the corrections remembered for this library",
    )
    parser.add_argument(
        "--keep-together", action="store_true", help="'A - B' stays one keyword instead of two"
    )
    parser.add_argument(
        "--innermost-only", action="store_true", help="do not read the folders above"
    )
    parser.add_argument(
        "--storage-folder",
        action="append",
        default=[],
        metavar="NAME",
        help="a folder name that says nothing about the picture, like RAW",
    )
    parser.add_argument(
        "--date-format", choices=sorted(DATE_STYLES), default="iso", help="2026-11-20 by default"
    )
    parser.add_argument(
        "--month-language", choices=sorted(MONTH_NAMES), help="default: the output language"
    )


def add_subcommands(inner, add_global_flags) -> None:
    p_check = inner.add_parser("check", help="may this library be written to? changes nothing")
    p_check.add_argument("catalog", help="the library's .lrcat file")
    add_global_flags(p_check)

    p_folders = inner.add_parser("folders", help="the library's folders, as --folder wants them")
    p_folders.add_argument("catalog", help="the library's .lrcat file")
    add_global_flags(p_folders)

    p_plan = inner.add_parser("plan", help="which keywords are missing where -- changes nothing")
    _add_what(p_plan)
    add_global_flags(p_plan)

    p_names = inner.add_parser("names", help="which texts to look at before they become keywords")
    _add_what(p_names)
    add_global_flags(p_names)

    p_apply = inner.add_parser("apply", help="add the missing keywords -- backed up first")
    _add_what(p_apply)
    p_apply.add_argument("--runs-dir", default="", help="where backups and journals go")
    p_apply.add_argument("-y", "--yes", action="store_true", help="do not ask")
    add_global_flags(p_apply)

    p_keywords = inner.add_parser(
        "keywords", help="the keywords the library has, and which look wrong -- changes nothing"
    )
    p_keywords.add_argument("catalog", help="the library's .lrcat file")
    p_keywords.add_argument("--all", action="store_true", help="the inconspicuous ones too")
    p_keywords.add_argument("--csv", default="", metavar="FILE", help="write all of them to a file")
    add_global_flags(p_keywords)

    p_correct = inner.add_parser(
        "correct", help="rename keywords, or merge them into one that is there; asks first"
    )
    p_correct.add_argument("catalog", help="the library's .lrcat file")
    p_correct.add_argument(
        "--keyword", action="append", required=True, metavar="KEYWORD", help="the one to correct"
    )
    p_correct.add_argument(
        "--to", action="append", required=True, metavar="NAME", help="what it becomes"
    )
    p_correct.add_argument("--yes", action="store_true", help="do not ask")
    p_correct.add_argument("--runs-dir", default="", metavar="DIR", help="backup and journal")
    add_global_flags(p_correct)

    p_rename = inner.add_parser(
        "rename", help="give folders a better name, on the disk and in the library together"
    )
    p_rename.add_argument("catalog", help="the library's .lrcat file")
    p_rename.add_argument(
        "--folder",
        action="append",
        required=True,
        metavar="FOLDER",
        help="a folder as `folders` prints it; may be repeated, each with its --to",
    )
    p_rename.add_argument(
        "--to", action="append", required=True, metavar="NAME", help="its new name, without a path"
    )
    p_rename.add_argument("--runs-dir", default="", help="where backups and journals go")
    p_rename.add_argument("-y", "--yes", action="store_true", help="do not ask")
    add_global_flags(p_rename)

    p_runs = inner.add_parser("runs", help="every earlier run, the newest first")
    p_runs.add_argument("--runs-dir", default="")
    p_runs.add_argument("--details", action="store_true", help="also what each run did")
    add_global_flags(p_runs)

    p_undo = inner.add_parser("undo", help="take back exactly what one run did")
    p_undo.add_argument(
        "journal",
        nargs="+",
        help="the journal the run wrote, as `runs` prints it; several are taken back newest first",
    )
    add_global_flags(p_undo)

    p_gui = inner.add_parser("gui", help="open the LR-KeywordCraft window")
    p_gui.add_argument("catalog", nargs="?", default="", help="open this library at once")
    add_global_flags(p_gui)


def cmd_key(args: argparse.Namespace) -> int:
    language = preferred_language(args.lang)
    try:
        return HANDLERS[args.key_command](args, language)
    except KeywordCraftError as exc:
        print(exc.message(language))
        return ERROR
    except (CatalogError, ExecutionError, OSError, sqlite3.Error) as exc:
        print(str(exc))
        return ERROR


def _check(args, language: str) -> int:
    checks = check_library(args.catalog, default_runs_dir(), reference_from_index())
    stopping = blocking(checks)
    for check in checks:
        mark = "x" if check in stopping else ("!" if check.level != "ok" else "+")
        print("  {m} {t}".format(m=mark, t=check.message(language)))
    return ERROR if stopping else OK


def _folders(args, language: str) -> int:
    for folder in folders_of(args.catalog):
        if folder.photos:
            print("  {n:>6}  {p}".format(n=folder.photos, p=folder.path or folder.full_path))
    return OK


def _make_plan(args, language: str) -> KeywordPlan:
    if not args.folder and not args.all:
        raise KeywordCraftError(
            _(
                language,
                "Say which folders: --folder NAME, or --all. `lrkey folders` lists them.",
                "Bitte Ordner angeben: --folder NAME oder --all. `lrkey folders` zeigt sie.",
            )
        )
    folders = folders_of(args.catalog)
    chosen = folders if args.all else choose(folders, args.folder)
    kept = Names() if args.ignore_names else load(args.catalog)
    name = args.library_name
    if name is None:
        name = kept.library or Path(args.catalog).stem
    renames = dict(kept.renames)
    for pair in args.rename:
        old, sign, new = pair.partition("=")
        if not sign or not old.strip():
            raise KeywordCraftError(
                "--rename needs OLD=NEW, not {p}".format(p=pair),
                "--rename braucht ALT=NEU, nicht {p}".format(p=pair),
            )
        renames = {text: new_ for text, new_ in renames.items() if key_of(text) != key_of(old)}
        renames[old.strip()] = new.strip()
    options = Options(
        kinds=frozenset(KINDS) - frozenset(args.leave_out),
        library=name,
        split=not args.keep_together,
        parents=not args.innermost_only,
        date_style=args.date_format,
        month_language=args.month_language or language,
        storage=tuple(args.storage_folder),
        renames=tuple(renames.items()),
    )
    return build_plan(args.catalog, [folder.id for folder in chosen], options, args.without)


def _render(plan: KeywordPlan, language: str) -> None:
    left_out = {text.lower() for text in plan.left_out}
    print(
        "  {k:<34} {a:<11} {m:>8} {h:>8}".format(
            k=_(language, "keyword", "Stichwort"),
            a=_(language, "kind", "Art"),
            m=_(language, "missing", "fehlt"),
            h=_(language, "there", "vorhanden"),
        )
    )
    for word in words_of(plan):
        note = _(language, "new keyword", "neues Stichwort") if word.is_new else ""
        if word.text.lower() in left_out:
            note = _(language, "left out", "ausgelassen")
        print(
            "  {k:<34} {a:<11} {m:>8} {h:>8}  {n}".format(
                k=word.text[:34],
                a=_(language, *KIND_TEXT[word.kind]),
                m=word.missing,
                h=word.already,
                n=note,
            ).rstrip()
        )
    undated = [
        folder for folder in plan.folders if folder.photos and not plan.readings[folder.id].dated
    ]
    if undated:
        print()
        print(
            _(
                language,
                "No date in the name of {n} folder(s), so none is claimed:",
                "{n} Ordner ohne Datum im Namen, dort entsteht auch keins:",
            ).format(n=len(undated))
        )
        for folder in undated:
            print("    " + (folder.path or folder.full_path))
    print()
    print(
        _(
            language,
            "{a} assignment(s) on {p} photograph(s), {k} new keyword(s).",
            "{a} Zuordnung(en) an {p} Foto(s), {k} neue(s) Stichwort(e).",
        ).format(a=plan.assignments, p=plan.photographs, k=len(plan.new_keywords))
    )


def _plan(args, language: str) -> int:
    _render(_make_plan(args, language), language)
    print(
        _(
            language,
            "Nothing was changed. This is a preview.",
            "Es wurde nichts verändert. Dies ist eine Vorschau.",
        )
    )
    return OK


WHY = {
    SIMILAR: ("like a word used already", "ähnelt einem schon benutzten Wort"),
    DICTIONARY: ("the dictionary has a word like it", "das Wörterbuch kennt ein ähnliches Wort"),
    DISPUTED: (
        "stays; the library's {o} is not in the dictionary",
        "bleibt; {o} in der Bibliothek kennt das Wörterbuch nicht",
    ),
    PARTS: ("made of several names", "besteht aus mehreren Namen"),
    LONG: ("long", "lang"),
}


def _names(args, language: str) -> int:
    plan = _make_plan(args, language)
    done = {key_of(text): better for text, better in plan.options.renames}
    texts = texts_in(plan.folders, plan.options)
    existing = keywords_of(args.catalog)
    spelling = look_up([*texts, *existing], load(args.catalog).right)
    hints = hints_for(texts, existing, spelling)
    for hint in hints:
        better = done.get(key_of(hint.text))
        print(
            "  {t}\n      {w}: {p}".format(
                t=hint.text,
                w=_(language, *WHY[hint.why]).format(o=hint.other)
                if better is None
                else _(language, "already decided", "schon entschieden"),
                p=(hint.proposal if better is None else better) or "--",
            )
        )
    unknown = sorted({word for text in texts for word in spelling.unknown_in(text)}, key=key_of)
    if unknown:
        print(
            _(language, "Not in the dictionary: {w}", "Dem Wörterbuch unbekannt: {w}").format(
                w=", ".join(unknown)
            )
        )
    print(
        _(
            language,
            "{n} of {a} texts to look at. To correct one: --rename 'OLD=NEW', or the window.",
            "{n} von {a} Texten zum Ansehen. Berichtigen mit --rename 'ALT=NEU' oder im Fenster.",
        ).format(n=sum(key_of(h.text) not in done for h in hints), a=len(texts))
    )
    return OK


def _apply(args, language: str) -> int:
    reference = reference_from_index()
    runs_dir = Path(args.runs_dir).expanduser() if args.runs_dir else default_runs_dir()
    stopping = blocking(check_library(args.catalog, runs_dir, reference))
    if stopping:
        for check in stopping:
            print("  x " + check.message(language))
        return ERROR
    plan = _make_plan(args, language)
    _render(plan, language)
    if not plan.wanted:
        return OK
    if not args.yes:
        answer = input(_(language, "Go ahead? [y/N] ", "Fortfahren? [j/N] ")).strip().lower()
        if answer not in ("y", "yes", "j", "ja"):
            print(_(language, "Nothing was done.", "Es wurde nichts getan."))
            return OK
    result = apply_plan(plan, runs_dir, reference)
    print(
        _(
            language,
            "Written and checked.\n  backup:  {b}\n  to undo: lrkey undo '{j}'",
            "Geschrieben und geprüft.\n  Sicherung:     {b}\n  Zurücknehmen:  lrkey undo '{j}'",
        ).format(b=result.backup, j=result.journal)
    )
    return OK


def _keywords(args, language: str) -> int:
    there, kept = read_keywords(args.catalog), load(args.catalog)
    spelling = look_up((keyword.name for keyword in there), kept.right)
    verdicts = review(there, kept.confirmed, spelling)
    german = language == "de"
    for verdict in verdicts:
        if verdict.level == GREEN and not args.all:
            continue
        print(
            "  {l:<14} {n:>7}  {p}".format(
                l=LEVEL_TEXT[verdict.level][german],
                n=verdict.keyword.photos,
                p=verdict.keyword.path,
            )
        )
        told = explain(verdict, language)
        if verdict.proposal:
            told += " -> " + verdict.proposal
        if told:
            print("                          " + told)
    counts = count_levels(verdicts)
    print(
        _(
            language,
            "{n} keywords: {r} red, {y} yellow, {g} green.",
            "{n} Stichwörter: {r} rot, {y} gelb, {g} grün.",
        ).format(n=len(verdicts), r=counts[RED], y=counts[YELLOW], g=counts[GREEN])
    )
    if args.csv:
        write_csv(Path(args.csv).expanduser(), verdicts, language)
        print(_(language, "Written: {f}", "Geschrieben: {f}").format(f=args.csv))
    return OK


def _correct(args, language: str) -> int:
    if len(args.keyword) != len(args.to):
        raise KeywordCraftError(
            "every --keyword needs its --to", "zu jedem --keyword gehört ein --to"
        )
    reference = reference_from_index()
    runs_dir = Path(args.runs_dir).expanduser() if args.runs_dir else default_runs_dir()
    stopping = blocking(check_library(args.catalog, runs_dir, reference))
    if stopping:
        for check in stopping:
            print("  x " + check.message(language))
        return ERROR
    there, wanted = read_keywords(args.catalog), {}
    for text, new in zip(args.keyword, args.to):
        # As written first: two that differ only in case can be told apart.
        hits = [k for k in there if text in (k.name, k.path)]
        hits = hits or [k for k in there if key_of(text) in (key_of(k.name), key_of(k.path))]
        if len(hits) != 1:
            raise KeywordCraftError(
                "{n} keywords called {k}; `lrkey keywords --all` lists them".format(
                    n=len(hits), k=text
                ),
                "{n} Stichwörter namens {k}; `lrkey keywords --all` zeigt sie".format(
                    n=len(hits), k=text
                ),
            )
        wanted[hits[0].id] = new
    plan = plan_corrections(args.catalog, wanted)
    for change in plan.changes:
        how = (
            _(language, "merged", "zusammengeführt")
            if change.merge
            else _(language, "renamed", "umbenannt")
        )
        print("  {o} -> {n}  ({p}, {h})".format(o=change.old, n=change.new, p=change.photos, h=how))
    if plan.smart:
        print(
            _(
                language,
                "ATTENTION: smart collections that look for an old word: {l}",
                "ACHTUNG: Smart-Sammlungen, die nach einem alten Wort suchen: {l}",
            ).format(l=", ".join(plan.smart))
        )
    if not args.yes:
        answer = input(_(language, "Go ahead? [y/N] ", "Fortfahren? [j/N] ")).strip().lower()
        if answer not in ("y", "yes", "j", "ja"):
            print(_(language, "Nothing was done.", "Es wurde nichts getan."))
            return OK
    result = apply_corrections(plan, runs_dir, reference)
    kept = load(args.catalog)
    after = follow(kept, args.catalog, result.pairs, texts_in(folders_of(args.catalog), Options()))
    if after != kept:
        save(args.catalog, after)
        print(
            _(
                language,
                "Remembered for the folder names of this library, too.",
                "Für die Ordnernamen dieser Bibliothek ebenfalls gemerkt.",
            )
        )
    print(
        _(
            language,
            "Corrected and checked.\n  backup:  {b}\n  to undo: lrkey undo '{j}'",
            "Berichtigt und geprüft.\n  Sicherung:     {b}\n  Zurücknehmen:  lrkey undo '{j}'",
        ).format(b=result.backup, j=result.journal)
    )
    return OK


def _rename(args, language: str) -> int:
    reference = reference_from_index()
    runs_dir = Path(args.runs_dir).expanduser() if args.runs_dir else default_runs_dir()
    stopping = [
        check
        for check in blocking(check_library(args.catalog, runs_dir, reference))
        if check.name not in ONLY_FOR_KEYWORDS
    ]
    if stopping:
        for check in stopping:
            print("  x " + check.message(language))
        return ERROR
    if len(args.folder) != len(args.to):
        raise KeywordCraftError(
            "every --folder needs its --to", "zu jedem --folder gehört ein --to"
        )
    folders, wanted = folders_of(args.catalog), {}
    for text, name in zip(args.folder, args.to):
        asked = key_of(text.replace("\\", "/")).strip("/")
        # The folder itself: `choose` would also take what lies below it.
        hits = [
            folder
            for folder in folders
            if asked in (key_of(folder.path).strip("/"), key_of(folder.full_path).strip("/"))
        ]
        if len(hits) != 1:
            raise KeywordCraftError(
                "{n} folders called {f}; `lrkey folders` lists them".format(n=len(hits), f=text),
                "{n} Ordner namens {f}; `lrkey folders` zeigt sie".format(n=len(hits), f=text),
            )
        wanted[hits[0].id] = name
    plan = plan_renames(args.catalog, wanted)
    for step in plan.steps:
        print("  {o}\n    -> {n}".format(o=step.root + step.old, n=step.root + step.new))
    print(
        _(language, "{n} photograph(s) concerned.", "{n} Foto(s) betroffen.").format(
            n=plan.photographs
        )
    )
    shared = used_elsewhere(plan)
    if shared.using:
        print(
            _(
                language,
                "ATTENTION: also used by, and missing there afterwards: {l}",
                "ACHTUNG: auch benutzt von, und dort danach nicht mehr auffindbar: {l}",
            ).format(l=", ".join(shared.using))
        )
    if shared.unread:
        print(
            _(language, "Could not be asked: {l}", "Nicht geprüft werden konnte: {l}").format(
                l=", ".join(shared.unread)
            )
        )
    if not args.yes:
        answer = input(_(language, "Go ahead? [y/N] ", "Fortfahren? [j/N] ")).strip().lower()
        if answer not in ("y", "yes", "j", "ja"):
            print(_(language, "Nothing was done.", "Es wurde nichts getan."))
            return OK
    result = apply_renames(plan, runs_dir, reference)
    print(
        _(
            language,
            "Renamed and checked.\n  backup:  {b}\n  to undo: lrkey undo '{j}'",
            "Umbenannt und geprüft.\n  Sicherung:     {b}\n  Zurücknehmen:  lrkey undo '{j}'",
        ).format(b=result.backup, j=result.journal)
    )
    return OK


def _runs(args, language: str) -> int:
    found = runs(Path(args.runs_dir).expanduser() if args.runs_dir else default_runs_dir())
    if not found:
        print(_(language, "No run so far.", "Noch kein Lauf."))
    for run in found:
        state = ""
        if run.undone:
            state = _(language, "taken back", "zurückgenommen")
        elif run.interrupted:
            state = _(language, "cut short: please undo", "unterbrochen: bitte zurücknehmen")
        elif not run.finished:
            state = _(language, "changed nothing", "nichts geändert")
        print(
            "  {w}  {c}  {a}  {s}\n      {j}".format(
                w=run.when[:16].replace("T", " "),
                c=Path(run.catalog).stem,
                a=_(language, "{n} folder(s) renamed", "{n} Ordner umbenannt").format(n=run.folders)
                if run.folders
                else _(language, "{n} keyword(s) corrected", "{n} Stichwörter berichtigt").format(
                    n=run.corrected
                )
                if run.corrected
                else run.assignments,
                s=state,
                j=run.journal,
            )
        )
        if args.details:
            told = details(run.journal)
            for old, new in told.renamed:
                print("        {o} -> {n}".format(o=old, n=new))
            for name, count, _made in told.keywords:
                print("        {k}: {n}".format(k=name, n=count))
    return OK


def _undo(args, language: str) -> int:
    journals = [Path(journal).expanduser() for journal in args.journal]
    taken = take_back_all(journals, reference_from_index())
    for result in taken.results:
        _tell_undone(result, language)
    if taken.error is not None:
        if taken.asked > 1:
            print(
                _(
                    language,
                    "{n} of {m} runs taken back, then stopped:",
                    "{n} von {m} Läufen zurückgenommen, dann angehalten:",
                ).format(n=len(taken.results), m=taken.asked)
            )
        raise taken.error
    return OK


def _tell_undone(result, language: str) -> None:
    if isinstance(result, CorrectionResult):
        kept = load(result.catalog)
        before = unfollow(kept, result.pairs)
        if before != kept:
            save(result.catalog, before)
        print(
            _(
                language,
                "{n} keyword(s) of {c} are as they were.",
                "{n} Stichwörter in {c} sind wieder wie vorher.",
            ).format(n=len(result.pairs), c=Path(result.catalog).name)
        )
        return
    if isinstance(result, RenameResult):
        print(
            _(
                language,
                "{n} folder(s) of {c} have their old names back.",
                "{n} Ordner in {c} heißen wieder wie vorher.",
            ).format(n=result.folders, c=Path(result.catalog).name)
        )
        return
    print(
        _(
            language,
            "{n} assignment(s) taken off {c}.",
            "{n} Zuordnung(en) aus {c} entfernt.",
        ).format(n=result.removed, c=Path(result.catalog).name)
    )
    if result.gone_already:
        print(
            _(
                language,
                "{n} were gone already.",
                "{n} waren schon nicht mehr da.",
            ).format(n=result.gone_already)
        )
    if result.keywords_kept:
        print(
            _(
                language,
                "Kept, because they are used elsewhere by now: {k}",
                "Behalten, weil inzwischen anderswo benutzt: {k}",
            ).format(k=", ".join(result.keywords_kept))
        )


def _gui(args, language: str) -> int:
    try:
        from .gui.app import run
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
    return run(language=language, catalog=args.catalog)


HANDLERS = {
    "check": _check,
    "folders": _folders,
    "plan": _plan,
    "names": _names,
    "apply": _apply,
    "keywords": _keywords,
    "correct": _correct,
    "rename": _rename,
    "runs": _runs,
    "undo": _undo,
    "gui": _gui,
}

__all__ = ["add_subcommands", "cmd_key"]
