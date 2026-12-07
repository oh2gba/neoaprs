<script setup lang="ts">
// The row that sends, the same in every tab: what is asked (slot `lead`), the Send on list of the
// radios, the button right after it (default slot) and the counter at the right end (slot `end`).
// The list shows while it has two entries or more (`choices`: lib/sendon.ts); with one radio that
// can send the button stands alone at the list's place. `field`: a row of a form, "Send on" in
// the label column and the rest in the control column; else one line, the label for a screen
// reader only. `error`: the daemon's refusal of a pick, a line under the row. While the value is
// none of the entries (no radio chosen yet, or none of the set is on) a first entry says Choose and
// cannot be picked. The list never gets narrower while it is on the page (its widest width so far is
// its least), so nothing after it moves when an entry comes or goes.
import { computed, onMounted, onUpdated, ref, useId } from "vue";
import { t } from "@/i18n";
import type { SendChoice } from "@/lib/sendon";

const props = defineProps<{
  choices: readonly SendChoice[];
  modelValue: string;
  field?: boolean;
  error?: string;
  id?: string;
}>();
const emit = defineEmits<{ "update:modelValue": [value: string] }>();

const own = useId();
const listId = computed(() => props.id ?? own);
const shown = computed(() => props.choices.length > 1);
/** The value matches no entry: the Choose entry shows it, never chosen. */
const unmatched = computed(() => !props.choices.some((one) => one.value === props.modelValue));
const list = ref<HTMLSelectElement | null>(null);
/** The widest the list has been, in px: its least width from then on. */
const widest = ref(0);
function measure(): void {
  const width = list.value?.getBoundingClientRect().width ?? 0;
  if (width > widest.value) widest.value = width;
}
onMounted(measure);
onUpdated(measure);

function picked(event: Event): void {
  if (event.target instanceof HTMLSelectElement) emit("update:modelValue", event.target.value);
}
</script>

<template>
  <div class="sendon-row" :class="{ field, inline: !field, invalid: (error ?? '') !== '' }">
    <label v-if="field && shown" :for="listId" class="field-label">{{ t("radio.send_on") }}</label>
    <span v-else-if="field" />
    <div class="sendon-act" :class="{ 'field-control': field }">
      <slot name="lead" />
      <span class="sendon-pair">
        <template v-if="shown">
          <label v-if="!field" :for="listId" class="sr-only">{{ t("radio.send_on") }}</label>
          <select
            :id="listId"
            ref="list"
            class="input sendon-list"
            :style="widest > 0 ? { minWidth: `${widest}px` } : undefined"
            :value="modelValue"
            @change="picked"
          >
            <option v-if="unmatched" :value="modelValue" disabled>{{ t("messages.new_radio_none") }}</option>
            <option v-for="one in choices" :key="one.value" :value="one.value">{{ one.name }}</option>
          </select>
        </template>
        <slot />
      </span>
      <slot name="end" />
    </div>
    <p v-if="error" class="field-error sendon-error" role="alert">{{ error }}</p>
  </div>
</template>
