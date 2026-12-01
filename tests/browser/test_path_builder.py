"""The path builder, opened from an object's Path: the window keeps its size and place whatever the line under
the PATH says (nothing, a warning, a PATH that cannot be sent) and however many hops the picture draws, and
nothing in it sticks out sideways, on a phone too."""

import json
from typing import Any

import pytest

from tests.browser import drive

PANE = "#pane-objects"
DIALOG = ".pathbuild"
BOX = "s => { const r = document.querySelector(s).getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; }"
# The parts of the window past its own right edge, and the page's own scroll sideways
SIDEWAYS = """s => {
  const page = document.scrollingElement;
  const edge = document.querySelector(s).getBoundingClientRect().right;
  const out = [...document.querySelectorAll(s + ' *')].filter(e => e.getBoundingClientRect().right > edge + 0.5);
  return [page.scrollWidth - page.clientWidth, out.map(e => e.getAttribute('class') || e.tagName)];
}"""


def opened_builder(page: Any) -> None:
    drive.show_tab(page, "objects")
    fold = page.locator(f"{PANE} form details.settings-fold").filter(has_text="Advanced").first
    if fold.get_attribute("open") is None:
        fold.locator("summary").click()
    fold.locator("button.pathbuild-open").click()
    page.locator(DIALOG).wait_for()
    drive.settle(page, DIALOG)


@pytest.mark.parametrize("width", (360, 1280))
def test_the_window_keeps_its_size_whatever_the_line_under_the_path_says(
    browser: Any, own_demo: Any, faults: Any, width: int
) -> None:
    with drive.opened(browser, own_demo.url, faults, width=width, tab="objects") as page:
        opened_builder(page)
        field = page.locator(f"{DIALOG} .pathbuild-field")
        line = page.locator(f"{DIALOG} .pathbuild-judgement")
        sizes = {}
        for typed in ("WIDE2-2", "WIDE3-3", "WIDE2-1,TCPIP", "OH2A,OH2B,OH2C,OH2D,OH2E,OH2F,OH2G,OH2H,OH2I", ""):
            field.fill(typed)
            drive.settle(page, DIALOG)
            sizes[typed] = (line.inner_text(), page.evaluate(BOX, DIALOG), page.evaluate(SIDEWAYS, DIALOG))
        boxes = {json.dumps(box) for _, box, _ in sizes.values()}
        assert len(boxes) == 1, f"the window moved or changed size: {sizes}"
        assert all(out == [0, []] for _, _, out in sizes.values()), f"something sticks out sideways: {sizes}"
        assert [said for said, _, _ in sizes.values()] == [
            "",
            "WIDE3-3 is not recommended",
            "TCPIP never goes on the air",
            "A PATH has 8 elements at most",
            "",
        ]
        page.keyboard.press("Escape")
    assert not faults.found, json.dumps(faults.found)
