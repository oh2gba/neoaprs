import { mount } from "@vue/test-utils";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import BeaconPane from "@/components/BeaconPane.vue";
import type { RadioRow } from "@/protocol/protocol";
import { fakeDaemon, tell, withDaemon } from "@/test/context";
import { NOW, ago, configValues, gpsOff, gpsState, radioRow, radiosTopic, status } from "@/test/fixtures";
import { expectTabInfo } from "@/test/boxhead";
import { readExplain } from "@/test/explain";

type Opts = {
  connected?: boolean;
  picking?: boolean;
  status?: ReturnType<typeof status> | null;
  gps?: ReturnType<typeof gpsState> | null;
};

/** The pane over the fixtures' settings with `extra` over them, a radio's own (`radio/1/power_w`) among the radios'. */
function pane(extra: Record<string, string> = {}, opts: Opts = {}) {
  const own = (radio: boolean) =>
    Object.fromEntries(Object.entries(extra).filter(([key]) => key.startsWith("radio/") === radio));
  const daemon = fakeDaemon({
    status: opts.status === undefined ? status({ beacon_last_sent: ago(125) }) : opts.status,
    connected: opts.connected ?? true,
    config: configValues(own(false), own(true)),
    gps: opts.gps ?? null,
  });
  const wrapper = mount(BeaconPane, { props: { picking: opts.picking ?? false }, global: withDaemon(daemon) });
  return { wrapper, send: daemon.send, daemon };
}

type Wrapper = ReturnType<typeof pane>["wrapper"];
const labels = (wrapper: Wrapper) => wrapper.findAll("form .field:not(.action-row) label").map((l) => l.text());
const group = (wrapper: Wrapper, title: string) =>
  wrapper.findAll("fieldset").find((f) => f.find("legend").element.firstElementChild?.textContent?.trim() === title);
/** The state of the beacon: the row under the Beacon choice. */
const block = (wrapper: Wrapper) => group(wrapper, "Beacon")?.find(".beaconstatus") ?? wrapper.find(".beaconstatus");

beforeEach(() => vi.useFakeTimers());
afterEach(() => vi.useRealTimers());

