"""Tests for `server/deploy.sh`, which uploads only what git tracks, and for the login the scripts of
server/ share (`server/lib.sh`): a made-up repository, settings file and stand-ins for the secrets
manager and curl. The real server is never contacted."""

import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from tests.support.ptyline import posix_only
from tests.support.serverlogin import (
    KEY_ENTRY,
    LOGIN,
    LOGIN_ENTRY,
    PASSWORD,
    TOKEN,
    USER,
    copy_script,
    login_entries,
    write_bws,
    write_settings,
)

pytestmark = posix_only

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "server" / "deploy.sh"
MADE_UP = PASSWORD
HOST = "sftp://host.invalid:2222"
CURL = """#!/usr/bin/env bash
printf '%s\\n' "=== curl" "$@" >> "$CURL_ARGS"
for a in "$@"; do case "$a" in "rm "*) if [ -e "$CURL_ARGS.rm-fails" ]; then exit 21; fi ;; esac; done
for a in "$@"; do case "$a" in */claude.key) if [ -f "$a" ]; then cp "$a" "$CURL_ARGS.key"; fi ;; esac; done
"""
PACK_SCRIPT = """import sys
from pathlib import Path
if sys.argv[1:] == ["--languages"]:
    print("en\\nfi")
    sys.exit(0)
out = Path(sys.argv[1])
out.write_text("THE PACK\\n")
(out.parent / "lang").mkdir()
for code in ("en", "fi"):
    (out.parent / "lang" / f"{code}.txt").write_text(f"WORDS {code}\\n")
"""
# scripts/site-check's stand-in: notes the address it was given; a file `site-wrong` beside the repository is a finding
SITE_CHECK_SCRIPT = """import sys
from pathlib import Path
here = Path(__file__).resolve().parent.parent.parent
(here / "site-checked.txt").write_text(" ".join(sys.argv[1:]))
if (here / "site-wrong").exists():
    print("keyed chats unguarded: /neo/c/probe (status 200, it must be 404)")
    sys.exit(1)
"""
KEYED = {**login_entries(), KEY_ENTRY: "sk-made-up-key"}
TRACKED = [
    "server/version.php",
    "server/latest.php",
    "server/log/.htaccess",
    "server/neo/.htaccess",
    "server/neo/support/send.php",
    "server/neo/private/.htaccess",
    "server/neo/private/keep/.htaccess",
    "server/neo/lang/fi.txt",
    "site/index.html",
    "site/shots/a.png",
    "site/signals/a.wav",
    "site/gone.html",
]
LEFT_OUT = [
    "site/draft.html",
    "server/neo/private/leaked.txt",
    "site/notes/ignored.txt",
    "server/neo/support/send.php.orig",
]


def git(repo: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-C", str(repo), *args],
        check=True,
        capture_output=True,
        env={"PATH": os.environ["PATH"], "HOME": str(repo.parent)},
    )


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """A repository of its own with the script in server/, the tracked files, a deleted tracked one,
    an untracked and an ignored one."""
    made = tmp_path / "repo"
    made.mkdir()
    for name in TRACKED + LEFT_OUT:
        path = made / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"{name}\n", encoding="utf-8")
    shutil.copy(SCRIPT, made / "server" / "deploy.sh")
    shutil.copy(ROOT / "server" / "lib.sh", made / "server" / "lib.sh")
    (made / "scripts").mkdir()
    (made / "scripts" / "neo-pack").write_text(PACK_SCRIPT, encoding="utf-8")
    (made / "scripts" / "site-check").write_text(SITE_CHECK_SCRIPT, encoding="utf-8")
    (made / ".gitignore").write_text("site/notes/\n", encoding="utf-8")
    git(made, "init", "-q")
    git(made, "add", "--", *TRACKED, "server/deploy.sh", "server/lib.sh", ".gitignore")
    (made / "site" / "gone.html").unlink()
    return made


@pytest.fixture
def tools(tmp_path: Path) -> Path:
    folder = tmp_path / "tools"
    write_bws(folder, login_entries())
    (folder / "curl").write_text(CURL, encoding="utf-8")
    (folder / "curl").chmod(0o755)
    write_settings(tmp_path / "conf")
    return folder


