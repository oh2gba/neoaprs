import type { LayerSpecification, StyleSpecification } from "maplibre-gl";
import { setLocale } from "@/i18n";
import { describe, expect, it } from "vitest";
import {
  ATTRIBUTION,
  DARK,
  FONT_MEDIUM,
  FONT_REGULAR,
  IMAGERY_ATTRIBUTION,
  LIGHT,
  basemapStyle,
  creditsOf,
  firstTopName,
} from "@/lib/basemapstyle";
import { LOOKS, schemeOf, type LookName } from "@/lib/maplooks";

const GLYPHS = "http://host/fonts/{fontstack}/{range}.pbf";
const ARCHIVE = "http://host/basemap.pmtiles";
const WORLD = "http://host/basemap-world.pmtiles";
const DETAIL_ONLY = { detail: ARCHIVE, world: null };
const NONE = { detail: null, world: null };

function layers(style: StyleSpecification): LayerSpecification[] {
  return style.layers;
}

describe("the names on the map", () => {
  const field = (): unknown =>
    layers(basemapStyle(DETAIL_ONLY, false, GLYPHS)).find((l) => l.id === "place-city")?.layout?.[
      "text-field" as never
    ];
  it("are in the language of the page first, then the local name", () => {
    setLocale("nl");
    expect(field()).toEqual(["coalesce", ["get", "name:nl"], ["get", "name"]]);
    setLocale("pt-BR");
    expect(field()).toEqual(["coalesce", ["get", "name:pt"], ["get", "name"]]);
    setLocale("en");
  });
});

