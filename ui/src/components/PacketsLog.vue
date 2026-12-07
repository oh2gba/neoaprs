<script setup lang="ts">
// The packets, newest last and followed to the end unless scrolled up (useToNewest), as lines (PacketLines): each in its parts, or with Show raw (remembered
// on this device) as the raw text. A filter box narrows the list (what is typed on the tab goes to it,
// useTypeToSearch); the filter text is shared with the
// Packets card (usePacketFilter). Columns chooses the columns shown (PacketColumns) and a column's edge
// in the head sets its width; both are remembered on this device. The layout follows the width of the
// tab itself: a table when wide enough, else one block per packet. Nothing sorts it. Two group boxes:
// Filter, with the tab's (i) beside its title, and Packets, with the count after its title. In the Packets card
// (`inCard`), whose head is already "Packets", the lines stand under Filter with no box of their own, and the count
// goes into Filter's head.
import { computed, ref, useId } from "vue";
import { useElementWidth } from "@/composables/useElementWidth";
import { useToNewest } from "@/composables/useToNewest";
import { useTypeToSearch } from "@/composables/useTypeToSearch";
import { PACKETS_PARTS_TABLE, PACKETS_TABLE } from "@/lib/layout";
import { t } from "@/i18n";
import PacketColumns from "@/components/PacketColumns.vue";
import PacketLines from "@/components/PacketLines.vue";
import InfoTip from "@/components/InfoTip.vue";
import { usePacketColumns, usePacketFilter, usePacketsRaw } from "@/composables/usePacketFilter";
import { useRadios } from "@/composables/useRadios";
import { packetTag } from "@/lib/channels";
import type { ColumnWidths } from "@/lib/packetcolumns";
import { filterPackets, lineEach, oldestFirst } from "@/lib/packets";
import type { PacketRow } from "@/protocol/protocol";

const props = withDefaults(defineProps<{ packets: ReadonlyMap<string, PacketRow>; inCard?: boolean }>(), {
  inCard: false,
});

const root = ref<HTMLElement | null>(null);
const titleId = useId();
const width = useElementWidth(root);
const filter = usePacketFilter();
const showRaw = usePacketsRaw();
const { hidden, widths } = usePacketColumns();
const setWidths = (set: ColumnWidths): void => void (widths.value = { ...widths.value, ...set });
/** Whether the tab is narrower than the table needs (false until measured). */
const stacked = computed(() => width.value > 0 && width.value < (showRaw.value ? PACKETS_TABLE : PACKETS_PARTS_TABLE));

const radios = useRadios();
/** The packets that match the filter text, or the word of their Via tag. */
const rows = computed(() => {
  const all = showRaw.value ? oldestFirst(props.packets.values()) : lineEach(props.packets.values());
  const needle = filter.value.trim().toLowerCase();
  const found = new Set(filterPackets(all, filter.value));
  return needle === ""
    ? all
    : all.filter(
        (row) => found.has(row) || (packetTag(row, radios.all.value)?.label.toLowerCase().includes(needle) ?? false),
      );
});
const scroll = ref<HTMLElement | null>(null);
useToNewest(scroll, rows, { keepReading: true, rows: () => scroll.value?.querySelector("tbody") ?? null });
const count = computed(() => t("packets.count", { shown: rows.value.length, n: props.packets.size }));
/** What is typed on the tab goes to the filter; a card on the map leaves the keys alone. */
const search = ref<HTMLInputElement | null>(null);
useTypeToSearch(search, () => !props.inCard);
</script>

<template>
  <div ref="root" class="tablepane">
    <fieldset class="filters">
      <legend class="boxhead">
        <span>{{ t("packets.filter") }}</span>
        <InfoTip :label="t('packets.about_label')">
          <span class="info-line">{{ t("packets.about1") }}</span>
          <span class="info-line">{{ t("packets.about2") }}</span>
        </InfoTip>
        <span v-if="inCard" class="boxcount">{{ count }}</span>
      </legend>
      <div class="toolbar">
        <input
          ref="search"
          v-model="filter"
          class="input grow"
          type="search"
          :placeholder="t('packets.filter_title')"
          :title="t('packets.filter_title')"
          :aria-label="t('packets.filter_label')"
        />
        <label class="check packets-raw"><input v-model="showRaw" type="checkbox" /> {{ t("packets.show_raw") }}</label>
        <PacketColumns :form="showRaw ? 'raw' : 'parts'" />
      </div>
    </fieldset>
    <component
      :is="inCard ? 'div' : 'fieldset'"
      :class="inCard ? 'cardlines' : 'listbox'"
      :aria-labelledby="inCard ? undefined : titleId"
    >
      <legend v-if="!inCard" class="boxhead">
        <span :id="titleId">{{ t("tab.packets") }}</span><span class="boxcount">{{ count }}</span>
      </legend>
      <div ref="scroll" class="scroll">
        <PacketLines
          :rows="rows"
          :stacked="stacked"
          :form="showRaw ? 'raw' : 'parts'"
          :empty="packets.size === 0 ? t('packets.none_yet') : t('packets.none_match')"
          :hidden="hidden"
          :widths="widths"
          resizable
          @resize="setWidths"
          @forget="widths = {}"
        />
      </div>
    </component>
  </div>
</template>
