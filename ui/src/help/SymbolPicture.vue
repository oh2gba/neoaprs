<script setup lang="ts">
// The symbol: the car picked among a few, and the same car on the map of the others, over this
// station's name.
import { arrow } from "@/help/draw";
import { t } from "@/i18n";
import HelpFrame from "@/help/HelpFrame.vue";
import HelpMap from "@/help/HelpMap.vue";
import HelpStation from "@/help/HelpStation.vue";
import HelpSymbol from "@/help/HelpSymbol.vue";

const choices = ["-", ">", "#", "[", "b", "s"].map((code, i) => ({
  code,
  x: 30 + (i % 3) * 39,
  y: 57 + Math.floor(i / 3) * 36,
}));
</script>

<template>
  <HelpFrame name="symbol">
    <rect class="hp-card" x="10" y="39" width="118" height="72" rx="6" />
    <rect class="hp-card hp-lit" x="53" y="41" width="32" height="32" rx="5" />
    <HelpSymbol v-for="c in choices" :key="c.code" table="/" :code="c.code" :x="c.x" :y="c.y" :size="24" />
    <path class="hp-flow" :d="arrow(134, 75, 164, 75)" />
    <HelpMap :x="170" :y="20" :w="102" :h="110">
      <HelpStation table="/" code=">" :x="221" :y="66" :size="28" :label="t('help.me')" />
    </HelpMap>
  </HelpFrame>
</template>
