"""The chat of the HF tests tab as one uses it: the list dragged taller or shorter by the handle on its upper
edge on a desktop and the height kept across a reload, none of it on a phone, the calls offered after an @ over the page and taken by the keys,
and a line with emoji that keeps the height of a line. The demo daemon has no chat: the page is told the
daemon's frames, and a line said is kept here."""

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from tests.browser import drive
from tests.browser.test_lists import chat_lines, newest_in_view, state


FAMILY = "\U0001f468‍\U0001f469‍\U0001f467"
SAID = """() => { const s = window.__neoSocket.current; window.__neoKept = []; const send = s.send.bind(s);
    s.send = (d) => JSON.parse(d).cmd === "chat_say" ? window.__neoKept.push(JSON.parse(d)) : send(d); }"""
# (the list's height, the board's, the field's bottom and the viewport's height)
HEIGHTS = """() => ({ lines: document.querySelector('.chat-lines').getBoundingClientRect().height,
    board: document.querySelector('#pane-skeds .boardpane').getBoundingClientRect().height,
    field: document.querySelector('#chat-text').getBoundingClientRect().bottom, view: innerHeight })"""


def chat_of(page: Any, first: int = 1, last: int = 40) -> None:
    state(page, "chat", {"state": "ok"})
    state(page, "chat_lines", chat_lines(first, last))
    drive.settle(page)


def heights(page: Any) -> dict[str, float]:
    return dict(page.evaluate(HEIGHTS))


def drag_grip(page: Any, dy: float) -> None:
    grip = page.locator(".chat-grip").bounding_box()
    assert grip is not None
    x, y = grip["x"] + grip["width"] / 2, grip["y"] + grip["height"] / 2
    page.mouse.move(x, y)
    page.mouse.down()
    for n in range(1, 6):
        page.mouse.move(x, y + dy * n / 5)
    page.mouse.up()
    drive.settle(page)


def test_the_chat_dragged_taller_keeps_its_height_after_a_reload_and_shows_the_newest_line(
    browser: Any, demo: Any, faults: Any
) -> None:
    with drive.opened(browser, demo.url, faults, tab="skeds") as page:
        chat_of(page)
        was = heights(page)
        drag_grip(page, -120)
        now = heights(page)
        assert abs(now["lines"] - was["lines"] - 120) <= 1, f"the list follows the grip: {was} -> {now}"
        assert abs(now["board"] - was["board"] + 120) <= 1, "the board gives the room"
        assert abs(now["field"] - was["field"]) <= 0.5, "the field stays at the bottom"
        assert newest_in_view(page), "the newest line is in view"
        stored = page.evaluate("localStorage.getItem('NeoAPRS.chatheight')")
        assert stored == str(round(now["lines"]))
        page.reload()
        drive.ready(page)
        chat_of(page)
        assert abs(heights(page)["lines"] - now["lines"]) <= 1, "the height is kept"
        assert newest_in_view(page)
        drag_grip(page, 400)
        assert abs(heights(page)["lines"] - 6 * 16) <= 1, "never less than six rem"


def test_the_chat_dragged_past_the_tab_stops_at_the_room_the_tab_has(browser: Any, demo: Any, faults: Any) -> None:
    with drive.opened(browser, demo.url, faults, tab="skeds") as page:
        chat_of(page)
        drag_grip(page, -2000)
        now = heights(page)
        assert now["field"] <= now["view"] + 0.5, f"the field and Send stay on the screen: {now}"
        assert now["board"] <= 15, "the list took the board's room"
        assert newest_in_view(page)


def test_a_kept_height_larger_than_the_tab_is_shown_at_the_room_the_tab_has(
    browser: Any, demo: Any, faults: Any
) -> None:
    stored = {"chatheight": "5000"}
    with drive.opened(browser, demo.url, faults, height=700, tab="skeds", stored=stored) as page:
        chat_of(page)
        now = heights(page)
        assert now["field"] <= now["view"] + 0.5, f"the field and Send are on the screen: {now}"
        assert now["board"] <= 15, "the list took the board's room"


def test_the_chat_at_its_most_stays_in_the_tab_when_the_window_gets_smaller(
    browser: Any, demo: Any, faults: Any
) -> None:
    with drive.opened(browser, demo.url, faults, height=900, tab="skeds") as page:
        chat_of(page)
        drag_grip(page, -2000)
        page.set_viewport_size({"width": 1280, "height": 640})
        drive.settle(page)
        now = heights(page)
        assert now["field"] <= now["view"] + 0.5, f"the field and Send stay on the screen: {now}"
        assert now["board"] <= 15, "the list keeps all of the board's room"


