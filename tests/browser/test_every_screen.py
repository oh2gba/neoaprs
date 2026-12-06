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


def bar_findings(page: Any) -> list[str]:
    """What the checks find in the top bar alone (the panel's tabs at 768 and 1024 px are not this test's)."""
    calls = (
        ("outside", [".appheader", rules.selector({**rules.OUTSIDE, **rules.CUT})]),
        ("clipped", [".appheader", rules.selector({**rules.ELLIPSIS, **rules.CUT})]),
        ("overlaps", [".appheader", rules.selector(rules.OVERLAPS)]),
        ("edges", [".appheader", EDGE_GAP, rules.selector({**rules.EDGES, **rules.ELLIPSIS, **rules.CUT})]),
    )
    return [line for check, args in calls for line in page.evaluate(f"a => NeoChecks.{check}(...a)", args)]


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


# Each radio's choice of type and Add radio's list: the words of every entry against the room the select has
TYPE_NAMES = """arrow => [...document.querySelectorAll('#pane-settings select[id^=set-radio-][id$=-type], #pane-settings select#set-radio-add')]
  .filter(s => s.checkVisibility()).flatMap(s => { const cs = getComputedStyle(s);
    const room = s.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight) - arrow;
    return [...s.options].filter(o => o.value).map(o => ({ select: s.id, text: o.text, width: NeoChecks.width(o.text, cs), room })); })"""


@pytest.mark.parametrize("width", drive.PHONE_WIDTHS)
@pytest.mark.parametrize("language", LANGUAGES)
def test_on_a_phone_every_radio_type_name_fits_its_row(
    browser: Any, demo: Any, faults: Any, language: str, width: int
) -> None:
    with drive.opened(browser, demo.url, faults, language=language, width=width, tab="settings") as page:
        open_everything(page, "settings")
        names = page.evaluate(TYPE_NAMES, page.evaluate("NeoChecks.arrow()"))
    assert {n["select"] for n in names} >= {"set-radio-add", *(f"set-radio-{i}-type" for i in demo.radios.values())}
    cut = [
        f'{n["select"]}: "{n["text"]}" {n["width"]:.0f} px in {n["room"]:.0f}'
        for n in names
        if n["width"] > n["room"] + 1
    ]
    assert not cut, f"{language} at {width} px:\n  " + "\n  ".join(dict.fromkeys(cut))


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


# The top bar at the narrowest phone: what stands in it, by its own box.
TOP_BAR = """() => {
  const bar = document.querySelector('.appheader');
  const box = (e) => e.getBoundingClientRect();
  const parts = [...bar.children].filter((e) => e.checkVisibility() && box(e).width >= 1
    && !e.matches('.headpills-copy, .sr-only'));
  const shown = [...bar.querySelectorAll('.headpills .headpill')].map((m) => m.className);
  return {
    names: parts.map((e) => e.className || e.tagName),
    rows: [...new Set(parts.map((e) => Math.round(box(e).top + box(e).height / 2)))].length,
    radio: shown.some((c) => /pill-radio/.test(c)),
    inside: parts.every((e) => box(e).right <= box(bar).right + 0.5 && box(e).left >= box(bar).left - 0.5),
  };
}"""
# The counts the tab bar shows, on its tabs and on More
BAR_COUNTS = (
    "() => [...document.querySelectorAll('.tabbar > :not(.tabs-probe) .badge')].map((b) => b.textContent.trim())"
)


def unseen(n: int) -> dict[str, Any]:
    """`n` messages that came in and are not seen yet, as the daemon's rows say them."""
    return {
        str(i): {
            "id": i,
            "at": f"2026-11-29T12:{i:02d}:00Z",
            "direction": "in",
            "from_call": "OH2XYZ",
            "to_call": drive.CALL,
            "text": f"test {i}",
            "msg_id": str(i),
            "radio_id": None,
            "internet_now": False,
            "radio_now": None,
            "state": "received",
            "failure": None,
            "attempts": 0,
            "attempts_max": 0,
            "last_attempt_at": None,
            "acked_at": None,
            "attempts_detail": [],
            "snr": None,
            "rssi": None,
            "route": "",
            "seal": "",
        }
        for i in range(1, n + 1)
    }


def doctor_result(page: Any) -> None:
    """Settings → Help → Check, and the doctor window with the check's result in it."""
    drive.show_tab(page, "settings")
    page.locator("#set-help-check").click()
    page.wait_for_function("() => document.querySelectorAll('.doctordialog .doctordialog-whole').length === 2")
    drive.settle(page)


