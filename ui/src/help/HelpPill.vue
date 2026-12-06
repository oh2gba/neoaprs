<script setup lang="ts">
// A packet's path (or another code) in a pill, as the gateway's picture shows the path before and
// after: 16 high from y, as wide as its text (6 px a character) and 5 px at each side, centred on x.
import { computed } from "vue";
import HelpLabel from "@/help/HelpLabel.vue";

const props = defineProps<{ x: number; y: number; text: string }>();
const width = computed(() => props.text.length * 6 + 10);
</script>

<template>
  <g>
    <rect class="hp-solid" :x="x - width / 2" :y="y" :width="width" height="16" rx="4" />
    <HelpLabel :x="x" :y="y + 11.5" :text="text" />
  </g>
</template>
