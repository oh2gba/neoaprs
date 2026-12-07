<script setup lang="ts">
// The packets as lines in the order given (newest last), shared by the Packets tab and a station's traffic panel. Each
// line shows time, direction and channel, then by `form`: the TNC2 text, the route and the daemon's
// summary (`lines`); the packet in its parts (`parts`, with no direction: a line stands for the copies
// of a packet, lib/packets.ts `lineEach`); the TNC2 text alone (`raw`). A click or
// Enter opens PacketDetail under the line; a right-click offers to copy the line and call. With
// `stacked` each packet is one block and the header row is for screen readers only. The columns in
// `hidden` are not drawn. With `resizable` each head but the last has an edge to drag, or to move by the
// arrow keys, which sets the widths of the columns before it (`resize`, all of them at once, so that the
// table then lays out by them, the last column taking the rest); a double click on an edge forgets them.
import TagMark from "@/components/TagMark.vue";
import { computed, ref, watch } from "vue";
import CopyMenu from "@/components/CopyMenu.vue";
import PacketDetail from "@/components/PacketDetail.vue";
import PacketPath from "@/components/PacketPath.vue";
import RouteText from "@/components/RouteText.vue";
import { useCopyMenu } from "@/composables/useCopyMenu";
import { useResized } from "@/composables/useResized";
import { t } from "@/i18n";
import { packetTag } from "@/lib/channels";
import { useRadios } from "@/composables/useRadios";
import { clockText } from "@/lib/format";
import {
  COLUMN_HEAD,
  LEAST_WIDTH,
  MOST_WIDTH,
  SHOWN_AGAIN_WIDTH,
  clampWidth,
  shownColumns,
  type ColumnWidths,
  type PacketColumn,
  type PacketForm,
} from "@/lib/packetcolumns";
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
    form?: PacketForm;
    hidden?: readonly PacketColumn[];
    widths?: ColumnWidths;
    resizable?: boolean;
  }>(),
  {
    keyOf: (row: PacketRow) => String(row.id),
    form: "lines",
    hidden: () => [],
    widths: () => ({}),
    resizable: false,
  },
);
const emit = defineEmits<{ resize: [widths: ColumnWidths]; forget: [] }>();
const shown = computed(() => shownColumns(props.form, props.hidden));
/** The columns that may have a width: all shown but the last, which takes the rest. */
const before = computed(() => shown.value.slice(0, -1));
/** The table lays out by the widths set (the columns set before, a column shown again at a plain width). */
const sized = computed(
  () => props.resizable && !props.stacked && before.value.some((column) => props.widths[column] !== undefined),
);
const widthOf = (column: PacketColumn): number => props.widths[column] ?? SHOWN_AGAIN_WIDTH;
/** In a sized table the last column keeps at least this room. */
const LAST_ROOM = 120;
const tableStyle = computed(() =>
  sized.value
    ? { width: `max(100%, ${before.value.reduce((sum, column) => sum + widthOf(column), LAST_ROOM)}px)` }
    : undefined,
);
const radios = useRadios();
const tagOf = (row: PacketRow) => packetTag(row, radios.all.value);
defineSlots<{ note?: (props: { row: PacketRow }) => unknown }>();

const heads = ref<HTMLElement[]>([]);
/** The widths the columns before the last have now: as set, else as drawn. */
function current(): Record<string, number> {
  return Object.fromEntries(
    before.value.map((column, index) => [
      column,
      clampWidth(sized.value ? widthOf(column) : (heads.value[index]?.getBoundingClientRect().width ?? 0)),
    ]),
  );
}
/** The widths an edge says it stands at (its `aria-valuenow`), kept as the table is laid out anew. */
const table = ref<HTMLElement | null>(null);
const edgeWidths = ref<Record<string, number>>({});
function measure(): void {
  if (props.resizable && !props.stacked) edgeWidths.value = current();
}
useResized(table, measure);
watch([() => props.rows.length, shown, sized], measure, { flush: "post" });

/** Dragging an edge: the widths as they are, then the column's following the pointer. */
function grab(event: PointerEvent, column: PacketColumn): void {
  if (event.button !== 0) return;
  event.preventDefault();
  const edge = event.currentTarget as HTMLElement;
  const start = current();
  const from = start[column] ?? LEAST_WIDTH;
  const x = event.clientX;
  edge.setPointerCapture?.(event.pointerId);
  emit("resize", start);
  const move = (next: PointerEvent): void =>
    emit("resize", { ...start, [column]: clampWidth(from + next.clientX - x) });
  const done = (): void => {
    edge.removeEventListener("pointermove", move);
    edge.removeEventListener("pointerup", done);
    edge.removeEventListener("pointercancel", done);
  };
  edge.addEventListener("pointermove", move);
  edge.addEventListener("pointerup", done);
  edge.addEventListener("pointercancel", done);
}

