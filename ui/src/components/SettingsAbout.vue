<script setup lang="ts">
// The About group, last of the Settings tab: the version, authors, the licence with the source link on its
// line, the HF modem and (where installed) the sound card modem and the radio control with versions, the
// thanks and where to ask: Help & feedback, or while contact with the project's server is off its e-mail address.
import { computed } from "vue";
import { t } from "@/i18n";
import SettingsGroup from "@/components/SettingsGroup.vue";
import RichMessage from "@/components/RichMessage.vue";
import { useDaemonContext } from "@/composables/useDaemonContext";
import {
  ABOUT_AUTHOR,
  ABOUT_DIREWOLF,
  ABOUT_DIREWOLF_URL,
  ABOUT_HAMLIB,
  ABOUT_HAMLIB_URL,
  ABOUT_LICENSE_URL,
  ABOUT_MODEM,
  ABOUT_MODEM_URL,
  ABOUT_SOURCE_URL,
  ABOUT_YEAR,
} from "@/lib/about";
import { LIMITS } from "@/protocol/lists";
import { PROJECT_MAIL, PROJECT_MAIL_LINK, serverOff } from "@/lib/projectserver";

const { version, status, config } = useDaemonContext();
/** Whether this installation carries Direwolf, known from the status. */
const direwolf = computed(() => status.value !== null && !status.value.unavailable_types.includes("direwolf"));
/** The Hamlib whose rigctld this installation carries, known from the status; "" for none. */
const hamlib = computed(() => status.value?.hamlib ?? "");
</script>

<template>
  <SettingsGroup id="about" class="about" :title="t('settings.about.group')">
    <p>
      <RichMessage id="settings.about.intro" :params="{ version: version, year: ABOUT_YEAR }"
        ><template #call>{{ ABOUT_AUTHOR }}</template></RichMessage
      >
    </p>
    <p>
      <RichMessage id="settings.about.license"
        ><template #license
          ><a :href="ABOUT_LICENSE_URL" target="_blank" rel="noopener noreferrer">{{
            t("settings.about.license_link")
          }}</a></template
        ></RichMessage
      >{{ " "
      }}<a :href="ABOUT_SOURCE_URL" target="_blank" rel="noopener noreferrer">{{ t("settings.about.source") }}</a>
    </p>
    <p>
      <RichMessage id="settings.about.modem"
        ><template #modem
          ><a :href="ABOUT_MODEM_URL" target="_blank" rel="noopener noreferrer"
            >{{ ABOUT_MODEM }} {{ LIMITS.mercury.version }}</a
          ></template
        ></RichMessage
      >
    </p>
    <p v-if="direwolf">
      <RichMessage id="settings.about.direwolf"
        ><template #modem
          ><a :href="ABOUT_DIREWOLF_URL" target="_blank" rel="noopener noreferrer"
            >{{ ABOUT_DIREWOLF }} {{ LIMITS.soundCard.version }}</a
          ></template
        ></RichMessage
      >
    </p>
    <p v-if="hamlib">
      <RichMessage id="settings.about.hamlib"
        ><template #program
          ><a :href="ABOUT_HAMLIB_URL" target="_blank" rel="noopener noreferrer"
            >{{ ABOUT_HAMLIB }} {{ hamlib }}</a
          ></template
        ></RichMessage
      >
    </p>
    <p class="muted">{{ t("settings.about.thanks") }}</p>
    <p v-if="serverOff(config)">
      <RichMessage id="settings.about.feedback_mail"
        ><template #mail
          ><a :href="PROJECT_MAIL_LINK">{{ PROJECT_MAIL }}</a></template
        ></RichMessage
      >
    </p>
    <p v-else>{{ t("settings.about.feedback_bar", { help: t("header.help"), more: t("tab.more") }) }}</p>
  </SettingsGroup>
</template>
