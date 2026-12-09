<script setup lang="ts">
// The box of one radio in the Radio group (also in the setup guide), folding by its arrow.
// It holds, in order: Enable, Name and Remove (when the station has several radios), and while the
// radio is on its Radio type, its Path (a type that sends), the status line, the rows that open
// (Spectrum, PSK Reporter, Terminal, Timetable, each where the type has it) and last Set-up: the type's fields
// (the sound card and the keying first), Find, Tune, the levels and the suggested frequencies of a
// Mercury radio without a control (with one they are on its mark's menu). Set-up opens by itself
// while the radio is not connected or a field in it has a complaint, and when the page leads to a
// control inside it.
// Settings are the radio's own (`radio/3/port`); `radio_change` sends Enable, type and name.
// The daemon's refusal appears under the field it is about, in the box that asked last.
// Ids and fold state come from lib/settingsradio.ts BOX_IDS.
import { computed, nextTick, ref, watch } from "vue";
import DisclosureBox from "@/components/DisclosureBox.vue";
import FindRadioRow from "@/components/FindRadioRow.vue";
import HfFrequencies from "@/components/HfFrequencies.vue";
import HfLevelRow from "@/components/HfLevelRow.vue";
import HfScope from "@/components/HfScope.vue";
import HfTuneRow from "@/components/HfTuneRow.vue";
import PskReportRows from "@/components/PskReportRows.vue";
import RadioStatus from "@/components/RadioStatus.vue";
import SoundCardLevel from "@/components/SoundCardLevel.vue";
import SettingsBox from "@/components/SettingsBox.vue";
import SettingsField from "@/components/SettingsField.vue";
import SettingsPath from "@/components/SettingsPath.vue";
import SettingsRadioFields from "@/components/SettingsRadioFields.vue";
import SetupPart from "@/components/SetupPart.vue";
import TimetableFold from "@/components/TimetableFold.vue";
import TncTerminal from "@/components/TncTerminal.vue";
import TwoWords from "@/components/TwoWords.vue";
import { useDaemonContext } from "@/composables/useDaemonContext";
import { useRadios } from "@/composables/useRadios";
import type { Settings } from "@/composables/useSettings";
import type { SettingsFormState } from "@/composables/useSettingsForm";
import { useSure } from "@/composables/useSure";
import { t } from "@/i18n";
import { errorReason } from "@/i18n/errortext";
import { isPrintable } from "@/lib/messages";
import { KIND_WORDS, recommendedFor, typeOf, type PageRadio } from "@/lib/radios";
import { FIELDS, fieldFor, type FieldInfo } from "@/lib/settings";
import {
  askedOn,
  boxIds,
  boxKeys,
  setupKeys,
  boxTitle,
  fieldOfKey,
  radioElementId,
  boxTypeChoices,
  chosenType,
  typeValue,
  unnamed,
  type Asked,
} from "@/lib/settingsradio";
import { LIMITS } from "@/protocol/lists";
import type { RadioChangeCommand } from "@/protocol/protocol";

const props = withDefaults(
  defineProps<{
    radio: PageRadio;
    settings: Settings;
    form: SettingsFormState;
    defaults: Record<string, string>;
    /**
     * the station has several radios: the box has Name and Remove, and its legend is the name typed
     */
    named?: boolean;
    /** it is the only radio on: its Enable is greyed and its Remove off */
    only?: boolean;
    /** Tune, the transmit level and the scope (the guide leaves them out) */
    tools?: boolean;
  }>(),
  { named: false, only: false, tools: true },
);
/** `pending`: the tick of the radio on its way to the daemon (null once answered or refused). */
const emit = defineEmits<{ pending: [enabled: boolean | null] }>();
const context = useDaemonContext();
const { send, now, lastError, connection, status } = context;
const radios = useRadios();
/** The ids of the place the box is in (the Settings tab or the setup guide). */
const ids = boxIds();

