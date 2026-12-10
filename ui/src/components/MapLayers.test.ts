import { mount, type VueWrapper } from "@vue/test-utils";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { nextTick } from "vue";
import MapLayers from "@/components/MapLayers.vue";
import { forgetLayerTicks } from "@/composables/useMapLayers";
import { forgetMapFilter } from "@/composables/useMapFilter";
import { forgetMapLook } from "@/composables/useMapLook";
import { t } from "@/i18n";
import { MARKS } from "@/lib/layers/marks";
import { LAYER_TABLE, layerRows } from "@/lib/layers/table";
import { cssRule, mediaRule } from "@/test/css";
import { fakeDaemon, ofRadios, tell, withDaemon, type FakeDaemon, type Given } from "@/test/context";
import { mapState, radioRow } from "@/test/fixtures";
import { mapLayer } from "@/test/layerfixtures";
import type { MapLayer } from "@/protocol/protocol";

let place: HTMLElement;
let wrapper: VueWrapper | null = null;

function mounted(
  layers: MapLayer[] = [mapLayer("aircraft"), mapLayer("ships")],
  counts?: Record<string, number | null>,
  more: Given = {},
): { daemon: FakeDaemon } {
  const daemon = fakeDaemon({ map: mapState({ layers }), ...more });
  wrapper = mount(MapLayers, {
    props: { place, ...(counts ? { counts } : {}) },
    global: withDaemon(daemon),
    attachTo: document.body,
  });
  return { daemon };
}

const button = () => place.querySelector<HTMLButtonElement>(".layers-toggle");
const box = () => place.querySelector(".layers-box");
const rowIds = () =>
  [...place.querySelectorAll<HTMLElement>(".layers-row[data-layer]")].map((row) => row.dataset["layer"]);
const thinLine = () => place.querySelector(".layers-rule:has(+ [data-layer=aircraft])");
const row = (id: string) => place.querySelector<HTMLElement>(`.layers-row[data-layer="${id}"]`);
const tick = (id: string) => row(id)?.querySelector<HTMLInputElement>("input[type=checkbox]");

async function openBox(): Promise<void> {
  button()?.click();
  await nextTick();
}

beforeEach(() => {
  localStorage.clear();
  forgetLayerTicks();
  forgetMapFilter();
  forgetMapLook();
  place = document.createElement("div");
  document.body.appendChild(place);
});

afterEach(() => {
  wrapper?.unmount();
  wrapper = null;
  place.remove();
});

describe("the Layers button", () => {
  it("stands in its place among the map's controls, with no text on the page and its one word as its name and title", () => {
    mounted();
    const toggle = button();
    expect(toggle).not.toBeNull();
    expect(toggle?.textContent?.trim()).toBe("");
    expect(toggle?.getAttribute("aria-label")).toBe("Layers");
    expect(toggle?.getAttribute("title")).toBe("Layers");
    expect(toggle?.getAttribute("aria-expanded")).toBe("false");
    expect(box()).toBeNull();
  });

  it("is not drawn before the map has its controls", () => {
    const daemon = fakeDaemon({ map: mapState() });
    wrapper = mount(MapLayers, { props: { place: null }, global: withDaemon(daemon), attachTo: document.body });
    expect(document.querySelector(".layers-toggle")).toBeNull();
  });

  it("answers to 40 px on a phone, as the zoom buttons do, by being a button of their group", () => {
    mounted();
    expect(button()?.closest(".layers")?.parentElement).toBe(place);
    expect(mediaRule("(pointer: coarse)", ".maplibregl-ctrl.maplibregl-ctrl-group button")).toMatch(/width:\s*40px/);
  });

  it("has rows a finger high on a touch screen, being ticks of the page's own kind", async () => {
    mounted();
    await openBox();
    expect(row("grid")?.classList.contains("check")).toBe(true);
    expect(mediaRule("(pointer: coarse)", ".check")).toMatch(/min-height:\s*40px/);
  });

  it("opens the box, and a second press, a press outside or Esc closes it, Esc giving the focus back to the button", async () => {
    mounted();
    await openBox();
    expect(box()).not.toBeNull();
    expect(button()?.getAttribute("aria-expanded")).toBe("true");
    button()?.click();
    await nextTick();
    expect(box()).toBeNull();

    await openBox();
    tick("tracks")?.dispatchEvent(new PointerEvent("pointerdown", { bubbles: true }));
    await nextTick();
    expect(box()).not.toBeNull(); // (a press inside leaves it open)
    document.body.dispatchEvent(new PointerEvent("pointerdown", { bubbles: true }));
    await nextTick();
    expect(box()).toBeNull();

    await openBox();
    tick("grid")?.focus();
    tick("grid")?.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
    await nextTick();
    expect(box()).toBeNull();
    expect(document.activeElement).toBe(button());
  });
});

