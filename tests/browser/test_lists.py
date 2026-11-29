"""The lists that grow: the chat of the HF tests tab and the lines put on APRS-IS behind the Internet row,
and the past tests that the operator takes off. The demo daemon has neither a chat, nor APRS-IS, nor the
sked board, so the page is told the daemon's frames (`__neoTell`, the page's own code takes them). Nothing a
reader scrolled up looks at moves when a line comes at the bound, nothing above a past test moves when it
goes, and the lists with lines pass the screen checks."""

from datetime import datetime, timedelta
from typing import Any

from neoaprs.clock import iso, utcnow

import pytest

from tests.browser import drive
from tests.browser.drive import WIDTHS
from tests.browser.test_every_screen import findings

REVISION = [10**6]
SERVER = "finland.aprs2.net:14580"


def tell(page: Any, message: dict[str, Any]) -> None:
    page.evaluate("m => window.__neoTell(m)", message)


def state(page: Any, topic: str, value: Any) -> None:
    REVISION[0] += 1
    tell(page, {"type": "state", "topic": topic, "rev": REVISION[0], "value": value})


def chat_lines(first: int, last: int) -> dict[str, Any]:
    calls = ("OH2XYZ", "OH2GBA-7", "SM5ABC", "DL1ABC-10")
    return {
        str(n): {
            "id": n,
            "at": f"2026-11-28T10:{n % 60:02d}:00Z",
            "call": calls[n % 4],
            "text": f"CQ test {n} on 7.0541 MHz, hearing you 579 here in the north" + (" and more" * (n % 5)),
            "ours": n % 4 == 1,
        }
        for n in range(first, last + 1)
    }


def sent_line(n: int) -> dict[str, Any]:
    tail = "very long status text without a break " * (n % 7)
    return {
        "at": f"2026-11-28T10:{n % 60:02d}:{n % 60:02d}Z",
        "radio": 1 if n % 3 else None,
        "line": f"OH2XYZ-{n % 9}>APRS,TCPIP*,qAC,OH2TST:!6012.34N/02443.21E-test {n} {tail}",
    }


def first_in_view(page: Any, box: str) -> dict[str, Any]:
    """The first row the reader sees in the list: its text and where it stands on the screen."""
    assert page.locator(box).evaluate("b => b.clientHeight > 50 && b.scrollTop > 0"), "the list is shown, scrolled up"
    return dict(
        page.evaluate(
            """box => { const b = document.querySelector(box); const top = b.getBoundingClientRect().top;
                const row = [...b.children].find(r => r.getBoundingClientRect().top > top + 4);
                return {text: row.textContent, top: row.getBoundingClientRect().top}; }""",
            box,
        )
    )


def stands(page: Any, box: str, text: str) -> float:
    return float(
        page.evaluate(
            "([box, text]) => [...document.querySelector(box).children].find(r => r.textContent === text)"
            ".getBoundingClientRect().top",
            [box, text],
        )
    )


def scrolled_up(page: Any, box: str) -> None:
    page.locator(box).evaluate("b => { b.scrollTop = Math.floor(b.scrollHeight / 3); }")
    drive.settle(page)


def ours(lines: list[str]) -> list[str]:
    return [f for f in lines if any(word in f for word in ("chat", "igate", "Server"))]


def open_sent_lines(page: Any) -> None:
    config = page.evaluate("window.__neoSocket.last.config")
    config["values"].update({"igate/gate": "true", "igate/enabled": "true"})
    state(page, "config", config)
    igate = {"enabled": True, "gate": True, "state": "connected", "server": SERVER, "reason": ""}
    state(page, "igate", {**igate, "gated": 12, "dropped": {}, "last_gated_at": "2026-11-28T10:00:00Z"})
    fold = page.locator(".igatestatus")
    fold.scroll_into_view_if_needed()
    fold.locator("summary").first.click()
    page.locator(".igatesent").wait_for()
    drive.settle(page)


@pytest.mark.parametrize("width", WIDTHS)
def test_the_chat_full_and_scrolled_up_holds_still_when_a_line_comes_and_the_oldest_goes(
    browser: Any, demo: Any, faults: Any, width: int
) -> None:
    with drive.opened(browser, demo.url, faults, width=width, tab="skeds") as page:
        state(page, "chat", {"state": "ok"})
        state(page, "chat_lines", chat_lines(1, 100))
        drive.settle(page)
        assert ours(findings(page, "en")) == []
        scrolled_up(page, ".chat-lines")
        seen = first_in_view(page, ".chat-lines")
        state(page, "chat_lines", chat_lines(2, 101))
        drive.settle(page)
        assert abs(stands(page, ".chat-lines", seen["text"]) - seen["top"]) < 1, "the line read moved"