def test_the_chat_is_a_rem_taller_by_ctrl_alt_up_on_its_grip(browser: Any, demo: Any, faults: Any) -> None:
    with drive.opened(browser, demo.url, faults, tab="skeds") as page:
        chat_of(page)
        was = heights(page)["lines"]
        page.locator(".chat-grip").focus()
        page.keyboard.press("Control+Alt+ArrowUp")
        drive.settle(page)
        assert abs(heights(page)["lines"] - was - 16) <= 1
        assert page.evaluate("localStorage.getItem('NeoAPRS.chatheight')") == str(round(was + 16))


# (the handle's box and its drawn bar: size, colour and opacity)
HANDLE = """() => { const g = document.querySelector('.chat-grip'); const s = getComputedStyle(g, '::before');
    const r = g.getBoundingClientRect(); const chat = document.querySelector('fieldset.chat').getBoundingClientRect();
    return { height: r.height, bottom: r.bottom, chatTop: chat.top, cursor: getComputedStyle(g).cursor,
        bar: [parseFloat(s.width), parseFloat(s.height)], colour: s.backgroundColor, opacity: s.opacity }; }"""


def test_the_chat_has_a_drawn_handle_on_its_upper_edge_that_a_pointer_finds(
    browser: Any, demo: Any, faults: Any
) -> None:
    with drive.opened(browser, demo.url, faults, tab="skeds") as page:
        chat_of(page)
        handle = page.evaluate(HANDLE)
        assert handle["height"] >= 12 and handle["cursor"] == "ns-resize", handle
        assert handle["bottom"] <= handle["chatTop"] + 1, f"it stands on the chat's upper edge: {handle}"
        assert handle["bar"][0] >= 24 and handle["bar"][1] >= 3, handle
        assert float(handle["opacity"]) > 0 and handle["colour"] not in ("rgba(0, 0, 0, 0)", "transparent"), handle
        quiet = handle["colour"]
        page.locator(".chat-grip").hover()
        drive.settle(page)
        assert page.evaluate(HANDLE)["colour"] != quiet, "stronger under the pointer"


EDGES = (
    """() => { const r = document.querySelector('fieldset.chat').getBoundingClientRect(); return [r.top, r.bottom]; }"""
)


def test_the_chats_upper_edge_follows_the_pointer_and_its_lower_edge_stays(
    browser: Any, demo: Any, faults: Any
) -> None:
    with drive.opened(browser, demo.url, faults, tab="skeds") as page:
        chat_of(page)
        top, bottom = page.evaluate(EDGES)
        drag_grip(page, -80)
        higher, still = page.evaluate(EDGES)
        assert abs(top - higher - 80) <= 2 and abs(still - bottom) <= 0.5, (
            f"up by 80: {(top, bottom)} -> {(higher, still)}"
        )
        drag_grip(page, 50)
        lower, still = page.evaluate(EDGES)
        assert abs(lower - higher - 50) <= 2 and abs(still - bottom) <= 0.5, "down is shorter"
        assert page.locator(".chat-lines + .chat-grip, .chat-lines ~ .chat-grip").count() == 0, (
            "no strip under the lines"
        )


def test_on_a_phone_the_chat_has_no_grip_and_a_height_kept_on_a_desktop_is_not_used(
    browser: Any, demo: Any, faults: Any
) -> None:
    stored = {"chatheight": "600"}
    with drive.opened(browser, demo.url, faults, width=360, height=740, tab="skeds", stored=stored) as page:
        chat_of(page)
        assert page.locator(".chat-grip").count() == 0
        assert page.locator(".chat-lines").evaluate("e => e.style.height") == ""


# (where the list of calls stands, whether it is on top at its first option, and whether it is cut by the screen)
OFFERED = """() => { const l = document.querySelector('#chat-mentions'); const r = l.getBoundingClientRect();
    const o = l.querySelector('[role=option]').getBoundingClientRect();
    const top = document.elementFromPoint(o.left + o.width / 2, o.top + o.height / 2);
    return { box: [r.left, r.top, r.right, r.bottom], onTop: l.contains(top), field: document.querySelector('#chat-text').getBoundingClientRect().top }; }"""