/** What the operator changed and the daemon has not confirmed yet: the tick, the type, the name. */
interface Pending {
  enabled?: boolean;
  type?: PageRadio["type"];
  /** with the type: a TNC's band */
  onHf?: boolean;
  name?: string;
}
const pending = ref<Pending>({});
const enabled = computed(() => pending.value.enabled ?? props.radio.enabled);
const type = computed(() => pending.value.type ?? props.radio.type);
/** A TNC's band: on HF while its `on_hf` is true. */
const onHfOf = (radio: PageRadio): boolean => radio.settings["on_hf"] === "true";
const onHf = computed(() => pending.value.onHf ?? onHfOf(props.radio));
const connected = computed(() => props.radio.row.state === "connected");
const fields = computed(() => boxKeys({ ...props.radio, type: type.value }));
const can = computed(() => props.radio.row.can);
/** A type that reports to PSK Reporter (the Mercury radio) has the tick and the dial. */
const reports = computed(() => typeOf({ type: type.value })?.fields.some((f) => f.key === "psk_report") ?? false);
/** The radio has a control, which offers the suggested frequencies on its mark. */
const controlled = computed(
  () => props.radio.row.rig !== null || (props.settings.draft[`radio/${props.radio.id}/rig`] ?? "") !== "",
);
/** A radio whose frequency its control sets has a timetable. */
const timetabled = computed(
  () =>
    controlled.value &&
    can.value.dial &&
    (typeOf({ type: type.value })?.fields.some((f) => f.key === "timetable") ?? false),
);
/** Find my radio is offered for a radio with a serial line. */
const findable = computed(() => can.value.find);

/** The change the page asked last, and the daemon's refusal of it. */
type Part = Asked["part"];
const asked = askedOn(context);
const refusal = ref<{ part: Part; text: string } | null>(null);
function change(part: Part, values: Omit<RadioChangeCommand, "cmd" | "radio">, shown: Pending = {}): void {
  refusal.value = null;
  asked.value = { radio: props.radio.id, part };
  pending.value = { ...pending.value, [part]: values[part], ...shown };
  // not sent: the box shows the daemon's value again once the change has been drawn
  if (!send({ cmd: "radio_change", radio: props.radio.id, ...values })) void nextTick(() => settle(part));
}
function settle(part: Part): void {
  const { [part]: _gone, ...rest } = pending.value;
  if (part === "type") delete rest.onHf;
  pending.value = rest;
  if (asked.value?.radio === props.radio.id && asked.value.part === part) asked.value = null;
}
watch(lastError, (toast) => {
  const mine = asked.value;
  if (toast === null || toast.cmd !== "radio_change" || mine?.radio !== props.radio.id) return;
  refusal.value = { part: mine.part, text: errorReason(toast, radios) };
  settle(mine.part);
});
// the row confirms what was asked: show the daemon's value again
watch(
  () => props.radio,
  (radio) => {
    const asking = pending.value;
    if (asking.enabled !== undefined && radio.enabled === asking.enabled) settle("enabled");
    if (asking.type !== undefined && radio.type === asking.type && (asking.onHf ?? onHfOf(radio)) === onHfOf(radio))
      settle("type");
    if (asking.name !== undefined && radio.row.name === asking.name) settle("name");
  },
);
// a change lost with the connection is never confirmed: show the daemon's value again
watch(connection, (state) => {
  if (state !== "open")
    for (const part of ["enabled", "type", "name"] as const) if (pending.value[part] !== undefined) settle(part);
});
watch(
  () => pending.value.enabled,
  (tick) => emit("pending", tick ?? null),
);
const refused = (part: Part): string => (refusal.value?.part === part ? refusal.value.text : "");

/** The Enable of the radio. */
const enableInfo = computed<FieldInfo>(() => {
  const own = FIELDS[`${props.radio.kind}/enabled`] ?? { label: t("settings.enable.label"), kind: "bool" };
  return props.only ? { ...own, title: t("settings.enable.only_radio_title") } : own;
});
function tick(text: string): void {
  change("enabled", { enabled: text === "true" });
}

/** The radio's own path, for a type whose frames carry one; null for none. */
const pathKey = computed(() =>
  typeOf({ type: type.value })?.allowed.paths === true ? `radio/${props.radio.id}/path` : null,
);
/** What Default sends on the radio: its type's path, else the station's (WIDE2-2). */
const recommended = computed(() => recommendedFor(props.radio, LIMITS.path.default));

/** The Radio type of the radio: the types of its kind, a Packet radio's on each band. */
const typeInfo = computed<FieldInfo>(() => ({
  ...(FIELDS[props.radio.kind === "hf" ? "hf/profile" : "tnc/profile"] ?? { label: t("settings.profile.label") }),
  kind: "choice",
  choices: boxTypeChoices(props.radio.kind, status.value?.unavailable_types),
}));
/** The radio's line in Radio type: its type, a TNC's on its band. */
const typeChoice = computed(() => typeValue(type.value, onHf.value));
/** A type chosen in Radio type is sent with a TNC's band where that differs from the one stored. */
function choose(value: string): void {
  const { type: key, onHf: hf } = chosenType(value);
  const chosen = typeOf({ type: key })?.key;
  if (chosen === undefined || value === typeValue(props.radio.type, onHfOf(props.radio))) return;
  const [band, shown] = hf === undefined || hf === onHfOf(props.radio) ? [{}, {}] : [{ on_hf: hf }, { onHf: hf }];
  change("type", { ...(chosen === props.radio.type ? {} : { type: chosen }), ...band }, { type: chosen, ...shown });
}

