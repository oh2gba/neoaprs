<script setup lang="ts">
// The position from a GPS: the GPS gives this station, a car, its position, and the beacons
// follow it along its way on the map.
import { CALLS } from "@/help/calls";
import { arrow } from "@/help/draw";
import { t } from "@/i18n";
import HelpBox from "@/help/HelpBox.vue";
import HelpFrame from "@/help/HelpFrame.vue";
import HelpMap from "@/help/HelpMap.vue";

const track = [
  [212, 108],
  [226, 96],
  [236, 80],
  [248, 66],
  [258, 50],
];
</script>

<template>
  <HelpFrame name="position">
    <HelpBox table="\" code="S" :x="40" :y="75" :label="CALLS.gps" />
    <path class="hp-flow" :d="arrow(64, 75, 116, 75)" />
    <HelpBox table="/" code=">" :x="140" :y="75" :label="t('help.me')" lit />
    <path class="hp-flow" :d="arrow(164, 75, 194, 75)" />
    <HelpMap :x="200" :y="28" :w="72" :h="94">
      <path class="hp-dim hp-dash" d="M212 108Q232 98 236 80T258 50" />
      <circle v-for="p in track" :key="p.join()" class="hp-fill" :cx="p[0]" :cy="p[1]" r="3.5" />
    </HelpMap>
  </HelpFrame>
</template>
