<script setup lang="ts">
// The status of a Mercury radio's reports to PSK Reporter under its Enable, as the Internet group's
// (IgateStatus.vue): a status row (StatusFold.vue) with the words of lib/pskstatus.ts, and the latest
// round and the reports sent behind its arrow once one went.
import { computed } from "vue";
import StatusFold from "@/components/StatusFold.vue";
import { pskLook } from "@/lib/pskstatus";
import type { PskRadioState } from "@/protocol/protocol";

const props = defineProps<{ row: PskRadioState | undefined }>();
const look = computed(() => pskLook(props.row));
</script>

<template>
  <StatusFold class="pskstatus" :state="look.state" :tone="look.tone" :line="look.line">
    <p v-if="look.last" class="igatefold">{{ look.last }}</p>
    <p v-if="look.sent" class="igatefold">{{ look.sent }}</p>
  </StatusFold>
</template>
