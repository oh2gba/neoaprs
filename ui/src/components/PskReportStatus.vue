<script setup lang="ts">
// The status of a Mercury radio's reports to PSK Reporter under its Enable, as the Internet group's
// (IgateStatus.vue): a status row (StatusFold.vue) with the words of lib/pskstatus.ts, and behind its
// arrow the latest round, the reports sent and the stations reported (PskReported.vue) while it is on.
import { computed, ref } from "vue";
import PskReported from "@/components/PskReported.vue";
import StatusFold from "@/components/StatusFold.vue";
import { pskLook } from "@/lib/pskstatus";
import type { PskRadioState } from "@/protocol/protocol";

const props = defineProps<{ row: PskRadioState | undefined }>();
const open = ref(false);
const look = computed(() => pskLook(props.row));
</script>

<template>
  <StatusFold class="pskstatus" :state="look.state" :tone="look.tone" :line="look.line" @folded="open = $event">
    <p v-if="look.last" class="igatefold">{{ look.last }}</p>
    <p v-if="look.sent" class="igatefold">{{ look.sent }}</p>
    <PskReported v-if="row && row.state !== 'off'" :reported="row.reported" :open="open" />
  </StatusFold>
</template>
