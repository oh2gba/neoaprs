import { flushPromises, mount } from "@vue/test-utils";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import PacketsCard from "@/components/PacketsCard.vue";
import PacketsLog from "@/components/PacketsLog.vue";
import { clockText } from "@/lib/format";
import { forgetPacketColumns, usePacketFilter, usePacketsRaw } from "@/composables/usePacketFilter";
import { PACKETS_PARTS_TABLE, PACKETS_TABLE } from "@/lib/layout";
import { cssRule } from "@/test/css";
import type { DecodedPosition, RadioRow } from "@/protocol/protocol";
import { fakeDaemon, withDaemon } from "@/test/context";
import { ago, packet as made, radioRow, radiosTopic } from "@/test/fixtures";
import { stubWidth } from "@/test/width";
import { missingRoles } from "@/test/tableroles";
import { expectTabInfo } from "@/test/boxhead";

/** A packet a minute after the one before it, so that none is a further copy of another. */
const packet = (id: number, extra: Parameters<typeof made>[1] = {}) =>
  made(id, { heard_at: ago(5000 - 60 * id), ...extra });

const packets = new Map([
  ["1", packet(1, { source: "OH2RDG" })],
  [
    "2",
    packet(2, {
      source: "OH2PU-9",
      kind: "status",
      tnc2: "OH2PU-9>APOTC1:>on air",
      decoded: { type: "status", text: "status two", timestamp: null, locator: null, frequency: null },
    }),
  ],
  ["3", packet(3, { source: "OH2GBA", direction: "out", tnc2: "OH2GBA>APZNEO:!6007.47N/02429.82E- our beacon" })],
]);

beforeEach(() => {
  localStorage.removeItem("NeoAPRS.packetshidden");
  localStorage.removeItem("NeoAPRS.packetswidths");
  forgetPacketColumns();
});

afterEach(() => {
  usePacketFilter().value = "";
  usePacketsRaw().value = false;
});

