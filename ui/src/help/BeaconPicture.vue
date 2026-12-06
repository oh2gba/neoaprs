<script setup lang="ts">
// The beacon: this station sends its position every so often (the clock over the arrow) and
// shows on the map of the others.
import { arrow } from "@/help/draw";
import { t } from "@/i18n";
import HelpBox from "@/help/HelpBox.vue";
import HelpFrame from "@/help/HelpFrame.vue";
import HelpMap from "@/help/HelpMap.vue";
import HelpStation from "@/help/HelpStation.vue";
</script>

<template>
  <HelpFrame name="beacon">
    <HelpBox table="/" code=">" :x="40" :y="75" :label="t('help.me')" lit />
    <circle class="hp-card" cx="92" cy="52" r="9" />
    <path d="M92 46v6l4 3" />
    <path class="hp-flow" :d="arrow(64, 75, 120, 75)" />
    <HelpMap :x="126" :y="20" :w="146" :h="110">
      <HelpStation table="/" code=">" :x="199" :y="68" :size="28" :label="t('help.me')" />
    </HelpMap>
  </HelpFrame>
</template>
