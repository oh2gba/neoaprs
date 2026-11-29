<script setup lang="ts">
// The Repeating tab: the Digipeater group (each radio's choice), the Gateways group (the add row and
// each gateway that is on), and the list of what was repeated and passed (DigiLog), which folds by
// its arrow and is also a card on the map. A choice applies at once, as in Settings (useSettings).
import DigiLog from "@/components/DigiLog.vue";
import DigiRadios from "@/components/DigiRadios.vue";
import GatewaysGroup from "@/components/GatewaysGroup.vue";
import SettingsGroup from "@/components/SettingsGroup.vue";
import { useDaemonContext } from "@/composables/useDaemonContext";
import { useSettingsForm } from "@/composables/useSettingsForm";
import { t } from "@/i18n";

const { config, settings } = useDaemonContext();
const form = useSettingsForm(config, settings);
</script>

<template>
  <form v-if="config" class="settings repeating" novalidate @submit.prevent>
    <span class="sr-only" role="status" aria-live="polite"
      ><span :key="settings.announcement.value.n">{{ settings.announcement.value.text }}</span></span
    >
    <DigiRadios :form="form" />
    <GatewaysGroup :form="form" />
    <SettingsGroup id="digilog" :title="t('digipeater.log.title')">
      <DigiLog />
    </SettingsGroup>
  </form>
  <p v-else class="empty">{{ t("settings.no_word") }}</p>
</template>