describe("PacketsLog", () => {
  it("has the (i) of the tab beside the title of its first box, Filter, which says what the list is", async () => {
    const wrapper = mount(PacketsLog, { props: { packets } });
    const legend = expectTabInfo(wrapper, "Filter", "About the packets");
    await legend.find(".info-toggle").trigger("click");
    expect(legend.find(".info-text").text()).toContain(
      "Every packet heard (in) or sent by you (out), as it went over the air.",
    );
  });

  it("takes what is typed on the tab into the filter, as the Stations tab does, but not in a card", () => {
    const key = (): boolean => document.body.dispatchEvent(new KeyboardEvent("keydown", { key: "o", bubbles: true }));
    const card = mount(PacketsLog, { props: { packets, inCard: true }, attachTo: document.body });
    key();
    expect(document.activeElement).not.toBe(card.find("input[type='search']").element);
    card.unmount();
    const tab = mount(PacketsLog, { props: { packets }, attachTo: document.body });
    key();
    expect(document.activeElement).toBe(tab.find("input[type='search']").element);
    tab.unmount();
  });

  it("has the filter in a group box with the legend Filter, as the Stations tab has its filters", () => {
    const wrapper = mount(PacketsLog, { props: { packets } });
    const box = wrapper.find(".tablepane > fieldset.filters");
    expect(box.find("legend > span").text()).toBe("Filter");
    expect(box.find("input[type='search']").attributes("placeholder")).toBe("Call, text, kind");
  });

  it("lists the newest packet last, each in its parts: the source as sent, the type in one word, the data after it", () => {
    const rows = mount(PacketsLog, { props: { packets } }).findAll("tbody tr");
    expect(rows).toHaveLength(3);
    const parts = (n: number) => ["source", "type", "data"].map((cell) => rows[n]?.find(`td.${cell}`).text());
    expect(parts(0)).toEqual(["OH2RDG", "Position", "6007.47NN02429.82E#"]);
    expect(parts(1)).toEqual(["OH2PU-9", "Status", "on air"]);
    expect(parts(2)).toEqual(["OH2GBA", "Position", "6007.47N/02429.82E- our beacon"]);
  });

  it("has the columns Time, Via, Source, Destination, Path, Type and Data: no Dir, no Route, no Summary, no whole line", () => {
    const wrapper = mount(PacketsLog, { props: { packets } });
    expect(wrapper.findAll("thead th").map((th) => th.text())).toEqual([
      "Time",
      "Via",
      "Source",
      "Destination",
      "Path",
      "Type",
      "Data",
    ]);
    expect(wrapper.find("tr.packet-row").findAll("td")).toHaveLength(7);
    expect(wrapper.find("td.dir").exists()).toBe(false);
    expect(wrapper.find("td.route-cell").exists()).toBe(false);
    expect(wrapper.find("td.summary").exists()).toBe(false);
    expect(wrapper.text()).not.toContain("OH2RDG>APN391");
  });

  it("names the destination by the program or radio it stands for, with the code as its title, else gives the code as sent", () => {
    const wrapper = mount(PacketsLog, {
      props: {
        packets: new Map([
          ["1", packet(1, { destination: "APDR16", device: "APRSdroid" })],
          ["2", packet(2, { destination: "S32UVT" })],
        ]),
      },
    });
    const cells = wrapper.findAll("td.destination");
    expect(cells.map((td) => td.text())).toEqual(["APRSdroid", "S32UVT"]);
    expect(cells.map((td) => td.attributes("title"))).toEqual(["APDR16", undefined]);
    expect(cells.map((td) => td.classes().includes("mono"))).toEqual([false, true]);
  });

  it("shows a Mic-E packet by the radio it names or Mic-E as destination, and its comment and status as data", () => {
    const base = packet(1).decoded as DecodedPosition;
    const mice = (id: number, device: string, comment: string) =>
      packet(id, {
        destination: "S32UVT",
        device,
        tnc2: `OH2LRA-5>S32UVT:\`(_f\u00e9Oj/>=x`,
        decoded: { ...base, comment },
      });
    const wrapper = mount(PacketsLog, {
      props: {
        packets: new Map([
          ["1", mice(1, "Kenwood TH-D74", "Mic-E: En Route - Hello")],
          ["2", mice(2, "Mic-E", "")],
        ]),
      },
    });
    expect(wrapper.findAll("td.destination").map((td) => td.text())).toEqual(["Kenwood TH-D74", "Mic-E"]);
    expect(wrapper.findAll("td.data").map((td) => td.text())).toEqual(["Mic-E: En Route - Hello", ""]);
  });

  it("draws the path as blocks only there: a hop each, waves on the one with the *, an outline for one not used yet; Direct and Internet as one block", () => {
    const wrapper = mount(PacketsLog, {
      props: {
        packets: new Map([
          ["1", packet(1, { path: ["OH2RDK-7", "OH2RCH-2*", "WIDE2-1"] })],
          ["2", packet(2, { path: [] })],
          ["3", packet(3, { via: "is", path: ["TCPIP*", "qAC", "T2FINLAND"] })],
          ["4", packet(4, { direction: "out", path: ["WIDE1-1", "WIDE2-1"] })],
        ]),
      },
    });
    const paths = wrapper.findAll("td.path");
    const hops = (n: number) => paths[n]?.findAll(".hop").map((hop) => [hop.text(), hop.classes().join(" ")]);
    expect(hops(0)).toEqual([
      ["OH2RDK-7", "hop call used"],
      ["OH2RCH-2", "hop call now"],
      ["WIDE2-1", "hop call left"],
    ]);
    expect(hops(1)).toEqual([["Direct", "hop"]]);
    expect(hops(2)).toEqual([["Internet", "hop"]]);
    expect(hops(3)).toEqual([
      ["WIDE1-1", "hop call left"],
      ["WIDE2-1", "hop call left"],
    ]);
    expect(paths[0]?.findAll(".hop svg.waves")).toHaveLength(1);
    expect(paths[0]?.find(".hop.now svg.waves").attributes("aria-hidden")).toBe("true");
    expect(wrapper.findAll(".hop").every((hop) => hop.element.closest("td.path") !== null)).toBe(true);
  });

  it("colours a hop in the path colour, light and dark, a hop not used yet as a dashed outline, and cuts the data at the end of the line", () => {
    const hop = cssRule(".hop");
    expect(hop).toMatch(/background:\s*var\(--hop\)/);
    expect(hop).toMatch(/color:\s*var\(--hop-text\)/);
    const left = cssRule(".hop.left");
    expect(left).toMatch(/background:\s*transparent/);
    expect(left).toMatch(/border-style:\s*dashed/);
    const data = cssRule(".grid.packets.parts td.data");
    expect(data).toMatch(/text-overflow:\s*ellipsis/);
    expect(data).toMatch(/white-space:\s*nowrap/);
    expect(data).toMatch(/max-width:\s*0/);
  });

  it("has a Via column with how every packet came: the radio's name for the radio's and for ours (Packet, also with one radio on), iGate, Internet; with what it means as the title (ours: sent on it)", () => {
    const wrapper = mount(PacketsLog, {
      global: withDaemon(fakeDaemon()),
      props: {
        packets: new Map([
          ["1", packet(1)],
          [
            "2",
            packet(2, {
              via: "rf-gated",
              gate: "OH7JHF-1",
              source: "OH7JHF-1",
              route: "via OH7JHF-1 (internet) → OH2RCH-3",
            }),
          ],
          [
            "3",
            packet(3, {
              via: "is",
              route: "",
              path: ["TCPIP*", "qAC", "T2FINLAND"],
              source: "OH2ABC",
              tnc2: "OH2ABC>APRS,TCPIP*,qAC,T2FINLAND:>x",
            }),
          ],
          ["4", packet(4, { direction: "out", route: "" })],
          ["5", packet(5, { via: "dummy", source: "QDUMMY-1" })],
        ]),
      },
    });
    const cells = wrapper.findAll("tbody tr").map((tr) => tr.find("td.via"));
    expect(cells.map((td) => td.text())).toEqual(["Packet", "iGate", "Internet", "Packet", "Dummy"]);
    expect(cells.map((td) => td.attributes("title"))).toEqual([
      "Heard on radio Packet",
      "Heard on the radio from an iGate, which took it from the internet; Heard on radio Packet",
      "Received over the internet (APRS-IS), not on the radio",
      "Sent on radio Packet",
      "Made up by the Dummy radio, which is no real radio",
    ]);
    expect(cells.map((td) => td.classes().includes("internet"))).toEqual([false, false, true, false, false]);
    expect(cssRule(".grid.packets td.via.internet .tag")).toMatch(/font-style:\s*italic/);
    expect(wrapper.findAll("td.via .tag").map((t) => t.classes()[1])).toEqual([
      "tag-neutral",
      "tag-neutral",
      "tag-info",
      "tag-neutral",
      "tag-dummy",
    ]);
  });

  it("marks a packet heard on the Mercury radio with a tag of its own, apart from the Packet radio's: Packet and Mercury", () => {
    const today = radiosTopic(
      radioRow(1, "kenwood-tnc2"),
      radioRow(2, "mercury", { enabled: false, state: "stopped" }),
    );
    const wrapper = mount(PacketsLog, {
      global: withDaemon(fakeDaemon({ radios: today })),
      props: {
        packets: new Map([
          ["1", packet(1, { radio_id: 1 })],
          ["2", packet(2, { radio_id: 2 })],
        ]),
      },
    });
    const tags = wrapper.findAll("td.via .tag");
    expect(tags.map((t) => t.text())).toEqual(["Packet", "Mercury"]);
    expect(tags.map((t) => t.classes()[1])).toEqual(["tag-neutral", "tag-hf"]);
  });

  it("filters by the channel too: Internet finds the packets of the internet, Packet the radio's, RF no longer anything", async () => {
    const wrapper = mount(PacketsLog, {
      global: withDaemon(fakeDaemon()),
      props: {
        packets: new Map([
          ["1", packet(1)],
          ["2", packet(2, { via: "is", route: "" })],
        ]),
      },
    });
    await wrapper.find("input[type='search']").setValue("Internet");
    expect(wrapper.findAll("tbody tr.packet-row")).toHaveLength(1);
    await wrapper.find("input[type='search']").setValue("igate");
    expect(wrapper.findAll("tbody tr.packet-row")).toHaveLength(0);
    await wrapper.find("input[type='search']").setValue("packet");
    expect(wrapper.findAll("td.via").map((cell) => cell.text())).toEqual(["Packet"]);
    await wrapper.find("input[type='search']").setValue("rf");
    expect(wrapper.findAll("tbody tr.packet-row")).toHaveLength(0);
  });

  it("filters by the route too", async () => {
    const wrapper = mount(PacketsLog, {
      props: {
        packets: new Map([
          ["1", packet(1, { route: "direct" })],
          ["2", packet(2, { route: "via OH2RCH-2" })],
        ]),
      },
    });
    await wrapper.find("input").setValue("direct");
    expect(wrapper.findAll("tbody tr")).toHaveLength(1);
  });

  it("has the packets in a box Packets under Filter, the count right after its title and no loose foot line", () => {
    const wrapper = mount(PacketsLog, { props: { packets } });
    const box = wrapper.find(".tablepane > fieldset.listbox");
    expect(box.find("legend > span").text()).toBe("Packets");
    expect([...box.find("legend").element.children].map((child) => child.className)).toEqual(["", "boxcount"]);
    expect(box.find("legend > .boxcount").text()).toBe("3 of 3 packets");
    expect(box.find(".scroll .packet-row").exists()).toBe(true);
    expect(wrapper.find(".foot").exists()).toBe(false);
    expect(box.attributes("aria-labelledby")).toBe(box.find("legend > span").attributes("id"));
    expect(cssRule(".boxhead-end")).not.toMatch(/position:\s*absolute/);
    expect(cssRule(".tablepane fieldset.listbox")).toMatch(/position:\s*relative/);
  });

  it("in the Packets card, whose head is Packets already, has the lines under Filter with no box Packets, the count in Filter's head", () => {
    const wrapper = mount(PacketsLog, { props: { packets, inCard: true } });
    expect(wrapper.findAll("fieldset")).toHaveLength(1);
    expect(wrapper.find("fieldset.listbox").exists()).toBe(false);
    const head = wrapper.find("fieldset.filters > legend");
    expect([...head.element.children].map((child) => child.className)).toEqual(["", "infotip", "boxcount"]);
    expect(head.find(".boxcount").text()).toBe("3 of 3 packets");
    expect(wrapper.find(".tablepane > .cardlines > .scroll .packet-row").exists()).toBe(true);
    expect(cssRule(".cardlines")).toMatch(/flex:\s*1/);
  });

  it("is so in the card on the map: the card's head is the one title Packets", () => {
    const card = mount(PacketsCard, { props: { packets }, global: withDaemon(fakeDaemon()) });
    expect(card.find(".card-head .card-call").text()).toBe("Packets");
    expect(card.findAll("legend > span:first-child").map((title) => title.text())).toEqual(["Filter"]);
    expect(card.find("legend .boxcount").text()).toBe("3 of 3 packets");
  });

  it("filters by the text of the box", async () => {
    const wrapper = mount(PacketsLog, { props: { packets } });
    await wrapper.find("input").setValue("on air");
    expect(wrapper.findAll("tbody tr")).toHaveLength(1);
    expect(wrapper.find(".boxcount").text()).toBe("1 of 3 packets");
  });

  it("has one filter for the page: the tab and the card over the map show the same list, and one opened later starts with the text", async () => {
    const tab = mount(PacketsLog, { props: { packets } });
    const card = mount(PacketsLog, { props: { packets } });
    await tab.find("input").setValue("on air");
    expect(card.find(".boxcount").text()).toBe("1 of 3 packets");
    expect((card.find("input").element as HTMLInputElement).value).toBe("on air");
    const later = mount(PacketsLog, { props: { packets } });
    expect(later.find(".boxcount").text()).toBe("1 of 3 packets");
  });

  it("shows a readable summary on a click, no raw JSON, and hides it on the next", async () => {
    const wrapper = mount(PacketsLog, { props: { packets } });
    expect(wrapper.find(".packet-detail").exists()).toBe(false);
    await wrapper.findAll("tbody tr")[2]?.trigger("click");
    const facts = Object.fromEntries(
      wrapper.findAll(".packet-detail dt").map((dt) => [dt.text(), dt.element.nextElementSibling?.textContent?.trim()]),
    );
    expect(facts["From"]).toBe("OH2GBA");
    expect(facts["Kind"]).toBe("Position report");
    expect(facts["Position"]).toBe("60.12000 N 24.49000 E");
    expect(wrapper.find(".packet-detail details").exists()).toBe(false);
    expect(wrapper.find(".packet-detail pre").exists()).toBe(false);
    expect(wrapper.find(".packet-detail").text()).not.toContain("{");
    await wrapper.findAll("tbody tr")[2]?.trigger("click");
    expect(wrapper.find(".packet-detail").exists()).toBe(false);
  });

  it("never breaks a callsign in a route in the detail: the line breaks between the words only", async () => {
    const wrapper = mount(PacketsLog, { props: { packets: new Map([["1", packet(1, { route: "via OH2RCH-2" })]]) } });
    expect(cssRule(".grid .route-cell")).not.toMatch(/break-all|anywhere/);
    await wrapper.find("tbody tr").trigger("click");
    expect(
      wrapper
        .find(".packet-detail .route")
        .findAll(".nowrap")
        .map((w) => w.text()),
    ).toEqual(["via", "OH2RCH-2"]);
  });
  it("says in the detail that a time in the packet is the sender's local time", async () => {
    const base = packet(1);
    const local = {
      ...base,
      decoded: { ...base.decoded, timestamp: "2026-10-09T23:45:00.000000Z", timestamp_local: true },
    } as typeof base;
    const wrapper = mount(PacketsLog, { props: { packets: new Map([["1", local]]) } });
    await wrapper.find("tbody tr").trigger("click");
    const labels = (w: ReturnType<typeof mount>) => w.findAll(".packet-detail dt").map((dt) => dt.text());
    const sent = wrapper.findAll(".packet-detail dt").find((dt) => dt.text() === "Time in the packet");
    expect(sent?.element.nextElementSibling?.textContent?.trim()).toBe("09 23:45 local");
    const plain = mount(PacketsLog, { props: { packets: new Map([["1", base]]) } });
    await plain.find("tbody tr").trigger("click");
    expect(labels(plain)).not.toContain("Time in the packet");
  });
  it("keeps the detail of a packet open while newer ones arrive", async () => {
    const live = new Map(packets);
    const wrapper = mount(PacketsLog, { props: { packets: live } });
    await wrapper.findAll("tbody tr")[1]?.trigger("click"); // packet 2
    await wrapper.setProps({
      packets: new Map([...live, ["4", packet(4, { tnc2: "OH2NEW>APRS:!6007.47N/02429.82E- newer" })]]),
    });
    expect(wrapper.find(".packet-detail").exists()).toBe(true);
    expect(wrapper.findAll("tbody tr").at(-1)?.text()).toContain("newer");
  });

  it("is scrolled to its end, the newest packet, when shown and when packets come, unless the reader scrolled up", async () => {
    const wrapper = mount(PacketsLog, { props: { packets }, attachTo: document.body });
    const box = wrapper.find<HTMLElement>(".scroll").element;
    Object.defineProperty(box, "scrollHeight", { configurable: true, value: 900 });
    Object.defineProperty(box, "clientHeight", { configurable: true, value: 100 });
    await flushPromises();
    await new Promise((done) => requestAnimationFrame(done));
    expect(box.scrollTop).toBe(900);
    box.scrollTop = 10;
    box.dispatchEvent(new Event("scroll"));
    await wrapper.setProps({ packets: new Map([...packets, ["4", packet(4)]]) });
    await flushPromises();
    expect(box.scrollTop).toBe(10);
    box.scrollTop = 800;
    box.dispatchEvent(new Event("scroll"));
    await wrapper.setProps({ packets: new Map([...packets, ["4", packet(4)], ["5", packet(5)]]) });
    await flushPromises();
    expect(box.scrollTop).toBe(900);
    wrapper.unmount();
  });
});

