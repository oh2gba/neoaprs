// Which settings apply to the radios in use, and the keys of a radio's box in the Radio group
// (`radio/<id>/<key>` of `config.radio_values`, with the fields of its type from RADIO_TYPES).
import { inject, shallowRef, type InjectionKey, type ShallowRef } from "vue";
import { hasMessage, t } from "@/i18n";
import type { MessageId } from "@/i18n/catalogue";
import { enabledRadios, fieldId, radioLabel, typeOf, type PageRadio, type RadioType } from "@/lib/radios";
import type { Choice } from "@/lib/settingchoices";
import type { PortsMessage } from "@/protocol/protocol";
import { RADIO_STATION_KEYS, RADIO_TYPES } from "@/protocol/lists";

/** Whether a station setting is a form field; the access key shows only while `network` is on. */
export function shownFor(key: string, network = true): boolean {
  if (key === "web/key") return network;
  return key !== "serial/last_port";
}

/** Settings for a moving station (SmartBeaconing). */
const MOVING_KEYS = ["beacon/travel"];

/** Whether a setting applies to the radios that are on (beacon interval, SmartBeaconing). */
export function shownByRadios(key: string, radios: readonly PageRadio[]): boolean {
  const on = enabledRadios(radios);
  if (key === "beacon/interval_min") return on.length > 0;
  if (MOVING_KEYS.includes(key)) return on.some((radio) => radio.row.allowed.smart_beacon);
  return true;
}

/** Whether a key belongs to a radio (`radio/3/port`, `pair/1/2/enabled`, `email/radio`). */
export const isRadioKey = (key: string): boolean =>
  key.startsWith("radio/") || key.startsWith("pair/") || (RADIO_STATION_KEYS as readonly string[]).includes(key);

/** Split `radio/3/port` into radio 3 and field `port`; null for any other key. */
export function radioFieldOf(key: string): { id: number; field: string } | null {
  const found = /^radio\/(\d+)\/([a-z_]+)$/.exec(key);
  return found === null ? null : { id: Number(found[1]), field: found[2] ?? "" };
}

/** The field part of a radio key (`port` for `radio/3/port`); the key itself otherwise. */
export const fieldOfKey = (key: string): string => radioFieldOf(key)?.field ?? key;

/** Maps a radio field to the lib/settings.ts FIELDS key that supplies its text and rules. */
const FIELD_WORDS: Readonly<Record<string, string>> = {
  port: "serial/port",
  baud: "serial/baud",
  tcp_host: "tcp/host",
  tcp_port: "tcp/port",
  digipeat: "digi/enabled",
  path: "beacon/path",
  sound_card: "mercury/sound_card",
  keying: "mercury/keying",
  tx_gain_db: "mercury/tx_gain_db",
  power_w: "beacon/power_w",
  antenna_height_m: "beacon/antenna_height_m",
  antenna_gain_db: "beacon/antenna_gain_db",
  antenna_direction: "beacon/antenna_direction",
};

/** Per-kind overrides of FIELD_WORDS: a LoRa board's address is a network address. */
const KIND_WORDS: Readonly<Partial<Record<PageRadio["kind"], Readonly<Record<string, string>>>>> = {
  lora: { tcp_host: "lora/host", tcp_port: "lora/port" },
};

/** The FIELDS key for a radio field, using the kind's override if any; null if none. */
export const flatKeyOf = (field: string, kind?: PageRadio["kind"]): string | null =>
  (kind === undefined ? undefined : KIND_WORDS[kind]?.[field]) ?? FIELD_WORDS[field] ?? null;

/** The per-radio "Send on" ticks: beacon, status, ask and local info. */
const SEND_ON = ["beacon", "status", "ask", "local_info"];

/** The radio's control: drawn as one group of its own, never as fields of the box. */
const RIG_CONTROL = ["rig", "rig_port", "rig_speed", "rig_mode"];

/** The radio's antenna: a line of the My station tab's Antenna (SettingsAntenna.vue). */
const ANTENNA = ["power_w", "antenna_height_m", "antenna_gain_db", "antenna_direction"];

/** Radio fields not drawn as fields of Set-up: Send on ticks, the antenna, path (its own row), digipeater,
 * levels, PSK Reporter, the control, the dial, the timetable (its own fold) and the band (chosen with the type). */
