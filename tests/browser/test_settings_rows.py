"""The rows of the Settings tab line up: in each box every list and text field that takes its row ends at one
right edge, every button after a field has one width, and nothing runs past the column of the (i), at a
desktop's width and on a phone, for a station of radios of many types; no such button's words are cut in any
of the nine languages."""

from collections.abc import Iterator
from typing import Any

import pytest

from tests.browser import drive
from tests.browser.drive import Demo, by_language

KINDS = ("direwolf", "direwolf-300", "kiss", "kiss-tcp", "mercury-own", "lora-serial", "dummy-lora", "dummy")

OPEN_ALL = """() => {
  for (const b of document.querySelectorAll('#pane-settings .groupfold[aria-expanded="false"]')) b.click();
  for (const d of document.querySelectorAll('#pane-settings details')) d.open = true;
}"""

# Per box (the innermost fieldset round a row): the right edges of the lists and fields that take their row,
# the widths of the buttons after a field, and the rows whose control runs past the column of the (i).
ROWS = """() => {
  const shown = (e) => e.checkVisibility({ visibilityProperty: true }) && e.getBoundingClientRect().width > 0;
  const boxes = new Map();
  for (const row of document.querySelectorAll('#pane-settings .field')) {
    if (!shown(row) || row.closest('.field-room, [inert]')) continue;
    const control = row.querySelector(':scope > .field-control');
    if (!control) continue;
    const box = row.closest('fieldset');
    const name = box?.querySelector(':scope > legend')?.textContent.trim() ?? '?';
    const kept = boxes.get(box) ?? { name, edges: {}, buttons: {}, past: [] };
    // a unit takes the slot at a desktop's width; on a phone it is as wide as its word
    const unitsTake = !document.querySelector('.size-phone');
    boxes.set(box, kept);
    const label = row.querySelector(':scope > label, :scope > .field-label')?.textContent.trim() ?? '?';
    const fields = [...control.querySelectorAll(':scope > select.input, :scope > input.input:not([type=checkbox])')];
    const end = control.getBoundingClientRect().right;
    const info = control.querySelector(':scope > .infotip');
    const column = end - 20;
    for (const f of fields.filter(shown)) {
      const right = f.getBoundingClientRect().right;
      const short = control.querySelector(':scope > .unit') && !unitsTake;
      if (f === fields.filter(shown).at(-1) && !short) kept.edges[label] = Math.round(right);
      if (right > column - 4 + 0.5) kept.past.push(`${label}: its field ends at ${Math.round(right)}, the (i) column at ${Math.round(column)}`);
    }
    if (fields.some(shown) && info && Math.abs(info.getBoundingClientRect().right - end) > 0.5)
      kept.past.push(`${label}: its (i) ends at ${Math.round(info.getBoundingClientRect().right)}, not at ${Math.round(end)}`);
    for (const b of control.querySelectorAll(':scope > .input ~ .btn'))
      if (shown(b)) kept.buttons[`${label}: ${b.textContent.trim()}`] = Math.round(b.getBoundingClientRect().width * 2) / 2;
  }
  return [...boxes.values()];
}"""

# The buttons after a field whose words do not fit them (both faces of a button that asks twice).
CUT = """() => [...document.querySelectorAll('#pane-settings .field-control > .input ~ .btn')]
  .filter((b) => b.scrollWidth > b.clientWidth + 0.5 || b.getBoundingClientRect().height > 40)
  .map((b) => `${b.textContent.trim()}: ${b.scrollWidth} px of words in ${b.clientWidth}`)"""


@pytest.fixture(scope="module")
def many_demo(tmp_path_factory: pytest.TempPathFactory, browser: Any) -> Iterator[Demo]:
    """A station of radios of many types; the first Sound card has a model as its control, the second (at 300
    baud, with its Mode) the operator's flrig."""
    demo = Demo(tmp_path_factory.mktemp("browser") / "demo", kinds=KINDS)
    demo.prepare()
    sound = [line.split()[1] for line in drive.neoaprs_db(demo.folder, "radios").splitlines() if "direwolf" in line]
    drive.neoaprs_db(demo.folder, "set", f"radio/{sound[0]}/rig", "hamlib:1051")
    drive.neoaprs_db(demo.folder, "set", f"radio/{sound[1]}/rig", "flrig")
    try:
        demo.start()
        yield demo
    finally:
        demo.stop()


def findings(page: Any) -> list[str]:
    page.evaluate(OPEN_ALL)
    drive.settle(page)
    found: list[str] = []
    for box in page.evaluate(ROWS):
        edges = sorted(set(box["edges"].values()))
        if edges and edges[-1] - edges[0] > 1:
            found.append(f"{box['name']}: the fields end at {box['edges']}")
        if len(set(box["buttons"].values())) > 1:
            found.append(f"{box['name']}: the buttons are {box['buttons']} wide")
        found += [f"{box['name']}: {line}" for line in box["past"]]
    return found


@pytest.mark.parametrize("width", (360, 1280))
def test_the_rows_of_each_settings_box_line_up(browser: Any, many_demo: Demo, faults: Any, width: int) -> None:
    with drive.opened(browser, many_demo.url, faults, width=width, tab="settings") as page:
        found = findings(page)
        wide = page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
    assert wide <= 0, f"the page scrolls sideways by {wide} px at {width} px"
    assert not found, f"at {width} px:\n  " + "\n  ".join(found[:40])


@pytest.mark.parametrize("width", (360, 1280))
@pytest.mark.parametrize("language", by_language())
def test_no_button_after_a_field_has_its_words_cut(
    browser: Any, many_demo: Demo, faults: Any, language: str, width: int
) -> None:
    with drive.opened(browser, many_demo.url, faults, language=language, width=width, tab="settings") as page:
        page.evaluate(OPEN_ALL)
        drive.settle(page)
        cut = page.evaluate(CUT)
        found = findings(page)
    assert not cut, f"{language} at {width} px:\n  " + "\n  ".join(cut[:20])
    assert not found, f"{language} at {width} px:\n  " + "\n  ".join(found[:40])
