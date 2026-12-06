// The Email tab's rules (the APRS email gateway, aprs-is.net/Email.aspx): a message to EMAIL-2 is
// the addressee (an email address), a space and the text, at most as many UTF-8 bytes as a message
// may have; `get` asks for the mail the gateway kept; used addressees are kept, newest first. The
// gateway's shortcuts (`name address`, `name R`) are the list of people who may mail the station
// (composables/usePeople.ts); `name L` is not used. The daemon sends it as an
// ordinary message: the page only stops what the gateway would refuse and reports honestly what
// became of a mail (acks reach this station only through an iGate). The address list is kept by
// composables/useAddressBook.ts.
import { t } from "@/i18n";
import { markOf, textBytes } from "@/lib/messages";
import { textRefusal } from "@/lib/recipients";
import type { PageRadio } from "@/lib/radios";
import { LIMITS } from "@/protocol/lists";
import type { MessageRow } from "@/protocol/protocol";

/** What is sent to the gateway to hand over the mail it holds (Check email). */
export const GET_HELD = "get";
/** How many addressees are kept. */
export const ADDRESSES_KEPT = 12;

/** Whether a message text to the gateway is the `get` of Check email. */
export function isCheck(text: string): boolean {
  return text.trim().toLowerCase() === GET_HELD;
}

/**
 * Whether a `get` of ours is still being sent: Check email waits for it so the gateway is not asked
 * twice.
 */
export function checkingMail(thread: readonly MessageRow[]): boolean {
  return thread.some((row) => row.direction === "out" && row.state === "sending" && isCheck(row.text));
}

export function emailLine(to: string, text: string): string {
  return `${to.trim()} ${text}`;
}

/**
 * How many bytes the line may still have; negative when too long. The addressee and the space count
 * with the text.
 */
export function emailBytesLeft(to: string, text: string): number {
  return LIMITS.message.textMax - textBytes(emailLine(to, text));
}

/**
 * Whether Send is on: the TNC is connected, there is an addressee (one word) and a text, and the
 * line fits with only characters a message carries (lib/recipients.ts `textRefusal`).
 */
export function canSendEmail(connected: boolean, to: string, text: string): boolean {
  const addressee = to.trim();
  return (
    connected &&
    addressee !== "" &&
    !/\s/.test(addressee) &&
    text.trim() !== "" &&
    emailBytesLeft(to, text) >= 0 &&
    textRefusal(emailLine(to, text)) === null
  );
}

/**
 * Whether a message of ours to the gateway used its attempts without an ack. Not known to have
 * failed: acks need an iGate in reach.
 */
export function isNotConfirmed(row: MessageRow): boolean {
  return row.direction === "out" && (row.state === "failed" || row.state === "unconfirmed");
}

/** Whether a mail of ours was sent and no answer was heard: Retry on it asks first, the mail may have arrived. */
export function sentNoAnswer(row: MessageRow): boolean {
  return isNotConfirmed(row) && row.failure !== "too_long_for_radio";
}

/**
 * The mark of a message to the gateway: the hollow check, never the cross, for one sent and not
 * confirmed.
 */
export function mailMarkOf(row: MessageRow): ReturnType<typeof markOf> {
  return isNotConfirmed(row) ? { kind: "hollow", title: t("email.not_confirmed") } : markOf(row);
}

/**
 * The addressees with `to` first (the same address in other letters is not listed twice), at most
 * ADDRESSES_KEPT.
 */
export function rememberAddress(list: readonly string[], to: string): string[] {
  const name = to.trim();
  if (name === "") return [...list];
  return [name, ...list.filter((a) => a.toLowerCase() !== name.toLowerCase())].slice(0, ADDRESSES_KEPT);
}

export function forgetAddress(list: readonly string[], name: string): string[] {
  return list.filter((a) => a !== name);
}

