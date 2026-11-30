<script setup lang="ts">
// A gateway that is on, in the Gateways group of the Repeating tab: a box with its two radios in
// the legend, the (i) that shows how it works (PairInfo) and the button that removes it; its Call
// (a choice of free calls), the path a sender puts in (the call, as text to select) and its status
// row. Removing asks nothing: the daemon keeps the call for when it is added again; a refusal of it
// shows at the top of the box.
import { computed } from "vue";
import DigipeaterStatus from "@/components/DigipeaterStatus.vue";
import IconButton from "@/components/IconButton.vue";
import PairInfo from "@/components/PairInfo.vue";
import SettingsBox from "@/components/SettingsBox.vue";
import SettingsField from "@/components/SettingsField.vue";
import { useDaemonContext } from "@/composables/useDaemonContext";
import type { SettingsFormState } from "@/composables/useSettingsForm";
import { t } from "@/i18n";
import { gatewayView, type Gateway } from "@/lib/gateways";
import { fieldFor } from "@/lib/settings";
import { inputId } from "@/lib/settingsradio";

const props = defineProps<{ gateway: Gateway; form: SettingsFormState; held?: boolean }>();
const emit = defineEmits<{ removed: [] }>();
const { settings } = useDaemonContext();
const { draft, errors } = settings;
const view = computed(() => gatewayView(props.gateway, draft));
const ssid = computed(() => props.gateway.ssid);
function remove(): void {
  settings.change({ [props.gateway.enabled]: "false" });
  emit("removed");
}
</script>

<template>
  <SettingsBox
    class="gateway"
    :title="t('settings.pair.legend', { first: view.first, second: view.second })"
    :data-gateway="gateway.enabled"
    :class="{ held }"
    :inert="held || undefined"
    :aria-hidden="held || undefined"
  >
    <template #legend>
      <PairInfo :first="view.first" :second="view.second" :call="view.call" :slow="view.slow" />
      <IconButton
        kind="delete"
        class="gateway-remove"
        title=""
        :label="t('digipeater.gateways.remove', { first: view.first, second: view.second })"
        @click="remove"
      />
    </template>
    <p v-if="errors[gateway.enabled]" class="field-error" role="alert">{{ errors[gateway.enabled] }}</p>
    <SettingsField
      :id="inputId(ssid)"
      :info="fieldFor(ssid, draft)"
      :model-value="draft[ssid] ?? ''"
      fallback=""
      :error="errors[ssid] ?? ''"
      :changed="form.changed(ssid)"
      :apply="true"
      @update:model-value="settings.edit(ssid, $event)"
      @choose="form.choose({ [ssid]: $event })"
      @commit="form.finish(ssid, $event)"
      @cancel="settings.cancel(ssid)"
    />
    <div class="field">
      <span class="field-label">{{ t("digipeater.sender_path") }}</span>
      <div class="field-control">
        <span class="mono sender-path">{{ view.call }}</span>
      </div>
    </div>
    <DigipeaterStatus :pair="view.link" />
  </SettingsBox>
</template>

<style scoped>
/* a box removed under the pointer: its room, empty (GatewaysGroup) */
.gateway.held {
  visibility: hidden;
}
.gateway :deep(legend) {
  display: flex;
  align-items: center;
  gap: 6px;
}
</style>
