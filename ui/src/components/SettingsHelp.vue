<script setup lang="ts">
// The Help group: Check this computer, whose Check runs the doctor on the daemon's computer
// (useDoctor) and opens its result in a window (DoctorDialog), Checking… while it runs. Send
// feedback / logs is the top bar's.
import { ref } from "vue";
import { t } from "@/i18n";
import SettingsGroup from "@/components/SettingsGroup.vue";
import ActionRow from "@/components/ActionRow.vue";
import DoctorDialog from "@/components/DoctorDialog.vue";
import TwoWords from "@/components/TwoWords.vue";
import { useDoctor } from "@/composables/useDoctor";
import { useFeedback } from "@/composables/useFeedback";
import { useSocketOpen } from "@/composables/useInFlight";

const doctor = useDoctor();
const feedback = useFeedback();
const connected = useSocketOpen();
const open = ref(false);
const checkButton = ref<HTMLElement | null>(null);

function check(): void {
  if (doctor.run()) open.value = true;
}

function toFeedback(): void {
  open.value = false;
  feedback?.openFeedback(checkButton.value);
}
</script>

<template>
  <SettingsGroup id="help" class="help-logs" :title="t('settings.help.group')">
    <ActionRow id="set-help-check" :label="t('settings.help.check_label')">
      <button
        id="set-help-check"
        ref="checkButton"
        class="btn primary"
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
        :feedback="feedback !== null"
        @feedback="toFeedback"
        @close="open = false"
      />
    </Teleport>
  </SettingsGroup>
</template>
