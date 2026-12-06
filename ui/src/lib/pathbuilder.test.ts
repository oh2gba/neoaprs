import { describe, expect, it } from "vitest";
import { firstHops, hopsOf, nextHops, pathOf, reversedRoute, stationStart, stationText } from "@/lib/pathbuilder";
import type { StationRow } from "@/protocol/protocol";
import { NOW, ago, station } from "@/test/fixtures";

/** A station with no known route except what a test gives. */
const quiet = (call: string, extra: Partial<StationRow> = {}): StationRow =>
  station(call, { heard_via: [], last_route: "", best_route: "", route_marks: [], suggested_path: null, ...extra });
const digi = (call: string, extra: Partial<StationRow> = {}): StationRow =>
  quiet(call, { symbol_table: "/", symbol_code: "#", ...extra });
const mark = (hops: string[]): StationRow["route_marks"][number] => ({
  kind: "rf",
  hops,
  gate: "",
  at: ago(60),
  lat: null,
  lon: null,
});

describe("a path as the builder holds it", () => {
  it("is its hops, and none for DIRECT and for an empty field", () => {
    expect(hopsOf("oh2rdk-7, OH2RCH-2")).toEqual(["OH2RDK-7", "OH2RCH-2"]);
    expect(hopsOf("DIRECT")).toEqual([]);
    expect(hopsOf("")).toEqual([]);
  });

  it("goes to the field as calls separated by commas, DIRECT for none", () => {
    expect(pathOf(["OH2RDK-7", "OH2RCH-2"])).toBe("OH2RDK-7,OH2RCH-2");
    expect(pathOf([])).toBe("DIRECT");
  });
});

describe("the first hop", () => {
  it("is a digipeater we hear direct, the one that repeated the most for us first, then the one heard direct last", () => {
    const rows = [
      quiet("OH2A", { heard_via: [["OH2RCH-2", 30]] }),
      quiet("OH2B", {
        heard_via: [
          ["OH2RDK-7", 4],
          ["?", 9],
        ],
      }),
      digi("OH2RDG", { heard_direct: 2, last_direct_at: ago(60), distance_km: 16 }),
      digi("OH2RCH-2", { heard_direct: 5, last_direct_at: ago(600), distance_km: 14 }),
      digi("OH2FAR", { heard_direct: 0, last_direct_at: null }),
    ];
    expect(firstHops(rows)).toEqual([
      { call: "OH2RCH-2", count: 30, at: ago(600), km: 14 },
      { call: "OH2RDK-7", count: 4, at: null, km: null },
      { call: "OH2RDG", count: 0, at: ago(60), km: 16 },
    ]);
  });
});

describe("a hop after another", () => {
  const rows = [
    quiet("OH2A", { best_route: "via OH2RDK-7 → OH2RCH-2", last_route: "via OH2RDK-7 → OH2RCH-2" }),
    quiet("OH2B", { route_marks: [mark(["OH2RCH-2", "OH2RDK-7"]), mark(["OH2RCH-3", "OH2RDK-7"])] }),
    quiet("OH2C", { best_route: "via OH7JHF-1 (internet) → OH2RCH-3 → OH2RDK-7" }),
    quiet("OH2D", { last_route: "via ? → OH2RDK-7" }),
    digi("OH2RCH-2", { distance_km: 14 }),
    quiet("OH2GBA", { is_me: true, best_route: "via OH2GBA → OH2RDK-7" }),
  ];

  it("is a digipeater seen next to it in the routes, either way round, counted once for each station", () => {
    expect(nextHops(rows, "OH2RDK-7", ["OH2RDK-7"])).toEqual([
      { call: "OH2RCH-2", count: 2, at: null, km: 14 },
      { call: "OH2RCH-3", count: 2, at: null, km: null },
    ]);
  });

  it("leaves out the hops already in the path", () => {
    expect(nextHops(rows, "OH2RCH-2", ["OH2RDK-7", "OH2RCH-2"])).toEqual([]);
  });
});

