<script setup lang="ts">
// The access key: typed once on a phone (dots in the field), after which the phone opens the page
// and stays logged in (the tick).
import { arrow } from "@/help/draw";
import HelpFrame from "@/help/HelpFrame.vue";

const dots = [0, 1, 2, 3, 4];
</script>

<template>
  <HelpFrame name="accesskey">
    <rect class="hp-solid" x="24" y="20" width="60" height="110" rx="9" />
    <rect class="hp-map" x="30" y="32" width="48" height="86" rx="3" />
    <rect class="hp-card hp-lit" x="34" y="56" width="40" height="16" rx="4" />
    <circle v-for="i in dots" :key="i" class="hp-fill" :cx="40 + i * 7" cy="64" r="2" />
    <rect class="hp-fill" x="40" y="80" width="28" height="12" rx="4" />
    <path class="hp-flow" :d="arrow(94, 75, 146, 75)" />
    <rect class="hp-solid" x="156" y="20" width="60" height="110" rx="9" />
    <rect class="hp-map" x="162" y="32" width="48" height="86" rx="3" />
    <path class="hp-dim" d="M168 48h36M168 60h28M168 72h36M168 84h20" />
    <path class="hp-ok" d="M228 76l8 8 16-18" />
  </HelpFrame>
</template>
