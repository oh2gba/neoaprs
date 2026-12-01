"""Use UTC, under Non-metric units in Settings: unticked every time of the page is the viewer's (the browser is in
Helsinki), ticked it is UTC, at once and on every tab: a packet's time, the chat's, the HF tests' with their zone.
A time keeps its room in both forms, in every language on a phone. Plan a test sends the same moment in UTC
whichever clock its times were chosen on. The demo daemon has no board and no chat: the page is told them."""

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import pytest

from tests.browser import drive
from tests.browser.drive import WIDTHS
from tests.browser.test_lists import chat_lines, state

TICK = "#set-units-utc"
HELSINKI = ZoneInfo("Europe/Helsinki")
LANGUAGES = ("en", "de", "es", "fi", "fr", "it", "ja", "nl", "pt-BR")
PHONE = 360
GOLDEN = Path(__file__).resolve().parents[1] / "fixtures" / "wire" / "rows.json"
MARK = "OH9CLK>APRS:>the clock of the browser suite"
# The commands the page sends that are sked_post, kept here and not sent on.
KEPT = """() => { const s = window.__neoSocket.current; window.__neoKept = []; const send = s.send.bind(s);
    s.send = (d) => JSON.parse(d).cmd === "sked_post" ? window.__neoKept.push(JSON.parse(d)) : send(d); }"""
TIMES = """() => ({
    packet: [...document.querySelectorAll('#pane-packets tr')].find(r => r.textContent.includes('the clock of the browser suite'))
        ?.querySelector('td.time')?.textContent ?? null,
    chat: [...document.querySelectorAll('#pane-skeds .chat-at')].map(e => e.textContent),
    skeds: [...document.querySelectorAll('#pane-skeds .sked-when strong')].map(e => e.textContent) })"""


def wire(at: datetime) -> str:
    return at.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def tomorrow_at(hour: int) -> datetime:
    return (datetime.now(UTC) + timedelta(days=1)).replace(hour=hour, minute=0, second=0, microsecond=0)


def board(page: Any) -> None:
    """A test tomorrow evening and one over midnight, and the chat's lines."""
    ends = [(tomorrow_at(18), tomorrow_at(20)), (tomorrow_at(21), tomorrow_at(23) + timedelta(hours=2))]
    rows = [
        {
            "id": f"s{n}",
            "call": "OH2XYZ",
            "from": wire(a),
            "to": wire(b),
            "dial": "7.0541 MHz USB",
            "note": "",
            "ours": False,
        }
        for n, (a, b) in enumerate(ends)
    ]
    frequencies = [{"band": "40 m", "dial": "7.0541 MHz USB"}, {"band": "20 m", "dial": "14.1070 MHz USB"}]
    skeds = {"state": "ok", "fetched_at": wire(datetime.now(UTC)), "frequencies": frequencies, "rows": rows, "past": []}
    state(page, "skeds", skeds)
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
    """The times the Packets and HF tests tabs show, each looked at as a person does; back on Settings."""
    found: dict[str, Any] = {}
    for tab in ("packets", "skeds"):
        drive.show_tab(page, tab)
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
        board(page)
        local = times(page)
        assert local["packet"] == shown(heard, HELSINKI, "%H:%M:%S")
        assert local["chat"][0] == shown(datetime.fromisoformat("2026-11-28T10:01:00+00:00"), HELSINKI, "%H:%M")
        assert all(text.endswith(("\u00a0UTC+2", "\u00a0UTC+3")) for text in local["skeds"]), local["skeds"]
        tick.click()
        page.wait_for_function("s => document.querySelector(s).checked", arg=TICK)
        drive.settle(page)
        utc = times(page)
        assert utc["packet"] == shown(heard, UTC, "%H:%M:%S")
        assert utc["chat"][0] == "10:01"
        assert utc["skeds"][0].endswith("18:00 to 20:00\u00a0UTC"), utc["skeds"]
        assert utc["skeds"][1].endswith("01:00\u00a0UTC") and " 21:00 to " in utc["skeds"][1], utc["skeds"]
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
    with drive.opened(browser, demo.url, faults, language=language, width=PHONE, height=780, tab="skeds") as page:
        board(page)
        boxes = []
        for utc in (False, True):
            clock_of(page, utc)
            boxes.append(
                page.evaluate(
                    """() => ({ width: document.documentElement.scrollWidth,
                        when: [...document.querySelectorAll('#pane-skeds .sked-when')].map(e => {
                            const r = e.getBoundingClientRect(); return [r.left, r.right, r.height]; }),
                        at: [...document.querySelectorAll('#pane-skeds .chat-at')].map(e => e.getBoundingClientRect().width) })"""
                )
            )
        for box in boxes:
            assert box["width"] <= PHONE, f"{language}: the page is wider than the phone"
            assert all(left >= 0 and right <= PHONE for left, right, _ in box["when"]), f"{language}: {box['when']}"
        assert boxes[0]["at"] == boxes[1]["at"], f"{language}: the chat's times keep their width"
        assert [h for *_, h in boxes[0]["when"]] == [h for *_, h in boxes[1]["when"]], f"{language}: {boxes}"


def plan(page: Any, day: str, start: str, end: str) -> dict[str, Any]:
    """Plan a test with the times chosen on the page's clock; the command it sends."""
    page.evaluate(KEPT)
    page.locator("#pane-skeds .sked-plan").click()
    dialog = page.locator(".skeddialog")
    dialog.wait_for()
    for field, value in (("#sked-day", day), ("#sked-from", start), ("#sked-to", end)):
        dialog.locator(field).select_option(value)
    dialog.locator("button[type=submit]").click()
    page.wait_for_function("() => window.__neoKept.length === 1")
    return dict(page.evaluate("window.__neoKept[0]"))


@pytest.mark.parametrize("width", WIDTHS)
def test_plan_a_test_sends_the_same_moment_in_utc_on_either_clock(
    browser: Any, demo: Any, faults: Any, width: int
) -> None:
    day = (datetime.now(HELSINKI) + timedelta(days=3)).date()
    local_start = datetime(day.year, day.month, day.day, 21, 0, tzinfo=HELSINKI)
    utc_start = local_start.astimezone(UTC)
    sent = []
    labels = []
    for utc, start in ((False, local_start), (True, utc_start)):
        with drive.opened(browser, demo.url, faults, width=width, tab="skeds") as page:
            board(page)
            clock_of(page, utc)
            sent.append(
                plan(
                    page,
                    start.date().isoformat(),
                    start.strftime("%H:%M"),
                    (start + timedelta(hours=2)).strftime("%H:%M"),
                )
            )
            labels.append(page.locator(".skeddialog label[for=sked-from]").text_content())
    assert labels[0] in ("Time (UTC+2)", "Time (UTC+3)") and labels[1] == "Time (UTC)", labels
    assert sent[0] == sent[1], sent
    assert sent[0]["from"] == wire(local_start) and sent[0]["to"] == wire(local_start + timedelta(hours=2))
