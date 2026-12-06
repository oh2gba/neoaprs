<script setup lang="ts">
// The packets, newest first, as lines (PacketLines): each in its parts, or with Show raw (remembered
// on this device) as the raw text. A filter box narrows the list; the filter text is shared with the
// Packets card (usePacketFilter). The layout follows the width of the tab itself: a table when wide
// enough, else one block per packet. Save writes the list as shown, with
// its filter, to a text file (lib/packetstext.ts).
import { computed, inject, ref } from "vue";
import { useElementWidth } from "@/composables/useElementWidth";
import { PACKETS_PARTS_TABLE, PACKETS_TABLE } from "@/lib/layout";
import { t } from "@/i18n";
import PacketLines from "@/components/PacketLines.vue";
import TabHelp from "@/components/TabHelp.vue";
import { usePacketFilter, usePacketsRaw } from "@/composables/usePacketFilter";
import { DAEMON_KEY } from "@/composables/useDaemonContext";
import { useRadios } from "@/composables/useRadios";
import { packetTag } from "@/lib/channels";
import { filterPackets, lineEach, newestFirst } from "@/lib/packets";
import { packetsFileName, packetsText } from "@/lib/packetstext";
import { saveFile } from "@/lib/savefile";
import type { PacketRow } from "@/protocol/protocol";

const props = defineProps<{ packets: ReadonlyMap<string, PacketRow> }>();

const root = ref<HTMLElement | null>(null);
const width = useElementWidth(root);
const filter = usePacketFilter();
const showRaw = usePacketsRaw();
/** Whether the tab is narrower than the table needs (false until measured). */
const stacked = computed(() => width.value > 0 && width.value < (showRaw.value ? PACKETS_TABLE : PACKETS_PARTS_TABLE));

const radios = useRadios();
/** The packets that match the filter text, or the word of their Via tag. */
const rows = computed(() => {
  const all = showRaw.value ? newestFirst(props.packets.values()) : lineEach(props.packets.values());
  const needle = filter.value.trim().toLowerCase();
  const found = new Set(filterPackets(all, filter.value));
  return needle === ""
    ? all
    : all.filter(
        (row) => found.has(row) || (packetTag(row, radios.all.value)?.label.toLowerCase().includes(needle) ?? false),
      );
});

const daemon = inject(DAEMON_KEY, null);
function save(): void {
  const now = new Date();
  const text = packetsText(rows.value, radios.all.value, filter.value, now, daemon?.version.value ?? "");
  saveFile(new Blob([text], { type: "text/plain;charset=utf-8" }), packetsFileName(now));
}
</script>

<template>
  <div ref="root" class="tablepane">
    <TabHelp :label="t('packets.about_label')">
      <span class="info-line">{{ t("packets.about1") }}</span>
      <span class="info-line">{{ t("packets.about2") }}</span>
    </TabHelp>
    <fieldset class="filters">
      <legend>{{ t("packets.filter") }}</legend>
      <div class="toolbar">
        <input
          v-model="filter"
          class="input grow"
          type="search"
          :placeholder="t('packets.filter_title')"
          :title="t('packets.filter_title')"
          :aria-label="t('packets.filter_label')"
        />
        <button type="button" class="btn packets-save" :disabled="rows.length === 0" @click="save">
          {{ t("packets.save") }}
        </button>
        <label class="check packets-raw"><input v-model="showRaw" type="checkbox" /> {{ t("packets.show_raw") }}</label>
      </div>
    </fieldset>
    <div class="scroll">
      <PacketLines
        :rows="rows"
        :stacked="stacked"
        :form="showRaw ? 'raw' : 'parts'"
        :empty="packets.size === 0 ? t('packets.none_yet') : t('packets.none_match')"
      />
    </div>
    <div class="foot muted">{{ t("packets.count", { shown: rows.length, n: packets.size }) }}</div>
  </div>
</template>
