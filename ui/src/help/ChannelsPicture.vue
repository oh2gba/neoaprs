<script setup lang="ts">
// How a station was heard, as its row in the list shows it: by radio, tagged with the radio's
// kind (Packet), or over the internet, dotted round and tagged APRS-IS.
import { CALLS } from "@/help/calls";
import { arrow } from "@/help/draw";
import { t } from "@/i18n";
import HelpBox from "@/help/HelpBox.vue";
import HelpCloud from "@/help/HelpCloud.vue";
import HelpFrame from "@/help/HelpFrame.vue";
import HelpLabel from "@/help/HelpLabel.vue";
import HelpSymbol from "@/help/HelpSymbol.vue";
</script>

<template>
  <HelpFrame name="channels">
    <HelpBox table="/" code=">" :x="40" :y="40" />
    <path class="hp-flow" :d="arrow(64, 40, 116, 40)" />
    <rect class="hp-card" x="122" y="26" width="150" height="28" rx="6" />
    <HelpSymbol table="/" code=">" :x="140" :y="40" :size="20" />
    <HelpLabel :x="156" :y="44" :text="CALLS.otherCar" start />
    <rect class="hp-card hp-lit" x="212" y="31" width="52" height="18" rx="9" />
    <HelpLabel :x="238" :y="44" :text="t('channel.fm')" />

    <HelpCloud :x="40" :y="108" />
    <path class="hp-flow" :d="arrow(78, 108, 116, 108)" />
    <rect class="hp-card" x="122" y="94" width="150" height="28" rx="6" />
    <circle class="hp-dim hp-dash" cx="140" cy="108" r="11" />
    <HelpSymbol table="/" code="-" :x="140" :y="108" :size="18" />
    <HelpLabel :x="156" :y="112" :text="CALLS.other" start />
    <rect class="hp-card hp-lit" x="212" y="99" width="52" height="18" rx="9" />
    <HelpLabel :x="238" :y="112" :text="CALLS.aprsIs" />
  </HelpFrame>
</template>
