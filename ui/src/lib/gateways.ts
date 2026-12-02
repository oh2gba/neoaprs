// What the Repeating tab shows (components/DigipeaterPane.vue): each radio that may repeat with its
// digipeater's setting `radio/<id>/digipeat`, and the station's gateway, two radios that pass on a packet
// whose next unused hop is the station's call (the setting `pair/<low>/<high>/enabled` that is on; at most
// one is). The daemon tells the key of every two radios that may form one; the page offers only those.
import type { PairLink } from "@/lib/digistatus";
import { typeOf, type PageRadio, type RadioId } from "@/lib/radios";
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

/** Two radios that may form the gateway, the first the one whose box comes first, with its key. */
export interface Gateway {
  first: PageRadio;
  second: PageRadio;
  enabled: string;
}

/**
 * The gateways offered, in box order: two radios that can send, both Dummy or both real, whose key the
 * daemon reports in `values`; both on, or the gateway in force with a radio switched off.
 */
export function gateways(radios: readonly PageRadio[], values: Readonly<Record<string, string>>): Gateway[] {
  const live = radios.filter((radio) => !radio.removed && typeOf(radio)?.can.transmit !== false);
  return live.flatMap((first, i) =>
    live.slice(i + 1).flatMap((second) => {
      const [low, high] = first.id < second.id ? [first.id, second.id] : [second.id, first.id];
      const enabled = `pair/${low}/${high}/enabled`;
      const shown = (first.enabled && second.enabled) || values[enabled] === "true";
      return first.dummy === second.dummy && enabled in values && shown ? [{ first, second, enabled }] : [];
    }),
  );
}

/** Whether a gateway is on. */
const gatewayOn = (gateway: Gateway, values: Readonly<Record<string, string>>): boolean =>
  values[gateway.enabled] === "true";

/** The station's gateway: the first offered that is on, as the daemon takes it. */
export const gatewayInForce = (
  offered: readonly Gateway[],
  values: Readonly<Record<string, string>>,
): Gateway | undefined => offered.find((gateway) => gatewayOn(gateway, values));

/** The gateway of two radios among those offered, either way round. */
export const gatewayOf = (offered: readonly Gateway[], a: RadioId | null, b: RadioId | null): Gateway | undefined =>
  offered.find(
    (gateway) =>
      (gateway.first.id === a && gateway.second.id === b) || (gateway.first.id === b && gateway.second.id === a),
  );

/**
 * The radios a list of the Gateway row offers, in box order: those that form a gateway with `other`,
 * or every radio of a gateway offered while `other` is none; never `other` itself.
 */
export function radioChoices(
  radios: readonly PageRadio[],
  offered: readonly Gateway[],
  other: RadioId | null,
): PageRadio[] {
  const found = new Set<RadioId>();
  for (const gateway of offered) {
    if (other === null || gateway.second.id === other) found.add(gateway.first.id);
    if (other === null || gateway.first.id === other) found.add(gateway.second.id);
  }
  found.delete(other ?? -1);
  return radios.filter((radio) => found.has(radio.id));
}

/**
 * The keys a choice of the two lists changes: the gateway in force off when it is no longer the one
 * chosen, the one chosen on when both radios are chosen; empty when nothing changes.
 */
export function gatewayChanges(
  offered: readonly Gateway[],
  values: Readonly<Record<string, string>>,
  first: RadioId | null,
  second: RadioId | null,
): Record<string, string> {
  const now = gatewayInForce(offered, values);
  const chosen = gatewayOf(offered, first, second);
  const changes: Record<string, string> = {};
  if (now !== undefined && now !== chosen) changes[now.enabled] = "false";
  if (chosen !== undefined && chosen !== now) changes[chosen.enabled] = "true";
  return changes;
}

/** One radio of a gateway as its status row reads it; the counts are read live. */
const linkEnd = (radio: PageRadio) => ({
  id: radio.id,
  name: boxTitle(radio, true),
  get stats() {
    return radio.row.stats;
  },
});

/** What the Gateway group shows of a gateway: its two radios' names, the slow radios' names, its counts. */
export function gatewayView(gateway: Gateway) {
  const ends = [gateway.first, gateway.second];
  return {
    first: boxTitle(gateway.first, true),
    second: boxTitle(gateway.second, true),
    slow: ends.filter((radio) => radio.row.limits.slow).map((radio) => boxTitle(radio, true)),
    link: { first: linkEnd(gateway.first), second: linkEnd(gateway.second) } satisfies PairLink,
  };
}

/** Whether the station has the Repeating tab: a radio that is on may repeat, or a gateway is offered. */
export const digiOffered = (radios: readonly PageRadio[], values: Readonly<Record<string, string>>): boolean =>
  repeaters(radios).length > 0 || gateways(radios, values).length > 0;