def keyed(tools: Path, *more: str) -> None:
    """The settings name Neo's key, and the stand-in lists it."""
    write_bws(tools, KEYED)
    conf = tools.parent / "conf"
    write_settings(
        conf, [f"TOKEN_FILE={conf / 'secrets'}", f"LOGIN_ENTRY={LOGIN_ENTRY}", f"NEO_KEY_ENTRY={KEY_ENTRY}", *more]
    )


def sessions(args: list[str]) -> list[list[str]]:
    """The arguments of each start of curl, in order."""
    out: list[list[str]] = []
    for a in args:
        if a == "=== curl":
            out.append([])
        else:
            out[-1].append(a)
    return out


def run(repo: Path, tools: Path, *args: str) -> tuple[subprocess.CompletedProcess[str], list[str]]:
    sent = repo.parent / "curl-args.txt"
    env = {
        "PATH": f"{tools}:{os.environ['PATH']}",
        "HOME": str(repo.parent),
        "NEOAPRS_SERVER_SETTINGS": str(repo.parent / "conf" / "settings"),
        "CURL_ARGS": str(sent),
        "BWS": str(tools / "bws"),
        # (a folder whose .git is gone is no checkout, even inside one: --basetemp under work/
        # puts it in this tree)
        "GIT_CEILING_DIRECTORIES": str(repo.parent),
        "TMPDIR": str(repo.parent),
    }
    done = subprocess.run(
        ["bash", str(repo / "server" / "deploy.sh"), *args], capture_output=True, text=True, env=env, timeout=60
    )
    return done, sent.read_text(encoding="utf-8").splitlines() if sent.exists() else []


def test_the_site_upload_has_the_tracked_files_and_not_an_untracked_ignored_or_deleted_one(
    repo: Path, tools: Path
) -> None:
    done, args = run(repo, tools, "--site")
    assert done.returncode == 0, done.stderr
    pairs = list(zip(args, args[1:], strict=False))
    sent = [Path(a).relative_to(repo).as_posix() for flag, a in pairs if flag == "-T" and Path(a).is_relative_to(repo)]
    assert [to for t, local, to in zip(args, args[1:], args[2:]) if t == "-T" and Path(local).name == "pack.txt"] == [
        f"{HOST}/private/keep/pack.txt"
    ], "the pack goes to the closed folder of the site"
    assert "-*chmod 600 /private/keep/pack.txt" in args
    langs = [to for t, local, to in zip(args, args[1:], args[2:]) if t == "-T" and Path(local).parent.name == "lang"]
    assert langs == [f"{HOST}/private/keep/lang/en.txt", f"{HOST}/private/keep/lang/fi.txt"], "beside the pack"
    assert "-*chmod 600 /private/keep/lang/fi.txt" in args
    assert f"{HOST}/lang/fi.txt" not in args, "the guidance goes up inside the language files only"
    assert "no key of Neo" in done.stderr and not any(a.endswith("claude.key") for a in args)
    expected = {
        "server/version.php",
        "server/latest.php",
        "server/log/.htaccess",
        "site/index.html",
        "site/shots/a.png",
        "site/signals/a.wav",
        "server/neo/.htaccess",
        "server/neo/support/send.php",
        "server/neo/private/.htaccess",
        "server/neo/private/keep/.htaccess",
    }
    assert set(sent) == expected
    for name in LEFT_OUT + ["site/gone.html"]:
        assert name not in sent and not any(name in a for a in args if not a.startswith("-")), name


def test_the_site_upload_ends_by_asking_the_live_site_and_a_finding_fails_it_loudly(repo: Path, tools: Path) -> None:
    done, _ = run(repo, tools, "--site")
    assert done.returncode == 0, done.stderr
    assert (repo.parent / "site-checked.txt").read_text() == "https://neo.oh2gba.eu"
    (repo.parent / "site-wrong").touch()
    done, _ = run(repo, tools, "--site")
    assert done.returncode == 1 and "FAILED: scripts/site-check found the live site wrong" in done.stderr
    assert "/neo/c/probe" in done.stdout
    (repo.parent / "site-checked.txt").unlink()
    done, _ = run(repo, tools)
    assert done.returncode == 0 and not (repo.parent / "site-checked.txt").exists(), "the version page alone: no check"


