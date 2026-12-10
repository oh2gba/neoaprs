import "@/test/mockmap";
import { flushPromises } from "@vue/test-utils";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { nextTick } from "vue";
import { forgetMapFilter } from "@/composables/useMapFilter";
import { forgetMapLook } from "@/composables/useMapLook";
import { FakeMap, FakeMarker, resetFakes } from "@/test/fakemap";
import { ofRadios } from "@/test/context";
import { NOW, heardBy, mapState, radioRow, station, table } from "@/test/fixtures";
import { tell } from "@/test/context";
import { ATTRIBUTION, IMAGERY_ATTRIBUTION } from "@/lib/basemapstyle";

const stations = () =>
  table(
    station("OH2GBA", { is_me: true, lat: 60.17, lon: 24.94, symbol_code: "-", heard: {} }),
    station("ON-AIR", { symbol_code: ">", heard: heardBy([1, 3]) }),
    station("MERC", { symbol_code: "-", heard: heardBy([2, 1]) }),
    station("NET", { symbol_code: "-", heard: {}, heard_is: 3 }),
    station("DIGI", { symbol_code: "#", heard: heardBy([1, 1], [2, 1]) }),
    station("WX", { symbol_table: "/", symbol_code: "_", heard: heardBy([1, 1]) }),
    station("ITEM", { kind: "item", symbol_code: ">", heard: heardBy([2, 1]) }),
  );
const radios = () => ofRadios(radioRow(1, "kenwood-tnc2"), radioRow(2, "mercury"));

const calls = () =>
  FakeMarker.live()
    .map((marker) => marker.element.textContent)
    .sort();
const control = () => FakeMap.last().controls.find((box) => box.classList.contains("layers-ctrl"));
const tick = (selector: string) => control()?.querySelector<HTMLInputElement>(`${selector} input`);

async function mounted() {
  const { mountStationMap } = await import("@/test/stationmap");
  const made = mountStationMap({
    stations: stations(),
    selected: null,
    focus: null,
    home: { lat: 60.17, lon: 24.94 },
    now: NOW,
    dark: false,
    aging: { defaultMin: 0 },
    ...radios(),
  });
  await flushPromises();
  FakeMap.last().fire("style.load");
  return made;
}

async function click(selector: string): Promise<void> {
  if (!control()?.querySelector(".layers-box")) control()?.querySelector<HTMLButtonElement>(".layers-toggle")?.click();
  await nextTick();
  tick(selector)?.click();
  await nextTick();
}

beforeEach(() => {
  resetFakes();
  localStorage.clear();
  forgetMapFilter();
  forgetMapLook();
});
afterEach(() => document.body.replaceChildren());

describe("the map's stations by radio and by kind", () => {
  it("shows every station, object and item with nothing switched off", async () => {
    await mounted();
    expect(calls()).toEqual(["DIGI", "ITEM", "MERC", "NET", "OH2GBA", "ON-AIR", "WX"]);
  });

  it("shows what a ticked radio heard and drops what only an unticked one did, ours always staying", async () => {
    await mounted();
    await click('[data-heard="1"]');
    expect(calls()).toEqual(["DIGI", "ITEM", "MERC", "NET", "OH2GBA"]);
    await click('[data-heard="2"]');
    expect(calls()).toEqual(["NET", "OH2GBA"]);
    await click('[data-heard="internet"]');
    expect(calls()).toEqual(["OH2GBA"]);
    await click('[data-heard="1"]');
    expect(calls()).toEqual(["DIGI", "OH2GBA", "ON-AIR", "WX"]);
  });

  it("needs the kind ticked as well, an item by its symbol like a station", async () => {
    await mounted();
    await click('[data-kind="mobile"]');
    expect(calls()).toEqual(["DIGI", "MERC", "NET", "OH2GBA", "WX"]);
    await click('[data-kind="digis"]');
    await click('[data-kind="weather"]');
    expect(calls()).toEqual(["MERC", "NET", "OH2GBA"]);
    await click('[data-kind="fixed"]');
    expect(calls()).toEqual(["OH2GBA"]);
  });

  it("draws the Mercury radio only while its tick and its kinds are on, tracks with the markers", async () => {
    await mounted();
    await click('[data-heard="1"]');
    await click('[data-heard="internet"]');
    await click('[data-kind="digis"]');
    expect(calls()).toEqual(["ITEM", "MERC", "OH2GBA"]);
  });
});

