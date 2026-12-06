<script setup lang="ts">
// The packets as lines, newest first, shared by the Packets tab and a station's traffic panel. Each
// line shows time, direction and channel, then by `form`: the TNC2 text, the route and the daemon's
// summary (`lines`); the packet in its parts (`parts`, with no direction: a line stands for the copies
// of a packet, lib/packets.ts `lineEach`); the TNC2 text alone (`raw`). A click or
// Enter opens PacketDetail under the line; a right-click offers to copy the line and call. With
// `stacked` each packet is one block and the header row is for screen readers only.
import TagMark from "@/components/TagMark.vue";
import { computed, ref } from "vue";
import CopyMenu from "@/components/CopyMenu.vue";
import PacketDetail from "@/components/PacketDetail.vue";
import PacketPath from "@/components/PacketPath.vue";
import RouteText from "@/components/RouteText.vue";
import { useCopyMenu } from "@/composables/useCopyMenu";
import { t } from "@/i18n";
import { packetTag } from "@/lib/channels";
import { useRadios } from "@/composables/useRadios";
import { clockText } from "@/lib/format";
import { dataField, typeWord } from "@/lib/packetparts";
import { summaryText } from "@/lib/packetview";
import { routeWords } from "@/lib/routes";
import type { PacketRow } from "@/protocol/protocol";

const props = withDefaults(
  defineProps<{
    rows: readonly PacketRow[];
    stacked: boolean;
    empty: string;
    keyOf?: (row: PacketRow) => string;
    form?: "lines" | "parts" | "raw";
  }>(),
  {
    keyOf: (row: PacketRow) => String(row.id),
    form: "lines",
  },
);
const columns = computed(() => ({ lines: 6, parts: 7, raw: 4 })[props.form]);
const radios = useRadios();
const tagOf = (row: PacketRow) => packetTag(row, radios.all.value);
defineSlots<{ note?: (props: { row: PacketRow }) => unknown }>();

const open = ref<string | null>(null);
/** The copy menu of a line: the packet as monitor text, and the call that sent it. */
const copy = useCopyMenu((line) => {
  const packet = props.rows.find((p) => props.keyOf(p) === line.dataset["key"]);
  return packet === undefined
    ? []
    : [
        { kind: "packet", text: packet.tnc2 },
        { kind: "call", text: packet.source },
      ];
});

function toggle(key: string): void {
  open.value = open.value === key ? null : key;
}
</script>

<template>
  <table role="table" class="grid packets" :class="[form, { stacked }]">
    <thead role="rowgroup" :class="{ 'sr-only': stacked }">
      <tr role="row">
        <th role="columnheader">{{ t("packets.col.time") }}</th>
        <th v-if="form !== 'parts'" role="columnheader">{{ t("packets.col.dir") }}</th>
        <th role="columnheader">{{ t("packets.col.via") }}</th>
        <template v-if="form === 'parts'">
          <th role="columnheader">{{ t("packets.col.source") }}</th>
          <th role="columnheader">{{ t("packets.col.destination") }}</th>
          <th role="columnheader">{{ t("packets.col.path") }}</th>
          <th role="columnheader">{{ t("packets.col.type") }}</th>
          <th role="columnheader">{{ t("packets.col.data") }}</th>
        </template>
        <th v-else role="columnheader">{{ t("packets.col.packet") }}</th>
        <template v-if="form === 'lines'">
          <th role="columnheader">{{ t("packets.col.route") }}</th>
          <th role="columnheader">{{ t("packets.col.summary") }}</th>
        </template>
      </tr>
    </thead>
    <tbody role="rowgroup">
      <template v-for="row in rows" :key="keyOf(row)">
        <tr
          role="row"
          class="packet-row copysource"
          :class="{ selected: open === keyOf(row), out: row.direction === 'out' }"
          tabindex="0"
          :data-key="keyOf(row)"
          v-on="copy.on.value"
          @click="copy.unlessHeld(() => toggle(keyOf(row)))"
          @keydown.enter="toggle(keyOf(row))"
        >
          <td role="cell" class="mono nowrap time">{{ clockText(row.heard_at) }}</td>
          <td v-if="form !== 'parts'" role="cell" class="dir" :class="row.direction">
            {{ t(`packets.dir.${row.direction}`) }}
          </td>
          <td role="cell" class="via" :class="{ internet: row.via === 'is' }" :title="tagOf(row)?.title">
            <TagMark v-if="tagOf(row)" :tone="tagOf(row)?.tone ?? 'neutral'">{{ tagOf(row)?.label }}</TagMark>
          </td>
          <template v-if="form === 'parts'">
            <td role="cell" class="mono nowrap source">{{ row.source }}</td>
            <td
              role="cell"
              class="destination"
              :class="{ mono: row.device === '' }"
              :title="row.device === '' ? undefined : row.destination"
            >
              {{ row.device === "" ? row.destination : row.device }}
            </td>
            <td role="cell" class="path"><PacketPath :row="row" /></td>
            <td role="cell" class="nowrap type">{{ t(typeWord(row)) }}</td>
            <td role="cell" class="mono data">{{ dataField(row) }}</td>
          </template>
          <td v-else role="cell" class="mono wrap line">{{ row.tnc2 }}</td>
          <template v-if="form === 'lines'">
            <td role="cell" class="muted route-cell"><RouteText :text="routeWords(row.route)" /></td>
            <td role="cell" class="wrap summary">{{ summaryText(row) }}<slot name="note" :row="row" /></td>
          </template>
        </tr>
        <tr v-if="open === keyOf(row)" role="row" class="detail">
          <td role="cell" :colspan="columns">
            <PacketDetail :row="row" />
          </td>
        </tr>
      </template>
      <tr v-if="rows.length === 0" role="row">
        <td role="cell" :colspan="columns" class="empty">{{ empty }}</td>
      </tr>
    </tbody>
  </table>
  <CopyMenu v-if="copy.menu.value" :key="copy.key.value" v-bind="copy.menu.value" @close="copy.close()" />
</template>