describe("the rows of the box", () => {
  it("are Tracks, ALOHA circle, Locator grid, Day and night, Satellites and Fireworks, each with its mark, and no row of things while the station has no source for them", async () => {
    mounted();
    await openBox();
    expect(rowIds()).toEqual(["tracks", "aloha", "grid", "daynight", "satellites", "fireworks"]);
    expect([...place.querySelectorAll(".layers-row[data-layer] .layers-name")].map((name) => name.textContent)).toEqual(
      ["Tracks", "ALOHA circle", "Locator grid", "Day and night", "Satellites", "Fireworks"],
    );
    expect(row("tracks")?.querySelector(".layermark path")?.getAttribute("d")).toBe(MARKS.track.d);
    expect(row("aloha")?.querySelector(".layermark path")?.getAttribute("stroke-dasharray")).toBe(MARKS.circle.dash);
    expect(row("grid")?.querySelector(".layermark path")?.getAttribute("d")).toBe(MARKS.grid.d);
    expect(thinLine()).toBeNull();
  });

  it("have Aircraft and Ships under a thin line while the station has a source for them, the service's own name after the name and none for the own receiver", async () => {
    mounted([mapLayer("aircraft", { source: "adsbfi" }), mapLayer("ships", { source: "receiver" })]);
    await openBox();
    expect(rowIds()).toEqual(["tracks", "aloha", "grid", "daynight", "satellites", "fireworks", "aircraft", "ships"]);
    expect(thinLine()?.nextElementSibling).toBe(row("aircraft"));
    expect(row("aircraft")?.querySelector(".layers-name")?.textContent).toBe("Aircraft");
    expect(row("aircraft")?.querySelector(".layers-source")?.textContent).toBe("adsb.fi");
    expect(row("aircraft")?.querySelector(".layermark path")?.getAttribute("d")).toBe(MARKS.airliner.d);
    expect(row("ships")?.querySelector(".layers-name")?.textContent).toBe("Ships");
    expect(row("ships")?.querySelector(".layers-source")).toBeNull();
    expect(row("ships")?.querySelector(".layermark path")?.getAttribute("d")).toBe(MARKS.hull.d);
  });

  it("mark aircraft in their own yellow with a dark outline, ships in the layers' colour, as the map draws them", async () => {
    mounted([mapLayer("aircraft", { source: "adsbfi" }), mapLayer("ships", { source: "receiver" })]);
    await openBox();
    const plane = row("aircraft")?.querySelector(".layermark path");
    expect(plane?.getAttribute("fill")).toBe("var(--map-aircraft)");
    expect(plane?.getAttribute("stroke")).toBe("var(--map-aircraft-edge)");
    expect(Number(plane?.getAttribute("stroke-width"))).toBeGreaterThan(0);
    const hull = row("ships")?.querySelector(".layermark path");
    expect(hull?.getAttribute("fill")).toBe("var(--map-layer)");
    expect(hull?.getAttribute("stroke")).toBe("none");
    expect(row("satellites")?.querySelector(".layermark path")?.getAttribute("fill")).toBe("var(--map-satellite)");
  });

  it("give a Radarcape's aircraft no source word, as any own receiver", () => {
    expect(
      layerRows([mapLayer("aircraft", { source: "radarcape" }), mapLayer("ships")]).map((one) => one.source),
    ).toEqual([null, null, null, null, null, null, null]);
  });

  it("name adsb.lol and Fintraffic by their own names", () => {
    expect(
      layerRows([mapLayer("aircraft", { source: "adsblol" }), mapLayer("ships", { source: "fintraffic" })]).map(
        (one) => one.source,
      ),
    ).toEqual([null, null, null, null, null, null, "adsb.lol", "Fintraffic"]);
  });

  it("have no Aircraft row with the source none, and no row of things from a daemon that tells no layers", () => {
    expect(layerRows([mapLayer("aircraft"), mapLayer("ships", { source: "fintraffic" })]).map((one) => one.id)).toEqual(
      ["tracks", "aloha", "grid", "daynight", "satellites", "fireworks", "ships"],
    );
    expect(layerRows([]).map((one) => one.id)).toEqual([
      "tracks",
      "aloha",
      "grid",
      "daynight",
      "satellites",
      "fireworks",
    ]);
    expect(layerRows(undefined).map((one) => one.id)).toEqual([
      "tracks",
      "aloha",
      "grid",
      "daynight",
      "satellites",
      "fireworks",
    ]);
  });

  it("have Day and night after Locator grid on every station, with a radio of any kind or none", async () => {
    const rowsOf = async (given: Given) => {
      mounted(undefined, undefined, given);
      await openBox();
      const ids = rowIds();
      wrapper?.unmount();
      return ids;
    };
    expect(await rowsOf(ofRadios())).toEqual(["tracks", "aloha", "grid", "daynight", "satellites", "fireworks"]);
    expect(await rowsOf(ofRadios(radioRow(1, "kenwood-tnc2")))).toEqual([
      "tracks",
      "aloha",
      "grid",
      "daynight",
      "satellites",
      "fireworks",
    ]);
    mounted(undefined, undefined, ofRadios(radioRow(2, "dummy-hf")));
    await openBox();
    expect(rowIds()).toEqual(["tracks", "aloha", "grid", "daynight", "satellites", "fireworks"]);
    expect(row("daynight")?.querySelector(".layers-name")?.textContent).toBe("Day and night");
    expect(row("daynight")?.querySelector(".layermark path")?.getAttribute("d")).toBe(MARKS.daynight.d);
    expect(row("daynight")?.querySelector(".layers-source")).toBeNull();
    expect(row("daynight")?.querySelector(".layers-count")).toBeNull();
    expect(thinLine()).toBeNull();
  });

  it("have Fireworks last of the station's own, with its burst in the accent, off out of the box and kept per browser", async () => {
    mounted([mapLayer("aircraft", { source: "adsbfi" })]);
    await openBox();
    expect(row("fireworks")?.nextElementSibling).toBe(thinLine());
    expect(row("fireworks")?.querySelector(".layers-name")?.textContent).toBe("Fireworks");
    expect(row("fireworks")?.querySelector(".layermark path")?.getAttribute("d")).toBe(MARKS.burst.d);
    expect(row("fireworks")?.querySelector(".layermark path")?.getAttribute("stroke")).toBe("var(--accent)");
    expect(tick("fireworks")?.checked).toBe(false);
    tick("fireworks")?.click();
    await nextTick();
    expect(localStorage.getItem("NeoAPRS.layer.fireworks")).toBe("on");
  });

  it("have Day and night before the thin line", async () => {
    mounted([mapLayer("aircraft", { source: "adsbfi" })]);
    await openBox();
    expect(rowIds()).toEqual(["tracks", "aloha", "grid", "daynight", "satellites", "fireworks", "aircraft"]);
    expect(thinLine()?.nextElementSibling).toBe(row("aircraft"));
  });

  it("do not come and go while the box is open: they follow the station when it opens again", async () => {
    const { daemon } = mounted();
    await openBox();
    await tell(daemon, {
      map: mapState({ layers: [mapLayer("aircraft", { source: "receiver" }), mapLayer("ships")] }),
    });
    expect(rowIds()).toEqual(["tracks", "aloha", "grid", "daynight", "satellites", "fireworks"]);
    button()?.click();
    await nextTick();
    await openBox();
    expect(rowIds()).toEqual(["tracks", "aloha", "grid", "daynight", "satellites", "fireworks", "aircraft"]);
  });

  it("keep the room of a count at one width in tabular figures on every row of things: a number, a dash while away, nothing while off", async () => {
    mounted([mapLayer("aircraft", { source: "adsbfi" }), mapLayer("ships", { source: "fintraffic" })], {
      aircraft: 1043,
    });
    await openBox();
    expect(row("aircraft")?.querySelector(".layers-count")?.textContent).toBe("1043");
    expect(row("ships")?.querySelector(".layers-count")?.textContent).toBe("");
    expect(row("tracks")?.querySelector(".layers-count")).toBeNull();
    await wrapper?.setProps({ counts: { aircraft: null, ships: 7 } });
    expect(row("aircraft")?.querySelector(".layers-count")?.textContent).toBe("–");
    expect(row("ships")?.querySelector(".layers-count")?.textContent).toBe("7");
    expect(cssRule(".layers-count")).toMatch(/min-width:\s*4ch/);
    expect(cssRule(".layers-count")).toMatch(/font-variant-numeric:\s*tabular-nums/);
    expect(cssRule(".layers-count")).toMatch(/flex:\s*none/);
  });

  it("fit the box on a phone (375 px) in English, the longest with its source and its count", () => {
    // The box beside the button has 375 - 10 - 40 - 8 - 16 = 301 px; a row less its padding, tick,
    // mark and gaps has 245 px for its words, about 28 characters at 14 px, and a row of things
    // after its source and its count has 245 - 8 - 4ch - 8 about 26 characters for its name and
    // source.
    for (const entry of LAYER_TABLE) {
      const words = t(entry.name);
      expect(words.length, words).toBeLessThanOrEqual(entry.part === "own" ? 28 : 26 - "Fintraffic".length);
    }
    expect(cssRule(".layers-box")).toMatch(/max-width:\s*calc\(100vw - 80px\)/);
  });
});

