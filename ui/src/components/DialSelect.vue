<script setup lang="ts">
// A dial chosen as the HF tests form and a Mercury radio's PSK Reporter box choose it: Frequency, a
// select of the suggested dials and Other (OTHER_DIAL), whose number is typed in DialNumber under it.
// `choice` is a dial of the list or OTHER_DIAL; `blank` offers an empty choice while it is empty.
import { ref } from "vue";
import { t } from "@/i18n";
import { OTHER_DIAL } from "@/lib/skeds";
import type { SkedFrequency } from "@/protocol/protocol";

withDefaults(
  defineProps<{
    id: string;
    frequencies: readonly SkedFrequency[];
    choice: string;
    disabled?: boolean;
    blank?: boolean;
  }>(),
  { disabled: false, blank: false },
);
const emit = defineEmits<{ choose: [value: string] }>();
/** The row, for a parent that asks for the dials when it comes on show. */
const row = ref<HTMLElement | null>(null);
defineExpose({ row });
</script>

<template>
  <div ref="row" class="field" :class="{ disabled }">
    <label :for="id">{{ t("skeds.frequency") }}</label>
    <div class="field-control">
      <select
        :id="id"
        class="input"
        :value="choice"
        :disabled="disabled"
        @change="emit('choose', ($event.target as HTMLSelectElement).value)"
      >
        <option v-if="blank && choice === ''" value=""></option>
        <option v-for="f in frequencies" :key="f.band" :value="f.dial">{{ `${f.dial} (${f.band})` }}</option>
        <option :value="OTHER_DIAL">{{ t("skeds.frequency_other") }}</option>
      </select>
    </div>
  </div>
</template>
