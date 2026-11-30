import { mount } from "@vue/test-utils";
import { afterEach, describe, expect, it, vi } from "vitest";
import { computed, nextTick, shallowRef } from "vue";
import StationCards from "@/components/StationCards.vue";
import type { LayerTraffic, OpenThing } from "@/composables/useLayerThings";
import { forgetLayerTicks } from "@/composables/useMapLayers";
import type { SizeClass } from "@/lib/layout";
import { cssRule, mediaRule } from "@/test/css";
import { fakeDaemon, withDaemon } from "@/test/context";
import { NOW, ago, station } from "@/test/fixtures";
import { ship } from "@/test/layerfixtures";
import { satelliteCard, satelliteMark, satellitesMessage } from "@/test/satellitefixtures";

const car = station("OH2ZMA-9", { lat: 60.1, lon: 24.8, distance_km: 11, bearing_deg: 126, last_heard: ago(120) });
const boat: OpenThing = { layer: "ships", thing: ship({ at: ago(65) }), source: "receiver" };
const IDS = [25544, 59112, 43017, 27607, 44909];

/** The cards' sheet with the satellites layer on, a ship's card the test opens, and the daemon's satellites. */
function make(rows: ReturnType<typeof station>[] = [], size: SizeClass = "phone") {
  localStorage.setItem("NeoAPRS.layer.satellites", "on");
  forgetLayerTicks();
  const thing = shallowRef<OpenThing | null>(null);
  const traffic: LayerTraffic = {
    looked: computed(() => []),
    tables: computed(() => new Map()),
    card: thing,
    trail: computed(() => []),
    open: () => undefined,
    close: vi.fn(() => {
      const was = thing.value !== null;
      thing.value = null;
      return was;
    }),
  };
  const daemon = fakeDaemon({ traffic, now: NOW });
  const wrapper = mount(StationCards, { props: { rows, size }, global: withDaemon(daemon), attachTo: document.body });
  const open = async (...ids: number[]) => {
    for (const id of ids) daemon.satellites.open(id);
    daemon.satelliteStore.handlers.satellites(
      satellitesMessage({
        satellites: IDS.map((id, i) => satelliteMark(id, `SAT-${i + 1}`)),
        cards: daemon.satellites.opened.value.map((id, i) => satelliteCard({ id, name: `SAT-${i + 1}`, path: "" })),
      }),
    );
    await nextTick();
    await nextTick();
  };
  return { wrapper, thing, traffic, layer: daemon.satellites, open };
}

/** The cards from the top of the sheet down: by their order in the style, which puts the newest first. */
function fromTop(wrapper: ReturnType<typeof make>["wrapper"]): string[] {
  const cards = wrapper.findAll(".cardstack > .card");
  return cards
    .map((card) => ({
      order: Number((card.element as HTMLElement).style.order || 0),
      name: card.find("strong").text(),
    }))
    .sort((a, b) => a.order - b.order)
    .map((card) => card.name);
}

afterEach(() => {
  vi.restoreAllMocks();
  document.body.innerHTML = "";
  localStorage.clear();
  forgetLayerTicks();
});

describe("StationCards: several cards in a phone's sheet", () => {
  it("holds two satellites' cards, the newest on top, each with its own cross", async () => {
    const page = make();
    await page.open(25544, 59112);
    expect(page.layer.opened.value).toEqual([25544, 59112]);
    const stack = page.wrapper.find(".cardstack");
    expect(stack.classes()).toEqual(expect.arrayContaining(["sheet", "several", "bounded", "expanded"]));
    expect(fromTop(page.wrapper)).toEqual(["SAT-2", "SAT-1"]);
    expect(page.wrapper.findAll(".satcard .card-close")).toHaveLength(2);
    await page.wrapper.find(".satcard[data-satellite='59112'] .card-close").trigger("click");
    expect(page.layer.opened.value).toEqual([25544]);
    expect(page.wrapper.find(".cardstack").classes()).not.toContain("several");
  });

  it("holds five, and a station's and a ship's card beside them, none closing another", async () => {
    const page = make([car]);
    page.thing.value = boat;
    await nextTick();
    await page.open(...IDS);
    expect(page.wrapper.emitted("closeAll")).toBeUndefined();
    expect(page.traffic.close).not.toHaveBeenCalled();
    expect(page.layer.opened.value).toEqual(IDS);
    expect(fromTop(page.wrapper)).toEqual(["SAT-5", "SAT-4", "SAT-3", "SAT-2", "SAT-1", boat.thing.name, "OH2ZMA-9"]);
    await page.wrapper.setProps({ rows: [station("OH2XYZ", { lat: 60.2, lon: 24.9 })] });
    expect(page.layer.opened.value).toEqual(IDS);
    expect(page.thing.value).not.toBeNull();
    expect(fromTop(page.wrapper)[0]).toBe("OH2XYZ");
    expect(page.wrapper.findAll(".cardstack > .card .card-close")).toHaveLength(7);
  });

  it("a swipe down on the folded sheet closes the card on top, and only that one", async () => {
    const page = make();
    await page.open(25544, 59112);
    const grip = page.wrapper.find(".sheet-grip").element;
    const swipe = (from: number, to: number) => {
      grip.dispatchEvent(new MouseEvent("pointerdown", { clientY: from, bubbles: true }));
      grip.dispatchEvent(new MouseEvent("pointerup", { clientY: to, bubbles: true }));
    };
    swipe(100, 300);
    await nextTick();
    expect(page.wrapper.find(".cardstack").classes()).not.toContain("expanded");
    expect(page.layer.opened.value).toEqual([25544, 59112]);
    swipe(100, 300);
    await nextTick();
    expect(page.layer.opened.value).toEqual([25544]);
  });

  it("scrolls inside a sheet bounded to part of the map, its grip staying at the top", () => {
    const bounded = cssRule(".size-phone .cardstack.bounded");
    expect(Number(/max-height:\s*(\d+)%/.exec(bounded)?.[1])).toBeLessThanOrEqual(65);
    expect(cssRule(".size-phone .cardstack.several")).toMatch(/overflow-y:\s*auto/);
    expect(cssRule(".size-phone .cardstack.several .card")).toMatch(/flex:\s*none/);
    expect(cssRule(".size-phone .cardstack.several .sheet-grip")).toMatch(/position:\s*sticky/);
    expect(mediaRule("(orientation: landscape)", ".size-phone .cardstack.bounded")).toMatch(/max-height/);
  });

  it("on a desktop puts the cards in the row as before, with no order of a sheet", async () => {
    const page = make([car], "desktop");
    await page.open(25544, 59112);
    expect(page.wrapper.find(".cardstack").classes()).not.toContain("several");
    expect(page.wrapper.findAll(".cardstack > .card").every((card) => !(card.element as HTMLElement).style.order)).toBe(
      true,
    );
  });
});