@pytest.mark.parametrize(("width", "height"), [(360, 740), (1280, 900)])
def test_an_at_offers_the_calls_of_the_chat_over_the_page_moving_nothing_and_the_keys_take_one(
    browser: Any, demo: Any, faults: Any, width: int, height: int
) -> None:
    with drive.opened(browser, demo.url, faults, width=width, height=height, tab="skeds") as page:
        chat_of(page)
        page.evaluate(SAID)
        field = page.locator("#chat-text")
        field.scroll_into_view_if_needed()
        field.click()
        drive.settle(page)
        moved, came = drive.changes(page, "#pane-skeds", "#chat-text", lambda: field.press("@"))
        assert [str(c) for c in moved if c.now is not None and "chat-mentions" not in c.name] == [], (
            "the list moves nothing"
        )
        assert page.locator("#chat-mentions").is_visible()
        options = page.locator("#chat-mentions [role=option]").all_inner_texts()
        assert options == ["OH2XYZ", "DL1ABC-10", "SM5ABC"], "newest first, each once, ours left out"
        found = page.evaluate(OFFERED)
        left, top, right, bottom = found["box"]
        assert found["onTop"] and top >= 0 and left >= 0 and right <= width + 0.5 and bottom <= found["field"] + 0.5
        field.press("s")
        assert page.locator("#chat-mentions [role=option]").all_inner_texts() == ["SM5ABC"]
        field.press("Backspace")
        field.press("ArrowDown")
        assert field.get_attribute("aria-activedescendant") == "chat-mention-1"
        field.press("Enter")
        assert field.input_value() == "@DL1ABC-10 "
        assert not page.locator("#chat-mentions").is_visible()
        assert page.evaluate("window.__neoKept") == [], "Enter took the call and sent nothing"
        field.press_sequentially("hi")
        field.press("Enter")
        assert page.evaluate("window.__neoKept") == [{"cmd": "chat_say", "text": "@DL1ABC-10 hi"}]


@pytest.mark.parametrize("width", drive.WIDTHS)
def test_a_line_with_emoji_keeps_the_height_of_a_line_and_moves_nothing_and_one_is_sent_whole(
    browser: Any, demo: Any, faults: Any, width: int
) -> None:
    with drive.opened(browser, demo.url, faults, width=width, tab="skeds") as page:
        lines = chat_lines(1, 3)
        for n in lines:
            lines[n]["text"] = "QRV"
        chat_of(page, 1, 0)
        state(page, "chat_lines", lines)
        drive.settle(page)
        plain = page.locator(".chat-line").last.evaluate("e => e.getBoundingClientRect().height")
        emoji = chat_lines(4, 4)
        emoji["4"]["text"] = (
            f"QRV {FAMILY} \U0001f44d\U0001f3fd 1️⃣ \U0001f3f4\U000e0067\U000e0062\U000e0073\U000e0063\U000e0074\U000e007f"
        )
        moved, _ = drive.changes(
            page, "#pane-skeds", ".chat-line:last-child", lambda: state(page, "chat_lines", {**lines, **emoji})
        )
        assert [str(c) for c in moved if c.now is not None and "li.chat-line" not in c.name] == [], (
            "a line coming moves nothing outside the list"
        )
        got = page.locator(".chat-line").last
        assert got.locator(".chat-text").inner_text() == emoji["4"]["text"], "the emoji are whole"
        assert abs(got.evaluate("e => e.getBoundingClientRect().height") - plain) <= 0.5, "a line of emoji is a line"
        page.evaluate(SAID)
        page.locator("#chat-text").fill(f"73 {FAMILY}")
        page.locator("#chat-text").press("Enter")
        assert page.evaluate("window.__neoKept") == [{"cmd": "chat_say", "text": f"73 {FAMILY}"}]


def wire(at: datetime) -> str:
    return at.strftime("%Y-%m-%dT%H:%M:%SZ")


def board_of(page: Any, planned: bool, tests: int = 3) -> None:
    """The board with a test tomorrow or none, three past tests (or `tests`), and the chat's lines."""
    now = datetime.now(UTC)
    rows = [
        {
            "id": "a1b2c3d4e5f6",
            "call": "OH2XYZ",
            "from": wire(now + timedelta(hours=20)),
            "to": wire(now + timedelta(hours=22)),
            "dial": "7.0541 MHz USB",
            "note": "",
            "ours": False,
        }
    ]
    past = [
        {
            "id": f"00000000000{n}",
            "call": "SM5ABC",
            "from": wire(now - timedelta(days=n + 1, hours=2)),
            "to": wire(now - timedelta(days=n + 1)),
            "dial": "14.1070 MHz USB",
            "note": "",
        }
        for n in range(tests)
    ]
    frequencies = [{"band": "40 m", "dial": "7.0541 MHz USB"}]
    skeds = {
        "state": "ok",
        "fetched_at": wire(now),
        "frequencies": frequencies,
        "rows": rows if planned else [],
        "past": past,
    }
    state(page, "skeds", skeds)
    chat_of(page, 1, 12)


# (the past tests' bottom edge, their fold's top and the chat's top)
PAST = """() => ({ past: document.querySelector('.sked-past').getBoundingClientRect().bottom,
    fold: document.querySelector('.sked-past .groupfold').getBoundingClientRect().top,
    chat: document.querySelector('fieldset.chat').getBoundingClientRect().top })"""
