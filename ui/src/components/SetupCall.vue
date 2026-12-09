<script setup lang="ts">
// Step 1 of the first-run guide: the call and the SSID, checked as typed (lib/calls.ts; N0CALL is
// refused), and the switch of the project's server as the Settings tab has it, saved at Finish.
// The room of the call's complaint is kept, so the switch stays put while the call is typed.
import SettingsField from "@/components/SettingsField.vue";
import { t } from "@/i18n";
import { useDaemonContext } from "@/composables/useDaemonContext";
import { SERVER_KEY } from "@/lib/projectserver";
import { fieldFor } from "@/lib/settings";

const { guide } = useDaemonContext();
/** The field's words, made at draw time so that they follow the language. */
const info = () => ({
  label: t("setup.call.label"),
  empty: "OH2ABC",
  kind: "call" as const,
  tip: [t("settings.call.tip1"), t("settings.call.tip2")],
  picture: "ssid" as const,
});
const server = fieldFor(SERVER_KEY);
</script>

<template>
  <SettingsField
    id="setup-call"
    class="setup-callfield"
    :info="info()"
    :model-value="guide.fields.call"
    fallback=""
    :error="guide.problems.call ?? ''"
    :changed="false"
    @update:model-value="guide.edit('call', $event)"
  />
  <SettingsField
    id="setup-server"
    class="setup-server"
    :info="server"
    :model-value="guide.fields.server"
    fallback=""
    :error="guide.problems.server ?? ''"
    :changed="false"
    @update:model-value="guide.edit('server', $event)"
  />
</template>
