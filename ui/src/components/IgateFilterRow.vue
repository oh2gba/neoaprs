<script setup lang="ts">
// The row of Settings, Internet that opens the window of the APRS-IS filter (IgateFilterDialog): the filter now in
// force as the words of the row, ours or the one written. Saving sends `igate/filter` (empty: ours, which follows
// the position and the Radius).
import { ref } from "vue";
import ActionRow from "@/components/ActionRow.vue";
import IgateFilterDialog from "@/components/IgateFilterDialog.vue";
import { useDaemonContext } from "@/composables/useDaemonContext";
import { t } from "@/i18n";

const { igate, settings } = useDaemonContext();
const opener = ref<HTMLElement | null>(null);
const opened = ref(false);

function save(text: string): void {
  settings.change({ "igate/filter": text });
  opened.value = false;
}
</script>

<template>
  <ActionRow id="set-igate-filter" :label="t('settings.filter.label')">
    <button id="set-igate-filter" ref="opener" class="btn" type="button" @click="opened = true">
      {{ t("settings.filter.open") }}
    </button>
  </ActionRow>
  <Teleport v-if="opened" to="body">
    <IgateFilterDialog
      :opener="opener"
      :written="igate?.filter ?? ''"
      :ours="igate?.default_filter ?? ''"
      @save="save"
      @close="opened = false"
    />
  </Teleport>
</template>