@pytest.mark.parametrize("language", LANGUAGES)
def test_the_top_bar_at_360_px_holds_the_title_the_radio_and_rx_only_on_one_row_more_holds_feedback_help_masterclass(
    browser: Any, demo: Any, faults: Any, language: str
) -> None:
    from tests.browser.test_lists import state

    with drive.opened(browser, demo.url, faults, language=language, width=360, height=780) as page:
        state(page, "messages", unseen(12))
        page.wait_for_function("() => document.querySelectorAll('.tabbar > :not(.tabs-probe) .badge').length > 0")
        drive.settle(page)
        bar = page.evaluate(TOP_BAR)
        counts = page.evaluate(BAR_COUNTS)
        found = [f"top bar: {line}" for line in findings(page, language)]
        page.locator("#tabmenu-button").click()
        drive.settle(page)
        found += [f"More: {line}" for line in findings(page, language)]
        extra = page.evaluate(MORE_EXTRAS)
        page.locator(".tabmenu-feedback").click()
        page.wait_for_selector(".neoconvo .neo-first")
        drive.settle(page)
        found += [f"Neo: {line}" for line in findings(page, language)]
        doctor_result(page)
        found += [f"doctor window: {line}" for line in findings(page, language)]
    assert bar["rows"] == 1 and bar["radio"] and bar["inside"], f"{language}: {bar}"
    assert bar["names"][0] == "H1" and "rxswitch" in bar["names"][-1].split(), f"{language}: {bar['names']}"
    assert not any("headword" in n for n in bar["names"]), (
        f"Feedback, Help and Masterclass are More's on a phone: {bar}"
    )
    assert not any("headmail" in n for n in bar["names"]), "the count is the tab bar's on a phone"
    assert extra["last"] == ["tabmenu-feedback", "tabmenu-help", "tabmenu-masterclass"] and extra["tabsBefore"], extra
    assert extra["href"] == f"https://neo.oh2gba.eu/masterclass/?lang={language}", extra
    # (the shared daemon may have told the page of more unseen ones meanwhile)
    assert any(int(count) >= 12 for count in counts), f"the tab bar carries the count: {counts}"
    assert not found, f"{language} at 360 px:\n  " + "\n  ".join(found[:40])


# The last three entries of More, whether tabs come before them, and the Masterclass link's address
MORE_EXTRAS = """() => { const items = [...document.querySelectorAll('#tabmenu-list [role=menuitem]')];
  return { last: items.slice(-3).map((e) => [...e.classList].find((c) => c.startsWith('tabmenu-') && c !== 'tabmenu-item')),
    tabsBefore: items.slice(0, -3).every((e) => e.dataset.tab),
    href: document.querySelector('#tabmenu-list .tabmenu-masterclass')?.getAttribute('href') }; }"""
# The words of the top bar, the Masterclass link's address and how many marks are drawn
WORDS = """() => ({ words: [...document.querySelectorAll('.appheader .headword')].map((e) => e.textContent.trim()),
  href: document.querySelector('.appheader .headmasterclass')?.getAttribute('href') ?? null,
  marks: document.querySelectorAll('.appheader .headpills > *').length })"""


@pytest.mark.parametrize("width", (768, 1024, 1280))
@pytest.mark.parametrize("language", LANGUAGES)
def test_the_top_bar_has_the_masterclass_feedback_and_help_as_words_on_one_row_or_in_more_and_folds_no_mark_for_them(
    browser: Any, demo: Any, faults: Any, language: str, width: int
) -> None:
    with drive.opened(browser, demo.url, faults, language=language, width=width, height=900) as page:
        bar = page.evaluate(TOP_BAR)
        words = page.evaluate(WORDS)
        found = [f"top bar: {line}" for line in bar_findings(page)]
        extra = None
        if not words["words"]:
            page.locator("#tabmenu-button").click()
            drive.settle(page)
            extra = page.evaluate(MORE_EXTRAS)
            page.keyboard.press("Escape")
        page.evaluate(
            "() => document.querySelectorAll('.appheader .headword').forEach((e) => { e.style.display = 'none'; })"
        )
        drive.settle(page)
        alone = page.evaluate(WORDS)["marks"]
    assert bar["rows"] == 1 and bar["inside"], f"{language} at {width} px: {bar}"
    assert bar["names"][0] == "H1", bar["names"]
    if extra is None:
        assert "headhelp" in bar["names"][-1].split() and "headfeedback" in bar["names"][-2].split(), bar["names"]
        assert "rxswitch" in bar["names"][-3].split(), bar["names"]
        assert "headmasterclass" in bar["names"][1].split(), bar["names"]
        assert len(words["words"]) == 3 and words["words"][0] == "Masterclass" and all(words["words"]), words
        assert words["href"] == f"https://neo.oh2gba.eu/masterclass/?lang={language}", words
    else:
        assert "rxswitch" in bar["names"][-1].split(), bar["names"]
        assert extra["last"] == ["tabmenu-feedback", "tabmenu-help", "tabmenu-masterclass"], extra
        assert extra["href"] == f"https://neo.oh2gba.eu/masterclass/?lang={language}", extra
    assert words["marks"] == alone, f"{language} at {width} px: a mark folded for the words: {words} / {alone}"
    assert not found, f"{language} at {width} px:\n  " + "\n  ".join(found[:40])


