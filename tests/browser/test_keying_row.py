"""The keying of a Sound card radio of either kind: no choice of it moves anything, the Address row of a
rig program has its room kept under every other keying, a wrong address only marks its field, and the
closed choice shows its whole words in every language at both widths. With the two Sound card radios not
connected, the header's Radios mark shows its whole words on a phone."""

from collections.abc import Iterator
from functools import partial
from typing import Any

import pytest

from tests.browser import drive
from tests.browser.drive import LANGUAGES, LONGEST, WIDTHS, Demo
from tests.browser.test_nothing_moves import CHOOSE, faults_of

KINDS = ("direwolf", "mercury")
KEYINGS = ("flrig", "vox", "rigctld", "cm108", "flrig")


@pytest.fixture(scope="module")
def sound_demo(tmp_path_factory: pytest.TempPathFactory, browser: Any) -> Iterator[Demo]:
    demo = Demo(tmp_path_factory.mktemp("browser") / "demo", more=KINDS)
    demo.prepare()
    try:
        demo.start()
        yield demo
    finally:
        demo.stop()


def keying_of(demo: Demo, kind: str) -> str:
    return f"set-radio-{demo.radios[kind]}-keying"


@pytest.mark.parametrize("width", WIDTHS)
@pytest.mark.parametrize("language", ("en", *LONGEST))
def test_no_keying_and_no_wrong_address_moves_anything(
    browser: Any, sound_demo: Demo, faults: Any, language: str, width: int
) -> None:
    found: list[str] = []
    with drive.opened(browser, sound_demo.url, faults, language=language, width=width, tab="settings") as page:
        for kind in KINDS:
            select = keying_of(sound_demo, kind)
            page.locator(f"#{select}").scroll_into_view_if_needed()
            for value in KEYINGS:
                moved, _ = drive.changes(
                    page, "#pane-settings", f"#{select}", partial(page.evaluate, CHOOSE, [select, value])
                )
                found += [f"{kind} {select} = {value}: {line}" for line in faults_of(select, moved)]
            address = page.locator(f"#{select}-address")

            def wrong(field: Any = address, select: str = select) -> None:
                field.fill("no such place")
                field.press("Enter")
                field.page.wait_for_function(
                    "id => document.getElementById(id)?.getAttribute('aria-invalid') === 'true'",
                    arg=f"{select}-address",
                )

            moved, _ = drive.changes(page, "#pane-settings", f"#{select}-address", wrong)
            found += [f"{kind} wrong address: {line}" for line in faults_of(select, moved)]
            if "PORT" in page.locator(f"#{select}").locator("xpath=ancestor::fieldset[1]").inner_text():
                found.append(f"{kind}: the words of a wrong address name the other keyings")
            page.evaluate(CHOOSE, [select, "vox"])
            drive.settle(page)
    assert not found, f"{language} at {width} px:\n  " + "\n  ".join(found[:30])


@pytest.mark.parametrize("width", (360, *WIDTHS))
@pytest.mark.parametrize("language", LANGUAGES)
def test_the_closed_keying_choice_shows_its_whole_words(
    browser: Any, sound_demo: Demo, faults: Any, language: str, width: int
) -> None:
    with drive.opened(browser, sound_demo.url, faults, language=language, width=width, tab="settings") as page:
        arrow = page.evaluate("NeoChecks.arrow()")
        cut = []
        for kind in KINDS:
            select = keying_of(sound_demo, kind)
            for value in ("vox", "cm108", "flrig", "rigctld"):
                page.evaluate(CHOOSE, [select, value])
                drive.settle(page)
                cut += page.evaluate(
                    "a => NeoChecks.selects(...a)", ["#pane-settings", arrow, f"#{select}", f"select:not(#{select})"]
                )
            page.evaluate(CHOOSE, [select, "vox"])
            drive.settle(page)
    assert not cut, f"{language} at {width} px:\n  " + "\n  ".join(dict.fromkeys(cut))


# The fields of the Settings tab whose label runs past its column into the control, and the (i) that a
# control's row has no room for, alone on a line of its own under the control it belongs to
CRAMPED = """() => { const out = [];
  for (const f of document.querySelectorAll('#pane-settings .field')) {
    if (!f.checkVisibility()) continue;
    const label = f.querySelector(':scope > label, :scope > .field-label');
    const name = label ? label.textContent.trim() : f.id;
    if (label) { const r = document.createRange(); r.selectNodeContents(label);
      const over = r.getBoundingClientRect().right - label.getBoundingClientRect().right;
      if (over > 0.5) out.push(`the label "${name}" runs ${Math.round(over)} px past its column`); }
    for (const i of f.querySelectorAll(':scope > .field-control > .infotip')) {
      const before = i.previousElementSibling;
      if (before && i.getBoundingClientRect().top >= before.getBoundingClientRect().bottom - 1)
        out.push(`the (i) of "${name}" stands alone under "${before.textContent.trim()}"`); } }
  return out; }"""


@pytest.mark.parametrize("width", drive.PHONE_WIDTHS)
@pytest.mark.parametrize("language", LANGUAGES)
def test_on_a_phone_no_label_of_a_radio_runs_into_its_control_and_no_info_stands_alone(
    browser: Any, sound_demo: Demo, faults: Any, language: str, width: int
) -> None:
    with drive.opened(browser, sound_demo.url, faults, language=language, width=width, tab="settings") as page:
        for kind in KINDS:
            page.evaluate(CHOOSE, [keying_of(sound_demo, kind), "flrig"])
        drive.settle(page)
        found = page.evaluate(CRAMPED)
    assert not found, f"{language} at {width} px:\n  " + "\n  ".join(dict.fromkeys(found))


# The header's Radios mark: its words, their width and the mark's, and what it says to a screen reader
RADIOS_MARK = """() => { const m = document.querySelector('.appheader .pill-radios'); if (!m) return null;
  const r = document.createRange(); r.selectNodeContents(m);
  return { text: m.textContent.trim(), label: m.getAttribute('aria-label'), words: r.getBoundingClientRect().width,
    box: m.clientWidth, cut: m.scrollWidth > m.clientWidth + 1 }; }"""


@pytest.mark.parametrize("width", drive.PHONE_WIDTHS)
@pytest.mark.parametrize("language", LANGUAGES)
def test_on_a_phone_the_radios_mark_shows_its_whole_words_and_says_the_whole_sentence(
    browser: Any, sound_demo: Demo, faults: Any, language: str, width: int
) -> None:
    with drive.opened(browser, sound_demo.url, faults, language=language, width=width, tab="settings") as page:
        page.wait_for_function("() => /2/.test(document.querySelector('.appheader .pill-radios')?.textContent ?? '')")
        drive.settle(page)
        mark = page.evaluate(RADIOS_MARK)
        found = page.evaluate("a => NeoChecks.clipped(...a)", [".appheader", None])
    assert not mark["cut"] and not found, f"{language} at {width} px: {mark}\n  " + "\n  ".join(found)
    assert mark["label"] and "2" in mark["label"], "the whole sentence is its label"
