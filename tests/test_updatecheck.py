"""The update check (neoaprs/services/updatecheck.py): it asks a minute after the start and
then every six hours, takes a newer version into `latest` and nothing else, is off when the environment says
so, and a failing page changes nothing.
"""

import asyncio
import json
import re
from dataclasses import replace
from pathlib import Path

import pytest

from neoaprs import VERSION
from neoaprs.config import DEFAULTS, INSTALL_ID, Config
from neoaprs.releasenotes import MAX_BYTES
from neoaprs.services.updatecheck import ENV_SWITCH, EVERY_SEC, FIRST_SEC, WHILE_OFF_SEC, UpdateCheck
from neoaprs.updatefetch import fetch
from neoaprs.store import Store
from tests.support.env import Env, idle_for, remember_stop, until
from tests.support.fakeversionpage import version_page
from tests.support.storedb import store_at

NEWER = json.dumps(
    {"version": "0.2.0", "url": "https://oh2gba.github.io/neoaprs/", "message": "Fixes the map download"}
).encode()


class Page:
    def __init__(self, *answers: bytes | None) -> None:
        self.answers = list(answers)
        self.asked: list[tuple[str, str, str]] = []
        self.ids: list[str] = []  # the installation number of each question

    async def __call__(self, address: str, version: str, platform: str, install_id: str) -> bytes | None:
        self.asked.append((address, version, platform))
        self.ids.append(install_id)
        return self.answers.pop(0) if self.answers else None


def check(
    page: Page,
    config: Config = DEFAULTS,
    environ: dict[str, str] | None = None,
    memory: Store | None = None,
    **times: float,
) -> UpdateCheck:
    service = UpdateCheck(
        lambda: config, "0.1.0", "linux", page, environ={} if environ is None else environ, memory=memory, **times
    )
    remember_stop(service.stop)
    return service


async def test_a_newer_version_is_kept_with_its_address_and_note() -> None:
    page = Page(NEWER)
    service = check(page)
    answer = await service.check()
    assert answer is not None and service.latest == answer
    assert (answer.version, answer.url, answer.message) == (
        "0.2.0",
        "https://oh2gba.github.io/neoaprs/",
        "Fixes the map download",
    )
    assert page.asked == [("https://neo.oh2gba.eu/version.php", "0.1.0", "linux")]


async def test_an_answer_that_says_a_neo_chat_waits_is_told_and_one_that_does_not_is_not() -> None:
    waits = {"version": "0.1.0", "url": "https://x/", "neo": True}
    service = check(
        Page(*(json.dumps(answer).encode() for answer in (waits, {**waits, "neo": 1}, {"version": "0.1.0"})))
    )
    told: list[bool] = []
    service.chat_waits.connect(lambda: told.append(True))
    for _ in range(3):
        await service.check()
    assert told == [True], "only a plain true"


@pytest.mark.parametrize("version", ["0.1.0", "0.0.9", "0.1"])
async def test_the_same_or_an_older_version_is_not_an_update(version: str) -> None:
    service = check(Page(json.dumps({"version": version, "url": "https://x/"}).encode()))
    assert await service.check() is None and service.latest is None


async def test_a_failed_check_leaves_what_was_known_and_an_answer_that_is_not_one_is_a_failure() -> None:
    service = check(Page(NEWER, None, b"<html>moved</html>", json.dumps({"version": "0.1.0"}).encode()))
    first = await service.check()
    assert first is not None
    assert await service.check() is None and service.latest == first, "the page was not reached"
    assert await service.check() is None and service.latest == first, "the page said something else"
    assert await service.check() is None and service.latest is None, "the page says we are up to date"


async def test_it_asks_a_minute_after_the_start_and_then_every_six_hours() -> None:
    page = Page(NEWER, NEWER, NEWER)
    service = check(page, first_sec=0.05, every_sec=0.1)
    await service.start()
    await until(lambda: len(page.asked) == 3)
    await service.stop()
    assert (FIRST_SEC, EVERY_SEC) == (60.0, 21600.0)
    assert service.latest is not None


