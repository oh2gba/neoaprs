<script setup lang="ts">
// What the Digipeater group shows under one of its keys (lib/settingsradio.ts `digiPlaces`): under a
// pair's Call that is on, the path for a sender (the pair's call, as text to select); then the status
// row of a radio's digipeater or of a pair (DigipeaterStatus).
import DigipeaterStatus from "@/components/DigipeaterStatus.vue";
import { t } from "@/i18n";
import type { digiPlaces } from "@/lib/settingsradio";

defineProps<{ places: ReturnType<typeof digiPlaces>; fieldKey: string }>();
</script>

<template>
  <div v-if="fieldKey in places.senders" class="field">
    <span class="field-label">{{ t("digipeater.sender_path") }}</span>
    <div class="field-control">
      <span class="mono sender-path">{{ places.senders[fieldKey] }}</span>
    </div>
  </div>
  <DigipeaterStatus v-if="fieldKey in places.status" v-bind="places.status[fieldKey]" />
</template>
