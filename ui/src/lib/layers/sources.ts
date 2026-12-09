// The map's traffic layers and their sources as the page names them: the catalogue's id of each
// layer's name (the Layers box and Settings, Map), the sources' own names, which are the same in
// every language, and the credit each service is owed while its layer is on the map. The sources a
// station is offered come from the daemon (`map.layers`, AIRCRAFT_SOURCES and SHIP_SOURCES).
import type { MessageId } from "@/i18n/catalogue";
import {
  ADSBFI_URL,
  ADSBLOL_URL,
  AISHUB_URL,
  AISSTREAM_URL,
  BARENTSWATCH_URL,
  CC_BY_URL,
  DIGITRAFFIC_URL,
  KYSTVERKET_URL,
  NLOD_URL,
  ODBL_URL,
  OPENWATERS_URL,
} from "@/lib/links";
import type { LayerThingsMessage, MapLayer } from "@/protocol/protocol";

/** A layer of traffic. */
export type LayerName = MapLayer["layer"];
/** A source a layer's things may come from. */
export type SourceName = MapLayer["source"];
/** A source on the internet. */
export type ServiceName = Exclude<SourceName, "none" | "receiver" | "radarcape">;
/** A source Open Waters had ships from whose credit is owed with its own. */
export type UpstreamName = LayerThingsMessage["credits"][number];
/** What the map credits: a service, or a source of Open Waters. */
export type CreditName = ServiceName | UpstreamName;
/** A source that is a device of the station's own: no credit is owed and an address is typed. */
export type OwnName = "receiver" | "radarcape";

/** The catalogue's id of each layer's name. */
export const LAYER_NAMES: Readonly<Record<LayerName, MessageId>> = {
  aircraft: "layers.aircraft",
  ships: "layers.ships",
};

/** The Radarcape's name, which no language translates. */
export const RADARCAPE_NAME = "Radarcape";

/** The services by their own names, which no language translates. */
export const SOURCE_NAMES: Readonly<Record<ServiceName, string>> = {
  adsbfi: "adsb.fi",
  adsblol: "adsb.lol",
  fintraffic: "Fintraffic",
  openwaters: "Open Waters",
};

/** A piece of a credit: its text, and the address it links to where it is a link. */
export interface CreditPart {
  readonly text: string;
  readonly href?: string;
}

const FINTRAFFIC_CREDIT: readonly CreditPart[] = [
  { text: "Source: " },
  { text: "Fintraffic / digitraffic.fi", href: DIGITRAFFIC_URL },
  { text: ", license " },
  { text: "CC 4.0 BY", href: CC_BY_URL },
];
const NLOD_CREDIT: readonly CreditPart[] = [
  { text: "Contains data under the " },
  { text: "Norwegian licence for Open Government data (NLOD)", href: NLOD_URL },
  { text: " distributed by the " },
  { text: "Norwegian Coastal Administration", href: KYSTVERKET_URL },
];

/** The credit of each service and of each source of Open Waters, in the service's own words (licence
 * wording, not translated), in pieces: the text is the pieces joined, and a piece with an address
 * links to it (opened in a new tab). Own receivers are owed none. */
export const CREDITS: Readonly<Record<CreditName, readonly CreditPart[]>> = {
  adsbfi: [{ text: "adsb.fi", href: ADSBFI_URL }],
  adsblol: [{ text: "adsb.lol", href: ADSBLOL_URL }, { text: ", " }, { text: "ODbL 1.0", href: ODBL_URL }],
  fintraffic: FINTRAFFIC_CREDIT,
  openwaters: [{ text: "Open Waters AIS", href: OPENWATERS_URL }],
  digitraffic: FINTRAFFIC_CREDIT,
  aishub: [{ text: "AISHub", href: AISHUB_URL }],
  aisstream: [{ text: "aisstream.io", href: AISSTREAM_URL }],
  barentswatch: [
    { text: "Data delivered by " },
    { text: "BarentsWatch", href: BARENTSWATCH_URL },
    { text: ". " },
    ...NLOD_CREDIT,
  ],
  kystverket: NLOD_CREDIT,
};

/** Whether a source is a device of the station's own (a Radarcape, an aircraft receiver or an AIS
 * receiver). */
export const isOwn = (source: string): source is OwnName => source === "receiver" || source === "radarcape";

/** Whether a source is a service on the internet (one with its own name and a credit). */
export const isService = (source: SourceName): source is ServiceName => source in SOURCE_NAMES;
