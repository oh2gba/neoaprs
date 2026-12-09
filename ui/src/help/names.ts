// The (i) note pictures (help/): one name each, also the end of the id of its description
// (`help.picture.<name>`, the alt text).
export const PICTURE_NAMES = [
  "ssid",
  "symbol",
  "network",
  "accesskey",
  "radius",
  "position",
  "logs",
  "beaconoff",
  "internet",
  "notifications",
  "encrypt",
  "mercury",
  "scope",
  "gated",
] as const;

export type PictureName = (typeof PICTURE_NAMES)[number];