def newest_in_view(page: Any) -> bool:
    """The newest line of the chat is whole in the list's view."""
    return bool(
        page.locator(".chat-lines").evaluate(
            """b => { const r = b.lastElementChild.getBoundingClientRect(), v = b.getBoundingClientRect();
                return b.clientHeight > 50 && r.top >= v.top - 1 && r.bottom <= v.bottom + 1; }"""
        )
    )


def away_and_back(page: Any) -> None:
    drive.show_tab(page, "stations")
    drive.show_tab(page, "skeds")


def chat_of(page: Any, first: int, last: int) -> None:
    state(page, "chat", {"state": "ok"})
    state(page, "chat_lines", chat_lines(first, last))
    drive.settle(page)


def test_the_chat_shows_the_newest_line_that_came_while_another_tab_was_shown(
    browser: Any, demo: Any, faults: Any
) -> None:
    with drive.opened(browser, demo.url, faults, tab="skeds") as page:
        chat_of(page, 1, 40)
        assert newest_in_view(page)
        drive.show_tab(page, "stations")
        state(page, "chat_lines", chat_lines(1, 41))
        drive.settle(page)
        drive.show_tab(page, "skeds")
        assert newest_in_view(page), "the line that came is in view"


def test_the_chat_first_shown_after_another_tab_shows_the_newest_line(browser: Any, demo: Any, faults: Any) -> None:
    with drive.opened(browser, demo.url, faults, tab="stations") as page:
        chat_of(page, 1, 40)
        drive.show_tab(page, "skeds")
        assert newest_in_view(page)


def test_the_chat_at_its_end_is_still_at_its_end_after_a_visit_to_another_tab(
    browser: Any, demo: Any, faults: Any
) -> None:
    with drive.opened(browser, demo.url, faults, tab="skeds") as page:
        chat_of(page, 1, 40)
        away_and_back(page)
        assert newest_in_view(page)
        state(page, "chat_lines", chat_lines(1, 41))
        drive.settle(page)
        assert newest_in_view(page), "it still follows"


def test_the_chat_scrolled_up_is_where_the_reader_left_it_after_a_visit_and_a_new_line_leaves_it_there(
    browser: Any, demo: Any, faults: Any
) -> None:
    with drive.opened(browser, demo.url, faults, tab="skeds") as page:
        chat_of(page, 1, 40)
        scrolled_up(page, ".chat-lines")
        seen = first_in_view(page, ".chat-lines")
        away_and_back(page)
        assert abs(stands(page, ".chat-lines", seen["text"]) - seen["top"]) < 1, "the line read is where it was"
        state(page, "chat_lines", chat_lines(1, 41))
        drive.settle(page)
        assert abs(stands(page, ".chat-lines", seen["text"]) - seen["top"]) < 1, "the line read moved"


def test_the_chat_scrolled_up_shows_the_line_the_reader_just_sent(browser: Any, demo: Any, faults: Any) -> None:
    with drive.opened(browser, demo.url, faults, tab="skeds") as page:
        chat_of(page, 1, 40)
        # (the demo daemon has no chat: the line is kept here, and comes back as the daemon's would)
        page.evaluate(
            """() => { const s = window.__neoSocket.current; window.__neoKept = []; const send = s.send.bind(s);
                s.send = (d) => JSON.parse(d).cmd === "chat_say" ? window.__neoKept.push(JSON.parse(d)) : send(d); }"""
        )
        scrolled_up(page, ".chat-lines")
        page.locator("#chat-text").fill("QRV on 7.0541")
        page.locator("#chat-text").press("Enter")
        assert page.evaluate("window.__neoKept") == [{"cmd": "chat_say", "text": "QRV on 7.0541"}]
        sent = chat_lines(41, 41)
        sent["41"].update({"call": "OH2TST", "text": "QRV on 7.0541", "ours": True})
        state(page, "chat_lines", {**chat_lines(1, 40), **sent})
        drive.settle(page)
        assert newest_in_view(page), "his own line is in view"


