<script setup lang="ts">
// The internet, APRS-IS, as a cloud with its name in it, 68 by 40 centred on (x, y): a box of a
// picture like a station's.
import { CALLS } from "@/help/calls";
import HelpLabel from "@/help/HelpLabel.vue";

defineProps<{ x: number; y: number }>();
</script>

<template>
  <g>
    <path
      class="hp-card"
      :d="`M${x - 24} ${y + 18}A12 12 0 0 1 ${x - 20} ${y - 5}A17 17 0 0 1 ${x + 12} ${y - 10}A16 16 0 0 1 ${x + 24} ${y + 18}Z`"
    />
    <HelpLabel :x="x" :y="y + 8" :text="CALLS.aprsIs" />
  </g>
</template>
