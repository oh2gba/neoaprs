<script setup lang="ts">
// A row of a layer's box in Settings, Map: the Source list of Aircraft or Ships (`layer.offered`,
// in the daemon's order; a stored source not among them shows as None), or the receiver's address,
// shown only while the choice is an own receiver, with the receiver's state under it
// (lib/receiverstatus.ts); their room is kept while the choice is another. A receiver that has not
// answered yet is looking, so the room is reserved from the first moment. Choosing a source
// switches the layer on in this browser's Layers box. A page of another device has no address field: the
// address is set on the computer NeoAPRS runs on (LOCAL_ONLY of neoaprs/web/access.py); the state stays.
import { computed } from "vue";
import SettingsField from "@/components/SettingsField.vue";
import StatusLine from "@/components/StatusLine.vue";
import { useDaemonContext } from "@/composables/useDaemonContext";
import { useMapLayers } from "@/composables/useMapLayers";
import type { SettingsFormState } from "@/composables/useSettingsForm";
import { addressField, addressRoom, layerKey, layerOf, shownSource, sourceChoices } from "@/lib/layersettings";
import { receiverLook } from "@/lib/receiverstatus";
import { fieldFor, type FieldInfo } from "@/lib/settings";

const props = defineProps<{
  id: string;
  /** the setting's key: map/aircraft, map/aircraft_host, map/ships or map/ships_host */
  fieldKey: string;
  form: SettingsFormState;
}>();

const { settings, map, now, local } = useDaemonContext();
const { draft, errors } = settings;
const own = computed(() => layerKey(props.fieldKey));
/** The layer's row of the topic `map`. */
const layer = computed(() => (own.value ? layerOf(map.value?.layers, own.value.layer) : null));
const model = computed(() => draft[props.fieldKey] ?? "");
const isSource = computed(() => own.value?.role === "source");
/** The address may be changed only on the computer NeoAPRS runs on. */
const offered = computed(() => isSource.value || local.value);
/** The address row and its state are there as their room only (no own receiver chosen): hidden, out of the
 * keyboard's and the reader's way. */
const addressOff = computed(() => addressRoom(props.fieldKey, draft));
const error = computed(() => errors[props.fieldKey] ?? "");
/** The field: a source row has the sources offered; the address row its own words. */
const info = computed<FieldInfo>(() => {
  const base = fieldFor(props.fieldKey);
  if (!own.value) return base;
  return isSource.value
    ? { ...base, choices: sourceChoices(own.value.layer, layer.value?.offered) }
    : addressField(base, props.fieldKey, draft);
});
const shown = computed(() =>
  isSource.value && own.value ? shownSource(model.value, layer.value?.offered, own.value.layer) : model.value,
);
const look = computed(() =>
  own.value ? receiverLook(own.value.layer, layer.value?.receiver ?? null, now.value) : null,
);
const ticks = useMapLayers(map);
const choose = (value: string): void => {
  const layerId = own.value?.layer;
  if (isSource.value && layerId && value !== "none" && value !== shown.value) ticks.setTicked(layerId, true);
  props.form.choose({ [props.fieldKey]: value });
};
/** A typed address follows the typing; a choice is made by `choose`. */
const typed = (text: string): void => {
  if (!isSource.value) settings.edit(props.fieldKey, text);
};
</script>

<template>
  <SettingsField
    v-if="offered"
    :id="id"
    :class="{ 'field-room': addressOff, layerslot: !isSource }"
    :info="info"
    :model-value="shown"
    fallback=""
    :error="error"
    :changed="form.changed(fieldKey)"
    :apply="true"
    :inert="addressOff || undefined"
    :aria-hidden="addressOff || undefined"
    @update:model-value="typed"
    @choose="choose"
    @commit="form.finish(fieldKey, $event)"
    @cancel="settings.cancel(fieldKey)"
  />
  <div
    v-if="!isSource && look"
    class="receiverstatus statusfold statushead statusflat"
    :class="{ 'field-room': addressOff }"
    :inert="addressOff || undefined"
    :aria-hidden="addressOff || undefined"
  >
    <StatusLine :state="look.state" :tone="look.tone" :line="look.line" />
  </div>
</template>
