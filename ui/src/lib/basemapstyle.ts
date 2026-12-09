// The base map: the two files the daemon serves (the world map to zoom 4 or 5, and
// data/basemap.pmtiles, the detailed OpenStreetMap extract round the station) and the MapLibre
// style that draws them in a light and a dark scheme. Layer names and kinds are those of the
// Protomaps basemap tiles (docs.protomaps.com/basemaps/layers); a layer a tile lacks draws nothing.
// The world layers are drawn first and the detailed map on top, so the world shows where the
// detailed map has no tile. With no file at all the style is a blank background. The Street look adds what
// the file has that the others leave out (schema 4 of the Protomaps basemap): points of interest, house
// numbers, runways and taxiways, aprons and ferries. The Satellite look lays the daemon's satellite
// pictures (`imagery`, a raster source the daemon fills from EOX, to zoom 13 and only within the map's box)
// over the map's fills and under its names; without them it is drawn as Standard. The credits shown are read
// from the style's own sources (creditsOf), so they are always those of what is drawn.
import { locale } from "@/i18n";
import { EOX_CLOUDLESS_URL } from "@/lib/links";
import {
  DARK,
  LIGHT,
  SATELLITE,
  schemeOf,
  type LookName,
  type Palette,
  type Scheme,
  type StreetInk,
} from "@/lib/maplooks";

export { DARK, LIGHT };
import type {
  ExpressionSpecification,
  LayerSpecification,
  RasterSourceSpecification,
  SourceSpecification,
  StyleSpecification,
  VectorSourceSpecification,
} from "maplibre-gl";

/** The files the daemon serves, relative to the page. */
export const BASEMAP_FILE = "basemap.pmtiles";
export const WORLD_FILE = "basemap-world.pmtiles";
export const MAX_ZOOM = 18;
/** The map opens at this zoom, centred on our own station. */
export const OPEN_ZOOM = 9;
/**
 * The ODbL requires this credit on every map made from OpenStreetMap data; the wording is the same
 * in every language.
 */
export const ATTRIBUTION = "© OpenStreetMap contributors, Protomaps";
/** The credit EOX asks for the 2016 edition of its satellite pictures (CC BY 4.0). */
export const IMAGERY_ATTRIBUTION = `EOxCloudless ${EOX_CLOUDLESS_URL} by EOX IT Services GmbH (Contains modified Copernicus Sentinel data 2016 & 2017)`;
/** Sentinel-2 has 10 m to the pixel: zoom 13. The engine draws a deeper zoom from these. */
export const IMAGERY_MAX_ZOOM = 13;

/** The credits of what a style draws: its sources' own, the pictures' first, each once. */
export function creditsOf(style: StyleSpecification): string[] {
  const sources = Object.entries(style.sources).sort(
    ([a], [b]) => Number(b === IMAGERY_SOURCE) - Number(a === IMAGERY_SOURCE),
  );
  const credits = sources.map(([, source]) => ("attribution" in source ? source.attribution : undefined));
  return [...new Set(credits.filter((credit): credit is string => typeof credit === "string"))];
}

export const FONT_REGULAR = "NotoSans-Regular";
export const FONT_MEDIUM = "NotoSans-Medium";

/** The ids of the two sources of the style (the engine names them in its events). */
export const BASE_SOURCE = "base";
export const WORLD_SOURCE = "world";
export const IMAGERY_SOURCE = "imagery";
const SOURCE = BASE_SOURCE;
const WORLD_PREFIX = "world-";

function kindIn(kinds: string[]): ExpressionSpecification {
  return ["in", ["get", "kind"], ["literal", kinds]];
}

/** A number that grows exponentially with the zoom: `[zoom, value, zoom, value, ...]`. */
function byZoom(stops: number[], base = 1.5): ExpressionSpecification {
  return ["interpolate", ["exponential", base], ["zoom"], ...stops];
}

/** `stops` with each value (every second number) times `by`. */
function scaled(stops: number[], by: number): number[] {
  return stops.map((n, i) => (i % 2 === 1 ? Math.round(n * by * 100) / 100 : n));
}