def test_the_files_it_leaves_out_are_named_and_the_tracked_ones_are_not(repo: Path, tools: Path) -> None:
    done, _ = run(repo, tools, "--site")
    said = done.stderr.splitlines()
    for name in (
        "site/draft.html",
        "server/neo/private/leaked.txt",
        "site/notes/ignored.txt",
        "server/neo/support/send.php.orig",
    ):
        assert f"skipped, not tracked by git: {repo}/{name}" in said, name
    assert len([line for line in said if line.startswith("skipped")]) == 4, "each is named once"


def test_the_list_shows_the_same_without_asking_the_network(repo: Path, tools: Path) -> None:
    done, args = run(repo, tools, "--list")
    assert done.returncode == 0 and args == [], "curl was never started"
    listed = done.stdout
    assert {
        "index.html",
        "private/.htaccess",
        "support/send.php",
        "private/keep/pack.txt",
        "private/keep/lang/en.txt",
        "private/keep/lang/fi.txt",
        "private/keep/claude.key",
    } <= {line.strip() for line in listed.splitlines()}
    assert "lang/fi.txt" not in {line.strip() for line in listed.splitlines()}
    assert not any(word in listed for word in ("draft.html", "leaked.txt", "ignored.txt", "send.php.orig", "gone.html"))
    assert "skipped, not tracked by git" in done.stderr and "draft.html" in done.stderr


def test_the_version_page_alone_is_uploaded_without_the_site_and_says_nothing_of_the_folders(
    repo: Path, tools: Path
) -> None:
    done, args = run(repo, tools)
    assert done.returncode == 0, done.stderr
    sent = {Path(a).relative_to(repo).as_posix() for flag, a in zip(args, args[1:], strict=False) if flag == "-T"}
    assert sent == {"server/version.php", "server/latest.php", "server/log/.htaccess"}
    assert "skipped" not in done.stderr


def test_a_folder_that_is_no_checkout_is_refused_before_the_network_is_asked(repo: Path, tools: Path) -> None:
    shutil.rmtree(repo / ".git")
    done, args = run(repo, tools, "--site")
    assert done.returncode == 2 and "no git checkout" in done.stderr and args == []
    done, args = run(repo, tools, "--list")
    assert done.returncode == 2 and args == []


def test_a_file_of_the_version_page_that_is_not_tracked_stops_the_upload(repo: Path, tools: Path) -> None:
    git(repo, "rm", "-q", "--cached", "--", "server/latest.php")
    done, args = run(repo, tools)
    assert done.returncode == 2 and "server/latest.php is not tracked by git" in done.stderr and args == []


def test_the_script_of_the_repository_has_no_find_over_the_folders_it_sends() -> None:
    """The way a file is listed is git's: a `find` over a folder would send what git does not know."""
    text = SCRIPT.read_text(encoding="utf-8")
    assert "git -C" in text and "ls-files" in text and "find ." not in text


def test_a_tracked_link_stops_the_upload_before_anything_is_asked(repo: Path, tools: Path) -> None:
    """curl would send what the link points at: a link to a file outside the folders is a leak."""
    outside = repo.parent / "secret.txt"
    outside.write_text("made-up\n", encoding="utf-8")
    (repo / "site" / "leak.txt").symlink_to(outside)
    git(repo, "add", "--", "site/leak.txt")
    for option in ("--site", "--list"):
        done, args = run(repo, tools, option)
        assert done.returncode == 2 and "site/leak.txt" in done.stderr and "link" in done.stderr and args == [], option
        assert "leak.txt" not in done.stdout


@pytest.mark.parametrize("name", ["x\n.env", "a\tb.html"])
def test_a_tracked_name_with_a_line_end_or_a_tab_stops_the_upload(repo: Path, tools: Path, name: str) -> None:
    (repo / "site" / name).write_text("made-up\n", encoding="utf-8")
    git(repo, "add", "--", f"site/{name}")
    for option in ("--site", "--list"):
        done, args = run(repo, tools, option)
        assert done.returncode == 2 and "control character" in done.stderr and args == [], option
        assert ".env" not in done.stdout


NETWORK_SCRIPTS = [
    ("deploy.sh", []),
    ("skeds.sh", ["rm", "0123456789ab"]),
    ("chat.sh", ["rm", "12"]),
    ("neo.sh", ["off"]),
    ("support-fetch.sh", []),
    ("usage-report.sh", []),
]


