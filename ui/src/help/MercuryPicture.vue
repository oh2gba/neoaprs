<script setup lang="ts">
// The Mercury modem: this station's signal goes up to the sky's layer (the dashed line) and comes
// down far away, at a station that has Mercury too.
import { CALLS } from "@/help/calls";
import { arrow } from "@/help/draw";
import { t } from "@/i18n";
import HelpBox from "@/help/HelpBox.vue";
import HelpFrame from "@/help/HelpFrame.vue";
</script>

<template>
  <HelpFrame name="mercury">
    <path class="hp-dim hp-dash" d="M8 22h264" />
    <HelpBox table="/" code="-" :x="40" :y="100" :label="t('help.me')" lit />
    <path class="hp-flow" d="M48 82Q140 -28 232 82" />
    <path class="hp-flow" :d="arrow(228.2, 77.4, 232, 82, 6)" />
    <HelpBox table="/" code="-" :x="240" :y="100" :label="CALLS.other" />
  </HelpFrame>
</template>
