<script setup lang="ts">
// The Messages tab, laid out by the tab's own width (MESSAGES_WIDE, lib/layout.ts): wide shows
// the list (ConversationList) and the open conversation (ConversationView) side by side; narrow
// shows one of them, with a back arrow and Esc to the list. A conversation counts as open while
// `selected` is a call, so on a narrow page a visible list means none is open. `group` is the
// compose for one text to several stations (GroupCompose). The chats (lib/chats.ts) are listed with
// the conversations and open in the same place: a CQ chat as CqChat, Sked as ChatBox, Neo as NeoBox; Sked and Neo
// not while contact with the project's server is off (lib/projectserver.ts). Everything the tab does is an event;
// App.vue passes the state in.
import { computed, nextTick, ref } from "vue";
import ChatBox from "@/components/ChatBox.vue";
import CqChat from "@/components/CqChat.vue";
import ConversationList from "@/components/ConversationList.vue";
import ConversationView from "@/components/ConversationView.vue";
import GroupCompose from "@/components/GroupCompose.vue";
import NeoBox from "@/components/NeoBox.vue";
import { t } from "@/i18n";
import { useDaemonContext } from "@/composables/useDaemonContext";
import { useDraft } from "@/composables/useDrafts";
import { useElementWidth } from "@/composables/useElementWidth";
import { useRadios } from "@/composables/useRadios";
import type { CqLine } from "@/composables/useCqChats";
import { FIXED_BOTTOM, NEO, SKED, cqRadio, type ChatEntry } from "@/lib/chats";
import { neoLineText } from "@/lib/neo";
import { helpWay } from "@/lib/projectserver";
import { MESSAGES_WIDE } from "@/lib/layout";
import type { Conversation } from "@/lib/messages";
import type { MessageRow } from "@/protocol/protocol";

const props = withDefaults(
  defineProps<{
    conversations: readonly Conversation[];
    selected: string | null;
    thread: readonly MessageRow[];
    showOverheard: boolean;
    /** the calls of the open group compose; null when none (opened by useMessagesView
     * `openGroup`) */
    group?: readonly string[] | null;
    /** the CQ chats, pinned on top of the list */
    pinned?: readonly ChatEntry[];
    /** the lines of the CQ chat that is open */
    cqLines?: readonly CqLine[];
    /** a conversation may be dragged onto the map as a card */
    cards?: boolean;
    /** overheard messages are there while they are not listed */
    overheardHidden?: boolean;
  }>(),
  { group: null, pinned: () => [], cqLines: () => [], cards: false, overheardHidden: false },
);
const emit = defineEmits<{
  /** a conversation was picked; null: the open one was left (back on a narrow page) */
  select: [call: string | null];
  /** the recipients still in the group compose; null: it was closed */
  "update:group": [calls: string[] | null];
  send: [to: string, text: string, locked: boolean];
  /** one text to several stations: a separate message for each */
  sendMany: [to: string[], text: string];
  retry: [id: number];
  cancel: [id: number];
  deleteMessage: [id: number];
  deleteConversation: [call: string];
  /** every overheard message of the pair: who sent it, who it was for */
  deleteOverheard: [from: string, to: string];
  "update:showOverheard": [show: boolean];
  /** a radio's CQ chat is to be emptied */
  emptyCq: [radio: number];
  /** every conversation is to go, the overheard ones too, and the CQ chats emptied */
  deleteAll: [];
  /** a line to CQ on that radio */
  sendCq: [radio: number, text: string];
  /** a conversation was dragged onto the map */
  toCard: [id: string];
}>();
const { now, stations, call, chat, neo, config } = useDaemonContext();
const radios = useRadios();

/** The row of Sked in the list. */
function skedEntry(): ChatEntry {
  const last = chat.lines.value.at(-1);
  return {
    id: SKED,
    name: t("skeds.chat_title"),
    radio: null,
    last: last === undefined ? null : { at: last.at, text: `${last.call}: ${last.text}`, ours: false },
    unread: chat.unread.value,
    clearable: false,
  };
}
/** The row of Neo in the list. */
function neoEntry(): ChatEntry {
  const last = neo.lines.value.at(-1);
  return {
    id: NEO,
    name: t("messages.neo_title"),
    radio: null,
    last: last === undefined ? null : { at: last.at, text: neoLineText(last), ours: last.sender === "user" },
    unread: neo.unread.value,
    clearable: false,
  };
}
/** The rows of the chats fixed at the foot of the list, by the chat (FIXED_BOTTOM). */
const FIXED_ENTRIES: Record<string, () => ChatEntry> = { [SKED]: skedEntry, [NEO]: neoEntry };
// Sked and Neo only once the settings say contact with the project's server is on
const served = computed(() => helpWay(config.value) === "neo");
const fixed = computed(() => (served.value ? FIXED_BOTTOM.flatMap((id) => FIXED_ENTRIES[id]?.() ?? []) : []));
const openCq = computed(() => cqRadio(props.selected));
const openCqEntry = computed(() => props.pinned.find((entry) => entry.id === props.selected) ?? null);

function clearChat(id: string): void {
  const radio = cqRadio(id);
  if (radio !== null) emit("emptyCq", radio);
}

