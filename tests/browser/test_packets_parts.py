"""The Packets tab shows a packet in its parts: the path as blocks of hops, the type in one word, the
data cut at the end of the line; on a phone a packet flows over a line or two and nothing scrolls
sideways. Show raw gives each line as the packet's text, and is remembered on this device."""

from typing import Any

import pytest

from tests.browser import drive

PARTS = ["Time", "Dir", "Via", "Source", "Destination", "Path", "Type", "Data"]
RAW = ["Time", "Dir", "Via", "Packet"]
HEADS = "#pane-packets table.packets thead th"
TICK = "#pane-packets fieldset.filters label.check input"


def no_sideways_scroll(page: Any) -> bool:
    return bool(
        page.evaluate(
            "() => document.documentElement.scrollWidth <= window.innerWidth"
            " && [...document.querySelectorAll('#pane-packets .scroll')].every((s) => s.scrollWidth <= s.clientWidth)"
        )
    )


@pytest.mark.parametrize("width", (360, 1280))
def test_a_packet_is_shown_in_its_parts_and_nothing_scrolls_sideways(
    browser: Any, demo: Any, faults: Any, width: int
) -> None:
    with drive.opened(browser, demo.url, faults, width=width, tab="packets") as page:
        drive.show_tab(page, "packets")
        # (a packet the Dummy radio's digipeaters repeated: its hop with the * has the waves)
        page.wait_for_selector("#pane-packets td.path .hop.now svg.waves", timeout=60_000)
        drive.settle(page)
        assert page.locator(HEADS).all_text_contents() == PARTS
        stacked = "stacked" in (page.locator("#pane-packets table.packets").get_attribute("class") or "")
        assert stacked == (width == 360)
        assert page.locator("#pane-packets td.route-cell, #pane-packets td.summary").count() == 0
        hops = page.locator("#pane-packets td.path .hop")
        assert hops.count() >= page.locator("#pane-packets tr.packet-row").count()
        assert no_sideways_scroll(page)
        heights = page.locator("#pane-packets tr.packet-row").evaluate_all(
            "rows => rows.map((r) => r.getBoundingClientRect().height)"
        )
        assert width == 360 or max(heights) < 40, "a row of the table is one line"


@pytest.mark.parametrize("width", (360, 1280))
def test_show_raw_gives_the_packets_text_and_is_remembered(browser: Any, demo: Any, faults: Any, width: int) -> None:
    with drive.opened(browser, demo.url, faults, width=width, tab="packets") as page:
        drive.show_tab(page, "packets")
        page.wait_for_selector("#pane-packets tr.packet-row td.path")
        page.locator(TICK).check()
        page.wait_for_selector("#pane-packets tr.packet-row td.line")
        drive.settle(page)
        assert page.locator(HEADS).all_text_contents() == RAW
        assert page.locator("#pane-packets .hop").count() == 0
        lines = page.locator("#pane-packets tr.packet-row td.line").all_inner_texts()
        assert lines and all(">" in line and ":" in line for line in lines)
        assert no_sideways_scroll(page)
        page.reload()
        drive.ready(page)
        drive.show_tab(page, "packets")
        page.wait_for_selector("#pane-packets tr.packet-row td.line")
        assert page.locator(TICK).is_checked()
