// Baseline: with the Packet radio alone, the Settings tab groups other than Radio, the Repeating
// tab (which has the Digipeater group the Settings tab had) and the My station tab draw the same
// ids and fields as with a single radio, and the header marks stay
// the same. Do not edit the expectations to make a change pass. What the radios' own settings
// changed is noted where it applies (radio 1's digipeater id is `set-radio-1-digipeat`; its path is a row of
// its own box, not of the My station tab; the antenna is a line of each radio's own, `set-radio-1-power_w`, under
// one head line, shown whatever the power).
import { mount } from "@vue/test-utils";
import { afterEach, describe, expect, it } from "vitest";
import AppHeader from "@/components/AppHeader.vue";
import DigipeaterPane from "@/components/DigipeaterPane.vue";
import SettingsForm from "@/components/SettingsForm.vue";
import { headerPills, type Link } from "@/lib/pills";
import type { Scope } from "@/lib/settings";
import { fakeDaemon, withDaemon, type Given } from "@/test/context";
import { pageRadios } from "@/lib/radios";
import type { RadioRow } from "@/protocol/protocol";
import { NOW, configValues, fmRow, hfRow, igateState, radioRow, radiosTopic } from "@/test/fixtures";

const pageRadiosOf = (...rows: RadioRow[]) => pageRadios(radiosTopic(...rows), null);

afterEach(() => localStorage.clear());

interface Box {
  legends: string[];
  ids: string[];
  fields: number;
}

/**
 * What each group other than Radio draws: its legends, the ids inside it (generated `v-N` ids and
 * the group body's own are left out) and the number of fields.
 */
function drawn(extra: Record<string, string>, scope: Scope | "repeating", more: Given = {}): Record<string, Box> {
  const own = (radio: boolean) =>
    Object.fromEntries(Object.entries(extra).filter(([key]) => key.startsWith("radio/") === radio));
  const daemon = fakeDaemon({ config: configValues(own(false), own(true)), ...more });
  const wrapper =
    scope === "repeating"
      ? mount(DigipeaterPane, { global: withDaemon(daemon) })
      : mount(SettingsForm, { props: { scope }, global: withDaemon(daemon) });
  const out: Record<string, Box> = {};
  for (const group of wrapper.findAll("form > fieldset")) {
    const title = group.find("legend").text();
    if (title === "Radio") continue;
    out[title] = {
      legends: group.findAll("legend").map((l) => l.text()),
      ids: group
        .findAll("[id]")
        .flatMap((e) =>
          /^(v-\d+|settings-group-.*)$/.test(e.attributes("id") ?? "") ? [] : [e.attributes("id") ?? ""],
        ),
      fields: group.findAll(".field").length,
    };
  }
  return out;
}

const box = (ids: string[], fields = ids.length, legends: string[] = []): Box => ({ legends, ids, fields });
const ANTENNA_FIELDS = ["power_w", "antenna_height_m", "antenna_gain_db", "antenna_direction"];
// the Antenna fold of radio 1: the head line and the radio's line
const ANTENNA = [
  ...ANTENNA_FIELDS.map((field) => `antenna-head-${field}`),
  "antenna-radio-1",
  ...ANTENNA_FIELDS.map((field) => `set-radio-1-${field}`),
];
const NOTIFICATIONS = box(
  [
    "set-messages-alert",
    "set-messages-chat_alert",
    "alert-sound",
    "alert-sound-name",
    "alert-test-sound",
    "alert-popup",
    "alert-test-popup",
    "alert-enable-popups",
    "set-messages-alert_command_on",
    "set-messages-alert_command",
  ],
  6,
  ["Notifications", "Notify me of", "In this browser", "On the NeoAPRS computer"],
);
const only = (title: string, ids: string[]): Box => box(ids, ids.length, [title]);
const SETTINGS_TAB = {
  // with Show Internet packets heard by radio, its third tick, and the button of the filter's window
  "Internet (APRS-IS)": only("Internet (APRS-IS)", [
    "set-igate-enabled",
    "set-igate-gate",
    "set-igate-show_gated",
    "set-igate-filter",
  ]),
  "Web page": only("Web page", ["set-web-network"]),
  Notifications: NOTIFICATIONS,
  // the radius, and in a box for each layer its source alone while None is chosen (the rows under it
  // come with a source)
  Map: box(["set-map-radius_km", "set-map-aircraft", "set-map-ships"], 3, ["Map", "Aircraft", "Ships"]),
  // with the switch of the project's server before Check now
  "Update check": only("Update check", ["set-update-server", "set-update-now"]),
  Help: box(["set-help-check"], 1, ["Help"]),
  // (Download logs is at the head of Neo's conversation)
  About: box([], 0, ["About"]),
};
// the Repeating tab (29 Nov 2026): the (i) of the Digipeater group is in its legend, and the list
// of what was repeated and passed is a group of the tab
const DIGIPEATER_TAB = {
  "Digipeater i": only("Digipeater i", ["set-radio-1-digipeat"]),
  "Repeated and passed": box([], 0, ["Repeated and passed"]),
};
const STATION = [
  "set-station-call",
  "set-station-call-ssid",
  "set-gps-source",
  "set-station-place",
  "set-station-symbol-change",
];