/** The addressees as stored (a JSON list of texts); anything else is no addressees. */
export function parseAddresses(stored: string | null): string[] {
  if (stored === null) return [];
  try {
    const value: unknown = JSON.parse(stored);
    if (!Array.isArray(value)) return [];
    return value.filter((a): a is string => typeof a === "string" && a.trim() !== "").slice(0, ADDRESSES_KEPT);
  } catch {
    return [];
  }
}

/** The mailbox of the gateway that people write to; the mail's way in (aprs-is.net/Email.aspx). */
const GATEWAY_MAILBOX = "aprsemail2@ae5pl.net";
/** The value of `email/radio` that stands for the Internet connection (the daemon's `emailrule.INTERNET`). */
export const INTERNET_CHOICE = "0";

/** A person who may mail the station: the shortcut name at the gateway and the address it stands for. */
export interface MailPerson {
  name: string;
  address: string;
  /** the gateway has answered "name added." */
  added: boolean;
}

/** The shortcut line that sets a person up at the gateway: `name address`. */
export const addLine = (person: Pick<MailPerson, "name" | "address">): string => `${person.name} ${person.address}`;
/** The shortcut line that takes a person away: `name R`. */
export const removeLine = (name: string): string => `${name} R`;

/** Whether the name and the address can be told to the gateway: one word each, the address with an @. */
export function canAddPerson(name: string, address: string): boolean {
  const word = (text: string): boolean => text.trim() !== "" && !/\s/.test(text.trim());
  return word(name) && word(address) && /^[^\s@]+@[^\s@]+$/.test(address.trim()) && !isCheck(name);
}

/** Whether a text of the gateway is the answer "name added." to the setting up of that name. */
export function isAddedAnswer(text: string, name: string): boolean {
  return text.trim().toLowerCase() === `${name.toLowerCase()} added.`;
}

/** The person whose shortcut name starts the text, with the rest of the text; null when none does or nothing follows. */
export function shortcutOf(
  text: string,
  people: readonly Pick<MailPerson, "name" | "address">[],
): { person: Pick<MailPerson, "name" | "address">; rest: string } | null {
  const split = /^(\S+)\s+(.+)$/s.exec(text.trim());
  const name = split?.[1];
  const rest = split?.[2]?.trim();
  const person = name === undefined ? undefined : people.find((p) => p.name.toLowerCase() === name.toLowerCase());
  if (person === undefined || rest === undefined || /^(added|removed)\.?$/i.test(rest)) return null;
  return { person, rest };
}

/**
 * The text to send a person so that their mail reaches the station: the gateway wants it from their address,
 * to its mailbox, with the call and a colon starting the subject and `userid:name:` in the body.
 */
export function mailInstructions(person: Pick<MailPerson, "name" | "address">, call: string): string {
  return t("email.people.instructions", {
    call: call.toUpperCase(),
    address: person.address,
    mailbox: GATEWAY_MAILBOX,
    name: person.name,
  });
}

/** The people as stored (a JSON list); anything else is no people. */
export function parsePeople(stored: string | null): MailPerson[] {
  if (stored === null) return [];
  try {
    const value: unknown = JSON.parse(stored);
    if (!Array.isArray(value)) return [];
    return value.flatMap((one: unknown): MailPerson[] => {
      if (typeof one !== "object" || one === null) return [];
      const { name, address, added } = one as Record<string, unknown>;
      return typeof name === "string" && typeof address === "string" && name !== "" && address !== ""
        ? [{ name, address, added: added === true }]
        : [];
    });
  } catch {
    return [];
  }
}

/** How a mail leaves: the Internet connection, or one radio. */
export type MailWay = { kind: "internet" } | { kind: "radio"; radio: PageRadio };

/**
 * The way a mail leaves now, as the daemon decides it (`emailrule`): the Internet when it is the choice, or when no
 * radio can send and the Internet carries; else the radio in force. Null when there is none.
 */
export function mailWay(chosen: string, radio: PageRadio | null, sending: number, carries: boolean): MailWay | null {
  if (chosen === INTERNET_CHOICE || (sending === 0 && carries)) return { kind: "internet" };
  return radio === null ? null : { kind: "radio", radio };
}
