<script setup lang="ts">
// "Key" in a conversation header, beside Route, while encrypted messages are on: it opens a box
// with the station's key, Send my key and, when the station's key is here, Forget key (pressed
// twice). It closes on Esc, a click outside or the focus moving away. A dot on the button says
// the station's key is here. Send my key is off while the radio is not connected (`offline`). When
// the key is forgotten, the focus that was on Forget key goes to Send my key (else to Key).
import { nextTick, ref, watch } from "vue";
import TwoWords from "@/components/TwoWords.vue";
import { t } from "@/i18n";
import { usePopup } from "@/composables/usePopup";
import { useSure } from "@/composables/useSure";
import { dateTimeText } from "@/lib/format";
import type { StationKey } from "@/protocol/protocol";

const props = withDefaults(defineProps<{ call: string; theirs: StationKey | null; offline?: string }>(), {
  offline: undefined,
});
const emit = defineEmits<{ sendKey: [call: string]; forget: [call: string] }>();

const open = ref(false);
const root = ref<HTMLElement | null>(null);
const button = ref<HTMLButtonElement | null>(null);
const sure = useSure<string>();
const popup = usePopup({ open, root, trigger: button, close: () => (open.value = false), stopEscape: true });
watch(
  () => open.value,
  () => sure.disarm(),
);
const sendButton = ref<HTMLButtonElement | null>(null);
watch(
  () => props.theirs,
  (now, before) => {
    if (now !== null || before === null || !open.value) return;
    void nextTick(() => {
      if (root.value?.contains(document.activeElement)) return;
      (sendButton.value && !sendButton.value.disabled ? sendButton.value : button.value)?.focus();
    });
  },
);
</script>

<template>
  <div ref="root" class="routemenu keymenu" @keydown="popup.onEscape">
    <button
      ref="button"
      type="button"
      class="btn route-button"
      :class="{ changed: theirs !== null }"
      :aria-expanded="open"
      :title="t('lock.button_title', { call })"
      @click="open = !open"
    >
      {{ t("lock.button") }}<span v-if="theirs !== null" class="route-dot" aria-hidden="true"></span>
    </button>
    <div v-if="open" class="route-box keybox">
      <p v-if="theirs === null" class="muted keybox-line">{{ t("lock.none", { call }) }}</p>
      <p v-else class="keybox-line">
        <span class="mono">{{ theirs.fingerprint }}</span>
        <span class="muted">{{ t("lock.heard", { date: dateTimeText(theirs.heard_at) }) }}</span>
      </p>
      <p class="keybox-buttons">
        <button
          ref="sendButton"
          type="button"
          class="btn"
          :disabled="offline !== undefined"
          :title="offline"
          @click="emit('sendKey', call)"
        >
          {{ t("lock.send_key") }}
        </button>
        <button
          v-if="theirs !== null"
          type="button"
          class="btn"
          :class="{ danger: sure.armed.value === call }"
          @click="sure.press(call, () => emit('forget', call))"
        >
          <TwoWords :second="sure.armed.value === call">
            <template #first>{{ t("lock.forget") }}</template>
            <template #second>{{ t("lock.forget_sure") }}</template>
          </TwoWords>
        </button>
      </p>
    </div>
  </div>
</template>
