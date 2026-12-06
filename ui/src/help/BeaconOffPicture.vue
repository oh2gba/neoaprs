<script setup lang="ts">
// How often the beacon goes out: on this station's time line a beacon (the dot and its waves),
// then the same time (the clock), then the next beacon.
import { arrow, waves } from "@/help/draw";
import { t } from "@/i18n";
import HelpBox from "@/help/HelpBox.vue";
import HelpFrame from "@/help/HelpFrame.vue";

const beacons = [100, 170, 240];
const clocks = [135, 205];
</script>

<template>
  <HelpFrame name="beaconoff">
    <HelpBox table="/" code="-" :x="40" :y="75" :label="t('help.me')" lit />
    <path class="hp-dim" :d="arrow(64, 75, 272, 75)" />
    <template v-for="x in beacons" :key="x">
      <circle class="hp-fill" :cx="x" cy="75" r="5" />
      <path class="hp-flow" :d="waves(x, 75, -90, 2, 9, 6)" />
    </template>
    <template v-for="x in clocks" :key="x">
      <circle class="hp-card" :cx="x" cy="75" r="9" />
      <path :d="`M${x} 69v6l4 3`" />
    </template>
  </HelpFrame>
</template>
