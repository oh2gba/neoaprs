<script setup lang="ts">
// The Digipeater group of the Repeating tab: one row a radio that may repeat, its name and its
// choice (Disabled, Fill-in, Wide) on Packet, a tick (Fill-in or Disabled) on a radio without Wide
// (Mercury, LoRa, Packet on HF), with its status row under it while it repeats. The group's (i)
// says what each choice repeats, with the picture. Not there while no radio may repeat. Choosing Wide
// asks first (WideCaution): Keep Wide saves it, Back to Fill-in saves Fill-in.
import { computed, ref } from "vue";
import DigipeaterStatus from "@/components/DigipeaterStatus.vue";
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
/** A radio's row: its name as the label, the digipeater's choices, or a tick where Wide is not offered. */
const info = (row: Repeater): FieldInfo =>
  row.radio.row.allowed.digipeat_wide
    ? { label: row.name, kind: "choice", choices: about.value.choices ?? [] }
    : { label: row.name, kind: "bool" };
/** The row's value as its control shows it: a tick is ticked for any choice that repeats. */
const shown = (row: Repeater): string => {
  const value = draft[row.key] ?? "";
  return row.radio.row.allowed.digipeat_wide ? value : String(digipeats(value));
};
/** The choice a control's value stands for: a tick is Fill-in or Disabled. */
const stored = (row: Repeater, value: string): string =>
  row.radio.row.allowed.digipeat_wide ? value : value === "true" ? "fillin" : "off";
/** The radio's key whose Wide waits for the caution's answer. */
const asking = ref<string | null>(null);
function choose(key: string, value: string): void {
  if (value === "wide") asking.value = key;
  else props.form.choose({ [key]: value });
}
function answer(value: "wide" | "fillin"): void {
  const key = asking.value;
  asking.value = null;
  if (key !== null) props.form.choose({ [key]: value });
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
        @update:model-value="settings.edit(row.key, stored(row, $event))"
        @choose="choose(row.key, stored(row, $event))"
        @commit="form.finish(row.key, $event)"
        @cancel="settings.cancel(row.key)"
      />
      <DigipeaterStatus v-if="digipeats(draft[row.key])" :tnc="row.radio.row" />
    </template>
    <Teleport v-if="asking !== null" to="body">
      <WideCaution :opener="opener(asking)" @keep="answer('wide')" @back="answer('fillin')" />
    </Teleport>
  </SettingsGroup>
</template>
