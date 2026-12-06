<script setup lang="ts">
// Download logs, at the head of Neo's conversation (NeoBox): the support file (useSupportLogs), Collecting…
// in the same room while it is made, and under the head the file's name or the reason there is none.
import { t } from "@/i18n";
import TwoWords from "@/components/TwoWords.vue";
import { useDaemonContext } from "@/composables/useDaemonContext";
import { useSupportLogs } from "@/composables/useSupportLogs";

const { version, call, connection, panel } = useDaemonContext();
const logs = useSupportLogs({ call, connection, daemonVersion: version, panelWidth: panel.width });
</script>

<template>
  <button
    id="set-help-logs"
    type="button"
    class="linkbtn downloadlogs"
    :disabled="logs.running.value"
    @click="logs.collect"
  >
    <TwoWords :second="logs.running.value"
      ><template #first>{{ t("settings.help.download") }}</template
      ><template #second>{{ t("settings.help.collecting") }}</template></TwoWords
    >
  </button>
  <p class="downloadlogs-said muted" role="status">
    <template v-if="logs.saved.value !== null">{{
      t("settings.help.ready", { file: logs.saved.value })
    }}</template><span v-else-if="logs.problem.value" class="field-error">{{ logs.problem.value }}</span>
  </p>
</template>
