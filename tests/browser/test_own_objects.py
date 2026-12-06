"""The My objects list of the Objects tab: Pause turns to Resume in the same box, the row says paused and is
dimmed, Resume brings it back; at a phone's width the row fits with both of its buttons, in the languages
with the longest words."""

import json
from typing import Any

import pytest

from tests.browser import drive
from tests.browser.drive import LONGEST, PHONE_WIDTHS
from tests.support.patience import PATIENCE_SEC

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


# Where a note or picker fixed in the window lies: its box, and the box of what opened it
PLACED = """([opened, by]) => [document.querySelector(opened), document.querySelector(by)]
  .map((e) => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; })"""


@pytest.mark.parametrize("width", (360, 1280))
def test_the_forms_note_and_symbol_picker_open_in_the_window_where_they_belong(
    browser: Any, own_demo: Any, faults: Any, width: int
) -> None:
    with drive.opened(browser, own_demo.url, faults, width=width, tab="objects") as page:
        drive.show_tab(page, "objects")
        made(page, own_demo.radios["dummy"])
        page.locator(f"{PANE} .objectlist").evaluate("e => e.scrollTo(0, e.scrollHeight)")
        page.locator(f"{PANE} .objectlist").evaluate("e => e.scrollTo(0, 0)")
        toggle = page.locator(f"{PANE} form .composebar-fields .info-toggle").first
        toggle.scroll_into_view_if_needed()
        toggle.click()
        page.locator(".info-text").wait_for()
        drive.settle(page, PANE)
        (note, button) = page.evaluate(PLACED, [".info-text", f"{PANE} form .info-toggle[aria-expanded=true]"])
        tall = page.evaluate("innerHeight")
        assert 0 <= note[1] and note[3] <= tall and 0 <= note[0] and note[2] <= width, (
            f"the note {note} is in the window"
        )
        assert note[1] >= button[3] - 1 or note[3] <= button[1] + 1, (
            f"the note {note} is under or over its (i) {button}"
        )
        assert min(abs(note[1] - button[3]), abs(button[1] - note[3])) < 24, (
            f"the note {note} is beside its (i) {button}"
        )
        page.keyboard.press("Escape")
        page.locator(f"{PANE} form .symbolbtn").first.click()
        page.locator(".sympick").wait_for()
        (backdrop, _) = page.evaluate(PLACED, [".sympick-backdrop", ".sympick"])
        assert backdrop == [0, 0, width, tall], f"the picker's backdrop {backdrop} covers the window"
        page.keyboard.press("Escape")


def test_a_row_being_killed_keeps_the_columns_of_the_list(browser: Any, fresh_demo: Any, faults: Any) -> None:
    with drive.opened(browser, fresh_demo.url, faults, width=1280, tab="objects") as page:
        drive.show_tab(page, "objects")
        made(page, fresh_demo.radios["dummy"])
        # The kill of an object not sent yet forgets it at once, with no row left killing. A new object goes out at
        # once, a changed one within a minute of its last packet waits out the minute: hence a daemon of its own.
        meta = f"{ROW} .bulletin-meta"
        drive.until(lambda: "sent once" in page.locator(meta).inner_text(), PATIENCE_SEC, "the object sent")
        others = page.locator(f"{PANE} li.ownobject:not(.killing)").count()
        assert others == 1, "the one row with buttons"
        before = page.evaluate(BOX, f"{ROW} .own-main")
        page.evaluate("c => window.__neoSocket.current.send(JSON.stringify(c))", {"cmd": "object_kill", "name": "CAMP"})
        drive.until(lambda: "killing" in (page.locator(ROW).get_attribute("class") or ""), 10, "the object killing")
        drive.settle(page, PANE)
        assert page.evaluate(BOX, f"{ROW} .own-main") == before, "the text keeps its width"
