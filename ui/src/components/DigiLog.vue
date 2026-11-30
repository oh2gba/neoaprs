<script setup lang="ts">
// The latest packets this station repeated (a radio's digipeater), passed (a gateway) or left unsent,
// the topic `digi_log`, newest first, for the Repeating tab and its card on the map: the time, the
// station, what it was, the radio heard on and the radio sent on (their tags, as the Packets tab has
// them, with a gateway's call between them), the path heard and the path sent. A packet left unsent
// is a row of the muted kind, in italics, with why in place of the path sent. A table while the list
// is wide enough, else one block per packet. Rows that come while the pointer is over the list wait
// until it leaves or the list is hidden, and a reader who scrolled keeps the row he looks at where it
// stands.
import { computed, nextTick, ref, shallowRef, watch } from "vue";
import TagMark from "@/components/TagMark.vue";
import { useDaemonContext } from "@/composables/useDaemonContext";
import { useElementWidth } from "@/composables/useElementWidth";
import { useResized } from "@/composables/useResized";
import { useRadios } from "@/composables/useRadios";
import { t } from "@/i18n";
import { radioTag } from "@/lib/channels";
import { digiReason, digiWhat } from "@/lib/digireason";
import { clockText } from "@/lib/format";
import { DIGILOG_TABLE } from "@/lib/layout";
import type { DigiLogRow } from "@/protocol/protocol";

const { digiLog } = useDaemonContext();
const radios = useRadios();
const root = ref<HTMLElement | null>(null);
const body = ref<HTMLElement | null>(null);
const width = useElementWidth(root);
const stacked = computed(() => width.value > 0 && width.value < DIGILOG_TABLE);

type Entry = [string, DigiLogRow];
const newestFirst = (log: ReadonlyMap<string, DigiLogRow> | null): Entry[] =>
  [...(log ?? [])].sort(([a], [b]) => Number(b) - Number(a));
const live = computed(() => newestFirst(digiLog.value));
const shown = shallowRef<Entry[]>(live.value);
let pointed = false;

/** The first row in view, put back where it stood after the change; null when the list is not scrolled. */
function keepRow(): (() => void) | null {
  const scroller = root.value?.closest(".pane, .scroll");
  if (!(scroller instanceof HTMLElement) || scroller.scrollTop === 0) return null;
  const top = scroller.getBoundingClientRect().top;
  const anchor = [...(body.value?.children ?? [])].find((row) => row.getBoundingClientRect().bottom > top);
  if (anchor === undefined) return null;
  const stood = anchor.getBoundingClientRect().top;
  return () => {
    if (anchor.isConnected) scroller.scrollTop += anchor.getBoundingClientRect().top - stood;
  };
}

async function show(rows: Entry[]): Promise<void> {
  const back = keepRow();
  shown.value = rows;
  await nextTick();
  back?.();
}
watch(live, (rows) => {
  if (!pointed) void show(rows);
});
const enter = (): void => void (pointed = true);
function leave(): void {
  pointed = false;
  if (shown.value !== live.value) void show(live.value);
}
// A list hidden under a still pointer (its tab left by a key) has no pointerleave.
useResized(root, () => root.value?.clientWidth === 0 && leave());

const tagOf = (id: number) => radioTag(id, radios.all.value);
/** A path's hops, each with its comma, so that a line breaks between hops and never inside a call. */
const hopsOf = (path: string): string[] =>
  path === "" ? [] : path.split(",").map((hop, i, all) => (i < all.length - 1 ? `${hop},` : hop));
/** The radios' cell as the language orders it: the two tags, a gateway's call and the words between. */
const partsOf = (key: "digipeater.log.radios_value" | "digipeater.log.radios_gateway"): string[] =>
  t(key)
    .split(/(\{heard\}|\{sent\}|\{gateway\})/)
    .filter((part) => part !== "");
const rows = computed(() =>
  shown.value.map(([key, row]) => ({
    key,
    filtered: row.kind === "filtered",
    time: clockText(row.at),
    source: row.source,
    what: digiWhat(row.what),
    heard: tagOf(row.heard_on),
    sent: tagOf(row.sent_on),
    gateway: row.gateway,
    parts: partsOf(row.gateway === "" ? "digipeater.log.radios_value" : "digipeater.log.radios_gateway"),
    pathIn: hopsOf(row.path_in),
    pathOut: hopsOf(row.path_out),
    reason: digiReason(row),
  })),
);
</script>

