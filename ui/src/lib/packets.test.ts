import { describe, expect, it } from "vitest";
import { filterPackets, oldestFirst } from "@/lib/packets";
import { packet } from "@/test/fixtures";

describe("packets", () => {
  const rows = [
    packet(1, { source: "OH2RDG" }),
    packet(3, {
      source: "OH2PU-9",
      kind: "status",
      decoded: { type: "status", text: "status text", timestamp: null, locator: null, frequency: null },
    }),
    packet(2, { direction: "out", source: "OH2GBA" }),
  ];

  it("lists the highest id last", () => {
    expect(oldestFirst(rows).map((r) => r.id)).toEqual([1, 2, 3]);
    expect(oldestFirst(new Map(rows.map((r) => [String(r.id), r])).values()).map((r) => r.id)).toEqual([1, 2, 3]);
  });
  it("filters by the line, the summary, the source or the kind", () => {
    expect(filterPackets(rows, "").length).toBe(3);
    expect(filterPackets(rows, "oh2pu").map((r) => r.id)).toEqual([3]);
    expect(filterPackets(rows, "STATUS").map((r) => r.id)).toEqual([3]);
    expect(filterPackets(rows, "out").map((r) => r.id)).toEqual([2]);
    expect(filterPackets(rows, "zzz")).toEqual([]);
  });
});
