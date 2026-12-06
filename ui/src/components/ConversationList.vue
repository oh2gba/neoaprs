<script setup lang="ts">
// The Messages tab's conversation list, in two group boxes. The box Messages has in its legend the
// tab's (i), the count of conversations and at its right end the + that asks for the call and the radio of a new conversation (NewMessageDialog);
// in it the pinned chats (`pinned`, the CQ chat of each radio that can send), a line, the
// conversations newest first, Show overheard, Services folded (MessageServices, closed until opened,
// remembered by this browser) and the foot line with Delete all at its right (pressed twice, as
// Forget all on the Stations tab). The box On the Internet holds the chats fixed at the
// foot (`fixed`: Sked and Neo, lib/chats.ts FIXED_BOTTOM), which stay in sight. Where cards may be
// made (`cards`) a row dragged onto the map is a card there (useDragToMap.ts), and so is one
// clicked or entered with Ctrl, as a station's row on the Stations tab. A row has the name (call,
// overheard pair, chat), age, last text and unseen count. The trash button deletes the whole
// conversation after "sure?" (a chat's empties it; one that cannot be emptied keeps the button's
// room); a single message has no button. Right-click copies the call (CopyMenu).
import { computed, ref } from "vue";
import TwoWords from "@/components/TwoWords.vue";
import TagMark from "@/components/TagMark.vue";
import CopyMenu from "@/components/CopyMenu.vue";
import DisclosureBox from "@/components/DisclosureBox.vue";
import IconButton from "@/components/IconButton.vue";
import InfoTip from "@/components/InfoTip.vue";
import MessageServices from "@/components/MessageServices.vue";
import NewMessageDialog from "@/components/NewMessageDialog.vue";
import { t } from "@/i18n";
import { useCopyMenu } from "@/composables/useCopyMenu";
import { useDragToMap } from "@/composables/useDragToMap";
import { usePersistedFlag } from "@/composables/usePersisted";
import { useSure } from "@/composables/useSure";
import { ageText } from "@/lib/format";
import { shownText } from "@/lib/lock";
import { NEO, NEO_NAME_ID, type ChatEntry } from "@/lib/chats";
import { askedNote, conversationName, isHighlighted, overheardPair, type Conversation } from "@/lib/messages";
import { unreadText } from "@/lib/unread";

const props = withDefaults(
  defineProps<{
    conversations: readonly Conversation[];
    selected: string | null;
    now: number;
    showOverheard: boolean;
    /** our own call, which no conversation is with */
    ours?: string | null;
    pinned?: readonly ChatEntry[];
    fixed?: readonly ChatEntry[];
    /** a row may be dragged onto the map as a card (not on a phone) */
    cards?: boolean;
    /** overheard messages are there while they are not listed: Delete all deletes them too */
    overheardHidden?: boolean;
  }>(),
  { ours: null, pinned: () => [], fixed: () => [], cards: false, overheardHidden: false },
);
const emit = defineEmits<{
  select: [call: string];
  "update:showOverheard": [show: boolean];
  deleteConversation: [call: string];
  /** every overheard message of the pair: who sent it, who it was for */
  deleteOverheard: [from: string, to: string];
  /** a ready-made message to a service (MessageServices): its addressee and the start of its text */
  write: [to: string, text: string];
  /** a chat's lines are deleted; the chat stays */
  clearChat: [id: string];
  /** every conversation goes, the overheard ones too, and the CQ chats are emptied */
  deleteAll: [];
  /** a row was dragged onto the map */
  toCard: [id: string];
}>();
const toMap = useDragToMap(
  (id) => emit("toCard", id),
  () => props.cards,
);
const withKey = (event: MouseEvent | KeyboardEvent): boolean => event.ctrlKey || event.metaKey;
/** A click on a row opens it in the tab; with Ctrl it is a card on the map where cards may be made. */
function choose(event: MouseEvent, id: string): void {
  if (props.cards && withKey(event)) emit("toCard", id);
  else emit("select", id);
}
/** Ctrl+Enter on a row makes its card, without the click that Enter would bring. */
function cardKey(event: KeyboardEvent, id: string): void {
  if (!props.cards || !withKey(event)) return;
  event.preventDefault();
  emit("toCard", id);
}
/** A chat's name, with its radio's where several radios send ("Packet: CQ", as its card's head says). */
const chatName = (chat: ChatEntry): string =>
  chat.radio === null ? chat.name : t("radio.line", { name: chat.radio, line: chat.name });

