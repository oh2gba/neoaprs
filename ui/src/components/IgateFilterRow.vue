<script setup lang="ts">
// The row of Settings, Internet whose button opens the window of the APRS-IS filter (IgateFilterDialog), which
// shows the filter in force, ours or the one written. Saving sends `igate/filter` (empty: ours, which follows the
// position and the Radius).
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
  <ActionRow id="set-igate-filter" :label="t('settings.filter.label')" :tip-label="t('settings.filter.tip_label')">
    <button id="set-igate-filter" ref="opener" class="btn" type="button" @click="opened = true">
      {{ t("settings.filter.open") }}
    </button>
    <template #tip>
      <span class="info-line">{{ t("settings.filter.tip1") }}</span>
      <span class="info-line">{{ t("settings.filter.tip2") }}</span>
    </template>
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