describe("the Settings tab and the My station tab with the Packet radio alone", () => {
  it("draw the groups other than Radio as they were before the Mercury radio", () => {
    expect(drawn({}, "settings")).toEqual(SETTINGS_TAB);
    expect(drawn({}, "repeating")).toEqual(DIGIPEATER_TAB);
  });

  it("draw them so with the Digipeater, the iGate and the network on, and the radio's states told", () => {
    const busy = {
      "radio/1/digipeat": "fillin",
      "igate/enabled": "true",
      "web/network": "true",
      "web/key": "abc",
      "web/https": "true",
      "map/radius_km": "50",
    };
    expect(drawn(busy, "settings", { igate: igateState() })).toEqual({
      ...SETTINGS_TAB,
      "Web page": box(["set-web-network", "set-web-key", "set-web-https"], 3, ["Web page"]),
    });
    expect(drawn(busy, "repeating", { igate: igateState() })).toEqual(DIGIPEATER_TAB);
  });

  it("draw the My station tab as before", () => {
    const fixed = {
      Station: box(STATION, 4, ["Station"]),
      Beacon: box(["set-beacon-interval_min", "set-station-comment", ...ANTENNA], 4, ["Beacon"]),
      Status: box(["set-status-source"], 1, ["Status"]),
    };
    expect(drawn({}, "beacon")).toEqual(fixed);
  });

  it("draw the My station tab of a moving station as before", () => {
    expect(drawn({ "gps/source": "serial", "radio/1/power_w": "5", "status/source": "rigctld" }, "beacon")).toEqual({
      Station: box(
        [
          "set-station-call",
          "set-station-call-ssid",
          "set-gps-source",
          "set-gps-device",
          "set-gps-baud",
          "set-station-symbol-change",
        ],
        5,
        ["Station"],
      ),
      Beacon: box(["set-beacon-interval_min", "set-beacon-travel", "set-station-comment"], 3, ["Beacon"]),
      Status: box(["set-status-source"], 1, ["Status"]),
    });
  });

  it("draw the My station tab of a fixed station with a power as before: the antenna", () => {
    expect(drawn({ "radio/1/power_w": "5", "beacon/interval_min": "0" }, "beacon")).toEqual({
      Station: box(STATION, 4, ["Station"]),
      Beacon: box(["set-beacon-interval_min", "set-station-comment", ...ANTENNA], 4, ["Beacon"]),
      Status: box(["set-status-source"], 1, ["Status"]),
    });
  });
});

// The header with the Packet radio alone: the marks with their words, titles and colours.
describe("the header with the Packet radio alone", () => {
  const marks = (link: Link, values: Record<string, string> = {}) => {
    const wrapper = mount(AppHeader, {
      props: { call: "OH2GBA", unread: 0, pills: headerPills(values, null, null, null, link) },
    });
    return wrapper.findAll(".headpills .tag:not(.headmail)").map((m) => [
      m.element.tagName,
      m.text(),
      m.attributes("title"),
      m
        .classes()
        .filter((c) => c.startsWith("tag-") || c.startsWith("pill-"))
        .join(" "),
    ]);
  };
  const open: Link = { connection: "open", radios: pageRadiosOf(fmRow()), now: NOW, inApp: false, told: true };

  it("is the Server mark and the radio's mark by its name, mint while connected, whether the Mercury radio's topic is there or not", () => {
    const today = [
      ["SPAN", "NeoAPRS", "The page is connected to NeoAPRS", "tag-ok pill-daemon"],
      ["BUTTON", "Packet", "Packet: connected. Settings → Radio", "tag-ok pill-radio"],
    ];
    expect(marks(open)).toEqual(today);
    expect(marks({ ...open, radios: pageRadiosOf(fmRow(), hfRow({ enabled: false, state: "stopped" })) })).toEqual(
      today,
    );
  });

  it("is the radio's mark on the warn plate with the state in words after its name: waiting, silent, not connected, searching", () => {
    const radio = (row: Parameters<typeof fmRow>[0] | null) =>
      marks({ ...open, radios: row === null ? [] : pageRadiosOf(fmRow(row)), told: row !== null })[1];
    expect(radio(null)).toEqual([
      "BUTTON",
      "Radio: waiting…",
      "No word from the radio yet. Settings → Radio",
      "tag-warn pill-radio",
    ]);
    // the title says the state in the page's words; "entering KISS" is no state of a radio's row
    expect(radio({ state: "waiting", problem: { code: "radio.not_connected", params: { name: "Packet" } } })).toEqual([
      "BUTTON",
      "Packet: not connected",
      "Not connected. Settings → Radio",
      "tag-warn pill-radio",
    ]);
    expect(radio({ state: "connecting", problem: { code: "radio.searching", params: {} } })?.[1]).toBe(
      "Packet: searching…",
    );
    expect(marks({ ...open, radios: pageRadiosOf(radioRow(1, "dummy")) })[1]).toEqual([
      "BUTTON",
      "Packet",
      "Dummy radio: made-up traffic, nothing goes on the air. Settings → Radio",
      "tag-dummy pill-radio",
    ]);
  });

  it("keeps the other marks of the station where they were, after the radio's mark, and none for RX only", () => {
    const rx = marks(open, { "station/transmit": "false" }).map((m) => m[1]);
    expect(rx).toEqual(["NeoAPRS", "Packet"]);
    const beaconOff = marks(open, { "beacon/interval_min": "0" }).map((m) => m[1]);
    expect(beaconOff).toEqual(["NeoAPRS", "Packet", "Beacon off"]);
  });
});
