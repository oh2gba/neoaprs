<script setup lang="ts">
// The status: a short text this station sends; on the map of the others it stands under the
// station's name.
import { arrow } from "@/help/draw";
import { t } from "@/i18n";
import HelpBox from "@/help/HelpBox.vue";
import HelpBubble from "@/help/HelpBubble.vue";
import HelpFrame from "@/help/HelpFrame.vue";
import HelpLabel from "@/help/HelpLabel.vue";
import HelpMap from "@/help/HelpMap.vue";
import HelpStation from "@/help/HelpStation.vue";

const STATUS = "QRV 145.500";
</script>

<template>
  <HelpFrame name="status">
    <HelpBubble :x="6" :y="24" :w="76" :text="STATUS" lit />
    <HelpBox table="/" code="-" :x="44" :y="82" :label="t('help.me')" lit />
    <path class="hp-flow" :d="arrow(70, 82, 126, 82)" />
    <HelpMap :x="132" :y="20" :w="140" :h="110">
      <HelpStation table="/" code="-" :x="202" :y="52" :size="28" :label="t('help.me')" />
      <rect class="hp-card hp-lit" x="145" y="88" width="114" height="20" rx="5" />
      <HelpLabel :x="202" :y="102" :text="STATUS" />
    </HelpMap>
  </HelpFrame>
</template>
