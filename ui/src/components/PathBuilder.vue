<script setup lang="ts">
// The path builder of a path field: a small button beside the field that opens PathBuilderDialog.
// The dialog starts from the path in the field, or at Default from `usual` (what the field sends
// while it is empty). `use` writes the path built back to the field, "" for Default.
// The dialog is teleported to the body so that no form or box around the field styles it, submits
// on Enter, or closes on a press that it takes for a press outside.
// `why` is the reason the button is off. `station` names the station whose path this is.
// `offerRadioOnly` is off where the field's owner adds RFONLY itself or has its own tick for it;
// `most` is how many elements the path may have there.
// The digipeaters offered come from stations heard by a radio that may carry a path.
import { computed, inject, ref } from "vue";
import IconButton from "@/components/IconButton.vue";
import PathBuilderDialog from "@/components/PathBuilderDialog.vue";
import { DAEMON_KEY } from "@/composables/useDaemonContext";
import { useRadios } from "@/composables/useRadios";
import { t } from "@/i18n";
import { callList } from "@/lib/calls";
import { hopsOf } from "@/lib/pathbuilder";
import { LIMITS } from "@/protocol/lists";
import type { StationRow } from "@/protocol/protocol";

const props = withDefaults(
  defineProps<{
    value: string;
    usual: string;
    station?: string;
    disabled?: boolean;
    why?: string;
    offerRadioOnly?: boolean;
    most?: number;
  }>(),
  {
    station: undefined,
    disabled: false,
    why: undefined,
    offerRadioOnly: true,
    most: LIMITS.path.maxCalls,
  },
);
const emit = defineEmits<{ use: [path: string] }>();
const RFONLY = "RFONLY";

const page = inject(DAEMON_KEY, null);
const radios = useRadios();
/** A station counts when a radio that may carry a path heard it (an unknown radio counts too). */
const counts = (row: StationRow): boolean => {
  const heard = Object.keys(row.heard ?? {});
  return heard.length === 0 || heard.some((id) => radios.byId(Number(id))?.carriesPath ?? true);
};
const stations = computed(
  () => new Map([...(page?.stations.value ?? new Map<string, StationRow>())].filter(([, row]) => counts(row))),
);
const now = computed(() => page?.now.value ?? Date.now());
const own = computed(() => page?.config.value?.values["station/call"] ?? "");
const open = ref(false);
const trigger = ref<InstanceType<typeof IconButton> | null>(null);
const opener = computed(() => (trigger.value?.$el as HTMLElement | undefined) ?? null);
const atDefault = computed(() => props.value.trim() === "");
/** Where the owner adds RFONLY itself, the PATH is shown and given without it. */
const owned = (hops: string[]): string[] => (props.offerRadioOnly ? hops : hops.filter((hop) => hop !== RFONLY));
const usualHops = computed(() => owned(hopsOf(props.usual)));
const start = computed(() => (atDefault.value ? usualHops.value : owned(hopsOf(props.value))));

function close(): void {
  open.value = false;
}

function use(path: string): void {
  const kept = path === "" ? [] : owned(callList(path));
  emit("use", path === "" ? "" : kept.length > 0 ? kept.join(",") : LIMITS.path.direct);
  close();
}
</script>

<template>
  <IconButton
    ref="trigger"
    kind="path"
    class="pathbuild-open"
    :label="t('pathbuilder.open')"
    :title="disabled ? why : undefined"
    :disabled="disabled"
    @click="open = true"
  />
  <Teleport v-if="open" to="body">
    <PathBuilderDialog
      :start="start"
      :starts-default="atDefault"
      :usual="usualHops"
      :offer-radio-only="offerRadioOnly"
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