def run_unset(
    repo: Path, tmp_path: Path, script: str, args: list[str], settings: Path
) -> tuple[subprocess.CompletedProcess[str], Path]:
    """SCRIPT of the made-up checkout with SETTINGS and a bws that notes that it was asked."""
    shutil.copy(ROOT / "server" / script, repo / "server" / script)
    asked = tmp_path / "bws-was-asked"
    bws = tmp_path / "bws"
    bws.write_text(f"#!/usr/bin/env bash\necho asked > {asked}\necho '[]'\n", encoding="utf-8")
    bws.chmod(0o755)
    env = {
        "PATH": os.environ["PATH"],
        "HOME": str(tmp_path),
        "NEOAPRS_SERVER_SETTINGS": str(settings),
        "BWS": str(bws),
        "GIT_CEILING_DIRECTORIES": str(repo.parent),
    }
    done = subprocess.run(
        ["bash", str(repo / "server" / script), *args], capture_output=True, text=True, env=env, timeout=60
    )
    return done, asked


@pytest.mark.parametrize(("script", "args"), NETWORK_SCRIPTS)
def test_without_the_settings_file_a_script_names_it_and_asks_nothing(
    repo: Path, tmp_path: Path, script: str, args: list[str]
) -> None:
    missing = tmp_path / "nowhere" / "settings"
    done, asked = run_unset(repo, tmp_path, script, args, missing)
    assert done.returncode == 1 and f"no settings file {missing}" in done.stderr, (done.returncode, done.stderr)
    assert len(done.stderr.strip().splitlines()) == 1 and not asked.exists()


@pytest.mark.parametrize(("script", "args"), NETWORK_SCRIPTS)
def test_a_settings_file_without_the_login_entry_names_the_key_and_asks_nothing(
    repo: Path, tmp_path: Path, script: str, args: list[str]
) -> None:
    settings = write_settings(tmp_path / "conf", [f"TOKEN_FILE={tmp_path / 'conf' / 'secrets'}", "# LOGIN_ENTRY=x"])
    done, asked = run_unset(repo, tmp_path, script, args, settings)
    assert done.returncode == 1 and f"LOGIN_ENTRY is missing in {settings}" in done.stderr, done.stderr
    assert not asked.exists()


def test_a_missing_token_file_is_named_and_never_replaced_by_another(repo: Path, tmp_path: Path) -> None:
    """The token comes only from the file the settings name, or the one beside the settings file."""
    conf = tmp_path / "conf"
    settings = write_settings(conf, [f"TOKEN_FILE={tmp_path / 'none'}", f"LOGIN_ENTRY={LOGIN_ENTRY}"])
    done, asked = run_unset(repo, tmp_path, "deploy.sh", [], settings)
    assert done.returncode == 1 and f"no token file {tmp_path / 'none'}" in done.stderr and not asked.exists()
    assert TOKEN not in done.stdout + done.stderr


def test_the_token_file_defaults_to_the_one_beside_the_settings_and_a_value_is_taken_literally(
    repo: Path, tools: Path
) -> None:
    conf = tools.parent / "conf"
    made = tools.parent / "made"
    write_settings(conf, [f"  LOGIN_ENTRY={LOGIN_ENTRY}\r", f"TOKEN_FILE_OTHER=$(touch {made})", f"#TOKEN_FILE={made}"])
    done, args = run(repo, tools)
    assert done.returncode == 0, done.stderr
    assert f"{HOST}/version.php" in args and not made.exists()


@pytest.mark.parametrize(
    ("change", "said"),
    [
        ({"host": None}, "has no field host"),
        ({"password": ""}, "has no field password"),
        ({"protocol": "ftp"}, "the protocol is ftp"),
        ({"host": "a@b"}, "the host is not a host name"),
        ({"port": "22x"}, "the port is not a port number"),
        ({"folder": "/a/../b"}, "the folder is not an absolute path"),
        ({"user": "a\nb"}, "the field user of the entry"),
    ],
)
def test_a_login_entry_that_is_not_whole_is_refused_by_its_field_and_never_by_its_value(
    repo: Path, tools: Path, change: dict[str, object], said: str
) -> None:
    login = {key: value for key, value in {**LOGIN, **change}.items() if value is not None}
    write_bws(tools, login_entries(login))
    done, args = run(repo, tools)
    assert done.returncode == 1 and said in done.stderr and LOGIN_ENTRY in done.stderr, done.stderr
    assert args == [] and PASSWORD not in done.stderr + done.stdout