/**
 * The Name: sent when the field is left or Enter is pressed; follows the daemon while not edited.
 */
const name = ref(props.radio.row.name);
const nameProblem = ref("");
watch(
  () => props.radio.row.name,
  (now, before) => {
    if (name.value === before) name.value = now;
  },
);
const max = LIMITS.radio.nameMax;
const nameInfo = computed<FieldInfo>(() => ({
  label: t("radio.name"),
  maxLength: max,
  empty: unnamed(props.radio),
  tipLabel: t("radio.name.tip_label"),
  tip: [t("radio.name.tip1")],
}));
/** Whether another radio already has this name (or, without one, this label), case folded. */
const taken = (typed: string): boolean =>
  typed !== "" &&
  radios.all.value.some(
    (other) => !other.removed && other.id !== props.radio.id && other.name.toLowerCase() === typed.toLowerCase(),
  );
/**
 * Whether a name has the form of an unnamed radio's label (a kind word alone or with a number, case
 * folded). The daemon refuses these too (`radio.name_label`); a band name such as "20 m" is a name.
 */
const labelLike = (typed: string): boolean => {
  const folded = typed.toLowerCase().replace(/ \d+$/, "");
  return Object.values(KIND_WORDS).some((id) => t(id).toLowerCase() === folded);
};
function rename(): void {
  const typed = name.value.trim();
  if (typed === props.radio.row.name || typed === pending.value.name) return void (name.value = typed);
  if (typed.length > max || !isPrintable(typed))
    return void (nameProblem.value = t("error.radio.name_form", { name: typed, max }));
  if (taken(typed)) return void (nameProblem.value = t("error.radio.name_taken", { name: typed }));
  if (labelLike(typed)) return void (nameProblem.value = t("error.radio.name_label", { name: typed }));
  nameProblem.value = "";
  name.value = typed;
  change("name", { name: typed });
}
function unrename(): void {
  name.value = props.radio.row.name;
  nameProblem.value = "";
  if (refusal.value?.part === "name") refusal.value = null;
}
function typing(text: string): void {
  name.value = text;
  nameProblem.value = "";
  if (refusal.value?.part === "name") refusal.value = null;
}

const sure = useSure<"remove">();
const remove = (): void => sure.press("remove", () => send({ cmd: "radio_remove", radio: props.radio.id }));

/** A key has a complaint or a question. */
const askedOf = (key: string): boolean =>
  (props.settings.errors[key] ?? "") !== "" || props.form.question.value?.key === key;
/** A setting of Set-up has a complaint, a question or the daemon's refusal of the type. */
const troubled = computed(
  () => setupKeys({ ...props.radio, type: type.value }).some(askedOf) || refusal.value?.part === "type",
);
/** The box opens by itself when the radio is on and not connected, or something in it is wrong. */
const look = computed(
  () =>
    (enabled.value && !connected.value) ||
    troubled.value ||
    refusal.value !== null ||
    nameProblem.value !== "" ||
    (pathKey.value !== null && askedOf(pathKey.value)),
);
const gainKey = computed(() => `radio/${props.radio.id}/tx_gain_db`);
const hasGain = computed(() => can.value.tx_gain && gainKey.value in props.settings.values.value);
const setupOpen = computed(() => !connected.value || troubled.value);
/** What Set-up holds for this type; a type with none of it has no Set-up. */
const frequencies = computed(() => can.value.frequencies && props.radio.row.modem !== null && !controlled.value);
/** The level rows of Set-up: the tuning tone, the receive level and the transmit level. */
const levels = computed(() => props.tools && (can.value.tune || can.value.rx_level || hasGain.value));
/** The kinds of rows Set-up holds; with two or more they are parted by a line with a word. */
const parted = computed(
  () =>
    [
      fields.value.some((key) => fieldOfKey(key) === "sound_card"),
      fields.value.some((key) => fieldOfKey(key) === "tcp_host"),
      can.value.rig_control,
      fields.value.some((key) => fieldOfKey(key) === "keying"),
      levels.value,
    ].filter(Boolean).length > 1,
);
const setupHas = computed(
  () => fields.value.length > 0 || findable.value || can.value.rig_control || frequencies.value || levels.value,
);
/** The page leads to a control inside Set-up (lib/attention.ts REVEAL_EVENT): it opens first. */
function reveal(event: Event): void {
  if (event.currentTarget instanceof HTMLDetailsElement) event.currentTarget.open = true;
}
const foldId = computed(() => ids(`radio-${props.radio.id}`));
</script>

