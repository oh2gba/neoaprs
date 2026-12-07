<script setup lang="ts">
// The group box over the Stations table that narrows it: the filter box (Esc clears it; when
// empty Esc goes on to close the newest card; what is typed anywhere on the page while the
// box is in sight goes to it, useTypeToSearch), the tickboxes "hide timed out", "direct only"
// and "heard by radio only" (shown once an internet-only station has been received), and
// "On map for" [3 h], the daemon's setting for how long a station stays on the map, changed at
// once with an Undo. Text and tickboxes belong to the table (StationsTable); the slot `info` puts the tab's (i)
// beside the box's title.
import { computed, ref } from "vue";
import { useTypeToSearch } from "@/composables/useTypeToSearch";
import { useDaemonContext } from "@/composables/useDaemonContext";
import { t } from "@/i18n";
import { STATION_HOURS_KEY, stationHours } from "@/lib/aging";
import { anyInternet } from "@/lib/channels";
import { FIELDS } from "@/lib/settings";

const filter = defineModel<string>("filter", { required: true });
const hideTimedOut = defineModel<boolean>("hideTimedOut", { required: true });
const directOnly = defineModel<boolean>("directOnly", { required: true });
const rfOnly = defineModel<boolean>("rfOnly", { required: true });
const { stations, settings } = useDaemonContext();

const internetKnown = computed(() => anyInternet(stations.value.values()));
const hours = computed(() =>
  String(
    stationHours({
      [STATION_HOURS_KEY]: settings.draft[STATION_HOURS_KEY] ?? settings.values.value[STATION_HOURS_KEY] ?? "",
    }),
  ),
);
const hourChoices = computed(() =>
  (FIELDS[STATION_HOURS_KEY]?.choices ?? []).map((c) => (typeof c === "string" ? { value: c, label: c } : c)),
);
function chooseHours(event: Event): void {
  settings.change({ [STATION_HOURS_KEY]: (event.target as HTMLSelectElement).value });
}

const box = ref<HTMLInputElement | null>(null);
useTypeToSearch(box);

function clearFilter(event: KeyboardEvent): void {
  if (filter.value === "") return;
  filter.value = "";
  event.preventDefault();
}
</script>

<template>
  <fieldset class="filters">
    <legend class="boxhead">
      <span>{{ t("station.table.filter") }}</span><slot name="info"></slot>
    </legend>
    <div class="toolbar">
      <input
        ref="box"
        v-model="filter"
        class="input filterbox"
        type="search"
        :placeholder="t('station.table.filter_title')"
        :title="t('station.table.filter_title')"
        :aria-label="t('station.table.filter_label')"
        @keydown.esc="clearFilter"
      />
      <div class="toolbar-checks">
        <label class="check"
          ><input v-model="hideTimedOut" type="checkbox" /> {{ t("station.table.hide_timed_out") }}</label
        >
        <label class="check"><input v-model="directOnly" type="checkbox" /> {{ t("station.table.direct_only") }}</label>
        <label v-if="internetKnown" class="check"
          ><input v-model="rfOnly" type="checkbox" /> {{ t("station.table.rf_only") }}</label
        >
        <label class="check onmap"
          >{{ t("station.table.on_map") }}
          <select id="stations-on-map" class="input" :value="hours" @change="chooseHours">
            <option v-for="choice in hourChoices" :key="choice.value" :value="choice.value">{{ choice.label }}</option>
          </select></label
        >
      </div>
    </div>
  </fieldset>
</template>
