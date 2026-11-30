"""The keying of a Sound card radio of either kind: no choice of it moves anything, and the closed choice
shows its whole words in every language at both widths. The keyings of a radio's control are
test_radio_control.py's."""

from collections.abc import Iterator
from functools import partial
from typing import Any

import pytest

from tests.browser import drive
from tests.browser.drive import LANGUAGES, LONGEST, WIDTHS, Demo
from tests.browser.test_nothing_moves import CHOOSE, faults_of

KINDS = ("direwolf", "mercury")
KEYINGS = ("cm108", "vox", "cm108")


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
def test_no_keying_moves_anything(browser: Any, sound_demo: Demo, faults: Any, language: str, width: int) -> None:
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
            for value in ("vox", "cm108"):
                page.evaluate(CHOOSE, [select, value])
                drive.settle(page)
                cut += page.evaluate(
                    "a => NeoChecks.selects(...a)", ["#pane-settings", arrow, f"#{select}", f"select:not(#{select})"]
                )
            page.evaluate(CHOOSE, [select, "vox"])
            drive.settle(page)
    assert not cut, f"{language} at {width} px:\n  " + "\n  ".join(dict.fromkeys(cut))
