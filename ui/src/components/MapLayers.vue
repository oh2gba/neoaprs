<script setup lang="ts">
// The map's Layers button and box. The button sits under + and − (lib/layers/control.ts) with
// only the name "Layers"; it opens the page popup (composables/usePopup.ts) with a tick row per
// layer (composables/useMapLayers.ts), each with the layer's mark, so the box is the map's
// legend. A row of things reserves its count's width in tabular figures (`counts`: a number,
// null for a dash while its source is away, absent for nothing). The box opens with the chosen look
// in sight: on a phone the box is shorter than its rows.
import { computed, nextTick, ref } from "vue";
import { formatNumber, t } from "@/i18n";
import LayerMark from "@/components/LayerMark.vue";
import { usePopup } from "@/composables/usePopup";
import { useMapFilter } from "@/composables/useMapFilter";
import { useMapLayers } from "@/composables/useMapLayers";
import { useMapLook } from "@/composables/useMapLook";
import { INTERNET } from "@/lib/layers/stationfilter";
import { LOOKS } from "@/lib/maplooks";
import type { LayerName } from "@/lib/layers/sources";
import type { LayerId, LayerRow } from "@/lib/layers/table";

const props = withDefaults(
  defineProps<{
    /** the button's place among the map's controls; null until the map has them */
    place: HTMLElement | null;
    counts?: Partial<Record<LayerName, number | null>>;
  }>(),
  { counts: () => ({}) },
);

const layers = useMapLayers();
const filter = useMapFilter();
const look = useMapLook();
const open = ref(false);
const root = ref<HTMLElement | null>(null);
const button = ref<HTMLButtonElement | null>(null);
const opened = ref<LayerRow[]>([]);
const rows = computed(() => (open.value ? opened.value : layers.rows.value));
const popup = usePopup({ open, root, trigger: button, close: () => (open.value = false) });

async function toggle(): Promise<void> {
  opened.value = layers.rows.value;
  open.value = !open.value;
  if (!open.value) return;
  await nextTick();
  showChosen();
}

/** Scrolls the box, and nothing else, as far as the chosen look's row needs to be seen whole. */
function showChosen(): void {
  const box = root.value?.querySelector<HTMLElement>(".layers-box");
  const chosen = box?.querySelector<HTMLElement>(`[data-look="${look.value}"]`);
  if (!box || !chosen) return;
  const end = chosen.offsetTop + chosen.offsetHeight + parseFloat(getComputedStyle(box).paddingBottom || "0");
  if (end - box.clientHeight > box.scrollTop) box.scrollTop = end - box.clientHeight;
}

/** The thin line goes before the first row of things. */
const ruleBefore = (row: LayerRow, i: number): boolean =>
  row.part === "outside" && rows.value[i - 1]?.part !== "outside";

function countText(id: LayerId): string {
  if (id !== "aircraft" && id !== "ships") return "";
  const count = props.counts[id];
  return count === undefined ? "" : count === null ? "–" : formatNumber(count, 0);
}

const onTick = (id: LayerId, event: Event): void => layers.setTicked(id, (event.target as HTMLInputElement).checked);
</script>

<template>
  <Teleport v-if="place" :to="place">
    <div ref="root" class="layers" @keydown="popup.onEscape">
      <button
        ref="button"
        class="layers-toggle"
        type="button"
        :class="{ filtered: filter.filtered.value }"
        :data-filtered="filter.filtered.value"
        :aria-expanded="open"
        :aria-label="t('layers.box.button')"
        :title="t('layers.box.button')"
        @click="toggle"
      >
        <LayerMark name="layers" />
      </button>
      <div v-if="open" class="layers-box" role="group" :aria-label="t('layers.box.button')">
        <div class="layers-head" data-group="heard">{{ t("layers.box.heard_on") }}</div>
        <label
          v-for="radio in filter.radios.value"
          :key="radio.id"
          class="check layers-row layers-pick"
          :data-heard="radio.id"
        >
          <input
            type="checkbox"
            :checked="filter.sourceOn(radio.id)"
            @change="filter.setSource(radio.id, ($event.target as HTMLInputElement).checked)"
          />
          <span class="layers-name">{{ radio.name }}</span>
        </label>
        <label class="check layers-row layers-pick" :data-heard="INTERNET">
          <input
            type="checkbox"
            :checked="filter.sourceOn(INTERNET)"
            @change="filter.setSource(INTERNET, ($event.target as HTMLInputElement).checked)"
          />
          <span class="layers-name">{{ t("layers.box.internet") }}</span>
        </label>
        <div class="layers-head" data-group="kinds">{{ t("layers.box.kinds") }}</div>
        <label v-for="kind in filter.kinds" :key="kind" class="check layers-row layers-pick" :data-kind="kind">
          <input
            type="checkbox"
            :checked="filter.kindOn(kind)"
            @change="filter.setKind(kind, ($event.target as HTMLInputElement).checked)"
          />
          <span class="layers-name">{{ t(`layers.box.kind.${kind}`) }}</span>
        </label>
        <hr class="layers-rule" />
        <template v-for="(row, i) in rows" :key="row.id">
          <hr v-if="ruleBefore(row, i)" class="layers-rule" />
          <label class="check layers-row" :data-layer="row.id">
            <input type="checkbox" :checked="layers.ticked(row.id)" @change="onTick(row.id, $event)" />
            <LayerMark :name="row.mark" />
            <span class="layers-name">{{ t(row.name) }}</span>
            <span v-if="row.source" class="layers-source">{{ row.source }}</span>
            <span v-if="row.part === 'outside'" class="layers-count">{{ countText(row.id) }}</span>
          </label>
        </template>
        <hr class="layers-rule" />
        <div class="layers-head" data-group="map">{{ t("layers.box.map") }}</div>
        <label v-for="name in LOOKS" :key="name" class="check layers-row layers-pick" :data-look="name">
          <input v-model="look" type="radio" name="map-look" :value="name" />
          <span class="layers-name">{{ t(`layers.box.look.${name}`) }}</span>
        </label>
      </div>
    </div>
  </Teleport>
</template>
