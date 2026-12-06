<script setup lang="ts">
// The caution when Wide is chosen for a radio's digipeater (DigiRadios): one line over the dimmed
// page, with Keep Wide and Back to Fill-in. Focus goes in on open and back to `opener` on close
// (useDialogFocus); Escape or a press beside it leaves the choice as it was (`cancel`).
import { ref, useId } from "vue";
import { useDialogFocus } from "@/composables/useDialogFocus";
import { t } from "@/i18n";
import { openTip } from "@/lib/infotip";

const props = defineProps<{ opener: HTMLElement | null }>();
const emit = defineEmits<{ keep: []; back: []; cancel: [] }>();

const textId = useId();
const dialog = ref<HTMLElement | null>(null);
const keys = useDialogFocus(dialog, () => emit("cancel"), { back: () => props.opener });
openTip.value = null;

function press(event: PointerEvent): void {
  event.stopPropagation();
  if (event.target === event.currentTarget) emit("cancel");
}
</script>

<template>
  <div class="explaindialog-backdrop" @pointerdown="press" @focusin.stop @keydown="keys.onKey">
    <section
      ref="dialog"
      class="explaindialog widecaution"
      role="alertdialog"
      aria-modal="true"
      :aria-labelledby="textId"
      tabindex="-1"
    >
      <p :id="textId">{{ t("digipeater.wide.caution") }}</p>
      <div class="widecaution-foot">
        <button type="button" class="btn widecaution-keep" @click="emit('keep')">
          {{ t("digipeater.wide.keep") }}
        </button>
        <button type="button" class="btn primary widecaution-back" @click="emit('back')">
          {{ t("digipeater.wide.back") }}
        </button>
      </div>
    </section>
  </div>
</template>
