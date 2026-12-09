import { describe, expect, it, vi } from "vitest";
import { nextTick, ref, shallowRef } from "vue";
import type { Toast } from "@/composables/useDaemon";
import type { Connection } from "@/lib/hub";
import { ANSWER_MS } from "@/composables/useInFlight";
import { useSetupGuide } from "@/composables/useSetupGuide";
import type { Command, ConfigValues, PortsMessage, SavedMessage } from "@/protocol/protocol";
import { configValues, toastOf } from "@/test/fixtures";

const fresh = (extra: Record<string, string> = {}) =>
  configValues({
    "beacon/interval_min": "0",
    "station/call": "",
    "station/lat": "",
    "station/lon": "",
    "serial/baud": "",
    "serial/port": "",
    ...extra,
  });

function setUp(initial: ConfigValues | null = fresh()) {
  const config = ref<ConfigValues | null>(initial);
  const lastError = ref<Toast | null>(null);
  const portList = ref<PortsMessage | null>(null);
  const sent: Command[] = [];
  const send = vi.fn((command: Command) => (sent.push(command), true));
  // The commands are read without the number of a save; `told` answers the one out with `saved`.
  const saved = shallowRef<SavedMessage | null>(null);
  let out: number | null = null;
  const numbered = (command: Command): boolean => {
    if (command.cmd !== "set_config" || command.id === undefined) return send(command);
    out = command.id;
    return send({ cmd: command.cmd, values: command.values });
  };
  const guide = useSetupGuide(config, lastError, numbered, null, undefined, saved);
  /** The daemon sends the settings again, as after a save, and then `saved` (unless `answer` is false). */
  const told = async (extra: Record<string, string> = {}, answer = true) => {
    const now = config.value ?? fresh();
    config.value = {
      ...configValues({ ...now.values, ...extra }),
      defaults: now.defaults,
      radio_defaults: now.radio_defaults,
      urls: now.urls,
      https: now.https,
    };
    await nextTick();
    if (answer && out !== null) saved.value = { type: "saved", id: out };
    await nextTick();
  };
  const fail = async (
    text: string,
    code = "other",
    params: Record<string, string | number> = {},
    id: number | null = null,
  ) => {
    lastError.value = { ...toastOf(text, code, params, (lastError.value?.n ?? 0) + 1), ...(id === null ? {} : { id }) };
    await nextTick();
  };
  const outId = (): number | null => out;
  /** The first four steps answered. */
  const fill = (extra: Record<string, string> = {}) => {
    guide.edit("call", extra.call ?? "oh2abc");
    guide.edit("lat", "60.17");
    guide.edit("lon", "24.94");
  };
  return { guide, config, lastError, portList, sent, send, saved, told, fail, fill, outId };
}
const setConfigs = (sent: Command[]) => sent.filter((c) => c.cmd === "set_config");

