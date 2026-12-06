<script setup lang="ts">
// The messages with one station as bubbles, oldest first, ours at the right: text, time and, for
// ours, the mark, the state with Retry or Cancel and the delivery chain (MessageChain); for
// incoming ones the route and SNR; an overheard one says who wrote it. Encrypted messages carry a padlock; unreadable ones and key
// announcements show what they are. A query we sent (no message id) is a small grey line. `peer`
// is null while a new message is being written. A line with the day stands before the first message of
// each day, as in the chats. Retry is off while the radio is not connected
// (`offline`). A message that waits says why in the place of its state (all its texts laid in one
// cell, so the place keeps its width, and not read out at each change), and has Send now beside
// Cancel, its room kept while it is not offered; a press that was sent turns it off for 10 s, and a
// refusal is not shown. Right-click copies the text (CopyMenu).
import { computed, inject, onBeforeUnmount, reactive, ref, watch } from "vue";
import CopyMenu from "@/components/CopyMenu.vue";
import IconButton from "@/components/IconButton.vue";
import LockGlyph from "@/components/LockGlyph.vue";
import MessageChain from "@/components/MessageChain.vue";
import MessageMark from "@/components/MessageMark.vue";
import TagMark from "@/components/TagMark.vue";
import { t } from "@/i18n";
import { useCopyMenu } from "@/composables/useCopyMenu";
import { DAEMON_KEY } from "@/composables/useDaemonContext";
import { useRadios } from "@/composables/useRadios";
import { useCommandInFlight } from "@/composables/useInFlight";
import { useCameOn } from "@/composables/useStationRadio";
import { useSure } from "@/composables/useSure";
import { useToNewest } from "@/composables/useToNewest";
import { clockText, dateTimeText, dayStarts } from "@/lib/format";
import { markOf as sealMarkOf, shownText } from "@/lib/lock";
import { readingText } from "@/lib/signal";
import { routeWords } from "@/lib/routes";
import {
  askedNote,
  canCancel,
  canDelete,
  canRetry,
  offersSendNow,
  radioNow,
  sendNowRefused,
  stateText,
  waitTexts,
  type RadioNow,
} from "@/lib/messages";
import type { MessageRow } from "@/protocol/protocol";

const props = withDefaults(
  defineProps<{
    thread: readonly MessageRow[];
    peer: string | null;
    heardDirect?: ReadonlySet<string>;
    offline?: string;
  }>(),
  {
    heardDirect: () => new Set<string>(),
    offline: undefined,
  },
);
const emit = defineEmits<{ retry: [id: number]; cancel: [id: number]; delete: [id: number] }>();
const sure = useSure<number>();

const log = ref<HTMLElement | null>(null);
const cameOn = useCameOn();
const context = inject(DAEMON_KEY, null);
const radios = useRadios();

/** The radio a message of ours goes on as the page knows it; undefined before the radios are told. */
function radioOf(m: MessageRow): RadioNow | null | undefined {
  if (!radios.told.value) return undefined;
  return radioNow(m.radio_now === null ? null : (radios.byId(m.radio_now) ?? null));
}

/** The state's texts of a message, the one shown first: all of a waiting one, laid in one cell. */
function states(m: MessageRow, radio: RadioNow | null | undefined): string[] {
  const shown = stateText(m, radio);
  return [shown, ...waitTexts(m).filter((text) => text !== shown)];
}

/** How long Send now stays off after a press that was sent: the daemon refuses another as too soon. */
const PRESS_REST_MS = 10_000;
const pressed = reactive(new Set<number>());
const rests = new Set<ReturnType<typeof setTimeout>>();
function sendNow(id: number): void {
  if (pressed.has(id) || context?.send({ cmd: "message_send_now", id }) !== true) return;
  pressed.add(id);
  const rest = setTimeout(() => {
    pressed.delete(id);
    rests.delete(rest);
  }, PRESS_REST_MS);
  rests.add(rest);
}
onBeforeUnmount(() => rests.forEach(clearTimeout));

/** Retry waits until its message leaves the failed state, so a second press does not ask again. */
const retrying = useCommandInFlight("message_retry", () =>
  props.thread
    .filter(canRetry)
    .map((m) => m.id)
    .join(" "),
);
function retry(id: number): void {
  retrying.run(() => {
    emit("retry", id);
    return true;
  });
}

/** Each message with the note of its query if it is one, its mark (padlock, key), its radio tag
 * where radios are named, and for one of ours that waits its state's texts and Send now. */
const encryption = __ENCRYPTION__;
/** The id of each message that opens a day, with that day: a line before it, as the chats have. */
const days = computed(() => dayStarts(props.thread));
const items = computed(() =>
  props.thread.map((m) => {
    const radio = radioOf(m);
    return {
      m,
      asked: askedNote(m),
      seal: encryption ? sealMarkOf(m) : null,
      on: cameOn(m),
      texts: m.direction === "out" ? states(m, radio) : [],
      waits: canCancel(m),
      now: offersSendNow(m, radio),
      refused: sendNowRefused(m, radio, context?.receiveOnly.value ?? false),
    };
  }),
);