describe("PacketsLog: one line for each packet and radio", () => {
  const at = (seconds: number) => ago(1000 - seconds);
  const copy = (id: number, seconds: number, extra: Parameters<typeof made>[1] = {}) =>
    made(id, {
      heard_at: at(seconds),
      source: "OH2GBA",
      ...extra,
      tnc2: `OH2GBA>APZNEO${extra.path ? `,${extra.path.join(",")}` : ""}:!6007.47N/02429.82E- hi`,
    });
  const log = (...rows: ReturnType<typeof copy>[]) =>
    mount(PacketsLog, { props: { packets: new Map(rows.map((row) => [String(row.id), row])) } });
  const paths = (wrapper: ReturnType<typeof log>) =>
    wrapper.findAll("tr.packet-row").map((row) => row.findAll(".hop").map((hop) => hop.text()));

  it("makes no new line of a further copy within 30 seconds: the line keeps its place and time and takes the newest copy's path", () => {
    const wrapper = log(
      copy(1, 0, { direction: "out", path: ["WIDE1-1", "WIDE2-1"] }),
      copy(2, 3, { path: ["OH2RCH-2*", "WIDE2-1"] }),
      copy(3, 9, { path: ["OH2RDK-7*", "WIDE2-1"] }),
    );
    expect(wrapper.findAll("tr.packet-row")).toHaveLength(1);
    expect(paths(wrapper)).toEqual([["OH2RDK-7", "WIDE2-1"]]);
    expect(wrapper.find("td.time").text()).toBe(clockText(at(0)));
    expect(wrapper.find("tr.packet-row").classes()).toContain("out");
  });

  it("shows no in or out mark", () => {
    const wrapper = log(copy(1, 0, { direction: "out" }), copy(2, 20));
    expect(wrapper.find("td.dir").exists()).toBe(false);
    expect(wrapper.text()).not.toMatch(/\b(in|out)\b/);
  });

  it("makes a line of a copy after 30 seconds, of another content, and of another radio", () => {
    expect(log(copy(1, 0), copy(2, 31)).findAll("tr.packet-row")).toHaveLength(2);
    expect(log(copy(1, 0), copy(2, 5, { radio_id: 2 })).findAll("tr.packet-row")).toHaveLength(2);
    const other = made(2, { heard_at: at(5), source: "OH2GBA", tnc2: "OH2GBA>APZNEO:!6007.47N/02429.82E- other" });
    expect(log(copy(1, 0), other).findAll("tr.packet-row")).toHaveLength(2);
  });

  it("counts the 30 seconds from the line's first copy: the copy at 40 seconds starts the next line", () => {
    const wrapper = log(copy(1, 0), copy(2, 10), copy(3, 20), copy(4, 30), copy(5, 40));
    expect(wrapper.findAll("tr.packet-row")).toHaveLength(2);
  });

  it("keeps every copy as its own line with Show raw ticked", async () => {
    const wrapper = log(copy(1, 0, { direction: "out" }), copy(2, 3), copy(3, 9));
    await wrapper.find(".packets-raw input").setValue(true);
    expect(wrapper.findAll("tr.packet-row")).toHaveLength(3);
    expect(wrapper.findAll("td.dir").map((td) => td.text())).toEqual(["out", "in", "in"]);
  });
});