describe("useSetupGuide: the steps", () => {
  it("starts closed on the first step, with the daemon's settings as the answers", () => {
    const { guide } = setUp();
    expect(guide.open).toBe(false);
    expect(guide.step).toBe(0);
    // The Radio step has no answers: it is live.
    expect(guide.fields).toEqual({ call: "", lat: "", lon: "", symbol: "/-", server: "true" });
    expect(guide.valid).toEqual([false, false, true, true]);
  });

  it("checks the call as it is typed and does not go on from a wrong one", () => {
    const { guide } = setUp();
    guide.edit("call", "n0call");
    expect(guide.problems.call).toBe("N0CALL is not a call");
    guide.next();
    expect(guide.step).toBe(0);
    guide.edit("call", "oh2abc-99");
    expect(guide.problems.call).toBe("Not a call");
    guide.edit("call", "oh2abc-9");
    expect(guide.problems.call).toBeUndefined();
    guide.next();
    expect(guide.step).toBe(1);
  });

  it("checks the position, and needs both numbers", () => {
    const { guide } = setUp();
    guide.edit("call", "oh2abc");
    guide.next();
    guide.edit("lat", "95");
    guide.edit("lon", "24.94");
    expect(guide.problems.lat).toBe("Between -90 and 90");
    guide.next();
    expect(guide.step).toBe(1);
    guide.edit("lat", "60.17");
    guide.edit("lon", "");
    guide.next();
    expect(guide.step).toBe(1);
    guide.edit("lon", "24,94");
    guide.next();
    expect(guide.step).toBe(2);
  });

  it("takes a place from the map: five decimals, the longitude within -180 to 180, the marker where it is", () => {
    const { guide } = setUp();
    guide.place(60.1699999, 24.9400001);
    expect(guide.fields).toMatchObject({ lat: "60.17", lon: "24.94" });
    expect(guide.pin).toEqual({ lat: 60.17, lon: 24.94 });
    guide.place(-33.123456789, 190.5);
    expect(guide.fields).toMatchObject({ lat: "-33.12346", lon: "-169.5" });
    guide.place(10, -190);
    expect(guide.fields.lon).toBe("170");
  });

  it("asks the map for a click on the position step only, while open", () => {
    const { guide } = setUp();
    expect(guide.picking).toBe(false);
    guide.show();
    expect(guide.picking).toBe(false);
    guide.edit("call", "oh2abc");
    guide.next();
    expect(guide.step).toBe(1);
    expect(guide.picking).toBe(true);
    guide.close();
    expect(guide.picking).toBe(false);
  });

  it("checks the symbol, and has no answers of the radio: what the Radio step needs is its radios' (SetupGuide.vue, lib/setup.ts radioReady)", () => {
    const { guide, fill } = setUp();
    fill();
    guide.go(2);
    guide.edit("symbol", "a-");
    expect(guide.problems.symbol).toBe("Table: / \\ 0-9 A-Z");
    expect(guide.valid[2]).toBe(false);
    expect(guide.step).toBe(2);
    guide.go(3);
    expect(guide.step).toBe(2);
    guide.edit("symbol", "\\k");
    guide.go(3);
    expect(guide.step).toBe(3);
    expect(guide.valid[3]).toBe(true);
    expect(guide.problems).toEqual({});
  });

  it("goes back freely, goes forward only over steps that have what they need, and remembers the answers", () => {
    const { guide, fill } = setUp();
    guide.go(3);
    expect(guide.step).toBe(0);
    fill();
    guide.go(3);
    expect(guide.step).toBe(3);
    guide.edit("symbol", "/>");
    guide.back();
    guide.back();
    expect(guide.step).toBe(1);
    guide.go(0);
    guide.edit("call", "");
    guide.go(2);
    expect(guide.step).toBe(0);
    guide.edit("call", "oh2abc");
    guide.go(3);
    expect(guide.fields.symbol).toBe("/>");
  });

  it("keeps the answers when it is closed and opened again", () => {
    const { guide, fill } = setUp();
    guide.show();
    fill();
    guide.next();
    guide.next();
    guide.close();
    expect(guide.open).toBe(false);
    guide.show();
    expect(guide.step).toBe(2);
    expect(guide.fields.call).toBe("oh2abc");
  });
});

// The Radio step's boxes are the Settings tab's: they list the ports and sound cards of every type
// of radio, so the guide asks for them each time the step shows, whatever the radios' types.
describe("useSetupGuide: the radio", () => {
  it("asks for the ports and the sound cards each time the Radio step comes on the screen, so that a radio plugged in meanwhile is listed", async () => {
    const { guide, sent, fill } = setUp(fresh({ "tnc/profile": "kiss-tcp" }));
    guide.show();
    fill();
    guide.go(3);
    await nextTick();
    expect(sent.filter((c) => c.cmd === "list_ports")).toEqual([{ cmd: "list_ports" }]);
    guide.go(2);
    await nextTick();
    expect(sent.filter((c) => c.cmd === "list_ports")).toHaveLength(1);
    guide.go(3);
    await nextTick();
    expect(sent.filter((c) => c.cmd === "list_ports")).toHaveLength(2);
  });

  it("does not ask while the guide is closed or on another step", async () => {
    const { guide, sent, fill } = setUp();
    fill();
    guide.go(3);
    await nextTick();
    expect(sent).toEqual([]);
    guide.show();
    await nextTick();
    expect(sent).toEqual([{ cmd: "list_ports" }]); // open on the radio step
    guide.go(1);
    await nextTick();
    expect(sent).toEqual([{ cmd: "list_ports" }]);
  });
});

