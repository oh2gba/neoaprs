"""The version page (server/version.php) under PHP's web server with a fake GitHub for the releases:
the answer names the latest release and the call is logged with time, version, platform and installation
id, and nothing else on the account is touched.
"""

import asyncio
import hashlib
import http.server
import json
import os
import re
import shutil
import socket
import subprocess
import time
import urllib.request
from collections.abc import AsyncIterator
from pathlib import Path

import pytest

from tests.support.fakeversionpage import FakeVersionPage, version_page
from tests.support.httpthread import serve
from tests.support.ptyline import posix_only

pytestmark = posix_only

ROOT = Path(__file__).resolve().parent.parent
PHP = shutil.which("php")
# a library of another application in the same home folder, which version.php must never load


def logged(ident: str) -> str:
    """An installation's id as the start log keeps it: the first 16 hex digits of its SHA-256."""
    return hashlib.sha256(ident.encode()).hexdigest()[:16]


LIBRARY = "<?php file_put_contents(__DIR__ . '/loaded.txt', 'loaded', FILE_APPEND);\n"


ID = "0123456789abcdef0123456789abcdef"


def free_port() -> int:
    """A port that was free a moment ago."""
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


class Page:
    def __init__(self, folder: Path, github: FakeVersionPage) -> None:
        self.folder, self.github = folder, github
        self.lib = folder / "home" / "other" / "lib"
        self.process: subprocess.Popen[bytes] | None = None
        self.port = free_port()

    def start(self) -> None:
        (self.folder / "site" / "log").mkdir(parents=True)
        self.lib.mkdir(parents=True)
        for name in ("version.php", "latest.php"):
            shutil.copy(ROOT / "server" / name, self.folder / "site" / name)
        (self.lib / "lib.php").write_text(LIBRARY, encoding="utf-8")
        env = {"PATH": os.environ["PATH"], "HOME": str(self.folder / "home"), "RELEASES_URL": self.github.url}
        assert PHP is not None
        # The port was free when it was probed; a test running beside this one may have taken it
        # since: then php ends at once and another port is tried
        for _ in range(3):
            self.process = subprocess.Popen(
                [PHP, "-S", f"127.0.0.1:{self.port}", "-t", str(self.folder / "site")],
                env=env,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            deadline = time.monotonic() + 10
            while time.monotonic() < deadline and self.process.poll() is None:
                try:
                    socket.create_connection(("127.0.0.1", self.port), timeout=0.2).close()
                    return
                except OSError:
                    time.sleep(0.05)
            if self.process.poll() is None:
                break
            self.port = free_port()
        raise AssertionError("php did not start")

    def stop(self) -> None:
        if self.process is not None:
            self.process.terminate()
            self.process.wait(10)

    async def ask(self, query: str = "v=0.1.0&os=linux") -> dict[str, str]:
        def get() -> dict[str, str]:
            with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/version.php?{query}", timeout=15) as response:
                assert (
                    response.headers["Content-Type"] == "application/json; charset=utf-8"
                    and response.headers["Cache-Control"] == "no-store"
                )
                return json.loads(response.read())  # type: ignore[no-any-return]

        return await asyncio.to_thread(get)

    def log(self) -> list[list[str]]:
        return [
            line.split("\t")
            for path in sorted((self.folder / "site" / "log").glob("starts-*.log"))
            for line in path.read_text(encoding="utf-8").splitlines()
        ]


@pytest.fixture
async def page(tmp_path: Path) -> AsyncIterator[Page]:
    if PHP is None:
        pytest.skip("needs php")
    github = await version_page({"tag_name": "v0.2.0"})
    served = Page(tmp_path, github)
    served.start()
    yield served
    served.stop()


async def test_the_answer_names_the_latest_release_the_project_page_and_no_message(page: Page) -> None:
    assert await page.ask() == {
        "version": "0.2.0",
        "url": "https://neo.oh2gba.eu/",
        "message": "",
    }
    assert page.github.requests[0][1]["user-agent"] == "neoaprs-version-page"


async def test_the_call_is_logged_as_time_version_platform_and_id(page: Page) -> None:
    await page.ask("v=0.1.0&os=linux-arm")
    await page.ask("v=0.1.0%3Cb%3E&os=")
    (when, version, os_name, number), second = page.log()
    assert (
        when.endswith("Z")
        and len(when) == len("2026-10-23T08:45Z")
        and (version, os_name, number) == ("0.1.0", "linux-arm", "-")
    )
    assert second[1:] == ["0.1.0b", "-", "-"], "what is not a letter, a digit or . _ - is dropped, nothing at all is -"


async def test_a_months_log_stops_growing_at_5_megabytes_and_the_call_is_still_answered(page: Page) -> None:
    full = page.folder / "site" / "log" / time.strftime("starts-%Y-%m.log", time.gmtime())
    full.write_bytes(b"x" * (5 * 1024 * 1024))
    assert (await page.ask("v=0.1.0&os=linux"))["version"] == "0.2.0"
    assert full.stat().st_size == 5 * 1024 * 1024


async def test_past_4_megabytes_only_starts_with_an_id_are_logged_and_a_dozen_a_day_from_one_address(
    page: Page,
) -> None:
    crowded = page.folder / "site" / "log" / time.strftime("starts-%Y-%m.log", time.gmtime())
    crowded.write_bytes(b"x" * (4 * 1024 * 1024) + b"\n")
    for query in ("v=x&os=y", "v=0.1.0&os=linux", "v=0.1.0&os=linux&id=0"):
        assert (await page.ask(query))["version"] == "0.2.0"
    assert [row for row in page.log() if len(row) == 4] == [], "a flood of made-up calls stops here"
    for n in range(14):
        await page.ask(f"v=0.1.0&os=linux&id={n:032x}")
    assert [row[3] for row in page.log() if len(row) == 4] == [logged(f"{n:032x}") for n in range(12)], (
        "one address has a dozen lines a day: the starts of other installations are still logged"
    )
    kept = (page.folder / "site" / "log" / "crowded.json").read_text(encoding="utf-8")
    assert "127.0.0.1" not in kept and len(json.loads(kept)) == 1, "only a hash of the address, for a day"
    (page.folder / "site" / "log" / "crowded.json").write_text(json.dumps({k: [0] * 12 for k in json.loads(kept)}))
    await page.ask(f"v=0.1.0&os=linux&id={ID}")
    assert page.log()[-1][3] == logged(ID), "a day later the address may again"


async def test_an_id_of_32_lowercase_hex_characters_is_the_fourth_column(page: Page) -> None:
    await page.ask(f"v=0.1.0&os=linux&id={ID}")
    assert page.log() == [[page.log()[0][0], "0.1.0", "linux", logged(ID)]]


async def test_the_id_0_of_a_run_that_is_not_a_users_is_logged_as_0(page: Page) -> None:
    assert (await page.ask("v=0.20.0&os=linux&id=0"))["version"] == "0.2.0"
    assert [row[1:] for row in page.log()] == [["0.20.0", "linux", "0"]], "0 is false in PHP: it must not become -"


@pytest.mark.parametrize(
    "bad",
    [
        "",
        ID.upper(),
        ID[:-1],
        ID + "0",
        "g" * 32,
        ID[:-1] + "%0A",
        ID + "%0A",
        "%20" + ID[1:],
        "<b>" + ID[3:],
        "x%09y" + ID[3:],
        "00",
        "01",
        "0%0A",
        "%200",
        "0.0",
        "-0",
    ],
)
async def test_an_id_that_is_not_exactly_that_is_ignored_and_the_call_still_answers_and_is_logged(
    page: Page, bad: str
) -> None:
    assert (await page.ask(f"v=0.1.0&os=linux&id={bad}"))["version"] == "0.2.0"
    assert [row[1:] for row in page.log()] == [["0.1.0", "linux", "-"]]


async def test_an_id_given_twice_or_as_a_list_is_ignored(page: Page) -> None:
    await page.ask(f"v=0.1.0&os=linux&id[]={ID}")
    await page.ask(f"v=0.1.0&os=linux&id={ID}&id=zz")
    assert [row[3] for row in page.log()] == ["-", "-"]


async def test_an_old_client_without_an_id_is_answered_and_logged_with_a_dash(page: Page) -> None:
    assert (await page.ask("v=0.9.0&os=windows"))["version"] == "0.2.0"
    assert [row[1:] for row in page.log()] == [["0.9.0", "windows", "-"]]


async def test_github_is_asked_once_an_hour_and_the_last_good_answer_stands_while_it_fails(page: Page) -> None:
    await page.ask()
    page.github.answer = {"tag_name": "v0.3.0"}
    assert (await page.ask())["version"] == "0.2.0" and len(page.github.requests) == 1
    cache = page.folder / "site" / "log" / "latest.json"
    os.utime(cache, (time.time() - 7200,) * 2)
    assert (await page.ask())["version"] == "0.3.0" and len(page.github.requests) == 2
    page.github.status = 503
    os.utime(cache, (time.time() - 7200,) * 2)
    assert (await page.ask())["version"] == "0.3.0" and len(page.github.requests) == 3, "GitHub failed: the old answer"
    assert (await page.ask())["version"] == "0.3.0" and len(page.github.requests) == 3, (
        "and it is not asked again for a few minutes"
    )


async def test_a_version_named_in_the_hold_file_is_the_latest_until_the_file_goes(page: Page) -> None:
    hold = page.folder / "site" / "log" / "hold.txt"
    hold.write_text("0.1.5\n")
    assert (await page.ask())["version"] == "0.1.5" and not page.github.requests
    hold.write_text("<not a version>")
    assert (await page.ask())["version"] == "0.2.0", "a file that names no version holds nothing"
    hold.write_text("0.1.5")
    hold.unlink()
    assert (await page.ask())["version"] == "0.2.0"


async def test_without_a_cache_and_with_github_down_the_version_is_zero_and_the_call_is_logged_all_the_same(
    page: Page,
) -> None:
    page.github.status = 503
    assert (await page.ask())["version"] == "0.0.0" and len(page.log()) == 1


async def test_a_note_in_message_txt_is_the_message_its_first_line_cut_to_200_characters(page: Page) -> None:
    (page.folder / "site" / "message.txt").write_text("Fixes the map download\nsecond line\n", encoding="utf-8")
    assert (await page.ask())["message"] == "Fixes the map download"
    (page.folder / "site" / "message.txt").write_text("x" * 300, encoding="utf-8")
    assert (await page.ask())["message"] == "x" * 200


async def test_a_start_is_logged_and_answered_without_any_library_of_the_account(page: Page) -> None:
    for query in (f"v=0.9.2&os=windows&id={ID}", "v=0.9.2&os=windows", "v=0.9.2&os=linux&id=0"):
        assert await page.ask(query) == {"version": "0.2.0", "url": "https://neo.oh2gba.eu/", "message": ""}
    assert [row[1:] for row in page.log()] == [
        ["0.9.2", "windows", logged(ID)],
        ["0.9.2", "windows", "-"],
        ["0.9.2", "linux", "0"],
    ]
    assert not (page.lib / "loaded.txt").exists(), "no library of another application is loaded"
    written = "".join(p.read_text(encoding="utf-8") for p in (page.folder / "site" / "log").glob("starts-*.log"))
    assert "127.0.0.1" not in written
    assert ID not in written and hashlib.sha256(ID.encode()).hexdigest() not in written, (
        "the id is the key to a Neo chat"
    )
    [log] = (page.folder / "site" / "log").glob("starts-*.log")
    assert log.stat().st_mode & 0o777 == 0o600
    source = (ROOT / "server" / "version.php").read_text(encoding="utf-8")
    assert re.findall(r"\b(?:require|include)(?:_once)?\b[^;]*", source) == ["require __DIR__ . '/latest.php'"]
    assert "HOME" not in source


async def test_a_redirect_of_github_is_followed(tmp_path: Path) -> None:
    if PHP is None:
        pytest.skip("needs php")
    github = await version_page({"tag_name": "v0.2.0"})

    class Moved(http.server.BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            self.send_response(301)
            self.send_header("Location", github.url)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def log_message(self, format: str, *args: object) -> None:
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Moved)
    serve(server)
    served = Page(tmp_path, github)
    served.github = type("Moved", (), {"url": f"http://127.0.0.1:{server.server_address[1]}/repos"})()  # type: ignore[assignment]
    served.start()
    try:
        assert (await served.ask())["version"] == "0.2.0"
    finally:
        served.stop()
        server.shutdown()
        server.server_close()


async def test_a_container_is_logged_as_the_platform_linux_container(page: Page) -> None:
    await page.ask(f"v=0.28.0&os=linux-container&id={ID}")
    assert [row[1:] for row in page.log()] == [["0.28.0", "linux-container", logged(ID)]]