# Every radio's row with damaged frames, and a station heard as a wide digipeater (made-up wire rows)
DAMAGED = """n => { const r = structuredClone(window.__neoSocket.last.radios);
  for (const k of Object.keys(r)) r[k].damaged = n; return r; }"""
WIDE_DIGI = """() => { const s = structuredClone(window.__neoSocket.last.stations);
  const me = Object.values(s).find((r) => r.is_me);
  const row = { ...me, call: 'Q7DIG', is_me: false, own: false, symbol_table: '/', symbol_code: '#', digi: 'wide',
    lat: me.lat + 0.01, lon: me.lon + 0.01 };
  s[row.call] = row; return [row.call, s]; }"""
# The kind under the card's call: wholly drawn in its line
KIND_WHOLE = (
    "() => { const e = document.querySelector('.card .card-title .muted'); return e.scrollWidth <= e.clientWidth; }"
)


@pytest.mark.parametrize("width", WIDTHS)
@pytest.mark.parametrize("language", LANGUAGES)
def test_a_radios_damaged_frames_and_a_wide_digipeaters_card_hold_together(
    browser: Any, demo: Any, faults: Any, language: str, width: int
) -> None:
    from tests.browser.test_lists import state

    with drive.opened(browser, demo.url, faults, language=language, width=width, tab="settings") as page:
        open_everything(page, "settings")
        line = "() => document.querySelector('#pane-settings .radiodamaged').getBoundingClientRect().height"
        empty = page.evaluate(line)
        moved, _ = drive.changes(
            page, "#pane-settings", ".radiodamaged", lambda: state(page, "radios", page.evaluate(DAMAGED, 12))
        )
        said = page.locator("#pane-settings .radiodamaged").first.inner_text()
        found = [f"damaged: {line}" for line in findings(page, language)]
        assert abs(page.evaluate(line) - empty) <= 0.5 and not [str(c) for c in moved if c.now is not None], (
            f"the count comes in its room: {moved}"
        )
        drive.show_tab(page, "stations")
        call, stations = page.evaluate(WIDE_DIGI)
        state(page, "stations", stations)
        drive.settle(page)
        listed = page.locator(f'#pane-stations tr[data-call="{call}"] td.symbol').get_attribute("title")
        kind = listed
        if width > max(drive.PHONE_WIDTHS):
            page.locator(f'#pane-stations tr[data-call="{call}"]').click()
            page.wait_for_selector(".card .card-title")
            drive.settle(page)
            kind = page.locator(".card .card-title .muted").first.inner_text()
            assert page.evaluate(KIND_WHOLE), f"{language}: the kind {kind!r} is cut"
    assert "12" in said, said
    assert kind == listed and kind != "", (kind, listed)
    if language == "en":
        assert (said, kind) == ("12 damaged frames", "Wide digipeater")
    assert not found, f"{language} at {width} px:\n  " + "\n  ".join(found[:40])


def heard_on_two(page: Any, call: str, radios: tuple[int, int]) -> dict[str, Any]:
    """The stations as the daemon said them last, with `call` heard on both radios, the second the one it goes on."""
    stations: dict[str, Any] = page.evaluate("() => structuredClone(window.__neoSocket.last.stations)")
    row = {**next(iter(stations.values())), "call": call, "can_message": True, "radio_choice": None}
    at = row.get("last_at") or "2026-11-29T11:03:18Z"
    row["heard"] = {str(radio): {"count": 2, "last_at": at} for radio in radios}
    row["radio_now"] = radios[1]
    return {**stations, call: row}


@pytest.mark.parametrize("width", (360, 1280))
@pytest.mark.parametrize("language", LANGUAGES)
def test_the_new_conversation_window_holds_together(
    browser: Any, demo: Any, faults: Any, language: str, width: int
) -> None:
    from tests.browser.test_lists import state

    found = []
    with drive.opened(browser, demo.url, faults, language=language, width=width, tab="messages") as page:
        state(page, "stations", heard_on_two(page, "OH2CUB", (demo.radios["dummy"], demo.radios["dummy-hf"])))
        for call in ("HG7WHD", "OH2CUB"):
            page.locator(".convlist-add").click()
            page.locator("#msg-new-call").fill(call)
            drive.settle(page)
            found += [f"{call}: {line}" for line in findings(page, language)]
            page.keyboard.press("Escape")
            page.locator(".newmsg").wait_for(state="detached")