async def test_it_does_not_ask_while_the_environment_says_no_and_asks_when_that_is_over() -> None:
    page = Page(NEWER)
    service = check(page, environ={ENV_SWITCH: "0"}, first_sec=0.02, every_sec=0.02)
    assert not service.enabled
    await service.start()
    await idle_for(0.15)
    assert page.asked == []
    assert WHILE_OFF_SEC == 3600.0
    await service.stop()
    assert not check(page, environ={ENV_SWITCH: "0"}).enabled
    assert check(page, environ={ENV_SWITCH: "1"}).enabled and check(page).enabled


async def test_the_address_and_the_platform_it_asks_are_the_settings_and_the_installation() -> None:
    page = Page(None)
    service = check(page, replace(DEFAULTS, update_url="https://example.org/v.php"))
    await service.check()
    assert page.asked == [("https://example.org/v.php", "0.1.0", "linux")]


async def test_against_a_fake_version_page_on_the_loopback(tmp_path: Path) -> None:
    fake = await version_page({"version": "9.9.9", "url": "https://oh2gba.github.io/neoaprs/", "message": ""})
    service = UpdateCheck(lambda: replace(DEFAULTS, update_url=fake.url), "0.1.0", "linux-arm", fetch, environ={})
    answer = await service.check()
    assert answer is not None and answer.version == "9.9.9"
    assert fake.requests[0][0] == "/version.php?v=0.1.0&os=linux-arm"
    assert re.fullmatch(r"[0-9a-f]{32}", fake.requests[0][1]["x-neoaprs-id"])


