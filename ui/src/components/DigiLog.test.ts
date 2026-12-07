import { flushPromises, mount } from "@vue/test-utils";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { afterEach, describe, expect, it } from "vitest";
import DigiLog from "@/components/DigiLog.vue";
import { setLocale } from "@/i18n";
import { digiReason } from "@/lib/digireason";
import { clockText } from "@/lib/format";
import { DIGILOG_TABLE } from "@/lib/layout";
import type { DigiLogRow } from "@/protocol/protocol";
import { fakeDaemon, tell, withDaemon, type FakeDaemon } from "@/test/context";
import { radioRow, radiosTopic } from "@/test/fixtures";
import { missingRoles } from "@/test/tableroles";
import { stubWidth } from "@/test/width";

const HERE = dirname(fileURLToPath(import.meta.url));
const RADIOS = radiosTopic(radioRow(1, "kenwood-tnc2"), radioRow(2, "mercury"));
const entry = (n: number, extra: Partial<DigiLogRow> = {}): [string, DigiLogRow] => [
  String(n),
  {
    at: `2026-11-29T10:${String(n % 60).padStart(2, "0")}:00Z`,
    kind: "repeated",
    heard_on: 1,
    sent_on: 1,
    source: `OH2X${n}`,
    path_in: "WIDE1-1,WIDE2-1",
    path_out: "OH2GBA*,WIDE2-1",
    what: "position",
    gateway: "",
    reason: null,
    params: {},
    ...extra,
  },
];
const log = (...entries: [string, DigiLogRow][]) => new Map(entries);

let width: ReturnType<typeof stubWidth> | undefined;
afterEach(() => {
  width?.restore();
  width = undefined;
  setLocale("en");
});

function make(daemon: FakeDaemon, room = 700) {
  width = stubWidth(room);
  return mount(DigiLog, { global: withDaemon(daemon), attachTo: document.body });
}
const cells = (wrapper: ReturnType<typeof make>, name: string) =>
  wrapper.findAll(`tr.digilog-row td.${name}`).map((td) => td.text());

