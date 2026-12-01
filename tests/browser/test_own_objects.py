"""The My objects list of the Objects tab: Pause turns to Resume in the same box, the row says paused and is
dimmed, Resume brings it back; at a phone's width the row fits with both of its buttons, in the languages
with the longest words."""

import json
from typing import Any

import pytest

from tests.browser import drive
from tests.browser.drive import LONGEST, PHONE_WIDTHS

PANE = "#pane-objects"
ROW = f'{PANE} li.ownobject[data-name="CAMP"]'
PAUSE = f"{ROW} button.own-pause"
OBJECT = {
    "cmd": "object_set",
    "name": "CAMP",
    "kind": "object",
    "lat": drive.HOME[0] + 0.01,
    "lon": drive.HOME[1] + 0.01,
    "symbol_table": "/",
    "symbol_code": ";",
    "comment": "Field day camp, talk-in on 145.500 MHz",
    "course_deg": None,
    "speed_kmh": None,
    "path": None,
    "qru_group": "CLUB",
    "on_request": False,
    "radios": [1],
}
BOX = "s => { const r = document.querySelector(s).getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; }"
# What sticks out of the row or the page sideways: the page's own scroll, and the row's parts past its right edge
SIDEWAYS = """row => {
  const page = document.scrollingElement;
  const edge = document.querySelector(row).getBoundingClientRect().right;
  const out = [...document.querySelectorAll(row + ' *')].filter(e => e.getBoundingClientRect().right > edge + 0.5);
  return [page.scrollWidth - page.clientWidth, out.map(e => e.className || e.tagName)];
}"""


# The daemon's answers to the commands sent here, kept as they come
ANSWERS = """c => { const s = window.__neoSocket.current; window.__answers = window.__answers || [];
  s.addEventListener("message", e => { const m = JSON.parse(e.data); if (m.type === "error") window.__answers.push(m); });
  s.send(JSON.stringify(c)); }"""


def made(page: Any, radio: int) -> None:
    page.evaluate(ANSWERS, {**OBJECT, "radios": [radio]})
    drive.until(
        lambda: page.locator(ROW).count() == 1 or page.evaluate("window.__answers.length"),
        10,
        "the object in the list",
    )
    assert page.locator(ROW).count() == 1, page.evaluate("JSON.stringify(window.__answers)")
    drive.settle(page, PANE)


def state(page: Any) -> str:
    """The row's state as the list shows it."""
    return "paused" if "paused" in (page.locator(ROW).get_attribute("class") or "").split() else "live"


def press(page: Any, then: str) -> None:
    page.locator(PAUSE).click()
    drive.until(lambda: state(page) == then, 10, f"the object {then}")
    drive.settle(page, PANE)


@pytest.mark.parametrize("width", (*PHONE_WIDTHS, 1280))
@pytest.mark.parametrize("language", ("en", *LONGEST))
def test_pause_reads_resume_in_the_same_box_the_row_says_paused_and_the_row_fits_a_phone(
    browser: Any, own_demo: Any, faults: Any, language: str, width: int
) -> None:
    with drive.opened(browser, own_demo.url, faults, language=language, width=width, tab="objects") as page:
        drive.show_tab(page, "objects")
        made(page, own_demo.radios["dummy"])
        if state(page) == "paused":
            press(page, "live")
        before = page.evaluate(BOX, PAUSE)
        meta = page.locator(f"{ROW} .bulletin-meta")
        live = meta.inner_text()
        assert page.evaluate(SIDEWAYS, ROW) == [0, []], "the row fits sideways"
        press(page, "paused")
        row = page.locator(ROW)
        assert "paused" in (row.get_attribute("class") or "")
        assert meta.inner_text() not in ("", live), "the row says paused"
        if language == "en":
            assert meta.inner_text() == "paused" and page.locator(PAUSE).inner_text() == "Resume"
        assert page.evaluate(BOX, PAUSE) == before, "Pause and Resume are one box"
        assert page.evaluate(SIDEWAYS, ROW) == [0, []]
        assert float(page.evaluate(f"() => getComputedStyle(document.querySelector('{ROW} .own-main')).opacity")) < 1
        assert page.evaluate(f"() => getComputedStyle(document.querySelector('{PAUSE}')).opacity") == "1"
        delete = page.locator(f"{ROW} .bulletin-delete")
        assert delete.is_visible() and delete.bounding_box()["x"] + delete.bounding_box()["width"] <= width
        press(page, "live")
        assert page.evaluate(BOX, PAUSE) == before
    assert not faults.found, json.dumps(faults.found)