/** The name of a place in the page language if the tiles carry one, else the local name. */
function names(): ExpressionSpecification {
  const language = locale.value.split("-")[0] ?? "en";
  return ["coalesce", ["get", `name:${language}`], ["get", "name"]];
}

function fill(
  id: string,
  layer: string,
  filter: ExpressionSpecification | null,
  color: string,
  extra: Partial<LayerSpecification> = {},
): LayerSpecification {
  return {
    id,
    type: "fill",
    source: SOURCE,
    "source-layer": layer,
    ...(filter ? { filter } : {}),
    paint: { "fill-color": color },
    ...extra,
  } as LayerSpecification;
}

function landLayers(p: Palette): LayerSpecification[] {
  return [
    fill("earth", "earth", null, p.land),
    fill("landcover-forest", "landcover", ["==", ["get", "kind"], "forest"], p.forest, { maxzoom: 8 }),
    fill(
      "landuse-grass",
      "landuse",
      kindIn([
        "grassland",
        "meadow",
        "grass",
        "farmland",
        "allotments",
        "recreation_ground",
        "golf_course",
        "garden",
        "scrub",
      ]),
      p.grass,
    ),
    fill("landuse-wetland", "landuse", kindIn(["wetland"]), p.wetland),
    fill("landuse-sand", "landuse", kindIn(["sand", "beach", "bare_rock"]), p.sand),
    fill(
      "landuse-residential",
      "landuse",
      kindIn(["residential", "commercial", "retail", "hospital", "school", "university", "college", "kindergarten"]),
      p.residential,
    ),
    fill(
      "landuse-industrial",
      "landuse",
      kindIn(["industrial", "railway", "military", "quarry", "aerodrome", "airfield"]),
      p.industrial,
    ),
    fill("landuse-forest", "landuse", kindIn(["forest", "wood"]), p.forest),
    fill(
      "landuse-park",
      "landuse",
      kindIn(["park", "nature_reserve", "dog_park", "playground", "pitch", "zoo", "cemetery"]),
      p.park,
    ),
  ];
}

function waterLayers(p: Scheme): LayerSpecification[] {
  return [
    fill("water", "water", ["==", ["geometry-type"], "Polygon"], p.sea),
    {
      id: "waterway",
      type: "line",
      source: SOURCE,
      "source-layer": "water",
      filter: ["==", ["geometry-type"], "LineString"],
      paint: { "line-color": p.sea, "line-width": byZoom(scaled([6, 0.4, 14, 3, 18, 12], p.roadScale)) },
    },
  ];
}

interface RoadClass {
  id: string;
  kinds: string[];
  minzoom: number;
  /** the width of the road at zoom 8, 14 and 18 */
  widths: [number, number, number];
  color: (p: Palette) => string;
  casing: (p: Palette) => string;
}

// Bottom to top: a path under a minor road under a major road under a highway.
const ROAD_CLASSES: RoadClass[] = [
  {
    id: "minor",
    kinds: ["minor_road", "medium_road", "other"],
    minzoom: 12,
    widths: [0.3, 3, 12],
    color: (p) => p.minor,
    casing: (p) => p.minorCasing,
  },
  {
    id: "major",
    kinds: ["major_road"],
    minzoom: 7,
    widths: [0.7, 5, 18],
    color: (p) => p.major,
    casing: (p) => p.majorCasing,
  },
  {
    id: "highway",
    kinds: ["highway"],
    minzoom: 4,
    widths: [1.3, 7, 22],
    color: (p) => p.highway,
    casing: (p) => p.highwayCasing,
  },
];

function roadLine(
  id: string,
  kinds: string[],
  minzoom: number,
  color: string,
  widths: [number, number, number],
  scale: number,
  extra: object = {},
): LayerSpecification {
  return {
    id,
    type: "line",
    source: SOURCE,
    "source-layer": "roads",
    minzoom,
    filter: kindIn(kinds),
    layout: { "line-cap": "round", "line-join": "round" },
    paint: {
      "line-color": color,
      "line-width": byZoom(scaled([8, widths[0], 14, widths[1], 18, widths[2]], scale)),
      ...extra,
    },
  };
}