describe("BeaconPane", () => {
  it("has beside the title of each group, Station, Beacon and Status, its pop-up (i) and no other", async () => {
    const { wrapper } = pane({ "status/source": "text" });
    expectTabInfo(wrapper, "Station", "About Station");
    const legends = wrapper.findAll("fieldset > legend");
    expect(legends.map((l) => l.element.firstElementChild?.textContent?.trim())).toEqual([
      "Station",
      "Beacon",
      "Status",
    ]);
    expect(legends.map((l) => l.find(":scope > .explaininfo > .info-toggle").attributes("aria-label"))).toEqual([
      "About Station",
      "About Beacon",
      "About Status",
    ]);
    expect(wrapper.findAll("fieldset > legend .infotip")).toHaveLength(3);
    const titles = [];
    for (const legend of legends) titles.push((await readExplain(legend.find(".info-toggle"))).title);
    expect(titles).toEqual(["Your station", "The beacon", "The status"]);
  });

  it("keeps an (i) on a field only where the field needs one: none on the Status choice and its Every", () => {
    const { wrapper } = pane({ "status/source": "text" });
    const tipped = (id: string) =>
      wrapper.find(`#${id}`).element.closest(".field")?.querySelector(".info-toggle") !== null;
    expect(
      ["set-station-call", "set-gps-source", "set-beacon-interval_min", "set-station-comment"].map(tipped),
    ).toEqual([true, true, true, true]);
    expect(["set-status-source", "set-status-interval_min"].map(tipped)).toEqual([false, false]);
  });

  it("opens with the form, which has the state of the beacon directly under the Beacon choice and the comment under it", () => {
    const { wrapper } = pane();
    expect(wrapper.find(".beaconbox").exists()).toBe(false);
    expect(wrapper.find(".beaconpane").element.firstElementChild?.tagName).toBe("FORM");
    const choice = wrapper.find("#set-beacon-interval_min").element.closest(".field");
    expect(choice?.nextElementSibling).toBe(block(wrapper).element);
    expect(block(wrapper).element.nextElementSibling).toBe(
      wrapper.find("#set-station-comment").element.closest(".field"),
    );
    expect(wrapper.find(".beacon-preview").exists()).toBe(false);
  });

  it("asks nothing about the destination, the compressed form or the DAO: the program decides", () => {
    const { wrapper } = pane({ "status/source": "text" });
    expect(labels(wrapper)).toEqual(["Call", "Position", "Symbol", "Beacon", "Comment", "Status", "Every", "Text"]);
    for (const id of ["destination", "compressed", "dao", "symbol_table", "symbol_code"])
      expect(wrapper.find(`#set-beacon-${id}, #set-station-${id}`).exists()).toBe(false);
  });

  it("has Every directly under the Status choice, then what the source needs, and only the choice while Status is off", async () => {
    const { wrapper } = pane();
    const fields = () =>
      group(wrapper, "Status")
        ?.findAll(".field:not(.action-row) > label")
        .map((l) => l.text());
    expect(fields()).toEqual(["Status"]);
    await wrapper.find("#set-status-source").setValue("text");
    expect(fields()).toEqual(["Status", "Every", "Text"]);
    await wrapper.find("#set-status-source").setValue("rig");
    expect(fields()).toEqual(["Status", "Every", "Text"]);
    expect(wrapper.find("#set-status-rigctld").exists()).toBe(false);
    expect(wrapper.find<HTMLSelectElement>("#set-status-interval_min").element.value).toBe("30");
    expect(wrapper.find("#set-status-template").attributes("placeholder")).toBe("QRV {freq} {mode}");
    expect(wrapper.find("#set-station-status").exists()).toBe(false);
    await wrapper.find("#set-status-source").setValue("off");
    expect(fields()).toEqual(["Status"]);
    expect(wrapper.find("#set-status-interval_min").exists()).toBe(false);
  });

  it("has the Location row, with the Choose on map button, under the choice of the position", () => {
    const { wrapper } = pane();
    expect(wrapper.find("button.location-pick").text()).toBe("Choose on map");
    expect(
      wrapper
        .findAll("form .field:not(.action-row) label, form .field:not(.action-row) .field-label")
        .map((e) => e.text())
        .slice(0, 6),
    ).toEqual(["Call", "Position", "Location", "Symbol", "Beacon", "Comment"]);
  });

  it("lays the Location out as the Call is: the label in the first column, the plain button and the place as text on one line in the second", () => {
    const { wrapper } = pane();
    const row = wrapper.find(".location-field");
    const call = wrapper.find("#set-station-call").element.closest(".field");
    expect(row.element.classList.contains("field")).toBe(true);
    expect(row.element.previousElementSibling).toBe(wrapper.find("#set-gps-source").element.closest(".field"));
    expect(
      [...row.element.children].map((c) =>
        c.classList.contains("statetext") ? "statetext" : (c.className.split(" ")[0] ?? ""),
      ),
    ).toEqual(["field-label", "field-control"]);
    expect(row.find(".field-label").text()).toBe("Location");
    expect(row.find(".field-label").element.nextElementSibling).toBe(row.find(".field-control").element);
    expect(call?.querySelector(".field-control")?.tagName).toBe("DIV");
    expect(
      [...row.find(".field-control").element.children].map((c) =>
        c.classList.contains("statetext") ? "statetext" : (c.className.split(" ")[0] ?? ""),
      ),
    ).toEqual(["btn", "location-place"]);
    expect(row.find(".btn").classes()).not.toContain("primary");
    expect(row.find(".location-place").text()).toBe("60.17 N, 24.94 E · KP20le");
    expect(row.find("details").exists()).toBe(false);
    expect(wrapper.find("h3.subgroup").exists()).toBe(false);
  });

  describe("the beacon status of a fixed station, at the top of the tab", () => {
    it("is the radio's status row: the state, one line, and behind the arrow the full time of the last beacon", () => {
      const { wrapper } = pane(
        {},
        {
          status: status({
            beacon_interval_min: 60,
            beacon_last_sent: ago(240),
            beacon_next_due: new Date(NOW + 56 * 60_000).toISOString(),
          }),
        },
      );
      expect(block(wrapper).element.tagName).toBe("DETAILS");
      expect(block(wrapper).find(".statetext").text()).toBe("on");
      expect(block(wrapper).find(".statetext").classes()).toContain("beacon-on");
      expect(block(wrapper).find(".tncstatus").text()).toBe("Last beacon 4 min ago · next in 56 min (every 60 min)");
      expect(block(wrapper).find(".tncstatus").attributes("role")).toBe("status");
      expect(block(wrapper).find(".tncstatus").attributes("title")).toMatch(/^\d{4}-\d\d-\d\d \d\d:\d\d/);
      expect(block(wrapper).find("button").exists()).toBe(false);
    });

    it("says off, and in the detail what that means without the word again, while the interval is 0", () => {
      const { wrapper } = pane({ "beacon/interval_min": "0" }, { status: status({ beacon_last_sent: ago(125) }) });
      expect(block(wrapper).find(".statetext").text()).toBe("off");
      expect(block(wrapper).find(".tncstatus").text()).toBe("No automatic beacon · Beacon now still sends");
    });

    it("says off in the warn colour and that nothing is sent in RX only", () => {
      const { wrapper } = pane(
        { "station/transmit": "false", "status/source": "text" },
        { status: status({ beacon_interval_min: 60, beacon_last_sent: ago(240) }) },
      );
      expect(block(wrapper).find(".statetext").text()).toBe("off");
      expect(block(wrapper).find(".statetext").classes()).toContain("tnc-waiting");
      expect(block(wrapper).find(".tncstatus").text()).toBe("RX only: nothing is sent");
      const report = group(wrapper, "Status")?.find(".beaconstatus");
      expect([
        report?.find(".statetext").text(),
        report?.find(".statetext").classes(),
        report?.find(".tncstatus").text(),
      ]).toEqual(["off", expect.arrayContaining(["tnc-waiting"]), "RX only: nothing is sent"]);
      expect(wrapper.findAll(".tncstatus").every((l) => l.text() !== "-" && l.text() !== "")).toBe(true);
    });

    it("says that none was sent yet, with or without a timer", () => {
      const timed = status({ beacon_interval_min: 30, beacon_next_due: new Date(NOW + 5 * 60_000).toISOString() });
      expect(
        block(pane({}, { status: timed }).wrapper)
          .find(".tncstatus")
          .text(),
      ).toBe("No beacon sent yet · next in 5 min (every 30 min)");
      expect(
        block(pane({}, { status: status() }).wrapper)
          .find(".tncstatus")
          .text(),
      ).toBe("No beacon sent yet · no timed beacon");
    });

    it("shows no row before the status has come", () => {
      const { wrapper } = pane({}, { status: null });
      expect(wrapper.find(".beaconstatus").exists()).toBe(false);
    });

    it("follows the clock", async () => {
      const { wrapper, daemon } = pane(
        {},
        {
          status: status({
            beacon_interval_min: 60,
            beacon_last_sent: ago(240),
            beacon_next_due: new Date(NOW + 56 * 60_000).toISOString(),
          }),
        },
      );
      daemon.now.value = NOW + 60_000;
      await wrapper.vm.$nextTick();
      expect(block(wrapper).find(".tncstatus").text()).toBe("Last beacon 5 min ago · next in 55 min (every 60 min)");
    });
  });

  it("has no row that sends now, for the beacon or the status: a radio's menu in the top bar sends now", () => {
    const { wrapper } = pane({ "status/source": "text" });
    expect(wrapper.find("#beacon-now, #status-now").exists()).toBe(false);
    expect(wrapper.find(".action-row").exists()).toBe(false);
    expect(wrapper.text()).not.toContain("Send now");
    expect(wrapper.text()).not.toContain("Send status now");
  });

  describe("the status report, in the Status group", () => {
    it("is not there while the status is off", () => {
      expect(group(pane().wrapper, "Status")?.find(".beaconstatus").exists()).toBe(false);
    });

    it("is the status report as a row under the Status choice with when it last went and when it may next, and the radio's state behind the arrow when a radio makes it", () => {
      const line = (extra: Record<string, string>, st: Partial<ReturnType<typeof status>>) => {
        const { wrapper } = pane(extra, { status: status(st) });
        const row = group(wrapper, "Status")?.find(".beaconstatus");
        expect(wrapper.find("#set-status-source").element.closest(".field")?.nextElementSibling).toBe(row?.element);
        return [
          row?.find(".statetext").text(),
          row?.find(".tncstatus").text(),
          row?.findAll(".igatefold").map((p) => p.text()),
        ];
      };
      const text = { "status/source": "text", "station/status": "QRV 144.800 MHz FM" };
      expect(line(text, {})).toEqual(["on", "Not sent yet", ["Every 30 min"]]);
      expect(line(text, { station_status: "QRV 144.800 MHz FM", station_status_last_sent: ago(240) })).toEqual([
        "on",
        "Last sent 4 min ago · next in 26 min (every 30 min)",
        ["Every 30 min"],
      ]);
      expect(line(text, { station_status_last_sent: ago(31 * 60) })[1]).toBe(
        "Last sent 31 min ago · next now (every 30 min)",
      );
      expect(line({ ...text, "beacon/interval_min": "0" }, { station_status_last_sent: ago(240) })[1]).toBe(
        "Last sent 4 min ago · no timed status",
      );
      expect(line(text, { station_status: "QRV 14.074 MHz USB", rig_state: "on" })[2]).toEqual([
        "QRV 14.074 MHz USB",
        "Every 30 min",
        "Frequency from the radio",
      ]);
      expect(line(text, { station_status: "", rig_state: "off" })).toEqual([
        "on",
        "Not sent yet",
        ["Every 30 min", "No frequency from a radio"],
      ]);
    });

    it("is there for a text, and for a radio that was set before the choice existed, and goes when Status is chosen Off", async () => {
      for (const extra of [
        { "station/status": "QRV 145.500" },
        { "status/source": "rig" },
        { "status/source": "text" },
      ] as Record<string, string>[]) {
        const { wrapper } = pane(extra);
        expect(group(wrapper, "Status")?.find(".beaconstatus").exists()).toBe(true);
        await wrapper.find("#set-status-source").setValue("off");
        expect(group(wrapper, "Status")?.find(".beaconstatus").exists()).toBe(false);
      }
    });
  });
});