/** What the radio measured of an incoming message ("SNR −3 dB"); null for ours or when it gave
 * none. */
const reading = (m: MessageRow): string | null => (m.direction === "in" ? readingText(m) : null);

// A reader who scrolled up stays where he is; a new message goes to the end only for one at the end.
const toNewest = useToNewest(log, () => props.thread.at(-1)?.id, { keepReading: true });
watch(
  () => props.peer,
  () => void toNewest(),
);
defineExpose({ toNewest });
/** The copy menu of a bubble: its message text and, of one that is not ours, who sent it. */
const copy = useCopyMenu((bubble) => {
  const row = props.thread.find((m) => String(m.id) === bubble.dataset["id"]);
  if (row === undefined) return [];
  const text = { kind: "message", text: row.text } as const;
  return row.direction === "in" ? [text, { kind: "call", text: row.from_call }] : [text];
});
</script>

<template>
  <div
    ref="log"
    class="bubbles"
    role="log"
    :aria-label="peer === null ? t('messages.thread') : t('messages.thread_with', { peer })"
  >
    <p v-if="peer !== null && thread.length === 0" class="empty">{{ t("messages.thread_empty", { peer }) }}</p>
    <template v-for="{ m, asked, seal, on, texts, waits, now, refused } in items" :key="m.id">
      <p v-if="days.has(m.id)" class="chat-day">{{ days.get(m.id) }}</p>
      <p v-if="asked" class="asked muted" data-asked>
        <span>{{ asked }}</span>
        <span :title="dateTimeText(m.at)">{{ clockText(m.at) }}</span>
        <MessageMark v-if="m.state === 'sending'" :row="m" />
      </p>
      <div
        v-else
        class="bubble copysource"
        tabindex="0"
        :class="[m.direction === 'in' ? 'in' : 'out', { queued: m.state === 'queued' }]"
        :data-direction="m.direction"
        :data-id="m.id"
        v-on="copy.on.value"
      >
        <p v-if="m.state === 'overheard'" class="bubble-from">{{ m.from_call }}</p>
        <p class="bubble-text" :class="{ sealed: m.seal !== '' && m.seal !== 'open' }">{{ shownText(m) }}</p>
        <p class="bubble-meta muted">
          <span :title="dateTimeText(m.at)">{{ clockText(m.at) }}</span>
          <LockGlyph v-if="encryption && seal" :kind="seal.kind" :title="seal.title" />
          <MessageMark :row="m" />
          <span
            v-if="m.direction === 'out'"
            class="msg-state twowords"
            :class="`state-${m.state}`"
            :aria-live="waits ? 'off' : undefined"
            ><span
              v-for="(text, i) in texts"
              :key="text"
              :class="{ 'twowords-off': i > 0 }"
              :aria-hidden="i > 0 || undefined"
              >{{ text }}</span
            ></span
          >
          <span v-if="waits" class="msg-acts">
            <button
              type="button"
              class="btn small msg-sendnow"
              :class="{ 'msg-acts-off': !now }"
              :aria-hidden="!now || undefined"
              :tabindex="now ? undefined : -1"
              :disabled="!now || refused || pressed.has(m.id)"
              @click="sendNow(m.id)"
            >
              {{ t("messages.send_now") }}
            </button>
            <button type="button" class="btn small" @click="emit('cancel', m.id)">
              {{ t("messages.cancel") }}
            </button>
          </span>
          <button
            v-if="canRetry(m)"
            type="button"
            class="btn small"
            :disabled="offline !== undefined || retrying.busy.value"
            :title="offline"
            @click="retry(m.id)"
          >
            {{ t("messages.retry") }}
          </button>
          <IconButton
            v-if="canDelete(m)"
            kind="delete"
            class="bubble-delete"
            :armed="sure.armed.value === m.id"
            :label="t('messages.delete')"
            :title="t('messages.delete')"
            @click="sure.press(m.id, () => emit('delete', m.id))"
          />
        </p>
        <MessageChain v-if="m.direction === 'out'" :row="m" :heard-direct="heardDirect" />
        <p v-if="m.route || on || reading(m) !== null" class="bubble-route muted" :title="t('messages.route_title')">
          <TagMark v-if="on" :tone="on.tone" :title="on.title">{{ on.label }}</TagMark>
          {{ routeWords(m.route)
          }}<template v-if="reading(m) !== null"
            ><template v-if="m.route || on"> · </template>{{ reading(m) }}</template
          >
        </p>
      </div>
    </template>
    <CopyMenu v-if="copy.menu.value" :key="copy.key.value" v-bind="copy.menu.value" @close="copy.close()" />
  </div>
</template>
