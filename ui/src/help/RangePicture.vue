<script setup lang="ts">
// A digipeater's range: inside it (the wash), a car's packet reaches the digipeater, which
// repeats it to another station in its range.
import { CALLS } from "@/help/calls";
import { arrow } from "@/help/draw";
import HelpBox from "@/help/HelpBox.vue";
import HelpFrame from "@/help/HelpFrame.vue";
</script>

<template>
  <HelpFrame name="range">
    <ellipse class="hp-wash" cx="140" cy="75" rx="134" ry="68" />
    <HelpBox table="/" code=">" :x="50" :y="75" :label="CALLS.otherCar" />
    <path class="hp-flow" :d="arrow(74, 75, 116, 75)" />
    <HelpBox table="2" code="#" :x="140" :y="75" :label="CALLS.digipeater" lit />
    <path class="hp-flow" :d="arrow(164, 75, 206, 75)" />
    <HelpBox table="/" code="-" :x="230" :y="75" :label="CALLS.other" />
  </HelpFrame>
</template>
