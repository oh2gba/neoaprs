<script setup lang="ts">
// The call and its SSID: one call sign for three stations, told apart by the number after it
// (none for the house, -9 the car, -10 the iGate).
import { CALLS } from "@/help/calls";
import HelpBox from "@/help/HelpBox.vue";
import HelpFrame from "@/help/HelpFrame.vue";
import HelpPill from "@/help/HelpPill.vue";

const stations = [
  { x: 40, table: "/", code: "-", label: CALLS.me },
  { x: 140, table: "/", code: ">", label: CALLS.car },
  { x: 240, table: "I", code: "&", label: CALLS.iGateCall },
];
</script>

<template>
  <HelpFrame name="ssid">
    <HelpPill :x="140" :y="22" :text="CALLS.me" />
    <template v-for="s in stations" :key="s.x">
      <path class="hp-dim" :d="`M140 38V46H${s.x}V57`" />
      <HelpBox :table="s.table" :code="s.code" :x="s.x" :y="75" :label="s.label" />
    </template>
  </HelpFrame>
</template>
