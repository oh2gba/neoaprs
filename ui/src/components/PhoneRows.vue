<script setup lang="ts">
// The rows under the access key of Settings, Web page: the code a phone's camera opens the page from, and the same
// link as text that can be copied (to open it on a device without a camera).
import { copyAndSay } from "@/components/copyAndSay";
import InfoTip from "@/components/InfoTip.vue";
import PhoneCode from "@/components/PhoneCode.vue";
import { t } from "@/i18n";

defineProps<{ link: string; say: (text: string) => void }>();

/** Selects the whole text of a read-only field, so that one press and copy takes it. */
const selectAll = (event: FocusEvent): void => (event.target as HTMLInputElement).select();
</script>

<template>
  <div class="field">
    <span id="set-web-code-label" class="field-label">{{ t("phone.code.label") }}</span>
    <div class="field-control">
      <PhoneCode :link="link" labelledby="set-web-code-label" />
      <InfoTip :label="t('phone.code.tip_label')">
        <span class="info-line">{{ t("phone.code.tip1") }}</span>
      </InfoTip>
    </div>
  </div>
  <div class="field">
    <label for="set-web-link">{{ t("phone.link.label") }}</label>
    <div class="field-control">
      <input id="set-web-link" class="input mono" type="text" readonly :value="link" @focus="selectAll" />
      <button class="btn" type="button" @click="copyAndSay(link, say)">{{ t("help.copy") }}</button>
    </div>
  </div>
</template>