describe("the beacon status of a moving station", () => {
  const later = (seconds: number) => new Date(NOW + seconds * 1000).toISOString();
  const moving = { "gps/source": "gpsd" };

  it("is the GPS and not the timer: the state of the GPS and the fix, with no Mobile group", () => {
    const { wrapper } = pane(moving, { gps: gpsState({ next_beacon_at: later(42) }) });
    expect(block(wrapper).find(".statetext").text()).toBe("fix");
    expect(block(wrapper).find(".statetext").classes()).toContain("gps-fix");
    expect(block(wrapper).find(".tncstatus").text()).toBe(
      "Fix: 60.4295 N 24.1452 E, 48 km/h, course 215°, 103 m, 9 satellites, 2 s ago",
    );
    expect(group(wrapper, "Mobile")).toBeUndefined();
    expect(wrapper.text()).not.toContain("Last beacon");
  });

  it("says under the fix when SmartBeaconing sends next, and why the last one went", () => {
    const { wrapper } = pane(moving, {
      gps: gpsState({ next_beacon_at: later(42), last_beacon_at: ago(12), last_beacon_reason: "turn" }),
    });
    expect(block(wrapper).find(".igatefold").text()).toBe(
      "SmartBeaconing: next timed beacon in 42 s, last sent 12 s ago (turn)",
    );
    expect(block(wrapper).find(".problem").exists()).toBe(false);
  });

  it("says there is no beacon without a fix and why there is none", () => {
    const { wrapper } = pane(moving, {
      gps: gpsState({ state: "no_fix", lat: null, lon: null, fix_at: null }),
    });
    expect(block(wrapper).find(".statetext").text()).toBe("no fix");
    expect(block(wrapper).find(".statetext").classes()).toContain("gps-no_fix");
    expect(block(wrapper).find(".tncstatus").text()).toBe("No fix yet");
    expect(block(wrapper).find(".igatefold").text()).toBe("No beacon: no GPS fix");
    expect(block(wrapper).find(".problem").exists(), "the line says there is no fix: nothing more").toBe(false);
  });

  it("says what it is connecting to, from the settings, and follows the GPS", async () => {
    const { wrapper, daemon } = pane(moving, {
      gps: gpsState({ state: "connecting", lat: null, lon: null, fix_at: null, reason: "no_answer" }),
    });
    expect(block(wrapper).find(".tncstatus").text()).toBe("Connecting to gpsd at 127.0.0.1:2947");
    expect(block(wrapper).find(".problem").text()).toBe("the GPS does not answer");
    daemon.gps.value = gpsState();
    await wrapper.vm.$nextTick();
    expect(block(wrapper).find(".statetext").text()).toBe("fix");
    expect(block(wrapper).find(".problem").exists()).toBe(false);
  });

  it("is a moving station's from what the daemon says, and from the setting before it has said", async () => {
    const { wrapper, daemon } = pane(moving, { gps: null });
    expect(wrapper.find(".beaconstatus").exists()).toBe(false);
    daemon.gps.value = gpsOff();
    await wrapper.vm.$nextTick();
    expect(block(wrapper).find(".tncstatus").text()).toMatch(/^(Last beacon|No beacon)/);
    expect(
      block(pane({}, { gps: gpsState() }).wrapper)
        .find(".tncstatus")
        .text(),
    ).toMatch(/^Fix: /);
  });

  it("has no place in the Station group while a GPS is chosen: the stored place is kept out of sight", () => {
    expect(group(pane().wrapper, "Station")?.find(".location-field .field-label").text()).toBe("Location");
    for (const source of ["gpsd", "serial"] as const) {
      const { wrapper } = pane({ "gps/source": source }, { gps: gpsState({ source }) });
      expect(group(wrapper, "Station")?.find(".location-field").exists(), source).toBe(false);
      expect(group(wrapper, "Station")?.find("button.location-pick").exists(), source).toBe(false);
      expect(group(wrapper, "Station")?.find("#set-station-lat").exists(), source).toBe(false);
      expect(group(wrapper, "Station")?.find("#set-station-lon").exists(), source).toBe(false);
    }
  });

  it("shows what a moving station has, and not what a fixed one has: Travelling and no antenna", () => {
    const stationLabels = (wrapper: Wrapper) =>
      group(wrapper, "Station")
        ?.findAll(".field:not(.action-row) > label")
        .map((l) => l.text());
    const beaconLabels = (wrapper: Wrapper) =>
      group(wrapper, "Beacon")
        ?.findAll(".field:not(.action-row) > label")
        .map((l) => l.text());
    const fixed = pane({ "radio/1/power_w": "5" }).wrapper;
    expect(stationLabels(fixed)).toEqual(["Call", "Position", "Symbol"]);
    expect(beaconLabels(fixed)).toEqual(["Beacon", "Comment"]);
    expect(group(fixed, "Beacon")?.findAll(".antenna-line")).toHaveLength(1);
    expect(
      group(fixed, "Beacon")
        ?.findAll("details:not(.statusfold) > summary")
        .map((l) => l.text()),
    ).toEqual(["Antenna"]);
    const car = pane(
      { "gps/source": "serial", "radio/1/power_w": "5" },
      { gps: gpsState({ source: "serial" }) },
    ).wrapper;
    expect(stationLabels(car)).toEqual(["Call", "Position", "GPS port", "GPS speed", "Symbol"]);
    expect(beaconLabels(car)).toEqual(["Beacon", "Travelling", "Comment"]);
    expect(
      group(car, "Beacon")
        ?.findAll("details:not(.statusfold) > summary")
        .map((l) => l.text()),
    ).toEqual([]);
    expect(car.find("#set-beacon-interval_min").exists()).toBe(true);
    expect(car.find("#set-radio-1-power_w").exists()).toBe(false);
  });
});

