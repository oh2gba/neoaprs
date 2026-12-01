"""The Repeating tab and the card of its list on the map: a gateway added or removed moves nothing under the
pointer, the tab holds together with one radio and with six in every language at a phone's and a desktop's
width, the gateway's two scenes are readable on a phone, the list's card comes from the map's menu and is sized,
kept after a reload and closed, stands beside the Packets card where the map has room, and axe finds nothing
serious on the tab and the card."""

from collections.abc import Iterator
from typing import Any

import pytest

from tests.browser import drive
from tests.browser.drive import LANGUAGES, LONGEST, Demo
from tests.browser.test_axe import findings as axe_findings
from tests.browser.test_every_screen import digi_log, digi_tell, findings, open_everything, pair_on

PANE = "#pane-digipeater"
ROWS = f"{PANE} tr.digilog-row"


def started(folder: Any, **radios: Any) -> Iterator[Demo]:
    demo = Demo(folder, **radios)
    demo.prepare()
    try:
        demo.start()
        yield demo
    finally:
        demo.stop()


@pytest.fixture(scope="module")
def one_radio(tmp_path_factory: pytest.TempPathFactory, browser: Any) -> Iterator[Demo]:
    yield from started(tmp_path_factory.mktemp("browser") / "demo", kinds=("dummy",))


@pytest.fixture(scope="module")
def six_radios(tmp_path_factory: pytest.TempPathFactory, browser: Any) -> Iterator[Demo]:
    yield from started(tmp_path_factory.mktemp("browser") / "demo", more=("dummy", "dummy-hf", "dummy"))


def radio_ids(page: Any) -> list[int]:
    return sorted(int(key) for key in page.evaluate("Object.keys(window.__neoSocket.last.radios)"))


def filled(page: Any, ids: list[int]) -> None:
    """Two gateways on (when there are two radios or more) and 200 rows of all three kinds in the list."""
    if len(ids) > 2:
        pair_on(page, (ids[0], ids[1]), (ids[1], ids[2]))
    digi_tell(page, "digi_log", digi_log(ids[0], ids[1] if len(ids) > 1 else ids[0], 1, 200))
    page.locator(ROWS).nth(199).wait_for()
    drive.settle(page)


def holds_together(browser: Any, demo: Demo, faults: Any, language: str, width: int, gateways: int) -> None:
    with drive.opened(browser, demo.url, faults, language=language, width=width, tab="messages") as page:
        drive.show_tab(page, "digipeater")
        filled(page, radio_ids(page))
        may = page.evaluate(
            "Object.values(window.__neoSocket.last.radios).filter(r => r.enabled && r.allowed.digipeat).length"
        )
        wide = page.evaluate(
            "Object.values(window.__neoSocket.last.radios).filter(r => r.enabled && r.allowed.digipeat_wide).length"
        )
        choices = page.locator(f"{PANE} select[id^=set-radio-][id$=-digipeat]").count()
        ticks = page.locator(f"{PANE} input[type=checkbox][id^=set-radio-][id$=-digipeat]").count()
        assert (choices + ticks, choices) == (may, wide), (
            "a row a radio that may repeat: the choice where Wide is, else a tick"
        )
        assert page.locator(f"{PANE} fieldset.gateway").count() == gateways
        assert page.locator(f"{PANE} .gateway-add").count() == (1 if gateways else 0)
        found = [f"filled: {line}" for line in findings(page, language)]
        open_everything(page, "digipeater")
        found += [f"all open: {line}" for line in findings(page, language)]
    found = list(dict.fromkeys(found))
    assert not found, f"{language} at {width} px:\n  " + "\n  ".join(found[:40])


@pytest.mark.parametrize("width", (360, 1280))
@pytest.mark.parametrize("language", LANGUAGES)
def test_the_repeating_tab_holds_together_with_one_radio_and_its_list(
    browser: Any, one_radio: Demo, faults: Any, language: str, width: int
) -> None:
    holds_together(browser, one_radio, faults, language, width, gateways=0)


@pytest.mark.parametrize("width", (360, 1280))
@pytest.mark.parametrize("language", LANGUAGES)
def test_the_repeating_tab_holds_together_with_six_radios_two_gateways_and_its_list(
    browser: Any, six_radios: Demo, faults: Any, language: str, width: int
) -> None:
    holds_together(browser, six_radios, faults, language, width, gateways=2)


def box_of(page: Any, selector: str) -> dict[str, float]:
    box = page.locator(selector).bounding_box()
    assert box is not None, f"{selector} is not on the page"
    return box


