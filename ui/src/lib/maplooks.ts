// The looks of the base map: each has a light and a dark form, drawn by lib/basemapstyle.ts. Standard is the
// map as it always was; Quiet, Grey and Contrast follow the looks Protomaps publishes for this data
// (github.com/protomaps/basemaps, styles/src/flavors.ts: light, dark, white, grayscale, black): Quiet is
// its white and black, Grey its grayscale and dark (made neutral grey), Contrast its light and dark with stronger roads, water
// and names. The colours here are those flavors' own, carried over to our palette. Street has the colours of
// OpenStreetMap's own map (openstreetmap-carto) and draws more of the same file: points of interest, house numbers,
// runways and ferries. Satellite lays EOX's satellite pictures over the map and the names on top.

export interface Palette {
  sea: string;
  land: string;
  forest: string;
  grass: string;
  park: string;
  residential: string;
  industrial: string;
  wetland: string;
  sand: string;
  building: string;
  buildingLine: string;
  highway: string;
  highwayCasing: string;
  major: string;
  majorCasing: string;
  minor: string;
  minorCasing: string;
  path: string;
  rail: string;
  border: string;
  region: string;
  text: string;
  halo: string;
}

export const LIGHT: Palette = {
  sea: "#a9cde3",
  land: "#f1eee6",
  forest: "#cfe3c0",
  grass: "#e3ebd4",
  park: "#d5e8c6",
  residential: "#e9e3d7",
  industrial: "#ddd9e2",
  wetland: "#d9e7de",
  sand: "#efe6c8",
  building: "#dcd3c3",
  buildingLine: "#c4b9a6",
  highway: "#f7b267",
  highwayCasing: "#c27a2c",
  major: "#fde7a0",
  majorCasing: "#c8b160",
  minor: "#ffffff",
  minorCasing: "#c9c4b8",
  path: "#a08c6a",
  rail: "#8b8b8b",
  border: "#8c7f70",
  region: "#b8ad9f",
  text: "#2b2b2b",
  halo: "#ffffff",
};

export const DARK: Palette = {
  sea: "#14202a",
  land: "#22262a",
  forest: "#243127",
  grass: "#283025",
  park: "#2b3a2c",
  residential: "#2a2d31",
  industrial: "#2d2c33",
  wetland: "#25332f",
  sand: "#3a3a30",
  building: "#353a40",
  buildingLine: "#464c53",
  highway: "#b36d2e",
  highwayCasing: "#5c3a18",
  major: "#8a7b45",
  majorCasing: "#433c22",
  minor: "#4a4f55",
  minorCasing: "#1b1e21",
  path: "#6b655a",
  rail: "#666a70",
  border: "#9a9a9a",
  region: "#5d6166",
  text: "#d8d8d8",
  halo: "#1b1e21",
};

/** The colours of what the Street look draws besides the rest. */
export interface StreetInk {
  poi: string;
  poiText: string;
  housenumber: string;
  runway: string;
  apron: string;
  ferry: string;
}

/**
 * A palette with how the look draws: road widths and name sizes as multiples, whether only the larger places are
 * named, and the Street look's extra things.
 */
export interface Scheme extends Palette {
  roadScale: number;
  textScale: number;
  fewNames: boolean;
  street?: StreetInk;
}

export const LOOKS = ["standard", "quiet", "grey", "contrast", "street", "satellite"] as const;
export type LookName = (typeof LOOKS)[number];
/** The look drawn over the satellite pictures. */
export const SATELLITE: LookName = "satellite";

/** The colours of a Protomaps flavor that the style uses. */
interface Flavor {
  earth: string;
  park_a: string;
  park_b: string;
  industrial: string;
  wood_a: string;
  pedestrian: string;
  scrub_a: string;
  sand: string;
  water: string;
  buildings: string;
  minor_casing: string;
  major_casing_late: string;
  highway_casing_late: string;
  minor_b: string;
  major: string;
  highway: string;
  minor_a: string;
  railway: string;
  boundaries: string;
  state_label: string;
  city_label: string;
  city_label_halo: string;
}

