<script setup lang="ts">
// The status of a radio in its box: one plain line with the link state as a word and plain text
// (lib/tncstatus.ts), the counters as the hover title, and under it the count of damaged frames (a
// line whose room is kept, empty while there are none). A connected radio's line is split in parts so
// that the row keeps its height.
import { computed } from "vue";
import StatusFold from "@/components/StatusFold.vue";
import { useRadios } from "@/composables/useRadios";
import { t } from "@/i18n";
import { damagedFrames, rowParts, rowPillClass, rowPillText, rowStatus, statsCounts } from "@/lib/tncstatus";
import type { RadioRow } from "@/protocol/protocol";

const props = defineProps<{ row: RadioRow; now: number }>();
const radios = useRadios();

/** What the row says, from the radio's row. */
const look = computed(() => {
  const parts = rowParts(props.row, props.now);
  const line = rowStatus(props.row, props.now, radios);
  const counts = statsCounts(props.row.stats);
  return {
    state: rowPillText(props.row),
    tone: rowPillClass(props.row),
    line,
    parts,
    hover: parts === null ? counts : `${line}\n${counts}`,
  };
});
const damaged = computed(() => damagedFrames(props.row));
</script>

<template>
  <StatusFold
    class="radiostatus"
    :state="look.state"
    :tone="look.tone"
    :line="look.line"
    :hover="look.hover"
    :parts="look.parts"
  />
  <p class="igatefold radiodamaged">{{ damaged > 0 ? t("settings.radio.damaged", { n: damaged }) : "" }}</p>
</template>