describe("basemapStyle", () => {
  it("is a blank background without the archive, and has no source", () => {
    const style = basemapStyle(NONE, false, GLYPHS);
    expect(layers(style).map((l) => l.id)).toEqual(["background"]);
    expect(Object.keys(style.sources)).toEqual([]);
  });

  it("reads the archive through the pmtiles protocol, the zooms being those of its header, and credits OpenStreetMap", () => {
    const style = basemapStyle(DETAIL_ONLY, false, GLYPHS);
    expect(style.sources.base).toMatchObject({ type: "vector", url: `pmtiles://${ARCHIVE}`, attribution: ATTRIBUTION });
    expect(style.sources.base).not.toHaveProperty("maxzoom");
    expect(ATTRIBUTION).toContain("OpenStreetMap");
    expect(style.glyphs).toBe(GLYPHS);
  });

  it("has the layers the map is to draw", () => {
    const ids = layers(basemapStyle(DETAIL_ONLY, false, GLYPHS)).map((l) => l.id);
    for (const wanted of [
      "earth",
      "landuse-forest",
      "landuse-residential",
      "landuse-industrial",
      "landuse-park",
      "water",
      "road-highway",
      "road-major",
      "road-minor",
      "road-path",
      "buildings",
      "boundary-country",
      "road-names",
      "place-city",
      "place-town",
      "place-village",
    ]) {
      expect(ids).toContain(wanted);
    }
  });

  it("has unique layer ids, every one on a source the style has", () => {
    for (const dark of [false, true]) {
      const style = basemapStyle(DETAIL_ONLY, dark, GLYPHS);
      const ids = layers(style).map((l) => l.id);
      expect(new Set(ids).size).toBe(ids.length);
      for (const layer of layers(style))
        if ("source" in layer) expect(Object.keys(style.sources)).toContain(layer.source);
    }
  });

  it("draws the buildings at zoom 14 and not before", () => {
    const buildings = layers(basemapStyle(DETAIL_ONLY, false, GLYPHS)).find((l) => l.id === "buildings");
    expect(buildings?.minzoom).toBe(14);
  });

  it("draws the roads wider with their class: highway over major over minor over path", () => {
    const style = basemapStyle(DETAIL_ONLY, false, GLYPHS);
    const width = (id: string): number => {
      const paint = layers(style).find((l) => l.id === id)?.paint as { "line-width": unknown[] } | undefined;
      const expression = paint?.["line-width"] ?? [];
      return Number(expression[expression.indexOf(14) + 1]); // The width at zoom 14
    };
    expect(width("road-highway")).toBeGreaterThan(width("road-major"));
    expect(width("road-major")).toBeGreaterThan(width("road-minor"));
    expect(width("road-minor")).toBeGreaterThan(width("road-path"));
  });

  it("writes the labels in the two fonts the page ships, with the page's language name first", () => {
    const style = basemapStyle(DETAIL_ONLY, false, GLYPHS);
    const fonts = new Set(layers(style).flatMap((l) => (l.type === "symbol" ? (l.layout?.["text-font"] ?? []) : [])));
    expect([...fonts].sort()).toEqual([FONT_MEDIUM, FONT_REGULAR].sort());
    const city = layers(style).find((l) => l.id === "place-city");
    expect(JSON.stringify(city?.type === "symbol" ? city.layout?.["text-field"] : null)).toContain("name:en");
  });

  it("is drawn from the world map alone with its borders, coastlines (water) and the names of countries from zoom 1 and of big cities from zoom 3", () => {
    const style = basemapStyle({ detail: null, world: WORLD }, false, GLYPHS);
    const world = layers(style);
    const by = (id: string) => world.find((l) => l.id === `world-${id}`);
    expect(by("water")).toBeDefined();
    expect(by("boundary-country")).toBeDefined();
    expect(by("place-country")).toMatchObject({ minzoom: 1, filter: ["==", ["get", "kind"], "country"] });
    expect(by("place-city")).toMatchObject({ minzoom: 3 });
    expect(Object.keys(style.sources)).toEqual(["world"]);
  });

  it("is dark in the dark scheme: a darker sea, land and text of another colour", () => {
    const light = basemapStyle(DETAIL_ONLY, false, GLYPHS);
    const dark = basemapStyle(DETAIL_ONLY, true, GLYPHS);
    const sea = (s: StyleSpecification): unknown =>
      (layers(s)[0] as { paint: Record<string, unknown> }).paint["background-color"];
    expect(sea(light)).toBe(LIGHT.sea);
    expect(sea(dark)).toBe(DARK.sea);
    expect(LIGHT.text).not.toBe(DARK.text);
    expect(JSON.stringify(dark)).not.toContain(LIGHT.land);
  });

  describe("with the world map under the detailed one", () => {
    const both = { detail: ARCHIVE, world: WORLD };
    const ids = (style: StyleSpecification): string[] => layers(style).map((l) => l.id);

    it("has a source for each file, the layers of each on its own source", () => {
      const style = basemapStyle(both, false, GLYPHS);
      expect(style.sources.base).toMatchObject({ url: `pmtiles://${ARCHIVE}` });
      expect(style.sources.world).toMatchObject({ type: "vector", url: `pmtiles://${WORLD}` });
      for (const layer of layers(style))
        if ("source" in layer) expect(layer.source).toBe(layer.id.startsWith("world-") ? "world" : "base");
    });

    it("draws the world's layers first and the detailed map's on top of them, the same layers in the same order", () => {
      const all = ids(basemapStyle(both, false, GLYPHS));
      const detail = ids(basemapStyle(DETAIL_ONLY, false, GLYPHS));
      const world = detail.filter((id) => id !== "background").map((id) => `world-${id}`);
      expect(all).toEqual(["background", ...world, ...detail.filter((id) => id !== "background")]);
      expect(new Set(all).size).toBe(all.length);
    });

    it("is the world alone while the detailed map is not there, and a blank background with neither", () => {
      const world = basemapStyle({ detail: null, world: WORLD }, false, GLYPHS);
      expect(Object.keys(world.sources)).toEqual(["world"]);
      expect(ids(world).every((id) => id === "background" || id.startsWith("world-"))).toBe(true);
      expect(layers(world)[0]).toMatchObject({ paint: { "background-color": LIGHT.sea } });
      expect(ids(basemapStyle(NONE, false, GLYPHS))).toEqual(["background"]);
    });

    it("keeps the paint of a layer when it is drawn from the world's file", () => {
      const style = basemapStyle(both, true, GLYPHS);
      const byId = new Map(layers(style).map((l) => [l.id, l] as const));
      expect(byId.get("world-water")).toMatchObject({ "source-layer": "water", paint: byId.get("water")?.paint });
    });
  });
});

