"""The PSK Reporter row of a Mercury radio's box, opened: Enable, the dial rows only where the radio has no control, and the
status of the reports, whose room is kept, so the box keeps its height when Enable is ticked or the state
changes; a controlled radio's box has no empty rows."""

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from tests.browser import drive
from tests.browser.drive import Demo
from tests.browser.test_nothing_moves import CHOOSE
from tests.browser.test_settings_rows import OPEN_ALL

DIAL_MHZ = "14.105"
# The status rows' arrows closed: a status fold opened behind a radio's row holds the list of the stations reported,
# which goes with Enable off; OPEN_ALL opens a fold only if the radio's status had come before it.
CLOSE_STATUS = """() => {
  for (const d of document.querySelectorAll('#pane-settings details.statusfold')) d.open = false;
}"""


@pytest.fixture
def psk_demo(tmp_path: Path, browser: Any) -> Iterator[Demo]:
    """Two Mercury radios of the operator's own program reporting, the second controlled by flrig."""
    demo = Demo(tmp_path / "demo", kinds=("dummy", "mercury-own", "mercury-own"))
    demo.prepare()
    ids = [line.split()[1] for line in drive.neoaprs_db(demo.folder, "radios").splitlines() if "mercury-own" in line]
    for radio in ids:
        drive.neoaprs_db(demo.folder, "set", f"radio/{radio}/psk_report", "true")
    drive.neoaprs_db(demo.folder, "set", f"radio/{ids[1]}/rig", "flrig")
    demo.radios = {"plain": int(ids[0]), "controlled": int(ids[1])}
    try:
        demo.start()
        yield demo
    finally:
        demo.stop()


def box(page: Any, radio: int) -> Any:
    return page.locator(f'fieldset.subbox[data-radio="{radio}"] details.pskfold')


def line_of(page: Any, radio: int) -> str:
    return str(box(page, radio).locator(".pskstatus .tncstatus").inner_text())


def height(page: Any, radio: int) -> float:
    found = box(page, radio).bounding_box()
    assert found is not None
    return found["height"]


@pytest.mark.parametrize("width", (360, 1280))
def test_the_box_keeps_its_height_with_enable_and_the_state_and_a_controlled_one_has_no_empty_rows(
    browser: Any, psk_demo: Demo, faults: Any, width: int
) -> None:
    plain, controlled = psk_demo.radios["plain"], psk_demo.radios["controlled"]
    with drive.opened(browser, psk_demo.url, faults, width=width, tab="settings") as page:
        page.evaluate(OPEN_ALL)
        drive.until(lambda: line_of(page, plain) == "Held back: no frequency known", drive.STEP_MS / 1000, "no dial")
        drive.until(lambda: line_of(page, controlled) not in ("", "Off"), drive.STEP_MS / 1000, "the controlled one")
        page.evaluate(CLOSE_STATUS)
        drive.settle(page)
        first = height(page, plain)
        page.evaluate(CHOOSE, [f"set-radio-{plain}-dial", "other"])
        number = page.locator(f"#set-radio-{plain}-dial-number")
        number.fill(DIAL_MHZ)
        number.press("Enter")
        drive.until(lambda: line_of(page, plain) == "Nothing to report yet", drive.STEP_MS / 1000, "waiting")
        drive.settle(page)
        assert height(page, plain) == first, "another state, the same height"
        page.locator(f"#set-radio-{plain}-psk_report").click()
        drive.settle(page)
        assert height(page, plain) == first, "Enable off, the same height"
        page.locator(f"#set-radio-{plain}-psk_report").click()
        drive.settle(page)

        rows = box(page, controlled).locator(".field")
        assert rows.count() == 1, "a controlled radio's box: Enable, then the status"
        assert box(page, controlled).locator(".field-room").count() == 0
        on = height(page, controlled)
        page.locator(f"#set-radio-{controlled}-psk_report").click()
        drive.settle(page)
        assert box(page, controlled).locator(".pskstatus.field-room").count() == 1
        assert height(page, controlled) == on, "Enable off, the same height"
        page.locator(f"#set-radio-{controlled}-psk_report").click()
        drive.settle(page)
