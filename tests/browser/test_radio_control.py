"""A radio's control on the page: the Radio control rows of a Sound card radio's box, which keep their room
whatever the choice, its Test, and the keyings the control adds; the mark of a Dummy Mercury in the top bar,
whose menu chooses its frequency at a desktop's width and on a phone, the frequency part keeping its room.
Only the Dummy radios' controls answer: a model's rigctld is never started (scripts/demo-daemon has no
devices), and the operator's rigctld and flrig are chosen only while nothing listens on their usual ports."""

from collections.abc import Iterator
from functools import partial
from pathlib import Path
from typing import Any

import pytest

from neoaprs.web.righandlers import rig_models
from tests.browser import drive
from tests.browser.drive import LONGEST, WIDTHS, Demo
from tests.browser.test_every_screen import findings
from tests.browser.test_nothing_moves import CHOOSE, faults_of

MODEL = "hamlib:1051"  # the FTX-1: keyed by its commands, RTS of its CAT port free
CAT_PORT = "/dev/ttyNEO9"  # no such device: nothing is opened under the demo's switch anyway
PORT_OTHER = "\u0000other"  # (ui/src/lib/portchoice.ts)
PROGRAMS = {"rigctld": 4532, "flrig": 12345}


def listened(port: int) -> bool:
    """Whether a program of this computer listens on the TCP port (the kernel's table, nothing connected)."""
    for table in (Path("/proc/net/tcp"), Path("/proc/net/tcp6")):
        if not table.exists():
            continue
        for line in table.read_text().splitlines()[1:]:
            parts = line.split()
            if len(parts) > 3 and parts[3] == "0A" and int(parts[1].rsplit(":", 1)[1], 16) == port:
                return True
    return False


def free_programs() -> list[str]:
    """The operator's programs that may be chosen: none of theirs may be reached from a test."""
    return [name for name, port in PROGRAMS.items() if not listened(port)]


@pytest.fixture(scope="module")
def sound_demo(tmp_path_factory: pytest.TempPathFactory, browser: Any) -> Iterator[Demo]:
    demo = Demo(tmp_path_factory.mktemp("browser") / "demo", more=("direwolf",))
    demo.prepare()
    try:
        demo.start()
        yield demo
    finally:
        demo.stop()


@pytest.fixture(scope="module")
def mercury_demo(tmp_path_factory: pytest.TempPathFactory, browser: Any) -> Iterator[Demo]:
    """A station of one Dummy Mercury, whose own mark carries its frequency."""
    demo = Demo(tmp_path_factory.mktemp("browser") / "demo", kinds=("dummy-hf",))
    demo.prepare()
    try:
        demo.start()
        yield demo
    finally:
        demo.stop()


def rig_of(demo: Demo) -> str:
    return f"set-radio-{demo.radios['direwolf']}-rig"


def choose(page: Any, control: str, value: str) -> None:
    page.evaluate(CHOOSE, [control, value])
    drive.settle(page)


def with_models(page: Any, demo: Demo) -> None:
    """The radio models in Radio control's list: the demo daemon carries no rigctld, so the page is told the
    list a carried one gives, once the daemon's own answer has come."""
    rig = rig_of(demo)
    page.locator(f"#{rig}").scroll_into_view_if_needed()
    page.wait_for_function("() => window.__neoSocket.types.includes('rig_models')")
    page.evaluate("m => window.__neoTell(m)", rig_models(True))
    page.wait_for_function("id => document.querySelector(`#${id} optgroup`) !== null", arg=rig)
    drive.settle(page)


def with_model(page: Any, demo: Demo) -> None:
    """The Sound card radio's control a model on a CAT port that is no device."""
    rig = rig_of(demo)
    with_models(page, demo)
    choose(page, rig, MODEL)
    port = f"set-radio-{demo.radios['direwolf']}-rig_port"
    page.locator(f"#{port}").wait_for()
    choose(page, port, PORT_OTHER)
    field = page.locator(f"#{port}-typed")
    field.fill(CAT_PORT)
    field.press("Enter")
    drive.settle(page)


