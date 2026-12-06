import { mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it } from "vitest";
import StationsTable from "@/components/StationsTable.vue";
import type { Aging } from "@/lib/aging";
import { takeUnits } from "@/lib/units";
import { cssRule } from "@/test/css";
import { fakeDaemon, withDaemon } from "@/test/context";
import { ago, station, table } from "@/test/fixtures";
import { expectTabInfo } from "@/test/boxhead";
import type { StationRow } from "@/protocol/protocol";

const rows = table(
  station("OH2GBA", { is_me: true, distance_km: null, bearing_deg: null, last_heard: ago(500), symbol_code: "-" }),
  station("OH2PU-9", { distance_km: 16, last_heard: ago(180), packets: 20, last_comment: "D-STAR" }),
  station("OH2RDG", { distance_km: 25.4, last_heard: ago(20), packets: 5 }),
  station("OH2NOPOS", {
    lat: null,
    lon: null,
    distance_km: null,
    bearing_deg: null,
    last_position_at: null,
    last_heard: ago(900),
  }),
);

function calls(wrapper: ReturnType<typeof mount>): string[] {
  return wrapper.findAll("tbody tr td.call .callname").map((td) => td.text());
}

const never: Aging = { defaultMin: 0 };

function make(selected: string | null = null, aging: Aging = never, stations = rows) {
  return mount(StationsTable, { props: { selected }, global: withDaemon(fakeDaemon({ stations, aging })) });
}

beforeEach(() => localStorage.clear());

