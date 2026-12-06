<script setup lang="ts">
// A station in a box, as the gateway's picture draws its radios: the map's symbol in a card
// 40 by 36 centred on (x, y), the call (or this station's name) under it. `lit` marks the one
// the picture is about.
import HelpSymbol from "@/help/HelpSymbol.vue";

withDefaults(defineProps<{ table: string; code: string; x: number; y: number; label?: string; lit?: boolean }>(), {
  label: "",
});
</script>

<template>
  <g>
    <rect class="hp-card" :class="{ 'hp-lit': lit }" :x="x - 20" :y="y - 18" width="40" height="36" rx="6" />
    <HelpSymbol :table="table" :code="code" :x="x" :y="y" :size="24" />
    <text v-if="label" class="hp-label" :x="x" :y="y + 30">{{ label }}</text>
  </g>
</template>
