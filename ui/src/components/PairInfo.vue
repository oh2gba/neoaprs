<script setup lang="ts">
// The (i) of the Gateway group (the Repeating tab) that opens what the gateway does, with its two
// scenes (PairPicture) between radios `first` and `second`: a packet with the station's call in its
// path crosses to the other radio, one without it stays on its radio. The line of the slow radio's
// limit (every message and ack, a few other packets) is there only when one of the two is an HF or LoRa radio. The (i) is the notes' own button,
// without a hover text.
import { ref } from "vue";
import ExplainDialog from "@/components/ExplainDialog.vue";
import PairPicture from "@/components/PairPicture.vue";
import { t } from "@/i18n";
import { LIMITS } from "@/protocol/lists";

const props = defineProps<{ first: string; second: string; call: string; slow: readonly string[] }>();
const button = ref<HTMLButtonElement | null>(null);
const open = ref(false);
const crossing = (): string[] => [
  t("settings.pair.explain.line1", { call: props.call }),
  t("settings.pair.explain.line2"),
];
</script>

<template>
  <button
    ref="button"
    type="button"
    class="info-toggle"
    :aria-expanded="open"
    :aria-label="t('settings.pair.explain.about')"
    @click="open = true"
    v-text="'i'"
  ></button>
  <Teleport v-if="open" to="body">
    <ExplainDialog :title="t('settings.pair.explain.heading')" :opener="button" @close="open = false">
      <PairPicture :first="first" :second="second" :call="call" />
      <p v-for="line in crossing()" :key="line">{{ line }}</p>
      <PairPicture :first="first" :second="second" :call="call" stopped />
      <p>{{ t("settings.pair.explain.line3", { call }) }}</p>
      <p v-for="radio in slow" :key="radio" class="muted">
        {{ t("settings.pair.explain.slow", { radio, n: LIMITS.pass.slowOtherMax, min: LIMITS.pass.slowWindowMin }) }}
      </p>
    </ExplainDialog>
  </Teleport>
</template>