def test_an_entry_that_is_no_json_or_not_there_is_said_so(repo: Path, tools: Path) -> None:
    write_bws(tools, {LOGIN_ENTRY: "host.invalid"})
    done, args = run(repo, tools)
    assert done.returncode == 1 and "is not a JSON object" in done.stderr and args == []
    write_bws(tools, {"another": json.dumps(LOGIN)})
    done, args = run(repo, tools)
    assert done.returncode == 1 and "is not among the secrets its token sees" in done.stderr and args == []


def test_the_login_entry_gives_host_port_and_folder_and_the_paths_follow_the_folder(repo: Path, tools: Path) -> None:
    write_bws(tools, login_entries({**LOGIN, "folder": "/srv/site/", "port": "2200"}))
    done, args = run(repo, tools, "--site")
    assert done.returncode == 0, done.stderr
    urls = [a for a in args if a.startswith("sftp://")]
    assert urls and all(a.startswith("sftp://host.invalid:2200/srv/site/") for a in urls), urls
    assert "sftp://host.invalid:2200/srv/site/private/keep/pack.txt" in urls
    assert "-*chmod 600 /srv/site/private/keep/pack.txt" in args
    write_bws(tools, login_entries({key: value for key, value in LOGIN.items() if key not in ("port", "folder")}))
    done, args = run(repo, tools)
    assert done.returncode == 0 and "sftp://host.invalid:22/version.php" in args, done.stderr


def test_the_token_and_its_server_go_to_bws_in_its_environment_only(repo: Path, tools: Path) -> None:
    conf = tools.parent / "conf"
    (conf / "secrets").write_text(
        f"# made up\nBWS_SERVER_URL=https://bws.example.invalid\nBWS_ACCESS_TOKEN={TOKEN}\n", encoding="utf-8"
    )
    seen = tools.parent / "bws-saw"
    listed = (tools / "bws").read_text(encoding="utf-8")
    (tools / "bws").write_text(
        listed.replace("#!/usr/bin/env bash\n", f'#!/usr/bin/env bash\necho "$BWS_SERVER_URL $*" >> {seen}\n', 1),
        encoding="utf-8",
    )
    done, _ = run(repo, tools)
    assert done.returncode == 0, done.stderr
    assert seen.read_text(encoding="utf-8").splitlines() == [
        "https://bws.example.invalid secret list -o json --color no"
    ]


def test_an_upload_of_hundreds_of_files_ends_well_and_names_the_first_twelve(repo: Path, tools: Path) -> None:
    """The list of what was sent is cut to twelve lines; cut by `head`, a long list ended the script
    with 141 after everything was uploaded."""
    many = [f"site/shots/picture-{i:03}.png" for i in range(600)]
    for name in many:
        (repo / name).write_text(f"{name}\n", encoding="utf-8")
    git(repo, "add", "--", *many)
    done, args = run(repo, tools, "--site")
    assert done.returncode == 0, done.stderr
    sent = [a for a in sessions(args)[-1] if a.startswith("sftp://")]
    assert len(sent) > 600 and done.stdout.count("  -> ") == 12
    assert f"... and {len(sent) - 12} more" in done.stdout and "done." in done.stdout


STOP_ON_LOGIN = """#!/usr/bin/env bash
printf '%s\\n' "$@" >> "$CURL_ARGS"
cat > "$CURL_STDIN"
exit "${CURL_EXIT:-0}"
"""


def run_tool(
    tmp_path: Path, script: str, args: list[str], code: int = 0
) -> tuple[subprocess.CompletedProcess[str], list[str], str]:
    tools = tmp_path / "tools"
    write_bws(tools, login_entries())
    (tools / "curl").write_text(STOP_ON_LOGIN, encoding="utf-8")
    (tools / "curl").chmod(0o755)
    settings = write_settings(tmp_path / "conf")
    script_path = copy_script(script, tmp_path / "checkout" / "server")
    sent, login = tmp_path / "args.txt", tmp_path / "stdin.txt"
    env = {
        "PATH": f"{tools}:{os.environ['PATH']}",
        "HOME": str(tmp_path),
        "NEOAPRS_SERVER_SETTINGS": str(settings),
        "BWS": str(tools / "bws"),
        "CURL_ARGS": str(sent),
        "CURL_STDIN": str(login),
        "CURL_EXIT": str(code),
        "TMPDIR": str(tmp_path),
    }
    done = subprocess.run(["bash", str(script_path), *args], capture_output=True, text=True, env=env, timeout=60)
    return (
        done,
        sent.read_text(encoding="utf-8").splitlines() if sent.exists() else [],
        login.read_text(encoding="utf-8") if login.exists() else "",
    )


