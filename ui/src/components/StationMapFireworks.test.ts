// Fireworks on the map (lib/layers/fireworks.ts): a burst where a station in view has just been
// heard, with the tick of the Layers box; none at load or when the stations are told whole again, in the replay, outside the view, with the
// tick off or where less motion is asked for; at most FIREWORKS_MAX at once.
import "@/test/mockmap";
import { flushPromises, type VueWrapper } from "@vue/test-utils";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { forgetLayerTicks } from "@/composables/useMapLayers";
import { FIREWORKS_MAX, FIREWORKS_MS, FIREWORKS_SPARKS } from "@/lib/layers/fireworks";
import { cssRule, mediaRule } from "@/test/css";
import { FakeMap, FakeMarker, resetFakes } from "@/test/fakemap";
import { tell, type FakeDaemon } from "@/test/context";
import { mountStationMap } from "@/test/stationmap";
import { NOW, station, table } from "@/test/fixtures";
import type { StationRow } from "@/protocol/protocol";

const IN_VIEW = { lat: 60.2, lon: 24.7 };
const many = (packets: number, count = 3): StationRow[] =>
  Array.from({ length: count }, (_, n) => station(`OH${n}AB`, { lat: 60.1 + n / 1000, lon: 24.5, packets }));

const bursts = () => FakeMarker.live().filter((m) => m.element.classList.contains("firework"));

let wrapper: VueWrapper | null = null;
let daemon: FakeDaemon | null = null;

async function mounted(rows: StationRow[], extra: Record<string, unknown> = {}) {
  const made = mountStationMap({
    stations: table(...rows),
    selected: null,
    focus: null,
    home: { lat: 60.17, lon: 24.94 },
    now: NOW,
    dark: false,
    aging: { defaultMin: 0 },
    ...extra,
  });
  wrapper = made.wrapper;
  daemon = made.daemon;
  await flushPromises();
  FakeMap.last().fire("style.load");
  return made.wrapper;
}

const heard = async (rows: StationRow[]) => {
  await wrapper?.setProps({ stations: table(...rows) });
  await flushPromises();
};

beforeEach(() => {
  resetFakes();
  localStorage.clear();
  forgetLayerTicks();
  localStorage.setItem("NeoAPRS.layer.fireworks", "on");
});
afterEach(() => {
  wrapper?.unmount();
  wrapper = null;
  vi.useRealTimers();
  vi.unstubAllGlobals();
  document.body.replaceChildren();
});

describe("fireworks on the map", () => {
  it("burst once where a station in view has a new packet, centred on it, and not for the rows loaded at start", async () => {
    await mounted([station("OH2RDG", { ...IN_VIEW, packets: 3 }), station("OH2XYZ", { lat: 60.3, lon: 25 })]);
    expect(bursts()).toEqual([]);
    await heard([station("OH2RDG", { ...IN_VIEW, packets: 4 }), station("OH2XYZ", { lat: 60.3, lon: 25 })]);
    expect(bursts().map((m) => m.lngLat)).toEqual([[IN_VIEW.lon, IN_VIEW.lat]]);
    expect(bursts()[0]?.options).toMatchObject({ anchor: "center" });
    expect(bursts()[0]?.element.querySelectorAll(".firework-flash")).toHaveLength(1);
    expect(bursts()[0]?.element.querySelectorAll(".firework-spark")).toHaveLength(FIREWORKS_SPARKS);
    expect(bursts()[0]?.element.getAttribute("aria-hidden")).toBe("true");
  });

  it("burst for a station heard for the first time since the page had the stations", async () => {
    await mounted([station("OH2RDG", { ...IN_VIEW })]);
    await heard([station("OH2RDG", { ...IN_VIEW }), station("OH2NEW", { lat: 60.3, lon: 24.6, packets: 1 })]);
    expect(bursts().map((m) => m.lngLat)).toEqual([[24.6, 60.3]]);
  });

  it("make none when the stations are told whole again (a reconnect), and burst for the next packet", async () => {
    await mounted(many(3));
    await tell(daemon!, { stations: table(...many(7)), stationsTold: 1 });
    await flushPromises();
    expect(bursts()).toEqual([]);
    await heard([station("OH0AB", { lat: 60.1, lon: 24.5, packets: 8 }), ...many(7).slice(1)]);
    expect(bursts().map((m) => m.lngLat)).toEqual([[24.5, 60.1]]);
  });

  it("make none for the first whole telling after an empty start, and burst for the first station heard after it", async () => {
    await mounted([]);
    await tell(daemon!, { stations: table(...many(3)), stationsTold: 1 });
    await flushPromises();
    expect(bursts()).toEqual([]);
    await heard([...many(3), station("OH2NEW", { ...IN_VIEW, packets: 1 })]);
    expect(bursts().map((m) => m.lngLat)).toEqual([[IN_VIEW.lon, IN_VIEW.lat]]);
  });

  it("make none with the tick off, the default", async () => {
    localStorage.clear();
    forgetLayerTicks();
    await mounted(many(3));
    await heard(many(4));
    expect(bursts()).toEqual([]);
  });

  it("make none during the replay", async () => {
    await mounted(many(3), { replay: true });
    await heard(many(4));
    expect(bursts()).toEqual([]);
  });

  it("make none for a station outside the view", async () => {
    await mounted([station("OH6FAR", { lat: 63, lon: 27, packets: 3 })]);
    await heard([station("OH6FAR", { lat: 63, lon: 27, packets: 4 })]);
    expect(bursts()).toEqual([]);
  });

  it("make none where less motion is asked for", async () => {
    vi.stubGlobal("matchMedia", (query: string) => ({ matches: query.includes("reduced-motion"), media: query }));
    await mounted(many(3));
    await heard(many(4));
    expect(bursts()).toEqual([]);
  });

  it("are FIREWORKS_MAX at most on a busy channel, on markers made once, and go by themselves", async () => {
    vi.useFakeTimers({ now: NOW });
    await mounted(many(3, 30));
    await heard(many(4, 30));
    expect(bursts()).toHaveLength(FIREWORKS_MAX);
    await heard(many(5, 30));
    expect(bursts()).toHaveLength(FIREWORKS_MAX);
    expect(FakeMarker.all.filter((m) => m.element.classList.contains("firework"))).toHaveLength(FIREWORKS_MAX);
    vi.advanceTimersByTime(FIREWORKS_MS);
    expect(bursts()).toEqual([]);
  });

  it("play for as long as FIREWORKS_MS, sparks of gold flying out round a white-gold flash in the accent, edged dark, catch no pointer, and are hidden where less motion is asked for", () => {
    for (const part of [".firework-flash", ".firework-spark"])
      expect(cssRule(part)).toMatch(new RegExp(`animation:\\s*firework[\\w-]* ${FIREWORKS_MS / 1000}s`));
    expect(cssRule(".firework-flash")).toMatch(/border:\s*2px solid var\(--accent\)/);
    expect(cssRule(".firework-spark")).toMatch(/var\(--map-spark\)/);
    expect(cssRule(".firework-burst")).toMatch(/drop-shadow\(.*var\(--map-spark-edge\)\)/);
    expect(cssRule(".firework")).toMatch(/pointer-events:\s*none/);
    expect(mediaRule("(prefers-reduced-motion: reduce)", ".firework")).toMatch(/display:\s*none/);
  });
});
