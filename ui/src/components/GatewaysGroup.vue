<script setup lang="ts">
// The Gateways group of the Repeating tab: first the row that makes a gateway (GatewayAdd), then a
// box for each gateway that is on (GatewayBox), in box order. A gateway that is off is not shown.
// Not there while the daemon offers no gateway.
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
/** A refusal of a gateway's Enable, shown under the add row. */
const refused = computed(() => offered.value.map((gateway) => errors[gateway.enabled] ?? "").find(Boolean) ?? "");
const add = (gateway: Gateway): void => settings.change({ [gateway.enabled]: "true" });
</script>

<template>
  <SettingsGroup v-if="offered.length > 0" id="gateways" :title="t('digipeater.gateways.title')" :fold="false">
    <GatewayAdd :radios="radios.all.value" :offered="offered" :values="draft" :error="refused" @add="add" />
    <GatewayBox v-for="gateway in on" :key="gateway.enabled" :gateway="gateway" :form="form" />
  </SettingsGroup>
</template>
