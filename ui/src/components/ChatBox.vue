<script setup lang="ts">
// The conversation Sked of the Messages tab: the Internet chat of NeoAPRS's stations (useChat, held
// by the shell). A head as a conversation's (the back arrow on a narrow page, the name, and whether
// the chat reaches the server: a plain word, both words in one cell so that the head keeps its size, which opens
// a dialog that names the server and says where the connection stands), the box Tests of
// the test board (SkedTests, not while the board is off), the lines in the box Chat (ChatLog) and the line to write with Send (ComposeBar inline: Enter sends, an IME's Enter is its
// own). The one quiet line above the input is kept, empty or not, so that a closed chat moves nothing.
// Without a call the line is off. An @ typed at the start or after a space offers the calls of the
// lines (lib/mention.ts) over the lines above. While the server takes lines only from approved installations
// and this one is not, RegisterLine takes the place of the line to write; the line typed stays.
import { computed, nextTick, onMounted, ref } from "vue";
import ChatLog from "@/components/ChatLog.vue";
import ExplainDialog from "@/components/ExplainDialog.vue";
import ComposeBar from "@/components/ComposeBar.vue";
import RegisterLine from "@/components/RegisterLine.vue";
import SkedTests from "@/components/SkedTests.vue";
import { useDaemonContext } from "@/composables/useDaemonContext";
import { useFieldId } from "@/composables/useFieldId";
import { useSocketOpen } from "@/composables/useInFlight";
import { t } from "@/i18n";
import { chatText, mayPostAs } from "@/lib/chat";
import { leftTitle } from "@/lib/compose";
import { PROJECT_URL } from "@/lib/links";
import { confirms } from "@/lib/ime";
import { mentionAt, mentionCalls, putMention, type Mention } from "@/lib/mention";
import { characters, leftOf, type TextLimit, typedInto } from "@/lib/textlimit";
import { LIMITS } from "@/protocol/lists";

const props = withDefaults(defineProps<{ narrow?: boolean }>(), { narrow: false });
const emit = defineEmits<{ back: [] }>();
const { chat, call, skeds } = useDaemonContext();
const socketOpen = useSocketOpen();
const idOf = useFieldId();
const root = ref<HTMLElement | null>(null);
const log = ref<InstanceType<typeof ChatLog> | null>(null);
const field = ref<HTMLInputElement | null>(null);
const limit: TextLimit = { max: LIMITS.chat.textMax, measure: characters, kind: "characters" };
const left = computed(() => leftOf(chat.draft.value, limit));
const state = computed(() => chat.state.value);
/** The word in the head opens a dialog that names the server and says where the connection stands. */
const markButton = ref<HTMLButtonElement | null>(null);
const linkOpen = ref(false);
const linkLine = computed(() => {
  const host = new URL(PROJECT_URL).host;
  if (state.value === "ok") return t("skeds.link_ok", { host });
  if (state.value === "connecting") return t("skeds.link_connecting", { host });
  return t(chat.why.value === "server" ? "skeds.link_server" : "skeds.link_offline", { host });
});
const board = computed(() => skeds.value !== null && skeds.value.state !== "off");
const usable = computed(() => mayPostAs(call.value) && state.value !== "off" && state.value !== "closed");
const ready = computed(
  () => usable.value && socketOpen.value && !chat.busy.value && chatText(chat.draft.value) !== "" && left.value >= 0,
);

const mention = ref<Mention | null>(null);
const active = ref(0);
const offered = computed(() => (mention.value ? mentionCalls(chat.lines.value, mention.value.prefix, call.value) : []));
const listed = computed(() => usable.value && offered.value.length > 0);
const optionId = (index: number): string => idOf(`chat-mention-${index}`);

function look(): void {
  const box = field.value;
  const at = box && box === document.activeElement ? box.selectionStart : null;
  const now = at === null || box?.selectionEnd !== at ? null : mentionAt(chat.draft.value, at);
  if (now?.start !== mention.value?.start || now?.prefix !== mention.value?.prefix) active.value = 0;
  mention.value = now;
}

function typed(event: Event): void {
  chat.draft.value = typedInto(event, chat.draft.value, limit);
  look();
}

function pick(name: string): void {
  const box = field.value;
  const at = mention.value;
  if (!box || !at) return;
  const caret = box.selectionStart ?? chat.draft.value.length;
  const put = putMention(chat.draft.value, at, caret, name);
  if (characters(put.text) > limit.max) return;
  chat.draft.value = put.text;
  mention.value = null;
  box.focus();
  void nextTick(() => box.setSelectionRange(put.caret, put.caret));
}

/** Up and Down move in the open list, Enter or Tab take the call, Esc closes it; none of them
 * while an IME composes. */
