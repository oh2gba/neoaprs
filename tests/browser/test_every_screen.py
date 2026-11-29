"""Every tab at a phone's and a desktop's width in every language, element by element: nothing past its
box or the screen, no text cut or drawn outside its box, no select narrower than an entry, no siblings over
each other, no text at the very side of its box, and the house rules the tree shows."""

from typing import Any

import pytest

from neoaprs.clock import iso, utcnow

from tests.browser import drive, rules
from tests.browser.drive import LANGUAGES, TABS, WIDTHS

EDGE_GAP = 3  # px of room text keeps from the side of its box


def findings(page: Any, language: str) -> list[str]:
    """Everything the checks find on the page as it is now."""
    arrow = page.evaluate("NeoChecks.arrow()")
    calls = (
        ("outside", [None, rules.selector({**rules.OUTSIDE, **rules.CUT})]),
        ("clipped", [None, rules.selector({**rules.ELLIPSIS, **rules.CUT})]),
        ("selects", [None, arrow, rules.selector(rules.SELECTS), rules.selector(rules.SELECTS_CUT)]),
        ("overlaps", [None, rules.selector(rules.OVERLAPS)]),
        ("edges", [None, EDGE_GAP, rules.selector({**rules.EDGES, **rules.ELLIPSIS, **rules.CUT})]),
    )
    found = [line for check, args in calls for line in page.evaluate(f"a => NeoChecks.{check}(...a)", args)]
    found += (
        page.evaluate("NeoChecks.infos()") + page.evaluate("NeoChecks.sameIds()") + page.evaluate("NeoChecks.columns()")
    )
    texts = [(where, text) for where, text in page.evaluate("NeoChecks.texts(null)")]
    shown = [
        (where, text) for where, text in page.evaluate("s => NeoChecks.texts(null, s)", rules.selector(rules.MAY_SHOW))
    ]
    found += rules.internals(shown)
    if language != "en":
        found += rules.untranslated(language, texts)
    return found


def open_everything(page: Any, tab: str) -> None:
    """Open every (i) of the tab that opens in place and every disclosure, as a curious person would."""
    page.evaluate(
        """tab => {
          const pane = document.getElementById('pane-' + tab);
          for (const b of pane.querySelectorAll('.info-toggle[aria-controls][aria-expanded=false]')) if (b.checkVisibility()) b.click();
          for (const d of pane.querySelectorAll('details:not([open])')) if (d.checkVisibility()) d.open = true;
        }""",
        tab,
    )
    drive.settle(page)


def walk(page: Any, language: str, tabs: tuple[str, ...]) -> list[str]:
    found = []
    for tab in tabs:
        drive.show_tab(page, tab)
        found += [f"{tab}: {line}" for line in findings(page, language)]
        open_everything(page, tab)
        found += [f"{tab}, all open: {line}" for line in findings(page, language)]
    return list(dict.fromkeys(found))


@pytest.mark.parametrize("width", WIDTHS)
@pytest.mark.parametrize("language", LANGUAGES)
def test_every_tab_holds_together_element_by_element(
    browser: Any, demo: Any, faults: Any, language: str, width: int
) -> None:
    with drive.opened(browser, demo.url, faults, language=language, width=width, tab="messages") as page:
        found = walk(page, language, TABS)
    assert not found, f"{language} at {width} px:\n  " + "\n  ".join(found[:40])


@pytest.mark.parametrize("width", WIDTHS)
@pytest.mark.parametrize("language", LANGUAGES)
def test_the_map_in_both_themes_and_the_settings_in_the_dark_hold_together(
    browser: Any, demo: Any, faults: Any, language: str, width: int
) -> None:
    with drive.opened(browser, demo.url, faults, language=language, width=width, tab="settings", theme="dark") as page:
        found = walk(page, language, ("settings",))
    for theme in ("light", "dark"):
        with drive.opened(browser, demo.url, faults, language=language, width=width, theme=theme, view="map") as page:
            found += [f"map, {theme}: {line}" for line in findings(page, language)]
    assert not found, f"{language} at {width} px:\n  " + "\n  ".join(found[:40])


DIGI_REV = [2 * 10**6]


def digi_tell(page: Any, topic: str, value: Any) -> None:
    DIGI_REV[0] += 1
    page.evaluate("m => window.__neoTell(m)", {"type": "state", "topic": topic, "rev": DIGI_REV[0], "value": value})


def digi_log(packet: int, mercury: int, first: int, last: int) -> dict[str, Any]:
    """Entries of the topic `digi_log`: repeats on the Packet radio and on the Mercury radio, and passes
    from one to the other, the long paths of a WIDE7-7 among them; the newest last."""
    long_in = "OH2RCH-2*,OH2RDK-7*,OH3RCJ-11*,WIDE3-1,OH2GBA-12"
    return {
        str(n): {
            "at": iso(utcnow()),
            "kind": "passed" if n % 3 == 0 else "repeated",
            "heard_on": packet if n % 2 else mercury,
            "sent_on": (mercury if n % 2 else packet) if n % 3 == 0 else (packet if n % 2 else mercury),
            "source": f"OH{n % 9}XYZ-{n % 16}",
            "path_in": "" if n % 7 == 0 else long_in if n % 5 == 0 else "WIDE1-1,WIDE2-1",
            "path_out": "OH2GBA-12*,WIDE2-1" if n % 3 == 0 else "OH2GBA*,WIDE2-1",
        }
        for n in range(first, last + 1)
    }


def pair_on(page: Any, low: int, high: int) -> None:
    """The page told a pair of radios is on, with its call: the shared daemon keeps its settings."""
    config = page.evaluate("window.__neoSocket.last.config")
    config["radio_values"].update({f"pair/{low}/{high}/enabled": "true", f"pair/{low}/{high}/ssid": "12"})
    digi_tell(page, "config", config)


@pytest.mark.parametrize("width", (360, *WIDTHS))
@pytest.mark.parametrize("language", LANGUAGES)
def test_the_digipeater_tab_holds_together_empty_and_with_its_list_and_its_name_fits_the_bar_and_more(
    browser: Any, demo: Any, faults: Any, language: str, width: int
) -> None:
    packet, mercury = demo.radios["dummy"], demo.radios["dummy-hf"]
    with drive.opened(browser, demo.url, faults, language=language, width=width, tab="messages") as page:
        if page.locator("#tabmenu-button").count() == 1:
            page.locator("#tabmenu-button").click()
            page.locator(".tabmenu").wait_for()
            drive.settle(page)
            found = [f"the More menu: {line}" for line in findings(page, language)]
            page.keyboard.press("Escape")
        else:
            found = []
        drive.show_tab(page, "digipeater")
        found += [f"the bar: {line}" for line in findings(page, language)]
        assert page.locator("#pane-digipeater td.empty").count() == 1, "the empty list says so"
        found += [f"empty: {line}" for line in findings(page, language)]
        pair_on(page, min(packet, mercury), max(packet, mercury))
        digi_tell(page, "digi_log", digi_log(packet, mercury, 1, 50))
        page.locator("#pane-digipeater tr.digilog-row").nth(49).wait_for()
        drive.settle(page)
        assert page.locator("#pane-digipeater .sender-path").count() == 1, "the pair that is on has its path"
        found += [f"with the list: {line}" for line in findings(page, language)]
        open_everything(page, "digipeater")
        found += [f"all open: {line}" for line in findings(page, language)]
    found = list(dict.fromkeys(found))
    assert not found, f"{language} at {width} px:\n  " + "\n  ".join(found[:40])