describe("the ticks", () => {
  it("are Tracks and ALOHA circle on out of the box, the rest off", async () => {
    mounted([mapLayer("aircraft", { source: "receiver" }), mapLayer("ships", { source: "receiver" })]);
    await openBox();
    expect(["tracks", "aloha", "grid", "aircraft", "ships"].map((id) => tick(id)?.checked)).toEqual([
      true,
      true,
      false,
      false,
      false,
    ]);
  });

  it("are off for Day and night out of the box, and its tick is this browser's", async () => {
    mounted();
    await openBox();
    expect(tick("daynight")?.checked).toBe(false);
    tick("daynight")?.click();
    await nextTick();
    expect(localStorage.getItem("NeoAPRS.layer.daynight")).toBe("on");
    expect(tick("daynight")?.checked).toBe(true);
  });

  it("are this browser's, and there again after a reload", async () => {
    mounted([mapLayer("aircraft", { source: "receiver" }), mapLayer("ships")]);
    await openBox();
    tick("tracks")?.click();
    tick("grid")?.click();
    tick("aircraft")?.click();
    await nextTick();
    expect(localStorage.getItem("NeoAPRS.layer.tracks")).toBe("off");
    expect(localStorage.getItem("NeoAPRS.layer.grid")).toBe("on");
    expect(localStorage.getItem("NeoAPRS.layer.aircraft")).toBe("on");
    wrapper?.unmount();
    forgetLayerTicks(); // (a reload)
    mounted([mapLayer("aircraft", { source: "receiver" }), mapLayer("ships")]);
    await openBox();
    expect(["tracks", "aloha", "grid", "aircraft"].map((id) => tick(id)?.checked)).toEqual([false, true, true, true]);
  });
});

