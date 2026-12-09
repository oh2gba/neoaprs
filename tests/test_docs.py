"""Tests for the documents: docs/development.md mentions what exists, the README is complete, the
operator manual (docs/manual/) uses plain words, and the generated tables match the code.
"""

import re
import shutil
import subprocess
from pathlib import Path

import pytest

from neoaprs.config import BY_KEY
from neoaprs.configradios import FLAT_HOMES
from tests.support import archdoc, settingsdoc
from tests.support.ptyline import posix_only

# (the repository's documents, checked with git and the shell scripts: a development check, not the
# product)
pytestmark = posix_only

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
MANUAL_DIR = ROOT / "docs" / "manual"
DEVELOPMENT = (ROOT / "docs" / "development.md").read_text(encoding="utf-8")


def tracked() -> list[str]:
    if shutil.which("git") is None:
        pytest.skip("needs git")
    done = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, text=True, check=True)
    return [p for p in done.stdout.split("\0") if p and (ROOT / p).exists()]


def section(text: str, heading: str) -> str:
    """The text under a heading line (any level) up to the next heading of the same or a higher
    level."""
    level = len(re.match(r"#+", heading).group(0))  # type: ignore[union-attr]
    body = text.split(f"\n{heading}\n", 1)[1]
    return re.split(rf"^#{{1,{level}}} ", body, maxsplit=1, flags=re.M)[0]


def test_every_stage_of_scripts_check_is_in_the_table_of_the_development_guide() -> None:
    script = (ROOT / "scripts" / "check").read_text(encoding="utf-8")
    stages = re.search(r"^STAGES=\(([^)]*)\)", script, re.M).group(1).split()  # type: ignore[union-attr]
    # The stages that run only by name: after the default ones in the table
    extra = re.search(r"^EXTRA_STAGES=\(([^)]*)\)", script, re.M).group(1).split()  # type: ignore[union-attr]
    assert len(stages) >= 5
    missing = [name for name in stages + extra if f"| `{name}` |" not in DEVELOPMENT]
    assert not missing, f"scripts/check has stages that docs/development.md does not describe: {missing}"
    rows = re.findall(r"^\| `([\w-]+)` \| [^|]*\|$", section(DEVELOPMENT, "### The stages of scripts/check"), re.M)
    assert rows == stages + extra, (
        "the table of stages is the stages of scripts/check, in order, the ones that run only by name last"
    )


def test_every_top_level_folder_and_file_is_in_the_map_of_the_repository() -> None:
    entries = {p.split("/", 1)[0] for p in tracked()}
    map_of_the_folder = section(DEVELOPMENT, "## What is in the folder")
    missing = []
    for name in sorted(entries - {"README.md", ".gitignore"}):
        is_folder = any(p.startswith(name + "/") for p in tracked())
        if (
            f"`{name}/`" not in map_of_the_folder
            and f"`{name}`" not in map_of_the_folder
            and not (is_folder and f"`{name}/" in map_of_the_folder)
        ):
            missing.append(name)
    assert not missing, f"not in docs/development.md ('What is in the folder'): {missing}"


def test_every_folder_of_tests_and_docs_is_in_the_map_of_the_repository() -> None:
    map_of_the_folder = section(DEVELOPMENT, "## What is in the folder")
    folders = sorted(
        {"/".join(p.split("/")[:2]) for p in tracked() if p.split("/")[0] in ("tests", "docs") and p.count("/") >= 2}
    )
    missing = [
        f for f in folders if f"`{f.split('/')[1]}/`" not in map_of_the_folder and f"`{f}/`" not in map_of_the_folder
    ]
    assert not missing, f"not in the map of docs/development.md: {missing}"


def test_every_script_is_named_in_the_development_guide() -> None:
    names = [p.name for p in (ROOT / "scripts").iterdir() if p.is_file()]
    missing = [n for n in names if f"scripts/{n}" not in DEVELOPMENT]
    assert not missing, f"docs/development.md does not name: {missing}"