describe("PacketsLog Show raw", () => {
  const tick = (wrapper: ReturnType<typeof mount>) => wrapper.find("fieldset.filters .toolbar label.check input");

  it("is a tick box in the filter box, after the filter field and before Columns, the box's only other controls, unticked at first", () => {
    const wrapper = mount(PacketsLog, { props: { packets } });
    const label = wrapper.find("fieldset.filters .toolbar label.check");
    expect(label.text()).toBe("Show raw");
    expect(label.element.previousElementSibling?.matches("input[type='search']")).toBe(true);
    expect(wrapper.findAll("fieldset.filters .toolbar button").map((b) => b.text())).toEqual(["Columns"]);
    expect(label.element.nextElementSibling?.classList.contains("packetcols")).toBe(true);
    expect((tick(wrapper).element as HTMLInputElement).checked).toBe(false);
  });

  it("ticked, has the columns Time, Dir, Via and Packet, each line the raw packet and nothing else; unticked, the parts again", async () => {
    const wrapper = mount(PacketsLog, { props: { packets } });
    await tick(wrapper).setValue(true);
    expect(wrapper.findAll("thead th").map((th) => th.text())).toEqual(["Time", "Dir", "Via", "Packet"]);
    const row = wrapper.findAll("tr.packet-row")[0];
    expect(row?.findAll("td")).toHaveLength(4);
    expect(row?.find("td.line").text()).toBe("OH2RDG>APN391,OH2RCH-2*:!6007.47NN02429.82E#");
    expect(wrapper.find(".hop").exists()).toBe(false);
    await row?.trigger("click");
    expect(wrapper.find("tr.detail td").attributes("colspan")).toBe("4");
    expect(wrapper.find("tr.detail .packet-detail").exists()).toBe(true);
    await tick(wrapper).setValue(false);
    expect(wrapper.findAll("thead th")).toHaveLength(7);
    expect(wrapper.find("tr.detail td").attributes("colspan")).toBe("7");
  });

  it("is remembered on this device and is one for the tab and the card", async () => {
    const tab = mount(PacketsLog, { props: { packets } });
    const card = mount(PacketsLog, { props: { packets } });
    await tick(tab).setValue(true);
    expect(localStorage.getItem("NeoAPRS.packetsraw")).toBe("raw");
    expect(card.findAll("thead th")).toHaveLength(4);
    expect((tick(card).element as HTMLInputElement).checked).toBe(true);
    await tick(card).setValue(false);
    expect(localStorage.getItem("NeoAPRS.packetsraw")).toBe("parts");
  });
});