describe("the groups of the box", () => {
  const radios = () =>
    ofRadios(radioRow(1, "kenwood-tnc2"), radioRow(2, "dummy", { name: "Hill" }), radioRow(3, "mercury"));
  const names = (selector: string) =>
    [...place.querySelectorAll(selector)].map((one) => one.querySelector(".layers-name")?.textContent);
  const pick = (selector: string) => place.querySelector<HTMLInputElement>(`${selector} input`);

  it("have Stations heard on and Kinds on top, then a line, then today's layers, then Map", async () => {
    mounted([mapLayer("aircraft")], undefined, radios());
    await openBox();
    const heads = [...place.querySelectorAll(".layers-head")].map((head) => head.textContent);
    expect(heads).toEqual(["Stations heard on", "Kinds", "Map"]);
    const order = [...place.querySelectorAll(".layers-box > *")].map((one) => one.className.split(" ").pop());
    expect(order.indexOf("layers-head")).toBe(0);
    const first = place.querySelector(".layers-box > .layers-rule");
    expect(first?.nextElementSibling).toBe(row("tracks"));
    expect(first?.previousElementSibling?.getAttribute("data-kind")).toBe("digis");
  });

  it("list one tick for each radio by its name and one for Internet, then the four kinds", async () => {
    mounted([], undefined, radios());
    await openBox();
    expect(names("[data-heard]")).toEqual(["Packet", "Hill", "Mercury", "Internet"]);
    expect(names("[data-kind]")).toEqual(["Mobile", "Fixed", "Weather", "Digipeaters"]);
  });

  it("are all ticked out of the box, and the Layers button carries no mark", async () => {
    mounted([], undefined, radios());
    await openBox();
    expect(
      [...place.querySelectorAll<HTMLInputElement>("[data-heard] input, [data-kind] input")].every((i) => i.checked),
    ).toBe(true);
    expect(button()?.dataset["filtered"]).toBe("false");
  });

  it("put a mark on the Layers button while any tick is off and take it off when all are on again", async () => {
    mounted([], undefined, radios());
    await openBox();
    pick('[data-heard="2"]')?.click();
    await nextTick();
    expect(button()?.dataset["filtered"]).toBe("true");
    pick('[data-heard="2"]')?.click();
    pick('[data-kind="weather"]')?.click();
    await nextTick();
    expect(button()?.dataset["filtered"]).toBe("true");
    pick('[data-kind="weather"]')?.click();
    await nextTick();
    expect(button()?.dataset["filtered"]).toBe("false");
  });

  it("keep what is off for this browser, and a radio added later is on", async () => {
    mounted([], undefined, radios());
    await openBox();
    pick('[data-heard="internet"]')?.click();
    pick('[data-kind="mobile"]')?.click();
    await nextTick();
    expect(localStorage.getItem("NeoAPRS.map.hidden")).toBe("internet,kind.mobile");
    wrapper?.unmount();
    forgetMapFilter();
    mounted([], undefined, ofRadios(radioRow(1, "kenwood-tnc2"), radioRow(5, "mercury")));
    await openBox();
    expect(pick('[data-heard="internet"]')?.checked).toBe(false);
    expect(pick('[data-kind="mobile"]')?.checked).toBe(false);
    expect(pick('[data-heard="5"]')?.checked).toBe(true);
    expect(button()?.dataset["filtered"]).toBe("true");
  });

  it("do not count a switched-off radio that was removed: its tick is gone and nothing is hidden by it", async () => {
    localStorage.setItem("NeoAPRS.map.hidden", "9");
    mounted([], undefined, radios());
    await openBox();
    expect(button()?.dataset["filtered"]).toBe("false");
  });
});

