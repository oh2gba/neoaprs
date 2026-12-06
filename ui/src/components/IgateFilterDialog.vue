<script setup lang="ts">
// The small window of the APRS-IS filter: one field holding the whole filter. While it is left alone it shows ours
// (`ours`, the circle round the station and the Radius, which follows both), else what was written. Default puts ours
// back. A filter that does not have the shape of the filter language (lib/aprsfilter.ts) gets the one warning line,
// whose room is always there, and can still be saved. Save hands the text on, empty where it is ours; Escape,
// Cancel and a press beside the window close it.
import { computed, ref, useId } from "vue";
import IconButton from "@/components/IconButton.vue";
import { useDialogFocus } from "@/composables/useDialogFocus";
import { t } from "@/i18n";
import { FILTER_MAX, filterIsValid } from "@/lib/aprsfilter";
import { openTip } from "@/lib/infotip";

const props = defineProps<{ opener: HTMLElement | null; written: string; ours: string }>();
const emit = defineEmits<{ save: [text: string]; close: [] }>();

const titleId = useId();
const fieldId = useId();
const dialog = ref<HTMLElement | null>(null);
/** What was typed; null while the field is left alone and shows what is in force. */
const typed = ref<string | null>(props.written === "" ? null : props.written);
const text = computed(() => typed.value ?? props.ours);
const invalid = computed(() => !filterIsValid(text.value));
const keys = useDialogFocus(dialog, () => emit("close"), {
  first: () => dialog.value?.querySelector<HTMLElement>("input") ?? null,
  back: () => props.opener,
});
openTip.value = null;

/** Whatever is typed that is not ours is written; ours (or nothing) stays ours and keeps following. */
const save = (): void => emit("save", text.value.trim() === props.ours ? "" : text.value.trim());

function press(event: PointerEvent): void {
  event.stopPropagation();
  if (event.target === event.currentTarget) emit("close");
}
</script>

<template>
  <div class="explaindialog-backdrop" @pointerdown="press" @focusin.stop @keydown="keys.onKey">
    <section
      ref="dialog"
      class="explaindialog filterdialog"
      role="dialog"
      aria-modal="true"
      :aria-labelledby="titleId"
      tabindex="-1"
    >
      <header class="updatedialog-head">
        <h2 :id="titleId" class="explaindialog-title">{{ t("settings.filter.title") }}</h2>
        <IconButton kind="close" :label="t('settings.help.dialog.cancel')" @click="emit('close')" />
      </header>
      <label :for="fieldId" class="logsdialog-label">{{ t("settings.filter.label") }}</label>
      <input
        :id="fieldId"
        class="input mono"
        :class="{ invalid }"
        type="text"
        spellcheck="false"
        autocomplete="off"
        :maxlength="FILTER_MAX"
        :aria-invalid="invalid"
        :aria-describedby="`${fieldId}-warning`"
        :value="text"
        @input="typed = ($event.target as HTMLInputElement).value"
        @keydown.enter.prevent="save"
      />
      <p :id="`${fieldId}-warning`" class="filterdialog-warning" role="status">
        <span v-if="invalid" class="field-error">{{ t("settings.filter.invalid") }}</span>
      </p>
      <footer class="logsdialog-foot filterdialog-foot">
        <button type="button" class="btn filterdialog-default" @click="typed = null">
          {{ t("settings.filter.default") }}
        </button>
        <button type="button" class="btn primary" @click="save">{{ t("settings.filter.save") }}</button>
        <button type="button" class="btn" @click="emit('close')">{{ t("settings.help.dialog.cancel") }}</button>
      </footer>
    </section>
  </div>
</template>
