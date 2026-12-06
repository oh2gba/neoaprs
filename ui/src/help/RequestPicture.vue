<script setup lang="ts">
// "Send only when asked": a station asks for local info (the upper arrow), and this station answers
// with its object, a repeater (the lower arrow).
import { CALLS } from "@/help/calls";
import { arrow } from "@/help/draw";
import { t } from "@/i18n";
import HelpBox from "@/help/HelpBox.vue";
import HelpBubble from "@/help/HelpBubble.vue";
import HelpFrame from "@/help/HelpFrame.vue";
import HelpStation from "@/help/HelpStation.vue";
</script>

<template>
  <HelpFrame name="request">
    <HelpBox table="/" code=">" :x="40" :y="75" :label="CALLS.otherCar" />
    <HelpBubble :x="117" :y="34" :w="46" text="INFO" />
    <path class="hp-flow" :d="arrow(64, 64, 212, 64)" />
    <path class="hp-flow" :d="arrow(212, 86, 64, 86)" />
    <rect class="hp-card hp-lit" x="126" y="96" width="28" height="28" rx="6" />
    <HelpStation table="/" code="r" :x="140" :y="110" :size="22" />
    <HelpBox table="/" code="-" :x="236" :y="75" :label="t('help.me')" lit />
  </HelpFrame>
</template>
