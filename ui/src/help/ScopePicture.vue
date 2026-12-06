<script setup lang="ts">
// The HF radio's scope: a distant station sends; the waterfall shows its frame as a block in the
// marked band at the top, and the receive level under it stands in the good range.
import { CALLS } from "@/help/calls";
import { arrow } from "@/help/draw";
import HelpBox from "@/help/HelpBox.vue";
import HelpFrame from "@/help/HelpFrame.vue";

const noise = "M100 52h6M118 76h5M132 64h4M104 86h6M224 70h6M238 84h4M252 58h5M232 48h6";
const band = "M150 34v56M210 34v56";
</script>

<template>
  <HelpFrame name="scope">
    <HelpBox table="/" code="-" :x="40" :y="62" :label="CALLS.other" />
    <path class="hp-flow" :d="arrow(64, 62, 84, 62)" />
    <rect class="hp-frame" x="90" y="30" width="180" height="64" rx="3" />
    <path class="hp-dim hp-dash" :d="band" />
    <path class="hp-dim" :d="noise" />
    <rect class="hp-wash" x="150" y="34" width="60" height="22" />
    <rect class="hp-frame" x="90" y="110" width="180" height="14" rx="3" />
    <rect class="hp-ok" x="130" y="110" width="90" height="14" rx="3" />
    <path class="hp-lit" d="M175 106v22" />
  </HelpFrame>
</template>