function roadLayers(p: Scheme): LayerSpecification[] {
  const path = roadLine("road-path", ["path"], 13, p.path, [0.2, 1, 3], p.roadScale, { "line-dasharray": [2, 1.5] });
  const casings = ROAD_CLASSES.map((c) =>
    roadLine(
      `road-${c.id}-casing`,
      c.kinds,
      c.minzoom,
      c.casing(p),
      [c.widths[0] + 0.6, c.widths[1] + 1.6, c.widths[2] + 3],
      p.roadScale,
    ),
  );
  const fills = ROAD_CLASSES.map((c) =>
    roadLine(`road-${c.id}`, c.kinds, c.minzoom, c.color(p), c.widths, p.roadScale),
  );
  const rail = roadLine("road-rail", ["rail"], 10, p.rail, [0.3, 1, 2], p.roadScale, { "line-dasharray": [4, 2] });
  return [rail, path, ...casings, ...fills];
}

function buildingLayer(p: Palette): LayerSpecification {
  return {
    id: "buildings",
    type: "fill",
    source: SOURCE,
    "source-layer": "buildings",
    minzoom: 14,
    filter: ["==", ["get", "kind"], "building"],
    paint: { "fill-color": p.building, "fill-outline-color": p.buildingLine },
  };
}

function boundaryLayers(p: Palette): LayerSpecification[] {
  const line = (id: string, kind: string, color: string, width: number, opacity: number): LayerSpecification => ({
    id,
    type: "line",
    source: SOURCE,
    "source-layer": "boundaries",
    filter: ["==", ["get", "kind"], kind],
    paint: { "line-color": color, "line-width": width, "line-opacity": opacity, "line-dasharray": [3, 2] },
  });
  return [line("boundary-region", "region", p.region, 0.6, 0.7), line("boundary-country", "country", p.border, 1, 0.8)];
}

function placeLabel(
  id: string,
  details: string[],
  p: Scheme,
  minzoom: number,
  maxzoom: number,
  sizes: number[],
  font: string,
): LayerSpecification {
  return {
    id,
    type: "symbol",
    source: SOURCE,
    "source-layer": "places",
    minzoom,
    maxzoom,
    filter: ["in", ["get", "kind_detail"], ["literal", details]],
    layout: {
      "text-field": names(),
      "text-font": [font],
      "text-size": byZoom(scaled(sizes, p.textScale), 1.2),
      "text-max-width": 8,
      "text-padding": 4,
    },
    paint: { "text-color": p.text, "text-halo-color": p.halo, "text-halo-width": 1.4 },
  };
}

/** Country names from zoom 1: small capitals that give way to town names as the map zooms in. */
function countryLabel(p: Scheme): LayerSpecification {
  return {
    id: "place-country",
    type: "symbol",
    source: SOURCE,
    "source-layer": "places",
    minzoom: 1,
    maxzoom: 7,
    filter: ["==", ["get", "kind"], "country"],
    layout: {
      "text-field": names(),
      "text-font": [FONT_MEDIUM],
      "text-size": byZoom(scaled([1, 9, 4, 12, 6, 15], p.textScale), 1.2),
      "text-max-width": 7,
      "text-transform": "uppercase",
      "text-letter-spacing": 0.08,
      "text-padding": 8,
    },
    paint: { "text-color": p.border, "text-halo-color": p.halo, "text-halo-width": 1.4 },
  };
}

function roadName(p: Scheme): LayerSpecification {
  return {
    id: "road-names",
    type: "symbol",
    source: SOURCE,
    "source-layer": "roads",
    minzoom: 13,
    filter: ["all", kindIn(["highway", "major_road", "medium_road", "minor_road"]), ["has", "name"]],
    layout: {
      "symbol-placement": "line",
      "text-field": names(),
      "text-font": [FONT_REGULAR],
      "text-size": byZoom(scaled([13, 10, 18, 14], p.textScale), 1.2),
      "symbol-spacing": 280,
      "text-padding": 4,
    },
    paint: { "text-color": p.text, "text-halo-color": p.halo, "text-halo-width": 1.3 },
  };
}

/** The Street look's areas: runways, taxiways and aprons, over the land and under the water. */
function aeroAreas(ink: StreetInk): LayerSpecification[] {
  return [
    fill("landuse-apron", "landuse", kindIn(["apron"]), ink.apron),
    fill("landuse-runway", "landuse", kindIn(["runway", "taxiway"]), ink.runway),
  ];
}