@pytest.mark.parametrize("scale", (1.1, 1.25, 1.5))
def test_the_chat_follows_the_newest_line_on_a_screen_scaled_by_a_fraction(
    browser: Any, demo: Any, faults: Any, scale: float
) -> None:
    with drive.opened(browser, demo.url, faults, tab="skeds", scale=scale) as page:
        chat_of(page, 1, 40)
        for last in range(41, 46):
            state(page, "chat_lines", chat_lines(1, last))
            drive.settle(page)
            assert newest_in_view(page), f"line {last} is in view"


@pytest.mark.parametrize("width", WIDTHS)
def test_the_sent_lines_full_and_scrolled_up_hold_still_when_a_line_comes_and_read_well(
    browser: Any, demo: Any, faults: Any, width: int
) -> None:
    with drive.opened(browser, demo.url, faults, width=width, tab="settings") as page:
        open_sent_lines(page)
        tell(page, {"type": "igate_sent", "whole": True, "lines": []})
        drive.settle(page)
        assert page.locator(".igatesent .empty").inner_text() == "No packet yet."
        tell(page, {"type": "igate_sent", "whole": True, "lines": [sent_line(n) for n in range(200)]})
        drive.settle(page)
        assert ours(findings(page, "en")) == []
        assert "14580" not in page.locator(".igatestatus").inner_text(), "the port is the log's"
        scrolled_up(page, ".igatesent")
        seen = first_in_view(page, ".igatesent")
        tell(page, {"type": "igate_sent", "whole": False, "lines": [sent_line(200)]})
        drive.settle(page)
        assert abs(stands(page, ".igatesent", seen["text"]) - seen["top"]) < 1, "the line read moved"
        widths = page.evaluate(
            "() => { const b = document.querySelector('.igatesent'); const w = b.clientWidth;"
            " return [w, Math.min(...[...b.querySelectorAll('.igatesent-line')].map(r => r.getBoundingClientRect().width))]; }"
        )
        assert widths[1] > widths[0] * 0.85, f"a line has the list's width, not a column beside the tag: {widths}"


def skeds_with(past: list[str]) -> dict[str, Any]:
    """The topic `skeds` with a test to come and the past tests named, an hour apart, newest first."""

    def at(hours: float) -> str:
        return iso(utcnow().replace(microsecond=0) + timedelta(hours=hours)) or ""

    def row(ident: str, start: float, call: str) -> dict[str, Any]:
        return {"id": ident, "call": call, "from": at(start), "to": at(start + 1), "dial": "7.0541 MHz USB", "note": ""}

    return {
        "state": "ok",
        "fetched_at": at(0),
        "frequencies": [{"band": "40 m", "dial": "7.0541 MHz USB"}],
        "rows": [{**row("0000000000aa", 2, "OH2XYZ"), "ours": False}],
        "past": [row(f"0000000000{n:02d}", -2 - 2 * n, "SM5ABC") for n in range(4) if f"p{n}" in past],
    }


# where each row stands in the pane's content: a shorter list scrolled to its end scrolls back, as any list does
PLACES = """rs => rs.map(r => { const pane = r.closest(".boardpane");
    return r.getBoundingClientRect().top - pane.getBoundingClientRect().top + pane.scrollTop; })"""


@pytest.mark.parametrize("width", WIDTHS)
def test_a_past_test_taken_off_asks_twice_sends_its_ids_and_goes_with_nothing_above_it_moving(
    browser: Any, demo: Any, faults: Any, width: int
) -> None:
    with drive.opened(browser, demo.url, faults, width=width, tab="skeds") as page:
        # (the demo daemon has no board: the command is kept here, not refused there)
        page.evaluate(
            """() => { const s = window.__neoSocket.current; window.__neoKept = []; const send = s.send.bind(s);
                s.send = (d) => JSON.parse(d).cmd === "sked_past_delete" ? window.__neoKept.push(JSON.parse(d)) : send(d); }"""
        )
        state(page, "skeds", skeds_with(["p0", "p1", "p2", "p3"]))
        drive.settle(page)
        page.locator(".sked-past legend button.groupfold").click()  # (folded at first)
        drive.settle(page)
        assert [f for f in findings(page, "en") if "sked" in f] == []
        rows = ".boardpane .sked"
        trash = page.locator(".sked-past .sked").nth(2).locator(".xbtn")
        trash.scroll_into_view_if_needed()
        drive.settle(page)
        tops = page.eval_on_selector_all(rows, PLACES)
        place = trash.bounding_box()
        trash.click()
        drive.settle(page)
        assert trash.bounding_box() == place and trash.get_attribute("class") == "xbtn armed", "sure? in its place"
        assert page.eval_on_selector_all(rows, PLACES) == tops
        trash.click()
        assert page.evaluate("window.__neoKept") == [{"cmd": "sked_past_delete", "ids": ["000000000002"]}]
        state(page, "skeds", skeds_with(["p0", "p1", "p3"]))
        drive.settle(page)
        after = page.eval_on_selector_all(rows, PLACES)
        assert len(after) == len(tops) - 1 and after[:3] == tops[:3], "the board and the newer past tests stay put"