const sure = useSure<string>();
const sureAll = useSure<"all">();
const anything = computed(
  () => props.conversations.length > 0 || props.overheardHidden || props.pinned.some((chat) => chat.clearable),
);
const deleteAll = (): void => sureAll.press("all", () => emit("deleteAll"));
const servicesOpen = usePersistedFlag("settings.fold.messages-services", ["open", "folded"], false);

/** The + that opened the dialog of a new conversation; null while it is closed. */
const opener = ref<HTMLElement | null>(null);
const adding = ref(false);
function add(event: MouseEvent): void {
  opener.value = event.currentTarget as HTMLElement;
  adding.value = true;
}
function written(call: string): void {
  adding.value = false;
  emit("write", call, "");
}
/** The copy menu of a row: its call, or both calls of an overheard pair. */
const copy = useCopyMenu((row) => {
  const call = row.dataset["call"];
  if (call === undefined) return [];
  return (overheardPair(call) ?? [call]).map((text) => ({ kind: "call" as const, text }));
});

/** The last text on a row: "You: " before ours, or the note for a query we sent. */
function preview(row: Conversation["last"]): string {
  const asked = askedNote(row);
  if (asked !== null) return asked;
  const text = shownText(row);
  return row.direction === "out" ? t("messages.last_out", { text }) : text;
}

/** The last text on a chat's row: "You: " before ours. */
function chatPreview(last: ChatEntry["last"]): string {
  if (last === null) return "";
  return last.ours ? t("messages.last_out", { text: last.text }) : last.text;
}

/** The delete of a row: the conversation, or the overheard pair. */
function remove(call: string): void {
  const pair = overheardPair(call);
  if (pair === null) emit("deleteConversation", call);
  else emit("deleteOverheard", pair[0], pair[1]);
}
</script>

