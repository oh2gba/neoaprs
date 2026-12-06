"""Sked, the Internet chat of the Messages tab, as one uses it: the calls offered after an @ over the page and
taken by the keys, and a line with emoji that keeps the height of a line. The demo daemon has no chat: the page
is told the daemon's frames, and a line said is kept here."""

from typing import Any

import pytest

from tests.browser import drive
from tests.browser.test_lists import chat_lines, state


FAMILY = "\U0001f468‍\U0001f469‍\U0001f467"
SAID = """() => { const s = window.__neoSocket.current; window.__neoKept = []; const send = s.send.bind(s);
    s.send = (d) => JSON.parse(d).cmd === "chat_say" ? window.__neoKept.push(JSON.parse(d)) : send(d); }"""


def chat_of(page: Any, first: int = 1, last: int = 40) -> None:
    state(page, "chat", {"state": "ok"})
    state(page, "chat_lines", chat_lines(first, last))
    drive.settle(page)


# (where the list of calls stands, whether it is on top at its first option, and whether it is cut by the screen)
OFFERED = """() => { const l = document.querySelector('#chat-mentions'); const r = l.getBoundingClientRect();
    const o = l.querySelector('[role=option]').getBoundingClientRect();
    const top = document.elementFromPoint(o.left + o.width / 2, o.top + o.height / 2);
    return { box: [r.left, r.top, r.right, r.bottom], onTop: l.contains(top), field: document.querySelector('#chat-text').getBoundingClientRect().top }; }"""


@pytest.mark.parametrize(("width", "height"), [(360, 740), (1280, 900)])
def test_an_at_offers_the_calls_of_the_chat_over_the_page_moving_nothing_and_the_keys_take_one(
    browser: Any, demo: Any, faults: Any, width: int, height: int
) -> None:
    with drive.opened(browser, demo.url, faults, width=width, height=height, tab="messages") as page:
        drive.open_sked(page)
        chat_of(page)
        page.evaluate(SAID)
        field = page.locator("#chat-text")
        field.scroll_into_view_if_needed()
        field.click()
        drive.settle(page)
        moved, came = drive.changes(page, "#pane-messages", "#chat-text", lambda: field.press("@"))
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
    with drive.opened(browser, demo.url, faults, width=width, tab="messages") as page:
        drive.open_sked(page)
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
            page, "#pane-messages", ".chat-line:last-child", lambda: state(page, "chat_lines", {**lines, **emoji})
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
