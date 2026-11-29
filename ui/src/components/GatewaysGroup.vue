<script setup lang="ts">
// The Gateways group of the Repeating tab: first the row that makes a gateway (GatewayAdd), then a
// box for each gateway that is on (GatewayBox), in box order. A gateway that is off is not shown.
// A refused Add shows under the add row until a choice changes or another Add goes; a refused
// Remove shows in its box. Not there while the daemon offers no gateway.
import { computed } from "vue";
import GatewayAdd from "@/components/GatewayAdd.vue";
import GatewayBox from "@/components/GatewayBox.vue";
import SettingsGroup from "@/components/SettingsGroup.vue";
import { useDaemonContext } from "@/composables/useDaemonContext";
import { useRadios } from "@/composables/useRadios";
import type { SettingsFormState } from "@/composables/useSettingsForm";
import { t } from "@/i18n";
import { gatewayOn, gateways, type Gateway } from "@/lib/gateways";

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
}
</script>

<template>
  <SettingsGroup v-if="offered.length > 0" id="gateways" :title="t('digipeater.gateways.title')" :fold="false">
    <GatewayAdd
      :radios="radios.all.value"
      :offered="offered"
      :values="draft"
      :error="refused"
      @add="add"
      @choose="forget"
    />
    <GatewayBox v-for="gateway in on" :key="gateway.enabled" :gateway="gateway" :form="form" />
  </SettingsGroup>
</template>
