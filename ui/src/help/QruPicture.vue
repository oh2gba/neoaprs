<script setup lang="ts">
// Local info (QRU): this station asks (the upper arrow), and a server station nearby answers with
// its objects, a repeater and an event (the lower arrow).
import { CALLS } from "@/help/calls";
import { arrow } from "@/help/draw";
import { t } from "@/i18n";
import HelpBox from "@/help/HelpBox.vue";
import HelpBubble from "@/help/HelpBubble.vue";
import HelpFrame from "@/help/HelpFrame.vue";
import HelpSymbol from "@/help/HelpSymbol.vue";

const objects = [
  { x: 118, code: "r" },
  { x: 162, code: ";" },
];
</script>

<template>
  <HelpFrame name="qru">
    <HelpBox table="/" code=">" :x="40" :y="75" :label="t('help.me')" lit />
    <HelpBubble :x="117" :y="28" :w="46" text="INFO" lit />
    <path class="hp-flow" :d="arrow(64, 64, 212, 64)" />
    <path class="hp-flow" :d="arrow(212, 86, 64, 86)" />
    <template v-for="o in objects" :key="o.x">
      <rect class="hp-card" :x="o.x - 14" y="96" width="28" height="28" rx="6" />
      <HelpSymbol table="/" :code="o.code" :x="o.x" :y="110" :size="22" />
    </template>
    <HelpBox table="/" code="K" :x="236" :y="75" :label="CALLS.server" />
  </HelpFrame>
</template>
