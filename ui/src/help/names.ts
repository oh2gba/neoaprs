// The (i) note pictures (help/): one name each, also the end of the id of its description
// (`help.picture.<name>`, the alt text).
export const PICTURE_NAMES = [
  "bulletingroup",
  "beacon",
  "path",
  "status",
  "ssid",
  "symbol",
  "network",
  "accesskey",
  "radius",
  "position",
  "digipeater",
  "logs",
  "beaconoff",
  "internet",
  "channels",
  "dummy",
  "notifications",
  "encrypt",
  "mercury",
  "scope",
  "tworadios",
  "gated",
] as const;

export type PictureName = (typeof PICTURE_NAMES)[number];
