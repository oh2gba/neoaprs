import { afterEach, describe, expect, it, vi } from "vitest";
import type { Map as MapLibreMap, Marker } from "maplibre-gl";
import {
  FIREWORKS_MAX,
  FIREWORKS_MS,
  FIREWORKS_SPARKS,
  Fireworks,
  freshCalls,
  inView,
  seedCounts,
} from "@/lib/layers/fireworks";
import { station } from "@/test/fixtures";

const view = (west: number, south: number, east: number, north: number) => ({
  getBounds: () => ({ getWest: () => west, getSouth: () => south, getEast: () => east, getNorth: () => north }),
});

afterEach(() => vi.useRealTimers());

describe("the packets just heard", () => {
  it("are none at a whole telling, then the stations whose count rose and the stations new since", () => {
    const counts = new Map<string, number>([["GONE", 1]]);
    seedCounts(counts, [station("A", { packets: 3 }), station("B", { packets: 1 })]);
    expect([...counts]).toEqual([
      ["A", 3],
      ["B", 1],
    ]);
    expect(freshCalls(counts, [station("A", { packets: 3 }), station("B", { packets: 2 })])).toEqual(["B"]);
    expect(freshCalls(counts, [station("A", { packets: 3 }), station("B", { packets: 2 }), station("C")])).toEqual([
      "C",
    ]);
  });

  it("count the first station of an empty list as new", () => {
    const counts = new Map<string, number>();
    seedCounts(counts, []);
    expect(freshCalls(counts, [station("A", { packets: 1 })])).toEqual(["A"]);
  });

  it("forget a station that is gone, so that it is new when it is heard again", () => {
    const counts = new Map<string, number>();
    freshCalls(counts, [station("A", { packets: 5 }), station("B")]);
    freshCalls(counts, [station("B")]);
    expect(counts.has("A")).toBe(false);
    expect(freshCalls(counts, [station("A", { packets: 1 }), station("B")])).toEqual(["A"]);
  });
});

describe("the view", () => {
  it("holds a place inside it, across the line of 180 degrees too", () => {
    expect(inView(view(24, 60, 25, 61), 60.5, 24.5)).toBe(true);
    expect(inView(view(24, 60, 25, 61), 61.5, 24.5)).toBe(false);
    expect(inView(view(24, 60, 25, 61), 60.5, 26)).toBe(false);
    expect(inView(view(170, -20, 190, 0), -10, -175)).toBe(true);
  });
});

describe("the bursts", () => {
  const made: { element: HTMLElement; on: boolean }[] = [];
  const marker = (element: HTMLElement): Marker => {
    const one = { element, on: false };
    made.push(one);
    const fake = {
      setLngLat: () => fake,
      addTo: () => ((one.on = true), fake),
      remove: () => ((one.on = false), fake),
    };
    return fake as unknown as Marker;
  };
  const map = {} as MapLibreMap;

  it("are FIREWORKS_MAX at most, the oldest giving way, each a new burst of sparks, and end by themselves", () => {
    vi.useFakeTimers();
    made.length = 0;
    const fireworks = new Fireworks(marker);
    for (let n = 0; n < FIREWORKS_MAX + 5; n++) fireworks.play(map, 60, 24);
    expect(fireworks.playing).toBe(FIREWORKS_MAX);
    expect(made).toHaveLength(FIREWORKS_MAX);
    expect(
      made.every((one) => one.on && one.element.querySelectorAll(".firework-spark").length === FIREWORKS_SPARKS),
    ).toBe(true);
    vi.advanceTimersByTime(FIREWORKS_MS - 1);
    expect(fireworks.playing).toBe(FIREWORKS_MAX);
    vi.advanceTimersByTime(1);
    expect(fireworks.playing).toBe(0);
    expect(made.some((one) => one.on || one.element.childElementCount > 0)).toBe(false);
    fireworks.play(map, 60, 24);
    expect(made).toHaveLength(FIREWORKS_MAX);
  });

  it("all end with clear", () => {
    const fireworks = new Fireworks(marker);
    fireworks.play(map, 60, 24);
    fireworks.play(map, 61, 25);
    fireworks.clear();
    expect(fireworks.playing).toBe(0);
  });
});
