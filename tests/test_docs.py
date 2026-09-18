"""The documentation has to keep up with the code, in both languages.

Two complete language trees are a project requirement, and the failure mode is
never a missing file -- it is a feature that quietly exists in only one of
them, or in neither. These checks are cheap and they are the reason a reader
can trust the German tree as much as the English one.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from lrcompanion.cli import build_parser
from lrcompanion.folders import ALL_ACTIONS, MISMATCH_ACTIONS
from lrcompanion.rules import PRESETS, TOKEN_NAMES

DOCS = Path(__file__).resolve().parent.parent / "docs"
LANGUAGES = ("en", "de")

#: `--help` is argparse's own and needs no prose.
UNDOCUMENTED_BY_DESIGN = {"--help"}


def tree(language: str) -> str:
    return " ".join(p.read_text(encoding="utf-8") for p in sorted((DOCS / language).glob("*.md")))


@pytest.fixture(scope="module")
def trees():
    return {language: tree(language) for language in LANGUAGES}


@pytest.mark.parametrize("language", LANGUAGES)
@pytest.mark.parametrize("action", sorted(set(ALL_ACTIONS) | set(MISMATCH_ACTIONS)))
def test_every_folder_action_is_documented(trees, language, action):
    assert action in trees[language]


@pytest.mark.parametrize("language", LANGUAGES)
@pytest.mark.parametrize("token", sorted(TOKEN_NAMES))
def test_every_token_is_documented(trees, language, token):
    assert "{{{t}}}".format(t=token) in trees[language]


@pytest.mark.parametrize("language", LANGUAGES)
@pytest.mark.parametrize("preset", sorted(PRESETS))
def test_every_preset_is_documented(trees, language, preset):
    assert preset in trees[language]


def _long_flags() -> list:
    text = build_parser().format_help()
    for action in build_parser()._subparsers._group_actions:  # noqa: SLF001
        for sub in action.choices.values():
            text += sub.format_help()
    return sorted(set(re.findall(r"--[a-z][a-z-]+", text)) - UNDOCUMENTED_BY_DESIGN)


@pytest.mark.parametrize("language", LANGUAGES)
def test_every_command_line_flag_is_documented(trees, language):
    missing = [flag for flag in _long_flags() if flag not in trees[language]]
    assert not missing, missing


#: The packages whose module list the architecture map claims to be complete.
#: Not every directory: ``gui/`` and ``tui/`` are summarised as a line each on
#: purpose, because their contents are an implementation of one thing.
MAPPED_PACKAGES = (
    "lrcompanion",
    "lrcompanion/metasearch",
    "lrcompanion/checkversion",
    "lrcompanion/linkrepair",
    "lrcompanion/suite",
)


@pytest.mark.parametrize("language", LANGUAGES)
def test_the_versioning_example_shows_what_is_actually_current(language):
    """It showed r24.0.1 fifteen revisions later.

    The document explains where the single source of truth lives by quoting
    it; a quotation that has drifted teaches the opposite of what it is there
    for.
    """
    from lrcompanion.version import __version__

    name = "11-versioning.md" if language == "en" else "11-versionierung.md"
    shown = (DOCS / language / name).read_text(encoding="utf-8")
    assert "__version__" in shown
    assert __version__ in shown, "the example still quotes an older revision"


@pytest.mark.parametrize("language", LANGUAGES)
def test_every_module_is_on_the_architecture_map(language):
    """A module the map does not name is a module nobody finds.

    ``bands.py`` and ``drives.py`` were both missing from it, each for a
    revision or two, which is exactly how long it takes for a map to stop
    being read. The map is a hand-kept list beside a directory that grows;
    this is the thing that keeps the two in step.
    """
    name = "09-architecture.md" if language == "en" else "09-architektur.md"
    drawn = (DOCS / language / name).read_text(encoding="utf-8")
    source = Path(__file__).resolve().parent.parent / "src"
    missing = []
    for package in MAPPED_PACKAGES:
        for module in sorted((source / package).glob("*.py")):
            if module.name in ("__init__.py", "__main__.py"):
                continue
            if module.name not in drawn:
                missing.append("{p}/{m}".format(p=package, m=module.name))
    assert not missing, missing


def test_the_status_table_counts_what_the_code_actually_has():
    """The row said 25 tokens and 12 presets for several revisions.

    Nobody noticed, because nothing compared it to anything. A figure written
    into prose is a figure that goes stale; this is the cheapest way to make
    it say so.
    """
    from lrcompanion.rules import PRESETS, TOKEN_SPECS

    english = (DOCS / "en" / "10-development.md").read_text(encoding="utf-8")
    german = (DOCS / "de" / "10-entwicklung.md").read_text(encoding="utf-8")
    assert "{n} tokens, {p} presets".format(n=len(TOKEN_SPECS), p=len(PRESETS)) in english
    assert "{n} Platzhalter, {p} Vorlagen".format(n=len(TOKEN_SPECS), p=len(PRESETS)) in german


@pytest.mark.parametrize("language", LANGUAGES)
def test_both_trees_hold_the_same_documents(language):
    numbers = sorted(p.name.split("-")[0] for p in (DOCS / language).glob("*.md"))
    other = sorted(
        p.name.split("-")[0] for p in (DOCS / ("de" if language == "en" else "en")).glob("*.md")
    )
    assert numbers == other


@pytest.mark.parametrize("language", LANGUAGES)
def test_every_document_carries_the_current_revision(language):
    """Revision *and* build date.

    Checking only the revision let every banner sit on a build date a week old
    through two releases: the bump script replaces the version string, and the
    date beside it was nobody's business.
    """
    from lrcompanion.version import __build_date__, __version__

    wanted = ("r{v}".format(v=__version__), __build_date__)
    stale = [
        "{n}: {w}".format(n=p.name, w=w)
        for p in (DOCS / language).glob("*.md")
        for w in wanted
        if w not in p.read_text(encoding="utf-8")
    ]
    assert not stale, stale


# -- the history must not fall behind again ----------------------------------


def released_revisions() -> list:
    """Every version the changelog records as released."""
    changelog = (DOCS.parent / "CHANGELOG.md").read_text(encoding="utf-8")
    return sorted(set(re.findall(r"^## \[(\d+\.\d+\.\d+)\]", changelog, re.M)))


@pytest.mark.parametrize("language", LANGUAGES)
def test_the_history_names_every_released_revision(language):
    """It had drifted to covering eighteen of thirty-nine before anyone looked.

    The changelog says what changed and was kept current because releasing
    touches it; the history says why and was not, because nothing forced it.
    This is what forces it.
    """
    name = "12-history.md" if language == "en" else "12-historie.md"
    text = (DOCS / language / name).read_text(encoding="utf-8")
    missing = [v for v in released_revisions() if "r{v}".format(v=v) not in text]
    assert not missing, missing


def test_the_changelog_names_every_tagged_revision():
    """A release without a changelog entry is a release nobody can read about.

    Skipped where git is not there to ask. A slim container has no git binary,
    and the check then failed for a reason that had nothing to do with the
    documentation -- so CI ran red for two revisions while the thing being
    guarded was fine. The `docs` job runs this for real.
    """
    import shutil
    import subprocess

    if shutil.which("git") is None:  # pragma: no cover - depends on the machine
        pytest.skip("no git to ask for the tags")
    tags = subprocess.run(
        ["git", "tag"], capture_output=True, text=True, cwd=str(DOCS.parent)
    ).stdout.split()
    if not tags:  # pragma: no cover - a source checkout without tags
        pytest.skip("no tags in this checkout")
    released = set(released_revisions())
    missing = [t for t in tags if t.lstrip("v") not in released]
    assert not missing, missing


#: Links into the repository, as opposed to the web.
LOCAL_LINK = re.compile(r"\[[^\]]*\]\(([^)#\s]+)(?:#[^)]*)?\)")
ROOT = DOCS.parent


def _linking_files():
    yield from sorted(DOCS.rglob("*.md"))
    for name in ("README.md", "README.de.md", "CHANGELOG.md"):
        yield ROOT / name


def test_no_document_points_at_a_file_that_is_not_there():
    """Link rot is invisible until a reader hits it, and then it is embarrassing.

    Renaming a document is the usual cause -- the two language trees are moved
    together but the links between them are not.
    """
    broken = []
    for path in _linking_files():
        for target in LOCAL_LINK.findall(path.read_text(encoding="utf-8")):
            if target.startswith(("http://", "https://", "mailto:")):
                continue
            if not (path.parent / target).resolve().exists():
                broken.append("{p} -> {t}".format(p=path.relative_to(ROOT), t=target))
    assert not broken


def test_the_site_offers_every_document():
    """A document missing from the navigation exists but cannot be found.

    Read with a regular expression rather than a YAML parser: the site is built
    by CI, and the test suite should not need the documentation extra to run.
    """
    nav = (ROOT / "mkdocs.yml").read_text(encoding="utf-8")
    listed = set(re.findall(r"((?:en|de)/[0-9a-z-]+\.md)", nav))
    present = {
        "{d}/{n}".format(d=language, n=path.name)
        for language in LANGUAGES
        for path in (DOCS / language).glob("*.md")
    }
    assert present - listed == set()


def _generic_prompt(language: str) -> str:
    """The fenced block in 14-prompts.md that is fed to another assistant."""
    name = "14-prompts.md"
    text = (DOCS / language / name).read_text(encoding="utf-8")
    start = text.index("````text")
    return text[start : text.index("````", start + 8)]


def test_the_generic_prompt_is_the_same_in_both_trees():
    """It is deliberately English in both, so it must not drift apart.

    It carries the hard-won findings -- schema facts, the pitfalls that cost a
    revision each -- and a reader of the German page getting an older set of
    them would be worse than the page not existing.
    """
    assert _generic_prompt("en") == _generic_prompt("de")


@pytest.mark.parametrize("language", LANGUAGES)
def test_the_generic_prompt_keeps_up_with_what_was_learned(language):
    """A findings list nobody adds to is a findings list nobody trusts.

    One phrase per revision that produced a transferable lesson. It fails when
    the prompt is left behind, which is exactly when nobody would notice.
    """
    # Whitespace-normalised: the prompt is wrapped prose, and a phrase that
    # happens to straddle a line break is still there.
    prompt = " ".join(_generic_prompt(language).split())
    for phrase in (
        "hasDevelopAdjustmentsEx",  # r29: the obvious column is null
        "not a stable identity",  # r30: curation keyed by the source's own id
        "wildcard in SQL `LIKE`",  # r28: LR_Master also matched LRxMaster
        "own selection out of its own count",  # r28: how a value list is counted
        "GlobalPreferences.plist",  # r30: what the machine's language really is
    ):
        assert phrase in prompt, phrase


def test_the_documented_clone_directory_is_the_one_git_makes():
    """`git clone <repo>` makes a directory named after the repository.

    Every page said `cd LR-FolderCraft` after cloning LR-CompanionSuite, which
    fails at step two of the installation instructions -- since the rename in
    r20.0.0, in ten places including both READMEs.
    """
    pages = [DOCS.parent / "README.md", DOCS.parent / "README.de.md"]
    pages += sorted(DOCS.rglob("*.md"))
    # The command itself, on its own line in a code block -- not the history
    # entry that names the mistake in passing.
    command = re.compile(r"^\s*cd LR-FolderCraft\s*$", re.M)
    wrong = [p.name for p in pages if command.search(p.read_text(encoding="utf-8"))]
    assert not wrong, wrong
