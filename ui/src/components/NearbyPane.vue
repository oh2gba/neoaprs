<script setup lang="ts">
// The Nearby tab: four lists from the stations already heard (rules in lib/nearby.ts), nearest
// first with distance and bearing: digipeaters, voice frequencies, iGates and stations heard
// direct. A click selects the station as in the Stations table (NearbyTable.vue). Above them Ask
// around (NearbyAsk.vue) asks the stations in range to make themselves known; their answers fill
// the lists.
import { computed } from "vue";
import NearbyAsk from "@/components/NearbyAsk.vue";
import NearbyTable from "@/components/NearbyTable.vue";
import TabInfo from "@/components/TabInfo.vue";
import { useDaemonContext } from "@/composables/useDaemonContext";
import { t } from "@/i18n";
import {
  digipeaterLines,
  digipeaters,
  directLines,
  directRows,
  gateLines,
  gateRows,
  voiceLines,
  voiceRows,
  type Digipeater,
  type NearbyItem,
} from "@/lib/nearby";
import type { StationRow } from "@/protocol/protocol";

defineProps<{ selected: string | null; others?: readonly string[] }>();
const emit = defineEmits<{ select: [call: string, multi?: boolean] }>();
const { stations, now } = useDaemonContext();

const rows = computed(() => [...stations.value.values()]);
const digis = computed(() => digipeaters(rows.value));

const itemsOf = (list: readonly StationRow[], lines: (row: StationRow) => string[]): NearbyItem[] =>
  list.map((row) => ({ call: row.call, row, lines: lines(row) }));
const sections = computed(() => [
  {
    id: "digipeaters",
    title: t("nearby.digipeaters"),
    scene: "nearby.digipeaters" as const,
    items: digis.value.map((d: Digipeater): NearbyItem => ({ call: d.call, row: d.row, lines: digipeaterLines(d) })),
  },
  {
    id: "voice",
    title: t("nearby.voice"),
    scene: "nearby.voice" as const,
    items: itemsOf(voiceRows(rows.value), voiceLines),
  },
  {
    id: "igates",
    title: t("nearby.igates"),
    scene: "nearby.igates" as const,
    items: itemsOf(gateRows(rows.value), gateLines),
  },
  {
    id: "direct",
    title: t("nearby.direct"),
    scene: "nearby.direct" as const,
    items: itemsOf(directRows(rows.value), (row) => directLines(row, now.value)),
  },
]);
</script>

<template>
  <div class="nearbypane">
    <NearbyAsk />
    <fieldset v-for="section in sections" :key="section.id" class="nearby-section">
      <legend class="boxhead nearby-head">
        <span>{{ section.title }}</span>
        <TabInfo :scene="section.scene" />
        <span class="boxcount">{{ section.items.length }}</span>
      </legend>
      <p v-if="section.items.length === 0" class="empty nearby-empty">{{ t("nearby.none_yet") }}</p>
      <NearbyTable
        v-else
        :items="section.items"
        :selected="selected"
        :others="others"
        :label="section.title"
        @select="(call, multi) => emit('select', call, multi)"
      />
    </fieldset>
  </div>
</template>