@pytest.mark.parametrize("width", WIDTHS)
@pytest.mark.parametrize("language", ("en", *LONGEST))
def test_no_choice_of_radio_control_or_of_its_keyings_moves_anything(
    browser: Any, sound_demo: Demo, faults: Any, language: str, width: int
) -> None:
    rig = rig_of(sound_demo)
    keying = f"set-radio-{sound_demo.radios['direwolf']}-keying"
    found: list[str] = []
    with drive.opened(browser, sound_demo.url, faults, language=language, width=width, tab="settings") as page:
        with_models(page, sound_demo)
        for value in (MODEL, "", *free_programs(), ""):
            moved, _ = drive.changes(page, "#pane-settings", f"#{rig}", partial(page.evaluate, CHOOSE, [rig, value]))
            found += [f"{rig} = {value!r}: {line}" for line in faults_of(rig, moved)]
        with_model(page, sound_demo)
        offered = page.locator(f"#{keying}").evaluate("e => [...e.options].map(o => o.value)")
        assert offered[-3:] == ["rig", "rig:rts", "rig:dtr"], offered
        assert f"rts:{CAT_PORT}" not in offered, "no line of the CAT port is offered"
        for value in ("rig", "rig:rts", "rig:dtr", "vox"):
            moved, _ = drive.changes(
                page, "#pane-settings", f"#{keying}", partial(page.evaluate, CHOOSE, [keying, value])
            )
            found += [f"{keying} = {value}: {line}" for line in faults_of(keying, moved)]
        choose(page, rig, "")
    assert not found, f"{language} at {width} px:\n  " + "\n  ".join(found[:30])


@pytest.mark.parametrize("width", (360, 1280))
@pytest.mark.parametrize("language", ("en", "de", "fi"))
def test_the_radio_control_rows_their_test_and_the_keyings_hold_together(
    browser: Any, sound_demo: Demo, faults: Any, language: str, width: int
) -> None:
    rig = rig_of(sound_demo)
    keying = f"set-radio-{sound_demo.radios['direwolf']}-keying"
    with drive.opened(browser, sound_demo.url, faults, language=language, width=width, tab="settings") as page:
        with_model(page, sound_demo)
        test = page.locator(f"#{rig}-test")
        page.wait_for_function("id => !document.getElementById(id)?.disabled", arg=f"{rig}-test")
        box = test.bounding_box()
        test.click()
        page.wait_for_function(
            "() => document.querySelector('.rigtest')?.textContent.trim() !== ''", timeout=drive.STEP_MS
        )
        drive.settle(page)
        assert test.bounding_box() == box, "the answer to Test moves nothing"
        # (the top bar of this station of four radios, one not connected, is the top bar tests')
        found = [f"a model and its Test: {line}" for line in findings(page, language) if "appheader" not in line]
        arrow = page.evaluate("NeoChecks.arrow()")
        for value in ("rig", "rig:rts", "rig:dtr"):
            choose(page, keying, value)
            found += page.evaluate(
                "a => NeoChecks.selects(...a)", ["#pane-settings", arrow, f"#{keying}", f"select:not(#{keying})"]
            )
        choose(page, keying, "vox")
        choose(page, rig, "")
    found = list(dict.fromkeys(found))
    assert not found, f"{language} at {width} px:\n  " + "\n  ".join(found[:40])


FREQ = "() => document.querySelector('.headpills .dialmark .dialfreq')?.textContent.trim()"
MARK = "() => document.querySelector('.headpills .dialmark')?.getBoundingClientRect().toJSON()"


def open_menu(page: Any) -> None:
    page.locator(".headpills .dialmark").click()
    page.locator(".dialmenu").wait_for()
    drive.settle(page)


def chosen_on_the_mark(page: Any, hz: int, shown: str) -> None:
    open_menu(page)
    page.locator(f'.dialmenu [data-hz="{hz}"]').click()
    page.locator(".dialmenu").wait_for(state="detached")
    # (confirmed by the radio's next reading: the mark is no longer muted; a choice made before is refused)
    drive.until(
        lambda: page.evaluate(FREQ) == shown and page.locator(".headpills .dialfreq.muted").count() == 0,
        drive.STEP_MS / 1000,
        f"the mark's {shown}, confirmed",
    )
    drive.settle(page)


@pytest.mark.parametrize("width", (360, 1280))
@pytest.mark.parametrize("language", ("en", "de", "fi"))
def test_the_mark_s_menu_chooses_the_frequency_and_nothing_moves(
    browser: Any, mercury_demo: Demo, faults: Any, language: str, width: int
) -> None:
    with drive.opened(browser, mercury_demo.url, faults, language=language, width=width, tab="settings") as page:
        page.wait_for_function(f"() => /\\d/.test(({FREQ})() ?? '')")
        before = page.evaluate(MARK)
        open_menu(page)
        assert page.locator(".headpills .dialmark").get_attribute("aria-expanded") == "true"
        found = [f"the menu: {line}" for line in findings(page, language)]
        page.keyboard.press("Escape")
        page.locator(".dialmenu").wait_for(state="detached")
        for hz, shown in ((28_180_000, "28.180"), (14_107_000, "14.107"), (7_041_000, "7.041")):
            chosen_on_the_mark(page, hz, shown)
            assert page.evaluate(MARK) == before, f"{shown}: the mark keeps its place and size"
        found += [f"after the choices: {line}" for line in findings(page, language)]
    found = list(dict.fromkeys(found))
    assert not found, f"{language} at {width} px:\n  " + "\n  ".join(found[:40])