ENVIRONMENT = re.compile(r"(?<![A-Za-z_])NEOAPRS_[A-Z][A-Z_]*[A-Z]")


def used_variables() -> dict[str, str]:
    """Every NEOAPRS_* name in the code, the scripts, the units and the tests (text files only),
    with a file that uses it."""
    found: dict[str, str] = {}
    for rel in tracked():
        path = ROOT / rel
        if (
            rel.split("/", 1)[0] in ("neoaprs", "scripts", "tests", "systemd", "packaging")
            or rel == "ui/vite.config.ts"
        ) and rel != "tests/test_docs.py":
            if path.suffix in ("", ".py", ".sh", ".in", ".service", ".timer", ".ts") and path.is_file():
                for name in ENVIRONMENT.findall(path.read_text(errors="ignore")):
                    found.setdefault(name, rel)
    return found


def table_variables() -> set[str]:
    section = (
        (ROOT / "CONVENTIONS.md")
        .read_text(encoding="utf-8")
        .split("## Environment variables\n", 1)[1]
        .split("\n## ", 1)[0]
    )
    return {
        name for row in section.splitlines() if row.startswith("| `") for name in ENVIRONMENT.findall(row.split("|")[1])
    }


def test_every_environment_variable_in_use_is_in_the_one_table_of_the_conventions() -> None:
    used = used_variables()
    assert len(used) >= 5
    missing = {name: rel for name, rel in used.items() if name not in table_variables()}
    assert not missing, f"CONVENTIONS.md, 'Environment variables', does not name {missing}"
    unused = sorted(table_variables() - set(used))
    assert not unused, f"the table names variables that nothing uses: {unused}"


def test_the_manual_and_the_development_guide_send_the_reader_to_the_table_of_environment_variables() -> None:
    pointer = re.compile(r'table "Environment variables" of \[?`CONVENTIONS.md`')
    assert pointer.search(DEVELOPMENT)
    assert any(pointer.search(text) for text in operator_docs().values())


def test_the_commands_of_the_readme_and_the_manuals_run_scripts_that_exist() -> None:
    blocks = re.findall(r"```bash\n(.*?)```", README + DEVELOPMENT + "".join(operator_docs().values()), re.S)
    called = {m for block in blocks for m in re.findall(r"(?:^|[\s(])(scripts/[A-Za-z0-9_.-]+)", block)}
    assert len(called) >= 1
    gone = sorted(c for c in called if not (ROOT / c).exists())
    assert not gone, f"README.md or a manual runs scripts that are not there: {gone}"


# ---- the front page: its pictures and links are there, and it names the licence the project has --


def test_the_pictures_and_links_of_the_readme_are_files_that_are_there() -> None:
    targets = re.findall(r"\]\(([^)\s]+)\)", README)
    local = [t.split("#", 1)[0] for t in targets if not t.startswith(("http://", "https://", "mailto:", "#"))]
    assert len([t for t in local if t.endswith(".png")]) >= 2, "the README shows the page in at least two pictures"
    gone = sorted(t for t in local if not (ROOT / t).is_file())
    assert not gone, f"README.md points to files that are not there: {gone}"


def test_the_readme_names_the_licence_the_license_file_and_pyproject_have() -> None:
    licence = re.search(r'^license = "([^"]+)"', (ROOT / "pyproject.toml").read_text(encoding="utf-8"), re.M)
    assert licence and licence.group(1) in README, "README.md names the licence of pyproject.toml"
    text = (ROOT / "LICENSE").read_text(encoding="utf-8")
    assert (
        text.startswith(
            "                    GNU GENERAL PUBLIC LICENSE\n                       Version 3, 29 June 2007"
        )
        and "END OF TERMS AND CONDITIONS" in text
    )
    assert licence.group(1).startswith("GPL-3.0")


# ---- the documents are kept true: what they name is there ----

PATH_IN_BACKTICKS = re.compile(r"`((?:neoaprs|tests|scripts|docs|systemd)/[\w./-]*[\w])/?`")
ROADMAPS = {"ROADMAP.md"}  # a roadmap names what does not exist yet