/** The Street look's lines over the roads: taxiways, runways and ferries. */
function streetLines(ink: StreetInk, scale: number): LayerSpecification[] {
  const line = (
    id: string,
    filter: ExpressionSpecification,
    minzoom: number,
    color: string,
    widths: number[],
    extra: object = {},
  ): LayerSpecification => ({
    id,
    type: "line",
    source: SOURCE,
    "source-layer": "roads",
    minzoom,
    filter,
    paint: { "line-color": color, "line-width": byZoom(scaled(widths, scale)), ...extra },
  });
  const detail = (kind: string): ExpressionSpecification => ["==", ["get", "kind_detail"], kind];
  return [
    line("street-taxiway", detail("taxiway"), 13, ink.runway, [13, 1, 18, 12]),
    line("street-runway", detail("runway"), 10, ink.runway, [10, 1, 14, 12, 18, 60]),
    line("street-ferry", ["any", kindIn(["ferry"]), detail("ferry")], 8, ink.ferry, [8, 0.6, 14, 1.5, 18, 3], {
      "line-dasharray": [4, 3],
    }),
  ];
}

/** Points of interest that the tiles carry for this zoom (their `min_zoom`), with a name. */
const POI_FILTER: ExpressionSpecification = ["all", ["has", "name"], [">=", ["zoom"], ["get", "min_zoom"]]];
const POI_FROM_ZOOM = 12;

/** The Street look's dot of a point of interest: the last of the fills, under every name. */
function poiDots(ink: StreetInk): LayerSpecification {
  return {
    id: "street-poi-dot",
    type: "circle",
    source: SOURCE,
    "source-layer": "pois",
    minzoom: POI_FROM_ZOOM,
    filter: POI_FILTER,
    paint: { "circle-color": ink.poi, "circle-radius": byZoom([12, 1.5, 18, 4], 1.2), "circle-opacity": 0.8 },
  };
}

/** The Street look's names of points of interest and house numbers, under the other names. */
function streetNames(p: Scheme, ink: StreetInk): LayerSpecification[] {
  return [
    {
      id: "street-housenumber",
      type: "symbol",
      source: SOURCE,
      "source-layer": "buildings",
      minzoom: 15,
      filter: ["has", "addr_housenumber"],
      layout: {
        "text-field": ["get", "addr_housenumber"],
        "text-font": [FONT_REGULAR],
        "text-size": 10 * p.textScale,
        "text-padding": 2,
      },
      paint: { "text-color": ink.housenumber, "text-halo-color": p.halo, "text-halo-width": 1 },
    },
    {
      id: "street-poi",
      type: "symbol",
      source: SOURCE,
      "source-layer": "pois",
      minzoom: POI_FROM_ZOOM,
      filter: POI_FILTER,
      layout: {
        "text-field": names(),
        "text-font": [FONT_REGULAR],
        "text-size": byZoom(scaled([12, 10, 18, 13], p.textScale), 1.2),
        "text-anchor": "top",
        "text-offset": [0, 0.5],
        "text-max-width": 8,
        "text-padding": 4,
        "text-optional": true,
      },
      paint: { "text-color": ink.poiText, "text-halo-color": p.halo, "text-halo-width": 1.2 },
    },
  ];
}

function labelLayers(p: Scheme): LayerSpecification[] {
  const places = [
    placeLabel("place-hamlet", ["hamlet", "suburb", "neighbourhood"], p, 11, 24, [11, 10, 16, 13], FONT_REGULAR),
    placeLabel("place-village", ["village"], p, 8, 24, [8, 10, 14, 14], FONT_REGULAR),
    placeLabel("place-town", ["town"], p, 6, 24, [6, 11, 12, 16], FONT_MEDIUM),
    placeLabel("place-city", ["city"], p, 3, 24, [3, 12, 10, 20], FONT_MEDIUM),
  ];
  return p.fewNames ? [countryLabel(p), ...places.slice(2)] : [roadName(p), countryLabel(p), ...places];
}

/** The daemon's satellite pictures: the tile address with {z}, {x} and {y}, and the box it fetches them for. */
export interface Imagery {
  tiles: string;
  bounds: [number, number, number, number];
}