async def test_the_daemon_asks_its_page_and_tells_a_page_of_the_browser_the_newer_version(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(ENV_SWITCH, "1")
    fake = await version_page({"version": "9.9.9", "url": "https://oh2gba.github.io/neoaprs/", "message": "News"})
    for asks_the_server_too in (
        "NEOAPRS_CHAT_URL",
        "NEOAPRS_FREQUENCIES_URL",
        "NEOAPRS_SATELLITES_URL",
        "NEOAPRS_SKEDS_URL",
        "NEOAPRS_NEO_URL",
    ):
        monkeypatch.setenv(asks_the_server_too, fake.url)  # the switch turns these on too: none goes past this machine
    e = Env(tmp_path, web=True, settings={"update/url": fake.url})
    e.ctl.updatecheck.first_sec = 0.05
    page_is_open, looks = asyncio.Event(), e.ctl.updatecheck._round

    async def looks_then() -> None:
        await page_is_open.wait()
        await looks()

    monkeypatch.setattr(e.ctl.updatecheck, "_round", looks_then)
    await e.start()
    page = await e.ws()
    status = await page.expect("status")
    page_is_open.set()
    await until(lambda: e.ctl.updatecheck.latest is not None)
    await page.send({"cmd": "status"})
    await page.until(lambda: page.of("status")[-1]["update"] is not None)
    assert page.of("status")[-1]["update"] == {
        "version": "9.9.9",
        "url": "https://oh2gba.github.io/neoaprs/",
        "message": "News",
    }
    assert status["update"] is None and status["version"] == VERSION
    asked = next(said for path, said in fake.requests if path.startswith("/version.php?v=" + VERSION + "&os="))
    kept = await e.ctl.store.setting(INSTALL_ID)
    assert kept is not None and asked["x-neoaprs-id"] == kept
    await e.stop()


class Changelog:
    """The changelog of the latest release, as the fetch of its address answers: the text, or None."""

    def __init__(self, text: str | None) -> None:
        self.text = text
        self.asked: list[tuple[str, str, str, int]] = []

    async def __call__(self, url: str, version: str, platform: str, max_bytes: int) -> bytes | None:
        self.asked.append((url, version, platform, max_bytes))
        return None if self.text is None else self.text.encode()


NOTES = "# Changelog\n\n## Unreleased\n\n## 0.2.0\n\n- Two.\n\n## 0.1.1\n\n- One and a bit.\n\n## 0.1.0\n\n- One.\n"


async def test_what_is_new_is_the_changelog_at_the_tag_of_the_newer_version_fetched_once_and_only_for_that_version() -> (
    None
):
    changelog = Changelog(NOTES)
    service = UpdateCheck(lambda: DEFAULTS, "0.1.0", "linux", Page(NEWER), environ={}, fetch_url=changelog)
    remember_stop(service.stop)
    assert await service.release_notes("0.2.0") == ([], "unknown_version"), (
        "nothing is fetched for a version the check has not found"
    )
    await service.check()
    found, problem = await service.release_notes("0.2.0")
    assert problem == "" and [(s.version, s.text) for s in found] == [
        ("0.2.0", "- Two."),
        ("0.1.1", "- One and a bit."),
    ]
    assert changelog.asked == [
        ("https://raw.githubusercontent.com/oh2gba/neoaprs/v0.2.0/CHANGELOG.md", "0.1.0", "linux", MAX_BYTES)
    ]
    assert await service.release_notes("0.2.0") == (found, "") and len(changelog.asked) == 1, "kept"
    assert await service.release_notes("0.3.0") == ([], "unknown_version") and len(changelog.asked) == 1


async def test_release_notes_that_cannot_be_fetched_say_so_and_are_asked_for_again() -> None:
    changelog = Changelog(None)
    service = UpdateCheck(lambda: DEFAULTS, "0.1.0", "linux", Page(NEWER), environ={}, fetch_url=changelog)
    remember_stop(service.stop)
    await service.check()
    assert await service.release_notes("0.2.0") == ([], "unreachable")
    changelog.text = NOTES
    found, problem = await service.release_notes("0.2.0")
    assert problem == "" and len(found) == 2 and len(changelog.asked) == 2


async def test_what_the_update_we_have_had_brought_is_the_changelog_at_our_own_tag_our_section_or_every_one_since_a_version() -> (
    None
):
    changelog = Changelog(NOTES)
    service = UpdateCheck(lambda: DEFAULTS, "0.2.0", "linux", Page(), environ={}, fetch_url=changelog)
    remember_stop(service.stop)
    found, problem = await service.release_notes("0.2.0")
    assert problem == "" and [(s.version, s.text) for s in found] == [("0.2.0", "- Two.")], (
        "without `since`, our own section alone; no update check is needed"
    )
    assert changelog.asked == [
        ("https://raw.githubusercontent.com/oh2gba/neoaprs/v0.2.0/CHANGELOG.md", "0.2.0", "linux", MAX_BYTES)
    ]
    found, problem = await service.release_notes("0.2.0", since="0.1.0")
    assert problem == "" and [s.version for s in found] == ["0.2.0", "0.1.1"] and len(changelog.asked) == 1, (
        "every version after the one the page last saw, from the changelog kept"
    )
    assert await service.release_notes("0.2.0", since="0.2.0") == ([], "")
    assert await service.release_notes("0.1.1") == ([], "unknown_version") and len(changelog.asked) == 1


async def test_the_newer_version_takes_a_since_too_and_both_changelogs_are_kept() -> None:
    changelog = Changelog(NOTES)
    service = UpdateCheck(lambda: DEFAULTS, "0.1.0", "linux", Page(NEWER), environ={}, fetch_url=changelog)
    remember_stop(service.stop)
    await service.check()
    found, _ = await service.release_notes("0.2.0", since="0.1.1")
    assert [s.version for s in found] == ["0.2.0"]
    found, _ = await service.release_notes("0.1.0")
    assert [s.version for s in found] == ["0.1.0"]
    await service.release_notes("0.2.0")
    await service.release_notes("0.1.0")
    assert [url.split("/")[-2] for url, *_ in changelog.asked] == ["v0.2.0", "v0.1.0"], "one fetch for each tag"


async def test_our_own_notes_that_cannot_be_fetched_say_so() -> None:
    service = UpdateCheck(lambda: DEFAULTS, "0.2.0", "linux", Page(), environ={}, fetch_url=Changelog(None))
    remember_stop(service.stop)
    assert await service.release_notes("0.2.0", since="0.1.0") == ([], "unreachable")


async def test_the_page_asks_the_daemon_what_is_new_and_gets_the_sections(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(ENV_SWITCH, "1")
    fake = await version_page({"version": "9.9.9", "url": "https://oh2gba.github.io/neoaprs/", "message": "News"})
    for asks_the_server_too in (
        "NEOAPRS_CHAT_URL",
        "NEOAPRS_FREQUENCIES_URL",
        "NEOAPRS_SATELLITES_URL",
        "NEOAPRS_SKEDS_URL",
        "NEOAPRS_NEO_URL",
    ):
        monkeypatch.setenv(asks_the_server_too, fake.url)  # the switch turns these on too: none goes past this machine
    e = Env(tmp_path, web=True, settings={"update/url": fake.url})
    e.ctl.updatecheck.first_sec = 0.05
    e.ctl.updatecheck._fetch_url = Changelog("## 9.9.9\n\nEverything is new.\n\n## 0.0.1\n\nOld.\n")  # type: ignore[attr-defined]  # the fetch of the changelog, without the internet
    await e.start()
    page = await e.ws()
    await until(lambda: e.ctl.updatecheck.latest is not None)
    await page.send({"cmd": "release_notes", "version": "9.9.9"})
    answer = await page.expect("release_notes")
    assert answer == {
        "type": "release_notes",
        "version": "9.9.9",
        "since": "",
        "sections": [{"version": "9.9.9", "text": "Everything is new."}],
        "problem": "",
    }
    await page.send({"cmd": "release_notes", "version": "8.0.0"})
    answer = await page.expect("release_notes")
    assert answer["sections"] == [] and answer["problem"] == "unknown_version"
    await page.send({"cmd": "release_notes", "version": VERSION, "since": "0.0.0"})
    answer = await page.expect("release_notes")
    assert answer["version"] == VERSION and answer["since"] == "0.0.0" and answer["problem"] == "", (
        "our own version, with the page's `since` given back"
    )
    await e.stop()


async def test_a_daemon_of_the_tests_asks_nothing(tmp_path: Path) -> None:
    fake = await version_page({"version": "9.9.9", "url": "", "message": ""})
    e = Env(tmp_path, settings={"update/url": fake.url})
    e.ctl.updatecheck.first_sec = 0.01
    await e.start()
    await idle_for(0.2)
    assert fake.requests == [] and e.ctl.updatecheck.latest is None
    await e.stop()


# ---- the number of the installation --------------------------------------------------------------


async def test_the_number_is_made_once_as_32_hex_characters_kept_in_the_database_and_sent_as_id(tmp_path: Path) -> None:
    store = await store_at(tmp_path / "neoaprs.sqlite")
    page = Page(NEWER, NEWER)
    service = check(page, memory=store)
    assert await store.setting(INSTALL_ID) is None, "made when it is needed, not before"
    await service.check()
    await service.check()
    number = page.ids[0]
    assert re.fullmatch(r"[0-9a-f]{32}", number) and page.ids == [number, number]
    assert await store.setting(INSTALL_ID) == number


async def test_a_restart_on_the_same_database_sends_the_same_number_and_another_database_another(
    tmp_path: Path,
) -> None:
    store = await store_at(tmp_path / "one.sqlite")
    first, second = Page(NEWER), Page(NEWER)
    await check(first, memory=store).check()
    await check(second, memory=store).check()
    assert first.ids == second.ids
    other = Page(NEWER)
    await check(other, memory=await store_at(tmp_path / "two.sqlite")).check()
    assert other.ids != first.ids


async def test_a_row_that_is_not_a_number_of_that_form_is_made_again(tmp_path: Path) -> None:
    store = await store_at(tmp_path / "neoaprs.sqlite")
    for bad in ("", "ABCDEF0123456789ABCDEF0123456789", "0123", "x" * 32):
        assert await store.put_setting(INSTALL_ID, bad)
        page = Page(NEWER)
        await check(page, memory=store).check()
        assert re.fullmatch(r"[0-9a-f]{32}", page.ids[0]) and await store.setting(INSTALL_ID) == page.ids[0]


async def test_without_a_database_the_number_lasts_as_long_as_the_service() -> None:
    page = Page(NEWER, NEWER)
    service = check(page)
    await service.check()
    await service.check()
    assert re.fullmatch(r"[0-9a-f]{32}", page.ids[0]) and page.ids[0] == page.ids[1]


async def test_the_switch_that_is_off_sends_nothing_and_makes_no_number(tmp_path: Path) -> None:
    store = await store_at(tmp_path / "neoaprs.sqlite")
    page = Page(NEWER)
    service = check(page, environ={ENV_SWITCH: "0"}, memory=store, first_sec=0.02, every_sec=0.02)
    await service.start()
    await idle_for(0.15)
    await service.stop()
    assert page.asked == [] and await store.setting(INSTALL_ID) is None


def test_the_manual_the_notes_and_the_version_page_say_the_check_s_own_pace() -> None:
    root = Path(__file__).resolve().parent.parent
    places = ["docs/manual/install.md", "docs/manual/settings.md", "docs/design-notes.md", "server/version.php"]
    said = {place: (root / place).read_text(encoding="utf-8") for place in places}
    assert EVERY_SEC == 6 * 3600 and "every six hours" in said["docs/manual/install.md"]
    stale = [
        (place, phrase)
        for place, text in said.items()
        for phrase in (
            "daily update check",
            "the next question is the next day",
            "next try is the next day",
            "asked again the next day",
            "once a day with",
        )
        if phrase in text
    ]
    assert stale == []


async def test_each_tick_of_the_regular_check_is_told_to_what_is_fetched_at_its_pace() -> None:
    page = Page(NEWER, NEWER)
    service = check(page, first_sec=0.01, every_sec=0.01)
    ticks: list[int] = []
    service.ticked.connect(lambda: ticks.append(len(page.asked)))
    await service.start()
    await until(lambda: len(ticks) >= 2)
    await service.stop()
    assert ticks[:2] == [1, 2], "after each question"


async def test_no_tick_is_told_while_the_check_is_off() -> None:
    page = Page(NEWER)
    service = check(page, environ={ENV_SWITCH: "0"}, first_sec=0.01)
    ticks: list[int] = []
    service.ticked.connect(lambda: ticks.append(1))
    await service.start()
    await idle_for(0.1)
    await service.stop()
    assert ticks == [] and page.asked == []


async def test_a_change_of_the_settings_before_the_start_leaves_the_regular_check_running() -> None:
    page = Page(NEWER, NEWER, NEWER)
    service = check(page, first_sec=0.01, every_sec=0.01)
    assert not service.switched()
    await service.start()
    await until(lambda: len(page.asked) >= 2)
    await service.stop()


class SlowMemory:
    """A store that keeps nothing yet and yields at each read and write, as the database thread does."""

    def __init__(self) -> None:
        self.kept: dict[str, str] = {}

    async def setting(self, key: str) -> str | None:
        await asyncio.sleep(0)
        return self.kept.get(key)

    async def put_settings(self, data: dict[str, str]) -> bool:
        await asyncio.sleep(0)
        self.kept.update(data)
        return True


async def test_two_first_asks_for_the_installation_number_get_the_same_one_and_it_is_kept() -> None:
    memory = SlowMemory()
    service = check(Page(), memory=memory)  # type: ignore[arg-type]
    first, second = await asyncio.gather(service.install_id(), service.install_id())
    assert first == second == memory.kept[INSTALL_ID]
