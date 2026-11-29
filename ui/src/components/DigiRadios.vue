<script setup lang="ts">
// The Digipeater group of the Repeating tab: one row a radio that may repeat, its name and its
// choice (Disabled, Fill-in, Wide), with its status row under it while it repeats. The group's (i)
// says what each choice repeats, with the picture. Not there while no radio may repeat.
import { computed } from "vue";
import DigipeaterStatus from "@/components/DigipeaterStatus.vue";
import InfoTip from "@/components/InfoTip.vue";
import SettingsField from "@/components/SettingsField.vue";
import SettingsGroup from "@/components/SettingsGroup.vue";
import { useDaemonContext } from "@/composables/useDaemonContext";
import { useRadios } from "@/composables/useRadios";
import type { SettingsFormState } from "@/composables/useSettingsForm";
import { t } from "@/i18n";
import { digipeats } from "@/lib/digistatus";
import { repeaters } from "@/lib/gateways";
import { fieldFor, type FieldInfo } from "@/lib/settings";
import { inputId } from "@/lib/settingsradio";

const props = defineProps<{ form: SettingsFormState }>();
const { settings } = useDaemonContext();
const { draft, errors } = settings;
const radios = useRadios();
const rows = computed(() => repeaters(radios.all.value));
const about = computed(() => fieldFor("digi/enabled"));
/** A radio's row: its name as the label, the digipeater's choices. */
const info = (name: string): FieldInfo => ({ label: name, kind: "choice", choices: about.value.choices ?? [] });
const choose = (key: string, value: string): void => props.form.choose({ [key]: value });
</script>

<template>
  <SettingsGroup v-if="rows.length > 0" id="digi" :title="t('settings.group.digi')" :fold="false">
    <template #legend
      >{{ " "
      }}<InfoTip :label="about.tipLabel ?? ''" :picture="about.picture">
        <span v-for="line in about.tip" :key="line" class="info-line">{{ line }}</span>
      </InfoTip></template
    >
    <template v-for="row in rows" :key="row.key">
      <SettingsField
        :id="inputId(row.key)"
        :info="info(row.name)"
        :model-value="draft[row.key] ?? ''"
        fallback=""
        :error="errors[row.key] ?? ''"
        :changed="form.changed(row.key)"
        :apply="true"
        @update:model-value="settings.edit(row.key, $event)"
        @choose="choose(row.key, $event)"
        @commit="form.finish(row.key, $event)"
        @cancel="settings.cancel(row.key)"
      />
      <DigipeaterStatus v-if="digipeats(draft[row.key])" :tnc="row.radio.row" />
    </template>
  </SettingsGroup>
</template>
