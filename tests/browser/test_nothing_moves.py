"""Nothing moves when a control changes: every tick and every choice of the tabs of settings and forms, in English
and the two languages with the longest words, at both widths (the gate: English at both, French on a phone; the rest
each night). A control that shows or hides the rest of its group by design may lay out its group anew and move what
is under the group up or down, never sideways."""

import re
from functools import partial
from typing import Any

import pytest

from tests.browser import drive, rules
from tests.browser.drive import LONGEST, WIDTHS, gate_en_and_longest_narrow

PANES = ("beacon", "settings", "digipeater", "objects", "nearby", "bulletins")
MOST_CHOICES = 6  # a longer list is tried at its first, middle and last entries
# A click on a tick, in one step: nothing when it has gone meanwhile
TICK = "id => document.getElementById(id)?.click()"
# A choice as the person makes it, in one step: nothing when the field has become another kind meanwhile
# (a choice can make another field of its group a tick: the group's design).
CHOOSE = """([id, value]) => {
  const e = document.getElementById(id);
  if (!e || e.tagName !== "SELECT") return;
  e.value = value;
  e.dispatchEvent(new Event("change", { bubbles: true }));
}"""


# Wide asks first (the Repeating tab's caution): the choice is kept, as the person who chose it would
KEEP_WIDE = "() => document.querySelector('.widecaution-keep')?.click()"


def choose(page: Any, control_id: str, value: str) -> None:
    page.evaluate(CHOOSE, [control_id, value])
    page.evaluate(KEEP_WIDE)


def controls(page: Any, tab: str) -> list[str]:
    ids = page.evaluate(
        """tab => [...document.querySelectorAll(`#pane-${tab} input[type=checkbox], #pane-${tab} select`)]
            .filter(e => e.id && e.checkVisibility() && !e.disabled).map(e => e.id)""",
        tab,
    )
    return [i for i in ids if not any(re.fullmatch(pattern, i) for pattern in rules.NOT_TRIED)]


def reveals(control: str) -> bool:
    return any(re.fullmatch(pattern, control) for pattern in (*rules.REVEALS, *rules.KNOWN_MOVES, *rules.RESHAPES))


def faults_of(control: str, found: list[drive.Change]) -> list[str]:

    def sideways(c: drive.Change) -> bool:  # (its own group it may lay out anew: a choice that brings fields)
        return c.now is not None and not c.beside and (abs(c.was[0] - c.now[0]) > 0.5 or abs(c.was[2] - c.now[2]) > 0.5)

    def grows(c: drive.Change) -> bool:  # a group round the control, taller or shorter as rows come or go
        return c.holds and c.now is not None and all(abs(a - b) <= 0.5 for a, b in zip(c.was[:3], c.now[:3]))

    def above(c: drive.Change) -> bool:
        return not c.after and not grows(c)

    # (a box that went, or one that came, moved nothing by itself: what it pushed is in the list)
    judge = above if control in rules.RESHAPES else sideways if reveals(control) else lambda c: not grows(c)
    return [str(c) for c in found if c.now is not None and judge(c)]