def busy_board() -> dict[str, Any]:
    """The topic `skeds` with five tests to come, each with a note, and two past tests."""
    value = skeds_with(["p0", "p1"])
    first = value["rows"][0]
    start = datetime.fromisoformat(first["from"])
    value["rows"] = [
        {
            **first,
            "id": f"00000000001{n}",
            "call": call,
            "from": iso(start + timedelta(hours=n)),
            "to": iso(start + timedelta(hours=n + 1)),
            "note": "Mercury 10 W, dipole, will listen first",
        }
        for n, call in enumerate(("OH2XYZ", "SM5ABC", "DL1ABC", "OH3XYZ", "G4ABC"))
    ]
    return value


# (the rows of the board, the past tests' title, Plan a test and the chat, where they stand)
COLUMN = """() => { const box = s => document.querySelector(s)?.getBoundingClientRect();
    const rows = [...document.querySelectorAll('#pane-skeds .boardpane > .board > .sked')].map(r => r.getBoundingClientRect());
    const pane = document.querySelector('#pane-skeds .boardpane');
    return { rows: rows.map(r => [r.top, r.bottom]), past: box('.sked-past')?.bottom, plan: box('.sked-planbar')?.top,
      chat: box('#pane-skeds fieldset.chat')?.top, lines: box('.chat-lines')?.height, paneScrolls: pane.scrollHeight > pane.clientHeight + 1,
      wide: [...document.querySelectorAll('#pane-skeds *')].filter(e => e.getBoundingClientRect().right > innerWidth + 1).length }; }"""


@pytest.mark.parametrize(("width", "height"), [(390, 844), (360, 780)])
def test_the_hf_tests_tab_on_a_phone_is_one_column_with_the_board_whole_and_the_chat_reachable_with_the_keyboard_up(
    browser: Any, demo: Any, faults: Any, width: int, height: int
) -> None:
    with drive.opened(browser, demo.url, faults, width=width, height=height, tab="skeds") as page:
        state(page, "skeds", busy_board())
        state(page, "chat", {"state": "ok"})
        state(page, "chat_lines", chat_lines(1, 40))
        drive.settle(page)
        assert ours(findings(page, "en")) == [] and [f for f in findings(page, "en") if "sked" in f] == []
        assert page.locator(".sked-past legend button").get_attribute("aria-expanded") == "false"
        found = page.evaluate(COLUMN)
        assert len(found["rows"]) == 5 and all(bottom - top > 40 for top, bottom in found["rows"]), "each row whole"
        assert found["plan"] < found["rows"][0][0], "Plan a test above the board, in the first screen"
        assert found["plan"] < height / 2
        assert found["rows"][-1][1] <= found["past"] <= found["chat"], "one column, none over another"
        assert not found["paneScrolls"], "the tab scrolls as one, the board has no scroll of its own"
        assert found["lines"] >= 120 and found["wide"] == 0
        field = page.locator("#pane-skeds fieldset.chat input").first
        field.click()
        page.set_viewport_size({"width": width, "height": height - 300})  # (the keyboard up)
        page.wait_for_timeout(400)  # (the page scrolls the field into view after the keyboard's 300 ms)
        drive.settle(page)
        for part in (field, page.locator("#pane-skeds .chat-compose button[type='submit']")):
            place = part.bounding_box()
            shown = place is not None and place["y"] >= 84 and place["y"] + place["height"] <= height - 300 + 0.5
            assert shown, "the input and Send show"


