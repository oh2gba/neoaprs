<script setup lang="ts">
// A Mercury radio's reports to PSK Reporter, a row of its box that opens (DisclosureBox, as Spectrum
// and Terminal): Enable (`radio/<id>/psk_report`) and, for a radio without a control, the dial it is tuned to
// (`radio/<id>/dial`, in Hz), chosen by DialSelect and DialNumber: a
// suggested dial of the box, or Other and the number). With a control the radio's mark in the top bar
// is where the frequency is chosen, and the box has no dial rows. Last the status of the reports
// (PskReportStatus), its room kept while the tick is off; the row opens by itself for a complaint (`open`) or
// a number that is no dial, as the Internet group's. Empty until one is chosen;
// while the tick is off the dial is greyed and keeps its place. What the box shows is what is stored:
// a choice at once, Other with no number yet or a number that is no dial (below
// LIMITS.radio.dialMinMhz too) as an empty dial, a number that is one when it is finished. A stored
// dial the list no longer has shows as Other with its number.
import { computed, ref } from "vue";
import DialNumber from "@/components/DialNumber.vue";
import DialSelect from "@/components/DialSelect.vue";
import DisclosureBox from "@/components/DisclosureBox.vue";
import PskReportStatus from "@/components/PskReportStatus.vue";
import SettingsField from "@/components/SettingsField.vue";
import type { Settings } from "@/composables/useSettings";
import type { SettingsFormState } from "@/composables/useSettingsForm";
import { useDaemonContext } from "@/composables/useDaemonContext";
import { t } from "@/i18n";
import type { PageRadio } from "@/lib/radios";
import type { FieldInfo } from "@/lib/settings";
import { boxIds, inputId } from "@/lib/settingsradio";
import { OTHER_DIAL, dialAtLeast, numberOfDial } from "@/lib/dials";
import { LIMITS } from "@/protocol/lists";

const props = defineProps<{ radio: PageRadio; settings: Settings; form: SettingsFormState; open?: boolean }>();
const ids = boxIds();
const { pskReporter } = useDaemonContext();
const reporting = computed(() => pskReporter.value?.radios[String(props.radio.id)]);
const tickKey = computed(() => `radio/${props.radio.id}/psk_report`);
const dialKey = computed(() => `radio/${props.radio.id}/dial`);
/** The radio has a control: its frequency is chosen on its mark. */
const controlled = computed(
  () => props.radio.row.rig !== null || (props.settings.draft[`radio/${props.radio.id}/rig`] ?? "") !== "",
);
const on = computed(() => (props.settings.draft[tickKey.value] ?? "") === "true");
const frequencies = computed(() => props.radio.row.modem?.frequencies ?? []);
/** A dial in Hz as the suggested frequencies write it (`28.1800 MHz USB`), and back. */
const dialOfHz = (hz: string): string => (hz === "" ? "" : `${(Number(hz) / 1e6).toFixed(4)} MHz USB`);
const hzOfDial = (dial: string): string => (dial === "" ? "" : String(Math.round(parseFloat(dial) * 1e6)));
/** The stored dial as the list writes it, the list's sideband kept; else as USB. */
const stored = computed(() => {
  const hz = props.settings.draft[dialKey.value] ?? "";
  return frequencies.value.find((f) => hz !== "" && hzOfDial(f.dial) === hz)?.dial ?? dialOfHz(hz);
});
/** The number being typed after Other was chosen; null while the box shows the stored dial. */
const typing = ref<string | null>(null);
const typed = computed(
  () => typing.value !== null || (stored.value !== "" && !frequencies.value.some((f) => f.dial === stored.value)),
);
const dial = computed(() => typing.value ?? (typed.value ? numberOfDial(stored.value) : stored.value));
const tickInfo = computed<FieldInfo>(() => ({
  label: t("settings.enable.label"),
  name: t("settings.psk_report.box"),
  kind: "bool",
  tipLabel: t("settings.psk_report.tip_label"),
  tip: [t("settings.psk_report.tip1")],
}));

const least = LIMITS.radio.dialMinMhz;
const wrong = computed(() => typed.value && dial.value.trim() !== "" && dialAtLeast(dial.value, least) === null);
function store(value: string): void {
  if (value !== stored.value) props.form.choose({ [dialKey.value]: hzOfDial(value) });
}
function choose(value: string): void {
  if (value !== OTHER_DIAL) {
    typing.value = null;
    return store(value);
  }
  typing.value = typed.value ? dial.value : "";
  store(dialAtLeast(typing.value, least) ?? "");
}
/** The number is finished: stored if it is a dial, else the dial is emptied; the field keeps its row. */
function finish(): void {
  if (typing.value === null) return;
  const found = dialAtLeast(typing.value, least);
  if (found !== null) typing.value = numberOfDial(found);
  store(found ?? "");
}
</script>

<template>
  <DisclosureBox class="pskfold" :title="t('settings.psk_report.box')" :open="open || wrong">
    <SettingsField
      :id="ids(inputId(tickKey))"
      :info="tickInfo"
      :model-value="String(on)"
      fallback=""
      :error="settings.errors[tickKey] ?? ''"
      :changed="form.changed(tickKey)"
      :apply="true"
      @choose="form.choose({ [tickKey]: $event })"
    />
    <template v-if="!controlled">
      <DialSelect
        :id="ids(inputId(dialKey))"
        :frequencies="frequencies"
        :choice="typed ? OTHER_DIAL : dial"
        :disabled="!on"
        :blank="true"
        @choose="choose"
      />
      <DialNumber
        :id="ids(`${inputId(dialKey)}-number`)"
        :number="typed ? dial : numberOfDial(dial)"
        :typed="typed"
        :wrong="wrong"
        :disabled="!on"
        :apply="true"
        @update:number="typing = $event"
        @commit="finish"
      />
    </template>
    <PskReportStatus
      :row="reporting"
      :class="{ 'field-room': !on }"
      :inert="!on || undefined"
      :aria-hidden="!on || undefined"
    />
  </DisclosureBox>
</template>