/** The absolute addresses of the two archives (named after `pmtiles://`); null if absent. */
export interface Archives {
  detail: string | null;
  world: string | null;
  /** the satellite pictures, drawn only by the Satellite look; absent or null without them */
  imagery?: Imagery | null;
}

/** The detailed map's layers drawn from the world file instead, with their own ids. */
function fromWorld(layers: LayerSpecification[]): LayerSpecification[] {
  return layers.map((layer) => ({ ...layer, id: WORLD_PREFIX + layer.id, source: WORLD_SOURCE }) as LayerSpecification);
}

function vectorSource(archive: string): VectorSourceSpecification {
  // Zooms and bounds come from the file's header.
  return { type: "vector", url: `pmtiles://${archive}`, attribution: ATTRIBUTION };
}

/**
 * The first name layer of the base map's top block (the detailed map's when there is one, else the
 * world map's), before which the page's layers that go under the base map's names are put. Only the
 * base map's own layers count; none on a map without names.
 */
export function firstTopName(layers: readonly LayerSpecification[]): string | undefined {
  const base = layers.filter(
    (layer) => "source" in layer && (layer.source === SOURCE || layer.source === WORLD_SOURCE),
  );
  let last = -1;
  base.forEach((layer, at) => {
    if (layer.type !== "symbol") last = at;
  });
  return base[last + 1]?.id;
}

function imagerySource(imagery: Imagery): RasterSourceSpecification {
  return {
    type: "raster",
    tiles: [imagery.tiles],
    tileSize: 256,
    maxzoom: IMAGERY_MAX_ZOOM,
    bounds: imagery.bounds,
    attribution: IMAGERY_ATTRIBUTION,
  };
}

/** The layers of one file in a look, bottom to top: every fill and line before the first name. */
function lookLayers(p: Scheme): LayerSpecification[] {
  const ink = p.street;
  return [
    ...landLayers(p),
    ...(ink ? aeroAreas(ink) : []),
    ...waterLayers(p),
    ...boundaryLayers(p),
    ...roadLayers(p),
    ...(ink ? streetLines(ink, p.roadScale) : []),
    buildingLayer(p),
    ...(ink ? [poiDots(ink)] : []),
    ...(ink ? streetNames(p, ink) : []),
    ...labelLayers(p),
  ];
}

/**
 * The satellite pictures over every fill and line and under every name: the world map's names go up
 * with the detailed map's, so that they show where the pictures reach past the detailed map.
 */
function withImagery(stacked: LayerSpecification[]): LayerSpecification[] {
  const pictures: LayerSpecification = { id: "imagery", type: "raster", source: IMAGERY_SOURCE };
  const names = stacked.filter((layer) => layer.type === "symbol");
  return [...stacked.filter((layer) => layer.type !== "symbol"), pictures, ...names];
}

/** The style over the archives; `glyphs` is a template with {fontstack} and {range}. */
export function basemapStyle(
  archives: Archives,
  dark: boolean,
  glyphs: string,
  look: LookName = "standard",
): StyleSpecification {
  const imagery = look === SATELLITE ? (archives.imagery ?? null) : null;
  const p = schemeOf(look === SATELLITE && imagery === null ? "standard" : look, dark);
  const drawn = archives.detail !== null || archives.world !== null;
  const background: LayerSpecification = {
    id: "background",
    type: "background",
    paint: { "background-color": drawn ? p.sea : p.land },
  };
  if (!drawn) return { version: 8, sources: {}, layers: [background] };
  const layers = lookLayers(p);
  const sources: Record<string, SourceSpecification> = {};
  let stacked: LayerSpecification[] = [background];
  if (archives.world !== null) {
    sources[WORLD_SOURCE] = vectorSource(archives.world);
    stacked.push(...fromWorld(layers));
  }
  if (archives.detail !== null) {
    sources[SOURCE] = vectorSource(archives.detail);
    stacked.push(...layers);
  }
  if (imagery !== null) {
    sources[IMAGERY_SOURCE] = imagerySource(imagery);
    stacked = withImagery(stacked);
  }
  return { version: 8, glyphs, sources, layers: stacked };
}
