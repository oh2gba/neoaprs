<script setup lang="ts">
// The rows of the computer's own alert, which the station keeps: Notification (NeoAPRS's silent
// pop-up, there only where the computer can show one), Command, and while Command is ticked its
// line with Test; the Android app runs no command, so it has no Command. Test of the Notification
// shows the pop-up; the answers go to the toast (`say`).
import { computed, watch } from "vue";
import SettingsField from "@/components/SettingsField.vue";
import { t } from "@/i18n";
import { ALERT_KEY, useAlertTest } from "@/composables/useAlertTest";
import { useDaemonContext } from "@/composables/useDaemonContext";
import type { Settings } from "@/composables/useSettings";
import type { SettingsFormState } from "@/composables/useSettingsForm";
import { inAndroidApp } from "@/lib/neoapp";
import { fieldFor, valueFor } from "@/lib/settings";
import { inputId } from "@/lib/settingsradio";

const props = defineProps<{ settings: Settings; form: SettingsFormState; defaults: Record<string, string> }>();
const POPUP = "messages/alert_popup";
const COMMAND_ON = "messages/alert_command_on";

const { config, alertResult, lastError, send, say, status, connection } = useDaemonContext();
const { draft, errors } = props.settings;

const command = useAlertTest(
  alertResult,
  lastError,
  send,
  draft,
  computed(() => config.value?.values[ALERT_KEY]),
  connection,
  "command",
);
const popup = useAlertTest(
  alertResult,
  lastError,
  send,
  {},
  computed(() => undefined),
  connection,
  "popup",
);
for (const answer of [command.result, popup.result]) watch(answer, (result) => result && say(result.text));

/** Whether the computer can show NeoAPRS's own pop-up. */
const canPopup = computed(() => status.value?.popup === true);
const calledOn = computed(() => draft[COMMAND_ON] === "true");
const rows = computed(() =>
  [POPUP, ...(inAndroidApp() ? [] : [COMMAND_ON, ALERT_KEY])].filter((key) => key !== POPUP || canPopup.value),
);
</script>

<template>
  <template v-for="key in rows" :key="key">
    <SettingsField
      v-if="key !== ALERT_KEY || calledOn"
      :id="inputId(key)"
      :info="fieldFor(key, draft)"
      :model-value="valueFor(key, draft)"
      :fallback="props.defaults[key] ?? ''"
      :error="errors[key] ?? ''"
      :changed="form.changed(key)"
      :apply="true"
      @update:model-value="settings.edit(key, $event)"
      @choose="form.choose({ [key]: $event })"
      @commit="form.finish(key, $event)"
      @cancel="settings.cancel(key)"
    >
      <template v-if="key === POPUP" #after>
        <button class="btn" type="button" :disabled="popup.running.value" @click="popup.test">
          {{ t("settings.alert_test") }}
        </button>
      </template>
      <template v-else-if="key === ALERT_KEY" #after>
        <button
          class="btn"
          type="button"
          :disabled="command.running.value || command.stale.value"
          @click="command.test"
        >
          {{ t("settings.alert_test") }}
        </button>
      </template>
    </SettingsField>
  </template>
</template>