describe("PacketsLog on a narrow tab", () => {
  let width: ReturnType<typeof stubWidth> | undefined;
  afterEach(() => width?.restore());
  /**
   * The page with a tab `size` px wide, once measured (the width is taken when the tab is mounted).
   */
  const narrow = async (size = 380, map = packets) => {
    width = stubWidth(size);
    const wrapper = mount(PacketsLog, { props: { packets: map }, attachTo: document.body });
    await wrapper.vm.$nextTick();
    return wrapper;
  };

  it("is the table of columns while the tab is wide enough, and when its width is not known", async () => {
    const wide = await narrow(PACKETS_PARTS_TABLE);
    expect(wide.find("table").classes()).not.toContain("stacked");
    expect(wide.find("thead").classes()).not.toContain("sr-only");
    wide.unmount();
    width?.restore();
    expect(mount(PacketsLog, { props: { packets } }).find("table").classes()).not.toContain("stacked");
  });

  it("leaves the data its room in the table: a path of more than three hops wraps between them, a long destination is cut", () => {
    expect(cssRule(".grid.packets.parts td.path .hops"), "up to three hops on one line").toMatch(/flex-wrap:\s*nowrap/);
    expect(cssRule(".grid.packets.parts td.path .hops.long")).toMatch(/flex-wrap:\s*wrap/);
    expect(cssRule(".grid.packets.parts td.destination")).toMatch(/max-width:\s*8em/);
  });

  it("stacks each packet as one block below that width: the header row for a screen reader only, every cell still there", async () => {
    const wrapper = await narrow(PACKETS_PARTS_TABLE - 1);
    expect(wrapper.find("table").classes()).toContain("stacked");
    expect(wrapper.find("thead").classes()).toContain("sr-only");
    expect(wrapper.findAll("thead th")).toHaveLength(7);
    const row = wrapper.findAll("tbody tr")[0];
    expect(row?.findAll("td")).toHaveLength(7);
    expect(row?.find("td.source").text()).toBe("OH2RDG");
    expect(row?.find("td.data").text()).toBe("6007.47NN02429.82E#");
    wrapper.unmount();
  });

  it("flows the parts of a stacked packet over a line or two, the data taking the rest of the last line", () => {
    const block = cssRule(".grid.packets.parts.stacked tr.packet-row");
    expect(block).toMatch(/display:\s*flex/);
    expect(block).toMatch(/flex-wrap:\s*wrap/);
    expect(cssRule(".grid.packets.parts.stacked td.data")).toMatch(/flex:\s*1 1 8em/);
    expect(cssRule(".grid.packets.parts.stacked td.path .hops")).toMatch(/flex-wrap:\s*wrap/);
  });

  it("is the table of the raw lines from the narrower width of the lines, as before", async () => {
    usePacketsRaw().value = true;
    const wide = await narrow(PACKETS_TABLE);
    expect(wide.find("table").classes()).not.toContain("stacked");
    wide.unmount();
    width?.restore();
    const wrapper = await narrow(PACKETS_TABLE - 1);
    expect(wrapper.find("table").classes()).toContain("stacked");
    expect(wrapper.findAll("tr.packet-row td.line").at(-1)?.text()).toBe(
      "OH2GBA>APZNEO:!6007.47N/02429.82E- our beacon",
    );
    wrapper.unmount();
  });

  it("keeps the meaning of a table for a screen reader when it is stacked", async () => {
    const wrapper = await narrow(PACKETS_TABLE - 1);
    expect(wrapper.find("table").classes()).toContain("stacked");
    expect(missingRoles(wrapper.find("table"))).toEqual([]);
  });

  it("follows the width of the tab when it is dragged", async () => {
    const wrapper = await narrow(800);
    expect(wrapper.find("table").classes()).not.toContain("stacked");
    width?.set(380);
    await wrapper.vm.$nextTick();
    expect(wrapper.find("table").classes()).toContain("stacked");
    width?.set(700);
    await wrapper.vm.$nextTick();
    expect(wrapper.find("table").classes()).not.toContain("stacked");
    wrapper.unmount();
  });

  it("keeps the selection, the detail row and the filter working", async () => {
    const wrapper = await narrow();
    await wrapper.find("input").setValue("on air");
    expect(wrapper.findAll("tr.packet-row")).toHaveLength(1);
    expect(wrapper.find(".boxcount").text()).toBe("1 of 3 packets");
    await wrapper.find("tr.packet-row").trigger("click");
    expect(wrapper.find("tr.packet-row").classes()).toContain("selected");
    expect(wrapper.find("tr.detail .packet-detail").exists()).toBe(true);
    await wrapper.find("tr.packet-row").trigger("keydown", { key: "Enter" });
    expect(wrapper.find("tr.detail").exists()).toBe(false);
    wrapper.unmount();
  });

  it("is drawn as a block with the packet line first, then the route and the summary small, and the packet line is not broken letter by letter", () => {
    const block = cssRule(".grid.packets.stacked tr.packet-row");
    expect(block).toMatch(/display:\s*grid/);
    expect(block).toMatch(/"time dir via"\s+"line line line"\s+"route route route"\s+"summary summary summary"/);
    expect(cssRule(".grid.packets.stacked td.route-cell")).toMatch(/font-size:\s*12px/);
    expect(cssRule(".grid.packets.stacked td.summary")).toMatch(/font-size:\s*12px/);
    const cells = cssRule(".grid.packets.stacked tr.packet-row td");
    expect(cells).toMatch(/overflow-wrap:\s*anywhere/);
    expect(cells).toMatch(/word-break:\s*normal/);
    expect(cssRule(".grid.packets.stacked tr.detail td")).toMatch(/display:\s*block/);
  });
});