describe("StationsTable", () => {
  it("has the (i) of the tab beside the title of its first box, Filter, which says what the list is and what the tick means", async () => {
    const wrapper = make();
    const legend = expectTabInfo(wrapper, "Filter", "About the stations");
    await legend.find(".info-toggle").trigger("click");
    expect(legend.find(".info-text").text()).toContain(
      "Every station heard, with its distance and direction from you.",
    );
    expect(legend.find(".info-text").text()).toContain("heard direct, with no digipeater");
  });

  it("has the table in a box Stations, the count right after its title and Forget all alone at the right of its foot", () => {
    const wrapper = make();
    const box = wrapper.find(".tablepane > fieldset.listbox");
    expect(box.find("legend > span").text()).toBe("Stations");
    expect([...box.find("legend").element.children].map((child) => child.className)).toEqual(["", "boxcount"]);
    expect(box.find("legend > .boxcount").text()).toBe("4 of 4 stations");
    expect(
      box
        .find(".foot")
        .findAll(".footaction > button")
        .map((b) => b.classes("forgetall")),
    ).toEqual([true]);
    expect(box.attributes("aria-labelledby")).toBe(box.find("legend > span").attributes("id"));
    expect([...box.element.children].map((child) => child.className.split(" ")[0])).toEqual([
      "boxhead",
      "scroll",
      "foot",
    ]);
    expect(box.find(".foot .footcount").exists()).toBe(false);
    expect(cssRule(".footaction")).toMatch(/margin-left:\s*auto/);
    expect(cssRule(".boxcount")).toMatch(/white-space:\s*nowrap/);
    expect(cssRule(".boxcount")).toMatch(/font-variant-numeric:\s*tabular-nums/);
    expect(cssRule(".boxcount")).not.toMatch(/position/);
  });

  it("lists our station first and the others by how recently they were heard", () => {
    expect(calls(make())).toEqual(["OH2GBA", "OH2RDG", "OH2PU-9", "OH2NOPOS"]);
  });

  it("keeps a call with an SSID on one line: the call cell has the class whose rule forbids wrapping", () => {
    const cells = make().findAll("tbody tr td.call .callname");
    expect(cells.length).toBeGreaterThan(0);
    expect(cssRule(".grid .call")).toMatch(/white-space:\s*nowrap/);
  });

  it("has the columns symbol, Call, a check mark, km, the bearing as an arrow and Last heard, and nothing else: the rest is on the card", () => {
    const wrapper = make();
    expect(wrapper.findAll("thead th").map((th) => th.text())).toEqual([
      "",
      "Call",
      "Heard on",
      "km",
      "bearing",
      "Last heard▼",
      "",
    ]);
    for (const tr of wrapper.findAll("tbody tr"))
      expect(tr.findAll("td").reduce((n, td) => n + Number(td.attributes("colspan") ?? 1), 0)).toBe(7);
    const text = wrapper.findAll("tbody tr")[2]?.text() ?? "";
    expect(text).toContain("OH2PU-9");
    expect(text).toContain("16");
    expect(text).toContain("3 min");
    expect(text).not.toContain("OH2RCH-2*");
    expect(text).not.toContain("Brg");
    expect(text).not.toContain("20");
  });

  it("shows the bearing as a small arrow turned to it, north up, the compass point and the degrees only as its hover title; none for a station with no bearing", () => {
    const rowsOf = make().findAll("tbody tr");
    const pu = rowsOf[2]?.find("td.bearing");
    expect(pu?.attributes("title")).toBe("NE, 45°");
    expect(pu?.find(".arrow").attributes("style")).toContain("rotate(45deg)");
    expect(pu?.find(".arrow").attributes("aria-hidden")).toBe("true");
    expect(pu?.text()).toContain("NE, 45°"); // for a screen reader
    const mine = rowsOf[0]?.find("td.bearing");
    expect(mine?.find(".arrow").exists()).toBe(false);
    expect(mine?.attributes("title")).toBe("-");
  });

  it("says no position, muted, over the distance and the bearing of a station that has sent none, and a dash for one we cannot measure from", () => {
    const wrapper = make();
    const distance = (call: string) =>
      wrapper
        .findAll("tbody tr")
        .find((tr) => tr.find(".callname").text() === call)
        ?.findAll("td")[3];
    expect(distance("OH2NOPOS")?.text()).toBe("no position");
    expect(distance("OH2NOPOS")?.attributes("colspan")).toBe("2");
    expect(distance("OH2NOPOS")?.classes()).toEqual(expect.arrayContaining(["muted", "noposition"]));
    expect(distance("OH2NOPOS")?.element.nextElementSibling?.textContent?.trim()).toBe("15 min");
    expect(distance("OH2GBA")?.text()).toBe("-");
    expect(distance("OH2RDG")?.text()).toBe("25");
  });

  it("keeps the room of no position in a hidden row of the foot, so a station without one widens nothing; one line, or two in a narrow table", () => {
    const foot = make(null, never, table(station("OH2RDG", { distance_km: 25.4 }))).find("table.stations tfoot.room");
    expect(foot.attributes("aria-hidden")).toBe("true");
    const cells = foot.findAll("tr td");
    expect(cells.map((td) => [td.attributes("colspan"), td.text()])).toEqual([
      ["3", ""],
      ["2", "no position"],
      ["2", ""],
    ]);
    expect(cells[1]?.classes()).toContain("noposition");
    expect(cssRule(".grid.stations tfoot.room")).toMatch(/visibility:\s*hidden/);
    expect(cssRule(".grid.stations tfoot.room tr")).not.toMatch(/collapse/);
    expect(cssRule(".grid.stations td")).toMatch(/white-space:\s*nowrap/);
    expect(cssRule(".grid.stations.narrow td.noposition")).toMatch(/white-space:\s*normal/);
  });

  it("is sorted by the other columns, not by the arrow", () => {
    const heads = make().findAll("thead th");
    expect(heads[4]?.find("button").exists()).toBe(false);
    expect(heads[3]?.find("button").exists()).toBe(true);
  });

  it("says when a station was last heard, anything it sent, with the full time as the hover title", () => {
    const cell = make().findAll("tbody tr")[2]?.findAll("td")[5];
    expect(cell?.text()).toBe("3 min");
    expect(cell?.attributes("title")).toMatch(/^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d$/);
  });

  it("has a check mark after the call of a station heard direct, named for a screen reader, and nothing for the others", () => {
    const stations = table(
      station("OH2GBA", { is_me: true, last_direct_at: ago(60) }),
      station("OH2NEAR", { last_direct_at: ago(300) }),
      station("OH2FAR", { last_direct_at: null }),
    );
    const wrapper = make(null, never, stations);
    const marks = Object.fromEntries(
      wrapper.findAll("tbody tr").map((tr) => [tr.find("td.call .callname").text(), tr.find("td.call .direct-mark")]),
    );
    expect(marks.OH2NEAR?.exists()).toBe(true);
    expect(marks.OH2NEAR?.attributes("aria-label")).toBe("Heard direct");
    expect(marks.OH2NEAR?.attributes("title")).toBe("Heard direct");
    expect(marks.OH2GBA?.exists()).toBe(false);
    expect(marks.OH2FAR?.exists()).toBe(false);
    expect(wrapper.text()).not.toMatch(/\d+ %/);
  });

  it("shows the symbol first, as a picture with its name for a hover", () => {
    const first = make().findAll("tbody tr")[1]?.findAll("td")[0];
    expect(first?.find(".symicon").exists()).toBe(true);
    expect(first?.attributes("title")).toBe("Car");
  });

  it("has the NeoAPRS mark after the call of a station that runs NeoAPRS, and none for the others", () => {
    const neo = { ...station("OH2NEO"), neo: true } as StationRow;
    const marks = make(null, never, table(neo, station("OH2PU-9")))
      .findAll("tbody tr")
      .map((tr) => [tr.find(".callname").text(), tr.find("td.call .neomark").exists()]);
    expect(marks).toEqual(
      expect.arrayContaining([
        ["OH2NEO", true],
        ["OH2PU-9", false],
      ]),
    );
    expect(cssRule(".neomark")).toMatch(/width:\s*12px/);
  });

  it("names a digipeater's kind where the symbol is named, when the daemon knows it", () => {
    const wide = { ...station("OH2RCH-2", { symbol_table: "/", symbol_code: "#" }), digi: "wide" };
    const symbol = make(null, never, table(wide as StationRow))
      .findAll("tbody tr")
      .map((tr) => tr.find("td.symbol").attributes("title"));
    expect(symbol).toContain("Wide digipeater");
  });

  it("makes every row one line, the same height, in a table that fits a narrow panel", () => {
    const wrapper = make();
    expect(wrapper.find("table").classes()).toContain("stations");
    expect(cssRule(".grid.stations td")).toMatch(/white-space:\s*nowrap/);
    expect(cssRule(".grid.stations td")).toMatch(/height:\s*30px/);
  });

  it("sorts by a column on a click, and the other way on the next", async () => {
    const wrapper = make();
    const distance = wrapper.findAll("th button").find((b) => b.text().startsWith("km"));
    await distance?.trigger("click");
    expect(calls(wrapper)).toEqual(["OH2GBA", "OH2PU-9", "OH2RDG", "OH2NOPOS"]);
    expect(wrapper.find("th[aria-sort='ascending']").exists()).toBe(true);
    await distance?.trigger("click");
    expect(calls(wrapper)).toEqual(["OH2GBA", "OH2RDG", "OH2PU-9", "OH2NOPOS"]);
    expect(wrapper.find("th[aria-sort='descending']").exists()).toBe(true);
  });

  it("keeps the room of the sort arrow in every sortable head, shown or not, so that the columns do not move when the sort changes", async () => {
    const wrapper = make();
    const marks = () => wrapper.findAll("th button .sortmark").map((m) => m.text());
    const heads = wrapper.findAll("th button").length;
    expect(wrapper.findAll("th button .sortmark")).toHaveLength(heads);
    expect(marks().filter((m) => m !== "")).toEqual(["▼"]);
    await wrapper
      .findAll("th button")
      .find((b) => b.text().startsWith("km"))
      ?.trigger("click");
    expect(wrapper.findAll("th button .sortmark")).toHaveLength(heads);
    expect(marks().filter((m) => m !== "")).toEqual(["▲"]);
    expect(cssRule(".headbtn .sortmark")).toMatch(/display:\s*inline-block/);
    expect(cssRule(".headbtn .sortmark")).toMatch(/width:\s*1\.6em/);
  });

  it("filters by the text of the box", async () => {
    const wrapper = make();
    await wrapper.find("input[type='search']").setValue("d-star");
    expect(calls(wrapper)).toEqual(["OH2GBA", "OH2PU-9"]);
    await wrapper.find("input[type='search']").setValue("zzz");
    expect(calls(wrapper)).toEqual(["OH2GBA"]);
  });

  it("has no tickbox for a position, and lists the stations without one", () => {
    const wrapper = make();
    expect(wrapper.findAll("input[type='checkbox']").map((c) => c.element.parentElement?.textContent?.trim())).toEqual([
      "hide timed out",
      "direct only",
    ]);
    expect(calls(wrapper)).toContain("OH2NOPOS");
  });

  describe("a station past its timeout", () => {
    const old = table(
      station("OH2GBA", { is_me: true, last_position_at: ago(86400 * 3) }),
      station("OH2FRESH", { last_heard: ago(30), last_position_at: ago(60) }),
      station("OH2OLD", { last_heard: ago(60), last_position_at: ago(3 * 3600) }),
    );
    const aging: Aging = { defaultMin: 60 };
    const lines = (wrapper: ReturnType<typeof make>) => wrapper.findAll("tbody tr");

    it("stays in the table, dim, with the word timed out after the time it was heard; ours and a fresh one do not have it", () => {
      const wrapper = make(null, aging, old);
      expect(calls(wrapper)).toEqual(["OH2GBA", "OH2FRESH", "OH2OLD"]);
      const [mine, fresh, gone] = lines(wrapper);
      expect(gone?.classes()).toContain("timedout");
      expect(gone?.findAll("td")[5]?.text()).toBe("1 min timed out");
      expect(mine?.classes()).not.toContain("timedout");
      expect(fresh?.text()).not.toContain("timed out");
    });

    it("can be hidden by the toggle, which is remembered", async () => {
      const wrapper = make(null, aging, old);
      const toggle = wrapper.findAll("input[type='checkbox']")[0];
      expect(toggle?.element.parentElement?.textContent).toContain("hide timed out");
      await toggle?.setValue(true);
      expect(calls(wrapper)).toEqual(["OH2GBA", "OH2FRESH"]);
      expect(wrapper.find(".boxcount").text()).toBe("2 of 3 stations");
      expect(localStorage.getItem("NeoAPRS.hidetimedout")).toBe("on");
      expect(make(null, aging, old).findAll("tbody tr")).toHaveLength(2);
      await toggle?.setValue(false);
      expect(calls(wrapper)).toContain("OH2OLD");
    });

    it("is not marked when there is no timeout", () => {
      expect(make(null, never, old).find("tr.timedout").exists()).toBe(false);
    });
  });

  describe("the stations heard direct", () => {
    const heard = table(
      station("OH2GBA", { is_me: true, distance_km: null, bearing_deg: null }),
      station("OH2NEAR", {
        last_heard: ago(30),
        last_direct_at: ago(300),
        heard_direct: 2,
        heard_via: [["OH2RCH-2", 3]],
        packets: 5,
      }),
      station("OH2ONCE", {
        last_heard: ago(60),
        last_direct_at: ago(7200),
        heard_direct: 1,
        heard_via: [["OH2RCH-2", 3]],
        packets: 4,
      }),
      station("OH2FAR", {
        last_heard: ago(90),
        last_direct_at: null,
        heard_direct: 0,
        heard_via: [["OH2RCH-2", 3]],
        packets: 3,
      }),
    );
    it("can be narrowed to them by a toggle, which is remembered; our own station stays", async () => {
      const wrapper = make(null, never, heard);
      const toggle = wrapper.findAll("input[type='checkbox']")[1];
      expect(toggle?.element.parentElement?.textContent).toContain("direct only");
      await toggle?.setValue(true);
      expect(calls(wrapper)).toEqual(["OH2GBA", "OH2NEAR", "OH2ONCE"]);
      expect(wrapper.find(".boxcount").text()).toBe("3 of 4 stations");
      expect(localStorage.getItem("NeoAPRS.directonly")).toBe("on");
      expect(calls(make(null, never, heard))).toEqual(["OH2GBA", "OH2NEAR", "OH2ONCE"]);
      await toggle?.setValue(false);
      expect(calls(wrapper)).toContain("OH2FAR");
    });
  });

  it("marks the selected row and says which station was picked", async () => {
    const wrapper = make("OH2PU-9");
    expect(wrapper.findAll("tr.selected")).toHaveLength(1);
    expect(wrapper.find("tr.selected").text()).toContain("OH2PU-9");
    await wrapper.findAll("tbody tr")[1]?.trigger("click");
    expect(wrapper.emitted("select")).toEqual([["OH2RDG", false]]);
  });

  it("says so when there is no station", () => {
    const wrapper = mount(StationsTable, {
      props: { selected: null },
      global: withDaemon(fakeDaemon({ aging: never })),
    });
    expect(wrapper.text()).toContain("No station heard yet.");
  });

  it("goes from one station to the next with Up and Down, selecting it as a click does, and to the ends with Home and End; not from a button in the row", async () => {
    const wrapper = mount(StationsTable, {
      props: { selected: null },
      global: withDaemon(fakeDaemon({ stations: rows, aging: never })),
      attachTo: document.body,
    });
    const row = (call: string) => wrapper.find(`tbody tr[data-call="${call}"]`);
    await row("OH2RDG").trigger("keydown", { key: "ArrowDown" });
    expect(wrapper.emitted("select")).toEqual([["OH2PU-9", false]]);
    expect(document.activeElement?.getAttribute("data-call")).toBe("OH2PU-9");
    await row("OH2PU-9").trigger("keydown", { key: "ArrowUp", ctrlKey: true });
    expect(wrapper.emitted("select")?.at(-1)).toEqual(["OH2RDG", true]);
    await row("OH2RDG").trigger("keydown", { key: "Home" });
    expect(wrapper.emitted("select")?.at(-1)).toEqual(["OH2GBA", false]);
    await row("OH2GBA").trigger("keydown", { key: "ArrowUp" });
    expect(wrapper.emitted("select")?.at(-1)).toEqual(["OH2GBA", false]); // (the first stays the first)
    await row("OH2GBA").trigger("keydown", { key: "End" });
    expect(wrapper.emitted("select")?.at(-1)).toEqual(["OH2NOPOS", false]);
    await row("OH2NOPOS").find(".actions button").trigger("keydown", { key: "ArrowUp" });
    expect(wrapper.emitted("select")).toHaveLength(5);
    wrapper.unmount();
  });
});

