<script setup lang="ts">
// Columns in the Packets tab's toolbar: a button that opens a box with a tick for each column of the form
// shown, as the map's Layers box has one for each layer; the last ticked one cannot be taken away. It closes
// on Esc, a click outside or the focus moving away (usePopup).
import { computed, ref } from "vue";
import { t } from "@/i18n";
import { usePacketColumns } from "@/composables/usePacketFilter";
import { usePopup } from "@/composables/usePopup";
import { COLUMNS, COLUMN_HEAD, shownColumns, type PacketColumn, type PacketForm } from "@/lib/packetcolumns";

const props = defineProps<{ form: PacketForm }>();
const { hidden } = usePacketColumns();
const open = ref(false);
const root = ref<HTMLElement | null>(null);
const button = ref<HTMLButtonElement | null>(null);
const popup = usePopup({ open, root, trigger: button, close: () => (open.value = false), stopEscape: true });
const shown = computed(() => shownColumns(props.form, hidden.value));

function tick(column: PacketColumn, on: boolean): void {
  hidden.value = on ? hidden.value.filter((one) => one !== column) : [...hidden.value, column];
}
</script>

<template>
  <div ref="root" class="packetcols" @keydown="popup.onEscape">
    <button ref="button" type="button" class="btn" :aria-expanded="open" @click="open = !open">
      {{ t("packets.columns") }}
    </button>
    <div v-if="open" class="packetcols-box" role="group" :aria-label="t('packets.columns')">
      <label v-for="column in COLUMNS[form]" :key="column" class="check packetcols-row" :data-column="column">
        <input
          type="checkbox"
          :checked="shown.includes(column)"
          :disabled="shown.length === 1 && shown.includes(column)"
          @change="tick(column, ($event.target as HTMLInputElement).checked)"
        />
        {{ t(COLUMN_HEAD[column]) }}
      </label>
    </div>
  </div>
</template>