describe("the list of what was repeated and passed", () => {
  it("is the list alone (the tab's group and the card give it its name), with the columns Time, Station, Kind, Radios, Path heard and Path sent", () => {
    const wrapper = make(fakeDaemon({ radios: RADIOS, digiLog: log(entry(1)) }));
    expect(wrapper.find("fieldset").exists()).toBe(false);
    expect(wrapper.findAll("th").map((th) => th.text())).toEqual([
      "Time",
      "Station",
      "Kind",
      "Radios",
      "Path heard",
      "Path sent",
    ]);
  });

  it("says what each packet was in the Packets list's words, and an ack, a reject and a bulletin in words of their own", () => {
    const whats = ["position", "message", "ack", "reject", "bulletin", "unreadable"] as const;
    const rows = log(...whats.map((what, i) => entry(i + 1, { what })));
    expect(cells(make(fakeDaemon({ radios: RADIOS, digiLog: rows })), "what")).toEqual([
      "Position report",
      "Message",
      "Ack",
      "Reject",
      "Bulletin",
      "Could not be read",
    ]);
  });

  it("has three kinds of row: repeated and passed alike, and one left unsent in the muted form, in italics, with why in place of the path sent", () => {
    const rows = log(
      entry(3, { kind: "repeated" }),
      entry(2, { kind: "passed", sent_on: 2, gateway: "OH2GBA-12", path_out: "OH2GBA-12*,WIDE2-1" }),
      entry(1, {
        kind: "filtered",
        sent_on: 2,
        gateway: "OH2GBA-12",
        path_out: "",
        reason: "duplicate",
        params: { sec: 12 },
      }),
    );
    const wrapper = make(fakeDaemon({ radios: RADIOS, digiLog: rows }));
    expect(wrapper.findAll("tr.digilog-row").map((row) => row.classes("digilog-filtered"))).toEqual([
      true,
      false,
      false,
    ]);
    const unsent = wrapper.findAll("tr.digilog-row")[0];
    expect(unsent?.find("td.path-out").text()).toBe("Not sent on: the same packet was heard or sent 12 s ago");
    expect(unsent?.find("td.path-out .mono").exists()).toBe(false);
    // the radio it was heard on and the one it would have gone to
    expect(unsent?.findAll("td.radios .tag").map((tag) => tag.text())).toEqual(["Packet", "Mercury"]);
    const style = readFileSync(join(HERE, "DigiLog.vue"), "utf-8");
    expect(style).toMatch(/tr\.digilog-filtered td \{\s*color: var\(--muted\);\s*font-style: italic;/);
  });

  it("names a gateway's call between the two radios of its rows, and none in a row of the digipeater", () => {
    const rows = log(entry(2, { kind: "passed", sent_on: 2, gateway: "OH2GBA-12" }), entry(1));
    const radios = make(fakeDaemon({ radios: RADIOS, digiLog: rows })).findAll("td.radios");
    expect(radios.map((td) => td.text().replace(/\s+/g, " "))).toEqual([
      "Packet → Packet",
      "Packet → OH2GBA-12 → Mercury",
    ]);
    expect(radios[1]?.find(".digilog-gateway").classes()).toContain("mono");
    expect(radios[0]?.find(".digilog-gateway").exists()).toBe(false);
  });

  it("lists the newest last, by the running number, with the time, the station and the paths heard and sent in mono", () => {
    const rows = log(
      entry(9, { at: "2026-11-29T10:09:00Z" }),
      entry(10, { at: "2026-11-29T10:10:00Z", path_in: "" }),
      entry(2, { at: "2026-11-29T10:02:00Z" }),
    );
    const wrapper = make(fakeDaemon({ radios: RADIOS, digiLog: rows }));
    expect(cells(wrapper, "source")).toEqual(["OH2X2", "OH2X9", "OH2X10"]);
    expect(cells(wrapper, "time")).toEqual(
      ["10:02:00Z", "10:09:00Z", "10:10:00Z"].map((at) => clockText(`2026-11-29T${at}`)),
    );
    expect(cells(wrapper, "path-in")).toEqual(["WIDE1-1,WIDE2-1", "WIDE1-1,WIDE2-1", ""]);
    expect(cells(wrapper, "path-out")).toEqual(["OH2GBA*,WIDE2-1", "OH2GBA*,WIDE2-1", "OH2GBA*,WIDE2-1"]);
    expect(wrapper.findAll("td.path-out .mono")).toHaveLength(3);
  });

  it("breaks a long path only between its hops, each kept whole with its comma, and reads as it was sent", () => {
    const path = "OH2RCH-2*,OH2RDK-7*,WIDE3-1,OH2GBA-12";
    const wrapper = make(fakeDaemon({ radios: RADIOS, digiLog: log(entry(1, { path_in: path })) }));
    const cell = wrapper.find("td.path-in");
    expect(cell.findAll(".nowrap").map((hop) => hop.text())).toEqual([
      "OH2RCH-2*,",
      "OH2RDK-7*,",
      "WIDE3-1,",
      "OH2GBA-12",
    ]);
    expect(cell.findAll("wbr")).toHaveLength(4);
    expect(cell.text()).toBe(path);
  });

  it("names the radio heard on and the radio sent on with their tags of the Packets list, a repeat on one radio and a pass through a gateway", () => {
    const rows = log(entry(1), entry(2, { kind: "passed", heard_on: 1, sent_on: 2 }));
    const wrapper = make(fakeDaemon({ radios: RADIOS, digiLog: rows }));
    const radios = wrapper.findAll("td.radios");
    expect(radios.map((td) => td.findAll(".tag").map((tag) => tag.text()))).toEqual([
      ["Packet", "Packet"],
      ["Packet", "Mercury"],
    ]);
    expect(radios[1]?.findAll(".tag").map((tag) => tag.classes()[1])).toEqual(["tag-neutral", "tag-hf"]);
    expect(radios[1]?.text().replace(/\s+/g, " ")).toBe("Packet → Mercury");
  });

  it("puts the two radios in the order and with the words of the language", () => {
    setLocale("en-XA");
    const wrapper = make(fakeDaemon({ radios: RADIOS, digiLog: log(entry(1, { kind: "passed", sent_on: 2 })) }));
    const cell = wrapper.find("td.radios");
    expect(cell.findAll(".tag")).toHaveLength(2);
    expect(cell.find(".digilog-between").exists()).toBe(true);
    expect(cell.text()).not.toMatch(/\{heard\}|\{sent\}/);
  });

  it("says once, quietly, that nothing was repeated or passed yet, before the daemon has told and when it has nothing", async () => {
    const daemon = fakeDaemon({ radios: RADIOS, digiLog: null });
    const wrapper = make(daemon);
    expect(wrapper.findAll("tbody td.empty").map((td) => td.text())).toEqual(["Nothing repeated or passed yet."]);
    await tell(daemon, { digiLog: new Map() });
    expect(wrapper.findAll("tbody tr")).toHaveLength(1);
    expect(wrapper.find("tbody td.empty").attributes("colspan")).toBe("6");
  });

  it("shows the 200 the daemon keeps, and takes a new one in at the bottom", async () => {
    const kept = log(...Array.from({ length: 200 }, (_, i) => entry(i + 1)));
    const daemon = fakeDaemon({ radios: RADIOS, digiLog: kept });
    const wrapper = make(daemon);
    expect(wrapper.findAll("tr.digilog-row")).toHaveLength(200);
    await tell(daemon, { digiLog: log(...Array.from({ length: 200 }, (_, i) => entry(i + 2))) });
    expect(wrapper.findAll("tr.digilog-row")).toHaveLength(200);
    expect(cells(wrapper, "source")[0]).toBe("OH2X2");
    expect(cells(wrapper, "source").at(-1)).toBe("OH2X201");
  });

  it("keeps the rows under the pointer where they are: one that comes meanwhile waits until the pointer leaves the list", async () => {
    const daemon = fakeDaemon({ radios: RADIOS, digiLog: log(entry(1)) });
    const wrapper = make(daemon);
    await wrapper.find("tbody").trigger("pointerenter");
    await tell(daemon, { digiLog: log(entry(1), entry(2)) });
    expect(cells(wrapper, "source")).toEqual(["OH2X1"]);
    await wrapper.find("tbody").trigger("pointerleave");
    expect(cells(wrapper, "source")).toEqual(["OH2X1", "OH2X2"]);
    await tell(daemon, { digiLog: log(entry(1), entry(2), entry(3)) });
    expect(cells(wrapper, "source")).toEqual(["OH2X1", "OH2X2", "OH2X3"]);
  });

  it("is followed to its end as rows come, the newest at the bottom, unless the reader scrolled up", async () => {
    const daemon = fakeDaemon({ radios: RADIOS, digiLog: log(entry(1)) });
    const wrapper = make(daemon);
    const box = wrapper.find<HTMLElement>(".digilog-wrap").element;
    Object.defineProperty(box, "scrollHeight", { configurable: true, value: 900 });
    Object.defineProperty(box, "clientHeight", { configurable: true, value: 100 });
    await flushPromises();
    await new Promise((done) => requestAnimationFrame(done));
    expect(box.scrollTop).toBe(900);
    box.scrollTop = 10;
    box.dispatchEvent(new Event("scroll"));
    await tell(daemon, { digiLog: log(entry(1), entry(2)) });
    await flushPromises();
    expect(box.scrollTop).toBe(10);
    expect(cells(wrapper, "source").at(-1)).toBe("OH2X2");
    box.scrollTop = 800;
    box.dispatchEvent(new Event("scroll"));
    await tell(daemon, { digiLog: log(entry(1), entry(2), entry(3)) });
    await flushPromises();
    expect(box.scrollTop).toBe(900);
    expect(cells(wrapper, "source").at(-1)).toBe("OH2X3");
  });

  it("lets the rows that waited in when the list is hidden under a still pointer", async () => {
    const daemon = fakeDaemon({ radios: RADIOS, digiLog: log(entry(1)) });
    const wrapper = make(daemon);
    await wrapper.find("tbody").trigger("pointerenter");
    await tell(daemon, { digiLog: log(entry(1), entry(2)) });
    expect(cells(wrapper, "source")).toEqual(["OH2X1"]);
    width?.set(0);
    await wrapper.vm.$nextTick();
    expect(cells(wrapper, "source")).toEqual(["OH2X1", "OH2X2"]);
    width?.set(700);
    await tell(daemon, { digiLog: log(entry(1), entry(2), entry(3)) });
    expect(cells(wrapper, "source")).toEqual(["OH2X1", "OH2X2", "OH2X3"]);
  });

  it("is one block per packet where the list is narrower than its table needs, each path with its name", async () => {
    const wrapper = make(fakeDaemon({ radios: RADIOS, digiLog: log(entry(1)) }), DIGILOG_TABLE - 1);
    await wrapper.vm.$nextTick();
    expect(wrapper.find("table").classes()).toContain("stacked");
    expect(wrapper.find("thead").classes()).toContain("sr-only");
    expect(wrapper.find("td.path-in .digilog-label").text()).toBe("Path heard");
    expect(wrapper.find("td.path-out .digilog-label").text()).toBe("Path sent");
    width?.set(DIGILOG_TABLE);
    await wrapper.vm.$nextTick();
    expect(wrapper.find("table").classes()).not.toContain("stacked");
    expect(wrapper.find(".digilog-label").exists()).toBe(false);
  });

  it("keeps the meaning of a table for a screen reader when it is one block per packet", async () => {
    const wrapper = make(fakeDaemon({ radios: RADIOS, digiLog: log(entry(1)) }), DIGILOG_TABLE - 1);
    await wrapper.vm.$nextTick();
    expect(wrapper.find("table").classes()).toContain("stacked");
    expect(missingRoles(wrapper.find("table"))).toEqual([]);
  });

  it("says why a packet was left unsent, and that a repeat used its path up, in the column of the path sent", () => {
    const rows = log(
      entry(2, {
        kind: "filtered",
        path_out: "",
        reason: "position_still",
        params: { min: 7, every: 15, m: 100 },
      }),
      entry(3, { kind: "filtered", path_out: "", reason: "kind_soon", params: { kind: "weather", min: 4, every: 15 } }),
      entry(4, { path_out: "OH2GBA*", reason: "trapped", params: { hops: 5 } }),
    );
    const wrapper = make(fakeDaemon({ radios: RADIOS, digiLog: rows }));
    expect(wrapper.findAll("tr.digilog-row td.path-out .mono").map((path) => path.text())).toEqual(["OH2GBA*"]);
    expect(wrapper.findAll("tr.digilog-row td.path-out .digilog-reason").map((why) => why.text())).toEqual([
      "Not sent on: it moved less than 100 m, and its position was sent on 7 min ago (one every 15 min while it stands still)",
      "Not sent on: its weather report was sent on 4 min ago (one every 15 min)",
      "Its path asked for 5 hops: repeated once, with no hops left for the next station",
    ]);
    setLocale("fi");
    expect(digiReason({ reason: "station_full", params: { call: "OH2XYZ" } })).toBe(
      "Ei välitetty: asemalta OH2XYZ on välitetty toistaiseksi tarpeeksi paketteja",
    );
    expect(digiReason({ reason: null, params: {} })).toBe("");
  });

  it("says Not sent on, without figures, for a reason whose values are missing and for a code it does not know", () => {
    expect(digiReason({ reason: "kind_soon", params: { kind: "weather" } })).toBe("Not sent on");
    expect(digiReason({ reason: "too_long", params: {} })).toBe("Not sent on");
    expect(digiReason({ reason: "kind_soon", params: {} })).toBe("Not sent on");
    expect(digiReason({ reason: "something_new" as DigiLogRow["reason"], params: {} })).toBe("Not sent on");
    expect(digiReason({ reason: "trapped", params: {} })).toBe("");
  });
});