describe("PacketsLog with several radios", () => {
  const SIX: RadioRow[] = [
    radioRow(1, "kenwood-tnc2"),
    radioRow(2, "mercury"),
    radioRow(3, "kiss", { name: "Shack", number: 2 }),
    radioRow(4, "dummy-hf", { name: "20 m", number: 2 }),
    radioRow(5, "kantronics", { name: "Portable", number: 3, removed: true, enabled: false, state: "stopped" }),
    radioRow(6, "dummy", { name: "Bench", number: 4 }),
  ];
  const packets = new Map([
    ["1", packet(1, { radio_id: 1 })],
    ["2", packet(2, { radio_id: 2 })],
    ["3", packet(3, { radio_id: 3 })],
    ["4", packet(4, { radio_id: 4, via: "dummy" })],
    ["5", packet(5, { radio_id: 5 })],
    ["6", packet(6, { radio_id: 3, via: "rf-gated", gate: "OH7JHF-1", source: "OH7JHF-1" })],
    ["7", packet(7, { radio_id: null, via: "is", route: "" })],
  ]);
  const log = (rows = SIX) =>
    mount(PacketsLog, { props: { packets }, global: withDaemon(fakeDaemon({ radios: radiosTopic(...rows) })) });

  it("names in Via the radio each packet came on, in the tone of its kind, dimmed for a removed one; the iGate's says in its title which radio heard it", () => {
    const wrapper = log();
    const cells = wrapper.findAll("td.via");
    expect(cells.map((cell) => [cell.text(), cell.find(".tag").classes()[1]])).toEqual([
      ["Packet", "tag-neutral"],
      ["Mercury", "tag-hf"],
      ["Shack", "tag-neutral"],
      ["20 m", "tag-dummy"],
      ["Portable", "tag-removed"],
      ["iGate", "tag-neutral"],
      ["Internet", "tag-info"],
    ]);
    expect(cells.map((cell) => cell.attributes("title"))).toEqual([
      "Heard on radio Packet",
      "Heard on radio Mercury",
      "Heard on radio Shack",
      "Heard on radio 20 m",
      "Heard on radio Portable",
      "Heard on the radio from an iGate, which took it from the internet; Heard on radio Shack",
      "Received over the internet (APRS-IS), not on the radio",
    ]);
  });

  it("filters by a radio's name", async () => {
    const wrapper = log();
    await wrapper.find("input[type='search']").setValue("shack");
    // by the word Via shows: the iGate's packet says the radio in its title only
    expect(wrapper.findAll("td.via").map((cell) => cell.text())).toEqual(["Shack"]);
  });

  it("says in the detail which radio a packet came by", async () => {
    const wrapper = log();
    await wrapper.findAll("tr.packet-row")[4]?.trigger("click");
    const came = wrapper
      .findAll(".packet-detail dt")
      .find((dt) => dt.text() === "Came by")
      ?.element.nextElementSibling?.textContent?.trim();
    expect(came).toBe("Portable - heard on radio Portable");
  });

  it("names the radio for a station with one radio on too (Packet, not RF), the HF radio that is off by its name, and gives no tag to a radio the page does not know", () => {
    const wrapper = log([SIX[0], { ...SIX[1], enabled: false, state: "stopped" }]);
    // radios 3 to 6 are not of this station: no tag but the Dummy's mark
    expect(wrapper.findAll("td.via").map((cell) => cell.text())).toEqual([
      "Packet",
      "Mercury",
      "",
      "Dummy",
      "",
      "iGate",
      "Internet",
    ]);
    expect(wrapper.findAll("td.via")[4]?.find(".tag").exists()).toBe(false);
  });
});

