<script setup lang="ts">
// The stations a Mercury radio reported to PSK Reporter, behind its status row's arrow
// (PskReportStatus.vue), in the look of the Internet group's list (IgateSent.vue): newest last, in the
// viewer's time, with the call, the dial in MHz and the signal-to-noise ratio. A call is other
// stations' text, shown as text only.
import { computed, ref } from "vue";
import { useFollowedLog } from "@/composables/useFollowedLog";
import { formatNumber, t } from "@/i18n";
import { clockText } from "@/lib/format";
import type { PskReportedRow } from "@/protocol/protocol";

const props = defineProps<{ reported: readonly PskReportedRow[]; open: boolean }>();
const log = ref<HTMLElement | null>(null);
const rows = computed(() =>
  props.reported.map((one) => ({
    key: `${one.at} ${one.call} ${one.frequency_hz}`,
    time: clockText(one.at),
    call: one.call,
    frequency: t("station.freq.mhz", { mhz: formatNumber(one.frequency_hz / 1e6, 4) }),
    signal: one.snr === null ? "" : t("settings.tnc.snr", { db: one.snr }),
  })),
);

useFollowedLog(
  log,
  () => props.reported,
  () => props.open,
);
</script>

<template>
  <div ref="log" class="igatesent" role="log" :aria-label="t('settings.psk.reported_label')">
    <p v-if="rows.length === 0" class="empty">{{ t("settings.psk.reported_none") }}</p>
    <div v-for="row in rows" :key="row.key" class="igatesent-row pskreported-row">
      <span class="mono nowrap igatesent-time">{{ row.time }}</span>
      <span class="pskreported-call">{{ row.call }}</span>
      <span class="mono nowrap pskreported-frequency">{{ row.frequency }}</span>
      <span class="mono nowrap pskreported-signal">{{ row.signal }}</span>
    </div>
  </div>
</template>