const ELSEWHERE = [
  ...SEND_ON,
  ...ANTENNA,
  "path",
  "on_hf",
  "digipeat",
  "tx_gain_db",
  "tx_card",
  "rx_card",
  "psk_report",
  "dial",
  "timetable",
  "timetable_on",
  ...RIG_CONTROL,
];

/** The keys of the fields shown in a radio's status box. */
export function boxKeys(radio: Pick<PageRadio, "id" | "type">): string[] {
  const type = typeOf(radio);
  const transport = type?.transport;
  const fields = (type?.fields ?? []).map((field) => field.key).filter((field) => !ELSEWHERE.includes(field));
  // A type with both a serial port and a TCP address uses only the fields of its transport.
  const either = fields.includes("port") && fields.some((field) => field.startsWith("tcp_"));
  return fields
    .filter(
      (field) => !either || (transport === "tcp" ? field !== "port" && field !== "baud" : !field.startsWith("tcp_")),
    )
    .map((field) => `radio/${radio.id}/${field}`);
}

/** The keys Set-up holds beside its fields: the levels, the cards of the levels and the control. */
export const setupKeys = (radio: Pick<PageRadio, "id" | "type">): string[] => [
  ...boxKeys(radio),
  ...["tx_gain_db", "tx_card", "rx_card", ...RIG_CONTROL].map((field) => `radio/${radio.id}/${field}`),
];

/** Radio fields that are not in the box: Send on ticks, the antenna and digipeater. */
const NOT_BOXED = [...SEND_ON, ...ANTENNA, "digipeat"];

/** Whether a key is a field in a radio's box in the Radio group. */
export const boxedKey = (key: string): boolean => key.startsWith("radio/") && !NOT_BOXED.includes(fieldOfKey(key));

/** The input id of a key: every "/" becomes "-" (`set-radio-3-port`). */
export const inputId = (key: string): string => `set-${fieldId(key)}`;

/**
 * Prefix for the ids of the radios' boxes where the page shows them a second time. The setup
 * guide provides "setup", so no id appears twice (every tab stays mounted).
 */
export const BOX_IDS: InjectionKey<string> = Symbol("the ids of the radios' boxes");

/**
 * The id of a box element in the place `word` names (`set-radio-1-port` is `setup-radio-1-port`).
 */
export const placedId = (word: string, id: string): string => (word === "" ? id : `${word}-${id.replace(/^set-/, "")}`);

/** Returns the id mapper for the place the calling component is in (call from setup). */
export function boxIds(): (id: string) => string {
  const word = inject(BOX_IDS, "");
  return (id) => placedId(word, id);
}

/** The id of an element of a radio in the form (`set-radio-3-name`). */
export const radioElementId = (radio: Pick<PageRadio, "id">, part: string): string => `set-radio-${radio.id}-${part}`;

/** The id of a radio's Enable control (`set-radio-3-enabled`). */
export const enableId = (radio: Pick<PageRadio, "id">): string => radioElementId(radio, "enabled");

/**
 * The radio change the page asked last. The daemon's refusal names neither radio nor part, so
 * it is matched to the box that asked last.
 */
export interface Asked {
  radio: number;
  part: "enabled" | "type" | "name";
}
const asked = new WeakMap<object, ShallowRef<Asked | null>>();
/** The change asked last on this page (`page` is the page's context). */
export function askedOn(page: object): ShallowRef<Asked | null> {
  let found = asked.get(page);
  if (found === undefined) {
    found = shallowRef<Asked | null>(null);
    asked.set(page, found);
  }
  return found;
}

/**
 * The proposal (a sound card or keying) stored from an answer to `list_ports`. It is shared by all
 * copies of the radio's box, so a refused proposal is not stored again from the same answer.
 */
const proposed = new WeakMap<PortsMessage, { key: string; value: string }>();
/** Whether `value` for `key` is the proposal last stored from `answer`. */
export const proposedFrom = (answer: PortsMessage, key: string, value: string): boolean => {
  const last = proposed.get(answer);
  return last !== undefined && last.key === key && last.value === value;
};
/** Record the proposal stored from `answer`. */
export const proposing = (answer: PortsMessage, key: string, value: string): void =>
  void proposed.set(answer, { key, value });

