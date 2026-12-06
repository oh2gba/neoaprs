// Messages of the topic `messages`: conversations (one per other station), a thread, unread counts
// and the compose-box rules (the call, the bytes a message may still have).
// Overheard messages (sent to another station) are no conversation of ours; with `showOverheard`
// each pair of stations is listed as one, both ways, named by whichever wrote first. The lines to CQ,
// ALL and QST are the CQ chats' (lib/chats.ts), no conversation.
// The daemon checks all of this again; the page only stops the user sending what it would refuse.
// What a call or a path is lives in lib/calls.ts.
import { t } from "@/i18n";
import { isGroupCall } from "@/lib/chats";
import { normalizeCall, parseStationPath } from "@/lib/calls";
import { dateTimeText } from "@/lib/format";
import { readingText } from "@/lib/signal";
import type { QueryKind } from "@/lib/stations";
import { LIMITS } from "@/protocol/lists";
import type { IgateState, MessageRow, ModemState } from "@/protocol/protocol";

export interface Conversation {
  /** The other station. */
  call: string;
  /** The newest message of the conversation. */
  last: MessageRow;
  count: number;
  /** Messages that came in after the newest one the user has seen (never an overheard one). */
  unread: number;
  /** A pair of other stations, "OH2AAA>OH2BBB" (OH2AAA wrote first), whose messages we only heard. */
  overheard: boolean;
}

/** The APRS email gateway (aprs-is.net/Email.aspx); its messages belong to the Email tab. */
export const EMAIL_GATEWAY = LIMITS.message.gateway;

const encoder = new TextEncoder();

/** Whether the call, as typed, is the email gateway. */
export function isGateway(call: string): boolean {
  return normalizeCall(call) === EMAIL_GATEWAY;
}

/** Whether the call is one of the internet services (`LIMITS.message.services`), exactly. */
export function isInternetService(call: string): boolean {
  return LIMITS.message.services.some((service) => service === call.trim().toUpperCase());
}

/** Whether the Internet connection carries the messages to the internet services: Send what I hear is on and the
 * login is verified. */
export function internetCarries(igate: IgateState | null): boolean {
  return igate !== null && igate.gate && igate.state === "connected";
}

/** The other station of a message: the sender if it came in, else the addressee; "sender>addressee"
 * if overheard. */
export function peerOf(row: MessageRow): string {
  if (row.state === "overheard") return `${row.from_call}>${row.to_call}`;
  return row.direction === "in" ? row.from_call : row.to_call;
}

/** The call to write to from a conversation: the other station, or the sender of an overheard pair.
 */
export function replyTo(call: string): string {
  return call.split(">")[0] ?? call;
}

/** Whether the conversation is of a pair of other stations. */
export function isOverheard(call: string): boolean {
  return call.includes(">");
}

/** The sender and the addressee of an overheard pair ("OH2AAA>OH2BBB"); null for a conversation. */
export function overheardPair(call: string): [string, string] | null {
  const at = call.indexOf(">");
  return at < 0 ? null : [call.slice(0, at), call.slice(at + 1)];
}

/** A conversation as its row and thread name it: the call, or "OH2AAA > OH2BBB" for an overheard
 * pair. */
export function conversationName(call: string): string {
  return call.replaceAll(">", " > ");
}

const QUERY_TEXT: Record<string, QueryKind> = {
  "?APRSP": "position",
  "?APRSS": "status",
  "?APRSD": "heard",
  "?APRST": "trace",
  "?WX?": "weather",
};

/** The note for a row that is a query of ours: a message of ours with no id whose text begins with
 * "?"
 * (no ack is waited for), such as "You asked for its status"; null for any other message.
 * The thread shows such a row as a grey line, not a bubble. */
export function askedNote(row: Pick<MessageRow, "direction" | "msg_id" | "text" | "state">): string | null {
  if (row.direction !== "out" || row.msg_id !== null || row.state === "overheard" || !row.text.startsWith("?"))
    return null;
  const kind = QUERY_TEXT[row.text];
  return kind === undefined ? t("messages.asked.custom", { text: row.text }) : t(`messages.asked.${kind}`);
}