describe("as its packets come", () => {
  it("is the station's best route turned round, none for one heard direct, and nothing for one with no route", () => {
    const rows = new Map([
      ["OH2DPN", quiet("OH2DPN", { suggested_path: "OH2RDK-7,OH2RCH-2" })],
      ["OH2NEAR", quiet("OH2NEAR", { suggested_path: "" })],
      ["OH2NONE", quiet("OH2NONE")],
    ]);
    expect(reversedRoute(rows, "OH2DPN")).toEqual(["OH2RDK-7", "OH2RCH-2"]);
    expect(reversedRoute(rows, "OH2NEAR")).toEqual([]);
    expect(reversedRoute(rows, "OH2NONE")).toBeNull();
    expect(reversedRoute(rows, "OH2GONE")).toBeNull();
  });
});

describe("a station's field as the builder holds it", () => {
  it("starts from the hops with RFONLY last, and at Default for an empty field, DEFAULT or RFONLY alone", () => {
    expect(stationStart("")).toEqual({ hops: [], isDefault: true });
    expect(stationStart("DEFAULT,RFONLY")).toEqual({ hops: ["RFONLY"], isDefault: true });
    expect(stationStart("DIRECT")).toEqual({ hops: [], isDefault: false });
    expect(stationStart("DIRECT,RFONLY")).toEqual({ hops: ["RFONLY"], isDefault: false });
    expect(stationStart("OH2RCH-2,WIDE2-1,RFONLY")).toEqual({
      hops: ["OH2RCH-2", "WIDE2-1", "RFONLY"],
      isDefault: false,
    });
  });

  it("is written back with DEFAULT,RFONLY for Default with the tick, DIRECT for no hop", () => {
    expect(stationText([], true)).toBe("");
    expect(stationText(["WIDE2-2", "RFONLY"], true)).toBe("DEFAULT,RFONLY");
    expect(stationText([], false)).toBe("DIRECT");
    expect(stationText(["RFONLY"], false)).toBe("DIRECT,RFONLY");
    expect(stationText(["OH2RCH-2", "RFONLY"], false)).toBe("OH2RCH-2,RFONLY");
  });
});

describe("the digipeaters of a radio", () => {
  const heardOn = (radio: number, minutes: number): StationRow["heard"] => ({
    [String(radio)]: { count: 4, last_at: ago(minutes * 60) },
  });

  it("are those that radio heard, those of the last hour first", () => {
    const rows = [
      digi("OH2OLD-1", { heard: heardOn(3, 300), heard_via: [] }),
      digi("OH2NEW-2", { heard: heardOn(3, 10) }),
      digi("OH2OTH-3", { heard: heardOn(4, 5) }),
      quiet("OH2DPN", { heard_via: [["OH2OLD-1", 20]] }),
    ];
    expect(firstHops(rows, 3, NOW).map((choice) => choice.call)).toEqual(["OH2NEW-2", "OH2OLD-1"]);
    expect(firstHops(rows, 4, NOW).map((choice) => choice.call)).toEqual(["OH2OTH-3"]);
  });

  it("offer after a named one only those the radio heard", () => {
    const rows = [
      digi("OH2RCH-2", { heard: heardOn(3, 10) }),
      digi("OH2RDK-7", { heard: heardOn(3, 10) }),
      digi("OH2FAR-1", { heard: heardOn(4, 10) }),
      quiet("OH2DPN", {
        best_route: "via OH2RCH-2 → OH2RDK-7",
        route_marks: [mark(["OH2RCH-2", "OH2FAR-1"]), mark(["OH2RCH-2", "OH2RDK-7"])],
      }),
    ];
    expect(nextHops(rows, "OH2RCH-2", ["OH2RCH-2"], 3).map((choice) => choice.call)).toEqual(["OH2RDK-7"]);
    expect(
      nextHops(rows, "OH2RCH-2", ["OH2RCH-2"])
        .map((choice) => choice.call)
        .sort(),
    ).toEqual(["OH2FAR-1", "OH2RDK-7"]);
  });
});
