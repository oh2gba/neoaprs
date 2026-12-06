"""Tests for the suggested HF frequencies (neoaprs/services/frequencies.py, neoaprs/versions.py):
the `site/frequencies.json` file and its checks, when the service fetches it, the kept last good
list, fallbacks, and the `frequencies` and `radios` topics."""

import json
import logging
from pathlib import Path

import pytest

from neoaprs import mercury
from neoaprs.mercurymodem import Mercury
from neoaprs.services.frequencies import ENV_URL, FREQUENCIES_EVERY_SEC, Frequencies
from neoaprs.config import DEFAULTS
from neoaprs.services.updatecheck import ENV_SWITCH, UpdateCheck
from neoaprs.versions import (
    FREQUENCIES_ROW,
    FREQUENCIES_URL,
    MAX_FREQUENCIES,
    Frequency,
    Update,
    frequencies_text,
    on_this_computer,
    parse_frequencies,
)
from tests.support.env import Env, remember_stop, until
from tests.support.fakemercury import Air
from tests.support.storedb import store_at

ROOT = Path(__file__).resolve().parent.parent
FILE = b'{"frequencies": [{"band": "80 m", "dial": "3.5850 MHz USB"}, {"band": "40 m", "dial": "7.0410 MHz USB"}, {"band": "20 m", "dial": "14.1070 MHz USB"}, {"band": "6 m", "dial": "50.6200 MHz USB"}, {"band": "10 m", "dial": "28.1800 MHz USB"}]}'
# (the name is older than 6 m and 80 m: the project's list as shipped, by band)
TWO = [
    Frequency("80 m", "3.5850 MHz USB"),
    Frequency("40 m", "7.0410 MHz USB"),
    Frequency("20 m", "14.1070 MHz USB"),
    Frequency("10 m", "28.1800 MHz USB"),
    Frequency("6 m", "50.6200 MHz USB"),
]
BUILT_IN = [Frequency(band, dial) for band, dial in mercury.SUGGESTED]


class Server:
    """The project's file as a fetch function: the answers in turn (None is a server that is not
    there), and what it was asked."""

    def __init__(self, *answers: bytes | None) -> None:
        self.answers = list(answers)
        self.asked: list[tuple[str, str, str, int]] = []

    async def __call__(self, address: str, version: str, platform: str, max_bytes: int) -> bytes | None:
        self.asked.append((address, version, platform, max_bytes))
        return self.answers.pop(0) if self.answers else self.answers_last

    answers_last: bytes | None = None


class Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def service(
    server: Server, clock: Clock | None = None, environ: dict[str, str] | None = None, **more: object
) -> Frequencies:
    made = Frequencies(
        "0.17.0",
        "linux",
        server,
        first_sec=0.05,
        environ={} if environ is None else environ,
        clock=clock or Clock(),
        **more,
    )  # type: ignore[arg-type]
    remember_stop(made.stop)
    return made


# ---- the file


def test_the_file_of_the_site_is_a_list_the_daemon_understands_and_the_site_checks_the_same_two_forms() -> None:
    body = (ROOT / "site" / "frequencies.json").read_bytes()
    assert parse_frequencies(body) == TWO
    entries = json.loads(body)["frequencies"]
    assert [e["band"] for e in entries[:4]] == ["80 m", "40 m", "20 m", "6 m"] and entries[4]["band"] == "10 m", (
        "a copy that reads four entries at most still gets 6 m: a new band goes at the end"
    )


