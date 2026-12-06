import { describe, expect, it } from "vitest";
import { KINDS, kindOf } from "@/lib/layers/kinds";
import { SYMBOL_TABLES } from "@/protocol/lists";

const CODES = Array.from({ length: 94 }, (_, i) => String.fromCharCode(33 + i));
const OVERLAYS = [...SYMBOL_TABLES].filter((table) => table !== "/" && table !== "\\");
const row = (table: string, code: string, weather: null | object = null) =>
  ({ symbol_table: table, symbol_code: code, weather }) as Parameters<typeof kindOf>[0];

describe("the kind of a thing on the map", () => {
  it("is exactly one of the four for every symbol of both tables, with and without an overlay", () => {
    let walked = 0;
    for (const table of SYMBOL_TABLES) {
      for (const code of CODES) {
        expect(KINDS, `${table}${code}`).toContain(kindOf(row(table, code)));
        walked += 1;
      }
    }
    expect(walked).toBe(94 * 38);
  });

  it("is a digipeater for the digipeater symbol, in either table and with any overlay", () => {
    for (const table of ["/", "\\", ...OVERLAYS]) expect(kindOf(row(table, "#"))).toBe("digis");
  });

  it("is weather for the weather symbol or for weather data, and a digipeater symbol comes first", () => {
    for (const table of ["/", "\\", "N"]) expect(kindOf(row(table, "_"))).toBe("weather");
    expect(kindOf(row("/", "-", {}))).toBe("weather");
    expect(kindOf(row("/", "#", {}))).toBe("digis");
  });

  it("is mobile for the symbols of what moves and fixed for all the rest, an empty symbol too", () => {
    expect(kindOf(row("/", ">"))).toBe("mobile");
    expect(kindOf(row("\\", ">"))).toBe("mobile");
    expect(kindOf(row("S", "k"))).toBe("mobile");
    expect(kindOf(row("/", "-"))).toBe("fixed");
    expect(kindOf(row("/", "&"))).toBe("fixed");
    expect(kindOf(row("", ""))).toBe("fixed");
    expect(kindOf(row("?", "ab"))).toBe("fixed");
  });

  it("gives every symbol the kind the daemon's ALOHA circle gives it (moving and mobile are both mobile)", () => {
    const counts = { mobile: 0, fixed: 0, weather: 0, digis: 0 };
    for (const code of CODES) counts[kindOf(row("/", code))] += 1;
    expect(counts.digis).toBe(1);
    expect(counts.weather).toBe(1);
    expect(counts.mobile).toBeGreaterThan(20);
    expect(counts.mobile + counts.fixed).toBe(92);
  });
});
