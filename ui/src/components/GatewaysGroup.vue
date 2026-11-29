<script setup lang="ts">
// The Gateways group of the Repeating tab: first the row that makes a gateway (GatewayAdd), then a
// box for each gateway that is on (GatewayBox), in box order. A gateway that is off is not shown.
// A refused Add shows under the add row until a choice changes or another Add goes; a refused
// Remove shows in its box. A box removed under the pointer keeps its room, empty, until the pointer
// leaves the group or the focus leaves it, so that the next box does not slide under the pointer.
// After Add the focus is on the new gateway's Call, after Remove on the add row's first choice. Not
// there while the daemon offers no gateway.
import { computed, nextTick, ref, watch } from "vue";
import GatewayAdd from "@/components/GatewayAdd.vue";
import GatewayBox from "@/components/GatewayBox.vue";
import SettingsGroup from "@/components/SettingsGroup.vue";
import { useDaemonContext } from "@/composables/useDaemonContext";
import { useRadios } from "@/composables/useRadios";
import type { SettingsFormState } from "@/composables/useSettingsForm";
import { t } from "@/i18n";
import { gatewayOn, gateways, type Gateway } from "@/lib/gateways";
import { inputId } from "@/lib/settingsradio";

defineProps<{ form: SettingsFormState }>();
const { settings } = useDaemonContext();
const { draft, errors } = settings;
const radios = useRadios();
const offered = computed(() => gateways(radios.all.value, draft));
const on = computed(() => offered.value.filter((gateway) => gatewayOn(gateway, draft)));
const off = computed(() => offered.value.filter((gateway) => !gatewayOn(gateway, draft)));
/** A refusal of the Enable of a gateway that is off, shown under the add row. */
const refused = computed(() => off.value.map((gateway) => errors[gateway.enabled] ?? "").find(Boolean) ?? "");
function forget(): void {
  for (const gateway of off.value) if (errors[gateway.enabled]) settings.cancel(gateway.enabled);
}
function add(gateway: Gateway): void {
  forget();
  settings.change({ [gateway.enabled]: "true" });
  void nextTick(() => document.getElementById(inputId(gateway.ssid))?.focus());
}
const removed = (): void => void nextTick(() => document.getElementById("gateway-add-first")?.focus());

/** The boxes of gateways removed while the pointer is over the group, kept in their place. */
const held = ref<ReadonlySet<string>>(new Set());
let pointed = false;
watch(
  () => on.value.map((gateway) => gateway.enabled),
  (now, was) => {
    const gone = pointed ? was.filter((key) => !now.includes(key)) : [];
    held.value = new Set([...held.value, ...gone].filter((key) => !now.includes(key)));
  },
);
const shown = computed(() => offered.value.filter((g) => gatewayOn(g, draft) || held.value.has(g.enabled)));
function release(): void {
  pointed = false;
  if (held.value.size > 0) held.value = new Set();
}
function left(event: FocusEvent): void {
  const into = event.relatedTarget;
  if (!(into instanceof Node) || !(event.currentTarget as Element).contains(into)) release();
}
</script>

<template>
  <SettingsGroup
    v-if="offered.length > 0"
    id="gateways"
    :title="t('digipeater.gateways.title')"
    :fold="false"
    @pointerenter="pointed = true"
    @pointerleave="release"
    @focusout="left"
  >
    <GatewayAdd
      :radios="radios.all.value"
      :offered="offered"
      :values="draft"
      :error="refused"
      @add="add"
      @choose="forget"
    />
    <GatewayBox
      v-for="gateway in shown"
      :key="gateway.enabled"
      :gateway="gateway"
      :form="form"
      :held="held.has(gateway.enabled)"
      @removed="removed"
    />
  </SettingsGroup>
</template>