function keydown(event: KeyboardEvent): void {
  if (!confirms(event) || !listed.value || event.altKey || event.ctrlKey || event.metaKey) return;
  const n = offered.value.length;
  if (event.key === "ArrowDown" || event.key === "ArrowUp") {
    event.preventDefault();
    active.value = (active.value + (event.key === "ArrowDown" ? 1 : n - 1)) % n;
  } else if (event.key === "Enter" || (event.key === "Tab" && !event.shiftKey)) {
    event.preventDefault();
    const chosen = offered.value[Math.min(active.value, n - 1)];
    if (chosen) pick(chosen);
  } else if (event.key === "Escape") {
    event.preventDefault();
    event.stopPropagation();
    mention.value = null;
  }
}

function moved(event: KeyboardEvent): void {
  if (event.key !== "ArrowDown" && event.key !== "ArrowUp" && event.key !== "Escape") look();
}

function submit(): void {
  if (!ready.value) return;
  mention.value = null;
  chat.say();
  void log.value?.toNewest();
}

onMounted(() => {
  if (props.narrow) root.value?.focus({ preventScroll: true });
});
</script>

<template>
  <section ref="root" class="convo chatconvo" tabindex="-1" :aria-label="t('skeds.chat_title')">
    <header class="convo-head">
      <button
        v-if="narrow"
        type="button"
        class="convo-back"
        :aria-label="t('messages.back_label')"
        :title="t('messages.back')"
        @click="emit('back')"
      >
        <span aria-hidden="true">‹</span>
      </button>
      <h3 class="convo-title named">{{ t("skeds.chat_title") }}</h3>
      <p class="convo-what">{{ t("skeds.chat_what") }}</p>
      <button
        ref="markButton"
        type="button"
        class="chat-mark"
        :class="{ unseen: chat.mark.value === null }"
        :disabled="chat.mark.value === null"
        :aria-label="chat.mark.value ? t('skeds.link_label') : undefined"
        @click="linkOpen = true"
      >
        <span :class="{ unseen: chat.mark.value !== 'ok' }">{{ t("skeds.chat_connected") }}</span>
        <span :class="{ unseen: chat.mark.value !== 'offline' }">{{ t("skeds.chat_offline") }}</span>
      </button>
      <Teleport v-if="linkOpen" to="body">
        <ExplainDialog :title="t('skeds.chat_title')" :opener="markButton" @close="linkOpen = false">
          <p class="chat-link">{{ linkLine }}</p>
        </ExplainDialog>
      </Teleport>
    </header>
    <SkedTests v-if="board" />
    <fieldset class="chatbox-lines">
      <legend>{{ t("skeds.chat_box") }}</legend>
      <ChatLog
        ref="log"
        :lines="chat.lines.value"
        :label="t('skeds.chat_title')"
        :empty="state === 'ok' || state === 'closed' ? t('skeds.chat_empty') : null"
      />
    </fieldset>
    <p class="chat-state muted">{{ state === "closed" ? t("skeds.chat_closed") : "" }}</p>
    <RegisterLine v-if="chat.registration.value" :state="chat.registration.value" :label="t('skeds.chat_label')" />
    <ComposeBar
      v-else
      class="chat-compose"
      :label="t('skeds.chat_label')"
      inline
      :left="left"
      :left-max="LIMITS.chat.textMax"
      :left-title="leftTitle(left, 'characters', LIMITS.chat.textMax)"
      @submit="submit"
    >
      <label class="sr-only" :for="idOf('chat-text')">{{ t("skeds.chat_label") }}</label>
      <div class="chat-field">
        <input
          :id="idOf('chat-text')"
          ref="field"
          :value="chat.draft.value"
          class="input compose-text"
          type="text"
          autocomplete="off"
          role="combobox"
          aria-autocomplete="list"
          :aria-controls="idOf('chat-mentions')"
          :aria-expanded="listed ? 'true' : 'false'"
          :aria-activedescendant="listed ? optionId(active) : undefined"
          :disabled="!usable"
          @input="typed"
          @compositionend="typed"
          @keydown="keydown"
          @keyup="moved"
          @click="look"
          @blur="mention = null"
        />
        <ul
          v-show="listed"
          :id="idOf('chat-mentions')"
          class="suggestions chat-mentions"
          role="listbox"
          :aria-label="t('skeds.chat_mentions')"
          @mousedown.prevent
        >
          <li
            v-for="(name, index) in offered"
            :id="optionId(index)"
            :key="name"
            class="suggestion-pick mono"
            role="option"
            :aria-selected="index === active ? 'true' : 'false'"
            @click="pick(name)"
          >
            {{ name }}
          </li>
        </ul>
      </div>
      <template #buttons>
        <button type="submit" class="btn primary" :disabled="!ready">{{ t("skeds.chat_send") }}</button>
      </template>
    </ComposeBar>
  </section>
</template>
