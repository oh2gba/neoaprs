<script setup lang="ts">
// Our digipeater: a car sends with WIDE1-1 in its path (above the first arrow); this station
// repeats it with its own call marked used in place of WIDE1-1 (under the second arrow), and the
// wide-area digipeater takes it on.
import { CALLS } from "@/help/calls";
import { arrow } from "@/help/draw";
import { t } from "@/i18n";
import HelpBox from "@/help/HelpBox.vue";
import HelpFrame from "@/help/HelpFrame.vue";
import HelpPill from "@/help/HelpPill.vue";
</script>

<template>
  <HelpFrame name="digipeater">
    <HelpPill :x="90" :y="30" :text="`${CALLS.fillIn},${CALLS.wide}`" />
    <HelpBox table="/" code=">" :x="40" :y="75" :label="CALLS.otherCar" />
    <path class="hp-flow" :d="arrow(64, 75, 116, 75)" />
    <HelpBox table="/" code="#" :x="140" :y="75" :label="t('help.me')" lit />
    <path class="hp-flow" :d="arrow(164, 75, 216, 75)" />
    <HelpBox table="2" code="#" :x="240" :y="75" :label="CALLS.digipeater" />
    <HelpPill :x="190" :y="116" :text="`${CALLS.me}*,${CALLS.wide}`" />
  </HelpFrame>
</template>
