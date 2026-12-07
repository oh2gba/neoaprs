<script setup lang="ts">
// An alert for a new message: a station's message (Hello) reaches this device, which plays a sound (the
// speaker) and shows a notification (the card).
import { CALLS } from "@/help/calls";
import { arrow, waves } from "@/help/draw";
import HelpBox from "@/help/HelpBox.vue";
import HelpBubble from "@/help/HelpBubble.vue";
import HelpFrame from "@/help/HelpFrame.vue";
</script>

<template>
  <HelpFrame name="notifications">
    <HelpBubble :x="17" :y="24" :w="46" text="Hello" />
    <HelpBox table="/" code=">" :x="40" :y="75" :label="CALLS.otherCar" />
    <path class="hp-flow" :d="arrow(64, 75, 114, 75)" />
    <rect class="hp-card hp-lit" x="122" y="45" width="36" height="60" rx="6" />
    <rect class="hp-map" x="126" y="51" width="28" height="48" rx="2" />
    <path class="hp-flow" :d="arrow(166, 64, 196, 46)" />
    <path class="hp-solid" d="M206 34h8l12-11v34l-12-11h-8z" />
    <path class="hp-flow" :d="waves(228, 40, 0, 2, 8, 6)" />
    <path class="hp-flow" :d="arrow(166, 86, 194, 104)" />
    <rect class="hp-card" x="200" y="90" width="72" height="40" rx="6" />
    <path class="hp-dim" d="M208 102h36M208 111h52M208 120h44" />
    <circle class="hp-fill" cx="262" cy="101" r="4" />
  </HelpFrame>
</template>