# (the past tests' rows wholly shown in their list and above the chat, the list scrolling, the chat's list height,
# the head over the lines, the handle's centre and the chat's)
OPENED = """() => { const list = document.querySelector('.sked-pastlist'); const l = list.getBoundingClientRect();
    const chat = document.querySelector('fieldset.chat').getBoundingClientRect();
    const whole = [...list.children].filter((r) => { const b = r.getBoundingClientRect();
        return b.height > 0 && b.top >= l.top - 0.5 && b.bottom <= l.bottom + 0.5 && b.bottom <= chat.top && b.top >= 0; }).length;
    const head = document.querySelector('.chat-head').getBoundingClientRect();
    const lines = document.querySelector('.chat-lines').getBoundingClientRect();
    const grip = document.querySelector('.chat-grip')?.getBoundingClientRect();
    return { whole, scrolls: list.scrollHeight > list.clientHeight + 1, lines: lines.height,
        over: head.bottom - lines.top, chatTop: chat.top,
        past: document.querySelector('.sked-past').getBoundingClientRect().bottom,
        centre: grip ? (grip.left + grip.right) / 2 - (chat.left + chat.right) / 2 : 0 }; }"""


@pytest.mark.parametrize("planned", (False, True), ids=("none", "planned"))
@pytest.mark.parametrize(("width", "height"), [(1280, 900), (360, 780)])
def test_the_past_tests_sit_just_above_the_chat_and_open_whole_above_it(
    browser: Any, demo: Any, faults: Any, width: int, height: int, planned: bool
) -> None:
    with drive.opened(browser, demo.url, faults, width=width, height=height, tab="skeds") as page:
        board_of(page, planned)
        was = page.evaluate(PAST)
        assert 0 <= was["chat"] - was["past"] <= 16, f"the past tests stand on the chat: {was}"
        page.locator(".sked-past .groupfold").click()
        drive.settle(page)
        opened = page.evaluate(OPENED)
        assert opened["whole"] == 3, f"the three past tests are shown whole above the chat: {opened}"
        page.locator(".sked-past .groupfold").click()
        drive.settle(page)
        again = page.evaluate(PAST)
        assert abs(again["fold"] - was["fold"]) <= 0.5 and abs(again["past"] - was["past"]) <= 0.5, (was, again)
        if width > 360:
            drag_grip(page, -100)
            dragged = page.evaluate(PAST)
            assert 0 <= dragged["chat"] - dragged["past"] <= 16, f"and follows the chat's edge: {dragged}"


@pytest.mark.parametrize(("width", "height"), [(1280, 900), (360, 780)])
def test_a_tall_chat_is_shorter_while_the_past_tests_are_open_and_has_its_height_back_when_they_close(
    browser: Any, demo: Any, faults: Any, width: int, height: int
) -> None:
    with drive.opened(browser, demo.url, faults, width=width, height=height, tab="skeds") as page:
        board_of(page, True, tests=7)
        if width > 360:
            drag_grip(page, -2000)
        stored = page.evaluate("localStorage.getItem('NeoAPRS.chatheight')")
        was = page.evaluate(PAST)
        tall = heights(page)["lines"]
        assert 0 <= was["chat"] - was["past"] <= 16 and was["fold"] >= 0, f"the past tests' fold is not covered: {was}"
        page.locator(".sked-past .groupfold").click()
        drive.settle(page)
        opened = page.evaluate(OPENED)
        assert opened["whole"] >= 4, f"at least four past tests are shown whole: {opened}"
        assert opened["past"] <= opened["chatTop"] + 0.5, f"the chat covers none of them: {opened}"
        assert opened["over"] <= 0.5, f"the chat's head is over none of its lines: {opened}"
        assert abs(opened["centre"]) <= 1, f"the handle is in the middle of the chat's edge: {opened}"
        if width > 360:
            assert opened["scrolls"], "the past tests past the fourth scroll inside their list"
            assert opened["lines"] < tall - 100, f"the chat made room: {tall} -> {opened}"
        page.locator(".sked-past .groupfold").click()
        drive.settle(page)
        assert abs(heights(page)["lines"] - tall) <= 1, "the chat has its height back"
        assert page.evaluate("localStorage.getItem('NeoAPRS.chatheight')") == stored, "the height kept is not changed"
        first = page.evaluate(
            """() => { const l = document.querySelector('.chat-lines'); l.scrollTop = 0;
            const f = l.querySelector('.chat-line').getBoundingClientRect();
            return [f.top - l.getBoundingClientRect().top, document.querySelector('.chat-head').getBoundingClientRect().bottom - f.top]; }"""
        )
        assert first[0] >= 0 and first[1] <= 0, f"the chat's first line is whole under its head: {first}"