/** Whether the link of each group recipient's radio is up (each text is a separate message). */
const groupConnected = computed(() =>
  (props.group ?? []).every(
    (call) => (radios.forStation(stations.value.get(call) ?? null) ?? radios.unheard.value)?.connected === true,
  ),
);

const root = ref<HTMLElement | null>(null);
const width = useElementWidth(root);
const wide = computed(() => width.value >= MESSAGES_WIDE);
/** The unsent text of each conversation, by its call: a box keeps its own text when another
 * conversation is opened, and the texts stay while the panel is folded. */
const { drafts, groupDraft } = useDraft("messages", () => ({
  drafts: ref(new Map<string, string>()),
  groupDraft: ref(""),
}));
const draft = computed({
  get: () => (props.selected === null ? "" : (drafts.value.get(props.selected) ?? "")),
  set: (text: string) => {
    if (props.selected !== null) setDraft(props.selected, text);
  },
});

function setDraft(call: string, text: string): void {
  if (text === "") drafts.value.delete(call);
  else drafts.value.set(call, text);
}

/** Whether a conversation or the group compose is shown (on a narrow page: instead of the list). */
const isOpen = computed(() => props.selected !== null || props.group !== null);

/** Leave the conversation (back to the list on a narrow page, Esc on either) and refocus its
 * row. */
async function back(): Promise<void> {
  const was = props.selected;
  if (was === null) return;
  emit("select", null);
  await nextTick();
  [...(root.value?.querySelectorAll<HTMLElement>(".conv") ?? [])]
    .find((row) => row.dataset.call === was)
    ?.focus({ preventScroll: true });
}

/** Esc closes the group compose or leaves the open conversation. Inner Esc handlers go first
 * (they stop propagation), and a text box with text keeps its text; an empty box lets Esc
 * through. */
function onEsc(event: KeyboardEvent): void {
  if (event.defaultPrevented) return;
  if (event.target instanceof HTMLInputElement && event.target.type === "text" && event.target.value !== "") return;
  if (props.group !== null && props.selected === null) emit("update:group", null);
  else if (props.selected !== null) void back();
}

/** A ready-made message to a service: its conversation opens with the start of the text in the
 * box and the cursor at the end. A box that already holds text keeps it. */
async function write(to: string, text: string): Promise<void> {
  emit("update:group", null);
  emit("select", to);
  if (!drafts.value.has(to)) setDraft(to, text);
  await nextTick();
  const box = root.value?.querySelector<HTMLInputElement>("#msg-text");
  box?.focus();
  box?.setSelectionRange(box.value.length, box.value.length);
}

/** A text sent from the group compose goes out and the view closes; no conversation is opened. */
function sent(send: () => void): void {
  send();
  groupDraft.value = "";
  emit("update:group", null);
}
</script>

<template>
  <div ref="root" class="msgpane" :class="wide ? 'wide' : 'narrow'" @keydown.esc="onEsc">
    <ConversationList
      v-if="wide || !isOpen"
      :conversations="conversations"
      :selected="selected"
      :now="now"
      :show-overheard="showOverheard"
      :ours="call"
      :pinned="pinned"
      :fixed="fixed"
      :cards="cards"
      :overheard-hidden="overheardHidden"
      @select="emit('select', $event)"
      @to-card="emit('toCard', $event)"
      @clear-chat="clearChat"
      @delete-all="emit('deleteAll')"
      @update:show-overheard="emit('update:showOverheard', $event)"
      @delete-conversation="emit('deleteConversation', $event)"
      @delete-overheard="(from, to) => emit('deleteOverheard', from, to)"
      @write="write"
    />
    <GroupCompose
      v-if="group !== null && selected === null"
      v-model:text="groupDraft"
      :calls="group"
      :narrow="!wide"
      :connected="groupConnected"
      @update="emit('update:group', $event)"
      @close="emit('update:group', null)"
      @send="(to, text) => sent(() => emit('send', to, text, false))"
      @send-many="(to, text) => sent(() => emit('sendMany', to, text))"
    />
    <ChatBox v-else-if="selected === SKED && served" :narrow="!wide" @back="back" />
    <NeoBox v-else-if="selected === NEO && served" :narrow="!wide" @back="back" />
    <CqChat
      v-else-if="openCq !== null && openCqEntry !== null"
      :key="selected ?? ''"
      v-model:text="draft"
      :lines="cqLines"
      :radio="openCqEntry.radio"
      :narrow="!wide"
      @back="back"
      @send="(text) => openCq !== null && emit('sendCq', openCq, text)"
    />
    <ConversationView
      v-else-if="selected !== null && selected !== SKED && selected !== NEO"
      :key="selected"
      v-model:text="draft"
      :selected="selected"
      :narrow="!wide"
      :thread="thread"
      @back="back"
      @send="(to, text, locked) => emit('send', to, text, locked)"
      @retry="emit('retry', $event)"
      @cancel="emit('cancel', $event)"
      @delete="emit('deleteMessage', $event)"
    />
    <div v-else-if="wide" class="convo-empty">
      <svg
        width="40"
        height="40"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        stroke-width="1.4"
        stroke-linejoin="round"
        aria-hidden="true"
      >
        <path d="M4 5.5h16v10H10l-4.5 3.5V15.5H4z" />
      </svg>
      <p>{{ t("messages.choose") }}</p>
    </div>
  </div>
</template>
