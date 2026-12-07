<script setup lang="ts">
// The Digipeater group of the Repeating tab: one row a radio that may repeat, its name and its
// choice in a dropdown: Disabled, Fill-in, Wide on Packet, and Disabled or Enabled (stored as Fill-in) on a radio
// without Wide (Mercury, LoRa, Packet on HF). The group's (i)
// says what each choice repeats, with the picture. Not there while no radio may repeat. Choosing Wide
// asks first (WideCaution): Keep Wide saves it, Back to Fill-in saves Fill-in, Escape or a press
// beside it leaves the choice in force.
import { computed, ref } from "vue";
import WideCaution from "@/components/WideCaution.vue";
import InfoTip from "@/components/InfoTip.vue";
import SettingsField from "@/components/SettingsField.vue";
import SettingsGroup from "@/components/SettingsGroup.vue";
import { useDaemonContext } from "@/composables/useDaemonContext";
import { useRadios } from "@/composables/useRadios";
import type { SettingsFormState } from "@/composables/useSettingsForm";
import { t } from "@/i18n";
import { digipeats } from "@/lib/digistatus";
import { repeaters, type Repeater } from "@/lib/gateways";
import { fieldFor, type FieldInfo } from "@/lib/settings";
import { inputId } from "@/lib/settingsradio";

const props = defineProps<{ form: SettingsFormState }>();
const { settings } = useDaemonContext();
const { draft, errors } = settings;
const radios = useRadios();
const rows = computed(() => repeaters(radios.all.value));
const about = computed(() => fieldFor("digi/enabled"));
/** The two choices of a radio without Wide. */
const onOff = computed(() => [
  { value: "off", label: t("settings.digipeater.off") },
  { value: "fillin", label: t("settings.digipeater.on") },
]);
/** A radio's row: its name as the label and the digipeater's choices, two where Wide is not offered. */
const info = (row: Repeater): FieldInfo => ({
  label: row.name,
  kind: "choice",
  choices: row.radio.row.allowed.digipeat_wide ? (about.value.choices ?? []) : onOff.value,
});
/** The row's value as its control shows it: without Wide, any choice that repeats is Enabled. */
const shown = (row: Repeater): string => {
  const value = draft[row.key] ?? "";
  if (row.radio.row.allowed.digipeat_wide) return value;
  return digipeats(value) ? "fillin" : "off";
};
/** The radio's key whose Wide waits for the caution's answer. */
const asking = ref<string | null>(null);
function choose(key: string, value: string): void {
  if (value === "wide") asking.value = key;
  else props.form.choose({ [key]: value });
}
function answer(value: "wide" | "fillin" | null): void {
  const key = asking.value;
  asking.value = null;
  if (key === null) return;
  if (value === null) settings.cancel(key);
  else props.form.choose({ [key]: value });
}
const opener = (key: string): HTMLElement | null => document.getElementById(inputId(key));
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
        :info="info(row)"
        :model-value="shown(row)"
        fallback=""
        :error="errors[row.key] ?? ''"
        :changed="form.changed(row.key)"
        :apply="true"
        @update:model-value="settings.edit(row.key, $event)"
        @choose="choose(row.key, $event)"
        @commit="form.finish(row.key, $event)"
        @cancel="settings.cancel(row.key)"
      />
    </template>
    <Teleport v-if="asking !== null" to="body">
      <WideCaution :opener="opener(asking)" @keep="answer('wide')" @back="answer('fillin')" @cancel="answer(null)" />
    </Teleport>
  </SettingsGroup>
</template>
