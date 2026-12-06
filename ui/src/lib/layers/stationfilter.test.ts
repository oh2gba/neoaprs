import { describe, expect, it } from "vitest";
import { INTERNET, shown, type Hidden } from "@/lib/layers/stationfilter";
import { heardBy, station } from "@/test/fixtures";

const TICKS = new Set(["1", "2", INTERNET]);
const hide = (sources: string[] = [], kinds: Hidden["kinds"] = new Set()): Hidden => ({
  sources: new Set(sources),
  kinds,
});

describe("what the map shows", () => {
  it("shows everything while no tick is off", () => {
    expect(shown(station("A", { heard: heardBy([1, 3]) }), hide(), TICKS)).toBe(true);
    expect(shown(station("B", { heard_is: 4 }), hide(), TICKS)).toBe(true);
  });

  it("shows a station when one of its ticked radios heard it, however many others did", () => {
    const row = station("A", { heard: heardBy([1, 3], [2, 1]) });
    expect(shown(row, hide(["1"]), TICKS)).toBe(true);
    expect(shown(row, hide(["2"]), TICKS)).toBe(true);
    expect(shown(row, hide(["1", "2"]), TICKS)).toBe(false);
  });

  it("treats the Internet as a source of its own", () => {
    const row = station("A", { heard: heardBy([1, 1]), heard_is: 2 });
    expect(shown(row, hide(["1"]), TICKS)).toBe(true);
    expect(shown(row, hide(["1", INTERNET]), TICKS)).toBe(false);
    expect(shown(station("B", { heard: {}, heard_is: 1 }), hide([INTERNET]), TICKS)).toBe(false);
    expect(shown(station("C", { heard: heardBy([1, 1]) }), hide([INTERNET]), TICKS)).toBe(true);
  });

  it("needs the kind ticked as well", () => {
    const car = station("A", { heard: heardBy([1, 1]), symbol_code: ">" });
    expect(shown(car, hide([], new Set(["mobile"])), TICKS)).toBe(false);
    expect(shown(car, hide([], new Set(["fixed", "weather", "digis"])), TICKS)).toBe(true);
  });

  it("never hides what has no tick to stand for it, our own, or an object of ours", () => {
    expect(shown(station("A", { heard: heardBy([9, 2]) }), hide(["1", "2", INTERNET]), TICKS)).toBe(true);
    expect(shown(station("B", { heard: {} }), hide(["1", "2", INTERNET]), TICKS)).toBe(true);
    expect(shown(station("ME", { is_me: true, heard: heardBy([1, 1]) }), hide(["1"], new Set(["mobile"])), TICKS)).toBe(
      true,
    );
    expect(shown(station("OBJ", { own: true, kind: "object" }), hide(["1"], new Set(["fixed"])), TICKS)).toBe(true);
  });

  it("sorts an object or an item by its symbol like a station", () => {
    const item = station("ITEM", { kind: "item", symbol_table: "/", symbol_code: "#", heard: heardBy([1, 1]) });
    expect(shown(item, hide([], new Set(["digis"])), TICKS)).toBe(false);
    expect(shown(item, hide([], new Set(["mobile"])), TICKS)).toBe(true);
  });
});
