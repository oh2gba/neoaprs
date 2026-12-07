<script setup lang="ts">
// The Beacon group's Antenna: a closed heading with one line per radio that is there, named as the
// radio is, under one head line (Power, Height, Gain, Direction) with one (i). Each cell is that
// radio's own setting (`radio/<id>/power_w` ...) and works as a field of the form: a typed one is
// sent on Enter or when left, a choice at once, Esc puts the value in force back. Height, Gain and
// Direction are greyed while the radio has no power; a cell the form greys is shown with its value.
// Every line has the same shape; on a phone each radio's name stands over its cells (responsive.css).
import { computed } from "vue";
import DisclosureBox from "@/components/DisclosureBox.vue";
import InfoTip from "@/components/InfoTip.vue";
import type { Settings } from "@/composables/useSettings";
import { fieldId, type SettingsFormState } from "@/composables/useSettingsForm";
import { useRadios } from "@/composables/useRadios";
import { t } from "@/i18n";
import { ANTENNA_FIELDS, antennaGreyed, antennaKey, antennaRadios, type AntennaField } from "@/lib/antenna";
import { confirms } from "@/lib/ime";
import type { RadioId } from "@/lib/radios";
import { fieldFor } from "@/lib/settings";
import { directionChoices } from "@/lib/settingchoices";
import { LIMITS } from "@/protocol/lists";

const props = defineProps<{
  settings: Settings;
  form: SettingsFormState;
  defaults: Record<string, string>;
  disabled?: (key: string) => boolean;
}>();

const radios = useRadios();
const lines = computed(() => antennaRadios(radios.all.value));
const GAIN = LIMITS.range["beacon/antenna_gain_db"];
const HEADS: Record<AntennaField, () => string> = {
  power_w: () => t("settings.power.label"),
  antenna_height_m: () => t("settings.antenna.height"),
  antenna_gain_db: () => t("settings.antenna.gain"),
  antenna_direction: () => t("settings.antenna.direction"),
};
const tip = computed(() => [
  t("settings.power.tip1"),
  t("settings.antenna_height.tip1"),
  t("settings.antenna_gain.tip1", { min: GAIN.min, max: GAIN.max }),
  t("settings.antenna_direction.tip1"),
]);

const draft = props.settings.draft;
const errors = props.settings.errors;
const value = (key: string): string => draft[key] ?? "";
const off = (key: string): boolean => (props.disabled?.(key) ?? false) || antennaGreyed(key, draft);
const placeholder = (key: string): string => {
  const empty = fieldFor(key).empty;
  return empty ?? (props.defaults[key] || t("settings.default_placeholder"));
};
const lineKeys = (id: RadioId): string[] => ANTENNA_FIELDS.map((field) => antennaKey(id, field));
const lineError = (id: RadioId): string =>
  lineKeys(id)
    .map((key) => errors[key] ?? "")
    .find((reason) => reason !== "") ?? "";

function typed(key: string, event: Event): void {
  if (event.target instanceof HTMLInputElement) props.settings.edit(key, event.target.value);
}
function chosen(key: string, event: Event): void {
  if (!(event.target instanceof HTMLSelectElement)) return;
  props.settings.edit(key, event.target.value);
  props.form.choose({ [key]: event.target.value });
}
function enter(key: string, event: KeyboardEvent): void {
  if (!confirms(event)) return;
  event.preventDefault();
  props.form.finish(key, null);
}
function escape(key: string, event: KeyboardEvent): void {
  if (!props.form.changed(key) && (errors[key] ?? "") === "") return;
  event.stopPropagation();
  props.settings.cancel(key);
}
</script>

<template>
  <DisclosureBox v-if="lines.length > 0" class="settings-fold antenna" :title="t('settings.fold.antenna')">
    <div class="field antenna-head">
      <span class="field-label"></span>
      <div class="field-control">
        <div class="antenna-cells">
          <span v-for="field in ANTENNA_FIELDS" :id="`antenna-head-${field}`" :key="field" class="antenna-col">{{
            HEADS[field]()
          }}</span>
        </div>
        <InfoTip :label="t('settings.about', { label: t('settings.fold.antenna') })">
          <span v-for="line in tip" :key="line" class="info-line">{{ line }}</span>
        </InfoTip>
      </div>
    </div>
    <div
      v-for="radio in lines"
      :key="radio.id"
      class="field antenna-line"
      :class="{ invalid: lineError(radio.id) !== '' }"
    >
      <span :id="`antenna-radio-${radio.id}`" class="field-label">{{ radio.name }}</span>
      <div class="field-control">
        <div class="antenna-cells">
          <span
            v-for="field in ANTENNA_FIELDS"
            :key="field"
            class="antenna-cell"
            :class="{
              changed: form.changed(antennaKey(radio.id, field)),
              disabled: off(antennaKey(radio.id, field)),
            }"
          >
            <select
              v-if="field === 'antenna_direction'"
              :id="fieldId(antennaKey(radio.id, field))"
              class="input"
              :value="value(antennaKey(radio.id, field))"
              :disabled="off(antennaKey(radio.id, field))"
              :aria-labelledby="`antenna-radio-${radio.id} antenna-head-${field}`"
              :aria-invalid="(errors[antennaKey(radio.id, field)] ?? '') !== ''"
              @change="chosen(antennaKey(radio.id, field), $event)"
            >
              <option v-for="choice in directionChoices()" :key="choice.value" :value="choice.value">
                {{ choice.label }}
              </option>
            </select>
            <template v-else>
              <input
                :id="fieldId(antennaKey(radio.id, field))"
                class="input"
                type="text"
                inputmode="numeric"
                autocomplete="off"
                spellcheck="false"
                :value="value(antennaKey(radio.id, field))"
                :placeholder="placeholder(antennaKey(radio.id, field))"
                :disabled="off(antennaKey(radio.id, field))"
                :aria-labelledby="`antenna-radio-${radio.id} antenna-head-${field}`"
                :aria-invalid="(errors[antennaKey(radio.id, field)] ?? '') !== ''"
                @input="typed(antennaKey(radio.id, field), $event)"
                @blur="form.finish(antennaKey(radio.id, field), $event.relatedTarget)"
                @keydown.enter="enter(antennaKey(radio.id, field), $event)"
                @keydown.esc="escape(antennaKey(radio.id, field), $event)"
              />
              <span class="unit muted">{{ fieldFor(antennaKey(radio.id, field)).unit }}</span>
            </template>
          </span>
        </div>
      </div>
      <p v-if="lineError(radio.id) !== ''" class="field-error" role="alert">{{ lineError(radio.id) }}</p>
    </div>
  </DisclosureBox>
</template>