describe("the looks of the map", () => {
  const WITH_FILES = { detail: ARCHIVE, world: WORLD };
  const style = (look: LookName, dark: boolean) => basemapStyle(WITH_FILES, dark, GLYPHS, look);
  const ids = (look: LookName, dark: boolean) => layers(style(look, dark)).map((l) => l.id);
  const sea = (look: LookName, dark: boolean) =>
    layers(style(look, dark)).find((l) => l.id === "water")?.paint?.["fill-color" as never];
  const widthOf = (look: LookName, id: string): unknown =>
    layers(style(look, false)).find((l) => l.id === id)?.paint?.["line-width" as never];

  it("are six, each with a light and a dark form, every one a whole style on the map's files", () => {
    expect(LOOKS).toEqual(["standard", "quiet", "grey", "contrast", "street", "satellite"]);
    for (const look of LOOKS)
      for (const dark of [false, true]) {
        const made = style(look, dark);
        const all = layers(made).map((l) => l.id);
        expect(new Set(all).size).toBe(all.length);
        for (const layer of layers(made))
          if ("source" in layer) expect(Object.keys(made.sources)).toContain(layer.source);
        expect(JSON.stringify(made)).toContain(ATTRIBUTION);
      }
  });

  it("have the credit line on every look, even with no map file", () => {
    for (const look of LOOKS)
      expect(JSON.stringify(basemapStyle(DETAIL_ONLY, false, GLYPHS, look))).toContain(ATTRIBUTION);
  });

  it("make Standard the map as it was", () => {
    expect(JSON.stringify(style("standard", false))).toBe(JSON.stringify(basemapStyle(WITH_FILES, false, GLYPHS)));
    expect(sea("standard", false)).toBe(LIGHT.sea);
    expect(sea("standard", true)).toBe(DARK.sea);
  });

  it("take the colours of the Protomaps flavors: Quiet its white and black, Grey its grayscale and dark", () => {
    expect(sea("quiet", false)).toBe("#dcdcdc");
    expect(sea("quiet", true)).toBe("#333333");
    expect(sea("grey", false)).toBe("#a3a3a3");
    expect(sea("grey", true)).toBe("#373737");
    expect(schemeOf("quiet", false).land).toBe("#ffffff");
    expect(schemeOf("quiet", true).land).toBe("#141414");
    expect(schemeOf("grey", false).land).toBe("#cccccc");
  });

  it("draw Grey in greys only", () => {
    const grey = /^#([0-9a-f]{2})\1\1$/;
    for (const dark of [false, true]) {
      const { roadScale, textScale, fewNames, ...colours } = schemeOf("grey", dark);
      expect([roadScale, textScale, fewNames]).toEqual([1, 1, false]);
      for (const [name, colour] of Object.entries(colours)) expect(colour, name).toMatch(grey);
    }
  });

  it("name fewer places in Quiet and draw the roads and names larger in Contrast", () => {
    expect(ids("quiet", false)).not.toContain("place-hamlet");
    expect(ids("quiet", false)).not.toContain("place-village");
    expect(ids("quiet", false)).not.toContain("road-names");
    expect(ids("quiet", false)).toContain("place-city");
    expect(ids("standard", false)).toContain("road-names");
    const sizes = (look: LookName) =>
      JSON.stringify(layers(style(look, false)).find((l) => l.id === "place-city")?.layout?.["text-size" as never]);
    expect(sizes("contrast")).not.toBe(sizes("standard"));
    expect(widthOf("contrast", "road-major")).not.toEqual(widthOf("standard", "road-major"));
    expect(schemeOf("contrast", false).roadScale).toBeGreaterThan(1);
    expect(schemeOf("contrast", false).textScale).toBeGreaterThan(1);
  });

  it("differ between the light and the dark form of each look", () => {
    for (const look of LOOKS) expect(sea(look, false)).not.toBe(sea(look, true));
  });
});

describe("the Street look", () => {
  const BOTH = { detail: ARCHIVE, world: WORLD };
  const byId = (look: LookName, dark = false) =>
    new Map(layers(basemapStyle(BOTH, dark, GLYPHS, look)).map((l) => [l.id, l] as const));

  it("draws what the file holds and the other looks leave out: points of interest, house numbers, runways, ferries", () => {
    const street = byId("street");
    const filterOf = (id: string) => JSON.stringify((street.get(id) as { filter?: unknown } | undefined)?.filter);
    for (const id of [
      "landuse-apron",
      "landuse-runway",
      "street-runway",
      "street-taxiway",
      "street-ferry",
      "street-poi-dot",
      "street-poi",
      "street-housenumber",
    ]) {
      expect(street.has(id), id).toBe(true);
      expect(street.has(`world-${id}`), id).toBe(true);
      for (const other of LOOKS.filter((look) => look !== "street")) expect(byId(other).has(id), other).toBe(false);
    }
    expect(street.get("street-poi")).toMatchObject({ "source-layer": "pois" });
    expect(filterOf("street-poi")).toContain("min_zoom");
    expect(street.get("street-housenumber")).toMatchObject({
      "source-layer": "buildings",
      filter: ["has", "addr_housenumber"],
      layout: { "text-field": ["get", "addr_housenumber"] },
    });
    expect(filterOf("street-ferry")).toContain("ferry");
    expect(filterOf("street-runway")).toContain("runway");
  });

  it("has OpenStreetMap's own colours in the light, and other ones in the dark", () => {
    expect(schemeOf("street", false)).toMatchObject({ sea: "#aad3df", land: "#f2efe9", highway: "#e892a2" });
    expect(schemeOf("street", true).sea).not.toBe("#aad3df");
    expect(schemeOf("street", false).street).toBeDefined();
  });
});

