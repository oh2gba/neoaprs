"""The tab bar where it cannot hold every tab: Settings stays in it at a desktop's width and wherever the bar
holds four tabs, the Repeating tab (set once, looked at seldom) is the first to go under More, and the tab on show is always in it,
in English and in the two languages with the longest words."""

from typing import Any

import pytest

from tests.browser import drive
from tests.browser.drive import LONGEST

SPLIT = """() => ({
  shown: [...document.querySelectorAll('.tabs [role=tab]')].map((t) => t.id.replace('tab-', '')),
  more: document.querySelector('#tabmenu-button') !== null,
})"""


def split_of(page: Any) -> dict[str, Any]:
    return dict(page.evaluate(SPLIT))


@pytest.mark.parametrize("width", (1280, 1024, 768))
@pytest.mark.parametrize("language", ("en", *LONGEST))
def test_settings_stays_in_the_bar_and_the_repeating_tab_goes_under_more_first(
    browser: Any, demo: Any, faults: Any, language: str, width: int
) -> None:
    with drive.opened(browser, demo.url, faults, language=language, width=width, height=900, tab="messages") as page:
        split = split_of(page)
        if width == 1280 or len(split["shown"]) >= 4:
            assert "settings" in split["shown"], f"{language} at {width} px: {split['shown']}"
        if split["more"]:
            assert "digipeater" not in split["shown"], f"{language} at {width} px: {split['shown']}"
        drive.show_tab(page, "digipeater")
        shown = split_of(page)["shown"]
    assert "digipeater" in shown and shown[-1] in ("digipeater", "settings"), f"{language} at {width} px: {shown}"


@pytest.mark.parametrize("language", ("en", *LONGEST))
def test_on_a_phone_the_tab_on_show_is_in_the_bar_and_the_repeating_tab_goes_first(
    browser: Any, demo: Any, faults: Any, language: str
) -> None:
    with drive.opened(browser, demo.url, faults, language=language, width=360, height=780, tab="messages") as page:
        split = split_of(page)
        assert split["more"] and "digipeater" not in split["shown"], split
        drive.show_tab(page, "digipeater")
        shown = split_of(page)["shown"]
    assert "digipeater" in shown, shown
