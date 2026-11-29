import { mount } from "@vue/test-utils";
import { afterEach, describe, expect, it, vi } from "vitest";
import { nextTick } from "vue";
import StationCards from "@/components/StationCards.vue";
import { forgetLayerTicks } from "@/composables/useMapLayers";
import type { SizeClass } from "@/lib/layout";
import { fakeDaemon, withDaemon } from "@/test/context";
import { NOW, ago, station } from "@/test/fixtures";
import { cssRule } from "@/test/css";
import { DURING, satelliteCard, satellitesMessage } from "@/test/satellitefixtures";

const car = station("OH2ZMA-9", { lat: 60.1, lon: 24.8, distance_km: 11, bearing_deg: 126, last_heard: ago(120) });

/** The cards' row with the satellites layer ticked on and the daemon's message of the ISS and SONATE-2 told. */
function make(rows: ReturnType<typeof station>[] = [], size: SizeClass = "desktop") {
  localStorage.setItem("NeoAPRS.layer.satellites", "on");
  forgetLayerTicks();
  const daemon = fakeDaemon({ now: NOW });
  const wrapper = mount(StationCards, { props: { rows, size }, global: withDaemon(daemon), attachTo: document.body });
  const tell = async (...ids: number[]) => {
    daemon.satelliteStore.handlers.satellites(
      satellitesMessage({
        cards: ids.map((id) =>
          id === 25544 ? satelliteCard({ path: "ARISS" }) : satelliteCard({ id, name: "SONATE-2", path: "" }),
        ),
      }),
    );
    await nextTick();
  };
  return { wrapper, daemon, layer: daemon.satellites, tell };
}

afterEach(() => {
  vi.useRealTimers();
  vi.restoreAllMocks();
  document.body.innerHTML = "";
  localStorage.clear();
  forgetLayerTicks();
});

describe("SatelliteCard in the cards' row", () => {
  it("shows a card for each satellite opened, oldest first, with its name, kind, path to copy and the table to tune", async () => {
    const page = make();
    page.layer.open(25544);
    page.layer.open(59112);
    await page.tell(25544, 59112);
    const cards = page.wrapper.findAll(".satcard");
    expect(cards.map((card) => card.find(".card-call").text())).toEqual(["ISS", "SONATE-2"]);
    const iss = cards[0];
    expect(iss?.find(".card-title .muted").text()).toBe("Satellite");
    expect(iss?.find(".copyfield code").text()).toBe("ARISS");
    expect(cards[1]?.find(".copyfield").exists()).toBe(false);
    expect(iss?.findAll(".satcard-tune tbody tr").map((row) => row.text())).toEqual([
      expect.stringContaining("437.834"),
      expect.stringContaining("437.816"),
    ]);
    expect(page.wrapper.find(".cards-closeall").exists()).toBe(true);
  });

  it("closes by its cross, and Close all closes the satellites' cards with the stations'", async () => {
    const page = make([car]);
    page.layer.open(25544);
    page.layer.open(59112);
    await page.tell(25544, 59112);
    await page.wrapper.findAll(".satcard")[1]?.find(".card-close").trigger("click");
    expect(page.layer.opened.value).toEqual([25544]);
    await page.wrapper.find(".cards-closeall").trigger("click");
    expect(page.layer.opened.value).toEqual([]);
    expect(page.wrapper.emitted("closeAll")).toHaveLength(1);
  });

  it("on a phone stands in the sheet with the station's card and another satellite's", async () => {
    const page = make([car], "phone");
    page.layer.open(25544);
    await nextTick();
    page.layer.open(59112);
    await page.tell(25544, 59112);
    expect(page.wrapper.emitted("closeAll")).toBeUndefined();
    expect(page.layer.opened.value).toEqual([25544, 59112]);
    expect(page.wrapper.findAll(".cardstack > .card")).toHaveLength(3);
  });

  it("on a phone opens with its rows, Downlink, Uplink, Mode and Path, at most a share of the map high so the map shows above it", async () => {
    const page = make([], "phone");
    page.layer.open(25544);
    await page.tell(25544);
    const stack = page.wrapper.find(".cardstack");
    expect(stack.classes()).toEqual(expect.arrayContaining(["sheet", "expanded", "bounded"]));
    expect(page.wrapper.find(".sheet-grip").attributes("aria-expanded")).toBe("true");
    expect(cssRule(".size-phone .cardstack.bounded")).toMatch(/max-height:\s*\d+%/);
    expect(Number(/max-height:\s*(\d+)%/.exec(cssRule(".size-phone .cardstack.bounded"))?.[1])).toBeLessThanOrEqual(65);
    await page.wrapper.find(".sheet-grip").trigger("click");
    expect(stack.classes()).not.toContain("expanded");
  });

  it("closes the oldest satellite card when the row is wider than the map, as the station cards do", async () => {
    vi.spyOn(HTMLElement.prototype, "offsetWidth", "get").mockReturnValue(340);
    vi.spyOn(HTMLElement.prototype, "clientWidth", "get").mockImplementation(function (this: HTMLElement) {
      return this.classList.contains("cardstack") ? 520 : 0;
    });
    const page = make();
    page.layer.open(25544);
    page.layer.open(59112);
    await page.tell(25544, 59112);
    await nextTick();
    await nextTick();
    expect(page.layer.opened.value).toEqual([59112]);
    expect(page.wrapper.emitted("overflow")).toBeUndefined();
  });

  it("shows the Doppler now, the time left and the elevation while the satellite is up in its pass", async () => {
    vi.useFakeTimers({ now: DURING });
    const page = make();
    page.layer.open(25544);
    await page.tell(25544);
    const rows = Object.fromEntries(
      page.wrapper
        .findAll(".satcard dt:not(.layercard-room)")
        .map((dt) => [dt.text(), dt.element.nextElementSibling?.textContent ?? ""]),
    );
    expect(rows).toMatchObject({ Doppler: "+8.4 kHz", Elevation: "4°", "Time left": "9 min" });
  });
});
