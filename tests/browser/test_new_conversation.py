"""New conversation, the window of the + of Messages: it stands over the page, whole on the screen."""

from typing import Any

import pytest

from tests.browser import drive

# (the window's box, whether it is on top at its middle, how its backdrop is placed, the screen's size)
PLACED = """() => { const d = document.querySelector('[role=dialog]'); const r = d.getBoundingClientRect();
    const top = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
    return { box: [r.left, r.top, r.right, r.bottom], onTop: d.contains(top),
        position: getComputedStyle(d.parentElement).position, screen: [innerWidth, innerHeight] }; }"""


@pytest.mark.parametrize(("width", "height"), [(360, 740), (1280, 900)])
def test_the_plus_of_messages_opens_its_window_over_the_page_whole_on_the_screen(
    browser: Any, demo: Any, faults: Any, width: int, height: int
) -> None:
    with drive.opened(browser, demo.url, faults, width=width, height=height, tab="messages") as page:
        page.locator(".convlist-add").click()
        page.locator("#msg-new-call").wait_for()
        drive.settle(page)
        found = page.evaluate(PLACED)
        left, top, right, bottom = found["box"]
        wide, high = found["screen"]
        assert found["position"] == "fixed", "the window is over the page, not a part of it"
        assert found["onTop"], "nothing lies over the window"
        assert left >= 0 and top >= 0 and right <= wide + 0.5 and bottom <= high + 0.5, found
        assert page.locator("#msg-new-call").evaluate("e => e === document.activeElement"), "the call has the focus"
