<script setup lang="ts">
// Our digipeater (this station): a station that cannot reach the wide-area digipeater by itself
// asks for WIDE1-1 and is repeated by ours, a fill-in one; the wide-area digipeater takes the
// WIDE2-1 that is left.
import { CALLS } from "@/help/calls";
import { arrow } from "@/help/draw";
import { t } from "@/i18n";
import HelpFrame from "@/help/HelpFrame.vue";
import HelpLabel from "@/help/HelpLabel.vue";
import HelpStation from "@/help/HelpStation.vue";
</script>

<template>
  <HelpFrame name="digipeater">
    <HelpStation table="/" code=">" :x="32" :y="82" :label="CALLS.otherCar" />
    <HelpStation table="/" code="#" :x="140" :y="82" :size="30" :label="t('help.me')" />
    <HelpStation table="2" code="#" :x="248" :y="82" :label="CALLS.digipeater" />
    <path class="hp-flow" :d="arrow(54, 76, 112, 76)" />
    <path class="hp-flow" :d="arrow(164, 76, 222, 76)" />
    <HelpLabel :x="83" :y="68" :text="CALLS.fillIn" />
    <HelpLabel :x="193" :y="68" :text="CALLS.wide" />
    <path class="hp-dim hp-dash" d="M40 62Q140 -4 240 62" />
    <path class="hp-bad" d="M133 23l14 14m0-14l-14 14" />
  </HelpFrame>
</template>