describe("useSetupGuide: Finish", () => {
  it("sends one set_config with exactly the keys that changed, and closes when the daemon tells the settings", async () => {
    const { guide, sent, told, fill } = setUp();
    guide.show();
    fill();
    guide.edit("symbol", "/>");
    guide.go(3);
    expect(guide.changes).toEqual({
      "station/call": "OH2ABC",
      "station/lat": "60.17",
      "station/lon": "24.94",
      "station/symbol_code": ">",
      "beacon/interval_min": "30",
    });
    guide.next();
    expect(setConfigs(sent)).toEqual([{ cmd: "set_config", values: guide.changes }]);
    expect(sent.filter((c) => c.cmd !== "list_ports")).toHaveLength(1);
    expect(guide.saving).toBe(true);
    expect(guide.open).toBe(true);
    await told({ "station/call": "OH2ABC", "station/lat": "60.17" });
    expect(guide.saving).toBe(false);
    expect(guide.open).toBe(false);
    expect(guide.step).toBe(0);
    expect(setConfigs(sent)).toHaveLength(1);
  });

  it("sends only the changed keys: a fresh install that keeps the defaults sends the call and the position", () => {
    const { guide, sent, fill } = setUp();
    guide.show();
    fill();
    guide.go(3);
    guide.next();
    expect(setConfigs(sent)).toEqual([
      {
        cmd: "set_config",
        values: {
          "station/call": "OH2ABC",
          "station/lat": "60.17",
          "station/lon": "24.94",
          "beacon/interval_min": "30",
        },
      },
    ]);
  });

  it("sends nothing when nothing changed, and closes", () => {
    const { guide, sent } = setUp(configValues());
    guide.show();
    guide.go(3);
    expect(guide.step).toBe(3);
    guide.next();
    expect(sent).toEqual([]);
    expect(guide.open).toBe(false);
  });

  it("sends nothing of the radios, whatever their settings: the Radio step saved them as they were changed (plan section 6: the call, the place, the symbol and the beacon still go at Finish)", () => {
    const { guide, sent, fill } = setUp(
      fresh({ "serial/port": "/dev/ttyUSB0", "tnc/profile": "kiss-tcp", "fm/enabled": "false", "hf/enabled": "true" }),
    );
    guide.show();
    fill();
    guide.go(3);
    guide.next();
    expect(setConfigs(sent)).toEqual([
      {
        cmd: "set_config",
        values: {
          "station/call": "OH2ABC",
          "station/lat": "60.17",
          "station/lon": "24.94",
          "beacon/interval_min": "30",
        },
      },
    ]);
  });

  it("does not send twice while the daemon has not answered", () => {
    const { guide, sent, fill } = setUp();
    guide.show();
    fill();
    guide.go(3);
    guide.next();
    guide.finish();
    guide.next();
    expect(setConfigs(sent)).toHaveLength(1);
  });

  it("will not finish with a step that is not right: it goes to the first such step", () => {
    const { guide, sent, fill } = setUp();
    fill();
    guide.go(3);
    guide.edit("call", "n0call");
    guide.finish();
    expect(sent).toEqual([]);
    expect(guide.step).toBe(0);
  });

  it("shows the daemon's complaint under the field it names, goes to its step, and sends again when it is put right", async () => {
    const { guide, sent, fail, fill } = setUp();
    guide.show();
    fill();
    guide.go(3);
    guide.next();
    expect(guide.saving).toBe(true);
    await fail("set_config: station/lat: 95 is not between -90 and 90", "setting.range", {
      value: 95,
      min: -90,
      max: 90,
    });
    expect(guide.saving).toBe(false);
    expect(guide.open).toBe(true);
    expect(guide.step).toBe(1);
    expect(guide.problems.lat).toBe("95 is not between -90 and 90");
    guide.edit("lat", "60.17");
    expect(guide.problems.lat).toBeUndefined();
    guide.go(3);
    guide.next();
    expect(setConfigs(sent)).toHaveLength(2);
  });

  it("shows a complaint about the symbol under the symbol field, and leaves one about a radio's setting to that radio's box (a save of the Radio step, not of Finish), still waiting for its own answer", async () => {
    const { guide, fail, fill, told } = setUp();
    guide.show();
    fill();
    guide.go(3);
    guide.next();
    await fail(
      "set_config: station/symbol_table: '!' is not / or \\ or an overlay character A-Z, 0-9",
      "setting.not_symbol_table",
      { value: "!" },
    );
    expect(guide.step).toBe(2);
    expect(guide.problems.symbol).toContain("is not / or");
    guide.edit("symbol", "/-");
    guide.go(3);
    guide.next();
    await fail("set_config: serial/port: no such port");
    expect(guide.step).toBe(3);
    expect(guide.problems).toEqual({});
    expect(guide.saving).toBe(true);
    await told({ "station/call": "OH2ABC" });
    expect(guide.open).toBe(false);
  });

  it("ignores an error it is not waiting for, and one that names no field of the guide", async () => {
    const { guide, fail, fill } = setUp();
    guide.show();
    fill();
    await fail("set_config: station/lat: 95 is not between -90 and 90", "setting.range", {
      value: 95,
      min: -90,
      max: 90,
    });
    expect(guide.problems.lat).toBeUndefined();
    guide.go(3);
    guide.next();
    await fail("Not connected to the daemon.");
    expect(guide.saving).toBe(true); // (an error of no command of the guide's is not its answer)
    expect(Object.keys(guide.problems)).toEqual([]);
  });

  it("does not send when the socket is not open, so it is not left saving", () => {
    const { guide, send, fill } = setUp();
    send.mockReturnValue(false);
    guide.show();
    fill();
    guide.go(3);
    guide.next();
    expect(guide.saving).toBe(false);
  });

  it("takes only the answer with its own number: another page's change of the settings and another save's answer are none", async () => {
    const { guide, saved, told, fail, fill, outId } = setUp();
    guide.show();
    fill();
    guide.go(3);
    guide.next();
    const own = outId();
    expect(own).not.toBeNull();
    await told({ "station/call": "OH2ABC", "station/lat": "60.17" }, false);
    expect(guide.saving).toBe(true);
    saved.value = { type: "saved", id: (own ?? 0) + 1000 };
    await nextTick();
    await fail("set_config: station/lat: 95 is not between -90 and 90", "setting.range", {}, (own ?? 0) + 1000);
    expect(guide.saving).toBe(true);
    expect(guide.open).toBe(true);
    expect(guide.problems).toEqual({});
    saved.value = { type: "saved", id: own ?? 0 };
    await nextTick();
    expect(guide.saving).toBe(false);
    expect(guide.open).toBe(false);
  });

  it("shows a refusal with its own number under the field it names", async () => {
    const { guide, fail, fill, outId } = setUp();
    guide.show();
    fill();
    guide.go(3);
    guide.next();
    await fail(
      "set_config: station/lat: 95 is not between -90 and 90",
      "setting.range",
      { value: 95, min: -90, max: 90 },
      outId(),
    );
    expect(guide.saving).toBe(false);
    expect(guide.step).toBe(1);
    expect(guide.problems.lat).toBe("95 is not between -90 and 90");
  });
});