@pytest.mark.parametrize("width", (360, 1280))
@pytest.mark.parametrize("language", ("en", *LONGEST))
def test_a_gateway_added_and_removed_moves_nothing_under_the_pointer(
    browser: Any, own_demo: Any, faults: Any, language: str, width: int
) -> None:
    with drive.opened(browser, own_demo.url, faults, language=language, width=width, tab="messages") as page:
        drive.show_tab(page, "digipeater")
        ids = radio_ids(page)
        page.locator("#gateway-add-first").select_option(str(ids[0]))
        page.locator("#gateway-add-second").select_option(str(ids[1]))
        drive.settle(page)
        add = page.locator("#gateway-add")
        add.scroll_into_view_if_needed()
        add.hover()
        drive.settle(page)
        was = {part: box_of(page, part) for part in ("#gateway-add", "#gateway-add-first", "#gateway-add-second")}
        moved, _ = drive.changes(page, PANE, "#gateway-add", add.click)
        page.locator(f"{PANE} fieldset.gateway").wait_for()
        drive.settle(page)
        assert {part: box_of(page, part) for part in was} == was, "the add row stands where it stood"
        above = [str(c) for c in moved if c.now is not None and not c.after and not c.holds]
        assert not above, "moved above the gateway that came:\n  " + "\n  ".join(above)
        assert page.locator("#gateway-add").is_disabled(), "the two choices are empty again"
        remove = page.locator(f"{PANE} fieldset.gateway .gateway-remove")
        remove.hover()
        moved, _ = drive.changes(page, PANE, f"{PANE} fieldset.gateway .gateway-remove", remove.click)
        page.mouse.move(0, 0)
        page.locator(f"{PANE} fieldset.gateway").wait_for(state="detached")
        drive.settle(page)
        above = [str(c) for c in moved if c.now is not None and not c.after and not c.holds]
        assert not above, "moved above the gateway that went:\n  " + "\n  ".join(above)
        assert box_of(page, "#gateway-add") == was["#gateway-add"]


# set_config is kept here, not sent: the shared daemon keeps its gateways
KEPT = """() => { const s = window.__neoSocket.current; window.__neoKept = []; const send = s.send.bind(s);
    s.send = (d) => JSON.parse(d).cmd === "set_config" ? window.__neoKept.push(JSON.parse(d)) : send(d); }"""


def test_a_double_click_on_the_first_gateways_delete_button_removes_that_one_alone(
    browser: Any, demo: Any, faults: Any
) -> None:
    with drive.opened(browser, demo.url, faults, tab="messages") as page:
        drive.show_tab(page, "digipeater")
        ids = radio_ids(page)
        pair_on(page, (ids[0], ids[1]), (ids[1], ids[2]))
        page.locator(f"{PANE} fieldset.gateway").nth(1).wait_for()
        drive.settle(page)
        page.evaluate(KEPT)
        first = page.locator(f"{PANE} fieldset.gateway").first
        key = first.get_attribute("data-gateway")
        first.locator(".gateway-remove").dblclick()
        drive.settle(page)
        kept = [{k: v for k, v in sent.items() if k != "id"} for sent in page.evaluate("window.__neoKept")]
        page.mouse.move(0, 0)
        drive.settle(page)
        left = page.locator(f"{PANE} fieldset.gateway").evaluate_all("bs => bs.map(b => b.dataset.gateway)")
    assert kept == [{"cmd": "set_config", "values": {key: "false"}}], kept
    assert len(left) == 1 and left[0] != key, left


SCENE_TEXT = """() => [...document.querySelectorAll('[role=dialog] svg.pairpic')].map(svg => {
  const r = svg.getBoundingClientRect(); const scale = r.width / svg.viewBox.baseVal.width;
  return { scene: svg.getAttribute('class'), width: r.width, texts: [...svg.querySelectorAll('text')].map(t => {
    const b = t.getBoundingClientRect();
    return { text: t.textContent, px: parseFloat(getComputedStyle(t).fontSize) * scale,
      inside: b.left >= r.left - 0.5 && b.right <= r.right + 0.5 && b.top >= r.top - 0.5 && b.bottom <= r.bottom + 0.5 };
  }) };
})"""


@pytest.mark.parametrize("language", ("en", *LONGEST))
def test_the_gateways_two_scenes_are_readable_on_a_phone(browser: Any, demo: Any, faults: Any, language: str) -> None:
    with drive.opened(browser, demo.url, faults, language=language, width=360, tab="messages") as page:
        drive.show_tab(page, "digipeater")
        ids = radio_ids(page)
        pair_on(page, (ids[0], ids[1]))
        page.locator(f"{PANE} fieldset.gateway legend .info-toggle").click()
        page.locator("[role=dialog] svg.pairpic-stays").wait_for()
        drive.settle(page)
        scenes = page.evaluate(SCENE_TEXT)
        found = findings(page, language)
    assert [scene["scene"] for scene in scenes] == ["hp pairpic pairpic-crosses", "hp pairpic pairpic-stays"]
    for scene in scenes:
        assert scene["width"] >= 280, f"{scene['scene']} is {scene['width']} px wide at 360 px"
        for text in scene["texts"]:
            assert text["px"] >= 11, f"{text['text']} is {text['px']:.1f} px in {scene['scene']}"
            assert text["inside"], f"{text['text']} runs out of {scene['scene']}"
    assert any("WIDE2-1" in text["text"] and "*" not in text["text"] for text in scenes[0]["texts"])
    assert any("*," in text["text"] for text in scenes[0]["texts"]), "the path as sent, the call used"
    assert not found, "\n  ".join(found[:20])