describe("StationsTable in the non-metric units", () => {
  it("heads the distance mi and gives miles, sorts on the distance itself, and goes back to km", async () => {
    takeUnits({ "units/non_metric": "true" });
    const wrapper = make();
    const heads = () => wrapper.findAll("thead th").map((th) => th.text().replace(/[▲▼]/g, "").trim());
    expect(heads()).toContain("mi");
    const distance = wrapper.findAll("th button").find((b) => b.text().startsWith("mi"));
    await distance?.trigger("click");
    expect(calls(wrapper)).toEqual(["OH2GBA", "OH2PU-9", "OH2RDG", "OH2NOPOS"]);
    expect(wrapper.findAll("tbody tr td.num").map((td) => td.text())).toEqual(expect.arrayContaining(["9.9", "16"]));
    await distance?.trigger("click");
    expect(calls(wrapper)).toEqual(["OH2GBA", "OH2RDG", "OH2PU-9", "OH2NOPOS"]);
    takeUnits({ "units/non_metric": "false" });
    await wrapper.vm.$nextTick();
    expect(heads()).toContain("km");
    expect(wrapper.findAll("tbody tr td.num").map((td) => td.text())).toEqual(expect.arrayContaining(["16", "25"]));
  });

  it("lets a column head take two lines on a phone, so that the table is no wider than the screen", () => {
    expect(cssRule(".size-phone .grid.stations th")).toMatch(/white-space:\s*normal/);
  });
});