# (the dialog's place, whether anything in it is wider than the screen, and each field and Post in it)
DIALOG = """() => { const d = document.querySelector('.skeddialog'); const r = d.getBoundingClientRect();
    const parts = ['#sked-day', '#sked-from', '#sked-to', '#sked-frequency', '#sked-dial', '#sked-note', "button[type='submit']"];
    return { box: [r.left, r.top, r.right, r.bottom], wide: [...d.querySelectorAll('*')].filter(e => e.getBoundingClientRect().right > innerWidth + 0.5).length,
      parts: parts.map(p => !!d.querySelector(p)) }; }"""


@pytest.mark.parametrize(("width", "height"), [(390, 844), (360, 740)])
@pytest.mark.parametrize("language", drive.LANGUAGES)
def test_plan_a_test_on_a_phone_is_the_whole_screen_with_nothing_cut_and_every_field_reachable_with_the_keyboard_up(
    browser: Any, demo: Any, faults: Any, width: int, height: int, language: str
) -> None:
    with drive.opened(browser, demo.url, faults, language=language, width=width, height=height, tab="skeds") as page:
        state(page, "skeds", busy_board())
        drive.settle(page)
        page.locator("button.sked-plan").click()
        page.locator(".skeddialog").wait_for()
        drive.settle(page)
        found = page.evaluate(DIALOG)
        assert found["box"] == [0, 0, width, height], "the whole screen, as the update window on a phone"
        assert found["wide"] == 0 and all(found["parts"])
        assert [f for f in findings(page, language) if "sked" in f] == [], "no text cut, the Frequency choice whole"
        page.set_viewport_size({"width": width, "height": 420})  # (the keyboard up)
        drive.settle(page)
        for part in (
            "#sked-day",
            "#sked-from",
            "#sked-to",
            "#sked-frequency",
            "#sked-dial",
            "#sked-note",
            "button[type='submit']",
        ):
            where = page.locator(f".skeddialog {part}")
            where.scroll_into_view_if_needed()
            place = where.bounding_box()
            assert place is not None and place["y"] >= 0 and place["y"] + place["height"] <= 420.5, part
        page.keyboard.press("Escape")
        page.locator(".skeddialog").wait_for(state="detached")


# (the chat's list, its line and its box, the bottom of the tab and whether the tab scrolls)
ROOM = """() => { const box = s => document.querySelector(s).getBoundingClientRect();
    const wrap = document.querySelector('#pane-skeds .skedswrap');
    return { lines: box('.chat-lines').height, line: parseFloat(getComputedStyle(document.querySelector('.chat-line')).lineHeight),
      chat: box('#pane-skeds fieldset.chat').bottom, bottom: wrap.getBoundingClientRect().bottom,
      scrolls: wrap.scrollHeight > wrap.clientHeight + 1 }; }"""


@pytest.mark.parametrize("board", ("short", "long"))
@pytest.mark.parametrize(("width", "height"), [(390, 844), (360, 740)])
def test_on_a_phone_the_chat_takes_the_room_under_the_board_and_its_field_shows_with_the_keyboard_up(
    browser: Any, demo: Any, faults: Any, width: int, height: int, board: str
) -> None:
    with drive.opened(browser, demo.url, faults, width=width, height=height, tab="skeds") as page:
        state(page, "skeds", skeds_with(["p0", "p1"]) if board == "short" else busy_board())
        state(page, "chat", {"state": "ok"})
        state(page, "chat_lines", chat_lines(1, 30))
        drive.settle(page)
        assert [f for f in findings(page, "en") if "sked" in f or "chat" in f] == []
        room = page.evaluate(ROOM)
        assert room["lines"] >= 6 * room["line"], "six lines at least"
        if board == "short":
            assert not room["scrolls"] and room["bottom"] - room["chat"] <= 12, (
                f"no empty screen under the chat: {room}"
            )
        else:
            assert room["scrolls"], "a long board and the chat scroll as one column"
        field = page.locator("#chat-text")
        field.click()
        page.set_viewport_size({"width": width, "height": 420})  # (the keyboard up)
        field.scroll_into_view_if_needed()
        drive.settle(page)
        top = page.evaluate("document.querySelector('#pane-skeds .skedswrap').getBoundingClientRect().top")
        for part in (field, page.locator("#pane-skeds .chat-compose button[type='submit']")):
            place = part.bounding_box()
            assert place is not None and place["y"] >= top and place["y"] + place["height"] <= 420.5, (
                "field and Send show"
            )