describe("BeaconPane with the beacon Off", () => {
  const off = (extra: Record<string, string> = {}, opts: Opts = {}) =>
    pane({ "beacon/interval_min": "0", "status/source": "text", ...extra }, opts);

  it("shows a moving station's fix while the beacon is Off, and that there is no automatic beacon", () => {
    const { wrapper } = off({ "gps/source": "gpsd" }, { gps: gpsState() });
    expect(block(wrapper).find(".statetext").text()).toBe("fix");
    expect(block(wrapper).find(".statetext").classes()).toContain("gps-fix");
    expect(block(wrapper).find(".tncstatus").text()).toMatch(/^Fix: 60\.4295 N 24\.1452 E/);
    expect(
      block(wrapper)
        .findAll("p")
        .map((p) => p.text()),
    ).toEqual(["No automatic beacon · Beacon now still sends"]);
  });

  it("shows a moving station's missing fix and its reason while the beacon is Off, and the fixed station's block as it was", () => {
    const { wrapper } = off(
      { "gps/source": "gpsd" },
      { gps: gpsState({ state: "no_fix", lat: null, lon: null, fix_at: null, reason: "no_answer" }) },
    );
    expect(block(wrapper).find(".statetext").text()).toBe("no fix");
    expect(block(wrapper).find(".tncstatus").text()).toBe("No fix yet");
    expect(
      block(wrapper)
        .findAll("p")
        .map((p) => p.text()),
    ).toEqual(["No automatic beacon · Beacon now still sends", "the GPS does not answer"]);
    const fixed = off();
    expect(block(fixed.wrapper).find(".statetext").text()).toBe("off");
    expect(block(fixed.wrapper).find(".tncstatus").text()).toBe("No automatic beacon · Beacon now still sends");
    expect(block(fixed.wrapper).findAll("p")).toHaveLength(0);
  });

  it("keeps the status row in view, and greys only the timing: the status's Every, and what is sent stays editable", () => {
    const { wrapper } = off();
    expect(group(wrapper, "Status")?.find(".beaconstatus").exists()).toBe(true);
    const greyed = group(wrapper, "Status")
      ?.findAll(".field.disabled label")
      .map((l) => l.text());
    expect(greyed).toEqual(["Every"]);
    expect(group(wrapper, "Beacon")?.findAll(".field.disabled")).toHaveLength(0);
  });
});

