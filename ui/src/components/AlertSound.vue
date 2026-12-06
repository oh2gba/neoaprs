<script setup lang="ts">
// The Sound row of the Notifications group: a tick, the sound (one of the eight NeoAPRS makes
// itself) and Test, which plays the chosen one. It is kept in this browser or window, so each
// device decides (lib/alertmode.ts); the answer of the Test goes to the toast (`say`).
import { watch } from "vue";
import InfoTip from "@/components/InfoTip.vue";
import { t } from "@/i18n";
import type { MessageId } from "@/i18n/catalogue";
import type { BrowserAlerts } from "@/composables/useBrowserAlerts";
import { isSoundName, SOUND_NAMES } from "@/lib/chime";

const props = defineProps<{ alerts: BrowserAlerts; say?: (text: string) => void }>();
watch(
  () => props.alerts.soundStatus.value,
  (text, before) => {
    if (text && text !== before) props.say?.(text);
  },
);

function choose(event: Event): void {
  if (event.target instanceof HTMLSelectElement && isSoundName(event.target.value))
    props.alerts.setName(event.target.value);
}
</script>

<template>
  <div class="field">
    <label for="alert-sound">{{ t("settings.browser.sound") }}</label>
    <div class="field-control">
      <input
        id="alert-sound"
        class="check"
        type="checkbox"
        :checked="alerts.device.value.sound"
        @change="alerts.setSound(($event.target as HTMLInputElement).checked)"
      />
      <select
        id="alert-sound-name"
        class="input"
        :value="alerts.device.value.name"
        :disabled="!alerts.device.value.sound"
        :aria-label="t('settings.browser.sound')"
        @change="choose"
      >
        <option v-for="name in SOUND_NAMES" :key="name" :value="name">
          {{ t(`settings.sound.${name}` as MessageId) }}
        </option>
      </select>
      <button id="alert-test-sound" class="btn" type="button" @click="alerts.testSound">
        {{ t("settings.alert_test") }}
      </button>
      <InfoTip :label="t('settings.about', { label: t('settings.browser.sound') })">
        <span class="info-line">{{ t("settings.notify.sound_tip1") }}</span>
      </InfoTip>
    </div>
  </div>
</template>
