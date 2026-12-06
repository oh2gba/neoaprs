<script setup lang="ts">
// Internet stations: the stations APRS-IS has within the map's radius (the wash) come to this
// station's map, drawn with a dotted round.
import { arrow } from "@/help/draw";
import { t } from "@/i18n";
import HelpCloud from "@/help/HelpCloud.vue";
import HelpFrame from "@/help/HelpFrame.vue";
import HelpMap from "@/help/HelpMap.vue";
import HelpStation from "@/help/HelpStation.vue";

const stations = [
  { code: ">", x: 174, y: 42 },
  { code: "-", x: 226, y: 112 },
];
</script>

<template>
  <HelpFrame name="internet">
    <HelpCloud :x="40" :y="75" />
    <path class="hp-flow" :d="arrow(78, 75, 128, 75)" />
    <HelpMap :x="136" :y="6" :w="136" :h="138">
      <circle class="hp-wash" cx="204" cy="70" r="62" />
      <HelpStation table="/" code="-" :x="204" :y="70" :size="28" :label="t('help.me')" />
      <template v-for="s in stations" :key="s.x">
        <circle class="hp-dim hp-dash" :cx="s.x" :cy="s.y" r="12" />
        <HelpStation table="/" :code="s.code" :x="s.x" :y="s.y" :size="22" />
      </template>
    </HelpMap>
  </HelpFrame>
</template>
