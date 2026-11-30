<script setup lang="ts">
// The row that makes a gateway: two choices of a radio and Add. Each choice offers the radios that
// form a gateway that is off with the radio of the other (lib/gateways.ts `addChoices`), so a radio
// is never offered with itself or with one it already forms a gateway with. Add is off until two
// radios are chosen; it stands above the gateways, so nothing moves under it when one comes.
import { computed, ref, watch } from "vue";
import { t } from "@/i18n";
import { addChoices, gatewayOf, gatewayOn, type Gateway } from "@/lib/gateways";
import { boxTitle } from "@/lib/settingsradio";
import type { PageRadio, RadioId } from "@/lib/radios";

const props = defineProps<{
  radios: readonly PageRadio[];
  offered: readonly Gateway[];
  values: Readonly<Record<string, string>>;
  error: string;
}>();
const emit = defineEmits<{ add: [gateway: Gateway]; choose: [] }>();

const first = ref<RadioId | null>(null);
const second = ref<RadioId | null>(null);
const firstChoices = computed(() => addChoices(props.radios, props.offered, props.values, second.value));
const secondChoices = computed(() => addChoices(props.radios, props.offered, props.values, first.value));
// a choice that is no longer offered (its gateway came, the radio went) is let go
watch([firstChoices, secondChoices], ([firsts, seconds]) => {
  if (!firsts.some((radio) => radio.id === first.value)) first.value = null;
  if (!seconds.some((radio) => radio.id === second.value)) second.value = null;
});
const chosen = computed(() => {
  const found = gatewayOf(props.offered, first.value, second.value);
  return found === undefined || gatewayOn(found, props.values) ? undefined : found;
});
const idOf = (text: string): RadioId | null => (text === "" ? null : Number(text));

function pick(which: "first" | "second", event: Event): void {
  (which === "first" ? first : second).value = idOf((event.target as HTMLSelectElement).value);
  emit("choose");
}

function add(): void {
  if (chosen.value === undefined) return;
  emit("add", chosen.value);
  first.value = null;
  second.value = null;
}
</script>

<template>
  <div class="field gateway-add" :class="{ invalid: error !== '' }">
    <span id="gateway-add-label" class="field-label">{{ t("digipeater.gateways.add_label") }}</span>
    <div class="field-control" role="group" aria-labelledby="gateway-add-label">
      <select
        id="gateway-add-first"
        class="input"
        :aria-label="t('digipeater.gateways.first')"
        :value="first === null ? '' : String(first)"
        :disabled="firstChoices.length === 0"
        @change="pick('first', $event)"
      >
        <option value="">{{ t("messages.new_radio_none") }}</option>
        <option v-for="radio in firstChoices" :key="radio.id" :value="String(radio.id)">
          {{ boxTitle(radio, true) }}
        </option>
      </select>
      <select
        id="gateway-add-second"
        class="input"
        :aria-label="t('digipeater.gateways.second')"
        :value="second === null ? '' : String(second)"
        :disabled="secondChoices.length === 0"
        @change="pick('second', $event)"
      >
        <option value="">{{ t("messages.new_radio_none") }}</option>
        <option v-for="radio in secondChoices" :key="radio.id" :value="String(radio.id)">
          {{ boxTitle(radio, true) }}
        </option>
      </select>
      <button id="gateway-add" class="btn" type="button" :disabled="chosen === undefined" @click="add">
        {{ t("digipeater.gateways.add") }}
      </button>
    </div>
    <p v-if="error" class="field-error" role="alert">{{ error }}</p>
  </div>
</template>

<style scoped>
.gateway-add .field-control {
  flex-wrap: wrap;
}
/* each choice as wide as a radio's name needs: side by side where there is room, one under the
   other on a phone */
.gateway-add .input {
  flex: 1 1 12em;
  min-width: 0;
}
</style>