describe("useSetupGuide: the daemon's settings", () => {
  it("follows the settings while nothing is answered, and keeps the answers once one is", async () => {
    const { guide, told } = setUp();
    await told({ "station/call": "OH2XYZ", "station/lat": "61", "station/lon": "25" });
    expect(guide.fields).toMatchObject({ call: "OH2XYZ", lat: "61", lon: "25" });
    guide.edit("call", "oh2abc");
    await told({ "station/lat": "62" });
    expect(guide.fields).toMatchObject({ call: "oh2abc", lat: "61" });
  });

  it("fills the answers when the settings first arrive, and not over an answer afterwards", async () => {
    const { guide, config, told } = setUp(null);
    expect(guide.fields.call).toBe("");
    config.value = configValues({ "station/call": "OH2XYZ" });
    await nextTick();
    expect(guide.fields.call).toBe("OH2XYZ");
    guide.edit("call", "oh2abc");
    await told({ "station/lat": "61" });
    expect(guide.fields.call).toBe("oh2abc");
  });
});

describe("useSetupGuide: the map is asked for as the Position step is left", () => {
  it("sends the place on its own, with nothing else, when the answers change it, so that the daemon makes the map round it; the other answers wait for Finish", async () => {
    const { guide, sent, fill } = setUp();
    fill();
    guide.next();
    await nextTick();
    expect(guide.step).toBe(1);
    expect(sent).toEqual([]);
    guide.next();
    await nextTick();
    expect(guide.step).toBe(2);
    expect(sent).toEqual([{ cmd: "set_config", values: { "station/lat": "60.17", "station/lon": "24.94" } }]);
    expect(guide.saving).toBe(false); // (it is not a save of the guide: Finish is not held up)
  });

  it("says the map is wanted instead when the daemon has the place already: the daemon makes the map unless the one it has covers the place", async () => {
    const { guide, sent, fill, told } = setUp();
    fill();
    guide.next();
    await nextTick();
    guide.next();
    await nextTick();
    await told({ "station/lat": "60.17", "station/lon": "24.94" });
    guide.back();
    await nextTick();
    guide.next();
    await nextTick();
    expect(sent).toEqual([
      { cmd: "set_config", values: { "station/lat": "60.17", "station/lon": "24.94" } },
      { cmd: "map_wanted" },
    ]);
    // The guide run again on a station that has a place.
    const again = setUp(fresh({ "station/lat": "60.17", "station/lon": "24.94" }));
    again.fill();
    again.guide.next();
    await nextTick();
    again.guide.next();
    await nextTick();
    expect(again.sent).toEqual([{ cmd: "map_wanted" }]);
  });

  it("sends nothing with a place that is not whole, nor going back", async () => {
    const half = setUp();
    half.guide.edit("call", "oh2abc");
    half.guide.edit("lat", "60.17");
    half.guide.next();
    await nextTick();
    half.guide.next();
    await nextTick();
    expect(half.guide.step).toBe(1);
    expect(half.sent).toEqual([]);
    const { guide, sent, fill } = setUp(fresh({ "station/lat": "60.17", "station/lon": "24.94" }));
    fill();
    guide.go(1);
    await nextTick();
    guide.go(2);
    await nextTick();
    guide.back();
    await nextTick();
    expect(sent).toEqual([{ cmd: "map_wanted" }]); // (the step forward from the Position step, not the step back)
  });
});

