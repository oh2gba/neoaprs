// The Messages tab state: the conversations, whether overheard messages are listed, the group
// compose (`group`, `openGroup`), and the ways to the tab (a card's Message button, the header
// mail, a sent message, a deleted conversation). The chats (lib/chats.ts) count their own unseen
// lines (`addChats`) into the tab's count; `seeing` says whether one is in front of the user.
import { computed, ref, watch, type Ref } from "vue";
import { useViewing, type Panel } from "@/composables/usePanel";
import { usePersistedFlag } from "@/composables/usePersisted";
import { useConversations } from "@/composables/useConversations";
import { normalizeCall } from "@/lib/calls";
import { isChat } from "@/lib/chats";
import { isGateway, threadOf } from "@/lib/messages";
import { addable } from "@/lib/recipients";
import type { Command, MessageRow } from "@/protocol/protocol";

/** A chat and its unseen lines. */
interface ChatCount {
  id: string;
  unread: number;
}

export function useMessagesView(
  messages: ReadonlyMap<string, MessageRow>,
  panel: Panel,
  send: (command: Command) => boolean,
  loaded?: Readonly<Ref<boolean>>,
) {
  const viewing = useViewing(panel, "messages");
  const showOverheard = usePersistedFlag("overheard", ["on", "off"], false);
  const talk = useConversations(messages, viewing, showOverheard, loaded);
  /** The chats that count their own unseen lines, each a list of chats with their counts. */
  const chatSources = ref<(() => readonly ChatCount[])[]>([]);
  const chatCounts = computed(() => chatSources.value.flatMap((source) => source()));
  const unread = computed(() => talk.unread.value + chatCounts.value.reduce((sum, chat) => sum + chat.unread, 0));
  function addChats(source: () => readonly ChatCount[]): void {
    chatSources.value.push(source);
  }
  /** Whether the conversation is in front of the user: open in the tab, the tab in front. */
  const isSeeing = (id: string): boolean => viewing.value && talk.selected.value === id;
  const seeing = (id: string) => computed(() => isSeeing(id));
  /** The calls of the open group compose, null if none; it excludes an open conversation. */
  const group = ref<string[] | null>(null);

  watch(talk.selected, (call) => {
    if (call !== null) group.value = null;
  });

  /**
   * Open the group compose for `calls`. The open conversation is left, and an invalid call, the
   * email gateway or a duplicate is dropped; with none left nothing opens.
   */
  function openGroup(calls: readonly string[]): void {
    const list = calls.reduce<string[]>(
      (kept, call) => (addable(call, kept) ? [...kept, normalizeCall(call)] : kept),
      [],
    );
    if (list.length === 0) return;
    talk.selected.value = null;
    group.value = list;
    panel.show("messages");
  }

  /** Open the Messages tab on that station (the Email tab for the email gateway). */
  function writeTo(call: string): void {
    if (isGateway(call)) {
      panel.show("email");
      return;
    }
    talk.selected.value = call;
    panel.show("messages");
  }

  /** Open the newest conversation with something unseen, else a chat with unseen lines, unless the open one has. */
  function openMessages(): void {
    const counts = new Map([
      ...talk.list.value.map((c) => [c.call, c.unread] as const),
      ...chatCounts.value.map((chat) => [chat.id, chat.unread] as const),
    ]);
    const fresh = [...counts].find(([, count]) => count > 0)?.[0];
    if (fresh !== undefined && (counts.get(talk.selected.value ?? "") ?? 0) === 0) talk.selected.value = fresh;
    panel.show("messages");
  }

  function deleteConversation(call: string): void {
    if (send({ cmd: "conversation_delete", call }) && talk.selected.value === call) talk.selected.value = null;
  }

  /** Delete an overheard pair's lines, both ways. */
  function deleteOverheard(from: string, to: string): void {
    const ways = new Set(threadOf(messages.values(), `${from}>${to}`).map((row) => `${row.from_call}>${row.to_call}`));
    let sent = false;
    for (const way of ways) {
      const [sender = "", addressee = ""] = way.split(">");
      sent = send({ cmd: "overheard_delete", from_call: sender, to_call: addressee }) || sent;
    }
    if (sent && talk.selected.value === `${from}>${to}`) talk.selected.value = null;
  }

  /** Empty a radio's CQ chat. */
  function emptyCq(radio: number): void {
    send({ cmd: "group_delete", radio });
  }

  /** Delete every conversation, the overheard ones too, and empty the CQ chats. */
  function deleteAll(): void {
    if (send({ cmd: "messages_delete_all" }) && !isChat(talk.selected.value)) talk.selected.value = null;
  }

  function sendMessage(to: string, text: string, locked = false): void {
    if (send(locked ? { cmd: "send_message", to, text, locked: true } : { cmd: "send_message", to, text }))
      talk.selected.value = to;
  }

  /** Send the same text to several stations, one message each, and close the group compose. */
  function sendMessages(to: readonly string[], text: string): void {
    for (const call of to) send({ cmd: "send_message", to: call, text });
  }

  return {
    ...talk,
    unread,
    addChats,
    isSeeing,
    seeing,
    group,
    openGroup,
    showOverheard,
    writeTo,
    openMessages,
    deleteConversation,
    deleteOverheard,
    emptyCq,
    deleteAll,
    sendMessage,
    sendMessages,
  };
}