/** The heading of each kind's group in Add radio's list; Packet has one for each band (PACKET_GROUPS). */
const GROUP_WORDS: Record<Exclude<PageRadio["kind"], "fm">, MessageId> = {
  hf: "radio.add.group.hf",
  lora: "radio.add.group.lora",
};
/** A type's name with its kind's word before it, which makes it clear alone. */
const KIND_TYPE: Record<PageRadio["kind"], MessageId> = {
  fm: "radio.kind_type.fm",
  hf: "radio.kind_type.hf",
  lora: "radio.kind_type.lora",
};
type Band = Exclude<RadioType["band"], "">;
/** The words of a Packet radio's band, after its type's name in its box's Radio type. */
const BAND_WORDS: Record<Band, MessageId> = {
  vhf_uhf: "radio.band.vhf_uhf",
  hf: "radio.band.hf",
};
/** The headings of Packet's types in the lists of types, one for each band. */
const PACKET_GROUPS: Record<Band, MessageId> = {
  vhf_uhf: "radio.add.group.fm_vhf_uhf",
  hf: "radio.add.group.fm_hf",
};

/** What a choice of a TNC on HF adds to its type's key: the TNC types run on either band (`on_hf`). */
const ON_HF_MARK = "@hf";

/** Whether a radio of the type runs on VHF/UHF or on HF by its own `on_hf` (a TNC). */
const takesBand = (type: RadioType): boolean => type.fields.some((field) => field.key === "on_hf");

/** The bands a Packet type is listed under: its own, else both for a TNC, else VHF/UHF. */
const bandsOf = (type: RadioType): Band[] =>
  type.band !== "" ? [type.band] : takesBand(type) ? ["vhf_uhf", "hf"] : ["vhf_uhf"];

/** The value of a type on a band in a list of types: the key, with ON_HF_MARK for a TNC on HF. */
const bandValue = (type: RadioType, band: Band): string =>
  band === "hf" && type.band === "" ? `${type.key}${ON_HF_MARK}` : type.key;

/**
 * A choice from a list of types: the type's key and, for a TNC, whether it is on HF (undefined for a type whose
 * band is its own).
 */
export function chosenType(value: string): { type: string; onHf: boolean | undefined } {
  const key = value.endsWith(ON_HF_MARK) ? value.slice(0, -ON_HF_MARK.length) : value;
  const type = RADIO_TYPES.find((found) => found.key === key);
  return { type: key, onHf: type !== undefined && takesBand(type) ? key !== value : undefined };
}

/** The value of a radio's type in a list of types: a TNC whose `on_hf` is true is on HF. */
export function typeValue(type: string, onHf: boolean): string {
  const found = RADIO_TYPES.find((each) => each.key === type);
  return found !== undefined && found.kind === "fm" && !found.dummy ? bandValue(found, onHf ? "hf" : "vhf_uhf") : type;
}

/**
 * The text with a capital first letter, as a line of a list starts; a word whose second letter is
 * a capital already ("iGate") keeps its own.
 */
function capitalFirst(text: string): string {
  const [first, second] = [...text];
  if (first === undefined || (second !== undefined && second !== second.toLowerCase())) return text;
  return first.toUpperCase() + text.slice(first.length);
}

/** A type's own name as the catalogue has it, in the case of the middle of a sentence; null if unknown. */
function ownName(type: RadioType | undefined): string | null {
  return type !== undefined && hasMessage(type.text) ? t(type.text) : null;
}

/**
 * The name of a radio type that is clear alone (its box, Radio type, a line): its kind's word with
 * its own name ("Mercury, sound card"); a Dummy's own name. The key itself for an unknown type.
 */
export function typeText(key: string): string {
  const type = RADIO_TYPES.find((found) => found.key === key);
  const own = ownName(type);
  if (type === undefined || own === null) return key;
  return type.dummy ? capitalFirst(own) : t(KIND_TYPE[type.kind], { type: own });
}

/**
 * The name of a type in a list of types (`value` as typeValue makes it): a Packet type by its own name, as its heading says
 * Packet, and a TNC, which runs on either band, with its band after it ("KISS TNC (HF)").
 */
export function bandTypeText(value: string): string {
  const { type: key, onHf } = chosenType(value);
  const type = RADIO_TYPES.find((found) => found.key === key);
  if (type === undefined || type.kind !== "fm" || type.dummy) return typeText(key);
  const band = type.band !== "" ? type.band : onHf === true ? "hf" : "vhf_uhf";
  const own = ownName(type);
  if (own !== null && !takesBand(type)) return capitalFirst(own);
  return own === null ? typeText(key) : t("radio.listed_band", { type: capitalFirst(own), band: t(BAND_WORDS[band]) });
}

