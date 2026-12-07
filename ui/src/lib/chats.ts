// The chats of the Messages tab, apart from the conversations with one station: a CQ chat for each
// radio that can send (pinned on top), and the Internet conversations fixed at the foot of the list
// under a separator line. A chat is named in `selected` like a conversation: `CQ:<radio id>` (no
// call has a colon) or its own lower-case word (no call is lower case).

/** The Internet chat of NeoAPRS's stations (topics `chat` and `chat_lines`). */
export const SKED = "sked";

/** Neo, the help and feedback conversation (topic `neo`). */
export const NEO = "neo";

/** The id of Neo's name where the page shows it: on its row in the list, or at the head of the conversation
 * when the list is not beside it (only one of them is drawn at a time). Help & feedback flashes the box it is in
 * (On the Internet), as a link to a setting flashes its group. */
export const NEO_NAME_ID = "neo-name";

/** The conversations fixed at the foot of the list, under the separator, in order. */
export const FIXED_BOTTOM: readonly string[] = [SKED, NEO];

const CQ_PREFIX = "CQ:";

/** The addressees of a line to everyone on a radio (neoaprs/bulletin.py GROUP_MESSAGES): its CQ chat's. */
const GROUP_CALLS: readonly string[] = ["ALL", "CQ", "QST"];

/** Whether a message to `call` is a line of a CQ chat. */
export function isGroupCall(call: string): boolean {
  return GROUP_CALLS.includes(call.trim().toUpperCase());
}

/** The CQ chat of a radio. */
export function cqId(radio: number): string {
  return `${CQ_PREFIX}${radio}`;
}

/** The radio of a CQ chat; null for any other conversation. */
export function cqRadio(id: string | null): number | null {
  const digits = id?.startsWith(CQ_PREFIX) ? id.slice(CQ_PREFIX.length) : "";
  const radio = /^\d+$/.test(digits) ? Number(digits) : NaN;
  return Number.isSafeInteger(radio) ? radio : null;
}

/** Whether the conversation is one of the fixed ones at the foot of the list. */
function isFixed(id: string | null): boolean {
  return id !== null && FIXED_BOTTOM.includes(id);
}

/** Whether the conversation is a chat (a CQ chat or a fixed one), not one with a station. */
export function isChat(id: string | null): boolean {
  return isFixed(id) || cqRadio(id) !== null;
}

/** A chat as its row in the list shows it: the name, the radio's where several radios are on, the
 * newest line (null for none) and its unseen lines; `clearable`: it has a bin that empties it. */
export interface ChatEntry {
  id: string;
  name: string;
  radio: string | null;
  last: { at: string; text: string; ours: boolean } | null;
  unread: number;
  clearable: boolean;
}
