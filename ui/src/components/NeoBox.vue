<script setup lang="ts">
// The conversation Neo of the Messages tab, for questions and feedback (useNeo, held by the shell). A
// head as a conversation's with Download logs at its end, the lines as bubbles (the first one made by the page, with a few examples;
// Neo's at the left under the name of who wrote it (Neo, or the call of the project's owner for one he wrote
// himself), the user's
// at the right with its state where a message's state is: Sent, Queued,
// Working, every word in one cell so that nothing moves as it changes), and the line to write with
// Send (ComposeBar inline). A fixed line of Neo is said in the page's own words, and so is ours past the day's
// lines, and the line that the chat is locked to an earlier installation. The field is off while a line cannot be said. While the server takes lines only from approved
// installations and this one is not, RegisterLine takes the place of the line to write; the line typed stays.
// Right-click copies a line's text (CopyMenu). Its (i) is the pop-up of who answers and what goes with a line.
import { computed, onMounted, ref } from "vue";
import ComposeBar from "@/components/ComposeBar.vue";
import CopyMenu from "@/components/CopyMenu.vue";
import DownloadLogs from "@/components/DownloadLogs.vue";
import RegisterLine from "@/components/RegisterLine.vue";
import TabInfo from "@/components/TabInfo.vue";
import { useCopyMenu } from "@/composables/useCopyMenu";
import { useDaemonContext } from "@/composables/useDaemonContext";
import { useFieldId } from "@/composables/useFieldId";
import { useSocketOpen } from "@/composables/useInFlight";
import { useToNewest } from "@/composables/useToNewest";
import { neoText } from "@/composables/useNeo";
import { NEO_NAME_ID } from "@/lib/chats";
import { t } from "@/i18n";
import { leftTitle } from "@/lib/compose";
import { clockText, dateTimeText } from "@/lib/format";
import { NEO_EXAMPLES, NEO_STATES, neoLineText } from "@/lib/neo";
import { characters, leftOf, type TextLimit, typedInto } from "@/lib/textlimit";
import { LIMITS } from "@/protocol/lists";

const props = withDefaults(defineProps<{ narrow?: boolean }>(), { narrow: false });
const emit = defineEmits<{ back: [] }>();
const { neo } = useDaemonContext();
const socketOpen = useSocketOpen();
const idOf = useFieldId();
const root = ref<HTMLElement | null>(null);
const log = ref<HTMLElement | null>(null);
const limit: TextLimit = { max: LIMITS.neo.textMax, measure: characters, kind: "characters" };
const left = computed(() => leftOf(neo.draft.value, limit));
const ready = computed(
  () => neo.canSay.value && socketOpen.value && !neo.busy.value && neoText(neo.draft.value) !== "" && left.value >= 0,
);
const toNewest = useToNewest(log, () => neo.lines.value.at(-1)?.id, { keepReading: true });

/** The copy menu of a line: its text and, of one the owner wrote himself, his call. */
const copy = useCopyMenu((bubble) => {
  const line = neo.lines.value.find((l) => String(l.id) === bubble.dataset["id"]);
  if (line === undefined) return [];
  const text = { kind: "message", text: neoLineText(line) } as const;
  return line.by ? [text, { kind: "call", text: line.by }] : [text];
});

function typed(event: Event): void {
  neo.draft.value = typedInto(event, neo.draft.value, limit);
}

function submit(): void {
  if (!ready.value) return;
  neo.say();
  void toNewest();
}

onMounted(() => {
  if (props.narrow) root.value?.focus({ preventScroll: true });
});
</script>

<template>
  <section ref="root" class="convo neoconvo" tabindex="-1" :aria-label="t('messages.neo_title')">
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
      <h3 :id="narrow ? NEO_NAME_ID : undefined" class="convo-title named">{{ t("messages.neo_title") }}</h3>
      <TabInfo scene="messages.neo" />
      <p class="convo-what">{{ t("messages.neo_what") }}</p>
      <DownloadLogs />
    </header>
    <div ref="log" class="bubbles" role="log" tabindex="0" :aria-label="t('messages.neo_title')">
      <div class="bubble in neo-first">
        <p class="bubble-from">{{ t("messages.neo_title") }}</p>
        <p class="bubble-text">{{ t("messages.neo_first") }}</p>
        <ul class="neo-examples">
          <li v-for="example in NEO_EXAMPLES" :key="example">{{ t(example) }}</li>
        </ul>
      </div>
      <div
        v-for="line in neo.lines.value"
        :key="line.id"
        class="bubble copysource"
        tabindex="0"
        :class="line.sender === 'user' ? 'out' : 'in'"
        :data-id="line.id"
        v-on="copy.on.value"
      >
        <p v-if="line.sender !== 'user'" class="bubble-from">{{ line.by || t("messages.neo_title") }}</p>
        <p class="bubble-text neo-text">{{ neoLineText(line) }}</p>
        <p class="bubble-meta muted">
          <span :title="dateTimeText(line.at)">{{ clockText(line.at) }}</span>
          <span v-if="line.sender === 'user'" class="msg-state twowords" :class="`state-${line.state}`"
            ><span
              v-for="state in NEO_STATES"
              :key="state"
              :class="{ 'twowords-off': state !== line.state }"
              :aria-hidden="state !== line.state || undefined"
              >{{ t(`messages.neo_state.${state}`) }}</span
            ></span
          >
        </p>
      </div>
      <div v-if="neo.full.value" class="bubble in neo-day">
        <p class="bubble-from">{{ t("messages.neo_title") }}</p>
        <p class="bubble-text">{{ t("messages.neo_day") }}</p>
      </div>
      <div v-if="neo.locked.value" class="bubble in neo-day">
        <p class="bubble-from">{{ t("messages.neo_title") }}</p>
        <p class="bubble-text">{{ t("messages.neo_key") }}</p>
      </div>
    </div>
    <CopyMenu v-if="copy.menu.value" :key="copy.key.value" v-bind="copy.menu.value" @close="copy.close()" />
    <RegisterLine v-if="neo.registration.value" :state="neo.registration.value" :label="t('messages.neo_label')" />
    <ComposeBar
      v-else
      class="chat-compose"
      :label="t('messages.neo_label')"
      inline
      :left="left"
      :left-max="LIMITS.neo.textMax"
      :left-title="leftTitle(left, 'characters', LIMITS.neo.textMax)"
      @submit="submit"
    >
      <label class="sr-only" :for="idOf('neo-text')">{{ t("messages.neo_label") }}</label>
      <input
        :id="idOf('neo-text')"
        :value="neo.draft.value"
        class="input compose-text"
        type="text"
        autocomplete="off"
        :disabled="!neo.canSay.value"
        @input="typed"
        @compositionend="typed"
      />
      <template #buttons>
        <button type="submit" class="btn primary" :disabled="!ready">{{ t("messages.neo_send") }}</button>
      </template>
    </ComposeBar>
  </section>
</template>