def current_docs() -> list[str]:
    return [p for p in tracked() if p.endswith(".md") and p not in ROADMAPS]


def names_that_are_not_there(text: str, files: set[str]) -> list[str]:
    """The lines that put in backticks a path under neoaprs/, tests/, scripts/, docs/ or systemd/
    that the tree does not have. A path with a star is a pattern."""
    folders = {"/".join(p.split("/")[:n]) for p in files for n in range(1, p.count("/") + 1)}
    found = []
    # (the generated blocks are held against the code, not against the tree)
    for line in settingsdoc.BLOCK.sub("", archdoc.BLOCK.sub("", text)).splitlines():
        for name in PATH_IN_BACKTICKS.findall(line):
            if "*" not in name and name not in files and name + ".py" not in files and name not in folders:
                found.append(f"{name}: {line.strip()[:100]}")
    return found


def test_every_path_a_current_document_puts_in_backticks_is_in_the_tree() -> None:
    files = set(tracked())
    docs = current_docs()
    assert {
        "README.md",
        "docs/manual/README.md",
        "docs/development.md",
        "docs/daemon.md",
        "docs/ARCHITECTURE.md",
    } <= set(docs)
    found = [
        f"{rel}: {line}"
        for rel in docs
        for line in names_that_are_not_there((ROOT / rel).read_text(encoding="utf-8"), files)
    ]
    assert not found, (
        "documents name files that are not there (bring the text up to date, or move what is planned to ROADMAP.md):\n"
        + "\n".join(found)
    )


def test_a_path_that_is_not_there_is_found_and_a_pattern_is_not() -> None:
    files = {"neoaprs/clock.py", "tests/test_x.py"}
    text = "`neoaprs/clock.py` and `tests/` are there; `neoaprs/gone.py` is not.\n`neoaprs/web/*` and `tests/support/*.py` are patterns.\n"
    assert names_that_are_not_there(text, files) == [
        "neoaprs/gone.py: `neoaprs/clock.py` and `tests/` are there; `neoaprs/gone.py` is not."
    ]


def operator_docs() -> dict[str, str]:
    """The manual for the person who runs NeoAPRS, a file at a time (the file name to its text)."""
    return {p.name: p.read_text(encoding="utf-8") for p in sorted(MANUAL_DIR.glob("*.md"))}