/** Whether the text is printable ASCII only (space to tilde), as everything the daemon sends on the
 * air must be. */
export function isPrintable(text: string): boolean {
  return /^[\x20-\x7e]*$/.test(text);
}

/** How many bytes the text takes in a message (UTF-8). */
export function textBytes(text: string): number {
  return encoder.encode(text).length;
}

/** The markers RFONLY is not put after (neoaprs/route.py `rf_only_path`). */
const NO_GATE = new Set(["NOGATE", LIMITS.path.rfOnly]);

/**
 * The bytes of text a message holds by the path typed, from `room`, what it holds with no path:
 * each address takes `LIMITS.path.hopBytes`, RFONLY (typed last: Radio only) too. Undefined for an empty or invalid path, null
 * for a radio with no frame limit.
 */
export function textByPath(room: number | null, typed: string): number | null | undefined {
  const found = parseStationPath(typed);
  if (found === null || found.setting.kind === "auto") return undefined;
  if (room === null) return null;
  const { setting } = found;
  const calls = setting.kind === "direct" ? [] : setting.calls;
  const addresses = calls.length + (found.rfOnly && !calls.some((call) => NO_GATE.has(call)) ? 1 : 0);
  return room - LIMITS.path.hopBytes * addresses;
}

/** The bytes of text an encrypted message holds where `textMax` characters fit on the radio (neoaprs/cipher.py). */
export function lockedRoom(textMax: number): number {
  const { lockMark, lockedOverhead } = LIMITS.message;
  return Math.max(0, Math.floor(((textMax - lockMark) * 6) / 8) - lockedOverhead);
}

/** How many bytes more the text may have; negative when it is too long. */
export function bytesLeft(text: string): number {
  return LIMITS.message.textMax - textBytes(text);
}

/** The two stations of an overheard message in one order, whichever way it went. */
function pairKey(from: string, to: string): string {
  return from < to ? `${from}>${to}` : `${to}>${from}`;
}

/** The conversations, newest message first; the email gateway's and the CQ chats' lines are not among them.
 * `readUpTo(call)` is the highest message id the user has seen in the conversation. */
export function conversations(
  rows: Iterable<MessageRow>,
  readUpTo: (call: string) => number,
  showOverheard = false,
): Conversation[] {
  const byCall = new Map<string, Conversation & { first: MessageRow }>();
  for (const row of rows) {
    if (row.state === "overheard" && !showOverheard) continue;
    if (isGroupCall(row.to_call)) continue;
    const call = row.state === "overheard" ? pairKey(row.from_call, row.to_call) : peerOf(row);
    if (call === EMAIL_GATEWAY) continue;
    const found = byCall.get(call);
    const unread = isUnread(row, readUpTo(call)) ? 1 : 0;
    if (found === undefined) {
      byCall.set(call, { call, last: row, first: row, count: 1, unread, overheard: row.state === "overheard" });
      continue;
    }
    found.count++;
    found.unread += unread;
    if (isNewer(row, found.last)) found.last = row;
    if (row.id < found.first.id) found.first = row;
  }
  return [...byCall.values()]
    .map(({ first, ...c }) => (c.overheard ? { ...c, call: `${first.from_call}>${first.to_call}` } : c))
    .sort((a, b) => (isNewer(a.last, b.last) ? -1 : 1));
}

/** Whether the message came in after the newest one the user has seen (`readUpTo`, a message id).
 */
function isUnread(row: MessageRow, readUpTo: number): boolean {
  return row.state === "received" && row.id > readUpTo;
}

/** How many messages of the thread came in after the newest one the user has seen. */
export function threadUnread(thread: readonly MessageRow[], readUpTo: number): number {
  return thread.filter((row) => isUnread(row, readUpTo)).length;
}

function isNewer(a: MessageRow, b: MessageRow): boolean {
  return a.at === b.at ? a.id > b.id : a.at > b.at;
}