describe("BeaconPane with several radios", () => {
  // the radios as the daemon tells them, and their own settings in radio_values
  const later = (seconds: number) => new Date(NOW + seconds * 1000).toISOString();
  const FM = (extra: Partial<RadioRow> = {}) => radioRow(1, "kenwood-tnc2", extra);
  const HF = (extra: Partial<RadioRow> = {}) => radioRow(2, "mercury", extra);
  const FM3 = (extra: Partial<RadioRow> = {}) => radioRow(3, "kiss", { number: 2, ...extra });
  const SIX = () => [
    FM({ name: "Shack" }),
    HF({ name: "20 m" }),
    FM3({ name: "Mobile12" }),
    radioRow(4, "kiss", { number: 3, name: "Kitchen" }),
    radioRow(5, "dummy-hf", { number: 2, name: "Dummy" }),
    radioRow(6, "kiss-tcp", { number: 4, name: "Direwolf" }),
  ];
  const valuesOf = (rows: RadioRow[]): Record<string, string> =>
    Object.fromEntries(
      rows.flatMap((row): [string, string][] => [
        [`radio/${row.id}/beacon`, String(row.choices.beacon)],
        ...(row.choices.path === null ? [] : [[`radio/${row.id}/path`, row.choices.path] as [string, string]]),
      ]),
    );
  function radiosPane(
    rows: RadioRow[] | null,
    extra: Record<string, string> = {},
    opts: {
      status?: ReturnType<typeof status>;
      attach?: boolean;
      gps?: ReturnType<typeof gpsState>;
      values?: RadioRow[];
    } = {},
  ) {
    const told = rows ?? opts.values ?? [];
    const base = configValues(extra);
    const daemon = fakeDaemon({
      status:
        opts.status ?? status({ beacon_interval_min: 20, beacon_last_sent: ago(240), beacon_next_due: later(16 * 60) }),
      config: { ...base, radio_values: { ...base.radio_values, ...valuesOf(told) } },
      radios: rows === null ? null : radiosTopic(...rows),
      gps: opts.gps ?? null,
    });
    const wrapper = mount(BeaconPane, {
      global: withDaemon(daemon),
      attachTo: opts.attach ? document.body : undefined,
    });
    return { wrapper, send: daemon.send, daemon };
  }
  const list = (wrapper: Wrapper, id = "beacon-send-on") => wrapper.find<HTMLSelectElement>(`#${id}`);
  const sendOn = (wrapper: Wrapper, id = "beacon-send-on") => list(wrapper, id).element.closest(".sendon-row");
  /** The entries of a Send on list by what they say (not the placeholder while none is chosen), and the one chosen ("" while none of the set is on). */
  const entries = (wrapper: Wrapper, id = "beacon-send-on") =>
    list(wrapper, id)
      .findAll("option")
      .filter((option) => !option.element.disabled)
      .map((option) => option.text());
  const chosen = (wrapper: Wrapper, id = "beacon-send-on") => list(wrapper, id).element.value;
  const fold = (wrapper: Wrapper) =>
    block(wrapper)
      .findAll(".igatefold")
      .map((p) => p.text());
  const configs = (send: ReturnType<typeof pane>["send"]) =>
    send.mock.calls.map(([command]) => command).filter((command) => command.cmd === "set_config");
  const noBeacon = {
    choices: { beacon: false, status: false, ask: false, local_info: false, path: null, digipeat: null },
  };
  const refused = (key: string, radio: number) => ({
    cmd: "set_config",
    key,
    code: "radio.unknown",
    params: { radio },
    text: `set_config: ${key}: there is no radio ${radio}`,
    n: 1,
  });

  describe("Send on", () => {
    it("is not there with one radio on: the tab is as it was (the Packet radio alone, the Mercury radio alone, a radio that is off or removed beside it)", () => {
      for (const rows of [
        [FM()],
        [FM({ enabled: false }), HF()],
        [FM(), HF({ enabled: false })],
        [FM(), HF({ removed: true, enabled: false })],
      ]) {
        const { wrapper } = radiosPane(rows);
        expect(wrapper.find("#beacon-send-on").exists()).toBe(false);
        expect(fold(wrapper).filter((line) => /^(Packet|Mercury)( \d)?: /.test(line))).toEqual([]);
      }
      expect(pane().wrapper.find("#beacon-send-on").exists()).toBe(false);
    });

    it("is a list under the Beacon choice and before the state of the beacon: each radio that is on by its name, then All radios, the set in force chosen", () => {
      const { wrapper } = radiosPane([FM(), HF(noBeacon), FM3({ enabled: false })]);
      const row = sendOn(wrapper);
      expect(row?.querySelector(".field-label")?.textContent).toBe("Send on");
      expect(row?.classList.contains("field")).toBe(true);
      expect(wrapper.find("#set-beacon-interval_min").element.closest(".field")?.nextElementSibling).toBe(row);
      expect(row?.nextElementSibling).toBe(block(wrapper).element);
      expect(entries(wrapper)).toEqual(["Packet", "Mercury", "All radios"]);
      expect(chosen(wrapper)).toBe("1");
      expect(chosen(radiosPane([FM(), HF()]).wrapper)).toBe("all");
      expect(wrapper.find("input[type=checkbox][id$='-beacon']").exists()).toBe(false);
    });

    it("names a set of some radios but not all as an entry of its own, there until another is chosen", () => {
      const { wrapper } = radiosPane([FM(), HF(noBeacon), FM3()]);
      expect(chosen(wrapper)).toBe("some");
      expect(entries(wrapper)).toEqual(["Packet", "Mercury", "Packet 2", "Packet and Packet 2", "All radios"]);
    });

    it("applies a pick at once as the radios' own settings that change, and shows what the daemon has from then on", async () => {
      const { wrapper, send, daemon } = radiosPane([FM(), HF(), FM3()]);
      await list(wrapper).setValue("2");
      expect(configs(send)).toEqual([
        { cmd: "set_config", values: { "radio/1/beacon": "false", "radio/3/beacon": "false" } },
      ]);
      expect(chosen(wrapper)).toBe("2");
      const base = daemon.config.value;
      if (base === null) throw new Error("no config");
      const told = (values: Record<string, string>) =>
        tell(daemon, { config: { ...base, radio_values: { ...base.radio_values, ...values } } });
      await told({ "radio/1/beacon": "false", "radio/2/beacon": "true", "radio/3/beacon": "false" });
      expect(chosen(wrapper)).toBe("2");
      await told({ "radio/1/beacon": "true", "radio/2/beacon": "true", "radio/3/beacon": "true" });
      expect(chosen(wrapper)).toBe("all");
      expect(configs(send)).toHaveLength(1);
    });

    it("shows the daemon's refusal of a pick under the row, in its coded words, and takes it away with the next pick", async () => {
      const { wrapper, daemon } = radiosPane([FM(), HF(), FM3()]);
      await list(wrapper).setValue("1");
      await tell(daemon, { lastError: refused("radio/2/beacon", 2) });
      expect(sendOn(wrapper)?.querySelector(".field-error")?.textContent).toBe("there is no radio 2");
      expect(sendOn(wrapper)?.classList.contains("invalid")).toBe(true);
      await list(wrapper).setValue("all");
      expect(sendOn(wrapper)?.querySelector(".field-error")).toBeNull();
      expect(sendOn(wrapper)?.classList.contains("invalid")).toBe(false);
    });

    it("chooses no entry while the radios the beacon was set for are off, and a pick sends the set it stands for", async () => {
      const none = {
        choices: { beacon: false, status: false, ask: false, local_info: false, path: "", digipeat: "off" as const },
      };
      const { wrapper, send, daemon } = radiosPane(
        [FM(), HF(noBeacon), FM3(none)],
        {},
        { status: status({ unheard_radio: 1, beacon_interval_min: 20 }) },
      );
      expect(chosen(wrapper)).toBe("1");
      // FM is switched off: the beacon is set for no radio that is on, so it goes nowhere
      await tell(daemon, {
        radios: radiosTopic(FM({ enabled: false }), HF(noBeacon), FM3(none)),
        status: status({ unheard_radio: 2, beacon_interval_min: 20 }),
      });
      expect(entries(wrapper)).toEqual(["Mercury", "Packet 2", "All radios"]);
      expect(chosen(wrapper)).toBe("");
      expect(fold(wrapper)).toEqual([]);
      await list(wrapper).setValue("3");
      expect(configs(send)).toEqual([
        {
          cmd: "set_config",
          values: { "radio/1/beacon": "false", "radio/3/beacon": "true" }, // (radio 1, off, keeps no beacon of its own)
        },
      ]);
      expect(chosen(wrapper)).toBe("3");
    });

    it("lists six radios by their whole names, each once", () => {
      const { wrapper } = radiosPane(SIX());
      expect(entries(wrapper)).toEqual(["Shack", "20 m", "Mobile12", "Kitchen", "Dummy", "Direwolf", "All radios"]);
      expect(fold(wrapper)).toHaveLength(6);
    });
  });

  describe("the state of the beacon", () => {
    it("says each radio's beacon behind the arrow, by its name, with its own interval: Packet 20 while Mercury keeps 30", () => {
      const { wrapper } = radiosPane([
        FM({ beacon: { last_sent: ago(240), next_due: later(16 * 60), interval_min: 20, problem: null } }),
        HF({ beacon: { last_sent: ago(120), next_due: later(29 * 60), interval_min: 30, problem: null } }),
      ]);
      expect(block(wrapper).find(".tncstatus").text()).toBe("Last beacon 2 min ago · next in 16 min (every 20 min)");
      expect(fold(wrapper)).toEqual([
        "Packet: last beacon 4 min ago · next in 16 min (every 20 min)",
        "Mercury: last beacon 2 min ago · next in 29 min (every 30 min)",
      ]);
    });

    it("lists the radios the beacon goes out on: not one whose Send on is unticked, nor one that is off", () => {
      const { wrapper } = radiosPane([
        FM(),
        HF({ choices: { beacon: false, status: false, ask: false, local_info: false, path: null, digipeat: null } }),
        FM3({ name: "Mobile12" }),
        radioRow(4, "kiss", { enabled: false }),
      ]);
      expect(fold(wrapper).map((line) => line.split(":")[0])).toEqual(["Packet", "Mobile12"]);
    });

    it("has no Beacon choice before the daemon has told the radios (it tells them before the settings, so the form comes with them), and each radio's beacon once they come", async () => {
      const told = [
        FM({ beacon: { last_sent: ago(240), next_due: later(16 * 60), interval_min: 20, problem: null } }),
        HF({ beacon: { last_sent: null, next_due: null, interval_min: 30, problem: null } }),
      ];
      const { wrapper, daemon } = radiosPane(null, {}, { values: told });
      expect([
        wrapper.findAll("#beacon-send-on option").length,
        wrapper.find("#set-beacon-interval_min").exists(),
        wrapper.find(".beaconstatus").exists(),
      ]).toEqual([0, false, false]);
      await tell(daemon, { radios: radiosTopic(...told) });
      expect(entries(wrapper)).toEqual(["Packet", "Mercury", "All radios"]);
      expect(block(wrapper).find(".tncstatus").text()).toBe("Last beacon 4 min ago · next in 16 min (every 20 min)");
      expect(fold(wrapper)).toEqual([
        "Packet: last beacon 4 min ago · next in 16 min (every 20 min)",
        "Mercury: no beacon sent yet · no timed beacon",
      ]);
    });

    it("says each radio's beacon of a moving station too: Packet by SmartBeaconing, Mercury by its own interval", () => {
      const { wrapper } = radiosPane(
        [
          FM({ beacon: { last_sent: ago(240), next_due: later(60), interval_min: 20, problem: null } }),
          HF({ beacon: { last_sent: ago(120), next_due: later(29 * 60), interval_min: 30, problem: null } }),
        ],
        { "gps/source": "gpsd" },
        { gps: gpsState() },
      );
      expect(fold(wrapper).filter((line) => /^(Packet|Mercury): /.test(line))).toEqual([
        "Packet: last beacon 4 min ago · next in 1 min",
        "Mercury: last beacon 2 min ago · next in 29 min (every 30 min)",
      ]);
    });
  });

  describe("the status's Send on", () => {
    const text = { "status/source": "text" };
    const statusRow = (wrapper: Wrapper) => group(wrapper, "Status")?.find(".beaconstatus");
    const statusFold = (wrapper: Wrapper) =>
      statusRow(wrapper)
        ?.findAll(".igatefold")
        .map((p) => p.text()) ?? [];

    it("is not there with one radio that can send: the Status group is as it was", () => {
      for (const rows of [
        [FM()],
        [FM({ enabled: false }), HF()],
        [FM(), HF({ removed: true, enabled: false })],
        [FM(), radioRow(4, "tnc-text")],
      ]) {
        const { wrapper } = radiosPane(rows, text);
        expect(wrapper.find("#status-send-on").exists()).toBe(false);
        expect(statusFold(wrapper)).toEqual(["Every 30 min"]);
      }
    });

    it("is the beacon's list under the Status choice, before the status row: each radio that can send by its name, then All radios", () => {
      const { wrapper } = radiosPane([FM(), HF(), radioRow(4, "tnc-text"), FM3({ enabled: false })], text);
      const row = sendOn(wrapper, "status-send-on");
      expect(row?.querySelector(".field-label")?.textContent).toBe("Send on");
      expect(wrapper.find("#set-status-source").element.closest(".field")?.nextElementSibling).toBe(row);
      expect(row?.nextElementSibling).toBe(statusRow(wrapper)?.element);
      expect(entries(wrapper, "status-send-on")).toEqual(["Packet", "Mercury", "All radios"]);
      expect(entries(wrapper)).toEqual(["Packet", "Mercury", "All radios"]);
    });

    it("is not there while the status is off", () => {
      const { wrapper } = radiosPane([FM(), HF()]);
      expect(wrapper.find("#status-send-on").exists()).toBe(false);
    });

    it("starts with no entry chosen, the status going out on no radio, and a pick sends the set it stands for", async () => {
      const { wrapper, send } = radiosPane([FM(), HF()], text, { status: status({ unheard_radio: 1 }) });
      expect(chosen(wrapper, "status-send-on")).toBe("");
      expect(statusFold(wrapper)).toEqual(["Every 30 min"]);
      await list(wrapper, "status-send-on").setValue("1");
      expect(configs(send)).toEqual([
        { cmd: "set_config", values: { "radio/1/status": "true", "radio/2/status": "false" } },
      ]);
      expect(chosen(wrapper, "status-send-on")).toBe("1");
    });

    it("shows the set as the daemon has it, and leaves the beacon's alone", async () => {
      const { wrapper, send } = radiosPane(
        [FM({ choices: { ...FM().choices, status: true } }), HF({ choices: { ...HF().choices, status: true } })],
        text,
      );
      expect(chosen(wrapper, "status-send-on")).toBe("all");
      await list(wrapper, "status-send-on").setValue("2");
      expect(configs(send)).toEqual([
        { cmd: "set_config", values: { "radio/1/status": "false", "radio/2/status": "true" } },
      ]);
      expect(chosen(wrapper, "status-send-on")).toBe("2");
      expect(chosen(wrapper)).toBe("all");
    });

    it("says behind the status row's arrow the status on each radio it goes out on, by its name: Packet at the interval, Mercury at its floor", () => {
      const { wrapper } = radiosPane(
        [
          FM({
            choices: { ...FM().choices, status: true },
            status: { last_sent: ago(240), next_due: later(11 * 60), interval_min: 15 },
          }),
          HF({
            choices: { ...HF().choices, status: true },
            status: { last_sent: ago(120), next_due: later(28 * 60), interval_min: 30 },
          }),
          FM3({ status: { last_sent: null, next_due: null, interval_min: 0 } }),
        ],
        text,
      );
      expect(statusFold(wrapper)).toEqual([
        "Every 30 min",
        "Packet: last sent 4 min ago · next in 11 min (every 15 min)",
        "Mercury: last sent 2 min ago · next in 28 min (every 30 min)",
      ]);
    });

    it("says no timed status while it is ticked for no radio that is on, as the beacon's row says no timed beacon", () => {
      const sent = { status: status({ station_status_last_sent: ago(240) }) };
      const row = (rows: RadioRow[]) => statusRow(radiosPane(rows, text, sent).wrapper)?.find(".tncstatus");
      expect(row([FM(), HF()])?.text()).toBe("Last sent 4 min ago · no timed status");
      expect(row([FM({ choices: { ...FM().choices, status: true } }), HF()])?.text()).toBe(
        "Last sent 4 min ago · next in 26 min (every 30 min)",
      );
    });

    it("shows the status's pill off while it is ticked for no radio that is on, as the beacon's, and on while only the beacon is Off", () => {
      const sent = { status: status({ station_status_last_sent: ago(240) }) };
      const pill = (rows: RadioRow[], extra: Record<string, string> = {}) =>
        statusRow(radiosPane(rows, { ...text, ...extra }, sent).wrapper)
          ?.find(".statetext")
          .text();
      expect(pill([FM(), HF()])).toBe("off");
      expect(pill([FM({ choices: { ...FM().choices, status: true } }), HF()], { "beacon/interval_min": "0" })).toBe(
        "on",
      );
    });

    it("says not sent yet on a radio the status has not gone out on", () => {
      const { wrapper } = radiosPane([FM({ choices: { ...FM().choices, status: true } }), HF()], text);
      expect(statusFold(wrapper)).toEqual(["Every 30 min", "Packet: not sent yet"]);
    });
  });

  describe("the Beacon group without a path", () => {
    it("has no Path row, whatever radios are on: each radio's path is in its own box", () => {
      for (const rows of [
        [FM(), HF(), FM3()],
        [FM({ enabled: false }), HF()],
        [FM({ removed: true, enabled: false }), FM3()],
      ]) {
        const { wrapper } = radiosPane(rows);
        expect(wrapper.find("[id^='set-radio-'][id$='-path']").exists()).toBe(false);
        expect(
          group(wrapper, "Beacon")
            ?.findAll(".field > label")
            .map((l) => l.text())
            .filter((text) => /path/i.test(text)),
        ).toEqual([]);
      }
    });

    it("has Travelling while a radio that is on does SmartBeaconing, and not for the Mercury radio alone", () => {
      const moving = { "gps/source": "gpsd" };
      const travelling = (wrapper: Wrapper) => wrapper.find("#set-beacon-travel").exists();
      expect(travelling(radiosPane([FM({ removed: true, enabled: false }), FM3()], moving).wrapper)).toBe(true);
      expect(travelling(radiosPane([FM({ enabled: false }), HF()], moving).wrapper)).toBe(false);
      expect(travelling(radiosPane([FM(), HF()], moving).wrapper)).toBe(true);
    });
  });
});