/** The name of a radio type as a line of Add radio's list says it under its heading. */
export function typeEntry(key: string): string {
  const own = ownName(RADIO_TYPES.find((found) => found.key === key));
  return own === null ? key : capitalFirst(own);
}

/**
 * Radio types to choose from: those of one kind, or all, in the daemon's order. Types in
 * `unavailable` are left out.
 */
export const typeChoices = (kind?: PageRadio["kind"], unavailable: readonly string[] = []): Choice[] =>
  RADIO_TYPES.filter((type) => (kind === undefined || type.kind === kind) && !unavailable.includes(type.key)).map(
    (type) => ({
      value: type.key,
      label: typeText(type.key),
    }),
  );

/** A group of a list of types: its heading, the types it holds, and for Packet the band they are listed on. */
interface TypeGroup {
  word: MessageId;
  holds: (type: RadioType) => boolean;
  band?: Band;
}

/** The groups of a list of types: Packet on each band, Mercury, LoRa, then the Dummy types. */
const TYPE_GROUPS: readonly TypeGroup[] = [
  ...(["vhf_uhf", "hf"] as const).map((band) => ({
    word: PACKET_GROUPS[band],
    holds: (type: RadioType) => !type.dummy && type.kind === "fm" && bandsOf(type).includes(band),
    band,
  })),
  ...(Object.keys(GROUP_WORDS) as Exclude<PageRadio["kind"], "fm">[]).map((kind) => ({
    word: GROUP_WORDS[kind],
    holds: (type: RadioType) => !type.dummy && type.kind === kind,
  })),
  { word: "radio.add.without_radio", holds: (type: RadioType) => type.dummy },
];

/**
 * A list of types grouped under headings (TYPE_GROUPS), each line named by `name` from its value. Within a group,
 * types that can transmit come first. Types in `unavailable` and empty groups are left out.
 */
const groupedChoices = (
  unavailable: readonly string[],
  wanted: (type: RadioType) => boolean,
  name: (value: string) => string,
): Choice[] =>
  TYPE_GROUPS.flatMap(({ word, holds, band }) => {
    const types = RADIO_TYPES.filter((type) => wanted(type) && holds(type) && !unavailable.includes(type.key));
    return [...types.filter((type) => type.can.transmit), ...types.filter((type) => !type.can.transmit)].map((type) => {
      const value = band === undefined ? type.key : bandValue(type, band);
      return { value, label: name(value), group: t(word) };
    });
  });

/** Add radio's list of every type, grouped under headings; a TNC is in both Packet groups. */
export const addTypeChoices = (unavailable: readonly string[] = []): Choice[] =>
  groupedChoices(
    unavailable,
    () => true,
    (value) => typeEntry(chosenType(value).type),
  );

/**
 * The types a radio's box offers in Radio type: those of its kind; Packet's grouped as in Add radio, each line
 * clear alone with its band.
 */
export const boxTypeChoices = (kind: PageRadio["kind"], unavailable: readonly string[] = []): Choice[] =>
  kind === "fm"
    ? groupedChoices(unavailable, (type) => type.kind === "fm", bandTypeText)
    : typeChoices(kind, unavailable);

/** The legend text of a box by radio kind. */
const BOX_WORDS: Record<PageRadio["kind"], MessageId> = {
  fm: "settings.group.fm_radio",
  hf: "settings.group.hf_radio",
  lora: "settings.group.lora_radio",
};

/**
 * The legend of a radio's box: the operator's name if `named` (several radios), else the kind's
 * word with its number from the second on ("Packet radio", "Mercury radio 2").
 */
export function boxTitle(radio: Pick<PageRadio, "row">, named: boolean): string {
  const { name, kind, number } = radio.row;
  if (named && name !== "") return name;
  const word = t(BOX_WORDS[kind]);
  return number > 1 ? `${word} ${number}` : word;
}

/** The label of a radio without a name ("HF 2"); used as the Name placeholder. */
export const unnamed = (radio: Pick<PageRadio, "row">): string => radioLabel({ ...radio.row, name: "" });
