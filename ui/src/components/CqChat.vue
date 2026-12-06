<script setup lang="ts">
// The CQ chat of one radio (useCqChats): a head as a conversation's (the back arrow on a narrow page, CQ,
// and the radio's name where several radios can send), the lines heard and sent on that radio to CQ, ALL
// and QST (ChatLog), and the line to write: it goes out once on that radio to CQ by its path, with no ack;
// Send is off while the station is RX only, and while the line has a character a message does not carry, which
// marks the field as in a conversation.
import { computed, onMounted, ref } from "vue";
import ChatLog from "@/components/ChatLog.vue";
import ComposeBar from "@/components/ComposeBar.vue";
import TagMark from "@/components/TagMark.vue";
import { useFieldId } from "@/composables/useFieldId";
import { useSocketOpen } from "@/composables/useInFlight";
import { useReceiveOnly } from "@/composables/useReceiveOnly";
import type { CqLine } from "@/composables/useCqChats";
import { t } from "@/i18n";
import { errorReason } from "@/i18n/errortext";
import { leftTitle, rxOnlyReason } from "@/lib/compose";
import { textRefusal } from "@/lib/recipients";
import { bytes, leftOf, type TextLimit, typedInto } from "@/lib/textlimit";
import { LIMITS } from "@/protocol/lists";

const props = withDefaults(
  defineProps<{
    lines: readonly CqLine[];
    /** the radio's name where several radios can send; null when it is the only one */
    radio: string | null;
    narrow?: boolean;
  }>(),
  { narrow: false },
);
const text = defineModel<string>("text", { required: true });
const emit = defineEmits<{ back: []; send: [text: string] }>();
const socketOpen = useSocketOpen();
const idOf = useFieldId();
const rxOnly = useReceiveOnly();
const root = ref<HTMLElement | null>(null);
const log = ref<InstanceType<typeof ChatLog> | null>(null);
const limit: TextLimit = { max: LIMITS.message.textMax, measure: bytes, kind: "bytes" };
const left = computed(() => leftOf(text.value, limit));
const refused = computed(() => {
  const problem = textRefusal(text.value);
  return problem === null ? "" : errorReason({ cmd: "send_message", key: null, text: "", ...problem });
});
const ready = computed(
  () => socketOpen.value && !rxOnly.value && text.value.trim() !== "" && left.value >= 0 && refused.value === "",
);

function submit(): void {
  if (!ready.value) return;
  emit("send", text.value.trim());
  text.value = "";
  void log.value?.toNewest();
}

onMounted(() => {
  if (props.narrow) root.value?.focus({ preventScroll: true });
});
</script>

<template>
  <section ref="root" class="convo chatconvo cqconvo" tabindex="-1" :aria-label="t('messages.cq_title')">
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
      <h3 class="convo-title named">{{ t("messages.cq_title") }}</h3>
      <p class="convo-what">{{ t("messages.cq_what") }}</p>
      <span v-if="radio !== null" class="convo-radio"
        ><TagMark tone="outline">{{ radio }}</TagMark></span
      >
    </header>
    <ChatLog ref="log" :lines="lines" :label="t('messages.cq_title')" :empty="t('messages.cq_empty')" />
    <ComposeBar
      class="chat-compose"
      :label="t('messages.cq_label')"
      inline
      :left="left"
      :left-max="LIMITS.message.textMax"
      :left-title="leftTitle(left, 'bytes', LIMITS.message.textMax)"
      @submit="submit"
    >
      <label class="sr-only" :for="idOf('cq-text')">{{ t("messages.cq_label") }}</label>
      <input
        :id="idOf('cq-text')"
        :value="text"
        class="input compose-text"
        :class="{ invalid: refused !== '' }"
        :title="refused || undefined"
        type="text"
        autocomplete="off"
        @input="text = typedInto($event, text, limit)"
        @compositionend="text = typedInto($event, text, limit)"
      />
      <template #buttons>
        <button
          type="submit"
          class="btn primary"
          :disabled="!ready"
          :title="!socketOpen ? t('pill.daemon_offline') : rxOnly ? rxOnlyReason() : undefined"
        >
          {{ t("messages.send") }}
        </button>
      </template>
    </ComposeBar>
  </section>
</template>