const PROTOMAPS: Record<"light" | "dark" | "white" | "grayscale" | "black", Flavor> = {
  light: {
    earth: "#e2dfda",
    park_a: "#cfddd5",
    park_b: "#9cd3b4",
    industrial: "#d1dde1",
    wood_a: "#d0ded0",
    pedestrian: "#e3e0d4",
    scrub_a: "#cedcd7",
    sand: "#e2e0d7",
    water: "#80deea",
    buildings: "#cccccc",
    minor_casing: "#e0e0e0",
    major_casing_late: "#e0e0e0",
    highway_casing_late: "#e0e0e0",
    minor_b: "#ffffff",
    major: "#ffffff",
    highway: "#ffffff",
    minor_a: "#ebebeb",
    railway: "#a7b1b3",
    boundaries: "#adadad",
    state_label: "#b3b3b3",
    city_label: "#5c5c5c",
    city_label_halo: "#e0e0e0",
  },
  dark: {
    earth: "#1f1f1f",
    park_a: "#1c2421",
    park_b: "#192a24",
    industrial: "#222222",
    wood_a: "#202121",
    pedestrian: "#1e1e1e",
    scrub_a: "#222323",
    sand: "#212123",
    water: "#31353f",
    buildings: "#111111",
    minor_casing: "#1f1f1f",
    major_casing_late: "#1f1f1f",
    highway_casing_late: "#1f1f1f",
    minor_b: "#333333",
    major: "#3d3d3d",
    highway: "#474747",
    minor_a: "#3d3d3d",
    railway: "#000000",
    boundaries: "#5b6374",
    state_label: "#3d3d3d",
    city_label: "#7a7a7a",
    city_label_halo: "#212121",
  },
  white: {
    earth: "#ffffff",
    park_a: "#fcfcfc",
    park_b: "#fcfcfc",
    industrial: "#fcfcfc",
    wood_a: "#fafafa",
    pedestrian: "#fdfdfd",
    scrub_a: "#fafafa",
    sand: "#fafafa",
    water: "#dcdcdc",
    buildings: "#efefef",
    minor_casing: "#ffffff",
    major_casing_late: "#ffffff",
    highway_casing_late: "#ffffff",
    minor_b: "#f5f5f5",
    major: "#ebebeb",
    highway: "#ebebeb",
    minor_a: "#ebebeb",
    railway: "#d6d6d6",
    boundaries: "#adadad",
    state_label: "#b3b3b3",
    city_label: "#5c5c5c",
    city_label_halo: "#ffffff",
  },
  grayscale: {
    earth: "#cccccc",
    park_a: "#c2c2c2",
    park_b: "#c2c2c2",
    industrial: "#c6c6c6",
    wood_a: "#c2c2c2",
    pedestrian: "#c4c4c4",
    scrub_a: "#c2c2c2",
    sand: "#d2d2d2",
    water: "#a3a3a3",
    buildings: "#e0e0e0",
    minor_casing: "#cccccc",
    major_casing_late: "#cccccc",
    highway_casing_late: "#cccccc",
    minor_b: "#e0e0e0",
    major: "#ebebeb",
    highway: "#ebebeb",
    minor_a: "#ebebeb",
    railway: "#f5f5f5",
    boundaries: "#5c5c5c",
    state_label: "#999999",
    city_label: "#474747",
    city_label_halo: "#cccccc",
  },
  black: {
    earth: "#141414",
    park_a: "#181818",
    park_b: "#181818",
    industrial: "#101010",
    wood_a: "#1a1a1a",
    pedestrian: "#191919",
    scrub_a: "#1c1c1c",
    sand: "#161616",
    water: "#333333",
    buildings: "#0a0a0a",
    minor_casing: "#141414",
    major_casing_late: "#141414",
    highway_casing_late: "#141414",
    minor_b: "#1f1f1f",
    major: "#292929",
    highway: "#292929",
    minor_a: "#292929",
    railway: "#292929",
    boundaries: "#707070",
    state_label: "#3d3d3d",
    city_label: "#999999",
    city_label_halo: "#141414",
  },
};

function fromFlavor(f: Flavor): Palette {
  return {
    sea: f.water,
    land: f.earth,
    forest: f.wood_a,
    grass: f.scrub_a,
    park: f.park_a,
    residential: f.pedestrian,
    industrial: f.industrial,
    wetland: f.park_b,
    sand: f.sand,
    building: f.buildings,
    buildingLine: f.buildings,
    highway: f.highway,
    highwayCasing: f.highway_casing_late,
    major: f.major,
    majorCasing: f.major_casing_late,
    minor: f.minor_b,
    minorCasing: f.minor_casing,
    path: f.minor_a,
    rail: f.railway,
    border: f.boundaries,
    region: f.state_label,
    text: f.city_label,
    halo: f.city_label_halo,
  };
}

/** The palette with each colour made the grey of the same brightness. */
function greys(palette: Palette): Palette {
  const grey = (hex: string): string => {
    const level = Math.round([1, 3, 5].reduce((sum, at) => sum + parseInt(hex.slice(at, at + 2), 16), 0) / 3);
    return `#${level.toString(16).padStart(2, "0").repeat(3)}`;
  };
  const named: Record<string, string> = { ...palette };
  return Object.fromEntries(Object.entries(named).map(([name, colour]) => [name, grey(colour)])) as unknown as Palette;
}

