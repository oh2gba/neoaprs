<script setup lang="ts">
// What a bulletin is: this station sends BLN1, and every station that hears it shows it on its board.
import { CALLS } from "@/help/calls";
import { arrow } from "@/help/draw";
import { t } from "@/i18n";
import HelpBox from "@/help/HelpBox.vue";
import HelpFrame from "@/help/HelpFrame.vue";
import HelpLabel from "@/help/HelpLabel.vue";
import HelpPill from "@/help/HelpPill.vue";

const BULLETIN = "BLN1";
const boards = [
  { y: 40, from: 70, to: 44, code: "-", call: CALLS.other },
  { y: 108, from: 80, to: 104, code: ">", call: CALLS.otherCar },
];
</script>

<template>
  <HelpFrame name="bulletin">
    <HelpPill :x="40" :y="30" :text="BULLETIN" />
    <HelpBox table="/" code="-" :x="40" :y="75" :label="t('help.me')" lit />
    <template v-for="board in boards" :key="board.y">
      <path class="hp-flow" :d="arrow(64, board.from, 124, board.to)" />
      <HelpBox table="/" :code="board.code" :x="150" :y="board.y" :label="board.call" />
      <path class="hp-dim" :d="arrow(174, board.y, 184, board.y, 4)" />
      <rect class="hp-card hp-lit" x="188" :y="board.y - 15" width="84" height="30" rx="5" />
      <HelpLabel :x="196" :y="board.y - 3" :text="BULLETIN" start />
      <path class="hp-dim" :d="`M196 ${board.y + 4}h66M196 ${board.y + 10}h44`" />
    </template>
  </HelpFrame>
</template>