# Each text of the gateway's scenes and the box it stands in (the rect under its middle): whether it is inside
IN_BOXES = """() => [...document.querySelectorAll('[role=dialog] svg.pairpic')].flatMap(svg => {
  const rects = [...svg.querySelectorAll('rect')].map(r => r.getBoundingClientRect());
  return [...svg.querySelectorAll('text')].map(t => {
    const b = t.getBoundingClientRect(); const x = b.left + b.width / 2, y = b.top + b.height / 2;
    const box = rects.find(r => r.left <= x && x <= r.right && r.top <= y && y <= r.bottom);
    return { text: t.textContent, boxed: !!box,
      inside: !!box && b.left >= box.left + 1 && b.right <= box.right - 1 };
  });
})"""


@pytest.mark.parametrize("width", (360, 1280))
@pytest.mark.parametrize("language", ("en", "de", "fi"))
def test_every_text_of_the_gateways_scenes_stays_in_its_box(
    browser: Any, demo: Any, faults: Any, language: str, width: int
) -> None:
    with drive.opened(browser, demo.url, faults, language=language, width=width, tab="messages") as page:
        drive.show_tab(page, "digipeater")
        ids = radio_ids(page)
        pair_on(page, (ids[0], ids[1]))
        page.locator(f"{PANE} fieldset.gateway legend .info-toggle").click()
        page.locator("[role=dialog] svg.pairpic-stays").wait_for()
        drive.settle(page)
        texts = page.evaluate(IN_BOXES)
    assert any(t["text"].endswith("*,WIDE2-1") for t in texts), texts
    out = [t["text"] for t in texts if not (t["boxed"] and t["inside"])]
    assert not out, f"{language} at {width} px, out of their boxes: {out}"


def right_click_the_map(page: Any) -> None:
    canvas = box_of(page, ".mapwrap canvas.maplibregl-canvas")
    page.mouse.click(canvas["x"] + canvas["width"] / 3, canvas["y"] + canvas["height"] / 3, button="right")
    page.locator(".mapmenu").wait_for()


def open_card(page: Any, item: str) -> None:
    right_click_the_map(page)
    page.locator(f".mapmenu [data-item={item}]").click()
    page.locator(".mapmenu").wait_for(state="detached")
    drive.settle(page)


SIZE = "() => { const r = document.querySelector('.digilogcard').getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]; }"


def test_the_lists_card_comes_from_the_maps_menu_is_sized_kept_after_a_reload_and_closed(
    browser: Any, demo: Any, faults: Any
) -> None:
    with drive.opened(browser, demo.url, faults, width=1280, tab="digipeater") as page:
        filled(page, radio_ids(page))
        right_click_the_map(page)
        item = page.locator(".mapmenu [data-item=repeating]")
        assert item.inner_text().strip() == "Repeated and passed"
        item.click()
        card = page.locator(".digilogcard")
        card.wait_for()
        drive.settle(page)
        assert card.locator(".card-head strong").inner_text() == "Repeated and passed"
        assert card.locator("tr.digilog-row").count() == 200, "the tab's whole list"
        found = [f"the card: {line}" for line in findings(page, "en") + axe_findings(page)]
        before = page.evaluate(SIZE)
        card.locator(".card-close").focus()
        for key in ("Control+Alt+ArrowLeft", "Control+Alt+ArrowUp"):
            for _ in range(4):
                page.keyboard.press(key)
        drive.settle(page)
        sized = page.evaluate(SIZE)
        assert sized[0] < before[0] and sized[1] < before[1], f"{before} sized to {sized}"
        assert page.evaluate("localStorage.getItem('NeoAPRS.repeatingsize')") == f"{sized[0]},{sized[1]}"
        page.reload()
        drive.ready(page)
        card.wait_for()
        drive.settle(page)
        assert page.evaluate(SIZE) == sized, "the card comes back open, at its size"
        card.locator(".card-close").click()
        card.wait_for(state="detached")
        assert page.evaluate("localStorage.getItem('NeoAPRS.repeating')") == "closed"
        page.reload()
        drive.ready(page)
        assert page.locator(".digilogcard").count() == 0, "a card closed stays closed"
    assert not found, "\n  ".join(found[:30])


