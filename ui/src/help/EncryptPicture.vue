<script setup lang="ts">
// Encrypted messages: this station and the other each hold the other's key (over their boxes);
// the message goes out locked (the padlock on the arrow) and the other station reads it.
import { CALLS } from "@/help/calls";
import { arrow } from "@/help/draw";
import { t } from "@/i18n";
import HelpBox from "@/help/HelpBox.vue";
import HelpFrame from "@/help/HelpFrame.vue";

/** A key, drawn with its ring at (x, y) and its blade to the right. */
const key = (x: number, y: number): string =>
  `M${x} ${y}m-5 0a5 5 0 1 0 10 0a5 5 0 1 0 -10 0M${x + 5} ${y}h15M${x + 15} ${y}v4M${x + 20} ${y}v5`;
/** A padlock with its body's top-left corner at (x, y), 9 wide. */
const lock = (x: number, y: number): string => `M${x} ${y}h9v7h-9zM${x + 2} ${y}v-2.2a2.5 2.5 0 0 1 5 0V${y}`;
</script>

<template>
  <HelpFrame name="encrypt">
    <path class="hp-solid" :d="key(32, 40)" />
    <HelpBox table="/" code="-" :x="40" :y="75" :label="t('help.me')" lit />
    <path class="hp-flow" :d="arrow(64, 75, 216, 75)" />
    <rect class="hp-card hp-lit" x="120" y="65" width="40" height="20" rx="7" />
    <path class="hp-flow" :d="lock(135.5, 74)" />
    <path class="hp-solid" :d="key(232, 40)" />
    <HelpBox table="/" code=">" :x="240" :y="75" :label="CALLS.otherCar" />
  </HelpFrame>
</template>
