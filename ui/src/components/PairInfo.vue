<script setup lang="ts">
// The (i) of the Gateway group (the Repeating tab) that opens what the gateway does (ExplainInfo), with its scene
// (PairPicture) between radios `first` and `second`: a packet with the station's call in its path crosses to the
// other radio.
import ExplainInfo from "@/components/ExplainInfo.vue";
import PairPicture from "@/components/PairPicture.vue";
import { t } from "@/i18n";

defineProps<{ first: string; second: string; call: string }>();
</script>

<template>
  <ExplainInfo
    :label="t('settings.about', { label: t('digipeater.gateway.title') })"
    :title="t('settings.pair.explain.heading')"
    :lines="[t('settings.pair.explain.line1', { call }), t('settings.pair.explain.line2')]"
  >
    <PairPicture :first="first" :second="second" :call="call" />
  </ExplainInfo>
</template>