DIGI_REV = [2 * 10**6]


def digi_tell(page: Any, topic: str, value: Any) -> None:
    DIGI_REV[0] += 1
    page.evaluate("m => window.__neoTell(m)", {"type": "state", "topic": topic, "rev": DIGI_REV[0], "value": value})


WHATS = ("position", "message", "ack", "weather", "status", "telemetry", "object", "item", "bulletin", "query")


def digi_log(packet: int, mercury: int, first: int, last: int) -> dict[str, Any]:
    """Entries of the topic `digi_log`: repeats on the Packet radio and on the Mercury radio, passes from one
    to the other through the gateway OH2TST, and packets left unsent by the digipeater and by the gateway
    with their reasons, the long paths of a WIDE7-7 among them; the newest last."""
    long_in = "OH2RCH-2*,OH2RDK-7*,OH3RCJ-11*,WIDE3-1,OH2TST"

    def one(n: int) -> dict[str, Any]:
        kind = "filtered" if n % 5 == 0 else "passed" if n % 3 == 0 else "repeated"
        across = kind == "passed" or (kind == "filtered" and n % 2 == 0)
        heard = packet if n % 2 else mercury
        reasons = (
            ("duplicate", {"sec": 12}),
            ("station_full", {"call": f"OH{n % 9}XYZ"}),
            ("position_soon", {"min": 3, "every": 15}),
        )
        reason, params = (
            reasons[n % 3] if kind == "filtered" else ("trapped", {"hops": 7}) if n % 11 == 0 else (None, {})
        )
        return {
            "at": iso(utcnow()),
            "kind": kind,
            "heard_on": heard,
            "sent_on": (mercury if heard == packet else packet) if across else heard,
            "source": f"OH{n % 9}XYZ-{n % 16}",
            "path_in": ""
            if n % 7 == 0
            else long_in
            if n % 4 == 0
            else "OH2TST,WIDE2-1"
            if across
            else "WIDE1-1,WIDE2-1",
            "path_out": "" if kind == "filtered" else "OH2TST*,WIDE2-1",
            "what": WHATS[n % len(WHATS)],
            "gateway": "OH2TST" if across else "",
            "reason": reason,
            "params": params,
        }

    return {str(n): one(n) for n in range(first, last + 1)}


def pair_on(page: Any, a: int, b: int) -> None:
    """The page told radios a and b are the gateway: the shared daemon keeps its settings."""
    config = page.evaluate("window.__neoSocket.last.config")
    values = config["radio_values"]
    values.update({key: "false" for key in values if key.startswith("pair/")})
    values[f"pair/{min(a, b)}/{max(a, b)}/enabled"] = "true"
    digi_tell(page, "config", config)


@pytest.mark.parametrize("width", (360, *WIDTHS))
@pytest.mark.parametrize("language", LANGUAGES)
def test_the_repeating_tab_holds_together_empty_and_with_its_gateway_and_its_list_and_its_name_fits_the_bar_and_more(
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
        pair_on(page, packet, mercury)
        digi_tell(page, "digi_log", digi_log(packet, mercury, 1, 200))
        page.locator("#pane-digipeater tr.digilog-row").nth(199).wait_for()
        drive.settle(page)
        chosen = [page.locator(f"#gateway-{which}").input_value() for which in ("first", "second")]
        assert sorted(chosen) == sorted([str(packet), str(mercury)]), f"the gateway's two lists: {chosen}"
        assert page.locator("#pane-digipeater tr.digilog-filtered").count() > 0, "the rows left unsent are there"
        found += [f"the gateway and 200 rows: {line}" for line in findings(page, language)]
        open_everything(page, "digipeater")
        found += [f"all open: {line}" for line in findings(page, language)]
    found = list(dict.fromkeys(found))
    assert not found, f"{language} at {width} px:\n  " + "\n  ".join(found[:40])


@pytest.mark.parametrize("width", (360, 1280))
@pytest.mark.parametrize("language", LANGUAGES)
def test_the_frequency_menu_of_the_radios_mark_holds_together(
    browser: Any, demo: Any, faults: Any, language: str, width: int
) -> None:
    """The top bar's menu of the Dummy Mercury's frequencies (test_radio_control.py chooses in it)."""
    with drive.opened(browser, demo.url, faults, language=language, width=width) as page:
        page.locator(".headpills .dialmark").click()
        page.locator(".dialmenu").wait_for()
        drive.settle(page)
        found = [f"the menu: {line}" for line in findings(page, language)]
    assert not found, f"{language} at {width} px:\n  " + "\n  ".join(found[:40])