describe("useSetupGuide: Finish waits for its own answer", () => {
  it("is not ended by the error of another command: its `saved` still closes the guide", async () => {
    const { guide, fail, told, fill } = setUp();
    guide.show();
    fill();
    guide.go(3);
    guide.next();
    expect(guide.saving).toBe(true);
    await fail("radio_remove: no radio 7", "radio.unknown", {}, 7); // a radio's number, not Finish's
    await fail("Something else failed.");
    expect(guide.saving).toBe(true);
    await told();
    expect(guide.saving).toBe(false);
    expect(guide.open).toBe(false);
  });

  it("stops waiting when no answer comes at all", () => {
    vi.useFakeTimers();
    try {
      const { guide, fill } = setUp();
      guide.show();
      fill();
      guide.go(3);
      guide.next();
      expect(guide.saving).toBe(true);
      vi.advanceTimersByTime(ANSWER_MS + 1);
      expect(guide.saving).toBe(false);
      expect(guide.open).toBe(true);
    } finally {
      vi.useRealTimers();
    }
  });
});

describe("useSetupGuide: Finish and the socket", () => {
  it("stops waiting for the answer to its save when the socket closes", async () => {
    const config = ref<ConfigValues | null>(fresh());
    const connection = ref<Connection>("open");
    const guide = useSetupGuide(config, ref(null), () => true, null, connection);
    guide.show();
    guide.edit("call", "oh2abc");
    guide.edit("lat", "60.17");
    guide.edit("lon", "24.94");
    guide.go(3);
    guide.next();
    expect(guide.saving).toBe(true);
    connection.value = "closed";
    await nextTick();
    expect(guide.saving).toBe(false);
  });
});
