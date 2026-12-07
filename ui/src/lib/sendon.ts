// What the parts with a Send on share (Ask around in Nearby, Local info in Objects, the Post box of
// Bulletins, the object form): why nothing may go on its radios, their names in a line, the radios in
// force of a stored set, and the entries of the Send on list (SendOnRow.vue) with the set each stands for.
import { listText, t } from "@/i18n";
import { notConnectedWhy } from "@/lib/beaconstatus";
import { radioBlockedReason } from "@/lib/compose";
import { typeOf, type PageRadio, type RadioId } from "@/lib/radios";

/**
 * Why nothing may go on these radios: none is connected (one radio: said as every button says it;
 * several: a line for each, "Packet: not connected"), or there is none. Undefined while one is
 * connected, and while `told` is false (before the daemon has told its radios).
 */
export function radiosBlockedReason(
  on: readonly PageRadio[],
  named: (id: RadioId) => boolean,
  told: boolean,
): string | undefined {
  if (!told || on.some((radio) => radio.connected)) return undefined;
  const [one] = on;
  return on.length > 1 ? notConnectedWhy(on) : radioBlockedReason(one, one !== undefined && named(one.id), told);
}

/**
 * The names of the radios something went on, for the front of its line ("Packet and Mercury"): those
 * that are named (several radios on, or a radio that is off); "" while none is.
 */
export function radiosNamed(
  ids: readonly RadioId[],
  byId: (id: RadioId) => PageRadio | undefined,
  named: (id: RadioId) => boolean,
): string {
  const names = ids
    .filter(named)
    .map((id) => byId(id)?.name ?? "")
    .filter((name) => name !== "");
  return names.length === 0 ? "" : listText(names);
}

/**
 * The radios a thing with its own set goes out on now (an object's, a bulletin's:
 * neoaprs/radiospec.py `in_force_set`), in box order (`on`: the radios that are on and can send).
 * With one radio on, that one whatever the set says; else those of the set that are on; none while
 * none is (ticked nowhere: the thing waits).
 */
export function inForce(own: readonly RadioId[], on: readonly RadioId[]): RadioId[] {
  return on.length === 1 ? [...on] : on.filter((id) => own.includes(id));
}

/** The value of the last entry of a Send on list, "All radios". */
export const ALL_RADIOS = "all";
/** The value of the entry that stands for a set of some radios but not all (ticked before the list). */
export const SOME_RADIOS = "some";

/** An entry of a Send on list (SendOnRow.vue): its value and what it says. */
export interface SendChoice {
  value: string;
  name: string;
}

/** An entry per radio, its id as the value: the list of a thing that goes on one radio (Ask around). */
export function radioChoices(senders: readonly PageRadio[]): SendChoice[] {
  return senders.map((radio) => ({ value: String(radio.id), name: radio.name }));
}

/** A list of entries and the one chosen. */
export interface SendList {
  choices: SendChoice[];
  value: string;
}

/**
 * The radios that are there and can send, on or off (not removed, not of a listen-only type), in box
 * order: those a Send on pick writes and "All radios" stands for.
 */
export function ableToSend(all: readonly PageRadio[]): PageRadio[] {
  return all.filter((radio) => !radio.removed && typeOf(radio)?.can.transmit !== false);
}

/**
 * The Send on list of a thing that may go on several radios at once (an object, a bulletin, Local
 * info, the beacon), for the set `own`: an entry per radio that is on and can send (`senders`, box
 * order), then "All radios". The value is ALL_RADIOS while the set holds every radio that is there
 * and can send (`able`, off ones too), else the one radio of the set in force; a set of several in
 * force but not all is an entry of its own named by its radios, there until another is chosen; ""
 * while none of the set is on. No entries while fewer than two radios can send.
 */
export function setChoices(
  senders: readonly PageRadio[],
  able: readonly PageRadio[],
  own: readonly RadioId[],
): SendList {
  if (senders.length < 2) return { choices: [], value: "" };
  const shown = inForce(
    own,
    senders.map((radio) => radio.id),
  );
  const [one] = shown;
  const every = able.every((radio) => own.includes(radio.id));
  const value = one === undefined ? "" : every ? ALL_RADIOS : shown.length === 1 ? String(one) : SOME_RADIOS;
  const names = senders.filter((radio) => shown.includes(radio.id)).map((radio) => radio.name);
  const some = value === SOME_RADIOS ? [{ value: SOME_RADIOS, name: listText(names) }] : [];
  return {
    choices: [...radioChoices(senders), ...some, { value: ALL_RADIOS, name: t("radio.all_radios") }],
    value,
  };
}

/**
 * The set an entry of such a list stands for, ascending: its one radio, every radio that is there
 * and can send (`able`, off ones too), or (SOME_RADIOS, or an entry no longer there) the set as it is.
 */
export function pickedSet(value: string, able: readonly PageRadio[], own: readonly RadioId[]): RadioId[] {
  const ids = able.map((radio) => radio.id);
  if (value === ALL_RADIOS) return ids.sort((a, b) => a - b);
  const one = ids.find((id) => String(id) === value);
  return one === undefined ? [...own] : [one];
}