def test_every_entry_is_checked_and_a_bad_one_is_dropped_a_band_once_and_five_at_most_sorted_by_band() -> None:
    good = {"band": "30 m", "dial": "10.1462 MHz USB"}
    assert parse_frequencies(json.dumps({"frequencies": [good]})) == [Frequency("30 m", "10.1462 MHz USB")]
    for bad in (
        {"band": "40", "dial": "7.0410 MHz USB"},
        {"band": "40 m", "dial": "7.0410"},
        {"band": "40 m", "dial": "7.0410 MHz FM"},
        {"band": "<b>40 m</b>", "dial": "7.0410 MHz USB"},
        {"band": "40 m"},
        {"dial": "7.0410 MHz USB"},
        {"band": 40, "dial": "7.0410 MHz USB"},
        "7.0410 MHz USB",
        None,
        {"band": "40 m", "dial": "1234.5 MHz USB"},
        {"band": "1000 m", "dial": "7.0410 MHz USB"},
    ):
        assert parse_frequencies(json.dumps({"frequencies": [bad, good]})) == [Frequency("30 m", "10.1462 MHz USB")], (
            bad
        )

    def entry(band: str, dial: str) -> dict[str, str]:
        return {"band": band, "dial": dial}

    found = parse_frequencies(
        json.dumps(
            {
                "frequencies": [
                    entry("40 m", "7.0410 MHz USB"),
                    entry("40 m", "7.0600 MHz USB"),
                    entry(" 20 m ", " 14.1070 MHz USB "),
                    entry("30 m", "10.1462 MHz USB"),
                    entry("17 m", "18.1000 MHz USB"),
                    entry("6 m", "50.6200 MHz USB"),
                    entry("80 m", "3.5850 MHz USB"),
                ]
            }
        )
    )
    assert found == [
        Frequency("40 m", "7.0410 MHz USB"),
        Frequency("30 m", "10.1462 MHz USB"),
        Frequency("20 m", "14.1070 MHz USB"),
        Frequency("17 m", "18.1000 MHz USB"),
        Frequency("6 m", "50.6200 MHz USB"),
    ], (
        "a band once, spaces cut, the first five of the file (MAX_FREQUENCIES: the room of the HF box), the longest band first"
    )
    assert MAX_FREQUENCIES == 5


def test_a_file_that_is_no_list_or_has_no_good_entry_is_none() -> None:
    for body in (
        b"",
        b"not json",
        b"[]",
        b'{"frequencies": "7.0410"}',
        b'{"frequencies": []}',
        b'{"frequencies": [{"band": "x"}]}',
        b'{"other": 1}',
        b"null",
    ):
        assert parse_frequencies(body) is None, body


def test_the_list_is_kept_as_the_file_has_it_and_comes_back_the_same() -> None:
    assert parse_frequencies(frequencies_text(TWO)) == TWO


def test_the_address_is_the_projects_unless_a_server_on_this_computer_is_named() -> None:
    assert FREQUENCIES_URL == "https://neo.oh2gba.eu/frequencies.json"
    for good in ("http://127.0.0.1:8123/frequencies.json", "https://localhost/f.json"):
        assert on_this_computer(good), good
    for bad in (
        "https://neo.oh2gba.eu/frequencies.json",
        "http://127.0.0.1.evil.example/f.json",
        "http://user@127.0.0.1/f.json",
        "ftp://127.0.0.1/f",
        "http://127.0.0.1:port/f",
        "http://127.0.0.1/a b",
    ):
        assert not on_this_computer(bad), bad
    assert service(Server()).url == FREQUENCIES_URL
    assert (
        service(Server(), environ={ENV_URL: "http://127.0.0.1:8123/frequencies.json"}).url
        == "http://127.0.0.1:8123/frequencies.json"
    )
    assert service(Server(), environ={ENV_URL: "https://evil.example/frequencies.json"}).url == FREQUENCIES_URL, (
        "only a server of this computer is taken"
    )


# ---- the service


async def test_the_server_is_asked_a_minute_after_the_start_and_the_list_is_told_and_logged(
    caplog: pytest.LogCaptureFixture,
) -> None:
    server = Server(FILE)
    made = service(server)
    told = []
    made.changed.connect(lambda: told.append(list(made.listed)))
    with caplog.at_level(logging.INFO, logger="neoaprs.update"):
        await made.start()
        await until(lambda: made.listed == TWO)
    assert told == [TWO] and server.asked == [(FREQUENCIES_URL, "0.17.0", "linux", 8192)] and made.asked == 1
    assert any(
        "the project suggests the frequencies 80 m 3.5850 MHz USB, 40 m 7.0410 MHz USB, 20 m 14.1070 MHz USB, 10 m 28.1800 MHz USB, 6 m 50.6200 MHz USB (was none)"
        in r.getMessage()
        for r in caplog.records
    ), "a change of the list is a line at INFO"


async def test_a_page_that_shows_the_box_asks_at_most_every_fifteen_minutes_however_many_pages_there_are() -> None:
    server = Server(FILE)
    clock = Clock()
    made = service(server, clock)
    made.wanted()
    made.wanted()
    made.wanted()
    await until(lambda: made.listed == TWO)
    assert made.asked == 1, "three pages at once ask once"
    clock.now += FREQUENCIES_EVERY_SEC - 1
    made.wanted()
    assert made.asked == 1
    clock.now += 2
    server.answers_last = json.dumps({"frequencies": [{"band": "30 m", "dial": "10.1462 MHz USB"}]}).encode()
    made.wanted()
    await until(lambda: made.listed == [Frequency("30 m", "10.1462 MHz USB")])
    assert made.asked == 2 and FREQUENCIES_EVERY_SEC == 900.0