/** Contrast: the ground and water of Protomaps' light and dark, with roads, water and names drawn strong. */
const CONTRAST_LIGHT: Palette = {
  ...fromFlavor(PROTOMAPS.light),
  sea: "#4fb3e8",
  highway: "#ff9f1c",
  highwayCasing: "#6b3f00",
  major: "#ffd23f",
  majorCasing: "#6b5600",
  minor: "#ffffff",
  minorCasing: "#555555",
  path: "#6b5a3c",
  border: "#444444",
  text: "#000000",
  halo: "#ffffff",
};
const CONTRAST_DARK: Palette = {
  ...fromFlavor(PROTOMAPS.dark),
  sea: "#1f5f9e",
  highway: "#ffb347",
  highwayCasing: "#000000",
  major: "#e6c84a",
  majorCasing: "#000000",
  minor: "#c8c8c8",
  minorCasing: "#000000",
  path: "#a09070",
  border: "#cccccc",
  text: "#ffffff",
  halo: "#000000",
};

/** Street: openstreetmap-carto's colours, and in the dark the same hues darkened. */
const STREET_LIGHT: Palette = {
  sea: "#aad3df",
  land: "#f2efe9",
  forest: "#add19e",
  grass: "#cdebb0",
  park: "#c8facc",
  residential: "#e0dfdf",
  industrial: "#ebdbe8",
  wetland: "#d6e9d4",
  sand: "#f5e9c6",
  building: "#d9d0c9",
  buildingLine: "#c4b6ab",
  highway: "#e892a2",
  highwayCasing: "#dc2a67",
  major: "#fcd6a4",
  majorCasing: "#a06b00",
  minor: "#ffffff",
  minorCasing: "#bbbbbb",
  path: "#fa8072",
  rail: "#707070",
  border: "#8d618b",
  region: "#b895b6",
  text: "#222222",
  halo: "#ffffff",
};
const STREET_DARK: Palette = {
  sea: "#1d3a46",
  land: "#262624",
  forest: "#2b3a27",
  grass: "#303a29",
  park: "#2c4030",
  residential: "#333333",
  industrial: "#3a3238",
  wetland: "#2b3632",
  sand: "#3e3a2c",
  building: "#48423e",
  buildingLine: "#5a524c",
  highway: "#b0606e",
  highwayCasing: "#5a1f2c",
  major: "#a8824c",
  majorCasing: "#4a3418",
  minor: "#5a5a5a",
  minorCasing: "#202020",
  path: "#b06058",
  rail: "#8a8a8a",
  border: "#a68aa6",
  region: "#6a566a",
  text: "#e6e6e6",
  halo: "#1a1a1a",
};
const STREET_INK_LIGHT: StreetInk = {
  poi: "#734a08",
  poiText: "#5b3a06",
  housenumber: "#666666",
  runway: "#bbbbcc",
  apron: "#dadae0",
  ferry: "#6666ff",
};
const STREET_INK_DARK: StreetInk = {
  poi: "#c49a5a",
  poiText: "#d8b27a",
  housenumber: "#a0a0a0",
  runway: "#55556a",
  apron: "#3a3a44",
  ferry: "#8c8cff",
};

/** Satellite: the names light on a dark halo, to be read on the pictures by day and night. */
const SATELLITE_NAMES = { text: "#ffffff", halo: "#000000", border: "#ffffff", region: "#dddddd" };

const SCHEMES: Record<LookName, { light: Scheme; dark: Scheme }> = {
  standard: {
    light: { ...LIGHT, roadScale: 1, textScale: 1, fewNames: false },
    dark: { ...DARK, roadScale: 1, textScale: 1, fewNames: false },
  },
  quiet: {
    light: { ...fromFlavor(PROTOMAPS.white), roadScale: 1, textScale: 1, fewNames: true },
    dark: { ...fromFlavor(PROTOMAPS.black), roadScale: 1, textScale: 1, fewNames: true },
  },
  grey: {
    light: { ...fromFlavor(PROTOMAPS.grayscale), roadScale: 1, textScale: 1, fewNames: false },
    dark: {
      ...greys(fromFlavor(PROTOMAPS.dark)),
      roadScale: 1,
      textScale: 1,
      fewNames: false,
    },
  },
  contrast: {
    light: { ...CONTRAST_LIGHT, roadScale: 1.5, textScale: 1.3, fewNames: false },
    dark: { ...CONTRAST_DARK, roadScale: 1.5, textScale: 1.3, fewNames: false },
  },
  street: {
    light: { ...STREET_LIGHT, roadScale: 1, textScale: 1, fewNames: false, street: STREET_INK_LIGHT },
    dark: { ...STREET_DARK, roadScale: 1, textScale: 1, fewNames: false, street: STREET_INK_DARK },
  },
  satellite: {
    light: { ...LIGHT, ...SATELLITE_NAMES, roadScale: 1, textScale: 1.1, fewNames: false },
    dark: { ...DARK, ...SATELLITE_NAMES, roadScale: 1, textScale: 1.1, fewNames: false },
  },
};

export const schemeOf = (look: LookName, dark: boolean): Scheme => SCHEMES[look][dark ? "dark" : "light"];
