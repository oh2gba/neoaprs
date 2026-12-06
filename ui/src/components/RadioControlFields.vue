<script setup lang="ts">
// A radio's control in its box, after the sound card and before Keying (lib/rigcontrol.ts): Radio
// control as one list with Test beside it, then the CAT port and Speed of a model, or the Address of
// the operator's rigctld or flrig (empty: this computer and the program's usual port), and the Mode each
// frequency chosen on the radio's mark also sets (a type with a mark only). The rows keep
// their room whatever the choice, so that a choice moves nothing, and the answer to Test stands on the
// row of Radio control after its button: the frequency and mode the radio reports, or that it does not answer. Each choice is
// stored at once; the Address when it is left or on Enter. The daemon's refusal is under its field; a
// wrong address only marks the Address, so that nothing moves.
import { computed, ref, watch } from "vue";
import SettingsField from "@/components/SettingsField.vue";
import SettingsPort from "@/components/SettingsPort.vue";
import { useDaemonContext } from "@/composables/useDaemonContext";
import { useRadios } from "@/composables/useRadios";
import { useRigModels } from "@/composables/useRigModels";
import type { Settings } from "@/composables/useSettings";
import type { SettingsFormState } from "@/composables/useSettingsForm";
import { t } from "@/i18n";
import { mhzText } from "@/lib/dial";
import { holderOf } from "@/lib/portchoice";
import { type PageRadio, typeOf } from "@/lib/radios";
import {
  modeChoices,
  rigAddress,
  rigChoices,
  rigKind,
  rigModel,
  speedChoices,
  usualAddress,
  withAddress,
} from "@/lib/rigcontrol";
import type { FieldInfo } from "@/lib/settings";
import { boxIds, inputId } from "@/lib/settingsradio";

const props = defineProps<{ radio: PageRadio; settings: Settings; form: SettingsFormState }>();
const { send, ports, now, rigTests } = useDaemonContext();
const { models } = useRigModels();
const radios = useRadios();
const ids = boxIds();
/** How long the answer to Test is shown. */
const ANSWER_MS = 15_000;

const keyOf = (field: string): string => `radio/${props.radio.id}/${field}`;
const rigKey = computed(() => keyOf("rig"));
const portKey = computed(() => keyOf("rig_port"));
const speedKey = computed(() => keyOf("rig_speed"));
const modeKey = computed(() => keyOf("rig_mode"));
/** The type has a mark whose frequency is chosen, and so the Mode. */
const hasMode = computed(() => typeOf(props.radio)?.fields.some((field) => field.key === "rig_mode") ?? false);
const rig = computed(() => props.settings.draft[rigKey.value] ?? "");
const kind = computed(() => rigKind(rig.value));
const model = computed(() => models.value?.find((one) => one.id === rigModel(rig.value)) ?? null);
const holder = computed(() => holderOf(props.radio.id, (id) => radios.byId(id)?.name));

const rigInfo = computed<FieldInfo>(() => ({
  label: t("settings.rig.label"),
  tipLabel: t("settings.rig.tip_label"),
  tip: [t("settings.rig.tip1")],
  kind: "choice",
  choices: rigChoices(models.value, rig.value),
  other: () => (models.value === null ? "" : t("settings.sound_card.gone")),
}));
const portInfo = computed<FieldInfo>(() => ({ label: t("settings.rig.port") }));
const speedInfo = computed<FieldInfo>(() => ({
  label: t("settings.rig.speed"),
  kind: "choice",
  choices: speedChoices(model.value),
}));
const modeInfo = computed<FieldInfo>(() => ({
  label: t("settings.rig.mode"),
  tip: [t("settings.rig.mode_tip1")],
  kind: "choice",
  choices: modeChoices(),
}));
const addressInfo = computed<FieldInfo>(() => ({ label: t("settings.rig.address"), empty: usualAddress(kind.value) }));

/** The address as it is typed; null while the setting's own is shown. */
const addressDraft = ref<string | null>(null);
const address = computed(() => addressDraft.value ?? rigAddress(rig.value));
function commitAddress(): void {
  const typed = address.value;
  addressDraft.value = null;
  const next = withAddress(kind.value, typed);
  if (next !== withAddress(kind.value, rigAddress(rig.value))) props.form.choose({ [rigKey.value]: next });
}
function chooseRig(value: string): void {
  addressDraft.value = null;
  props.form.choose({ [rigKey.value]: value });
}
/** A refusal of the control's setting: under the Address for a program, else under Radio control. */
const rigError = computed(() => props.settings.errors[rigKey.value] ?? "");
const program = computed(() => kind.value === "rigctld" || kind.value === "flrig");

