"""The RX only switch while on: the orange plate and a double blink every ten seconds that changes only its
colour, none under reduced motion, where only the ring of a link to it flashes, and none while it is off."""

from collections.abc import Iterator
from typing import Any

import pytest

from tests.browser import drive
from tests.browser.drive import Demo

SWITCH = "#rx-switch"
LOOK = """(at) => {
  const e = document.querySelector('#rx-switch');
  for (const a of e.getAnimations()) if (a.animationName === 'rx-blink') { a.pause(); a.currentTime = at; }
  const s = getComputedStyle(e);
  return { box: e.getBoundingClientRect().toJSON(), fill: s.backgroundColor, name: s.animationName,
           duration: s.animationDuration };
}"""


@pytest.fixture(scope="module")
def rx_demo(tmp_path_factory: pytest.TempPathFactory, browser: Any) -> Iterator[Demo]:
    demo = Demo(tmp_path_factory.mktemp("browser") / "demo", settings={"station/transmit": "false"})
    demo.prepare()
    try:
        demo.start()
        yield demo
    finally:
        demo.stop()


@pytest.mark.parametrize("width", (390, 1280))
@pytest.mark.parametrize("theme", ("light", "dark"))
def test_rx_only_on_blinks_twice_every_ten_seconds_by_its_colour_alone(
    browser: Any, rx_demo: Demo, faults: Any, theme: str, width: int
) -> None:
    with drive.opened(browser, rx_demo.url, faults, width=width, theme=theme) as page:
        page.locator(f"{SWITCH}.rxon").wait_for()
        looks = [page.evaluate(LOOK, at) for at in (0, 150, 300, 600, 900, 5000)]
    assert looks[0]["name"] == "rx-blink" and 8 <= float(looks[0]["duration"].rstrip("s")) <= 12, looks[0]
    assert all(look["box"] == looks[0]["box"] for look in looks), "nothing moves or changes size"
    fills = [look["fill"] for look in looks]
    assert fills[0] == fills[-1] and fills[1] != fills[0] and fills[4] != fills[0], fills


def test_rx_only_holds_still_under_reduced_motion_and_does_not_blink_while_off(
    browser: Any, rx_demo: Demo, demo: Demo, faults: Any
) -> None:
    with drive.opened(browser, rx_demo.url, faults) as page:
        page.emulate_media(reduced_motion="reduce")
        page.locator(f"{SWITCH}.rxon").wait_for()
        looks = [page.evaluate(LOOK, at) for at in (0, 300, 900)]
        assert looks[0]["name"] == "none", looks[0]
        assert all(look["fill"] == looks[0]["fill"] for look in looks), looks
        page.evaluate("() => document.querySelector('#rx-switch').classList.add('attend')")
        names = page.evaluate("() => getComputedStyle(document.querySelector('#rx-switch')).animationName")
        assert names == "attend-ring", names
    with drive.opened(browser, demo.url, faults) as page:
        page.locator(f"{SWITCH}:not(.rxon)").wait_for()
        assert page.evaluate(LOOK, 0)["name"] == "none"


@pytest.mark.parametrize("attending", (False, True))
def test_the_blink_stops_under_the_pointer_and_on_the_keys_focus_while_its_ring_flashes_too(
    browser: Any, rx_demo: Demo, faults: Any, attending: bool
) -> None:
    states = "() => getComputedStyle(document.querySelector('#rx-switch')).animationPlayState"
    with drive.opened(browser, rx_demo.url, faults) as page:
        page.locator(f"{SWITCH}.rxon").wait_for()
        if attending:  # (as the page marks it when it calls attention to it)
            page.evaluate("() => document.querySelector('#rx-switch').classList.add('attend')")
        page.mouse.move(0, 0)
        assert "paused" not in page.evaluate(states)
        page.locator(SWITCH).hover()
        assert set(page.evaluate(states).split(", ")) == {"paused"}, "under the pointer"
        page.mouse.move(0, 0)
        page.keyboard.press("Shift")  # the keys were used last: a focus is :focus-visible
        page.locator(SWITCH).evaluate("e => e.focus({ focusVisible: true })")
        assert set(page.evaluate(states).split(", ")) == {"paused"}, "on the keys' focus"
