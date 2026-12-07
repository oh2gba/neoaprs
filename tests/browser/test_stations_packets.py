"""A station heard without a position. The Dummy radio's Q9TRX sends a status and never a position: its row
says "no position" in the distance column, which has the room for those words whether the row is there or not
(the row taken out of the layout for a moment: the other rows' distances stay as they are)."""

from typing import Any

import pytest

from tests.browser import drive
from tests.browser.drive import LANGUAGES
from tests.browser.test_every_screen import findings

NARROW = 360
WIDTHS = (NARROW, 1280)
NO_POSITION = "Q9TRX"
ROW = f'#pane-stations tr[data-call="{NO_POSITION}"]'


def distance_heads(page: Any) -> list[float]:
    """The widths of the distance and the bearing columns, which "no position" spans."""
    return list(
        page.evaluate(
            "() => [...document.querySelectorAll('#pane-stations table.stations thead th')].slice(3, 5).map(th => th.offsetWidth)"
        )
    )


@pytest.mark.parametrize("width", WIDTHS)
def test_a_station_without_a_position_says_so_and_widens_nothing(
    browser: Any, demo: Any, faults: Any, width: int
) -> None:
    with drive.opened(browser, demo.url, faults, width=width, tab="stations") as page:
        drive.show_tab(page, "stations")
        page.wait_for_selector(ROW)
        cell = page.locator(f"{ROW} td.distance")
        assert cell.inner_text() == "no position"
        assert "muted" in (cell.get_attribute("class") or "")
        assert cell.evaluate("c => c.scrollWidth <= c.clientWidth && c.getClientRects().length === 1")
        with_it = distance_heads(page)
        page.locator(ROW).evaluate("r => { r.style.display = 'none'; }")
        without = distance_heads(page)
        page.locator(ROW).evaluate("r => { r.style.display = ''; }")
        assert without == with_it, "the columns have the same width without the row"


@pytest.mark.parametrize("width", WIDTHS)
def test_the_room_of_no_position_is_a_row_of_no_height_laid_out_the_same_by_every_engine(
    browser: Any, demo: Any, faults: Any, width: int
) -> None:
    with drive.opened(browser, demo.url, faults, width=width, tab="stations") as page:
        drive.show_tab(page, "stations")
        page.wait_for_selector(ROW)
        room = page.evaluate(
            """() => { const foot = document.querySelector('#pane-stations tfoot.room');
            const all = [foot, ...foot.querySelectorAll('*')];
            return { height: foot.getBoundingClientRect().height,
              collapsed: all.filter((e) => getComputedStyle(e).visibility === 'collapse').length,
              hidden: all.every((e) => getComputedStyle(e).visibility === 'hidden') }; }"""
        )
    # (half of the last row's line is the foot's, the borders being collapsed)
    assert room["height"] <= 0.5 and room["collapsed"] == 0 and room["hidden"], room


@pytest.mark.parametrize("language", LANGUAGES)
def test_no_position_fits_a_phone_in_every_language(browser: Any, demo: Any, faults: Any, language: str) -> None:
    with drive.opened(browser, demo.url, faults, language=language, width=NARROW, tab="stations") as page:
        drive.show_tab(page, "stations")
        page.wait_for_selector(ROW)
        found = findings(page, language)
        assert page.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth")
    assert not found, f"{language} at {NARROW} px:\n  " + "\n  ".join(found[:40])
