<script setup lang="ts">
// The browser's box of the Notifications group, "In this browser": Sound, and Notification with
// Test. Both ticks are kept in the browser (lib/alertmode.ts), so each device decides. A browser
// on the NeoAPRS computer, whose pop-up is the computer's own, has no Notification row (never
// two); where the browser refuses (a page on plain http, or a block) the tick is off and
// "Enable notifications…" shows what to do. Not shown in the desktop app's own window: its box is
// the computer's (SettingsNotify).
import { computed, ref, watch } from "vue";
import AlertSound from "@/components/AlertSound.vue";
import InfoTip from "@/components/InfoTip.vue";
import InstallApp from "@/components/InstallApp.vue";
import PopupHelp from "@/components/PopupHelp.vue";
import SettingsBox from "@/components/SettingsBox.vue";
import { t } from "@/i18n";
import type { BrowserAlerts } from "@/composables/useBrowserAlerts";
import type { HttpsState } from "@/protocol/protocol";

const props = defineProps<{ alerts: BrowserAlerts; https?: HttpsState | null; say?: (text: string) => void }>();
// The answers of the Test buttons go to the toast so that nothing moves.
watch(
  () => props.alerts.popupStatus.value,
  (text, before) => {
    if (text && text !== before) props.say?.(text);
  },
);

const helpOpen = ref(false);
const popup = computed(() => props.alerts.device.value.popup);

/** The tick is the click that asks for the permission; it shows the outcome, a refusal leaves it off. */
async function tickPopup(event: Event): Promise<void> {
  const box = event.target;
  if (!(box instanceof HTMLInputElement)) return;
  await props.alerts.setPopup(box.checked);
  box.checked = popup.value;
}
</script>

<template>
  <template v-if="!alerts.app">
    <SettingsBox :title="t('settings.browser.heading')">
      <AlertSound :alerts="alerts" :say="say" />
      <div v-if="!alerts.computersOwn.value" class="field">
        <label for="alert-popup">{{ t("settings.browser.popup") }}</label>
        <div class="field-control">
          <input
            id="alert-popup"
            class="check"
            type="checkbox"
            :checked="popup"
            :disabled="!popup && alerts.why.value !== undefined"
            :title="alerts.why.value"
            @change="tickPopup"
          />
          <button id="alert-test-popup" class="btn" type="button" @click="alerts.testPopup">
            {{ t("settings.alert_test") }}
          </button>
          <button
            v-if="!alerts.secure"
            id="alert-enable-popups"
            class="linkbtn"
            type="button"
            :aria-expanded="helpOpen"
            @click="helpOpen = !helpOpen"
          >
            {{ t("settings.browser.enable_popups") }}
          </button>
          <span v-if="alerts.note.value" class="muted" role="status">{{ alerts.note.value }}</span>
          <InfoTip :label="t('settings.about', { label: t('settings.browser.popup') })">
            <span class="info-line">{{ t("settings.notify.browser_popup_tip1") }}</span>
          </InfoTip>
        </div>
      </div>
      <InstallApp />
    </SettingsBox>
    <PopupHelp v-if="!alerts.secure && helpOpen" :https="https" @close="helpOpen = false" />
  </template>
</template>