describe("the map's look", () => {
  const sea = (): unknown => {
    const style = FakeMap.last().styles.at(-1) as { layers: { id: string; paint?: Record<string, unknown> }[] };
    return style.layers.find((layer) => layer.id === "background")?.paint?.["background-color"];
  };

  it("sets the style again in the look chosen, and keeps it for the next map", async () => {
    await mounted();
    const before = sea();
    control()?.querySelector<HTMLButtonElement>(".layers-toggle")?.click();
    await nextTick();
    tick('[data-look="grey"]')?.click();
    await nextTick();
    expect(sea()).not.toBe(before);
    expect(localStorage.getItem("NeoAPRS.map.look")).toBe("grey");
  });

  it("asks the daemon for the satellite pictures of the map's box only in the Satellite look, with EOX's credit", async () => {
    const { daemon } = await mounted();
    const sources = () => (FakeMap.last().styles.at(-1) as { sources: Record<string, unknown> }).sources;
    const credits = () => [...document.querySelectorAll(".attrib-map")].map((line) => line.textContent);
    await tell(daemon, { map: mapState({ box: [22, 59, 26, 61] }) });
    document.querySelector<HTMLButtonElement>(".attrib-toggle")?.click();
    await nextTick();
    expect(credits()).toEqual([ATTRIBUTION]);
    expect(sources()).not.toHaveProperty("imagery");
    control()?.querySelector<HTMLButtonElement>(".layers-toggle")?.click();
    await nextTick();
    tick('[data-look="satellite"]')?.click();
    await nextTick();
    expect(sources()["imagery"]).toMatchObject({
      type: "raster",
      tiles: ["http://127.0.0.1:7303/imagery/{z}/{x}/{y}.jpg"],
      bounds: [22, 59, 26, 61],
      maxzoom: 13,
    });
    expect(credits()).toEqual([IMAGERY_ATTRIBUTION, ATTRIBUTION]);
    await tell(daemon, { map: mapState({ box: [21, 58, 27, 62] }) });
    expect(sources()["imagery"]).toMatchObject({ bounds: [21, 58, 27, 62] });
    tick('[data-look="street"]')?.click();
    await nextTick();
    expect(sources()).not.toHaveProperty("imagery");
    expect(credits()).toEqual([ATTRIBUTION]);
  });

  it("gives the markers and the layers, not the controls, the colours that read over pictures while the pictures are drawn", async () => {
    const { daemon } = await mounted();
    const map = FakeMap.last();
    const over = () => map.getCanvasContainer().classList.contains("over-pictures");
    /** The new style is set and its layers are made, as the map does. */
    const styled = async (change: () => Promise<unknown>) => {
      await change();
      map.fire("style.load");
    };
    await styled(() => click('[data-look="satellite"]'));
    expect(over()).toBe(false);
    await styled(() => tell(daemon, { map: mapState({ box: [22, 59, 26, 61] }) }));
    expect(over()).toBe(true);
    expect(control()?.closest(".over-pictures")).toBeNull();
    await styled(() => tell(daemon, { dark: true }));
    expect(over()).toBe(true);
    await styled(() => click('[data-look="street"]'));
    expect(over()).toBe(false);
  });

  it("credits EOX only while pictures are drawn: not in the Satellite look before the map's box is known", async () => {
    const { daemon } = await mounted();
    const credits = () => [...document.querySelectorAll(".attrib-map")].map((line) => line.textContent);
    document.querySelector<HTMLButtonElement>(".attrib-toggle")?.click();
    await click('[data-look="satellite"]');
    expect(credits()).toEqual([ATTRIBUTION]);
    await tell(daemon, { map: mapState({ box: [22, 59, 26, 61] }) });
    expect(credits()).toEqual([IMAGERY_ATTRIBUTION, ATTRIBUTION]);
  });

  it("sets the style again once for each change of what it is made of, and not for a box it does not draw", async () => {
    const { daemon } = await mounted();
    const styles = () => FakeMap.last().styles.length;
    const before = styles();
    await tell(daemon, { map: mapState({ box: [22, 59, 26, 61] }) });
    expect(styles()).toBe(before);
    await tell(daemon, { dark: true });
    expect(styles()).toBe(before + 1);
    await click('[data-look="satellite"]');
    expect(styles()).toBe(before + 2);
    await tell(daemon, { map: mapState({ box: [21, 58, 27, 62] }) });
    expect(styles()).toBe(before + 3);
  });
});