<template>
  <div ref="root" class="digilog-wrap">
    <table role="table" class="grid digilog" :class="{ stacked }" data-allow-tag>
      <thead role="rowgroup" :class="{ 'sr-only': stacked }">
        <tr role="row">
          <th role="columnheader">{{ t("digipeater.log.time") }}</th>
          <th role="columnheader">{{ t("digipeater.log.source") }}</th>
          <th role="columnheader">{{ t("digipeater.log.what") }}</th>
          <th role="columnheader">{{ t("digipeater.log.radios") }}</th>
          <th role="columnheader">{{ t("digipeater.log.path_in") }}</th>
          <th role="columnheader">{{ t("digipeater.log.path_out") }}</th>
        </tr>
      </thead>
      <tbody ref="body" role="rowgroup" @pointerenter="enter" @pointerleave="leave">
        <tr
          v-for="row in rows"
          :key="row.key"
          role="row"
          class="digilog-row"
          :class="{ 'digilog-filtered': row.filtered }"
        >
          <td role="cell" class="mono nowrap time">{{ row.time }}</td>
          <td role="cell" class="call source">{{ row.source }}</td>
          <td role="cell" class="what">{{ row.what }}</td>
          <td role="cell" class="radios">
            <template v-for="(part, i) in row.parts" :key="i">
              <TagMark v-if="part === '{heard}' && row.heard" :tone="row.heard.tone" :title="row.heard.title">{{
                row.heard.label
              }}</TagMark>
              <TagMark v-else-if="part === '{sent}' && row.sent" :tone="row.sent.tone" :title="row.sent.title">{{
                row.sent.label
              }}</TagMark>
              <span v-else-if="part === '{gateway}'" class="mono nowrap digilog-gateway">{{ row.gateway }}</span>
              <span v-else-if="!['{heard}', '{sent}'].includes(part)" class="digilog-between">{{ part }}</span>
            </template>
          </td>
          <td role="cell" class="path path-in">
            <span v-if="stacked" class="digilog-label">{{ t("digipeater.log.path_in") }}</span><span class="mono"
              ><template v-for="(hop, i) in row.pathIn" :key="i"
                ><span class="nowrap">{{ hop }}</span
                ><wbr /></template
            ></span>
          </td>
          <td role="cell" class="path path-out">
            <template v-if="!row.filtered">
              <span v-if="stacked" class="digilog-label">{{ t("digipeater.log.path_out") }}</span><span class="mono"
                ><template v-for="(hop, i) in row.pathOut" :key="i"
                  ><span class="nowrap">{{ hop }}</span
                  ><wbr /></template
              ></span>
            </template>
            <span v-if="row.reason" class="digilog-reason">{{ row.reason }}</span>
          </td>
        </tr>
        <tr v-if="rows.length === 0" role="row">
          <td role="cell" colspan="6" class="empty">{{ t("digipeater.log.empty") }}</td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<style scoped>
.digilog tbody tr {
  cursor: auto;
}
.digilog-between {
  white-space: pre-wrap;
}
.digilog tr.digilog-filtered td {
  color: var(--muted);
  font-style: italic;
}
.digilog.stacked,
.digilog.stacked tbody {
  display: block;
}
.digilog.stacked tr.digilog-row {
  display: grid;
  grid-template-areas:
    "time source what"
    "radios radios radios"
    "in in in"
    "out out out";
  grid-template-columns: auto auto 1fr;
  column-gap: 8px;
  padding: 4px 8px;
  border-bottom: 1px solid var(--border);
}
.digilog.stacked tr.digilog-row td {
  min-width: 0;
  padding: 0;
  border: 0;
}
.digilog.stacked td.time {
  grid-area: time;
  font-size: 12px;
}
.digilog.stacked td.source {
  grid-area: source;
}
.digilog.stacked td.what {
  grid-area: what;
}
.digilog.stacked td.radios {
  grid-area: radios;
}
.digilog.stacked td.path-in {
  grid-area: in;
}
.digilog.stacked td.path-out {
  grid-area: out;
}
.digilog-reason {
  display: block;
  color: var(--muted);
}
.digilog-label {
  margin-right: 6px;
  color: var(--muted);
  font-size: 12px;
}
</style>