def test_a_blocked_list_that_could_not_be_read_is_never_replaced(tmp_path: Path) -> None:
    done, args, _ = run_tool(tmp_path, "skeds.sh", ["block", "OH2XYZ"], code=6)
    assert done.returncode == 1 and "could not be read" in done.stderr
    assert "-T" not in args, "nothing was uploaded"


def test_a_blocked_list_that_is_not_there_starts_empty(tmp_path: Path) -> None:
    done, args, _ = run_tool(tmp_path, "skeds.sh", ["block", "OH2XYZ"], code=78)
    assert "-T" in args and "could not be read" not in done.stderr


@pytest.mark.parametrize(
    ("script", "args"),
    [("skeds.sh", ["blocked"]), ("chat.sh", ["--list"]), ("support-fetch.sh", ["--list"]), ("usage-report.sh", [])],
)
def test_the_login_reaches_curl_on_stdin_and_never_on_its_command_line(
    tmp_path: Path, script: str, args: list[str]
) -> None:
    done, argv, login = run_tool(tmp_path, script, args)
    assert argv, done.stderr
    assert MADE_UP not in "\n".join(argv) and "user-made-up" not in "\n".join(argv)
    assert "-K" in argv and f'user = "{USER}:{MADE_UP}"' in login and TOKEN not in "\n".join(argv) + login


def test_the_deploy_sends_the_login_on_stdin_too(repo: Path, tools: Path) -> None:
    done, args = run(repo, tools, "--site")
    assert done.returncode == 0 and MADE_UP not in "\n".join(args) and "-K" in args


@pytest.mark.parametrize("name", ["skeds.json", "skeds-past.json", "chat.json"])
def test_a_file_the_server_writes_itself_in_site_stops_the_upload(repo: Path, tools: Path, name: str) -> None:
    """The board, its past tests and the chat are written by the endpoints on the server: a copy in
    site/ would be uploaded over the live one, and the upload never names them otherwise."""
    (repo / "site" / name).write_text("{}\n", encoding="utf-8")
    git(repo, "add", "--", f"site/{name}")
    done, args = run(repo, tools, "--site")
    assert done.returncode == 1 and f"site/{name} would be uploaded over the live one" in done.stderr and args == []
    (repo / "site" / name).unlink()
    git(repo, "rm", "-q", "--cached", "--", f"site/{name}")
    done, args = run(repo, tools, "--site")
    assert done.returncode == 0 and not any(name in a for a in args), "nothing of that name is sent or removed"


def test_the_chat_moderation_takes_out_a_line_by_adding_it_to_the_list_that_is_not_there_yet(tmp_path: Path) -> None:
    done, args, login = run_tool(tmp_path, "chat.sh", ["rm", "42"], code=78)
    assert "-T" in args and any(a.endswith("/private/chat/removed.txt") for a in args), (args, done.stderr)
    assert "could not be read" not in done.stderr
    assert MADE_UP not in "\n".join(args) and MADE_UP in login


def test_a_removed_list_of_the_chat_that_could_not_be_read_is_never_replaced(tmp_path: Path) -> None:
    done, args, _ = run_tool(tmp_path, "chat.sh", ["rm", "42"], code=6)
    assert done.returncode == 1 and "could not be read" in done.stderr
    assert "-T" not in args, "nothing was uploaded"