export function unreadTotal(list: readonly Conversation[]): number {
  return list.reduce((sum, c) => sum + c.unread, 0);
}

/** The messages with one station, oldest first; of an overheard pair, both ways. */
export function threadOf(rows: Iterable<MessageRow>, call: string): MessageRow[] {
  const pair = overheardPair(call);
  const key = pair === null ? null : pairKey(...pair);
  const ofIt =
    key === null
      ? (r: MessageRow) => peerOf(r) === call && !isGroupCall(r.to_call)
      : (r: MessageRow) => r.state === "overheard" && pairKey(r.from_call, r.to_call) === key;
  return [...rows].filter(ofIt).sort((a, b) => a.id - b.id);
}

/** The highest id among the messages sent to us; 0 for none. */
export function newestIncomingId(rows: readonly MessageRow[]): number {
  return rows.reduce((most, r) => (r.state === "received" && r.id > most ? r.id : most), 0);
}

/** The highest id among the messages sent to us, by sender. */
export function newestIncomingByCall(rows: Iterable<MessageRow>): Map<string, number> {
  const newest = new Map<string, number>();
  for (const row of rows) {
    if (row.state !== "received") continue;
    const call = peerOf(row);
    if (row.id > (newest.get(call) ?? 0)) newest.set(call, row.id);
  }
  return newest;
}

/** Which attempt a message being sent is at, of how many it was given: "attempt 3 of 6". */
export function attemptText(row: MessageRow): string {
  return t("messages.attempt", { attempt: row.attempts, max: row.attempts_max });
}

/** Why a failed message of ours failed: its reason if it has one, else that no answer came. */
export function failedText(row: MessageRow): string {
  return row.failure === "too_long_for_radio"
    ? t("messages.state.too_long_for_radio")
    : t("messages.state.failed", { n: row.attempts });
}

/** What the page knows of the radio a message of ours goes on: whether it is connected, keys the
 * radio now and hears the channel busy (its modem's state). */
export interface RadioNow {
  connected: boolean;
  keyed: boolean;
  busy: boolean;
}

/** The radio of a message as `stateText` takes it, from its page radio; null for none. */
export function radioNow(radio: { connected: boolean; row: { modem: ModemState | null } } | null): RadioNow | null {
  if (radio === null) return null;
  return { connected: radio.connected, keyed: radio.row.modem?.keyed ?? false, busy: radio.row.modem?.busy ?? false };
}

/** Why a message being sent waits, where the page knows its radio (`radio`: undefined, not known;
 * null, none): no radio to go on, the radio keyed, the channel busy; null for none of these, and
 * for a message with no attempts left, which waits only for its ack. */
function waitReason(row: MessageRow, radio: RadioNow | null | undefined): string | null {
  if (radio === undefined || row.internet_now === true) return null;
  if (row.attempts > 0 && row.attempts >= row.attempts_max) return null;
  if (radio === null || !radio.connected) return t("messages.state.waiting");
  if (radio.keyed) return t("messages.waits.transmitting");
  if (radio.busy) return t("messages.waits.busy");
  return null;
}

/** The state of a message in words, with its attempts, or why it waits (`radio`, see waitReason).
 * Nothing for a message that came in. */
export function stateText(row: MessageRow, radio?: RadioNow | null): string {
  const n = row.attempts;
  switch (row.state) {
    case "received":
      return "";
    case "overheard":
      return t("messages.state.overheard", { call: row.to_call });
    case "queued":
      return t("messages.state.queued");
    case "sending":
      return (
        waitReason(row, radio) ??
        (n === 0 ? t("messages.state.waiting") : t("messages.state.sending", { attempt: n, max: row.attempts_max }))
      );
    case "acked":
      return t("messages.state.acked", { n });
    case "rejected":
      return t("messages.state.rejected");
    case "failed":
      return failedText(row);
    case "unconfirmed":
      return t("messages.state.unconfirmed", { n });
    case "cancelled":
      return t("messages.state.cancelled", { n });
  }
}

/** Every text the state of a waiting message can say, so that its place is as wide as the longest:
 * none for a message that does not wait. */