async def test_the_timer_of_the_first_minute_counts_as_an_asking_and_a_page_just_after_it_asks_nothing() -> None:
    server = Server(FILE)
    made = service(server)
    await made.start()
    await until(lambda: made.asked == 1)
    made.wanted()
    assert made.asked == 1


async def test_nothing_is_asked_while_the_update_check_is_off_in_the_environment() -> None:
    server = Server(FILE)
    made = service(server, environ={ENV_SWITCH: "0"})
    assert not made.enabled
    await made.start()
    made.wanted()
    await made.ask()
    await until(lambda: True)
    assert server.asked == [] and made.asked == 0 and made.listed == []


async def test_a_server_that_is_not_there_or_a_file_that_is_bad_leaves_the_last_good_list_as_it_was() -> None:
    server = Server(FILE, None, b"not json", b'{"frequencies": []}')
    clock = Clock()
    made = service(server, clock)
    told = []
    made.changed.connect(lambda: told.append(1))
    for expect in (1, 2, 3, 4):
        made.wanted()
        await until(lambda expect=expect: made.asked == expect and len(server.asked) == expect)  # type: ignore[misc]
        clock.now += FREQUENCIES_EVERY_SEC + 1
    assert made.listed == TWO and told == [1], "the same list again is told once, nothing else"


async def test_the_same_list_again_changes_nothing_and_tells_nothing() -> None:
    server = Server(FILE, FILE)
    clock = Clock()
    made = service(server, clock)
    told = []
    made.changed.connect(lambda: told.append(1))
    made.wanted()
    await until(lambda: len(told) == 1)
    clock.now += FREQUENCIES_EVERY_SEC + 1
    made.wanted()
    await until(lambda: len(server.asked) == 2)
    assert told == [1]


async def test_the_last_good_list_is_kept_and_told_at_the_next_start_before_the_server_is_asked(tmp_path: Path) -> None:
    store = await store_at(tmp_path / "neoaprs.sqlite")
    made = service(Server(FILE), memory=store)
    made.wanted()
    await until(lambda: made.listed == TWO)
    await until(lambda: True)
    assert parse_frequencies(await store.setting(FREQUENCIES_ROW) or "") == TWO, (
        "kept in the settings table, as a row that is not a setting"
    )
    told = []
    again = Frequencies("0.17.0", "linux", Server(None), first_sec=3600.0, environ={}, memory=store)
    remember_stop(again.stop)
    again.changed.connect(lambda: told.append(list(again.listed)))
    await again.start()
    await until(lambda: told == [TWO])
    await store.put_settings({FREQUENCIES_ROW: "garbage"})
    third = Frequencies("0.17.0", "linux", Server(None), first_sec=3600.0, environ={}, memory=store)
    remember_stop(third.stop)
    await third.start()
    await until(lambda: True)
    assert third.listed == [], "a row someone edited by hand is as good as none"


# ---- the box


async def test_the_modem_of_the_hf_radio_has_the_list_and_a_page_that_shows_the_box_asks_for_it(tmp_path: Path) -> None:
    air = Air(frame_sec=0.2)
    station = air.station()
    e = Env(tmp_path, radio=station, web=True)
    await e.start()
    server = Server(FILE)
    e.ctl.frequencies._fetch = server
    e.ctl.frequencies._environ = {}
    page = await e.ws()
    modem = lambda: page.topics.get("radios", {}).get("2", {}).get("modem") or {}  # noqa: E731
    await page.until(lambda: modem().get("state") == "running")
    assert modem()["frequencies"] == [
        {"band": "80 m", "dial": "3.5850 MHz USB"},
        {"band": "40 m", "dial": "7.0410 MHz USB"},
        {"band": "20 m", "dial": "14.1070 MHz USB"},
        {"band": "10 m", "dial": "28.1800 MHz USB"},
        {"band": "6 m", "dial": "50.6200 MHz USB"},
    ], "the built-in five until something better is known"
    assert "dial" not in modem()
    server.answers = [json.dumps({"frequencies": [{"band": "30 m", "dial": "10.1462 MHz USB"}]}).encode()]
    await page.send({"cmd": "frequencies"})
    await page.until(lambda: modem()["frequencies"] == [{"band": "30 m", "dial": "10.1462 MHz USB"}])
    assert len(server.asked) == 1
    await page.send({"cmd": "frequencies"})
    await page.quiet(0.3)
    assert len(server.asked) == 1, "the second asking is within the fifteen minutes"
    await e.stop()
    await air.aclose()