def test_what_the_endpoints_share_goes_up_before_the_endpoints_that_need_it() -> None:
    """A released station posting during the upload must never meet an endpoint whose shared file is not there yet."""
    done = subprocess.run(
        ["bash", str(SCRIPT), "--list"],
        capture_output=True,
        text=True,
        env={"PATH": os.environ["PATH"], "HOME": os.environ.get("HOME", "")},
        timeout=60,
    )
    assert done.returncode == 0, done.stderr
    listed = [line.strip() for line in done.stdout.splitlines()]
    shared = listed.index("private/endpoint.php")
    for name in ("skeds.php", "chat.php", "deckfeedback.php"):
        assert shared < listed.index(f"api/v1/{name}"), name
    assert listed.index("private/neo.php") < listed.index("api/v1/deckfeedback.php")
    assert "private/keep/.htaccess" in listed
    assert "private/keep/lang/fi.txt" in listed and "private/keep/lang/pt-BR.txt" in listed
    assert not any(line.startswith("lang/") for line in listed), "the guidance goes up inside the language files only"


def test_the_key_of_neo_goes_to_the_closed_folder_from_a_file_that_is_gone_after(repo: Path, tools: Path) -> None:
    keyed(tools)
    done, args = run(repo, tools, "--site")
    assert done.returncode == 0, done.stderr
    [local] = [flag for flag, to in zip(args, args[1:], strict=False) if to == f"{HOST}/private/keep/claude.key"]
    assert (repo.parent / "curl-args.txt.key").read_text().strip() == "sk-made-up-key"
    assert "-*chmod 600 /private/keep/claude.key" in args
    assert not any("sk-made-up-key" in a for a in args), "the key is never on curl's command line"
    assert not Path(local).exists(), "the file of the key is removed"


def test_the_key_of_neo_is_read_with_a_second_token_when_the_first_one_does_not_see_it(repo: Path, tools: Path) -> None:
    write_bws(tools, login_entries())
    by_token = (
        (tools / "bws")
        .read_text(encoding="utf-8")
        .replace(
            "#!/usr/bin/env bash\n",
            "#!/usr/bin/env bash\n"
            f'if [ "$BWS_ACCESS_TOKEN" = neo-token-made-up ]; then echo \'[{{"key":"{KEY_ENTRY}","value":"sk-made-up-key"}}]\'; exit 0; fi\n',
            1,
        )
    )
    second = tools.parent / "conf" / "secrets-neo"
    keyed(tools, f"NEO_KEY_TOKEN_FILE={second}")
    (tools / "bws").write_text(by_token, encoding="utf-8")
    second.write_text("# the second account\nBWS_ACCESS_TOKEN=neo-token-made-up\n", encoding="utf-8")
    done, args = run(repo, tools, "--site")
    assert done.returncode == 0, done.stderr
    assert (repo.parent / "curl-args.txt.key").read_text().strip() == "sk-made-up-key"
    assert "no key of Neo" not in done.stderr
    assert not any("made-up" in a and "token" in a for a in args), "no token on curl's command line"


def test_the_key_and_the_pack_go_first_in_a_session_of_their_own_and_mode_600(repo: Path, tools: Path) -> None:
    """The code that reads them comes after them, and the folders' upload never names them."""
    keyed(tools)
    done, args = run(repo, tools, "--site")
    assert done.returncode == 0, done.stderr
    first, second = sessions(args)
    assert [a for a in first if a.startswith("sftp://")] == [
        f"{HOST}/private/.htaccess",
        f"{HOST}/private/keep/.htaccess",
        f"{HOST}/private/keep/pack.txt",
        f"{HOST}/private/keep/lang/en.txt",
        f"{HOST}/private/keep/lang/fi.txt",
        f"{HOST}/private/keep/claude.key",
    ]
    assert first[first.index("--create-file-mode") + 1] == "600"
    assert "--create-file-mode" not in second and not any(a.endswith(("pack.txt", "claude.key")) for a in second)
    assert not any("/lang/" in a for a in second)
    assert not any(a.endswith(".htaccess") and "/private/" in a for a in second), "the rules went up with the keep"
    assert "-*chmod 644 /private/.htaccess" in first and "-*chmod 644 /private/keep/.htaccess" in first


def test_without_a_tracked_rule_of_the_keep_nothing_is_uploaded(repo: Path, tools: Path) -> None:
    git(repo, "rm", "-q", "--cached", "--", "server/neo/private/keep/.htaccess")
    for option in ("--site", "--list"):
        done, args = run(repo, tools, option)
        assert done.returncode == 2 and "private/keep/.htaccess is not tracked" in done.stderr and args == [], option