describe("the Map choice", () => {
  const looks = () => [...place.querySelectorAll<HTMLInputElement>("[data-look] input")];

  it("is one of six, Standard out of the box, as radio choices and not ticks", async () => {
    mounted();
    await openBox();
    expect([...place.querySelectorAll("[data-look] .layers-name")].map((n) => n.textContent)).toEqual([
      "Standard",
      "Quiet",
      "Grey",
      "Contrast",
      "Street",
      "Aerial",
    ]);
    expect(looks().every((input) => input.type === "radio")).toBe(true);
    expect(looks().map((input) => input.checked)).toEqual([true, false, false, false, false, false]);
  });

  it("keeps a look stored by 0.43.0, and an unknown one is Standard", async () => {
    localStorage.setItem("NeoAPRS.map.look", "contrast");
    mounted();
    await openBox();
    expect(looks().map((input) => input.checked)).toEqual([false, false, false, true, false, false]);
    wrapper?.unmount();
    forgetMapLook();
    localStorage.setItem("NeoAPRS.map.look", "terrain");
    mounted();
    await openBox();
    expect(looks().map((input) => input.checked)).toEqual([true, false, false, false, false, false]);
  });

  it("is this browser's: a choice is kept and read again", async () => {
    mounted();
    await openBox();
    looks()[2]?.click();
    await nextTick();
    expect(localStorage.getItem("NeoAPRS.map.look")).toBe("grey");
    expect(looks().map((input) => input.checked)).toEqual([false, false, true, false, false, false]);
    wrapper?.unmount();
    forgetMapLook();
    mounted();
    await openBox();
    expect(looks().map((input) => input.checked)).toEqual([false, false, true, false, false, false]);
  });

  it("does not put a mark on the Layers button", async () => {
    mounted();
    await openBox();
    looks()[1]?.click();
    await nextTick();
    expect(button()?.dataset["filtered"]).toBe("false");
  });
});

