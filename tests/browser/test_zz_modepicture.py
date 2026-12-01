from collections.abc import Iterator
from typing import Any

import pytest

from tests.browser import drive
from tests.browser.drive import Demo

OUT = "/home/john/Projects/NeoAPRS/work/par/r34/mode"


@pytest.fixture(scope="module")
def demo(tmp_path_factory: pytest.TempPathFactory, browser: Any) -> Iterator[Demo]:
    demo = Demo(tmp_path_factory.mktemp("browser") / "demo", kinds=("direwolf-300",))
    demo.prepare()
    drive.neoaprs_db(demo.folder, "set", f"radio/{demo.radios['direwolf-300']}/rig", "flrig")
    drive.neoaprs_db(demo.folder, "set", f"radio/{demo.radios['direwolf-300']}/rig_mode", "PKTUSB")
    try:
        demo.start()
        yield demo
    finally:
        demo.stop()


@pytest.mark.parametrize("width", (360, 1280))
def test_picture(browser: Any, demo: Demo, faults: Any, width: int) -> None:
    with drive.opened(browser, demo.url, faults, width=width, tab="settings") as page:
        select = page.locator(f"#set-radio-{demo.radios['direwolf-300']}-rig_mode")
        select.scroll_into_view_if_needed()
        drive.settle(page)
        box = select.locator("xpath=ancestor::fieldset[1]")
        box.screenshot(path=f"{OUT}/mode-row-{width}.png")