@pytest.mark.parametrize("width", (360, 390, 1280))
@pytest.mark.parametrize("language", ("en", "fr", "de"))
def test_the_mark_with_its_frequency_stays_in_one_row_of_the_top_bar(
    browser: Any, mercury_demo: Demo, faults: Any, language: str, width: int
) -> None:
    """The frequency part is always drawn, the name beside it where it fits (lib/pills.ts foldAway)."""
    from tests.browser.test_every_screen import TOP_BAR

    with drive.opened(browser, mercury_demo.url, faults, language=language, width=width) as page:
        page.wait_for_function(f"() => /\\d/.test(({FREQ})() ?? '')")
        bar = page.evaluate(TOP_BAR)
        named = page.locator(".headpills .dialmark .dialname").count() == 1
        label = page.locator(".headpills .dialmark").get_attribute("aria-label") or ""
        found = [f"top bar: {line}" for line in findings(page, language)]
    assert bar["rows"] == 1 and bar["radio"] and bar["inside"], f"{language} at {width}: {bar}"
    assert named or width < 1280, f"{language} at {width}: the name fits beside the frequency on a desktop"
    assert label.startswith("Mercury") or language != "en", label
    assert not found, f"{language} at {width} px:\n  " + "\n  ".join(found[:40])


@pytest.mark.parametrize("width", (360, 1280))
def test_the_radios_mark_of_three_radios_opens_the_dummy_mercury_s_frequencies(
    browser: Any, demo: Demo, faults: Any, width: int
) -> None:
    with drive.opened(browser, demo.url, faults, width=width) as page:
        open_menu(page)
        page.locator(f'.dialmenu [data-radio="{demo.radios["dummy-hf"]}"]').click()
        page.locator(".dialmenu [data-hz]").first.wait_for()
        hz = page.locator(".dialmenu [data-hz]").evaluate_all("items => items.map(i => i.dataset.hz)")
        assert "7041000" in hz, hz
        page.locator(".dialmenu [data-item=settings]").click()
        page.wait_for_function("() => document.getElementById('pane-settings')?.checkVisibility()")


SEND = "c => window.__neoSocket.current.send(JSON.stringify(c))"
# The radio's mode as its row says it and Mode as the settings say it, from every state and patch that comes
WATCH = """id => { const kept = (window.__kept = { mode: '', setting: null });
  const take = (topic, key, value) => {
    if (topic === 'radios' && key === String(id)) kept.mode = value?.rig?.mode ?? '';
    if (topic === 'config' && key === 'radio_values') kept.setting = value?.[`radio/${id}/rig_mode`] ?? null;
  };
  window.__neoSocket.current.addEventListener('message', (e) => {
    const m = JSON.parse(e.data);
    if (m.type === 'state') for (const [k, v] of Object.entries(m.value ?? {})) take(m.topic, k, v);
    if (m.type === 'patch')
      for (const op of m.ops)
        if (op.op === 'set') take(m.topic, op.key, op.value);
        else if (op.op === 'replace') for (const [k, v] of Object.entries(op.value ?? {})) take(m.topic, k, v);
  });
  window.__neoSocket.current.send(JSON.stringify({ cmd: 'subscribe', topics: ['radios', 'config'] }));
}"""


def mode_set(page: Any, radio: int, mode: str) -> None:
    page.evaluate(SEND, {"cmd": "set_config", "values": {f"radio/{radio}/rig_mode": mode}})
    drive.until(
        lambda: page.evaluate("() => window.__kept.setting") == mode,
        drive.STEP_MS / 1000,
        f"Mode {mode or 'Leave as it is'} stored",
    )


def test_a_frequency_chosen_puts_the_radio_in_the_mode_set_the_same_one_too_and_leave_as_it_is_leaves_it(
    browser: Any, mercury_demo: Demo, faults: Any
) -> None:
    radio = mercury_demo.radios["dummy-hf"]
    with drive.opened(browser, mercury_demo.url, faults, width=1280, tab="settings") as page:
        page.wait_for_function(f"() => /\\d/.test(({FREQ})() ?? '')")
        page.evaluate(WATCH, radio)
        drive.until(lambda: page.evaluate("() => window.__kept.mode") != "", drive.STEP_MS / 1000, "the radio's mode")

        def chosen_in(mode: str, then: str) -> None:
            mode_set(page, radio, mode)
            chosen_on_the_mark(page, 14_107_000, "14.107")
            drive.until(
                lambda: page.evaluate("() => window.__kept.mode") == then, drive.STEP_MS / 1000, f"the radio in {then}"
            )

        chosen_in("PKTUSB", "PKTUSB")
        chosen_in("LSB", "LSB")
        chosen_in("PKTUSB", "PKTUSB")  # the same frequency again: the mode jumps back
        chosen_in("LSB", "LSB")
        mode_set(page, radio, "PKTUSB")
        chosen_in("", "LSB")  # Leave as it is: the mode stays, whatever Mode said before
