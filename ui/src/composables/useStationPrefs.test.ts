import { describe, expect, it, vi } from "vitest";
import { shallowReactive } from "vue";
import { useStationPrefs } from "@/composables/useStationPrefs";
import type { Command, StationPref } from "@/protocol/protocol";

function setUp() {
  const prefs = shallowReactive(new Map<string, StationPref>());
  const send = vi.fn((_command: Command) => true);
  return { prefs, send, own: useStationPrefs(prefs, send) };
}

describe("useStationPrefs", () => {
  it("splits what the daemon tells into the paths and the radios a station is Radio only on, leaving out what is null", () => {
    const { prefs, own } = setUp();
    prefs.set("OH2RDG", { path: "WIDE2-1", rf_only: [], alert: null });
    prefs.set("OH2XYZ", { path: "", rf_only: [1], alert: null });
    prefs.set("OH2PU-9", { path: null, rf_only: [], alert: null });
    expect([...own.paths.value]).toEqual([
      ["OH2RDG", "WIDE2-1"],
      ["OH2XYZ", ""],
    ]);
    expect([own.rfOnlyOn("OH2XYZ", 1), own.rfOnlyOn("OH2XYZ", 2), own.rfOnlyOn("OH2RDG", 1)]).toEqual([
      true,
      false,
      false,
    ]);
  });

  it("follows a change", () => {
    const { prefs, own } = setUp();
    expect(own.paths.value.size).toBe(0);
    prefs.set("A", { path: "WIDE1-1", rf_only: [], alert: null });
    expect(own.paths.value.get("A")).toBe("WIDE1-1");
    prefs.delete("A");
    expect(own.paths.value.size).toBe(0);
    prefs.set("B", { path: null, rf_only: [1], alert: null });
    expect(own.rfOnlyOn("B", 1)).toBe(true);
    prefs.set("B", { path: "WIDE2-1", rf_only: [], alert: null });
    expect(own.rfOnlyOn("B", 1)).toBe(false);
  });

  it("keeps the alert of each station that has one and sends a change of it whole", () => {
    const { prefs, send, own } = setUp();
    prefs.set("OH2RDG", { path: "WIDE2-1", rf_only: [], alert: null });
    prefs.set("OH2XYZ", { path: null, rf_only: [], alert: { on_air: true, within_km: 10, direct: false } });
    expect([...own.alerts.value]).toEqual([["OH2XYZ", { on_air: true, within_km: 10, direct: false }]]);
    own.setAlert("OH2XYZ", { on_air: false, within_km: null, direct: true });
    expect(send).toHaveBeenCalledWith({
      cmd: "set_station_alert",
      call: "OH2XYZ",
      on_air: false,
      within_km: null,
      direct: true,
    });
  });

  it("sends the four commands", () => {
    const { send, own } = setUp();
    own.setPath("A", "WIDE1-1");
    own.clearPath("A");
    own.setRfOnly("A", true, 1);
    own.setRfOnly("A", false, 3);
    expect(send.mock.calls.map((c) => c[0])).toEqual([
      { cmd: "set_station_path", call: "A", path: "WIDE1-1" },
      { cmd: "clear_station_path", call: "A" },
      { cmd: "set_station_rf_only", call: "A", on: true, radio: 1 },
      { cmd: "set_station_rf_only", call: "A", on: false, radio: 3 },
    ]);
  });
});
