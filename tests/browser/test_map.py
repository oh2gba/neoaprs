"""The map: each layer of the Layers box ticks on and off and the box keeps still, aircraft glide, an open
card and its trail outlive a hidden tab, and satellite cards stay inside the map and hold together."""

import json
import math
from collections.abc import Iterator
from typing import Any

import pytest

from tests.browser import drive
from tests.browser.drive import HOME
from tests.browser.test_every_screen import findings

# The rows of the Layers box that draw something near the demo's station whenever they are ticked (the
# tracks and the ALOHA circle draw only once stations have moved or been heard enough).
DRAWN = ("grid", "daynight", "satellites", "aircraft", "ships")
# The style layers of a row of the Layers box, by the start of their ids.
STYLE_LAYERS = {"aircraft": "traffic", "ships": "traffic", "satellites": "satellite"}
NEAR = json.dumps({"lat": HOME[0], "lon": HOME[1], "zoom": 9})
WORLD = json.dumps({"lat": 50, "lon": 20, "zoom": 1.2})
APART_PX = 30  # a mark and the reach of a click (REACH of ui/src/composables/useMapSatellites.ts), with room
STEPS = 40  # the steps of the motion an aircraft is followed for
GLIDES = 0.8  # the share of the steps of its motion in which an aircraft that glides moves
STILL_PX = 0.05  # a step this short is no move
# What the map draws for some layers: each one's visibility and the size of its data
SHOWN = """(layers) => { const m = window.__neoMaps[0];
  return JSON.stringify(m.getStyle().layers.filter(l => layers.some(p => l.id.startsWith(p))).map(l => {
    const source = l.source && m.getSource(l.source); const data = source && source.serialize ? source.serialize().data : null;
    return [l.id, l.layout?.visibility ?? 'visible', typeof data === 'object' && data ? JSON.stringify(data).length : String(data)]; })); }"""
# The aircraft drawn on the map, each with its place on the screen
AIRCRAFT = """() => { const m = window.__neoMaps[0]; const c = m.getCanvas().getBoundingClientRect();
  return m.queryRenderedFeatures({ layers: ['traffic'] }).filter(f => f.properties.layer === 'aircraft')
    .map(f => { const p = m.project(f.geometry.coordinates); return { key: f.properties.key, x: p.x + c.x, y: p.y + c.y }; }); }"""
# A click on a thing of the map through the map's own click, where the thing is drawn at that moment (a moving
# aircraft is gone from a place read a moment before; a card over the map would take a click of the mouse)
CLICK = """([layer, field, value]) => { const m = window.__neoMaps[0];
  const f = m.queryRenderedFeatures({ layers: [layer] }).find(f => f.properties[field] === value);
  const at = f.geometry.coordinates;
  m.fire('click', { point: m.project(at), lngLat: { lng: at[0], lat: at[1] }, originalEvent: new MouseEvent('click') }); }"""
TRAIL = """() => window.__neoMaps[0].querySourceFeatures('traffic-trail').reduce((n, f) =>
  n + (f.geometry.type === 'LineString' ? f.geometry.coordinates.length : f.geometry.type === 'MultiLineString' ? f.geometry.coordinates.flat().length : 0), 0)"""
# Follow one aircraft through the places the page gives the map (each step of its motion, whatever the
# speed of the drawing): each step's length on the screen and the milliseconds since the one before
FOLLOW = """([key, steps]) => new Promise(done => { const m = window.__neoMaps[0]; const source = m.getSource('traffic');
  const set = source.setData.bind(source); let last = null; const out = [];
  source.setData = (data) => { const f = (data.features || []).find(f => f.properties.key === key);
    if (f) { const p = m.project(f.geometry.coordinates); const t = performance.now();
      if (last) out.push([Math.hypot(p.x - last.x, p.y - last.y), t - last.t]);
      last = { x: p.x, y: p.y, t }; if (out.length >= steps) { source.setData = set; done(out); } }
    return set(data); }; })"""