/** The radio's control runs: only then can it be tested. */
const testable = computed(() => props.radio.enabled && props.radio.row.rig !== null);
function test(): void {
  if (testable.value) send({ cmd: "radio_rig_test", radio: props.radio.id });
}
/** When Radio control, the CAT port or Speed last changed: an answer from before is of another control. */
const changedAt = ref(0);
watch(
  () => [rig.value, props.settings.draft[portKey.value], props.settings.draft[speedKey.value]],
  () => (changedAt.value = Date.now()),
);
const answer = computed(() => {
  const told = rigTests.value.get(props.radio.id);
  if (told === undefined || now.value - told.at > ANSWER_MS || told.at <= changedAt.value) return "";
  if (told.code === "radio.transmitting") return t("radio.rig_transmitting");
  if (told.code === "radio.rig_no_answer" || told.hz === null) return t("radio.rig_no_answer");
  const freq = `${mhzText(told.hz, 4)} ${t("dial.unit")}`;
  return t("radio.rig_answers", { freq, mode: told.mode }).trim();
});
</script>

<template>
  <SettingsField
    :id="ids(inputId(rigKey))"
    :info="rigInfo"
    :model-value="rig"
    fallback=""
    :error="program ? '' : rigError"
    :changed="form.changed(rigKey)"
    :apply="true"
    @choose="chooseRig"
  >
    <template #after>
      <button :id="ids(`${inputId(rigKey)}-test`)" class="btn" type="button" :disabled="!testable" @click="test">
        {{ t("settings.rig.test") }}
      </button>
      <span class="rigtest muted" role="status">{{ answer }}</span>
    </template>
  </SettingsField>
  <div class="rigslot">
    <SettingsPort
      v-if="kind === 'hamlib'"
      :id="ids(inputId(portKey))"
      :info="portInfo"
      :model-value="settings.draft[portKey] ?? ''"
      found=""
      :unset="true"
      :ports="ports"
      :holder="holder"
      :error="settings.errors[portKey] ?? ''"
      :changed="form.changed(portKey)"
      @update:model-value="settings.edit(portKey, $event)"
      @choose="form.choose({ [portKey]: $event })"
      @commit="settings.commit([portKey])"
      @cancel="settings.cancel(portKey)"
      @refresh="send({ cmd: 'list_ports', radio: radio.id })"
    />
    <div v-else class="field field-room" aria-hidden="true" inert>
      <label>{{ t("settings.rig.port") }}</label>
      <div class="field-control">
        <select class="input"></select
        ><span class="btn">{{ t("settings.port.refresh") }}</span>
      </div>
    </div>
    <SettingsField
      v-if="program"
      :id="ids(`${inputId(rigKey)}-address`)"
      :info="addressInfo"
      :model-value="address"
      fallback=""
      :error="rigError"
      :quiet="true"
      :changed="addressDraft !== null && addressDraft !== rigAddress(rig)"
      :apply="true"
      @update:model-value="addressDraft = $event"
      @commit="commitAddress"
      @cancel="addressDraft = null"
    />
    <div v-else class="field field-room" aria-hidden="true" inert>
      <label>{{ t("settings.rig.address") }}</label>
      <div class="field-control"><input class="input" tabindex="-1" /></div>
    </div>
  </div>
  <SettingsField
    v-if="kind === 'hamlib'"
    :id="ids(inputId(speedKey))"
    :info="speedInfo"
    :model-value="settings.draft[speedKey] ?? ''"
    fallback=""
    :error="settings.errors[speedKey] ?? ''"
    :changed="form.changed(speedKey)"
    :apply="true"
    @choose="form.choose({ [speedKey]: $event })"
  />
  <div v-else class="field field-room" aria-hidden="true" inert>
    <label>{{ t("settings.rig.speed") }}</label>
    <div class="field-control">
      <select class="input">
        <option>{{ t("settings.default_placeholder") }}</option>
      </select>
    </div>
  </div>
  <template v-if="hasMode">
    <SettingsField
      v-if="kind !== ''"
      :id="ids(inputId(modeKey))"
      :info="modeInfo"
      :model-value="settings.draft[modeKey] ?? ''"
      fallback=""
      :error="settings.errors[modeKey] ?? ''"
      :changed="form.changed(modeKey)"
      :apply="true"
      @choose="form.choose({ [modeKey]: $event })"
    />
    <div v-else class="field field-room" aria-hidden="true" inert>
      <label>{{ t("settings.rig.mode") }}</label>
      <div class="field-control">
        <select class="input">
          <option>{{ t("settings.rig.mode_leave") }}</option>
        </select>
      </div>
    </div>
  </template>
</template>

<style scoped>
/* the CAT port and the Address in one place, the one not chosen keeping its room: the row is as high
   as the higher of the two whatever the choice */
.rigslot {
  display: grid;
  margin: 6px 0;
}
.rigslot > * {
  grid-area: 1 / 1;
  margin: 0;
}
/* the answer to Test stands after its button, in a room kept whether it is there or not; on a phone the
   button has the line under the list and the answer the rest of that line */
.rigtest {
  flex: 0 0 9em;
  min-width: 0;
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}
.size-phone .rigtest {
  order: 2;
  flex: 1 1 0;
}
.size-phone .field-control > .input ~ .btn:has(+ .rigtest) {
  margin-right: 0;
}
</style>