<template>
  <SettingsBox
    :title="boxTitle(radio, named)"
    :fold-id="foldId"
    :show="look"
    :data-radio="radio.id"
    :data-radio-name="radios.several.value ? radio.name : undefined"
    :data-radio-type="type"
  >
    <SettingsField
      :id="ids(radioElementId(radio, 'enabled'))"
      class="radioenable"
      :info="enableInfo"
      :model-value="String(enabled)"
      fallback=""
      :error="refused('enabled')"
      :changed="false"
      :apply="true"
      :disabled="only"
      @choose="tick"
    />
    <SettingsField
      v-if="named"
      :id="ids(radioElementId(radio, 'name'))"
      class="radioname"
      :info="nameInfo"
      :model-value="name"
      fallback=""
      :error="nameProblem || refused('name')"
      :changed="name !== radio.row.name"
      :apply="true"
      @update:model-value="typing"
      @commit="rename"
      @cancel="unrename"
    >
      <template #after>
        <button
          :id="ids(radioElementId(radio, 'remove'))"
          class="btn"
          :class="{ danger: sure.armed.value === 'remove' }"
          type="button"
          :disabled="only"
          @click="remove"
        >
          <TwoWords :second="sure.armed.value === 'remove'">
            <template #first>{{ t("radio.remove") }}</template>
            <template #second>{{ t("radio.remove_sure") }}</template>
          </TwoWords>
        </button>
      </template>
    </SettingsField>
    <template v-if="enabled">
      <SettingsField
        :id="ids(radioElementId(radio, 'type'))"
        :info="typeInfo"
        :model-value="typeChoice"
        fallback=""
        :error="refused('type')"
        :changed="false"
        :apply="true"
        @choose="choose"
      />
      <SettingsPath
        v-if="pathKey !== null"
        :id="ids(radioElementId(radio, 'path'))"
        :info="fieldFor(pathKey)"
        :model-value="settings.draft[pathKey] ?? ''"
        :error="settings.errors[pathKey] ?? ''"
        :changed="form.changed(pathKey)"
        :recommended="recommended"
        :radio="radio.id"
        @update:model-value="settings.edit(pathKey, $event)"
        @choose="form.choose({ [pathKey]: $event })"
        @commit="form.finish(pathKey, $event)"
        @cancel="settings.cancel(pathKey)"
      />
      <RadioStatus :row="radio.row" :now="now" />
      <HfScope v-if="tools && can.scope" :radio="radio.id" :card="{ radio, form }" />
      <PskReportRows
        v-if="reports"
        :radio="radio"
        :settings="settings"
        :form="form"
        :open="askedOf(`radio/${radio.id}/psk_report`) || askedOf(`radio/${radio.id}/dial`)"
      />
      <TncTerminal v-if="radio.row.can.terminal" :tnc="radio.row" />
      <TimetableFold v-if="timetabled" :radio="radio" :settings="settings" :form="form" />
      <DisclosureBox
        v-if="setupHas"
        class="radiosetup"
        :title="t('settings.radio.setup')"
        :open="setupOpen"
        @neoaprs-reveal="reveal"
      >
        <SettingsRadioFields
          :keys="fields"
          :settings="settings"
          :form="form"
          :defaults="defaults"
          :radio="radio"
          :parted="parted"
        />
        <FindRadioRow v-if="findable" :id="ids(radioElementId(radio, 'find'))" />
        <template v-if="levels">
          <SetupPart v-if="parted" :word="t('settings.part.level')" />
          <HfTuneRow v-if="can.tune" :id="ids(radioElementId(radio, 'tune'))" :radio="radio" />
          <SoundCardLevel v-if="can.rx_level" :radio="radio" :form="form" />
          <HfLevelRow
            v-if="hasGain"
            :id="ids(radioElementId(radio, 'txlevel'))"
            :settings="settings"
            :form="form"
            :radio="radio"
            :setting-key="gainKey"
          />
        </template>
        <HfFrequencies v-if="frequencies" :radio="radio" />
      </DisclosureBox>
    </template>
  </SettingsBox>
</template>