describe("the Satellite look", () => {
  const IMAGERY = {
    tiles: "http://host/imagery/{z}/{x}/{y}.jpg",
    bounds: [22, 59, 26, 61] as [number, number, number, number],
  };
  const style = (dark = false) =>
    basemapStyle({ detail: ARCHIVE, world: WORLD, imagery: IMAGERY }, dark, GLYPHS, "satellite");
  const ids = (made: StyleSpecification) => layers(made).map((l) => l.id);

  it("lays the daemon's pictures to zoom 13, only for the map's box, with EOX's credit", () => {
    expect(style().sources["imagery"]).toEqual({
      type: "raster",
      tiles: [IMAGERY.tiles],
      tileSize: 256,
      maxzoom: 13,
      bounds: IMAGERY.bounds,
      attribution: IMAGERY_ATTRIBUTION,
    });
    expect(IMAGERY_ATTRIBUTION).toBe(
      "EOxCloudless https://cloudless.eox.at by EOX IT Services GmbH (Contains modified Copernicus Sentinel data 2016 & 2017)",
    );
  });

  it("puts the pictures over every fill and line of the map and under its names, in light and dark", () => {
    for (const dark of [false, true]) {
      const made = style(dark);
      const all = ids(made);
      const at = all.indexOf("imagery");
      expect(all[at + 1]).toBe(firstTopName(made.layers));
      expect(
        layers(made)
          .slice(at + 1)
          .every((l) => l.type === "symbol"),
      ).toBe(true);
      expect(all.slice(0, at)).toContain("buildings");
    }
  });

  it("puts the world map's names over the pictures too, where they reach past the detailed map", () => {
    const all = ids(style());
    const at = all.indexOf("imagery");
    expect(all.indexOf("world-place-city")).toBeGreaterThan(at);
    expect(all.indexOf("world-earth")).toBeLessThan(at);
    expect(all.indexOf("world-place-city")).toBeLessThan(all.indexOf("place-city"));
  });

  it("draws the names light on a dark halo", () => {
    const city = layers(style()).find((l) => l.id === "place-city");
    expect(city?.paint).toMatchObject({ "text-color": "#ffffff", "text-halo-color": "#000000" });
  });

  it("is drawn as Standard while there are no pictures (no position), and no other look has them", () => {
    const without = basemapStyle({ detail: ARCHIVE, world: WORLD }, false, GLYPHS, "satellite");
    expect(JSON.stringify(without)).toBe(
      JSON.stringify(basemapStyle({ detail: ARCHIVE, world: WORLD }, false, GLYPHS)),
    );
    for (const look of LOOKS.filter((one) => one !== "satellite"))
      expect(
        basemapStyle({ detail: ARCHIVE, world: WORLD, imagery: IMAGERY }, false, GLYPHS, look).sources,
      ).not.toHaveProperty("imagery");
  });
});

describe("every look under the page's layers", () => {
  const IMAGERY = {
    tiles: "http://host/imagery/{z}/{x}/{y}.jpg",
    bounds: [22, 59, 26, 61] as [number, number, number, number],
  };

  it("has its names last: the layers put before the first name (traffic, day and night) lie over all the rest", () => {
    for (const look of LOOKS)
      for (const files of [
        { detail: ARCHIVE, world: WORLD, imagery: IMAGERY },
        { detail: null, world: WORLD, imagery: IMAGERY },
      ]) {
        const made = basemapStyle(files, false, GLYPHS, look);
        const names = firstTopName(made.layers);
        const at = made.layers.findIndex((l) => l.id === names);
        expect(made.layers[at]?.type, look).toBe("symbol");
        expect(
          made.layers.slice(at).every((l) => l.type === "symbol"),
          look,
        ).toBe(true);
      }
  });
});

describe("the credits of a style", () => {
  const IMAGERY = {
    tiles: "http://host/imagery/{z}/{x}/{y}.jpg",
    bounds: [22, 59, 26, 61] as [number, number, number, number],
  };

  it("are OpenStreetMap's once for every look, EOX's first for Satellite with its pictures", () => {
    for (const look of LOOKS.filter((one) => one !== "satellite"))
      expect(creditsOf(basemapStyle({ detail: ARCHIVE, world: WORLD, imagery: IMAGERY }, false, GLYPHS, look))).toEqual(
        [ATTRIBUTION],
      );
    expect(
      creditsOf(basemapStyle({ detail: ARCHIVE, world: WORLD, imagery: IMAGERY }, false, GLYPHS, "satellite")),
    ).toEqual([IMAGERY_ATTRIBUTION, ATTRIBUTION]);
  });

  it("have no EOX in the Satellite look while no pictures are drawn, and none without a map", () => {
    expect(creditsOf(basemapStyle({ detail: ARCHIVE, world: WORLD }, false, GLYPHS, "satellite"))).toEqual([
      ATTRIBUTION,
    ]);
    expect(
      creditsOf(basemapStyle({ detail: null, world: null, imagery: IMAGERY }, false, GLYPHS, "satellite")),
    ).toEqual([]);
  });
});
