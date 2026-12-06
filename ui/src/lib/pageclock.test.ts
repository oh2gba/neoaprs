import { mount } from "@vue/test-utils";
import { afterEach, describe, expect, it, vi } from "vitest";
import { defineComponent } from "vue";
import { useNow } from "@/composables/useNow";
import { timedOut } from "@/lib/aging";
import { generalWait } from "@/lib/askaround";
import { ageText } from "@/lib/format";
import { keepStationTime, setStationTime, stationNow } from "@/lib/pageclock";
import { NOW, station } from "@/test/fixtures";

const HOUR = 3600_000;
const iso = (ms: number): string => new Date(ms).toISOString();

afterEach(() => {
  setStationTime(Date.now());
  vi.useRealTimers();
});

describe("stationNow", () => {
  it("is the device's clock until a status says otherwise", () => {
    vi.useFakeTimers({ now: NOW });
    setStationTime(NOW);
    expect(stationNow()).toBe(NOW);
  });

  it("follows the station's clock told by the status, whichever way the device is off", () => {
    vi.useFakeTimers({ now: NOW });
    keepStationTime({ started_at: iso(NOW - 2 * HOUR), uptime_sec: 3600 });
    expect(stationNow()).toBe(NOW - HOUR);
    vi.advanceTimersByTime(5000);
    expect(stationNow()).toBe(NOW - HOUR + 5000);
    keepStationTime({ started_at: iso(NOW), uptime_sec: 2 * 3600 });
    expect(stationNow()).toBe(NOW + 5000 + 2 * HOUR - 5000);
  });

  it("does not step back and forth by the second the status rounds away", () => {
    vi.useFakeTimers({ now: NOW });
    setStationTime(NOW);
    keepStationTime({ started_at: iso(NOW - 101_000), uptime_sec: 100 });
    expect(stationNow()).toBe(NOW);
    setStationTime(NOW - HOUR);
    keepStationTime({ started_at: iso(NOW - HOUR - 101_000), uptime_sec: 100 });
    expect(stationNow()).toBe(NOW - HOUR);
  });

  it("ignores a status whose times are no times", () => {
    vi.useFakeTimers({ now: NOW });
    setStationTime(NOW - HOUR);
    keepStationTime({ started_at: "", uptime_sec: 5 });
    expect(stationNow()).toBe(NOW - HOUR);
  });
});

describe("daemon times held against the station's clock on a device an hour ahead", () => {
  it("is the page's now: every age, fade, timeout and wait of the page holds against it", () => {
    vi.useFakeTimers({ now: NOW });
    keepStationTime({ started_at: iso(NOW - HOUR - 60_000), uptime_sec: 60 });
    let now = { value: 0 };
    mount(defineComponent({ setup: () => ((now = useNow()), () => null) }));
    expect(now.value).toBe(NOW - HOUR);
    vi.advanceTimersByTime(5000);
    expect(now.value).toBe(NOW - HOUR + 5000);
  });

  it("keeps a station heard 2.5 h ago on the map with Stations hours 3", () => {
    vi.useFakeTimers({ now: NOW });
    keepStationTime({ started_at: iso(NOW - HOUR - 60_000), uptime_sec: 60 });
    const heard = iso(stationNow() - 2.5 * HOUR);
    const row = station("OH2ABC", { lat: 60, lon: 24, last_position_at: heard, last_heard: heard });
    expect(timedOut({ defaultMin: 180 }, row, stationNow())).toBe(false);
    expect(ageText(heard, stationNow())).toBe(ageText(iso(NOW - 2.5 * HOUR), NOW));
  });

  it("lets Who is around be asked a minute after the station sent it", () => {
    vi.useFakeTimers({ now: NOW });
    keepStationTime({ started_at: iso(NOW - HOUR - 60_000), uptime_sec: 60 });
    const state = { by_radio: [{ kind: "aprs" as const, radio: 1, at: iso(stationNow() - 61_000) }], asked: [] };
    expect(generalWait(state as never, "aprs", [1], stationNow())).toBe(0);
  });
});
