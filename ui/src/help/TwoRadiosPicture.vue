<script setup lang="ts">
// A station with two radios: the packet radio reaches a car nearby (the straight arrow), the
// Mercury radio a distant station by the signal that goes up and comes down (the Mercury picture's
// arc under the dashed line).
import { CALLS } from "@/help/calls";
import { arrow } from "@/help/draw";
import { t } from "@/i18n";
import HelpBox from "@/help/HelpBox.vue";
import HelpFrame from "@/help/HelpFrame.vue";
</script>

<template>
  <HelpFrame name="tworadios">
    <path class="hp-dim hp-dash" d="M8 22h264" />
    <HelpBox table="/" code="-" :x="40" :y="100" :label="t('help.me')" lit />
    <path class="hp-flow" :d="arrow(64, 100, 106, 100)" />
    <HelpBox table="/" code=">" :x="132" :y="100" :label="CALLS.otherCar" />
    <path class="hp-flow" d="M48 82Q140 -28 232 82" />
    <path class="hp-flow" :d="arrow(228.2, 77.4, 232, 82, 6)" />
    <HelpBox table="/" code="-" :x="240" :y="100" :label="CALLS.other" />
  </HelpFrame>
</template>
