"""The setup guide's Call step, on a station with no call (the other tests' daemon has one, so the guide never opens
there), at a phone's widths and a desktop's in every language: nothing over anything or past its box, and the
complaint under the call, as it comes and goes, moves nothing under it."""

from collections.abc import Iterator
from typing import Any

import pytest

from tests.browser import drive, rules
from tests.browser.drive import Demo, by_language
from tests.browser.test_every_screen import EDGE_GAP

TICK_TOP = "() => document.querySelector('#setup-server').getBoundingClientRect().top"
# a call the guide refuses by name, one that is no call at all, and a right one
CALLS = ("N0CALL", "OH2ABCDEFG", "OH2GBA", "")


@pytest.fixture(scope="module")
def no_call(tmp_path_factory: pytest.TempPathFactory, browser: Any) -> Iterator[Demo]:
    demo = Demo(tmp_path_factory.mktemp("browser") / "demo", call="")
    demo.prepare()
    try:
        demo.start()
        yield demo
    finally:
        demo.stop()


def step_findings(page: Any) -> list[str]:
    calls = (
        ("outside", [".setup", rules.selector({**rules.OUTSIDE, **rules.CUT})]),
        ("clipped", [".setup", rules.selector({**rules.ELLIPSIS, **rules.CUT})]),
        ("overlaps", [".setup", rules.selector(rules.OVERLAPS)]),
        ("edges", [".setup", EDGE_GAP, rules.selector({**rules.EDGES, **rules.ELLIPSIS, **rules.CUT})]),
    )
    return [line for check, args in calls for line in page.evaluate(f"a => NeoChecks.{check}(...a)", args)]


@pytest.mark.parametrize("width", (*drive.PHONE_WIDTHS, 1280))
@pytest.mark.parametrize("language", by_language())
def test_the_call_step_holds_together_and_its_complaint_moves_nothing(
    browser: Any, no_call: Demo, faults: Any, language: str, width: int
) -> None:
    with drive.opened(browser, no_call.url, faults, language=language, width=width, tab="messages") as page:
        page.locator(".setup #setup-server").wait_for()
        drive.settle(page)
        found = [f"empty: {line}" for line in step_findings(page)]
        top = page.evaluate(TICK_TOP)
        for call in CALLS:
            page.locator("input#setup-call").fill(call)
            drive.settle(page)
            found += [f"{call or 'cleared'}: {line}" for line in step_findings(page)]
            if (now := page.evaluate(TICK_TOP)) != top:
                found.append(f"{call or 'cleared'}: the server's tick moved from {top} to {now} px")
    assert not found, f"{language} at {width} px:\n  " + "\n  ".join(found[:30])
