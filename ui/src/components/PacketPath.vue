<script setup lang="ts">
// The path of a packet as blocks: one per hop, the one that sent it last with waves, one not used
// yet as an outline; Direct or Internet as one block, Internet after the hops a packet took before an
// iGate put it there (lib/packetparts.ts); a mark first where calls were dropped to fit the Mercury radio.
import { computed } from "vue";
import { t } from "@/i18n";
import { pathParts } from "@/lib/packetparts";
import type { PacketRow } from "@/protocol/protocol";

const props = defineProps<{ row: PacketRow }>();
const parts = computed(() => pathParts(props.row));
/** More blocks than this wrap between them in the table. */
const LONG = 3;
</script>

<template>
  <span class="hops" :class="{ long: parts.kind === 'hops' && parts.hops.length + (parts.internet ? 1 : 0) > LONG }">
    <span v-if="parts.kind === 'direct'" class="hop">{{ t("packets.path.direct") }}</span>
    <span v-else-if="parts.kind === 'internet'" class="hop">{{ t("packets.path.internet") }}</span>
    <template v-else>
      <span
        v-if="parts.cut"
        class="hop cut"
        role="img"
        :aria-label="t('packets.path.cut')"
        :title="t('packets.path.cut')"
        >&hellip;</span
      >
      <span v-for="(hop, i) in parts.hops" :key="i" class="hop call" :class="hop.state"
        >{{ hop.call
        }}<svg v-if="hop.state === 'now'" class="waves" viewBox="0 0 14 14" aria-hidden="true">
          <path d="M3 4a4 4 0 0 1 0 6M7 1.5a8 8 0 0 1 0 11" /></svg
      ></span>
      <span v-if="parts.internet" class="hop">{{ t("packets.path.internet") }}</span>
    </template>
  </span>
</template>
