<script setup lang="ts">
// The Notifications group of the Settings tab. On top Notify me of (Messages, Chats), which belong to
// the station and hold on every device. Then, where this page is the desktop app's window, one box
// with Sound (this window's) and the computer's Notification and Command; in a web browser two boxes:
// In this browser (BrowserAlerts: Sound and Notification, kept in the browser) and On the NeoAPRS
// computer (NotifyComputer, shown only to a browser on that computer; in the Android app only where
// it can show its pop-up).
import { computed } from "vue";
import AlertSound from "@/components/AlertSound.vue";
import BrowserAlerts from "@/components/BrowserAlerts.vue";
import NotifyComputer from "@/components/NotifyComputer.vue";
import SettingsBox from "@/components/SettingsBox.vue";
import SettingsField from "@/components/SettingsField.vue";
import { t } from "@/i18n";
import { useDaemonContext } from "@/composables/useDaemonContext";
import type { Settings } from "@/composables/useSettings";
import type { SettingsFormState } from "@/composables/useSettingsForm";
import { inAndroidApp } from "@/lib/neoapp";
import { fieldFor, valueFor } from "@/lib/settings";
import { inputId } from "@/lib/settingsradio";

const props = defineProps<{ settings: Settings; form: SettingsFormState; defaults: Record<string, string> }>();
const SOURCES = ["messages/alert", "messages/chat_alert"];

const { config, alerts, say, local, status } = useDaemonContext();
/** The computer's own alert has a row here: on the Android app only its pop-up, where it can show one. */
const computer = computed(() => local.value && (!inAndroidApp() || status.value?.popup === true));
const { draft, errors } = props.settings;
</script>

<template>
  <SettingsBox :title="t('settings.notify.of')">
    <SettingsField
      v-for="key in SOURCES"
      :id="inputId(key)"
      :key="key"
      :info="fieldFor(key, draft)"
      :model-value="valueFor(key, draft)"
      :fallback="props.defaults[key] ?? ''"
      :error="errors[key] ?? ''"
      :changed="form.changed(key)"
      :apply="true"
      @update:model-value="settings.edit(key, $event)"
      @choose="form.choose({ [key]: $event })"
    />
  </SettingsBox>
  <SettingsBox v-if="alerts.app" :title="t('settings.notify.box_app')">
    <AlertSound :alerts="alerts" :say="say" />
    <NotifyComputer v-if="computer" :settings="settings" :form="form" :defaults="defaults" />
  </SettingsBox>
  <template v-else>
    <BrowserAlerts :alerts="alerts" :https="config?.https" :say="say" />
    <SettingsBox v-if="computer" :title="t('settings.notify.box_computer')">
      <NotifyComputer :settings="settings" :form="form" :defaults="defaults" />
    </SettingsBox>
  </template>
</template>