def test_the_lists_card_stands_beside_the_packets_card_where_the_map_has_room(
    browser: Any, demo: Any, faults: Any
) -> None:
    with drive.opened(browser, demo.url, faults, width=1920, height=1000, tab="digipeater") as page:
        filled(page, radio_ids(page))
        open_card(page, "packets")
        open_card(page, "repeating")
        boxes = {name: box_of(page, f".{name}card") for name in ("packets", "digilog")}
        found = findings(page, "en")
    a, b = boxes["digilog"], boxes["packets"]
    assert a["x"] + a["width"] <= b["x"] + 0.5, f"the list's card {a} stands left of the Packets card {b}"
    assert not found, "\n  ".join(found[:20])


@pytest.mark.parametrize("width", (360, 1280))
@pytest.mark.parametrize("theme", ("light", "dark"))
def test_no_serious_finding_of_axe_on_the_tab_with_its_gateways_and_its_list(
    browser: Any, demo: Any, faults: Any, theme: str, width: int
) -> None:
    with drive.opened(browser, demo.url, faults, width=width, theme=theme, tab="messages") as page:
        drive.show_tab(page, "digipeater")
        filled(page, radio_ids(page))
        found = axe_findings(page)
        page.locator(f"{PANE} fieldset.gateway legend .info-toggle").first.click()
        page.locator("[role=dialog] svg.pairpic-stays").wait_for()
        drive.settle(page)
        found += [f"the gateway's (i): {line}" for line in axe_findings(page)]
    assert not found, f"{theme} at {width} px:\n  " + "\n  ".join(found[:30])


def test_the_digipeater_choice_and_the_list_fold_move_nothing_above_them(browser: Any, demo: Any, faults: Any) -> None:
    with drive.opened(browser, demo.url, faults, width=1280, tab="digipeater") as page:
        filled(page, radio_ids(page))
        fold = page.locator(f"{PANE} #settings-group-digilog").locator("xpath=..").locator("legend button.groupfold")
        fold.hover()
        moved, _ = drive.changes(page, PANE, f"{PANE} legend button.groupfold", fold.click)
        above = [str(c) for c in moved if c.now is not None and not c.after and not c.holds]
        assert not above, "\n  ".join(above)
        assert page.locator(ROWS).first.is_hidden(), "the list folded"
        assert page.evaluate("localStorage.getItem('NeoAPRS.settings.fold.digilog')") == "folded"
        fold.click()
        page.locator(ROWS).first.wait_for()
        assert page.evaluate("localStorage.getItem('NeoAPRS.settings.fold.digilog')") == "open"


CAUTION = ".widecaution"
IN_CAUTION = "() => document.querySelector('.widecaution')?.contains(document.activeElement) ?? false"


@pytest.mark.parametrize("width", (360, 1280))
@pytest.mark.parametrize("language", LANGUAGES)
def test_choosing_wide_asks_first_and_the_answer_is_saved_never_asked_again_when_the_tab_opens(
    browser: Any, own_demo: Any, faults: Any, language: str, width: int
) -> None:
    with drive.opened(browser, own_demo.url, faults, language=language, width=width, tab="messages") as page:
        drive.show_tab(page, "digipeater")
        select = page.locator(f"{PANE} select[id$=-digipeat]").first
        control = select.get_attribute("id")
        select.select_option("off")
        drive.settle(page)
        place = select.bounding_box()
        select.select_option("wide")
        page.wait_for_selector(CAUTION)
        drive.settle(page)
        found = [f"caution: {line}" for line in findings(page, language)]
        if language == "en":
            found += [f"caution, axe: {line}" for line in axe_findings(page)]
        assert page.evaluate(IN_CAUTION), "the focus is in the caution"
        assert select.bounding_box() == place, "nothing moves under the pointer"
        page.locator(".widecaution-keep").click()
        drive.settle(page)
        assert page.locator(CAUTION).count() == 0 and select.input_value() == "wide"
        assert page.evaluate("() => document.activeElement?.id") == control, "the focus is back on the choice"
        for answer in (lambda: page.locator(".widecaution-back").click(), lambda: page.keyboard.press("Escape")):
            select.select_option("off")
            drive.settle(page)
            select.select_option("wide")
            page.wait_for_selector(CAUTION)
            answer()
            drive.settle(page)
            assert page.locator(CAUTION).count() == 0 and select.input_value() == "fillin"
        select.select_option("wide")
        page.locator(".widecaution-keep").click()
        drive.settle(page)
        page.reload()
        drive.ready(page)
        drive.show_tab(page, "digipeater")
        assert page.locator(f"#{control}").input_value() == "wide", "Keep Wide saved it"
        assert page.locator(CAUTION).count() == 0, "the tab opened with Wide set asks nothing"
        page.locator(f"#{control}").select_option("off")
        drive.settle(page)
    assert not found, f"{language} at {width} px:\n  " + "\n  ".join(found[:40])
