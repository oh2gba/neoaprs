<script setup lang="ts">
// The internet, APRS-IS, as a cloud with its name in it, about 68 by 42 centred on (x, y): a box
// of a picture like a station's.
import { CALLS } from "@/help/calls";
import HelpLabel from "@/help/HelpLabel.vue";

defineProps<{ x: number; y: number }>();
</script>

<template>
  <g>
    <path
      class="hp-card"
      :d="`M${x - 23} ${y + 22}a14 14 0 0 1-2-27 18 18 0 0 1 34-4 15 15 0 0 1 22 13 13 13 0 0 1-2 18z`"
    />
    <HelpLabel :x="x + 4" :y="y + 14" :text="CALLS.aprsIs" />
  </g>
</template>