<template>
  <section class="convlist" :aria-label="t('messages.conversations')">
    <fieldset class="convbox convbox-main" aria-labelledby="convbox-main-title">
      <legend class="boxhead convlist-head">
        <span id="convbox-main-title">{{ t("tab.messages") }}</span>
        <InfoTip :label="t('messages.about_label')">
          <span class="info-line">{{ t("messages.about1") }}</span>
          <span class="info-line">{{ t("messages.about2") }}</span>
        </InfoTip>
        <span class="boxcount" :aria-label="t('messages.count', { n: conversations.length })">{{
          conversations.length
        }}</span>
        <IconButton kind="add" class="boxhead-end convlist-add" :label="t('messages.new_label')" @click="add" />
      </legend>
      <ul class="convs">
        <li
          v-for="(c, i) in pinned"
          :key="c.id"
          class="conv-item chat-item"
          :class="{ open: c.id === selected, 'cq-last': i === pinned.length - 1 }"
        >
          <button
            type="button"
            class="conv chatrow"
            :class="{ active: c.id === selected, unread: c.unread > 0, fresh: isHighlighted(c.unread, c.id, selected) }"
            :data-call="c.id"
            :aria-current="c.id === selected"
            @pointerdown="toMap.down($event, c.id, chatName(c))"
            @click="choose($event, c.id)"
            @keydown.enter="cardKey($event, c.id)"
          >
            <span class="conv-call"
              >{{ c.name
              }}<TagMark v-if="c.radio !== null" class="conv-radio" tone="outline">{{ c.radio }}</TagMark></span
            >
            <span class="conv-age muted">{{ c.last === null ? "" : ageText(c.last.at, now) }}</span>
            <span class="conv-text muted">{{ chatPreview(c.last) }}</span>
            <TagMark v-if="c.unread > 0" class="badge" :title="unreadText(c.unread)">{{ c.unread }}</TagMark>
          </button>
          <IconButton
            kind="delete"
            class="conv-delete"
            :class="{ 'conv-delete-off': !c.clearable }"
            :tabindex="c.clearable ? undefined : -1"
            :aria-hidden="!c.clearable || undefined"
            :armed="sure.armed.value === c.id"
            :label="t('messages.clear_chat', { name: chatName(c) })"
            @click="c.clearable && sure.press(c.id, () => emit('clearChat', c.id))"
          />
        </li>
        <li v-for="c in conversations" :key="c.call" class="conv-item" :class="{ open: c.call === selected }">
          <button
            type="button"
            class="conv copysource"
            :class="{
              active: c.call === selected,
              unread: c.unread > 0,
              fresh: isHighlighted(c.unread, c.call, selected),
              heard: c.overheard,
            }"
            :data-call="c.call"
            :aria-current="c.call === selected"
            v-on="copy.on.value"
            @pointerdown="
              toMap.down($event, c.call, conversationName(c.call), () => (copy.close(), copy.on.value.pointercancel()))
            "
            @click="copy.unlessHeld(() => choose($event, c.call))"
            @keydown.enter="cardKey($event, c.call)"
          >
            <span class="conv-call">{{ conversationName(c.call) }}</span>
            <span class="conv-age muted">{{ ageText(c.last.at, now) }}</span>
            <span class="conv-text muted">{{ preview(c.last) }}</span>
            <TagMark v-if="c.unread > 0" class="badge" :title="unreadText(c.unread)">{{ c.unread }}</TagMark>
          </button>
          <IconButton
            kind="delete"
            class="conv-delete"
            :armed="sure.armed.value === c.call"
            :label="
              c.overheard
                ? t('messages.delete_overheard', { name: conversationName(c.call) })
                : t('messages.delete_conversation', { call: c.call })
            "
            @click="sure.press(c.call, () => remove(c.call))"
          />
        </li>
        <li v-if="conversations.length === 0" class="empty">{{ t("messages.none_yet") }}</li>
      </ul>
      <div class="convlist-overheard">
        <label class="check"
          ><input
            type="checkbox"
            :checked="showOverheard"
            @change="emit('update:showOverheard', ($event.target as HTMLInputElement).checked)"
          />
          {{ t("messages.show_overheard") }}</label
        >
        <InfoTip :label="t('messages.overheard_help_label')">{{ t("messages.overheard_help") }}</InfoTip>
      </div>
      <DisclosureBox
        class="convlist-servicesfold"
        :title="t('messages.services')"
        :open="servicesOpen"
        @folded="servicesOpen = $event"
      >
        <MessageServices @write="(to, text) => emit('write', to, text)" />
      </DisclosureBox>
      <div class="foot footbar convs-foot muted">
        <span class="footaction">
          <button
            type="button"
            class="btn deleteall"
            :class="{ danger: sureAll.armed.value !== null }"
            :disabled="!anything"
            @click="deleteAll"
          >
            <TwoWords :second="sureAll.armed.value !== null">
              <template #first>{{ t("messages.delete_all") }}</template>
              <template #second>{{ t("messages.delete_all_sure") }}</template>
            </TwoWords>
          </button>
        </span>
      </div>
    </fieldset>
    <fieldset v-if="fixed.length > 0" class="convbox convbox-internet">
      <legend>{{ t("messages.internet_box") }}</legend>
      <ul class="convs convs-fixed">
        <li v-for="c in fixed" :key="c.id" class="conv-item chat-item" :class="{ open: c.id === selected }">
          <button
            type="button"
            class="conv chatrow"
            :class="{ active: c.id === selected, unread: c.unread > 0, fresh: isHighlighted(c.unread, c.id, selected) }"
            :data-call="c.id"
            :aria-current="c.id === selected"
            @pointerdown="toMap.down($event, c.id, chatName(c))"
            @click="choose($event, c.id)"
            @keydown.enter="cardKey($event, c.id)"
          >
            <span
              :id="c.id === NEO ? NEO_NAME_ID : undefined"
              class="conv-call"
              :class="{ 'attend-self': c.id === NEO }"
              >{{ c.name
              }}<TagMark v-if="c.radio !== null" class="conv-radio" tone="outline">{{ c.radio }}</TagMark></span
            >
            <span class="conv-age muted">{{ c.last === null ? "" : ageText(c.last.at, now) }}</span>
            <span class="conv-text muted">{{ chatPreview(c.last) }}</span>
            <TagMark v-if="c.unread > 0" class="badge" :title="unreadText(c.unread)">{{ c.unread }}</TagMark>
          </button>
          <IconButton
            kind="delete"
            class="conv-delete"
            :class="{ 'conv-delete-off': !c.clearable }"
            :tabindex="c.clearable ? undefined : -1"
            :aria-hidden="!c.clearable || undefined"
            :armed="sure.armed.value === c.id"
            :label="t('messages.clear_chat', { name: chatName(c) })"
            @click="c.clearable && sure.press(c.id, () => emit('clearChat', c.id))"
          />
        </li>
      </ul>
    </fieldset>
    <Teleport v-if="adding" to="body">
      <NewMessageDialog :ours="ours" :opener="opener" @write="written" @close="adding = false" />
    </Teleport>
    <CopyMenu v-if="copy.menu.value" :key="copy.key.value" v-bind="copy.menu.value" @close="copy.close()" />
  </section>
</template>