async def test_five_frequencies_go_through_the_topics_radios_and_frequencies_as_the_wire_says_one_to_five(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """versions.MAX_FREQUENCIES is five (the box keeps room for five lines): the wire's lists take
    five, and every message that leaves is checked against the models (NEOAPRS_VALIDATE_OUT=1)."""
    monkeypatch.setenv("NEOAPRS_VALIDATE_OUT", "1")
    # (not the built-in five: the change is seen)
    five = [
        {"band": "80 m", "dial": "3.5850 MHz USB"},
        {"band": "40 m", "dial": "7.0410 MHz USB"},
        {"band": "30 m", "dial": "10.1462 MHz USB"},
        {"band": "20 m", "dial": "14.1070 MHz USB"},
        {"band": "10 m", "dial": "28.1800 MHz USB"},
    ]
    assert MAX_FREQUENCIES == 5 and parse_frequencies(json.dumps({"frequencies": five}).encode()) == [
        Frequency(f["band"], f["dial"]) for f in five
    ]
    air = Air(frame_sec=0.2)
    station = air.station()
    e = Env(tmp_path, radio=station, web=True)
    await e.start()
    server = Server(json.dumps({"frequencies": five}).encode())
    e.ctl.frequencies._fetch = server
    e.ctl.frequencies._environ = {}
    page = await e.ws()
    await page.until(lambda: (page.topics.get("radios", {}).get("2", {}).get("modem") or {}).get("state") == "running")
    await page.send({"cmd": "frequencies"})
    await page.until(lambda: page.topics["radios"]["2"]["modem"]["frequencies"] == five)
    await page.until(
        lambda: [{"band": f["band"], "dial": f["dial"]} for f in page.topics["frequencies"]["frequencies"]] == five
    )
    assert len(server.asked) == 1 and not page.of("error")
    await e.stop()
    await air.aclose()


async def test_a_tick_of_the_update_check_fetches_the_list_again_and_the_running_copy_takes_the_change(
    tmp_path: Path,
) -> None:
    air = Air(frame_sec=0.2)
    e = Env(tmp_path, radio=air.station(), web=True)
    await e.start()
    old = json.dumps({"frequencies": [{"band": "40 m", "dial": "7.0541 MHz USB"}]}).encode()
    new = json.dumps({"frequencies": [{"band": "40 m", "dial": "7.0410 MHz USB"}]}).encode()
    server = Server(old, new)
    clock = Clock()
    e.ctl.frequencies._fetch, e.ctl.frequencies._environ, e.ctl.frequencies._clock = server, {}, clock
    e.ctl.updatecheck.ticked.emit()
    await until(lambda: e.ctl.frequencies.listed == [Frequency("40 m", "7.0541 MHz USB")])
    clock.now += 6 * 3600
    e.ctl.updatecheck.ticked.emit()
    await until(lambda: e.ctl.frequencies.listed == [Frequency("40 m", "7.0410 MHz USB")])
    assert len(server.asked) == 2
    await e.stop()
    await air.aclose()


async def test_the_box_shows_the_projects_list_else_the_built_in_five_whatever_the_version_page_answers(
    tmp_path: Path,
) -> None:
    assert Mercury(tmp_path).frequencies == BUILT_IN == TWO
    air = Air(frame_sec=0.2)
    e = Env(tmp_path, radio=air.station(), web=True)
    await e.start()
    one = [Frequency("20 m", "14.1070 MHz USB")]
    e.ctl.frequencies.listed = one
    e.ctl.frequencies.changed.emit()
    assert e.mercury.frequencies == one
    e.ctl.frequencies.listed = []
    e.ctl.frequencies.changed.emit()
    assert e.mercury.frequencies == BUILT_IN
    await e.stop()
    await air.aclose()


async def test_an_answer_of_the_version_page_that_still_names_a_dial_is_read_and_nothing_of_it_is_kept(
    tmp_path: Path,
) -> None:
    store = await store_at(tmp_path / "neoaprs.sqlite")
    answer = b'{"version": "9.0.0", "url": "https://neo.oh2gba.eu/", "message": "", "hf_dial": "7.0443 MHz USB"}'

    async def page(address: str, version: str, platform: str, install_id: str) -> bytes | None:
        return answer

    service = UpdateCheck(lambda: DEFAULTS, "0.1.0", "linux", page, environ={}, memory=store)
    remember_stop(service.stop)
    assert await service.check() == Update("9.0.0", "https://neo.oh2gba.eu/", "")
    assert [key for key in (await store.settings()) if key.startswith("update/")] == ["update/install_id"]
