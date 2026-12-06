"""Use UTC, under Non-metric units in Settings: unticked every time of the page is the viewer's (the browser is in
Helsinki), ticked it is UTC, at once and on every tab: a packet's time and Sked's. A time keeps its room in both
forms, in every language on a phone. The demo daemon has no chat: the page is told it."""

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import pytest

from tests.browser import drive
from tests.browser.test_lists import chat_lines, state

TICK = "#set-units-utc"
HELSINKI = ZoneInfo("Europe/Helsinki")
LANGUAGES = ("en", "de", "es", "fi", "fr", "it", "ja", "nl", "pt-BR")
PHONE = 360
GOLDEN = Path(__file__).resolve().parents[1] / "fixtures" / "wire" / "rows.json"
MARK = "OH9CLK>APRS:>the clock of the browser suite"
TIMES = """() => ({
    packet: [...document.querySelectorAll('#pane-packets tr')].find(r => r.textContent.includes('the clock of the browser suite'))
        ?.querySelector('td.time')?.textContent ?? null,
    chat: [...document.querySelectorAll('#pane-messages .chat-at')].map(e => e.textContent) })"""


def wire(at: datetime) -> str:
    return at.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def chat_of(page: Any) -> None:
    """The chat's lines."""
    state(page, "chat", {"state": "ok"})
    state(page, "chat_lines", chat_lines(1, 6))
    drive.settle(page)


def packet_of_ours(page: Any, at: datetime) -> None:
    """A packet heard at `at`, of the form the daemon's rows have (tests/fixtures/wire/rows.json)."""
    golden = json.loads(GOLDEN.read_text(encoding="utf-8"))["packets"]
    one = dict(next(iter(golden.values())))
    state(page, "packets", {"9000000": {**one, "id": 9000000, "radio_id": 1, "heard_at": wire(at), "tnc2": MARK}})
    drive.settle(page)


def clock_of(page: Any, utc: bool) -> None:
    """The station's clock as the daemon tells it."""
    config = page.evaluate("window.__neoSocket.last.config")
    config["values"]["units/utc"] = "true" if utc else "false"
    state(page, "config", config)
    drive.settle(page)


def times(page: Any) -> dict[str, Any]:
    """The times the Packets tab and Sked show, each looked at as a person does; back on Settings."""
    found: dict[str, Any] = {}
    for open_it in (lambda: drive.show_tab(page, "packets"), lambda: drive.open_sked(page)):
        open_it()
        found.update({k: v for k, v in page.evaluate(TIMES).items() if v not in (None, [])})
    drive.show_tab(page, "settings")
    return found


def shown(at: datetime, zone: Any, form: str) -> str:
    return at.astimezone(zone).strftime(form)


def test_the_tick_turns_every_time_of_the_page_at_once_and_the_daemon_keeps_it(
    browser: Any, own_demo: Any, faults: Any
) -> None:
    heard = datetime.now(UTC).replace(microsecond=0) - timedelta(minutes=3)
    with drive.opened(browser, own_demo.url, faults, tab="settings") as page:
        units = page.locator("#pane-settings .field:has(#set-units-non_metric)")
        tick = page.locator(TICK)
        assert not tick.is_checked()
        assert page.evaluate(
            "() => document.querySelector('#set-units-non_metric').closest('.field').nextElementSibling"
            ".contains(document.querySelector('#set-units-utc'))"
        ), "Use UTC is the row under Non-metric units"
        assert units.locator(".info-toggle").count() == page.locator(f".field:has({TICK}) .info-toggle").count()
        assert page.locator(f".field:has({TICK}) label").first.text_content() == "Use UTC"
        assert page.locator(f".field:has({TICK}) .info-toggle").get_attribute("title") is None
        packet_of_ours(page, heard)
        chat_of(page)
        local = times(page)
        assert local["packet"] == shown(heard, HELSINKI, "%H:%M:%S")
        assert local["chat"][0] == shown(datetime.fromisoformat("2026-11-28T10:01:00+00:00"), HELSINKI, "%H:%M")
        tick.click()
        page.wait_for_function("s => document.querySelector(s).checked", arg=TICK)
        drive.settle(page)
        utc = times(page)
        assert utc["packet"] == shown(heard, UTC, "%H:%M:%S")
        assert utc["chat"][0] == "10:01"
    with drive.opened(browser, own_demo.url, faults, tab="settings") as page:
        assert page.locator(TICK).is_checked(), "the daemon kept it"
        packet_of_ours(page, heard)
        assert times(page)["packet"] == shown(heard, UTC, "%H:%M:%S"), "a page that opens has the station's clock"
        page.locator(TICK).click()
        page.wait_for_function("s => !document.querySelector(s).checked", arg=TICK)
        drive.settle(page)
        assert times(page)["packet"] == shown(heard, HELSINKI, "%H:%M:%S")


@pytest.mark.parametrize("language", LANGUAGES)
def test_a_time_keeps_its_room_on_either_clock_on_a_phone(browser: Any, demo: Any, faults: Any, language: str) -> None:
    with drive.opened(browser, demo.url, faults, language=language, width=PHONE, height=780, tab="messages") as page:
        drive.open_sked(page)
        chat_of(page)
        boxes = []
        for utc in (False, True):
            clock_of(page, utc)
            boxes.append(
                page.evaluate(
                    """() => ({ width: document.documentElement.scrollWidth,
                        at: [...document.querySelectorAll('#pane-messages .chat-at')].map(e => e.getBoundingClientRect().width) })"""
                )
            )
        for box in boxes:
            assert box["width"] <= PHONE, f"{language}: the page is wider than the phone"
        assert boxes[0]["at"] == boxes[1]["at"], f"{language}: the chat's times keep their width"
