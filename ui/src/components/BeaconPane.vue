<script setup lang="ts">
// The My station tab: station, position source, beacon and status settings, applied as they
// change. While several radios are on, each of the beacon and status choices is followed by its
// Send on list (SendOnRow.vue, useSendOn). A radio's menu in the top bar sends the beacon or the
// status now. The tab's (i) is beside the title of the first group.
import BeaconStatus from "@/components/BeaconStatus.vue";
import SendOnRow from "@/components/SendOnRow.vue";
import StatusReportRow from "@/components/StatusReportRow.vue";
import InfoTip from "@/components/InfoTip.vue";
import type { Picked } from "@/composables/usePositionPick";
import SettingsForm from "@/components/SettingsForm.vue";
import { t } from "@/i18n";
import { useDaemonContext } from "@/composables/useDaemonContext";
import { useRadios } from "@/composables/useRadios";
import { useSendOn } from "@/composables/useSendOn";
import { beaconOff } from "@/lib/beaconoff";
import { beaconRadios, statusRadios } from "@/lib/beaconstatus";
import { statusSource } from "@/lib/status";
import { statusRadioLines } from "@/lib/statusreport";
import { computed } from "vue";

withDefaults(defineProps<{ picking?: boolean; picked?: Picked | null }>(), {
  picking: false,
  picked: null,
});
const emit = defineEmits<{ pickPosition: [] }>();

const { status, now, config, gps, receiveOnly } = useDaemonContext();
const radios = useRadios();
const several = computed(() => radios.severalSenders.value);
/** The radios the beacon's timer sends on; with one radio on, that one. */
const beaconOn = computed(() => beaconRadios(radios.senders.value));
/** The radios the status's timer sends on; with one radio on, that one. */
const statusOn = computed(() => statusRadios(radios.senders.value));
/** No timed status: the beacon is Off, or the status is ticked for no radio that is on. */
const statusNowhere = computed(() => several.value && statusOn.value.length === 0);
const statusUntimed = computed(() => beaconOff(config.value?.values ?? {}) || statusNowhere.value);
/** Each radio's beacon behind the status row's arrow, while several radios are on. */
const beaconLines = computed(() =>
  several.value && radios.told.value
    ? beaconOn.value.map((radio) => ({
        name: radio.name,
        beacon: radio.row.beacon,
        smart: radio.row.allowed.smart_beacon,
      }))
    : [],
);

/** The status on each radio behind the status row's arrow, while several radios are on. */
const statusLines = computed(() =>
  several.value && radios.told.value
    ? statusRadioLines(
        statusOn.value.map((radio) => ({ name: radio.name, status: radio.row.status })),
        now.value,
      )
    : [],
);

/** The beacon's and the status's Send on: a list each, applied at once (useSendOn.ts). */
const beaconSendOn = useSendOn("beacon", radios);
const statusSendOn = useSendOn("status", radios);
</script>

<template>
  <div class="beaconpane">
    <SettingsForm scope="beacon" :picking="picking" :picked="picked" @pick-position="emit('pickPosition')">
      <template #legend>
        <InfoTip :label="t('beacon.about_label')" picture="beacon">
          <span class="info-line">{{ t("beacon.about1") }}</span>
          <span class="info-line">{{ t("beacon.about2") }}</span>
        </InfoTip>
      </template>
      <template #after="{ fieldKey, draft }">
        <template v-if="fieldKey === 'beacon/interval_min'">
          <SendOnRow
            v-if="beaconSendOn.choices.value.length > 0"
            id="beacon-send-on"
            field
            :choices="beaconSendOn.choices.value"
            :model-value="beaconSendOn.value.value"
            :error="beaconSendOn.error.value"
            @update:model-value="beaconSendOn.pick"
          />
          <BeaconStatus
            :status="status"
            :gps="gps"
            :values="config?.values ?? {}"
            :now="now"
            :radios="beaconLines"
            :receive-only="receiveOnly"
          />
        </template>
        <template v-else-if="fieldKey === 'status/source' && statusSource(draft) !== 'off'">
          <SendOnRow
            v-if="statusSendOn.choices.value.length > 0"
            id="status-send-on"
            field
            :choices="statusSendOn.choices.value"
            :model-value="statusSendOn.value.value"
            :error="statusSendOn.error.value"
            @update:model-value="statusSendOn.pick"
          />
          <StatusReportRow
            :text="status?.station_status ?? ''"
            :last-sent="status?.station_status_last_sent ?? null"
            :minutes="config?.values['status/interval_min'] ?? ''"
            :rig="status?.rig_state ?? 'unused'"
            :beacon-off="statusUntimed"
            :rx-only="receiveOnly"
            :sent-nowhere="statusNowhere"
            :radios="statusLines"
            :now="now"
          />
        </template>
      </template>
    </SettingsForm>
  </div>
</template>
