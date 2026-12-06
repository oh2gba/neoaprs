// The rule for every status row of the page (StatusFold): the arrow, and a click that opens
// something, only when there is something behind it. A row that says "No beacon sent yet · next
// in 38 min" and opens nothing is a lie. This checks each component that makes a status row, with
// nothing behind it and with something; it fails for a new use of StatusFold that is not listed
// here, so that it gets its two cases.
import { mount } from "@vue/test-utils";
import { readdirSync, readFileSync } from "node:fs";
import { basename, resolve } from "node:path";
import { describe, expect, it } from "vitest";
import BeaconStatus from "@/components/BeaconStatus.vue";
import DigipeaterPane from "@/components/DigipeaterPane.vue";
import IgateStatus from "@/components/IgateStatus.vue";
import ObjectsQru from "@/components/ObjectsQru.vue";
import PskReportStatus from "@/components/PskReportStatus.vue";
import RadioStatus from "@/components/RadioStatus.vue";
import StatusReportRow from "@/components/StatusReportRow.vue";
import { fakeDaemon, withDaemon } from "@/test/context";
import { ago, configValues, fmRow, igateState, NOW, qruState, status } from "@/test/fixtures";

const SRC = resolve(__dirname, "..");
const later = new Date(NOW + 38 * 60_000).toISOString();

function vueFiles(dir: string): string[] {
  return readdirSync(dir, { withFileTypes: true }).flatMap((entry) =>
    entry.isDirectory()
      ? vueFiles(resolve(dir, entry.name))
      : entry.name.endsWith(".vue")
        ? [resolve(dir, entry.name)]
        : [],
  );
}

/** Each component that draws a StatusFold: a row with nothing behind it (null if it always has
 * something) and a row with something (null if it never has). */
const ROWS: Record<
  string,
  { bare: (() => ReturnType<typeof mount>) | null; full: (() => ReturnType<typeof mount>) | null }
> = {
  BeaconStatus: {
    bare: () =>
      mount(BeaconStatus, {
        props: { status: status({ beacon_interval_min: 60, beacon_next_due: later }), gps: null, values: {}, now: NOW },
      }),
    full: () =>
      mount(BeaconStatus, {
        props: {
          status: status({ beacon_interval_min: 60, beacon_next_due: later, beacon_last_sent: ago(240) }),
          gps: null,
          values: {},
          now: NOW,
        },
      }),
  },
  StatusReportRow: {
    bare: () =>
      mount(StatusReportRow, {
        props: { text: "", lastSent: null, minutes: "", rig: "unused", beaconOff: false, rxOnly: false, now: NOW },
      }),
    full: () =>
      mount(StatusReportRow, {
        props: { text: "", lastSent: null, minutes: "30", rig: "unused", beaconOff: false, rxOnly: false, now: NOW },
      }),
  },
  IgateStatus: {
    bare: null,
    full: () =>
      mount(IgateStatus, {
        props: {
          igate: igateState(),
          values: { "igate/server": "rotate.aprs2.net:14580", "map/radius_km": "50" },
          stations: 3,
        },
        global: withDaemon(fakeDaemon()),
      }),
  },
  ObjectsQru: {
    bare: null, // (it shows only once something was asked, and then the request is behind it)
    full: () => mount(ObjectsQru, { global: withDaemon(fakeDaemon({ qru: qruState() })) }),
  },
  PskReportStatus: {
    bare: () =>
      mount(PskReportStatus, {
        props: { row: { state: "off", last_at: null, last_count: 0, sent: 0, failed_at: null, reported: [] } },
      }),
    full: () =>
      mount(PskReportStatus, {
        props: {
          row: { state: "reporting", last_at: ago(60), last_count: 3, sent: 12, failed_at: null, reported: [] },
        },
      }),
  },
  RadioStatus: {
    bare: () => mount(RadioStatus, { props: { row: fmRow(), now: NOW } }),
    full: null,
  },
  // (the Repeating tab's RX only row)
  DigipeaterPane: {
    bare: () =>
      mount(DigipeaterPane, { global: withDaemon(fakeDaemon({ config: configValues(), receiveOnly: true })) }),
    full: null,
  },
};

describe("every status row", () => {
  it("is listed here: a component that draws a StatusFold and is not in the guard fails until it is", () => {
    const users = vueFiles(SRC)
      .filter((file) => !file.endsWith("StatusFold.vue") && readFileSync(file, "utf8").includes("<StatusFold"))
      .map((file) => basename(file, ".vue"));
    expect(users.sort()).toEqual(Object.keys(ROWS).sort());
  });

  for (const [name, { bare, full }] of Object.entries(ROWS)) {
    it(`${name} has the arrow when something is behind it`, () => {
      if (full === null) return; // (a row that never has anything behind it: a radio's status line)
      const wrapper = full();
      expect(wrapper.find("details.statusfold > summary.statushead").exists()).toBe(true);
      expect(wrapper.find(".statusflat").exists()).toBe(false);
      expect(wrapper.find(".disclosure-body").text().trim()).not.toBe("");
    });

    it(`${name} is a plain row, with no arrow and nothing to click, when nothing is behind it`, () => {
      if (bare === null) return; // (a row that always has something: the Terminal, the server and the filter)
      const wrapper = bare();
      expect(wrapper.find("details").exists()).toBe(false);
      expect(wrapper.find("summary").exists()).toBe(false);
      expect(wrapper.find(".statusfold.statusflat .tncstatus").text()).not.toBe("");
    });
  }

  it("is the Beacon row of the report: no beacon sent yet and the next in 38 min, and nothing opens", () => {
    const wrapper = ROWS["BeaconStatus"]?.bare?.();
    expect(wrapper?.find(".tncstatus").text()).toBe("No beacon sent yet · next in 38 min (every 60 min)");
    expect(wrapper?.find("details").exists()).toBe(false);
  });
});