describe("the box on a phone", () => {
  /** A box `high` px high whose rows stand 30 px apart, the Map choice's below 300 px. */
  function laidOut(high: number): () => void {
    const proto = HTMLElement.prototype;
    const was = ["clientHeight", "offsetTop", "offsetHeight"].map(
      (name) => [name, Object.getOwnPropertyDescriptor(proto, name)] as const,
    );
    const rows = () => [...place.querySelectorAll<HTMLElement>(".layers-box > *")];
    Object.defineProperty(proto, "clientHeight", {
      configurable: true,
      get(this: HTMLElement) {
        return this.classList.contains("layers-box") ? high : 0;
      },
    });
    Object.defineProperty(proto, "offsetTop", {
      configurable: true,
      get(this: HTMLElement) {
        return rows().indexOf(this) * 30;
      },
    });
    Object.defineProperty(proto, "offsetHeight", { configurable: true, get: () => 28 });
    return () => {
      for (const [name, descriptor] of was)
        if (descriptor) Object.defineProperty(proto, name, descriptor);
        else Reflect.deleteProperty(proto, name);
    };
  }

  it("opens with the chosen look in sight, scrolled no further than that", async () => {
    const restore = laidOut(300);
    try {
      localStorage.setItem("NeoAPRS.map.look", "satellite");
      mounted();
      await openBox();
      const chosen = place.querySelector<HTMLElement>('[data-look="satellite"]') as HTMLElement;
      expect(chosen.offsetTop).toBeGreaterThan(300);
      expect((box() as HTMLElement).scrollTop).toBe(chosen.offsetTop + 28 - 300);
    } finally {
      restore();
    }
  });

  it("scrolls nothing where the box shows every row", async () => {
    const restore = laidOut(2000);
    try {
      localStorage.setItem("NeoAPRS.map.look", "satellite");
      mounted();
      await openBox();
      expect((box() as HTMLElement).scrollTop).toBe(0);
    } finally {
      restore();
    }
  });

  it("ends above the screen's foot: the phone's row of tabs puts it 45 px lower than on a desktop", () => {
    // On a phone of 740 px the box starts at 190 px (top bar, row of tabs, zoom buttons): at most
    // 100vh - 200px tall, its foot is at 730 px, and its last row can be scrolled to.
    expect(cssRule(".size-phone .layers-box")).toMatch(/max-height:\s*calc\(100vh - 200px\)/);
  });
});
