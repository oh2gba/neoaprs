<script setup lang="ts">
// The Repeating tab: the Digipeater group (each radio's choice), the Gateway group (its two lists of
// radios), and the list of what was repeated and passed (DigiLog), which folds by
// its arrow and is also a card on the map. A choice applies at once, as in Settings (useSettings).
// In RX only a status row on top says so, as the Beacon tab's does, with the link to the switch.
import DigiLog from "@/components/DigiLog.vue";
import DigiRadios from "@/components/DigiRadios.vue";
import GatewaysGroup from "@/components/GatewaysGroup.vue";
import SettingsGroup from "@/components/SettingsGroup.vue";
import StatusFold from "@/components/StatusFold.vue";
import { useDaemonContext } from "@/composables/useDaemonContext";
import { useSettingsForm } from "@/composables/useSettingsForm";
import { t } from "@/i18n";
import { rxOnlyLink } from "@/lib/settinglink";

const { config, settings, receiveOnly } = useDaemonContext();
const form = useSettingsForm(config, settings);
</script>

<template>
  <form v-if="config" class="settings repeating" novalidate @submit.prevent>
    <span class="sr-only" role="status" aria-live="polite"
      ><span :key="settings.announcement.value.n">{{ settings.announcement.value.text }}</span></span
    >
    <StatusFold
      v-if="receiveOnly"
      class="repeatstatus"
      :state="t('digipeater.state.off')"
      tone="tnc-waiting"
      :line="t('error.transmit.off')"
      :link="rxOnlyLink()"
    />
    <DigiRadios :form="form" />
    <GatewaysGroup />
    <SettingsGroup id="digilog" :title="t('digipeater.log.title')">
      <DigiLog />
    </SettingsGroup>
  </form>
  <p v-else class="empty">{{ t("settings.no_word") }}</p>
</template>