def sentences(paragraph: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", paragraph) if len(s.strip()) > 40]


def test_no_paragraph_of_a_document_says_a_sentence_twice() -> None:
    """A merge that joined two versions of a paragraph leaves its end twice."""
    twice = []
    for rel in current_docs():
        for paragraph in re.split(r"\n\s*\n", (ROOT / rel).read_text(encoding="utf-8")):
            if paragraph.lstrip().startswith("|"):
                continue
            found = sentences(paragraph)
            twice += [f"{rel}: {s[:80]}" for s in found if found.count(s) > 1]
    assert not twice, twice


ARCHITECTURE = ROOT / "docs" / "ARCHITECTURE.md"


def test_the_tables_of_the_architecture_document_are_the_data_of_the_architecture_test() -> None:
    stale = archdoc.stale_blocks(ARCHITECTURE.read_text(encoding="utf-8"))
    assert stale == [], f"docs/ARCHITECTURE.md: out of date: {stale}; run  .venv/bin/python scripts/doc-arch --write"


def test_the_architecture_document_names_every_part_the_composition_root_makes() -> None:
    attributes = re.findall(
        r"^        self\.(\w+)\b.*?=", (ROOT / "neoaprs" / "app.py").read_text(encoding="utf-8"), re.M
    )
    parts = [a for a in attributes if a not in ("running", "debug", "clock", "data_dir")]
    assert len(parts) >= 3
    missing = [
        a
        for a in parts
        if f"`{a}`" not in ARCHITECTURE.read_text(encoding="utf-8")
        and f"(`{a}`)" not in ARCHITECTURE.read_text(encoding="utf-8")
    ]
    assert not missing, f"docs/ARCHITECTURE.md ('The composition root') does not name {missing}"


# the manual for the person who runs NeoAPRS: short paragraphs, plain words, no code names, no
# Version numbers, a table of settings made from the code.

# characters of one paragraph or one item of a list (a table and a code block are not text)
PARAGRAPH_MAX = 600


def paragraphs(text: str) -> list[str]:
    """The paragraphs and the items of the lists of a Markdown text, each as one line; headings,
    tables, comments and code blocks are left out."""
    found: list[list[str]] = []
    current: list[str] = []
    fenced = False
    for line in text.splitlines():
        if line.startswith("```"):
            fenced = not fenced
            found.append(current)
            current = []
        elif fenced:
            continue
        elif not line.strip() or line.startswith(("|", "<!--", "#")):
            found.append(current)
            current = []
        else:
            if re.match(r"\s*([-*]|\d+\.)\s", line):
                found.append(current)
                current = []
            current.append(line.strip())
    found.append(current)
    return [" ".join(lines) for lines in found if lines]


def test_a_paragraph_is_found_and_a_table_and_a_code_block_are_not() -> None:
    text = "# Title\n\nOne paragraph\nover two lines.\n\n| a | b |\n|---|---|\n| long | row |\n\n```\ncode code\n```\n\n- an item\n  goes on\n- another\n"
    assert paragraphs(text) == ["One paragraph over two lines.", "- an item goes on", "- another"]


def test_no_paragraph_of_the_manual_is_long() -> None:
    long = [
        f"{name}: {len(p)} characters: {p[:70]}..."
        for name, text in operator_docs().items()
        for p in paragraphs(text)
        if len(p) > PARAGRAPH_MAX
    ]
    assert not long, (
        f"split these into shorter paragraphs or a list (at most {PARAGRAPH_MAX} characters, tables and code blocks apart):\n"
        + "\n".join(long)
    )


VERSION_LITERAL = re.compile(r"(?<![\d.])\d+\.\d+\.\d+(?![\d.])")


def test_the_manual_names_no_version_number() -> None:
    """A file name or a command that has a version in it says `<version>`; the manual then needs no
    change at a release. (An address of four numbers is no version.)"""
    found = [f"{name}: {m.group(0)}" for name, text in operator_docs().items() for m in VERSION_LITERAL.finditer(text)]
    assert not found, f"write <version> instead of a number: {found}"


# a radio's keys of the versions before the radios were stored
KEYS_OF_BEFORE = sorted({key for key, setting in BY_KEY.items() if setting.attr in FLAT_HOMES} | {"tnc/enter_kiss"})


def test_the_manual_names_a_radios_setting_by_its_own_key_and_a_key_of_before_only_where_it_says_it_is_none_any_more() -> (
    None
):
    """`neoaprs db set` refuses an old flat key of a radio's setting (`tnc/profile`, `serial/port`,
    `beacon/path`, `digi/enabled` ...): the manual names the radio's own key (`radio/<id>/path`) or
    its type, and an old key only in the paragraph that says they are no settings any more."""
    found = [
        f"{name}: `{key}` in {p[:70]}..."
        for name, text in operator_docs().items()
        for p in paragraphs(text) + [line for line in text.splitlines() if line.startswith("|")]
        for key in KEYS_OF_BEFORE
        if f"`{key}`" in p and "are no settings any more" not in p
    ]
    assert not found, "name the radio's own key, radio/<id>/<key>, or its type:\n" + "\n".join(found)


ALLOWED_NAMES = {"neoaprs.service"}  # (the unit's file name is something an operator may see)
CODE_NAMES = re.compile(
    r"\buse[A-Z]\w*|\b\w+\.(?:vue|ts|py|js)\b|`(?:neoaprs|ui|tests|scripts)/[^`]*`|\b[a-z]+[A-Z]\w*\("
)


def test_the_manual_names_no_component_composable_function_or_source_file() -> None:
    """The person who runs NeoAPRS reads about the page and the daemon, not about their source; that
    is docs/development.md and docs/daemon.md."""
    found = []
    for name, text in operator_docs().items():
        outside_code = re.sub(r"```.*?```", "", text, flags=re.S)
        found += [f"{name}: {m.group(0)}" for m in CODE_NAMES.finditer(outside_code) if m.group(0) not in ALLOWED_NAMES]
    assert not found, f"move these to docs/development.md or docs/daemon.md, or say them in plain words: {found}"


def test_the_manual_gives_the_taps_that_put_the_page_on_a_phones_home_screen_in_one_place() -> None:
    """One act, one set of steps: the taps are in network.md under "On a phone", and another place
    of the manual links there instead of telling them in other words."""
    on_a_phone = section(operator_docs()["network.md"], "### On a phone")
    assert re.search(r"add to home screen", on_a_phone, re.I)
    elsewhere = [
        f"{name}: {line[:70]}"
        for name, text in operator_docs().items()
        for line in text.splitlines()
        if re.search(r"add to home screen", line, re.I) and line not in on_a_phone
    ]
    assert not elsewhere, f"link to network.md#on-a-phone instead: {elsewhere}"


def catalogue_text(area: str, message: str) -> str:
    """The English of a message of the page's catalogue (ui/src/i18n/en/<area>.ts)."""
    source = (ROOT / "ui" / "src" / "i18n" / "en" / f"{area}.ts").read_text(encoding="utf-8")
    return re.search(rf'^  "{re.escape(message)}": "([^"]*)",$', source, re.M).group(1)  # type: ignore[union-attr]


def test_the_manual_and_the_readme_say_of_the_sound_card_type_what_the_program_offers_and_where() -> None:
    from neoaprs.direwolf import TX_GAIN_MAX_DB, TX_GAIN_MIN_DB
    from neoaprs.radiotypes import type_of, unavailable_types

    # as Add radio's list says them under the headings of their bands: a capital first
    names = [catalogue_text("radio", f"radio.type.{key}").capitalize() for key in ("direwolf", "direwolf_300")]
    sound = section(operator_docs()["radio.md"], "### Sound card")
    assert all(f"*{name}*" in sound for name in names) and f"from {TX_GAIN_MIN_DB} to {TX_GAIN_MAX_DB} dB" in sound, (
        "the types by the page's names, and the transmit level's range"
    )
    assert type_of("direwolf").systems == {"linux", "win32"} and unavailable_types("darwin") == (
        "direwolf",
        "direwolf-300",
    )
    assert (
        "On Windows and Linux NeoAPRS carries Direwolf" in sound and "On a Mac there are no *Sound card* types" in sound
    )
    assert (
        "on Windows and Linux Direwolf" in README and "Direwolf by John Langner, WB2OSZ (GPL-2.0-or-later)" in README
    ), "the downloads that carry it, and its credit"
    assert (
        "and all but the Mac's also carry Direwolf for a packet radio on a sound card" in operator_docs()["install.md"]
    ), "the downloads that carry it, the Mac's alone without"


def test_the_manual_names_the_phone_code_by_the_pages_words_and_the_windows_window_by_the_shell_the_program_chooses() -> (
    None
):
    from neoaprs.desktop import shell

    network = operator_docs()["network.md"]
    label = catalogue_text("phone", "phone.code.label")
    assert f"- **{label}**: a code" in network and "### On a phone" in network, (
        "the row of Settings, Web page, as the page calls it"
    )
    everything = lambda name: object()  # noqa: E731  (every toolkit imports)
    assert shell.choose("win32", everything, runtime=lambda: True, environ={}).module == shell.WEB_SHELL
    assert shell.choose("darwin", everything, environ={}).module == shell.WEB_SHELL
    toolkit = section(operator_docs()["desktop.md"], "## Which toolkit")
    assert (
        "**Windows:** pywebview, which uses the Edge engine" in toolkit
        and "**Linux and macOS:** pywebview on the system's own web view" in toolkit
    )


def test_the_contents_of_the_manual_list_every_file_of_it() -> None:
    contents = operator_docs()["README.md"]
    listed = set(re.findall(r"\]\(([\w-]+\.md)\)", contents)) - {"README.md"}
    assert listed == set(operator_docs()) - {"README.md"}


def heading_anchors(text: str) -> set[str]:
    """The anchors GitHub makes of the headings of a Markdown text (outside code blocks): lower
    case, punctuation gone, blanks to hyphens."""
    outside_code = re.sub(r"```.*?```", "", text, flags=re.S)
    return {
        re.sub(r"[^\w -]", "", h.replace("`", "").lower()).replace(" ", "-")
        for h in re.findall(r"^#+ (.+)$", outside_code, re.M)
    }


def test_a_link_to_a_heading_of_a_document_goes_to_a_heading_that_is_there() -> None:
    broken = []
    for rel in current_docs():
        base = (ROOT / rel).parent
        text = (ROOT / rel).read_text(encoding="utf-8")
        for target, anchor in re.findall(r"\]\(([^)\s#]+\.md)?#([\w-]+)\)", text):
            where = (base / target).resolve() if target else ROOT / rel
            if not where.is_file() or anchor not in heading_anchors(where.read_text(encoding="utf-8")):
                broken.append(f"{rel}: {target}#{anchor}")
    assert not broken, broken


SETTINGS_DOC = MANUAL_DIR / "settings.md"


def test_the_table_of_settings_is_made_from_the_settings_of_the_program() -> None:
    stale = settingsdoc.stale_blocks(SETTINGS_DOC.read_text(encoding="utf-8"))
    assert stale == [], (
        f"docs/manual/settings.md: out of date: {stale}; run  .venv/bin/python scripts/doc-settings --write"
    )


def test_every_setting_has_its_words_and_no_words_are_left_for_a_setting_that_is_gone() -> None:
    assert settingsdoc.undescribed() == [], (
        "tests/support/settingsdoc.py: DESCRIPTIONS and the settings (neoaprs/cli/radiosettings.py SHOWN_KEYS) differ"
    )
    rows = settingsdoc.blocks_of(SETTINGS_DOC.read_text(encoding="utf-8"))["settings"].count("\n| `")
    assert rows == len(settingsdoc.SHOWN_KEYS), (
        "a row for every setting the command line shows (a radio's own are the radios' table)"
    )


def test_the_settings_the_table_says_only_the_command_line_changes_are_the_ones_the_page_does_not_show() -> None:
    """ui/src/lib/settings.ts has the list (NOT_ON_THE_PAGE); the table says `neoaprs db set` only
    for the same keys."""
    source = (ROOT / "ui" / "src" / "lib" / "settings.ts").read_text(encoding="utf-8")
    hidden = set(
        re.findall(r'"([a-z_]+/[a-z_]+)"', re.search(r"NOT_ON_THE_PAGE[^=]*=\s*\[(.*?)\]", source, re.S).group(1))
    )  # type: ignore[union-attr]
    said = {key for key, (where, _) in settingsdoc.DESCRIPTIONS.items() if where == settingsdoc.DB_ONLY}
    hidden_settings = hidden & set(settingsdoc.cfg.KEYS)
    assert said == hidden_settings, f"the page hides {sorted(hidden_settings)}, the table says {sorted(said)}"


def test_no_radio_setting_with_a_send_on_tick_on_the_page_is_said_to_be_command_line_only() -> None:
    ticks = {
        key
        for path in (ROOT / "ui" / "src" / "components").glob("*.vue")
        for key in re.findall(r'useSendOn\("([a-z_]+)"', path.read_text(encoding="utf-8"))
    }
    said = {key for key, (where, _) in settingsdoc.RADIO_DESCRIPTIONS.items() if where == settingsdoc.DB_ONLY}
    assert ticks, "the page's Send on ticks were not found"
    assert not ticks & said, f"the page ticks {sorted(ticks & said)}, the radios' table says `neoaprs db set` only"
