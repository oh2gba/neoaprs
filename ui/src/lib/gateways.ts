// What the Repeating tab shows (components/DigipeaterPane.vue): each radio that may repeat with its
// digipeater's setting `radio/<id>/digipeat`, and the gateways, two radios that pass on a packet whose
// path names the gateway's call (the settings `pair/<low>/<high>/enabled` and `/ssid`). The daemon
// tells both keys of every two radios that may form one; the page offers only those.
import type { PairLink } from "@/lib/digistatus";
import { senders, type PageRadio, type RadioId } from "@/lib/radios";
import { pairCall } from "@/lib/settingspair";
import { boxTitle } from "@/lib/settingsradio";

/** A radio that may repeat: its key and its name as a row says it. */
export interface Repeater {
  radio: PageRadio;
  key: string;
  name: string;
}

/** The radios that are on and may repeat, in box order. */
export const repeaters = (radios: readonly PageRadio[]): Repeater[] =>
  radios
    .filter((radio) => !radio.removed && radio.row.allowed.digipeat && radio.enabled)
    .map((radio) => ({ radio, key: `radio/${radio.id}/digipeat`, name: boxTitle(radio, true) }));

/** Two radios that may form a gateway, the first the one whose box comes first, with its two keys. */
export interface Gateway {
  first: PageRadio;
  second: PageRadio;
  enabled: string;
  ssid: string;
}

/**
 * The gateways offered, in box order: two enabled radios that can send, both Dummy or both real,
 * whose Enable the daemon reports in `values`.
 */
export function gateways(radios: readonly PageRadio[], values: Readonly<Record<string, string>>): Gateway[] {
  const on = senders(radios).filter((radio) => !radio.removed);
  return on.flatMap((first, i) =>
    on.slice(i + 1).flatMap((second) => {
      const [low, high] = first.id < second.id ? [first.id, second.id] : [second.id, first.id];
      const enabled = `pair/${low}/${high}/enabled`;
      return first.dummy === second.dummy && enabled in values
        ? [{ first, second, enabled, ssid: `pair/${low}/${high}/ssid` }]
        : [];
    }),
  );
}

/** Whether a gateway is on. */
export const gatewayOn = (gateway: Gateway, values: Readonly<Record<string, string>>): boolean =>
  values[gateway.enabled] === "true";

/** The gateway of two radios among those offered, either way round. */
export const gatewayOf = (offered: readonly Gateway[], a: RadioId | null, b: RadioId | null): Gateway | undefined =>
  offered.find(
    (gateway) =>
      (gateway.first.id === a && gateway.second.id === b) || (gateway.first.id === b && gateway.second.id === a),
  );

/**
 * The radios one choice of the add row offers, in box order: those that form a gateway that is off
 * with `other`, or with any radio while `other` is none.
 */
export function addChoices(
  radios: readonly PageRadio[],
  offered: readonly Gateway[],
  values: Readonly<Record<string, string>>,
  other: RadioId | null,
): PageRadio[] {
  const found = new Set<RadioId>();
  for (const gateway of offered.filter((one) => !gatewayOn(one, values))) {
    if (other === null || gateway.second.id === other) found.add(gateway.first.id);
    if (other === null || gateway.first.id === other) found.add(gateway.second.id);
  }
  return radios.filter((radio) => found.has(radio.id));
}

/** One radio of a gateway as its status row reads it; the counts are read live. */
const linkEnd = (radio: PageRadio) => ({
  id: radio.id,
  name: boxTitle(radio, true),
  get stats() {
    return radio.row.stats;
  },
});

/** What a gateway's box shows: the two radios' names, its call, the slow radios' names, its counts. */
export function gatewayView(gateway: Gateway, values: Readonly<Record<string, string>>) {
  const ends = [gateway.first, gateway.second];
  return {
    first: boxTitle(gateway.first, true),
    second: boxTitle(gateway.second, true),
    call: pairCall(gateway.ssid, values),
    slow: ends.filter((radio) => radio.row.limits.slow).map((radio) => boxTitle(radio, true)),
    link: { first: linkEnd(gateway.first), second: linkEnd(gateway.second) } satisfies PairLink,
  };
}

/** Whether the station has the Repeating tab: a radio that is on may repeat, or a gateway is offered. */
export const digiOffered = (radios: readonly PageRadio[], values: Readonly<Record<string, string>>): boolean =>
  repeaters(radios).length > 0 || gateways(radios, values).length > 0;
