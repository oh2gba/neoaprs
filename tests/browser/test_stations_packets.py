"""A station heard without a position, and the Packets list saved to a text file. The Dummy radio's
Q9TRX sends a status and never a position: its row says "no position" in the distance column, which
has the room for those words whether the row is there or not (the row taken out of the layout for
a moment: the other rows' distances stay as they are). Save writes the list as shown, with its
filter, oldest first; it is off while the list is empty, and nothing moves when it goes off."""

import re
from pathlib import Path
from typing import Any

import pytest

from tests.browser import drive
from tests.browser.drive import LANGUAGES
from tests.browser.test_every_screen import findings

NARROW = 360
WIDTHS = (NARROW, 1280)
NO_POSITION = "Q9TRX"
ROW = f'#pane-stations tr[data-call="{NO_POSITION}"]'
SAVE = "#pane-packets fieldset.filters .toolbar button.btn"
FILTER = "#pane-packets fieldset.filters input[type=search]"
HEAD = re.compile(r"^NeoAPRS \d+\.\d+\.\d+\S* packets, \d{4}-\d\d-\d\d \d\d:\d\d:\d\d UTC(?:[+-]\d{1,2}(?::\d\d)?)?$")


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


@pytest.mark.parametrize("width", WIDTHS)
def test_save_writes_the_packets_as_shown_with_the_filter_oldest_first(
    browser: Any, demo: Any, faults: Any, width: int
) -> None:
    # (with Show raw ticked, each line is the packet's text)
    with drive.opened(browser, demo.url, faults, width=width, tab="packets", stored={"packetsraw": "raw"}) as page:
        drive.show_tab(page, "packets")
        page.locator(FILTER).fill(NO_POSITION)
        page.wait_for_selector("#pane-packets tr.packet-row")
        drive.settle(page)
        shown = page.locator("#pane-packets tr.packet-row td.line").all_inner_texts()
        with page.expect_download() as saving:
            page.locator(SAVE).click()
        download = saving.value
        assert re.fullmatch(r"neoaprs-packets-\d{8}-\d{4}\.txt", download.suggested_filename)
        text = Path(download.path()).read_bytes().decode("utf-8")
    assert text.endswith("\n") and "\r" not in text
    head, filter_line, *lines = text.removesuffix("\n").split("\n")
    assert HEAD.match(head), head
    assert filter_line == f"Filter: {NO_POSITION}"
    assert len(lines) == len(shown) and all(f"  {tnc2}  " in line for tnc2, line in zip(reversed(shown), lines))
    assert all(re.match(r"\d\d:\d\d:\d\d  in  ", line) for line in lines), lines


@pytest.mark.parametrize("width", WIDTHS)
def test_save_is_off_for_an_empty_list_and_nothing_moves_when_it_goes_off(
    browser: Any, demo: Any, faults: Any, width: int
) -> None:
    with drive.opened(browser, demo.url, faults, width=width, tab="packets") as page:
        drive.show_tab(page, "packets")
        page.wait_for_selector("#pane-packets tr.packet-row")
        assert page.locator(SAVE).is_enabled()
        moved, _ = drive.changes(
            page, "#pane-packets fieldset.filters", SAVE, lambda: page.locator(FILTER).fill("no such packet")
        )
        assert not page.locator(SAVE).is_enabled()
        assert not [str(c) for c in moved if "input" not in c.name], moved
