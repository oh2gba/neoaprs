<script setup lang="ts">
// The Dummy radio: made-up stations (in the dashed frame) that hear this station and answer it.
import { CALLS } from "@/help/calls";
import { arrow } from "@/help/draw";
import { t } from "@/i18n";
import HelpBox from "@/help/HelpBox.vue";
import HelpFrame from "@/help/HelpFrame.vue";
import HelpStation from "@/help/HelpStation.vue";
</script>

<template>
  <HelpFrame name="dummy">
    <rect class="hp-dim hp-dash" x="8" y="20" width="110" height="110" rx="10" />
    <HelpStation table="/" code=">" :x="40" :y="50" :size="22" :label="CALLS.otherCar" />
    <HelpStation table="/" code="-" :x="88" :y="50" :size="22" :label="CALLS.other" />
    <HelpStation table="2" code="#" :x="63" :y="98" :size="22" :label="CALLS.digipeater" />
    <path class="hp-flow" :d="arrow(206, 64, 126, 64)" />
    <path class="hp-flow" :d="arrow(126, 86, 206, 86)" />
    <HelpBox table="/" code="-" :x="232" :y="75" :label="t('help.me')" lit />
  </HelpFrame>
</template>