describe("PacketsLog with one radio", () => {
  const packets = new Map([
    ["1", packet(1, { radio_id: 1 })],
    ["2", packet(2, { radio_id: 1, direction: "out", route: "" })],
    ["3", packet(3, { radio_id: 1, via: "rf-gated", gate: "OH7JHF-1", source: "OH7JHF-1" })],
    ["4", packet(4, { radio_id: null, via: "is", route: "" })],
  ]);
  const log = (...rows: RadioRow[]) =>
    mount(PacketsLog, { props: { packets }, global: withDaemon(fakeDaemon({ radios: radiosTopic(...rows) })) });
  const via = (wrapper: ReturnType<typeof log>) =>
    wrapper.findAll("td.via").map((cell) => [cell.text(), cell.find(".tag").classes()[1], cell.attributes("title")]);
  const NET = ["Internet", "tag-info", "Received over the internet (APRS-IS), not on the radio"];
  const gate = (name: string) => [
    "iGate",
    "tag-neutral",
    `Heard on the radio from an iGate, which took it from the internet; Heard on radio ${name}`,
  ];

  it("names a packet radio with no name of its own Packet, a packet of ours as the one heard (its title: sent on it)", () => {
    expect(via(log(radioRow(1, "kenwood-tnc2")))).toEqual([
      ["Packet", "tag-neutral", "Heard on radio Packet"],
      ["Packet", "tag-neutral", "Sent on radio Packet"],
      gate("Packet"),
      NET,
    ]);
  });

  it("names a radio by the name the operator gave it", () => {
    expect(via(log(radioRow(1, "kenwood-tnc2", { name: "2 m" })))).toEqual([
      ["2 m", "tag-neutral", "Heard on radio 2 m"],
      ["2 m", "tag-neutral", "Sent on radio 2 m"],
      gate("2 m"),
      NET,
    ]);
  });

  it("names an Mercury radio alone Mercury, in its own tone, and a LoRa radio alone LoRa, in its sage", () => {
    expect(via(log(radioRow(1, "mercury"))).slice(0, 2)).toEqual([
      ["Mercury", "tag-hf", "Heard on radio Mercury"],
      ["Mercury", "tag-hf", "Sent on radio Mercury"],
    ]);
    expect(via(log(radioRow(1, "lora-tcp"))).slice(0, 2)).toEqual([
      ["LoRa", "tag-lora", "Heard on radio LoRa"],
      ["LoRa", "tag-lora", "Sent on radio LoRa"],
    ]);
  });

  it("says in the detail that a packet came on that radio, by its name", async () => {
    const wrapper = log(radioRow(1, "kenwood-tnc2"));
    await wrapper.findAll("tr.packet-row")[0]?.trigger("click");
    const came = wrapper
      .findAll(".packet-detail dt")
      .find((dt) => dt.text() === "Came by")
      ?.element.nextElementSibling?.textContent?.trim();
    expect(came).toBe("Packet - heard on radio Packet");
  });
});