def choices(control: Any) -> list[str]:
    values: list[str] = control.evaluate("e => [...e.options].filter(o => !o.disabled).map(o => o.value)")
    if len(values) > MOST_CHOICES:
        values = [values[0], values[len(values) // 2], values[-1]]
    return values


def tried(page: Any, tab: str, control_id: str) -> list[str]:
    """Change the control each way it goes, and back; what moved that should not."""
    root, selector = f"#pane-{tab}", f"#{control_id}"
    control = page.locator(selector)
    if control.count() != 1 or not control.is_visible() or control.is_disabled():
        return []
    found = []
    if control.evaluate("e => e.tagName") == "SELECT":
        first = control.input_value()
        for value in [v for v in choices(control) if v != first]:
            for to in (value, first):
                moved, _ = drive.changes(page, root, selector, partial(choose, page, control_id, to))
                found += [f"{control_id} = {to}: {line}" for line in faults_of(control_id, moved)]
    else:
        for way in ("on", "off"):
            moved, _ = drive.changes(page, root, selector, partial(page.evaluate, TICK, control_id))
            found += [f"{control_id} ticked {way}: {line}" for line in faults_of(control_id, moved)]
    return found


@pytest.mark.parametrize(("language", "width"), gate_en_and_longest_narrow(("en", *LONGEST), WIDTHS))
def test_no_tick_or_choice_moves_what_is_round_it(
    browser: Any, fresh_demo: Any, faults: Any, language: str, width: int
) -> None:
    found: list[str] = []
    with drive.opened(browser, fresh_demo.url, faults, language=language, width=width, tab="settings") as page:
        for tab in PANES:
            drive.show_tab(page, tab)
            if tab == "bulletins":  # the demo hears its one bulletin after half a minute: not while a control is tried
                page.locator("#pane-bulletins").get_by_text("Net on Thursday").first.wait_for(timeout=60_000)
            done: set[str] = set()
            # (those that show the rest of their group last: what they start, a radio that starts again, may
            # go on after they are back, and must not be taken for the next control's doing)
            while left := sorted((c for c in controls(page, tab) if c not in done), key=reveals):
                done.add(left[0])
                found += [f"{tab}: {line}" for line in tried(page, tab, left[0])]
    assert not found, f"{language} at {width} px:\n  " + "\n  ".join(found[:30])


@pytest.mark.parametrize("width", WIDTHS)
def test_a_count_coming_on_a_tab_moves_nothing_of_the_page(
    browser: Any, fresh_demo: Any, faults: Any, width: int
) -> None:
    from tests.browser.test_lists import chat_lines, state

    tops = "() => [...document.querySelectorAll('.tabbar, .pane')].filter(e => e.checkVisibility()).map(e => e.getBoundingClientRect().toJSON())"
    with drive.opened(browser, fresh_demo.url, faults, width=width, tab="settings") as page:
        drive.settle(page)
        before = page.evaluate(tops)
        assert page.locator(".tabbar .badge:visible").count() == 0
        state(page, "chat", {"state": "ok"})
        state(page, "chat_lines", chat_lines(1, 3))
        page.locator(".tabbar .badge:visible").first.wait_for()
        drive.settle(page)
        assert page.evaluate(tops) == before, "the tab bar and the pane under it keep their place and size"


@pytest.mark.parametrize("width", WIDTHS)
def test_a_path_typed_in_route_on_a_radio_without_paths_moves_nothing(
    browser: Any, fresh_demo: Any, faults: Any, width: int
) -> None:
    """The Path of a Route on Mercury typed a key at a time: packed, the count under the text stays."""
    with drive.opened(browser, fresh_demo.url, faults, width=width, tab="messages") as page:
        page.locator(".convlist-add").click()
        page.locator("#msg-new-call").fill("OH3NEW")
        page.locator("#msg-new-radio").select_option(str(fresh_demo.radios["dummy"]))
        page.locator(".newmsg button[type=submit]").click()
        page.locator(".route-button").click()
        page.locator(".route-radio select").select_option(str(fresh_demo.radios["dummy-hf"]))
        page.wait_for_function("() => document.querySelector('.convo-radio .tag')?.textContent?.trim() !== ''")
        field = page.locator(".route-box .pathbox:not(.route-radio) input[type=text]")
        field.wait_for()
        drive.settle(page)
        left = page.locator("#pane-messages .compose .compose-left").inner_text()
        found: list[str] = []
        for key in "OH2GBA-15,OH2RCH-2,OH2RDK-7":
            moved, _ = drive.changes(page, "#pane-messages", ".route-box input[type=text]", partial(field.press, key))
            found += [f"{key!r}: {c}" for c in moved if c.now is not None]
        assert page.locator("#pane-messages .compose .compose-left").inner_text() == left, (
            "packed on Mercury, a message's count stays whatever the path"
        )
    assert not found, f"at {width} px:\n  " + "\n  ".join(found[:30])


def waiting_message(number: int, state: str, attempts: int, radio: int) -> dict[str, Any]:
    """A message of ours to HG7WHD that waits, as the daemon's row says it."""
    return {
        "id": number,
        "at": "2026-11-29T12:06:50Z",
        "direction": "out",
        "from_call": drive.CALL,
        "to_call": "HG7WHD",
        "text": f"test {number} on Mercury",
        "msg_id": str(number % 100),
        "radio_id": None,
        "internet_now": False,
        "radio_now": radio,
        "state": state,
        "failure": None,
        "attempts": attempts,
        "attempts_max": 4,
        "last_attempt_at": "2026-11-29T12:06:50Z" if attempts else None,
        "acked_at": None,
        "attempts_detail": [],
        "snr": None,
        "rssi": None,
        "route": "",
        "seal": "",
    }


def told(page: Any, topic: str, value: Any) -> None:
    """The topic's state as the daemon would send it, kept until the test tells another: the daemon's own
    patches of it come with older revisions and are dropped."""
    from tests.browser.test_lists import state

    state(page, topic, value)
    drive.settle(page)


def with_modem(page: Any, radio: int, **modem: bool) -> dict[str, Any]:
    """The radios as the page was told them last, the modem of `radio` running, clear but for `modem`'s lines."""
    radios: dict[str, Any] = page.evaluate("() => structuredClone(window.__neoSocket.last.radios)")
    row = radios[str(radio)]
    running = {"state": "running", "reason": "", "mode": "DATAC3", "test": "", "snr": None, "frames_keyed": 0}
    lines = {"keyed": False, "busy": False, **modem}
    row["modem"] = {**running, "max_frame": 123, "frequencies": [], "scope": False, **(row.get("modem") or {}), **lines}
    return radios


@pytest.mark.parametrize(("language", "width"), gate_en_and_longest_narrow(("en", *LONGEST), (360, 1280)))
def test_send_now_and_why_a_message_waits_move_nothing(
    browser: Any, own_demo: Any, faults: Any, language: str, width: int
) -> None:
    """A message behind another and one on a busy channel say why they wait in the place of their state, and
    Cancel keeps its place while the reason changes, Send now comes and goes, and is pressed."""
    hf = own_demo.radios["dummy-hf"]
    rows = {"1031": waiting_message(1031, "sending", 3, hf), "1033": waiting_message(1033, "queued", 0, hf)}
    places = """() => [...document.querySelectorAll('#pane-messages .bubble.out')].map(b => [
        b.querySelector('.msg-acts button:last-child').getBoundingClientRect().toJSON(),
        b.querySelector('.msg-state').getBoundingClientRect().toJSON()])"""
    texts = "() => [...document.querySelectorAll('#pane-messages .msg-state > span:not(.twowords-off)')].map(s => s.textContent)"
    offered = "() => [...document.querySelectorAll('#pane-messages .msg-sendnow')].map(b => b.checkVisibility({visibilityProperty: true}))"
    with drive.opened(browser, own_demo.url, faults, language=language, width=width, tab="messages") as page:
        told(page, "radios", with_modem(page, hf))
        told(page, "messages", rows)
        page.locator(".conv[data-call=HG7WHD]").click()
        page.locator("#pane-messages .bubble.out .msg-acts").nth(1).wait_for()
        drive.settle(page)
        before, first = page.evaluate(places), page.evaluate(texts)
        assert page.evaluate(offered) == [True, True]
        steps = (
            ("busy", lambda: told(page, "radios", with_modem(page, hf, busy=True))),
            ("keyed", lambda: told(page, "radios", with_modem(page, hf, busy=True, keyed=True))),
            ("clear", lambda: told(page, "radios", with_modem(page, hf))),
            ("pressed", lambda: page.locator("#pane-messages .bubble.out").nth(1).locator(".msg-sendnow").click()),
            ("sent", lambda: told(page, "messages", {**rows, "1033": waiting_message(1033, "sending", 1, hf)})),
        )
        found, seen = [], {}
        for name, step in steps:
            step()
            drive.settle(page)
            seen[name] = (page.evaluate(texts), page.evaluate(offered))
            if page.evaluate(places) != before:
                found.append(f"{name}: {before} -> {page.evaluate(places)}")
        assert page.locator(".toast").count() == 0, "a refused Send now says nothing"
        assert page.locator("#pane-messages .bubble.out").nth(1).locator(".msg-sendnow").is_disabled()
    assert not found, f"{language} at {width} px, Cancel or the state moved:\n  " + "\n  ".join(found)
    assert seen["busy"][0] != first and seen["keyed"][0] != seen["busy"][0], seen
    assert seen["keyed"][1] == [False, False] and seen["clear"][1] == [True, True], seen


@pytest.mark.parametrize(("language", "width"), gate_en_and_longest_narrow(("en", *LONGEST), WIDTHS))
def test_the_chat_s_connection_mark_moves_nothing_as_the_state_changes(
    browser: Any, demo: Any, faults: Any, width: int, language: str
) -> None:
    from tests.browser.test_lists import chat_lines, state

    with drive.opened(browser, demo.url, faults, language=language, width=width, tab="messages") as page:
        drive.open_sked(page)
        state(page, "chat", {"state": "connecting"})
        state(page, "chat_lines", chat_lines(1, 10))
        drive.settle(page)
        found: list[str] = []
        for now in ("ok", "offline", "connecting", "off", "closed", "ok"):
            moved, _ = drive.changes(page, "#pane-messages", ".chat-mark", partial(state, page, "chat", {"state": now}))
            found += [f"{now}: {c}" for c in moved if c.now is not None]
            shown = page.locator(".chat-mark:not(.unseen) span:not(.unseen)").count()
            assert shown == (1 if now in ("ok", "offline", "connecting") else 0), now
        assert not found, "\n  ".join(found)


@pytest.mark.parametrize("width", WIDTHS)
def test_a_packet_repeated_under_the_pointer_moves_no_row_of_the_digipeater_list(
    browser: Any, demo: Any, faults: Any, width: int
) -> None:
    """The row under the pointer stays where it is when a packet comes, and the new one is at the end once the
    pointer leaves the list."""
    from tests.browser.test_every_screen import digi_log, digi_tell

    packet, mercury = demo.radios["dummy"], demo.radios["dummy-hf"]
    rows = "#pane-digipeater tr.digilog-row"
    with drive.opened(browser, demo.url, faults, width=width, tab="digipeater") as page:
        digi_tell(page, "digi_log", digi_log(packet, mercury, 1, 6))
        page.locator(rows).nth(5).wait_for()
        third = page.locator(rows).nth(2)
        third.scroll_into_view_if_needed()
        third.hover()
        drive.settle(page)
        was = third.bounding_box()
        text = third.inner_text()
        digi_tell(page, "digi_log", digi_log(packet, mercury, 1, 7))
        drive.settle(page)
        assert page.locator(rows).nth(2).inner_text() == text, "the row under the pointer is the same row"
        assert page.locator(rows).nth(2).bounding_box() == was, "and it has not moved"
        page.mouse.move(1, 1)
        page.locator(rows).nth(6).wait_for()
        assert "OH7XYZ-7" in page.locator(rows).last.inner_text(), "the new packet is at the end once the pointer left"
