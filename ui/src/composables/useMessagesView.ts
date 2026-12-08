// The Messages tab state: the conversations, whether overheard messages are listed, the group
// compose (`group`, `openGroup`), and the ways to the tab (a card's Message button, the header
// mail, a sent message, a deleted conversation). The chats (lib/chats.ts) count their own unseen
// lines (`addChats`) into the tab's count; `seeing` says whether one is in front of the user. Conversations
// may be cards over the map (`cards`, not on a phone), CHAT_CARDS_MAX at most, each at most once; one that is a
// card is not also open in the tab, and opening it in the tab takes its card off the map.
import { computed, ref, watch, type Ref } from "vue";
import { useViewing, type Panel } from "@/composables/usePanel";
import { usePersistedFlag, usePersistedText } from "@/composables/usePersisted";
import { useViewport } from "@/composables/useViewport";
import { pageVisible } from "@/composables/useVisible";
import { useConversations } from "@/composables/useConversations";
import { normalizeCall } from "@/lib/calls";
import { cqRadio, isChat } from "@/lib/chats";
import { isGateway, threadOf } from "@/lib/messages";
import { addable } from "@/lib/recipients";
import type { Command, MessageRow } from "@/protocol/protocol";

/** A chat and its unseen lines. */
interface ChatCount {
  id: string;
  unread: number;
}

/** The most conversations that are cards over the map at once; one more takes the place of the oldest. */
const CHAT_CARDS_MAX = 6;

/** A conversation that is a card over the map, and its slot (0 to CHAT_CARDS_MAX - 1), which keeps its place and
 * size (ChatCard.vue). */
export interface ChatCardOpen {
  id: string;
  slot: number;
}

/** The cards as stored, oldest first: `slot=id` each, a space between; a bare id (one card, as stored before there
 * could be several) is slot 0. */
export function readChatCards(text: string): ChatCardOpen[] {
  const cards: ChatCardOpen[] = [];
  for (const word of text.split(" ")) {
    const found = /^(\d+)=(.+)$/.exec(word);
    const [slot, id] = found ? [Number(found[1]), found[2] ?? ""] : [0, word];
    if (id === "" || slot >= CHAT_CARDS_MAX || cards.some((card) => card.id === id || card.slot === slot)) continue;
    cards.push({ id, slot });
  }
  return cards;
}

const writeChatCards = (cards: readonly ChatCardOpen[]): string =>
  cards.map((card) => `${card.slot}=${card.id}`).join(" ");

/** The conversations that are cards over the map, which are then not open in the tab (`selected`). */
function useChatCards(selected: Ref<string | null>) {
  const stored = usePersistedText("chatcard", "", 400);
  const cards = computed<readonly ChatCardOpen[]>({
    get: () => readChatCards(stored.value),
    set: (list) => (stored.value = writeChatCards(list)),
  });
  const { size } = useViewport();
  const cardsAllowed = computed(() => size.value !== "phone");
  const cardsShown = computed(() => (cardsAllowed.value ? cards.value : []));
  const visible = pageVisible();
  /** Take off the map the cards of the conversations `gone` names. */
  function leaveCards(gone: (id: string) => boolean): void {
    if (cards.value.some((card) => gone(card.id))) cards.value = cards.value.filter((card) => !gone(card.id));
  }
  watch(selected, (call) => {
    if (call !== null) leaveCards((id) => id === call);
  });
  /** Take the card of `id` off the map, or every card without one; whether one was shown. */
  function closeCard(id?: string): boolean {
    const was = cardsShown.value.some((card) => id === undefined || card.id === id);
    leaveCards((one) => id === undefined || one === id);
    return was;
  }
  /** Make the conversation a card over the map, in the first free slot; past CHAT_CARDS_MAX the oldest goes. */
  function openCard(id: string): void {
    if (selected.value === id) selected.value = null;
    if (cards.value.some((card) => card.id === id)) return;
    const kept = cards.value.slice(-(CHAT_CARDS_MAX - 1));
    const slot = [...Array(CHAT_CARDS_MAX).keys()].find((n) => !kept.some((card) => card.slot === n)) ?? 0;
    cards.value = [...kept, { id, slot }];
  }
  const onCard = (id: string): boolean => visible.value && cardsShown.value.some((card) => card.id === id);
  return { cards, cardsAllowed, cardsShown, closeCard, openCard, onCard, leaveCards };
}

/** What is deleted or gone leaves the views that show it (`views`: the tab's open conversation, the cards). */
function useDeletes(
  messages: ReadonlyMap<string, MessageRow>,
  send: (command: Command) => boolean,
  views: readonly ((gone: (id: string) => boolean) => void)[],
) {
  function leave(gone: (id: string) => boolean): void {
    for (const view of views) view(gone);
  }

  function deleteConversation(call: string): void {
    if (send({ cmd: "conversation_delete", call })) leave((id) => id === call);
  }

  /** Delete an overheard pair's lines, both ways. */
  function deleteOverheard(from: string, to: string): void {
    const ways = new Set(threadOf(messages.values(), `${from}>${to}`).map((row) => `${row.from_call}>${row.to_call}`));
    let sent = false;
    for (const way of ways) {
      const [sender = "", addressee = ""] = way.split(">");
      sent = send({ cmd: "overheard_delete", from_call: sender, to_call: addressee }) || sent;
    }
    if (sent) leave((id) => id === `${from}>${to}`);
  }

  /** Leave a CQ chat whose radio no longer sends (not in `live`): it is open in the tab, or a card, no more. */
  function leaveGoneCq(live: readonly string[]): void {
    leave((id) => cqRadio(id) !== null && !live.includes(id));
  }

  /** Delete every conversation, the overheard ones too, and empty the CQ chats. */
  function deleteAll(): void {
    if (send({ cmd: "messages_delete_all" })) leave((id) => !isChat(id));
  }

  /** Leave the chats that are no longer offered (Sked and Neo while contact with the project's server is off). */
  function leaveChats(ids: readonly string[]): void {
    leave((id) => ids.includes(id));
  }

  return { deleteConversation, deleteOverheard, leaveGoneCq, leaveChats, deleteAll };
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
  const chatCard = useChatCards(talk.selected);
  /** Whether the conversation is in front of the user: open in the tab with the tab in front, or a card. */
  const isSeeing = (id: string): boolean => (viewing.value && talk.selected.value === id) || chatCard.onCard(id);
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

  const leaveTab = (gone: (id: string) => boolean): void => {
    if (talk.selected.value !== null && gone(talk.selected.value)) talk.selected.value = null;
  };
  const deletes = useDeletes(messages, send, [leaveTab, chatCard.leaveCards]);

  /** Empty a radio's CQ chat. */
  function emptyCq(radio: number): void {
    send({ cmd: "group_delete", radio });
  }

  function sendMessage(to: string, text: string, locked = false): void {
    if (send(locked ? { cmd: "send_message", to, text, locked: true } : { cmd: "send_message", to, text }))
      talk.selected.value = to;
  }

  /** Send the same text to several stations, one message each. */
  function sendMessages(to: readonly string[], text: string): void {
    for (const call of to) send({ cmd: "send_message", to: call, text });
  }

  return {
    ...talk,
    unread,
    addChats,
    ...chatCard,
    isSeeing,
    seeing,
    group,
    openGroup,
    showOverheard,
    writeTo,
    openMessages,
    ...deletes,
    emptyCq,
    sendMessage,
    sendMessages,
  };
}
