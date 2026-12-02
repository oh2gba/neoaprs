<script setup lang="ts">
// The Gateway group of the Repeating tab: one row of two lists, First radio and Second radio, each
// with None; the second leaves out the first. Both chosen, the two radios are the station's gateway at
// once (the pair's key true, the gateway before it false); None in either switches it off. The group's
// (i) says what crosses (PairInfo); the gateway's status row is under the row while it is on. A refusal
// shows under the row, the lists back at the gateway in force (None for none). Each list's name holds
// the row's visible label too (WCAG 2.5.3, label in name). Not there while the daemon offers no gateway.
import { computed, ref, watch } from "vue";
import DigipeaterStatus from "@/components/DigipeaterStatus.vue";
import PairInfo from "@/components/PairInfo.vue";
import SettingsGroup from "@/components/SettingsGroup.vue";
import { useDaemonContext } from "@/composables/useDaemonContext";
import { useRadios } from "@/composables/useRadios";
import { t } from "@/i18n";
import { gatewayChanges, gatewayInForce, gatewayView, gateways, radioChoices } from "@/lib/gateways";
import type { RadioId } from "@/lib/radios";
import { boxTitle } from "@/lib/settingsradio";
import { LIMITS } from "@/protocol/lists";

const { settings } = useDaemonContext();
const { draft, errors } = settings;
const radios = useRadios();
const offered = computed(() => gateways(radios.all.value, draft));
const inForce = computed(() => gatewayInForce(offered.value, draft));
const first = ref<RadioId | null>(null);
const second = ref<RadioId | null>(null);
// The lists show the gateway in force, in the order they were chosen in when it is the one chosen.
watch(
  inForce,
  (now) => {
    if (now === undefined) {
      if (first.value !== null && second.value !== null) second.value = null;
      return;
    }
    const ids = [now.first.id, now.second.id];
    if (first.value === null || second.value === null || !ids.includes(first.value) || !ids.includes(second.value))
      [first.value, second.value] = ids as [RadioId, RadioId];
  },
  { immediate: true },
);
const firstChoices = computed(() => radioChoices(radios.all.value, offered.value, null));
const secondChoices = computed(() => radioChoices(radios.all.value, offered.value, first.value));
// a radio that is no longer offered (removed, off) is let go
watch([firstChoices, secondChoices], ([firsts, seconds]) => {
  if (!firsts.some((radio) => radio.id === first.value)) first.value = null;
  if (!seconds.some((radio) => radio.id === second.value)) second.value = null;
});
const view = computed(() => {
  const shown = inForce.value ?? offered.value[0];
  return shown === undefined ? undefined : gatewayView(shown);
});
// the scenes need a call: a placeholder stands in while the station has none
const call = computed(() => draft["station/call"]?.trim() || LIMITS.call.placeholders[1]);
/** A refusal of a pair's key, shown under the row. */
const refused = computed(() => offered.value.map((gateway) => errors[gateway.enabled] ?? "").find(Boolean) ?? "");
// a refusal with no gateway before it puts both lists back at None
watch(refused, (now) => {
  if (now !== "" && inForce.value === undefined) [first.value, second.value] = [null, null];
});
const idOf = (text: string): RadioId | null => (text === "" ? null : Number(text));

function pick(which: "first" | "second", event: Event): void {
  const id = idOf((event.target as HTMLSelectElement).value);
  if (which === "first") {
    first.value = id;
    if (second.value === id) second.value = null;
  } else second.value = id;
  for (const gateway of offered.value) if (errors[gateway.enabled]) settings.cancel(gateway.enabled);
  const changes = gatewayChanges(offered.value, draft, first.value, second.value);
  if (Object.keys(changes).length > 0) settings.change(changes);
}
</script>

<template>
  <SettingsGroup v-if="offered.length > 0 && view" id="gateways" :title="t('digipeater.gateway.title')" :fold="false">
    <template #legend
      >{{ " " }}<PairInfo :first="view.first" :second="view.second" :call="call" :slow="view.slow"
    /></template>
    <div class="field gateway-row" :class="{ invalid: refused !== '' }">
      <span id="gateway-radios-label" class="field-label">{{ t("digipeater.gateway.radios") }}</span>
      <span id="gateway-first-name" class="sr-only">{{ t("digipeater.gateways.first") }}</span>
      <span id="gateway-second-name" class="sr-only">{{ t("digipeater.gateways.second") }}</span>
      <div class="field-control" role="group" aria-labelledby="gateway-radios-label">
        <select
          id="gateway-first"
          class="input"
          aria-labelledby="gateway-radios-label gateway-first-name"
          :value="first === null ? '' : String(first)"
          @change="pick('first', $event)"
        >
          <option value="">{{ t("digipeater.gateway.none") }}</option>
          <option v-for="radio in firstChoices" :key="radio.id" :value="String(radio.id)">
            {{ boxTitle(radio, true) }}
          </option>
        </select>
        <select
          id="gateway-second"
          class="input"
          aria-labelledby="gateway-radios-label gateway-second-name"
          :value="second === null ? '' : String(second)"
          @change="pick('second', $event)"
        >
          <option value="">{{ t("digipeater.gateway.none") }}</option>
          <option v-for="radio in secondChoices" :key="radio.id" :value="String(radio.id)">
            {{ boxTitle(radio, true) }}
          </option>
        </select>
      </div>
      <p v-if="refused" class="field-error" role="alert">{{ refused }}</p>
    </div>
    <DigipeaterStatus v-if="inForce" :pair="view.link" />
  </SettingsGroup>
</template>

<style scoped>
.gateway-row .field-control {
  flex-wrap: wrap;
}
/* each list as wide as a radio's name needs: side by side where there is room, one under the other on
   a phone */
.gateway-row .input {
  flex: 1 1 12em;
  min-width: 0;
}
</style>
