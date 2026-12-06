// Hands each message that is new since the page loaded to the alert once (lib/pagealert.ts,
// `scan`): the messages to us, and the lines of the CQ chats, which come as one for the lines of one
// radio that came together. The first state of the topic is the baseline; after a reconnect only
// messages above the highest id seen alert.
import { computed, watch, type Ref } from "vue";
import { scan } from "@/lib/pagealert";
import type { ChatFreshMessage, MessageRow } from "@/protocol/protocol";

/** The lines of one radio's CQ chat that came together, as the notification tells them. */
function told(lines: readonly MessageRow[]): ChatFreshMessage {
  const last = lines[lines.length - 1];
  return { type: "chat_fresh", count: lines.length, id: last.id, call: last.from_call, text: last.text };
}

export function usePageAlerts(
  messages: ReadonlyMap<string, MessageRow>,
  loaded: Ref<boolean>,
  announce: (fresh: MessageRow[]) => void,
  announceCq: (radio: number, fresh: ChatFreshMessage) => void = () => undefined,
): void {
  let mark: number | null = null;
  const rows = computed(() => (loaded.value ? [...messages.values()] : null));
  watch(
    rows,
    (now) => {
      if (now === null) return;
      const found = scan(now, mark);
      mark = found.mark;
      if (found.fresh.length > 0) announce(found.fresh);
      const radios = new Set(found.group.map((row) => row.radio_id));
      for (const radio of radios)
        if (radio !== null) announceCq(radio, told(found.group.filter((row) => row.radio_id === radio)));
    },
    { immediate: true },
  );
}
