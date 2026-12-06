import "@/test/mockmap";
import { flushPromises } from "@vue/test-utils";
import { afterEach, beforeEach, describe, expect, it, vi, type MockInstance } from "vitest";
import { FakeMap, FakeMarker, resetFakes } from "@/test/fakemap";
import { mountStationMap } from "@/test/stationmap";
import { NOW, ago, station, table } from "@/test/fixtures";
import type { StationRow } from "@/protocol/protocol";

const many = (): Map<string, StationRow> =>
  table(
    ...Array.from({ length: 100 }, (_, n) =>
      station(`OH${n}AA`, { lat: 60 + n / 1000, lon: 24, last_position_at: ago(60) }),
    ),
    station("OH2PU-9", {
      lat: 60.2,
      lon: 24.65,
      last_position_at: ago(100),
      track: [
        [ago(300), 60.19, 24.6],
        [ago(100), 60.2, 24.65],
      ],
    }),
  );

async function mounted(stations: Map<string, StationRow>) {
  const { wrapper } = mountStationMap({
    stations,
    selected: null,
    focus: null,
    home: { lat: 60.17, lon: 24.94 },
    now: NOW,
    dark: false,
    aging: { defaultMin: 0 },
  });
  await flushPromises();
  return wrapper;
}

const tracksSent = () => FakeMap.last().getSource("tracks")?.setData.mock.calls.length ?? 0;

let labels: MockInstance<(name: string, value: string) => void>;

beforeEach(() => {
  resetFakes();
  localStorage.clear();
  labels = vi.spyOn(Element.prototype, "setAttribute");
});
afterEach(() => {
  labels.mockRestore();
  document.body.replaceChildren();
});

const ariaWrites = () => labels.mock.calls.filter(([name]) => name === "aria-label").length;

describe("StationMap on a new packet", () => {
  it("paints only the marker of the station that changed", async () => {
    const rows = many();
    const wrapper = await mounted(rows);
    expect(FakeMarker.live()).toHaveLength(101);
    labels.mockClear();
    const next = new Map(rows);
    next.set("OH5AA", station("OH5AA", { lat: 60.005, lon: 24, last_position_at: ago(1) }));
    await wrapper.setProps({ stations: next });
    expect(ariaWrites()).toBe(1);
  });

  it("paints nothing on a tick that moves no marker's fade", async () => {
    const wrapper = await mounted(many());
    labels.mockClear();
    await wrapper.setProps({ now: NOW + 5000 });
    expect(ariaWrites()).toBe(0);
  });

  it("sends the tracks again only when a track changed", async () => {
    const rows = many();
    const wrapper = await mounted(rows);
    FakeMap.last().fire("style.load");
    const sent = tracksSent();
    const quiet = new Map(rows);
    quiet.set("OH5AA", station("OH5AA", { lat: 60.005, lon: 24, last_position_at: ago(1) }));
    await wrapper.setProps({ stations: quiet });
    expect(tracksSent()).toBe(sent);
    const moved = new Map(quiet);
    moved.set(
      "OH2PU-9",
      station("OH2PU-9", {
        lat: 60.21,
        lon: 24.66,
        last_position_at: ago(1),
        track: [
          [ago(300), 60.19, 24.6],
          [ago(100), 60.2, 24.65],
          [ago(1), 60.21, 24.66],
        ],
      }),
    );
    await wrapper.setProps({ stations: moved });
    expect(tracksSent()).toBe(sent + 1);
  });

  it("puts a dropped own object back where its row says when the move is not taken", async () => {
    const ours = many();
    ours.set("LEADER", station("LEADER", { kind: "object", own: true, lat: 60.3, lon: 25 }));
    const wrapper = await mounted(ours);
    const marker = FakeMarker.live().find((m) => m.element.textContent === "LEADER");
    marker?.dragTo(60.5, 25.5);
    await wrapper.setProps({ now: NOW + 5000 });
    expect(marker?.lngLat).toEqual([25, 60.3]);
  });
});