def standing_apart(places: dict[str, list[float]]) -> list[str]:
    """The satellites with no other beside them on a map of the world: a click takes the mark on top."""
    world = 512 * 2**1.2
    at = {
        key: ((lon + 180) % 360 / 360 * world, (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * world)
        for key, (lon, lat) in places.items()
    }
    return sorted(
        key
        for key, (x, y) in at.items()
        if not any(other != key and max(abs(x - at[other][0]), abs(y - at[other][1])) < APART_PX for other in at)
    )


def moving(steps: list[list[float]]) -> float:
    """The share of the steps in which the aircraft moved: a glide moves it at every step, where one that
    jumps from report to report stands still in between (how far a step goes depends on the machine's pace)."""
    return sum(1 for d, _ in steps if d > STILL_PX) / len(steps)


@pytest.fixture(scope="module")
def traffic_demo(tmp_path_factory: pytest.TempPathFactory, browser: Any) -> Iterator[Any]:
    """A daemon whose aircraft and ships come from the made-up traffic."""
    demo = drive.Demo(
        tmp_path_factory.mktemp("browser") / "demo", settings={"map/aircraft": "adsbfi", "map/ships": "fintraffic"}
    )
    demo.prepare()
    try:
        demo.start()
        yield demo
    finally:
        demo.stop()


PICKS = ("data-heard", "data-kind", "data-look")


def open_layers(page: Any) -> None:
    page.locator(".layers-toggle").click()
    page.locator(".layers-box").wait_for()


@pytest.mark.parametrize("width", drive.WIDTHS)
def test_each_layer_ticks_on_and_off_and_nothing_in_the_box_moves(
    browser: Any, traffic_demo: Any, faults: Any, width: int
) -> None:
    found = []
    with drive.opened(browser, traffic_demo.url, faults, width=width, view="map", stored={"mapview": NEAR}) as page:
        open_layers(page)
        rows = page.evaluate(
            "() => [...document.querySelectorAll('.layers-row[data-layer]')].map(r => r.dataset.layer)"
        )
        assert set(DRAWN) <= set(rows), f"the Layers box has {rows}"
        for row in rows:
            tick = page.locator(f".layers-row[data-layer={row}] input")
            prefixes = [STYLE_LAYERS.get(row, row)]
            for _ in range(2):
                before, was = page.evaluate(SHOWN, prefixes), tick.is_checked()
                moved, _came = drive.changes(page, ".layers-box", f".layers-row[data-layer={row}] input", tick.click)
                found += [f"{row}: {c}" for c in moved if c.now is not None]
                stored = page.evaluate("row => localStorage.getItem('NeoAPRS.layer.' + row)", row)
                if stored != ("off" if was else "on"):
                    found.append(f"{row}: ticked {'off' if was else 'on'}, this browser keeps {stored!r}")
                if row in DRAWN:
                    page.wait_for_function(f"([layers, n]) => ({SHOWN})(layers) !== n", arg=[prefixes, before])
        # The choices of what is shown (by radio, by kind) and of the map's look: each way and back
        for pick in PICKS:
            values = page.evaluate(
                f"() => [...document.querySelectorAll('.layers-pick[{pick}]')].map(r => r.getAttribute('{pick}'))"
            )
            for value in values:
                control = f'.layers-pick[{pick}="{value}"] input'
                for _ in range(1 if pick == "data-look" else 2):
                    moved, _came = drive.changes(page, ".layers-box", control, page.locator(control).click)
                    found += [f"{pick}={value}: {c}" for c in moved if c.now is not None]
        page.locator('.layers-pick[data-look="standard"] input').click()
    assert not found, f"at {width} px:\n  " + "\n  ".join(found[:20])


def an_aircraft(page: Any) -> dict[str, Any]:
    page.wait_for_function(f"() => ({AIRCRAFT})().length > 0")
    return dict(page.evaluate(AIRCRAFT)[0])


def test_an_aircraft_glides_between_its_reports(browser: Any, traffic_demo: Any, faults: Any) -> None:
    stored = {"mapview": NEAR, "layer.aircraft": "on"}
    with drive.opened(browser, traffic_demo.url, faults, width=1280, stored=stored) as page:
        key = an_aircraft(page)["key"]
        page.evaluate(
            """key => { const m = window.__neoMaps[0]; const f = m.queryRenderedFeatures({ layers: ['traffic'] })
                .find(f => f.properties.key === key); m.jumpTo({ center: f.geometry.coordinates, zoom: 13 }); }""",
            key,
        )
        page.wait_for_function("() => !window.__neoMaps[0].isMoving() && window.__neoMaps[0].loaded()")
        steps = page.evaluate(FOLLOW, [key, STEPS])
    assert sum(d for d, _ in steps) > 0, f"the aircraft {key} was not seen moving: {steps}"
    assert moving(steps) >= GLIDES, f"the aircraft {key} stood still between its reports: {steps}"


def test_an_open_aircraft_card_and_its_trail_outlive_a_hidden_tab(browser: Any, traffic_demo: Any, faults: Any) -> None:
    """(The tab is hidden as the page is told it is: the headless browser has no window to hide.)"""
    stored = {"mapview": NEAR, "layer.aircraft": "on"}
    card = ".layercard:not(.satcard)"
    with drive.opened(browser, traffic_demo.url, faults, width=1280, stored=stored) as page:
        plane = an_aircraft(page)
        page.evaluate(CLICK, ["traffic", "key", plane["key"]])
        page.locator(card).wait_for()
        title = page.locator(card).get_attribute("data-thing")
        page.wait_for_function(f"() => ({TRAIL})() >= 2")
        points = page.evaluate(TRAIL)
        page.evaluate("window.__neoHide(true)")
        page.wait_for_function("() => window.__neoMaps[0].queryRenderedFeatures({ layers: ['traffic'] }).length === 0")
        page.evaluate("window.__neoHide(false)")
        page.wait_for_function(f"() => ({AIRCRAFT})().length > 0")
        drive.settle(page)
        assert page.locator(card).count() == 1, "the card closed while the tab was hidden"
        assert page.locator(card).get_attribute("data-thing") == title
        page.wait_for_function(f"n => ({TRAIL})() >= n", arg=points)


def test_two_satellite_cards_stay_inside_the_map_and_hold_together(browser: Any, demo: Any, faults: Any) -> None:
    stored = {"mapview": WORLD, "layer.satellites": "on"}
    marks = """() => { const m = window.__neoMaps[0]; const c = m.getCanvas().getBoundingClientRect();
      return m.queryRenderedFeatures({ layers: ['satellites'] }).map(f => { const p = m.project(f.geometry.coordinates);
        return { id: f.properties.id, x: p.x + c.x, y: p.y + c.y }; })
        .filter(p => p.x > c.left + 40 && p.x < c.right - 40 && p.y > c.top + 40 && p.y < c.bottom - 40); }"""
    # Where the satellites are depends on the hour: each is brought into the map's middle before its click
    drawn = """() => Object.fromEntries(window.__neoMaps[0].queryRenderedFeatures({ layers: ['satellites'] })
      .map(f => [f.properties.id, f.geometry.coordinates]))"""
    with drive.opened(browser, demo.url, faults, width=1280, stored=stored) as page:
        page.wait_for_function(f"() => Object.keys(({drawn})()).length >= 2")
        places = page.evaluate(drawn)
        clear = standing_apart(places)[:2]
        assert len(clear) == 2, f"the satellites drawn: {places}"
        for key in clear:
            one = int(key)
            page.evaluate("at => window.__neoMaps[0].jumpTo({ center: at })", places[key])
            page.wait_for_function(f"id => ({marks})().some(m => m.id === id)", arg=one)
            page.evaluate(CLICK, ["satellites", "id", one])
            page.wait_for_function("id => document.querySelector(`.satcard[data-satellite='${id}']`)", arg=one)
            drive.settle(page)
        outside = page.evaluate(
            """() => { const map = document.querySelector('.mapwrap').getBoundingClientRect();
              return [...document.querySelectorAll('.layercard')].map(c => c.getBoundingClientRect())
                .filter(r => r.left < map.left - 1 || r.right > map.right + 1 || r.top < map.top - 1 || r.bottom > map.bottom + 1)
                .map(r => `a card at ${Math.round(r.left)}..${Math.round(r.right)} in the map's ${Math.round(map.left)}..${Math.round(map.right)}`); }"""
        )
        found = outside + findings(page, "en")
    assert not found, "\n  ".join(found[:20])


PHONES = ((390, 844), (360, 740))
# The faults of a phone's sheet of cards as it is now: outside the map, higher than the share of the map it may
# take, a card wider than the sheet, a cross that cannot be reached when its card is scrolled to
SHEET = """() => { const map = document.querySelector('.mapwrap').getBoundingClientRect();
  const sheet = document.querySelector('.cardstack.sheet'); const s = sheet.getBoundingClientRect(); const out = [];
  if (s.left < map.left - 1 || s.right > map.right + 1 || s.bottom > map.bottom + 1) out.push('the sheet is outside the map');
  if (s.top - map.top < 0.4 * map.height - 1) out.push(`the map above the sheet is ${Math.round(s.top - map.top)} px of ${Math.round(map.height)}`);
  if (sheet.scrollWidth > sheet.clientWidth + 1) out.push(`the sheet is ${sheet.scrollWidth} px wide in ${sheet.clientWidth}`);
  for (const card of sheet.querySelectorAll(':scope > .card')) {
    const name = card.querySelector('strong').textContent;
    card.scrollIntoView({ block: 'nearest' });
    const cross = card.querySelector('.card-close').getBoundingClientRect();
    const at = document.elementFromPoint(cross.x + cross.width / 2, cross.y + cross.height / 2);
    if (!at || !at.closest('.card-close') || at.closest('.card') !== card) out.push(`the cross of ${name} is under ${at && at.className}`);
    const r = card.getBoundingClientRect();
    if (r.left < s.left - 1 || r.right > s.right + 1) out.push(`${name} is cut at the sides`); }
  sheet.scrollTop = 0; return out; }"""
# Where each card of the sheet stands in it, by its name
PLACES = """() => { const sheet = document.querySelector('.cardstack.sheet');
  return Object.fromEntries([...sheet.querySelectorAll(':scope > .card')].map(c => [c.querySelector('strong').textContent,
    [c.offsetTop, c.offsetHeight, c.querySelector('.card-close').getBoundingClientRect().top - sheet.getBoundingClientRect().top]])); }"""
SHIPS = """() => window.__neoMaps[0].queryRenderedFeatures({ layers: ['traffic'] }).filter(f => f.properties.layer === 'ships')
  .map(f => f.properties.key)"""


def open_satellite(page: Any, key: str, at: list[float]) -> None:
    one = int(key)
    page.evaluate("at => window.__neoMaps[0].jumpTo({ center: at })", at)
    page.wait_for_function(
        "id => window.__neoMaps[0].queryRenderedFeatures({ layers: ['satellites'] }).some(f => f.properties.id === id)",
        arg=one,
    )
    page.evaluate(CLICK, ["satellites", "id", one])
    page.wait_for_function("id => document.querySelector(`.satcard[data-satellite='${id}']`)", arg=one)
    drive.settle(page)


@pytest.mark.parametrize("size", PHONES, ids=lambda s: f"{s[0]}x{s[1]}")
def test_on_a_phone_a_ships_card_and_five_satellites_stand_in_the_sheet_each_closable_and_the_map_above(
    browser: Any, traffic_demo: Any, faults: Any, size: tuple[int, int]
) -> None:
    width, height = size
    stored = {"mapview": NEAR, "layer.satellites": "on", "layer.ships": "on"}
    drawn = """() => Object.fromEntries(window.__neoMaps[0].queryRenderedFeatures({ layers: ['satellites'] })
      .map(f => [f.properties.id, f.geometry.coordinates]))"""
    found: list[str] = []
    with drive.opened(browser, traffic_demo.url, faults, width=width, height=height, view="map", stored=stored) as page:
        page.wait_for_function(f"() => ({SHIPS})().length > 0")
        page.evaluate(CLICK, ["traffic", "key", page.evaluate(SHIPS)[0]])
        page.locator(".layercard:not(.satcard)").wait_for()
        # a phone's map shows a part of the world: the satellites are gathered from three views of it
        places: dict[str, list[float]] = {}
        # the marks are drawn again each second, so on a slow machine their source is seldom at rest: a view that
        # did not come to rest is read as it is, and the three views are gone through again until five are found
        from playwright.sync_api import TimeoutError as PlaywrightTimeout

        for _ in range(3):
            for lon in (-120, 0, 120):
                page.evaluate("lon => window.__neoMaps[0].jumpTo({ center: [lon, 20], zoom: 1.2 })", lon)
                page.wait_for_function("() => !window.__neoMaps[0].isMoving()")
                try:
                    page.wait_for_function("() => window.__neoMaps[0].isSourceLoaded('satellites')", timeout=10_000)
                except PlaywrightTimeout:
                    pass
                places.update(page.evaluate(drawn))
            if len(standing_apart(places)) >= 5:
                break
        keys = standing_apart(places)[:5]
        assert len(keys) == 5, f"the satellites drawn: {places}"
        for count, key in enumerate(keys, 1):
            open_satellite(page, key, places[key])
            if count in (2, 5):
                assert page.locator(".cardstack.sheet > .card").count() == count + 1
                top = page.evaluate(
                    "() => document.querySelector('.cardstack.sheet > .card[style*=\"order: 1\"]').dataset.satellite"
                )
                if top != key:
                    found.append(f"{count} satellites: the card on top is {top}, not the newest {key}")
                found += [f"{count} satellites: {f}" for f in page.evaluate(SHEET)]
                found += [f"{count} satellites: {f}" for f in findings(page, "en")]
        # the ship's age goes on each second: nothing in the sheet moves for it
        before = page.evaluate(PLACES)
        age = ".layercard:not(.satcard)"
        for _ in range(3):
            text = page.locator(age).inner_text()
            page.wait_for_function("([sel, was]) => document.querySelector(sel).innerText !== was", arg=[age, text])
            now = page.evaluate(PLACES)
            found += [
                f"{name} moved from {before[name]} to {now[name]}" for name in before if now.get(name) != before[name]
            ]
        for key in reversed(keys):
            page.locator(f".satcard[data-satellite='{key}'] .card-close").click()
            page.wait_for_function("id => !document.querySelector(`.satcard[data-satellite='${id}']`)", arg=key)
        page.locator(".layercard .card-close").click()
        page.wait_for_function("() => !document.querySelector('.cardstack')")
        page.evaluate(
            "view => window.__neoMaps[0].jumpTo({ center: [view.lon, view.lat], zoom: view.zoom })", json.loads(NEAR)
        )
    assert not found, f"at {width}x{height}:\n  " + "\n  ".join(found[:20])


# Two made-up stations near ours, one that runs NeoAPRS and one that does not (the wire's `neo`)
TWO_STATIONS = """() => { const s = structuredClone(window.__neoSocket.last.stations); const me = Object.values(s).find((r) => r.is_me);
  for (const [call, d, neo] of [['Q7NEO', 0.02, true], ['Q7OLD', -0.02, false]])
    s[call] = { ...me, call, is_me: false, own: false, neo, lat: me.lat + d, lon: me.lon + 2 * d };
  return s; }"""
# Each marker by its call: whether its mark shows, the mark's place to the symbol, the call's to the symbol,
# and what is under the middle of the symbol
MARKS = """() => Object.fromEntries([...document.querySelectorAll('.stn')].filter((m) => m.checkVisibility()).map((m) => {
  const icon = m.querySelector('.stn-icon').getBoundingClientRect(); const mark = m.querySelector('.stn-neo');
  const box = mark && !mark.hidden ? mark.getBoundingClientRect() : null; const label = m.querySelector('.stn-label').getBoundingClientRect();
  const hit = document.elementFromPoint(icon.left + icon.width / 2, icon.top + icon.height / 2);
  return [m.querySelector('.stn-label').textContent, { shown: box !== null && mark.checkVisibility(),
    corner: box ? [box.right - icon.right, box.bottom - icon.bottom, box.width / icon.width] : null,
    label: [label.left - icon.left, label.top - icon.bottom], target: hit?.closest('.stn') === m }]; }))"""


def test_a_station_that_runs_neoaprs_has_the_mark_at_its_symbol_on_the_map_and_another_none(
    browser: Any, demo: Any, faults: Any
) -> None:
    from tests.browser.test_lists import state

    with drive.opened(browser, demo.url, faults, width=1280, tab="stations") as page:
        page.evaluate(f"() => window.__neoMaps[0].jumpTo({{ center: [{HOME[1]}, {HOME[0]}], zoom: 11 }})")
        state(page, "stations", page.evaluate(TWO_STATIONS))
        drive.settle(page)
        marks = page.evaluate(MARKS)
    neo, old = marks["Q7NEO"], marks["Q7OLD"]
    assert neo["shown"] and not old["shown"], marks
    right, bottom, share = neo["corner"]
    assert 0 <= right <= 5 and 0 <= bottom <= 5 and 0.45 <= share <= 0.55, f"half the symbol, at the lower right: {neo}"
    assert neo["label"] == old["label"], "the call stands where it does without the mark"
    assert neo["target"] and old["target"], "the symbol is the marker's target"
