<script setup lang="ts">
// The chat at the bottom of the HF tests tab (useChat, held by the shell): the lines oldest to
// newest in a list of its own height, each with its time, call and text (always as text), and the
// line to write with Send (ComposeBar inline: Enter sends, an IME's Enter is its own). The list
// follows the newest line while the reader is at its end, and stays where the reader scrolled while
// he reads older ones, also across a visit to another tab; Send takes it to the end, where his line
// comes. Nothing but the list's own content grows. The one quiet line above the input is kept, empty
// or not, so that a closed chat moves nothing. Without a call the line is off, as Post of the tests is.
// On a desktop a handle on the chat's upper edge makes the list taller or shorter (useHeightGrip), up
// to the room the tab has less the box `keep` (the past tests, open or folded), which the chat never
// covers: it is shorter while that box needs the room and has its height back when it does not; on a
// phone the list fills what the board leaves. The head marks whether the chat
// reaches the server, both words in one cell so that the head keeps its size. An @ typed at the
// start or after a space offers the calls of the lines (lib/mention.ts) over the lines above.
import { computed, nextTick, ref } from "vue";
import ComposeBar from "@/components/ComposeBar.vue";
import TagMark from "@/components/TagMark.vue";
import { useDaemonContext } from "@/composables/useDaemonContext";
import { useHeightGrip } from "@/composables/useHeightGrip";
import { useSocketOpen } from "@/composables/useInFlight";
import { useToNewest } from "@/composables/useToNewest";
import { useViewport } from "@/composables/useViewport";
import { t } from "@/i18n";
import { chatText } from "@/lib/chat";
import { leftTitle } from "@/lib/compose";
import { dateTimeText, hourMinuteText } from "@/lib/format";
import { confirms } from "@/lib/ime";
import { mentionAt, mentionCalls, putMention, type Mention } from "@/lib/mention";
import { mayPostAs } from "@/lib/skeds";
import { characters, leftOf, type TextLimit, typedInto } from "@/lib/textlimit";
import { LIMITS } from "@/protocol/lists";

const LEAST_REM = 6;
const NATURAL_REM = 9;
const GRIP_KEYS = "Control+Alt+ArrowUp Control+Alt+ArrowDown";

const props = withDefaults(defineProps<{ keep?: HTMLElement | null }>(), { keep: null });
const { chat, call } = useDaemonContext();
const socketOpen = useSocketOpen();
const { size } = useViewport();
const root = ref<HTMLElement | null>(null);
const list = ref<HTMLElement | null>(null);
const field = ref<HTMLInputElement | null>(null);
const limit: TextLimit = { max: LIMITS.chat.textMax, measure: characters, kind: "characters" };
const left = computed(() => leftOf(chat.draft.value, limit));
const state = computed(() => chat.state.value);
const usable = computed(() => mayPostAs(call.value) && state.value !== "off" && state.value !== "closed");
const ready = computed(
  () => usable.value && socketOpen.value && !chat.busy.value && chatText(chat.draft.value) !== "" && left.value >= 0,
);

const toNewest = useToNewest(list, () => chat.lines.value.at(-1)?.id, { keepReading: true });

const sizable = computed(() => size.value !== "phone");
const rem = (): number => parseFloat(getComputedStyle(document.documentElement).fontSize) || 16;
/** The list's height and what the board above it has, which the list may take all of but `keep`,
 * less what the chat runs past the bottom of the tab (a height kept from a larger window). */
function room(): number | null {
  const wrap = root.value?.parentElement;
  const board = wrap?.querySelector<HTMLElement>(".boardpane");
  const lines = list.value?.getBoundingClientRect().height;
  if (!wrap || !root.value || !board || !lines || wrap.clientHeight === 0) return null;
  const style = getComputedStyle(board);
  const free = board.clientHeight - parseFloat(style.paddingTop) - parseFloat(style.paddingBottom);
  const bottom = wrap.getBoundingClientRect().top + wrap.clientTop + wrap.clientHeight;
  const end = root.value.getBoundingClientRect().bottom + parseFloat(getComputedStyle(root.value).marginBottom);
  const kept = props.keep
    ? props.keep.getBoundingClientRect().height + parseFloat(getComputedStyle(props.keep).marginTop)
    : 0;
  return lines + free - kept - Math.max(0, end - bottom);
}
const grip = useHeightGrip(
  list,
  "chatheight",
  LEAST_REM * rem(),
  { el: computed(() => root.value?.parentElement ?? null), measure: room, also: computed(() => props.keep) },
  () => sizable.value,
  "top",
  NATURAL_REM * rem(),
);

const mention = ref<Mention | null>(null);
const active = ref(0);
const offered = computed(() => (mention.value ? mentionCalls(chat.lines.value, mention.value.prefix, call.value) : []));
const listed = computed(() => usable.value && offered.value.length > 0);
const optionId = (index: number): string => `chat-mention-${index}`;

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
  void toNewest();
}
</script>

<template>
  <fieldset ref="root" class="board-section chat" :aria-label="t('skeds.chat_title')">
    <legend class="board-title">
      <span class="chat-head">
        <span>{{ t("skeds.chat_title") }}</span>
        <span
          class="chat-mark"
          role="status"
          :aria-label="
            chat.mark.value ? t(chat.mark.value === 'ok' ? 'skeds.chat_connected' : 'skeds.chat_offline') : undefined
          "
        >
          <TagMark tone="ok" :class="{ unseen: chat.mark.value !== 'ok' }">{{ t("skeds.chat_connected") }}</TagMark>
          <TagMark tone="neutral" :class="{ unseen: chat.mark.value !== 'offline' }">{{
            t("skeds.chat_offline")
          }}</TagMark>
        </span>
      </span>
    </legend>
    <span
      v-if="sizable"
      class="chat-grip"
      role="separator"
      tabindex="0"
      aria-orientation="horizontal"
      :aria-label="t('skeds.chat_grip')"
      :aria-keyshortcuts="GRIP_KEYS"
      :aria-valuenow="grip.share.value"
      v-on="grip.handle"
      @pointerdown="grip.down"
      @keydown="grip.keydown"
    />
    <ol ref="list" class="chat-lines" tabindex="0" :aria-label="t('skeds.chat_title')" :style="grip.style.value">
      <li v-if="chat.lines.value.length === 0 && (state === 'ok' || state === 'closed')" class="empty">
        {{ t("skeds.chat_empty") }}
      </li>
      <li v-for="line in chat.lines.value" :key="line.id" class="chat-line" :class="{ ours: line.ours }">
        <time class="chat-at mono" :datetime="line.at" :title="dateTimeText(line.at)">{{
          hourMinuteText(line.at)
        }}</time>
        <span class="chat-call">{{ line.call }}</span>
        <span class="chat-text">{{ line.text }}</span>
      </li>
    </ol>
    <p class="chat-state muted">{{ state === "closed" ? t("skeds.chat_closed") : "" }}</p>
    <ComposeBar
      class="chat-compose"
      :label="t('skeds.chat_label')"
      inline
      :left="left"
      :left-max="LIMITS.chat.textMax"
      :left-title="leftTitle(left, 'characters', LIMITS.chat.textMax)"
      @submit="submit"
    >
      <label class="sr-only" for="chat-text">{{ t("skeds.chat_label") }}</label>
      <div class="chat-field">
        <input
          id="chat-text"
          ref="field"
          :value="chat.draft.value"
          class="input compose-text"
          type="text"
          autocomplete="off"
          role="combobox"
          aria-autocomplete="list"
          aria-controls="chat-mentions"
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
          id="chat-mentions"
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
  </fieldset>
</template>
