// The CQ chat of each radio that can send: the lines to CQ, ALL and QST heard on that radio or sent on it
// (the rows of the topic `messages` that carry its id), oldest first. A line of another station counts as
// unseen until the chat is in front of the user; the seen mark is the highest id, kept per chat as a
// conversation's is (`read.CQ:<radio>`).
import { computed, watch, type Ref } from "vue";
import { useReadMarks } from "@/composables/useConversations";
import { seenAtStart } from "@/lib/firststart";
import { cqId, isGroupCall, type ChatEntry } from "@/lib/chats";
import type { MessageRow } from "@/protocol/protocol";

/** A radio that has a CQ chat: its id and name. */
export interface CqRadio {
  id: number;
  name: string;
}

/** A line of a CQ chat as ChatLog shows it. */
export interface CqLine {
  id: number;
  at: string;
  call: string;
  text: string;
  ours: boolean;
}

/** The lines of the radio's CQ chat, oldest first. */
export function cqLines(rows: Iterable<MessageRow>, radio: number): CqLine[] {
  return [...rows]
    .filter((row) => row.radio_id === radio && isGroupCall(row.to_call))
    .sort((a, b) => a.id - b.id)
    .map((row) => ({ id: row.id, at: row.at, call: row.from_call, text: row.text, ours: row.direction === "out" }));
}

const newestTheirs = (lines: readonly CqLine[]): number =>
  lines.reduce((most, line) => (!line.ours && line.id > most ? line.id : most), 0);

/**
 * `radios`: those that can send, in box order; `seeing(id)`: the chat is in front of the user; `loaded`: the
 * daemon sent all messages.
 */
export function useCqChats(
  messages: ReadonlyMap<string, MessageRow>,
  radios: Readonly<Ref<readonly CqRadio[]>>,
  seeing: (id: string) => boolean,
  loaded?: Readonly<Ref<boolean>>,
) {
  const marks = useReadMarks();
  const lines = computed(() => new Map(radios.value.map((radio) => [radio.id, cqLines(messages.values(), radio.id)])));
  const linesOf = (radio: number): CqLine[] => lines.value.get(radio) ?? [];
  if (loaded)
    seenAtStart(loaded, () => lines.value.forEach((held, radio) => marks.mark(cqId(radio), newestTheirs(held))));

  const entries = computed<ChatEntry[]>(() =>
    radios.value.map((radio) => {
      const held = linesOf(radio.id);
      const id = cqId(radio.id);
      const seen = marks.readUpTo(id);
      const last = held.at(-1);
      return {
        id,
        name: "CQ",
        radio: radios.value.length > 1 ? radio.name : null,
        last: last === undefined ? null : { at: last.at, text: `${last.call}: ${last.text}`, ours: last.ours },
        unread: held.filter((line) => !line.ours && line.id > seen).length,
        clearable: held.length > 0,
      };
    }),
  );
  const unread = computed(() => entries.value.reduce((sum, entry) => sum + entry.unread, 0));

  watch(
    () => radios.value.map((radio) => [radio.id, seeing(cqId(radio.id)), newestTheirs(linesOf(radio.id))] as const),
    (now) => {
      for (const [radio, shown, newest] of now) if (shown) marks.mark(cqId(radio), newest);
    },
    { immediate: true },
  );

  return { entries, unread, linesOf };
}
