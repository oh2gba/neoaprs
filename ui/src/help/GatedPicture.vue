<script setup lang="ts">
// Internet packets heard by radio: an iGate takes a packet from APRS-IS and puts it on the air,
// where this station's radio hears it.
import { CALLS } from "@/help/calls";
import { arrow } from "@/help/draw";
import { t } from "@/i18n";
import HelpBox from "@/help/HelpBox.vue";
import HelpCloud from "@/help/HelpCloud.vue";
import HelpFrame from "@/help/HelpFrame.vue";
</script>

<template>
  <HelpFrame name="gated">
    <HelpCloud :x="40" :y="75" />
    <path class="hp-flow" :d="arrow(78, 75, 116, 75)" />
    <HelpBox table="I" code="&" :x="140" :y="75" :label="CALLS.igate" />
    <path class="hp-flow" :d="arrow(164, 75, 216, 75)" />
    <HelpBox table="/" code="-" :x="240" :y="75" :label="t('help.me')" lit />
  </HelpFrame>
</template>
