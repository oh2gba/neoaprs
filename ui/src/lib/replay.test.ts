import { describe, expect, it } from "vitest";
import {
  placesAt,
  REPLAY_SPANS,
  replayClock,
  replayData,
  spanLabel,
  trailAt,
  trailLines,
  trailMinutes,
} from "@/lib/replay";
import { setLocale } from "@/i18n";
import type { PositionHistoryMessage } from "@/protocol/protocol";

const START = "2026-10-21T09:00:00Z";
const T0 = Date.parse(START);
const MIN = 60_000;
const at = (minutes: number): string => new Date(T0 + minutes * MIN).toISOString().replace(".000", "");

/**
 * A span of three hours: a car that drives (positions 2 min apart, then an hour's gap), a
 * digipeater heard once, and a station with no position (not drawn).
 */
function message(): PositionHistoryMessage {
  return {
    type: "position_history",
    hours: 3,
    start: START,
    end: at(180),
    stations: {
      "OH2RDG-9": [
        [at(10), 60.0, 25.0],
        [at(12), 60.02, 25.0],
        [at(14), 60.04, 25.02],
        [at(74), 60.1, 25.1],
        [at(76), 60.12, 25.1],
      ],
      "OH2RCH-2": [[at(30), 60.3, 24.7]],
      EMPTY: [],
    },
  };
}

describe("the replay's data", () => {
  it("has the span's start and end and the tracks with their times as numbers, the empty ones left out", () => {
    const data = replayData(message());
    expect([data.start, data.end, data.hours]).toEqual([T0, T0 + 3 * 60 * MIN, 3]);
    expect(data.tracks.map((track) => track.call)).toEqual(["OH2RDG-9", "OH2RCH-2"]);
    expect(data.tracks[0]?.points[1]).toEqual([T0 + 12 * MIN, 60.02, 25.0]);
  });

  it("begins where the daemon says, later than the span when its log does not reach back that far", () => {
    const data = replayData({ ...message(), hours: 168, start: at(0), end: at(180) });
    expect([data.start, data.end, data.hours]).toEqual([T0, T0 + 180 * MIN, 168]);
  });
});

describe("the spans of the bar", () => {
  it("are the hours of On map for, then 2, 3 and 7 days, said in days", () => {
    expect(REPLAY_SPANS).toEqual([1, 3, 6, 12, 24, 48, 72, 168]);
    expect(REPLAY_SPANS.map(spanLabel)).toEqual(["1 h", "3 h", "6 h", "12 h", "24 h", "2 days", "3 days", "7 days"]);
    setLocale("de");
    expect([spanLabel(3), spanLabel(168)]).toEqual(["3 Std.", "7 Tage"]);
    setLocale("en");
  });
});

describe("where the stations are", () => {
  const data = replayData(message());
  const place = (minutes: number) =>
    Object.fromEntries(placesAt(data, T0 + minutes * MIN).map(([call, lat, lon]) => [call, [lat, lon]]));

  it("shows a station from its first position on, and none before", () => {
    expect(place(5)).toEqual({});
    expect(place(10)).toEqual({ "OH2RDG-9": [60.0, 25.0] });
    expect(Object.keys(place(30))).toEqual(["OH2RDG-9", "OH2RCH-2"]);
  });

  it("moves a station along the line between two positions near in time", () => {
    const [lat, lon] = place(13)["OH2RDG-9"] ?? [];
    expect(lat).toBeCloseTo(60.03, 6);
    expect(lon).toBeCloseTo(25.01, 6);
  });

  it("keeps a station where it was across a long gap, then at its last position to the end", () => {
    expect(place(40)["OH2RDG-9"]).toEqual([60.04, 25.02]);
    expect(place(74)["OH2RDG-9"]).toEqual([60.1, 25.1]);
    expect(place(179)["OH2RDG-9"]).toEqual([60.12, 25.1]);
    expect(place(179)["OH2RCH-2"]).toEqual([60.3, 24.7]);
  });

  it("has the trail up to the time, ending where the station is", () => {
    const car = data.tracks[0];
    if (!car) throw new Error("no track");
    expect(trailAt(car, T0 + 5 * MIN)).toEqual([]);
    const trail = trailAt(car, T0 + 13 * MIN);
    expect(trail.map(([t]) => (t - T0) / MIN)).toEqual([10, 12, 13]);
    // Waiting where it was.
    expect(trailAt(car, T0 + 40 * MIN).map(([t]) => (t - T0) / MIN)).toEqual([10, 12, 14]);
    expect(trailAt(car, T0 + 100 * MIN).map(([t]) => (t - T0) / MIN)).toEqual([10, 12, 14, 74, 76]);
  });
});

describe("the trails' lines", () => {
  it("fade behind the station over a quarter of the span, the newest stretch whole", () => {
    expect(trailMinutes(3)).toBe(45);
    const lines = trailLines(replayData(message()), T0 + 75 * MIN);
    const car = lines.features.filter((f) => f.properties.call === "OH2RDG-9");
    // The drive of an hour ago is faint and joined as one line; the last minute is whole.
    expect(car.map((f) => f.properties.opacity)).toEqual([0.15, 1]);
    expect(car[0]?.geometry.coordinates).toHaveLength(4);
    expect(car.flatMap((f) => f.geometry.coordinates).at(-1)).toEqual([25.1, 60.11]);
    // One position: no line.
    expect(lines.features.some((f) => f.properties.call === "OH2RCH-2")).toBe(false);
  });

  it("are none before anyone is heard", () => {
    expect(trailLines(replayData(message()), T0).features).toEqual([]);
  });
});

describe("the clock of the bar", () => {
  it("is the time of day, with the date when the span crosses midnight", () => {
    const t = Date.parse("2026-10-21T09:05:07+03:00");
    const sameDay = [Date.parse("2026-10-21T06:00:00+03:00"), Date.parse("2026-10-21T12:00:00+03:00")] as const;
    const twoDays = [Date.parse("2026-10-20T22:00:00+03:00"), Date.parse("2026-10-21T22:00:00+03:00")] as const;
    expect(replayClock(t, ...sameDay)).toBe("09:05:07");
    expect(replayClock(t, ...twoDays)).toBe("10-21 09:05:07");
  });
});

describe("across the date line", () => {
  it("glides the short way and keeps the longitude in range", () => {
    const data = replayData({
      type: "position_history",
      hours: 1,
      start: START,
      end: at(60),
      stations: {
        FJ: [
          [at(0), -17, 179.9],
          [at(10), -17, -179.9],
        ],
      },
    });
    const [, , lon] = placesAt(data, T0 + 2.5 * MIN)[0] ?? [];
    expect(lon).toBeCloseTo(179.95, 6);
    const [, , middle] = placesAt(data, T0 + 5 * MIN)[0] ?? [];
    expect(Math.abs(middle ?? 0)).toBeCloseTo(180, 6);
  });
});
