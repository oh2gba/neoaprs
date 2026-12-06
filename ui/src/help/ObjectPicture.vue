<script setup lang="ts">
// An object: this station sends a repeater with its frequency, and it shows on the map of the
// stations near it.
import { CALLS } from "@/help/calls";
import { arrow } from "@/help/draw";
import { t } from "@/i18n";
import HelpBox from "@/help/HelpBox.vue";
import HelpFrame from "@/help/HelpFrame.vue";
import HelpMap from "@/help/HelpMap.vue";
import HelpStation from "@/help/HelpStation.vue";
</script>

<template>
  <HelpFrame name="object">
    <HelpBox table="/" code="-" :x="40" :y="75" :label="t('help.me')" lit />
    <path class="hp-flow" :d="arrow(64, 75, 120, 75)" />
    <HelpMap :x="126" :y="20" :w="146" :h="110">
      <HelpStation table="/" code="r" :x="199" :y="68" :size="28" :label="CALLS.repeater" />
    </HelpMap>
  </HelpFrame>
</template>
