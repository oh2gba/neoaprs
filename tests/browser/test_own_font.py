"""The page's own fonts (ui/src/styles/fonts.css, ui/src/lib/fontwait.ts): a font that comes late is waited for and
no text is ever shown in one font and then another; a font that never comes leaves the page whole in the
system's fonts."""

import re
import time
from typing import Any

import pytest

from tests.browser import drive, rules
from tests.browser.drive import TABS, WIDTHS
from tests.browser.test_every_screen import walk

LATE_SEC = 0.8
BLOCK_MS = 3000  # FONT_WAIT_MS of ui/src/lib/fontwait.ts, the block period of font-display: block
FONT_FILES = "**/assets/atkinson-hyperlegible-*.woff2"
FAILED = re.compile(
    r"^console error: Failed to load resource: net::ERR_FAILED$"
)  # the browser's word for an aborted file
# Each frame from the first one with the tab bar: the time, the width of a tab's label, its font and whether
# its text is painted (not hidden by the block period), until the page has settled.
WATCH = """(() => {
  const seen = (window.__fontFrames = []);
  const frame = () => {
    const label = document.querySelector('#tab-stations');
    if (label) {
      const face = getComputedStyle(label).fontFamily;
      seen.push({
        at: performance.now(),
        width: label.getBoundingClientRect().width,
        face,
        ours: document.fonts.check('14px "Atkinson Hyperlegible Next"'),
        late: document.documentElement.classList.contains('fonts-late'),
      });
    }
    if (seen.length < 120) requestAnimationFrame(frame);
  };
  requestAnimationFrame(frame);
})();"""


def late(route: Any) -> None:
    time.sleep(LATE_SEC)  # the network's delay this test is about, not a wait for the page
    route.continue_()


def test_a_font_that_comes_late_is_waited_for_and_no_text_changes_its_font(
    browser: Any, demo: Any, faults: Any
) -> None:
    with drive.opened(browser, demo.url, faults, init=WATCH, routes={FONT_FILES: late}) as page:
        page.wait_for_function("() => window.__fontFrames.length >= 120")
        frames = page.evaluate("window.__fontFrames")
    first = frames[0]
    assert first["ours"] and not first["late"], f"the first frame with text was in the system's font: {first}"
    assert LATE_SEC * 1000 <= first["at"] < BLOCK_MS, (
        f"the page showed at {first['at']:.0f} ms: it waits for its font, and not past the block period"
    )
    assert {f["width"] for f in frames} == {first["width"]}, "a label changed its width once shown"


def test_a_font_that_never_comes_leaves_the_page_whole_in_the_systems_fonts(browser: Any, demo: Any) -> None:
    faults = drive.Faults((*rules.quiet_patterns(), re.compile(r"atkinson-hyperlegible-\w+-[\w-]{8}\.woff2"), FAILED))
    found: list[str] = []
    for width in WIDTHS:
        with drive.opened(browser, demo.url, faults, width=width, routes={FONT_FILES: lambda r: r.abort()}) as page:
            assert page.evaluate("document.documentElement.classList.contains('fonts-late')")
            assert not page.evaluate("document.fonts.check('14px \"Atkinson Hyperlegible Next\"')")
            found += [f"{width} px, {line}" for line in walk(page, "en", TABS)]
    assert not found, "in the system's fonts:\n  " + "\n  ".join(found[:40])
    assert not faults.found, "\n  ".join(faults.found[:20])


@pytest.mark.parametrize("width", WIDTHS)
def test_every_text_and_control_is_in_the_pages_font(browser: Any, demo: Any, faults: Any, width: int) -> None:
    """Form controls too, which browsers give a font of their own; the (i) is a serif letter by design."""
    with drive.opened(browser, demo.url, faults, width=width, tab="settings") as page:
        others = page.evaluate(
            """() => [...document.querySelectorAll('button, input, select, textarea, label, span, td, th, legend')]
              .filter(e => e.checkVisibility() && !e.closest('.info-toggle, .attrib-toggle, .maplibregl-map'))
              .map(e => [e.tagName + (e.id ? '#' + e.id : ''), getComputedStyle(e).fontFamily])
              .filter(([, face]) => !face.startsWith('"Atkinson Hyperlegible'))"""
        )
    assert not others, "not in the page's fonts:\n  " + "\n  ".join(f"{w}: {f}" for w, f in others[:20])