/** The arrow keys on an edge: 10 pixels a press, 50 with Shift. */
function nudge(event: KeyboardEvent, column: PacketColumn): void {
  const step = event.shiftKey ? 50 : 10;
  const by = event.key === "ArrowLeft" ? -step : event.key === "ArrowRight" ? step : 0;
  if (by === 0) return;
  event.preventDefault();
  const start = current();
  emit("resize", { ...start, [column]: clampWidth((start[column] ?? LEAST_WIDTH) + by) });
}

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
  <table ref="table" role="table" class="grid packets" :class="[form, { stacked, sized }]" :style="tableStyle">
    <thead role="rowgroup" :class="{ 'sr-only': stacked }">
      <tr role="row">
        <th
          v-for="(column, index) in shown"
          :key="column"
          :ref="(el) => (heads[index] = el as HTMLElement)"
          role="columnheader"
          :class="`col-${column}`"
          :style="sized && index < shown.length - 1 ? { width: `${widthOf(column)}px` } : undefined"
        >
          {{ t(COLUMN_HEAD[column])
          }}<span
            v-if="resizable && !stacked && index < shown.length - 1"
            class="colgrip"
            role="separator"
            aria-orientation="vertical"
            tabindex="0"
            :aria-label="t('packets.col.width', { name: t(COLUMN_HEAD[column]) })"
            :aria-valuenow="sized ? widthOf(column) : (edgeWidths[column] ?? LEAST_WIDTH)"
            :aria-valuemin="LEAST_WIDTH"
            :aria-valuemax="MOST_WIDTH"
            @pointerdown="grab($event, column)"
            @keydown="nudge($event, column)"
            @dblclick="emit('forget')"
          ></span>
        </th>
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
          <template v-for="column in shown" :key="column">
            <td v-if="column === 'time'" role="cell" class="mono nowrap time">{{ clockText(row.heard_at) }}</td>
            <td v-else-if="column === 'dir'" role="cell" class="dir" :class="row.direction">
              {{ t(`packets.dir.${row.direction}`) }}
            </td>
            <td
              v-else-if="column === 'via'"
              role="cell"
              class="via"
              :class="{ internet: row.via === 'is' }"
              :title="tagOf(row)?.title"
            >
              <TagMark v-if="tagOf(row)" :tone="tagOf(row)?.tone ?? 'neutral'">{{ tagOf(row)?.label }}</TagMark>
            </td>
            <td v-else-if="column === 'source'" role="cell" class="mono nowrap source">{{ row.source }}</td>
            <td
              v-else-if="column === 'destination'"
              role="cell"
              class="destination"
              :class="{ mono: row.device === '' }"
              :title="row.device === '' ? undefined : row.destination"
            >
              {{ row.device === "" ? row.destination : row.device }}
            </td>
            <td v-else-if="column === 'path'" role="cell" class="path"><PacketPath :row="row" /></td>
            <td v-else-if="column === 'type'" role="cell" class="nowrap type">{{ t(typeWord(row)) }}</td>
            <td v-else-if="column === 'data'" role="cell" class="mono data">{{ dataField(row) }}</td>
            <td v-else-if="column === 'packet'" role="cell" class="mono wrap line">{{ row.tnc2 }}</td>
            <td v-else-if="column === 'route'" role="cell" class="muted route-cell">
              <RouteText :text="routeWords(row.route)" />
            </td>
            <td v-else role="cell" class="wrap summary">{{ summaryText(row) }}<slot name="note" :row="row" /></td>
          </template>
        </tr>
        <tr v-if="open === keyOf(row)" role="row" class="detail">
          <td role="cell" :colspan="shown.length">
            <PacketDetail :row="row" />
          </td>
        </tr>
      </template>
      <tr v-if="rows.length === 0" role="row">
        <td role="cell" :colspan="shown.length" class="empty">{{ empty }}</td>
      </tr>
    </tbody>
  </table>
  <CopyMenu v-if="copy.menu.value" :key="copy.key.value" v-bind="copy.menu.value" @close="copy.close()" />
</template>
