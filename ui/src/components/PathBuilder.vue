<script setup lang="ts">
// The path builder of a path field: a small button beside the field that opens PathBuilderDialog.
// The dialog starts from the path in the field, or at Default from `usual` (what the field sends
// while it is empty). `use` writes the path built back to the field, "" for Default.
// The dialog is teleported to the body so that no form or box around the field styles it, submits
// on Enter, or closes on a press that it takes for a press outside.
// `station` names the station whose path this is: its field also says Radio only as RFONLY last, and
// a station at Default can carry the tick (`DEFAULT,RFONLY`, as stationText writes it); a radio's
// path has RFONLY among its calls. `radio` is the radio whose path it is: the digipeaters offered are
// those that radio heard (none named: those heard by a radio that sends). `most` is how many
// elements the path may have there.
import { computed, inject, ref } from "vue";
import IconButton from "@/components/IconButton.vue";
import PathBuilderDialog from "@/components/PathBuilderDialog.vue";
import { DAEMON_KEY } from "@/composables/useDaemonContext";
import { useRadios } from "@/composables/useRadios";
import { t } from "@/i18n";
import { hopsOf, pathOf, stationStart, stationText } from "@/lib/pathbuilder";
import { LIMITS } from "@/protocol/lists";
import type { StationRow } from "@/protocol/protocol";
import { stationNow } from "@/lib/pageclock";

const props = withDefaults(
  defineProps<{
    value: string;
    usual: string;
    station?: string;
    radio?: number | null;
    disabled?: boolean;
    most?: number;
  }>(),
  {
    station: undefined,
    radio: null,
    disabled: false,
    most: LIMITS.path.maxCalls,
  },
);
const emit = defineEmits<{ use: [path: string] }>();
const RFONLY = LIMITS.path.rfOnly;

const page = inject(DAEMON_KEY, null);
const radios = useRadios();
/** A station counts when the radio heard it, or a radio that can send heard it, not one that only listens (an unknown radio counts too). */
const counts = (row: StationRow): boolean => {
  const heard = Object.keys(row.heard ?? {});
  if (props.radio !== null) return heard.includes(String(props.radio));
  return heard.length === 0 || heard.some((id) => radios.byId(Number(id))?.carriesPath ?? true);
};
const stations = computed(
  () => new Map([...(page?.stations.value ?? new Map<string, StationRow>())].filter(([, row]) => counts(row))),
);
const now = computed(() => page?.now.value ?? stationNow());
const own = computed(() => page?.config.value?.values["station/call"] ?? "");
const open = ref(false);
const trigger = ref<InstanceType<typeof IconButton> | null>(null);
const opener = computed(() => (trigger.value?.$el as HTMLElement | undefined) ?? null);
const forStation = computed(() => props.station !== undefined);
const read = computed(() => (forStation.value ? stationStart(props.value) : null));
const atDefault = computed(() => read.value?.isDefault ?? props.value.trim() === "");
/** A station's Default is the radio's path without the RFONLY the radio's own path has, which its tick is for. */
const usualHops = computed(() => {
  const hops = hopsOf(props.usual);
  return forStation.value ? hops.filter((hop) => hop !== RFONLY) : hops;
});
const start = computed(() => {
  if (read.value === null) return atDefault.value ? usualHops.value : hopsOf(props.value);
  const ticked = read.value.hops[read.value.hops.length - 1] === RFONLY;
  return atDefault.value ? [...usualHops.value, ...(ticked ? [RFONLY] : [])] : read.value.hops;
});

function close(): void {
  open.value = false;
}

function use(hops: string[], isDefault: boolean): void {
  if (forStation.value) emit("use", stationText(hops, isDefault));
  else emit("use", isDefault ? "" : pathOf(hops));
  close();
}
</script>

<template>
  <IconButton
    ref="trigger"
    kind="path"
    class="pathbuild-open"
    :label="t('pathbuilder.open')"
    :disabled="disabled"
    @click="open = true"
  />
  <Teleport v-if="open" to="body">
    <PathBuilderDialog
      :start="start"
      :starts-default="atDefault"
      :usual="usualHops"
      :ticks-default="forStation"
      :radio="radio"
      :most="most"
      :own="own"
      :station="station"
      :stations="stations"
      :now="now"
      :opener="opener"
      @use="use"
      @close="close"
    />
  </Teleport>
</template>
