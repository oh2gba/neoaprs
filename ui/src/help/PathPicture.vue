<script setup lang="ts">
// The path: this station sends with WIDE1-1,WIDE2-1 (above the first arrow); the fill-in
// digipeater nearby repeats it with its call marked used (under the second arrow), and the
// wide-area digipeater takes the WIDE2-1 that is left: two hops.
import { CALLS } from "@/help/calls";
import { arrow } from "@/help/draw";
import { t } from "@/i18n";
import HelpBox from "@/help/HelpBox.vue";
import HelpFrame from "@/help/HelpFrame.vue";
import HelpPill from "@/help/HelpPill.vue";
</script>

<template>
  <HelpFrame name="path">
    <HelpPill :x="90" :y="30" :text="`${CALLS.fillIn},${CALLS.wide}`" />
    <HelpBox table="/" code=">" :x="40" :y="75" :label="t('help.me')" lit />
    <path class="hp-flow" :d="arrow(64, 75, 116, 75)" />
    <HelpBox table="1" code="#" :x="140" :y="75" :label="CALLS.nearDigipeater" />
    <path class="hp-flow" :d="arrow(164, 75, 216, 75)" />
    <HelpBox table="2" code="#" :x="240" :y="75" :label="CALLS.digipeater" />
    <HelpPill :x="190" :y="116" :text="`${CALLS.nearDigipeater}*,${CALLS.wide}`" />
  </HelpFrame>
</template>
