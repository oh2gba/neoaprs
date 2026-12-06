<script setup lang="ts">
// A conversation of the Messages tab as a card over the map (dragged there from the list): the same view
// as in the tab, Sked as ChatBox, Neo as NeoBox, a CQ chat as CqChat, any other as ConversationView, with its line to
// write. Several may be open, each in a slot of its own (`cardSlot`, useMessagesView.ts). It stands in the row of the
// map's cards, left of those open (`right`), a card of a later slot a little higher and further left, so that
// none lies exactly on another; it moves, sizes and closes as the monitor card does (useFreeDrag.ts,
// useCardSize.ts, its cross, or Esc while the focus is in it), its place and size remembered for its slot. Its
// head names the conversation, so the view's own name is not shown again under it.
import { computed, ref } from "vue";
import CardSizer from "@/components/CardSizer.vue";
import ChatBox from "@/components/ChatBox.vue";
import ConversationView from "@/components/ConversationView.vue";
import CqChat from "@/components/CqChat.vue";
import IconButton from "@/components/IconButton.vue";
import NeoBox from "@/components/NeoBox.vue";
import { SIZE_KEYS, useCardSize } from "@/composables/useCardSize";
import type { CqLine } from "@/composables/useCqChats";
import { provideFieldSuffix } from "@/composables/useFieldId";
import { keepsEsc } from "@/composables/useCardEsc";
import { useFreeDrag } from "@/composables/useFreeDrag";
import { t } from "@/i18n";
import { NEO, SKED, cqRadio } from "@/lib/chats";
import { conversationName } from "@/lib/messages";
import type { MessageRow } from "@/protocol/protocol";

const props = withDefaults(
  defineProps<{
    /** the conversation: a call, an overheard pair, a CQ chat or Sked (lib/chats.ts) */
    id: string;
    /** its messages, for a conversation with a station or a pair */
    thread?: readonly MessageRow[];
    /** its lines and its radio's name (null for the only radio), for a CQ chat */
    cqLines?: readonly CqLine[];
    cqName?: string | null;
    movable?: boolean;
    /** px from the map's right edge while it is not moved: left of the other cards that are open */
    right?: number;
    /** its slot among the conversations' cards: its place, its size and its fields' ids */
    cardSlot?: number;
  }>(),
  { thread: () => [], cqLines: () => [], cqName: null, movable: false, right: 10, cardSlot: 0 },
);
const emit = defineEmits<{
  close: [];
  send: [to: string, text: string, locked: boolean];
  sendCq: [radio: number, text: string];
  retry: [id: number];
  cancel: [id: number];
  delete: [id: number];
}>();
/** How much further left and higher a card of the next slot stands while not moved, px. */
const STEP_PX = 24;
/** The keys and ids of slot 0 are those of the one card there was before. */
const ofSlot = (base: string, sep = ""): string => (props.cardSlot === 0 ? base : `${base}${sep}${props.cardSlot}`);
provideFieldSuffix(ofSlot("-card", "-"));
const root = ref<HTMLElement | null>(null);
const drag = useFreeDrag(root, ofSlot("chatcardplace"), () => props.movable);
/** The least size at which a line, the head and the line to write can be read. */
const LEAST = { width: 300, height: 320 };
const sizing = useCardSize(root, ofSlot("chatcardsize"), LEAST, drag, () => props.movable);
/** Where it stands while not moved: its slot's step left and up from the row's place. */
const unmoved = computed(() =>
  drag.moved.value
    ? {}
    : { right: `${props.right + props.cardSlot * STEP_PX}px`, bottom: `${30 + props.cardSlot * STEP_PX}px` },
);
const radio = computed(() => cqRadio(props.id));
const draft = ref("");
const title = computed(() => {
  if (props.id === SKED) return t("skeds.chat_title");
  if (props.id === NEO) return t("messages.neo_title");
  if (radio.value !== null)
    return props.cqName === null
      ? t("messages.cq_title")
      : t("radio.line", { name: props.cqName, line: t("messages.cq_title") });
  return conversationName(props.id);
});
/** Esc in the card closes this card alone, unless a field with text or an open note takes it. */
function escape(event: KeyboardEvent): void {
  if (event.key !== "Escape" || event.defaultPrevented || keepsEsc(event.target)) return;
  event.preventDefault();
  emit("close");
}
const listeners = {
  ...drag.on,
  keydown: (event: KeyboardEvent) => (drag.on.keydown(event), sizing.keydown(event), escape(event)),
};
</script>

<template>
  <section
    ref="root"
    class="card chatcard"
    :class="{ moved: drag.moved.value, movable, sized: sizing.sized.value }"
    :style="{ ...unmoved, ...drag.style.value, ...sizing.style.value }"
    :aria-keyshortcuts="movable ? SIZE_KEYS : undefined"
    :aria-label="title"
    :data-call="id"
    v-on="listeners"
  >
    <header class="card-head" :title="movable ? t('station.card.size_title') : undefined">
      <div class="card-title">
        <span class="card-call"
          ><strong>{{ title }}</strong></span
        >
      </div>
      <IconButton kind="close" class="card-close" :label="t('iconbutton.close')" @click="emit('close')" />
    </header>
    <div class="card-body">
      <ChatBox v-if="id === SKED" />
      <NeoBox v-else-if="id === NEO" />
      <CqChat
        v-else-if="radio !== null"
        v-model:text="draft"
        :lines="cqLines"
        :radio="null"
        @send="(text) => radio !== null && emit('sendCq', radio, text)"
      />
      <ConversationView
        v-else
        v-model:text="draft"
        :selected="id"
        :narrow="false"
        :thread="thread"
        @send="(to, text, locked) => emit('send', to, text, locked)"
        @retry="emit('retry', $event)"
        @cancel="emit('cancel', $event)"
        @delete="emit('delete', $event)"
      />
    </div>
    <CardSizer :sizing="sizing" />
  </section>
</template>