export function waitTexts(row: MessageRow): string[] {
  if (!canCancel(row)) return [];
  const max = row.attempts_max;
  return [
    t("messages.state.queued"),
    t("messages.state.waiting"),
    t("messages.waits.busy"),
    t("messages.waits.transmitting"),
    t("messages.state.sending", { attempt: max, max }),
  ];
}

/** Whether Send now is offered for a message: waiting, on a radio (not the Internet connection) that
 * is not keyed now. */
export function offersSendNow(row: MessageRow, radio: RadioNow | null | undefined): boolean {
  return canCancel(row) && row.internet_now !== true && row.radio_now !== null && radio?.keyed !== true;
}

/** Whether a press of Send now would be refused, as far as the page knows: no attempt left, its radio
 * not connected, or the station receives only. */
export function sendNowRefused(row: MessageRow, radio: RadioNow | null | undefined, receiveOnly: boolean): boolean {
  return receiveOnly || row.attempts >= row.attempts_max || radio === null || radio?.connected === false;
}

/** A message of ours that did not get through can be sent again. */
export function canRetry(row: MessageRow): boolean {
  return (
    row.direction === "out" &&
    (row.state === "failed" || row.state === "unconfirmed" || row.state === "rejected" || row.state === "cancelled")
  );
}

/** A message of ours that is no longer being sent and was never acked can be deleted. */
export function canDelete(row: MessageRow): boolean {
  return canRetry(row);
}

/** A message of ours that is being sent, or queued behind one to the same station, can be stopped.
 */
export function canCancel(row: MessageRow): boolean {
  return row.direction === "out" && (row.state === "sending" || row.state === "queued");
}

/** The path a message to the station goes by: its own if it has one (empty is direct), else the
 * beacon's. */
export function effectivePath(
  paths: ReadonlyMap<string, string>,
  fallback: string,
  call: string,
): { text: string; own: boolean } {
  const own = paths.get(normalizeCall(call));
  return own === undefined ? { text: fallback, own: false } : { text: own, own: true };
}

type MarkKind = "clock" | "check" | "hollow" | "cross" | "dash";

interface Mark {
  kind: MarkKind;
  /** What hovering over the mark says. */
  title: string;
}

/** The small mark on a message of ours: a clock while sending or queued, a check once acked, a
 * hollow
 * check when the attempts ran out with no ack expected, a cross when it failed or was rejected, a
 * dash
 * when cancelled. The title of a settled one adds the SNR the radio measured. None for a message
 * that came in or was overheard. */
export function markOf(row: MessageRow): Mark | null {
  const mark = markWithoutSignal(row);
  const signal = mark === null ? null : readingText(row);
  return mark === null || signal === null
    ? mark
    : { ...mark, title: t("messages.mark.with_signal", { mark: mark.title, signal }) };
}

/** The mark as `markOf` says it, with the SNR of the returned ack added to the title (null until
 * then). */
function markWithoutSignal(row: MessageRow): Mark | null {
  if (row.direction !== "out") return null;
  switch (row.state) {
    case "queued":
      return { kind: "clock", title: t("messages.state.queued") };
    case "sending":
      return { kind: "clock", title: row.attempts === 0 ? t("messages.state.waiting") : attemptText(row) };
    case "acked":
      return {
        kind: "check",
        title:
          row.acked_at === null
            ? t("messages.mark.acked")
            : t("messages.mark.acked_at", { time: dateTimeText(row.acked_at) }),
      };
    case "rejected":
    case "failed":
      return {
        kind: "cross",
        title: row.state === "failed" ? t("messages.mark.failed") : t("messages.state.rejected"),
      };
    case "unconfirmed":
      return { kind: "hollow", title: t("messages.mark.no_ack_expected") };
    case "cancelled":
      return { kind: "dash", title: t("messages.mark.cancelled") };
    default:
      return null;
  }
}

/** Whether the conversation has unseen messages and is not the one that is open. */
export function isHighlighted(unread: number, call: string, open: string | null): boolean {
  return unread > 0 && call !== open;
}