@pytest.mark.parametrize(
    "name",
    [
        "server/neo/private/keep/claude.key",
        "site/private/keep/pack.txt",
        "server/neo/private/keep/x",
        "server/neo/private/keep/lang/fi.txt",
    ],
)
def test_a_tracked_file_in_the_keep_folder_stops_the_upload(repo: Path, tools: Path, name: str) -> None:
    (repo / name).parent.mkdir(parents=True, exist_ok=True)
    (repo / name).write_text("made-up\n", encoding="utf-8")
    git(repo, "add", "--force", "--", name)
    for option in ("--site", "--list"):
        done, args = run(repo, tools, option)
        assert done.returncode == 2 and "holds only Neo's key, pack and language files" in done.stderr and args == [], (
            option
        )


def test_the_keep_folder_of_the_repository_holds_only_its_rule_and_git_ignores_the_rest() -> None:
    keep = ROOT / "server" / "neo" / "private" / "keep"
    assert "Require all denied" in (keep / ".htaccess").read_text(encoding="utf-8")
    assert "Require all denied" in (keep.parent / ".htaccess").read_text(encoding="utf-8")
    done = subprocess.run(
        ["git", "-C", str(ROOT), "check-ignore", "-q", "server/neo/private/keep/claude.key"], capture_output=True
    )
    assert done.returncode == 0, "a key put there by hand is never committed"


# What would tell the host, the account's folders, the maintainer's own files or the Bitwarden entries.
HOST_WORDS = (
    "public_html",
    "/usr/home",
    "neo-private",
    "oh2gba/.secrets",
    ".secrets-neo",
    "ftp_server",
    "ftp_login",
    "ftp_pw",
    "neo_claude_api",
    "vault.bitwarden",
)


def test_no_tracked_file_names_the_hosts_folders_the_accounts_files_or_the_entries() -> None:
    """They come from the settings file outside the repository; the released notes stay as they were written."""
    listed = subprocess.run(
        ["git", "-C", str(ROOT), "ls-files", "-z"], capture_output=True, check=True, timeout=60
    ).stdout.split(b"\0")
    found = []
    for name in (n.decode() for n in listed if n):
        path = ROOT / name
        if name in ("CHANGELOG.md", "tests/test_deploy_script.py") or not path.is_file():
            continue
        text = path.read_bytes()
        found += [f"{name}: {word}" for word in HOST_WORDS if word.encode() in text]
    assert found == []


def test_the_main_site_asks_browsers_for_https_for_a_year_without_subdomains_or_preload() -> None:
    rules = (ROOT / "server" / "neo" / ".htaccess").read_text(encoding="utf-8")
    [header] = [line.strip() for line in rules.splitlines() if "Strict-Transport-Security" in line]
    assert header == 'Header always set Strict-Transport-Security "max-age=31536000"'


def test_neo_sh_unkey_removes_the_key_of_a_chat_and_its_mark_and_nothing_else(repo: Path, tools: Path) -> None:
    shutil.copy(ROOT / "server" / "neo.sh", repo / "server" / "neo.sh")
    shutil.copy(repo / "server" / "neo.sh", repo / "server" / "deploy.sh")  # run() starts deploy.sh
    ident = "0123456789abcdef0123456789abcdef"
    who = hashlib.sha256(ident.encode()).hexdigest()
    done, args = run(repo, tools, "unkey", ident)
    assert done.returncode == 0, done.stderr
    ((*_, first, rm_key, at), (*_, second, rm_mark, again)) = sessions(args)
    assert (first, second) == ("-Q", "-Q") and at == again == f"{HOST}/"
    assert rm_key == f"rm /private/neo/keys/{who}" and rm_mark == f"rm /neo/c/{who}.keyed"
    assert who[:8] in done.stdout and "unkeyed" in done.stdout
    (repo.parent / "curl-args.txt.rm-fails").touch()
    (repo.parent / "curl-args.txt").unlink()
    done, args = run(repo, tools, "unkey", ident)
    assert done.returncode == 1 and "unkeyed" not in done.stdout and "nothing was changed" in done.stderr
    (repo.parent / "curl-args.txt.rm-fails").unlink()
    asked = len(sessions(args))
    done, args = run(repo, tools, "unkey", "not-an-id")
    assert done.returncode == 2 and len(sessions(args)) == asked, "nothing more is asked"