describe("BeaconPane: the comment and the status count what is left, as a message does", () => {
  const counterOf = (wrapper: Wrapper, id: string) =>
    wrapper.find(id).element.closest(".field")?.querySelector(".compose-left");
  const typeInto = async (wrapper: Wrapper, id: string, text: string) => {
    const input = wrapper.find<HTMLInputElement>(id);
    input.element.value = text;
    await input.trigger("input");
    return input.element.value;
  };

  it("has the counter of a message right of the Comment, of the 43 characters a comment may have, and of 36 with a power (the PHG extension)", async () => {
    const { wrapper } = pane();
    expect(counterOf(wrapper, "#set-station-comment")?.textContent).toBe("36 left");
    expect(counterOf(wrapper, "#set-station-comment")?.getAttribute("title")).toBe("36 of 43 characters left");
    expect(counterOf(wrapper, "#set-station-comment")?.className).toBe("compose-left mono");
    await typeInto(wrapper, "#set-radio-1-power_w", "5");
    expect(counterOf(wrapper, "#set-station-comment")?.textContent).toBe("29 left");
    expect(counterOf(wrapper, "#set-station-comment")?.getAttribute("title")).toBe("29 of 36 characters left");
  });

  it("takes no more than the comment may have: a paste is cut at the limit", async () => {
    const { wrapper } = pane({ "radio/1/power_w": "5" });
    expect(await typeInto(wrapper, "#set-station-comment", "z".repeat(50))).toBe("z".repeat(36));
    expect(counterOf(wrapper, "#set-station-comment")?.textContent).toBe("0 left");
  });

  it("shows a comment that became too long (a power was set after it) as it is, with how many are over, and lets it only be shortened", async () => {
    const long = "w".repeat(40);
    const { wrapper } = pane({ "radio/1/power_w": "5", "station/comment": long });
    expect(wrapper.find<HTMLInputElement>("#set-station-comment").element.value).toBe(long);
    expect(counterOf(wrapper, "#set-station-comment")?.textContent).toBe("4 over");
    expect(await typeInto(wrapper, "#set-station-comment", long + "w")).toBe(long);
    expect(await typeInto(wrapper, "#set-station-comment", long.slice(0, 39))).toBe(long.slice(0, 39));
  });

  it("counts the 55 characters of the status text and takes no more", async () => {
    const { wrapper } = pane({ "status/source": "text", "station/status": "QRV 145.500" });
    expect(counterOf(wrapper, "#set-station-status")?.textContent).toBe("44 left");
    expect(await typeInto(wrapper, "#set-station-status", "s".repeat(60))).toBe("s".repeat(55));
    expect(counterOf(wrapper, "#set-station-status")?.textContent).toBe("0 left");
  });

  it("counts a status made from the radio as the daemon checks it, the frequency and the mode at their widest", async () => {
    const { wrapper } = pane({ "status/source": "rig" });
    expect(counterOf(wrapper, "#set-status-template")?.textContent).toBe("32 left");
    expect(await typeInto(wrapper, "#set-status-template", "QRV {freq} {mode} " + "x".repeat(40))).toBe(
      "QRV {freq} {mode} " + "x".repeat(31),
    );
    expect(counterOf(wrapper, "#set-status-template")?.textContent).toBe("0 left");
  });
});
