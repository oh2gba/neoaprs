import { mount } from "@vue/test-utils";
import { afterEach, describe, expect, it, vi } from "vitest";
import { shallowRef } from "vue";
import StatsCard from "@/components/StatsCard.vue";
import { fakeDaemon, withDaemon } from "@/test/context";
import { NOW, lineStats, packet, radioRow, radiosTopic, station, status, table } from "@/test/fixtures";

afterEach(() => {
  vi.restoreAllMocks();
  document.body.replaceChildren();
});

const stations = () =>
  table(
    station("OH2GBA", { is_me: true, lat: 60.17, lon: 24.94 }),
    station("OH2PU-9", { lat: 60.2, lon: 24.65, distance_km: 16, heard_direct: 3, heard_rf: 20, packets_hour: 12 }),
    station("OH2RDG", { lat: 60.12, lon: 24.49, distance_km: 25, heard_rf: 5, packets_hour: 2 }),
  );

describe("StatsCard", () => {
  it("shows the sections with their lines, and its cross closes it", async () => {
    const daemon = fakeDaemon({ stations: stations(), status: status({ packets: 321 }) });
    const wrapper = mount(StatsCard, {
      props: { packets: new Map([["1", packet(1, { route: "direct" })]]) },
      global: withDaemon(daemon),
      attachTo: document.body,
    });
    expect(wrapper.find(".card-head strong").text()).toBe("Statistics");
    expect(wrapper.findAll("details.stats-fold > summary").map((h) => h.text())).toEqual([
      "Stations",
      "Reach",
      "Packets",
      "The last 24 hours",
      "Sent by us, the last 24 hours",
      "Since NeoAPRS started",
    ]);
    const rows = Object.fromEntries(
      wrapper.findAll("dt").map((dt, i) => [dt.text(), wrapper.findAll("dd")[i]?.text()]),
    );
    expect(rows["Heard"]).toBe("2");
    expect(rows["Farthest direct"]).toBe("OH2PU-9, 16 km");
    expect(rows["In the database"]).toBe("321");
    expect(rows["Latest 1 by kind"]).toBe("1 positions");
    await wrapper.find(".card-close").trigger("click");
    expect(wrapper.emitted("close")).toHaveLength(1);
  });

  it("counts the packets by radio and adds up the counters of the radios that are on, as the topic of the radios tells them", () => {
    const stats = (frames: number) => lineStats({ frames_in: frames });
    const radios = radiosTopic(
      radioRow(1, "kenwood-tnc2", { stats: stats(100) }),
      radioRow(2, "mercury", { stats: stats(20) }),
      radioRow(3, "kiss", { name: "Shack", number: 2, stats: stats(3) }),
    );
    const daemon = fakeDaemon({ stations: stations(), radios });
    const packets = new Map(
      [packet(1, { radio_id: 1 }), packet(2, { radio_id: 2 }), packet(3, { radio_id: 3 })].map(
        (row) => [String(row.id), row] as const,
      ),
    );
    const wrapper = mount(StatsCard, { props: { packets }, global: withDaemon(daemon) });
    const rows = Object.fromEntries(
      wrapper.findAll("dt").map((dt, i) => [dt.text(), wrapper.findAll("dd")[i]?.text()]),
    );
    expect(rows["By channel"]).toBe("1 Packet · 1 Mercury · 1 Shack");
    expect(rows["Frames from the radios"]).toMatch(/^123\b/);
  });

  it("moves as the stations do", async () => {
    const rows = shallowRef(stations());
    const daemon = fakeDaemon({ stations: rows });
    const wrapper = mount(StatsCard, { props: { packets: new Map() }, global: withDaemon(daemon) });
    const heard = () =>
      wrapper.findAll("dt").find((dt) => dt.text() === "Heard")?.element.nextElementSibling?.textContent;
    expect(heard()).toBe("2");
    rows.value = table(...rows.value.values(), station("OH2NEW", { lat: 60.3, lon: 25.0 }));
    await wrapper.vm.$nextTick();
    expect(heard()).toBe("3");
  });

  it("asks the daemon for its counts when it opens and every minute, and draws the bars of each radio and the internet once they came, in the empty frame before", async () => {
    const now = shallowRef(NOW);
    const radios = radiosTopic(radioRow(1, "kenwood-tnc2"), radioRow(2, "mercury"));
    const daemon = fakeDaemon({ stations: stations(), now, radios });
    const wrapper = mount(StatsCard, { props: { packets: new Map() }, global: withDaemon(daemon) });
    expect(daemon.send).toHaveBeenCalledWith({ cmd: "packet_stats" });
    expect(wrapper.find(".stats-chart .trend-head").text()).toContain("Packets an hour, the last 24 hours");
    expect(wrapper.findAll(".stats-chart .trend-bar")).toHaveLength(0);
    daemon.packetStats.value = {
      type: "packet_stats",
      start: "2026-10-20T13:00:00Z",
      hours: 24,
      heard: [
        { radio: 1, counts: Array.from({ length: 24 }, (_, i) => i + 1) },
        { radio: null, counts: Array.from({ length: 24 }, () => 3) },
      ],
      sent: [{ radio: 1, beacons: 5, messages: 1, acks: 0, objects: 0, other: 0, repeated: 2 }],
      packets: 300,
      frames: 320,
      repeated_hour: 1,
      gated_hour: null,
    };
    await wrapper.vm.$nextTick();
    expect(wrapper.findAll(".stats-chart .trend-bar.series-0")).toHaveLength(24);
    expect(wrapper.findAll(".stats-chart .trend-bar.series-net")).toHaveLength(24);
    expect(wrapper.find(".stats-chart .trend-read").text()).toMatch(/^27 packets\s+\d\d:\d\d:\d\d$/);
    const rows = Object.fromEntries(
      wrapper.findAll("dt").map((dt, i) => [dt.text(), wrapper.findAll("dd")[i]?.text()]),
    );
    expect(rows["Packet"]).toBe("300 heard · 8 sent");
    expect(rows["Internet"]).toBe("72 heard");
    expect(rows["Beacons"]).toBe("5");
    expect(wrapper.find("dt .stats-swatch.series-0").exists()).toBe(true);
    now.value = NOW + 30_000;
    await wrapper.vm.$nextTick();
    expect(daemon.send).toHaveBeenCalledTimes(1);
    now.value = NOW + 61_000;
    await wrapper.vm.$nextTick();
    expect(daemon.send).toHaveBeenCalledTimes(2);
  });

  it("folds a section when its heading is closed, and remembers it in this browser", async () => {
    const mounted = () =>
      mount(StatsCard, {
        props: { packets: new Map() },
        global: withDaemon(fakeDaemon({ stations: stations() })),
        attachTo: document.body,
      });
    const first = mounted();
    const reach = () =>
      first.findAll("details.stats-fold").find((d) => d.find("summary").text() === "Reach")
        ?.element as HTMLDetailsElement;
    expect(reach().open).toBe(true);
    reach().open = false;
    reach().dispatchEvent(new Event("toggle"));
    await first.vm.$nextTick();
    first.unmount();
    const again = mounted();
    const folded = again
      .findAll("details.stats-fold")
      .map((d) => [d.find("summary").text(), (d.element as HTMLDetailsElement).open]);
    expect(folded).toContainEqual(["Reach", false]);
    expect(folded).toContainEqual(["Stations", true]);
    again.unmount();
    localStorage.clear();
  });

  it("is dragged by its head where moving is on, stays inside the map, remembers where it was left, and moves with Alt and the arrows", async () => {
    const rect = (x: number, y: number, w: number, h: number) =>
      ({ x, y, left: x, top: y, right: x + w, bottom: y + h, width: w, height: h, toJSON: () => ({}) }) as DOMRect;
    vi.spyOn(HTMLElement.prototype, "getBoundingClientRect").mockImplementation(function (this: HTMLElement) {
      if (!this.classList.contains("statscard")) return rect(0, 0, 1200, 800);
      return this.classList.contains("moved")
        ? rect(parseFloat(this.style.left), parseFloat(this.style.top), 340, 300)
        : rect(860, 500, 340, 300);
    });
    vi.spyOn(HTMLElement.prototype, "clientWidth", "get").mockReturnValue(1200);
    vi.spyOn(HTMLElement.prototype, "clientHeight", "get").mockReturnValue(800);
    const mounted = (movable: boolean) =>
      mount(StatsCard, {
        props: { packets: new Map(), movable },
        global: withDaemon(fakeDaemon({ stations: stations() })),
        attachTo: document.body,
      });
    const wrapper = mounted(true);
    const el = wrapper.find(".statscard").element as HTMLElement;
    const head = wrapper.find(".card-head strong").element;
    const pointer = (type: string, x: number, y: number) =>
      head.dispatchEvent(new MouseEvent(type, { clientX: x, clientY: y, bubbles: true, cancelable: true }));
    expect(el.classList.contains("movable")).toBe(true);
    pointer("pointerdown", 900, 510);
    pointer("pointermove", 800, 400);
    await wrapper.vm.$nextTick();
    expect(el.classList.contains("moved")).toBe(true);
    expect([el.style.left, el.style.top]).toEqual(["760px", "390px"]);
    pointer("pointermove", 2000, 2000); // (far beyond the map: kept inside it)
    pointer("pointerup", 2000, 2000);
    await wrapper.vm.$nextTick();
    expect([el.style.left, el.style.top]).toEqual(["860px", "500px"]);
    expect(localStorage.getItem("NeoAPRS.statsplace")).toBe("860,500");
    await wrapper.find(".statscard").trigger("keydown", { key: "ArrowLeft", altKey: true });
    await wrapper.find(".statscard").trigger("keydown", { key: "ArrowUp", altKey: true, shiftKey: true });
    expect([el.style.left, el.style.top]).toEqual(["836px", "404px"]);
    wrapper.unmount();
    const again = mounted(true);
    expect((again.find(".statscard").element as HTMLElement).style.left).toBe("836px"); // (where it was left)
    again.unmount();
    const phone = mounted(false);
    const sheet = phone.find(".statscard").element as HTMLElement;
    expect(sheet.classList.contains("moved")).toBe(false);
    expect(sheet.style.left).toBe("");
    const grip = phone.find(".card-head strong").element;
    grip.dispatchEvent(new MouseEvent("pointerdown", { clientX: 900, clientY: 510, bubbles: true }));
    grip.dispatchEvent(new MouseEvent("pointermove", { clientX: 800, clientY: 400, bubbles: true }));
    await phone.vm.$nextTick();
    expect(sheet.classList.contains("moved")).toBe(false);
  });
});
