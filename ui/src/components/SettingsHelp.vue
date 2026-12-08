<script setup lang="ts">
// The Help group: Check this computer, whose Check runs the doctor on the daemon's computer (useDoctor)
// and opens its result in a window (DoctorDialog), Checking… while it runs; the window's Feedback opens
// Neo's conversation, as the top bar's buttons do. While contact with the project's server is off there is no Neo:
// the window has the project's e-mail address.
import { computed, inject, ref } from "vue";
import { t } from "@/i18n";
import SettingsGroup from "@/components/SettingsGroup.vue";
import ActionRow from "@/components/ActionRow.vue";
import DoctorDialog from "@/components/DoctorDialog.vue";
import TwoWords from "@/components/TwoWords.vue";
import { useDoctor } from "@/composables/useDoctor";
import { DAEMON_KEY } from "@/composables/useDaemonContext";
import { useSocketOpen } from "@/composables/useInFlight";
import { helpWay } from "@/lib/projectserver";

const doctor = useDoctor();
const daemon = inject(DAEMON_KEY, null);
const connected = useSocketOpen();
const help = computed(() => helpWay(daemon?.config.value));
const open = ref(false);
const checkButton = ref<HTMLElement | null>(null);

function check(): void {
  if (doctor.run()) open.value = true;
}

function toNeo(): void {
  open.value = false;
  daemon?.openNeo();
}
</script>

<template>
  <SettingsGroup id="help" class="help-logs" :title="t('settings.help.group')">
    <ActionRow id="set-help-check" :label="t('settings.help.check_label')">
      <button
        id="set-help-check"
        ref="checkButton"
        class="btn"
        type="button"
        :disabled="doctor.running.value || !connected"
        @click="check"
      >
        <TwoWords :second="doctor.running.value"
          ><template #first>{{ t("settings.help.check") }}</template
          ><template #second>{{ t("settings.help.checking") }}</template></TwoWords
        >
      </button>
    </ActionRow>
    <Teleport v-if="open" to="body">
      <DoctorDialog
        :report="doctor.report.value"
        :running="doctor.running.value"
        :opener="checkButton"
        :feedback="help === 'neo'"
        :mail="help === 'mail'"
        @feedback="toNeo"
        @close="open = false"
      />
    </Teleport>
  </SettingsGroup>
</template>
