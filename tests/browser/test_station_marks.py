"""The station fields as the daemon sends them, on the built page: the Dummy's Q1ABC sends with NeoAPRS's
destination call and our own station runs NeoAPRS, so both have the NeoAPRS mark in the Stations list and
on their card; the club, which sends with another, has none. A Dummy digipeater says its kind."""

from typing import Any

from tests.browser import drive
from tests.browser.drive import CALL

NEO = "Q1ABC"
OTHER = "Q1CLB"
DIGIPEATER = "Q2DIG-2"
MARK = ".neomark[role=img][aria-label=NeoAPRS]"


def row(call: str) -> str:
    return f'#pane-stations tr[data-call="{call}"]'


def test_the_neoaprs_mark_and_the_digipeaters_kind_come_from_the_daemon(browser: Any, demo: Any, faults: Any) -> None:
    with drive.opened(browser, demo.url, faults, tab="stations") as page:
        drive.show_tab(page, "stations")
        for call in (NEO, OTHER, CALL, DIGIPEATER):
            page.wait_for_selector(row(call))
        assert page.locator(f"{row(NEO)} {MARK}").count() == 1
        assert page.locator(f"{row(CALL)} {MARK}").count() == 1
        assert page.locator(f"{row(OTHER)} .neomark").count() == 0
        kind = page.locator(f"{row(DIGIPEATER)} td.symbol").get_attribute("title")
        assert kind in ("Fill-in digipeater", "Wide digipeater"), kind
        assert "digipeater" not in (page.locator(f"{row(OTHER)} td.symbol").get_attribute("title") or "")
        page.locator(row(NEO)).click()
        card = page.locator("section.card", has=page.locator(".card-call", has_text=NEO))
        card.wait_for()
        assert card.locator(f".card-call {MARK}").count() == 1