describe("PacketsLog columns", () => {
  const heads = (wrapper: ReturnType<typeof mount>) => wrapper.findAll("thead th").map((th) => th.text());
  const ticks = (wrapper: ReturnType<typeof mount>) =>
    wrapper.findAll<HTMLInputElement>(".packetcols-box input[type='checkbox']");
  const openBox = async (wrapper: ReturnType<typeof mount>) => {
    await wrapper.get(".packetcols > button").trigger("click");
    return wrapper.get(".packetcols-box");
  };

  it("offers Columns, a button that opens a box with a tick for each column of the form shown, all ticked at first", async () => {
    const wrapper = mount(PacketsLog, { props: { packets }, attachTo: document.body });
    const button = wrapper.get(".packetcols > button");
    expect(button.attributes("aria-expanded")).toBe("false");
    const box = await openBox(wrapper);
    expect(button.attributes("aria-expanded")).toBe("true");
    expect(box.attributes("aria-label")).toBe("Columns");
    expect(box.findAll("label").map((label) => label.text())).toEqual(heads(wrapper));
    expect(ticks(wrapper).every((tick) => tick.element.checked)).toBe(true);
    await wrapper.find(".packets-raw input").setValue(true);
    expect(
      wrapper
        .get(".packetcols-box")
        .findAll("label")
        .map((label) => label.text()),
    ).toEqual(["Time", "Dir", "Via", "Packet"]);
    wrapper.unmount();
  });

  it("hides a column that is unticked, in the head and on every line, and shows it again when ticked", async () => {
    const wrapper = mount(PacketsLog, { props: { packets }, attachTo: document.body });
    await openBox(wrapper);
    await wrapper.get(".packetcols-box [data-column='path'] input").setValue(false);
    expect(heads(wrapper)).toEqual(["Time", "Via", "Source", "Destination", "Type", "Data"]);
    expect(wrapper.findAll("td.path")).toHaveLength(0);
    expect(wrapper.findAll("tr.packet-row")[0]?.findAll("td")).toHaveLength(6);
    await wrapper.get(".packetcols-box [data-column='path'] input").setValue(true);
    expect(heads(wrapper)).toContain("Path");
    wrapper.unmount();
  });

  it("keeps the last ticked column: its tick cannot be taken away", async () => {
    const wrapper = mount(PacketsLog, { props: { packets }, attachTo: document.body });
    await wrapper.find(".packets-raw input").setValue(true);
    await openBox(wrapper);
    for (const column of ["time", "dir", "via"])
      await wrapper.get(`.packetcols-box [data-column='${column}'] input`).setValue(false);
    expect(heads(wrapper)).toEqual(["Packet"]);
    expect(wrapper.get<HTMLInputElement>(".packetcols-box [data-column='packet'] input").element.disabled).toBe(true);
    wrapper.unmount();
  });

  it("closes the box with Escape, putting the focus back on Columns", async () => {
    const wrapper = mount(PacketsLog, { props: { packets }, attachTo: document.body });
    await openBox(wrapper);
    await wrapper.get(".packetcols-box input").trigger("keydown", { key: "Escape" });
    expect(wrapper.find(".packetcols-box").exists()).toBe(false);
    expect(document.activeElement).toBe(wrapper.get(".packetcols > button").element);
    wrapper.unmount();
  });

  it("remembers the hidden columns on this device, one choice for the tab and the card", async () => {
    const tab = mount(PacketsLog, { props: { packets }, attachTo: document.body });
    await openBox(tab);
    await tab.get(".packetcols-box [data-column='via'] input").setValue(false);
    expect(localStorage.getItem("NeoAPRS.packetshidden")).toBe("via");
    const card = mount(PacketsLog, { props: { packets } });
    expect(heads(card)).not.toContain("Via");
    tab.unmount();
    forgetPacketColumns();
    expect(heads(mount(PacketsLog, { props: { packets } }))).not.toContain("Via");
  });

  it("never sorts: the heads are no buttons and a click on one leaves the newest packet at the bottom", async () => {
    const wrapper = mount(PacketsLog, { props: { packets } });
    expect(wrapper.findAll("thead button, thead [aria-sort]")).toHaveLength(0);
    const last = () => wrapper.findAll("tr.packet-row").at(-1)?.find("td.source").text();
    expect(last()).toBe("OH2GBA");
    for (const th of wrapper.findAll("thead th")) await th.trigger("click");
    expect(last()).toBe("OH2GBA");
  });

  it("has an edge to widen or narrow every column but the last, reached by the keys, named for the column", () => {
    const wrapper = mount(PacketsLog, { props: { packets } });
    const edges = wrapper.findAll("thead .colgrip");
    expect(edges).toHaveLength(6);
    expect(wrapper.findAll("thead th").at(-1)?.find(".colgrip").exists()).toBe(false);
    expect(edges[0]?.attributes()).toMatchObject({
      role: "separator",
      "aria-orientation": "vertical",
      tabindex: "0",
      "aria-label": "Width of column Time",
    });
    // a focusable separator says its value even before a width is set: the width as drawn
    for (const edge of edges) expect(edge.attributes("aria-valuenow")).toMatch(/^\d+$/);
    expect(cssRule(".grid.packets .colgrip")).toMatch(/cursor:\s*col-resize/);
  });

  it("sets the widths with the arrow keys, 10 pixels a press and 50 with Shift, all columns before the last at once, and lays the table out by them", async () => {
    const wrapper = mount(PacketsLog, { props: { packets } });
    expect(wrapper.get("table").classes()).not.toContain("sized");
    const edge = () => wrapper.findAll("thead .colgrip")[2];
    await edge()?.trigger("keydown", { key: "ArrowRight" });
    const stored = () => localStorage.getItem("NeoAPRS.packetswidths");
    expect(stored()).toBe("time:32,via:32,source:42,destination:32,path:32,type:32");
    expect(wrapper.get("table").classes()).toContain("sized");
    expect(wrapper.findAll("thead th").map((th) => th.attributes("style") ?? "")).toEqual([
      "width: 32px;",
      "width: 32px;",
      "width: 42px;",
      "width: 32px;",
      "width: 32px;",
      "width: 32px;",
      "",
    ]);
    await edge()?.trigger("keydown", { key: "ArrowRight", shiftKey: true });
    expect(stored()).toContain("source:92");
    await edge()?.trigger("keydown", { key: "ArrowLeft" });
    expect(stored()).toContain("source:82");
    expect(edge()?.attributes("aria-valuenow")).toBe("82");
    expect(cssRule(".grid.packets.sized")).toMatch(/table-layout:\s*fixed/);
  });

  it("follows the pointer while an edge is dragged, never narrower than a few letters", async () => {
    const wrapper = mount(PacketsLog, { props: { packets } });
    const edge = wrapper.findAll("thead .colgrip")[0];
    const at = (clientX: number) => ({ clientX, button: 0, pointerId: 1 });
    await edge?.trigger("pointerdown", at(100));
    await edge?.trigger("pointermove", at(160));
    expect(localStorage.getItem("NeoAPRS.packetswidths")).toContain("time:92");
    await edge?.trigger("pointermove", at(0));
    expect(localStorage.getItem("NeoAPRS.packetswidths")).toContain("time:32");
    await edge?.trigger("pointerup", at(0));
    await edge?.trigger("pointermove", at(300));
    expect(localStorage.getItem("NeoAPRS.packetswidths")).toContain("time:32");
  });

  it("forgets the widths on a double click on an edge, and the table lays out by itself again", async () => {
    localStorage.setItem("NeoAPRS.packetswidths", "time:80,via:70,source:90,destination:90,path:90,type:70");
    const wrapper = mount(PacketsLog, { props: { packets } });
    expect(wrapper.get("table").classes()).toContain("sized");
    await wrapper.findAll("thead .colgrip")[1]?.trigger("dblclick");
    expect(wrapper.get("table").classes()).not.toContain("sized");
    expect(localStorage.getItem("NeoAPRS.packetswidths")).toBe("");
  });

  it("keeps no edge and no widths while the tab is too narrow for the table and each packet is a block", async () => {
    localStorage.setItem("NeoAPRS.packetswidths", "time:80");
    const width = stubWidth(PACKETS_PARTS_TABLE - 1);
    try {
      const wrapper = mount(PacketsLog, { props: { packets }, attachTo: document.body });
      await wrapper.vm.$nextTick();
      expect(wrapper.get("table").classes()).toContain("stacked");
      expect(wrapper.get("table").classes()).not.toContain("sized");
      expect(wrapper.findAll(".colgrip")).toHaveLength(0);
      wrapper.unmount();
    } finally {
      width.restore();
    }
  });
});
