<script setup lang="ts">
// An iGate: a car's packet goes by radio to the iGate, which passes it on to the internet, APRS-IS.
import { CALLS } from "@/help/calls";
import { arrow } from "@/help/draw";
import HelpBox from "@/help/HelpBox.vue";
import HelpCloud from "@/help/HelpCloud.vue";
import HelpFrame from "@/help/HelpFrame.vue";
</script>

<template>
  <HelpFrame name="igate">
    <HelpBox table="/" code=">" :x="40" :y="75" :label="CALLS.otherCar" />
    <path class="hp-flow" :d="arrow(64, 75, 116, 75)" />
    <HelpBox table="I" code="&" :x="140" :y="75" :label="CALLS.igate" lit />
    <path class="hp-flow" :d="arrow(164, 75, 198, 75)" />
    <HelpCloud :x="238" :y="75" />
  </HelpFrame>
</template>
