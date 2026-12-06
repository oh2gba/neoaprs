<script setup lang="ts">
// Path field for messages to one station on one radio. Empty means Default: the first two attempts use the
// path last heard to reach the station (`heard`), the rest use the beacon path (`fallback`); the empty field
// shows greyed the path the next message takes.
// DIRECT is an own path with no digipeaters. Radio only (`rfOnly`) is the last element of the path, RFONLY:
// a station at Default can carry it (`DEFAULT,RFONLY`, which keeps following the Default path). Saved on
// change or Enter; the clear button restores Default and takes Radio only off. Where the station came by a
// gateway on a Mercury radio the automatic choice is the way back through it (`reply`). With `room`, the
// bytes of text a message holds with no path, a path that leaves none is marked and not saved; `draft` says
// what is typed.
import { computed, ref, useId, watch } from "vue";
import PathBuilder from "@/components/PathBuilder.vue";
import { t } from "@/i18n";
import { DEFAULT_WORD, DIRECT, parseStationPath } from "@/lib/calls";
import { effectivePath, textByPath } from "@/lib/messages";
import { LIMITS } from "@/protocol/lists";

const props = withDefaults(
  defineProps<{
    call: string;
    paths: ReadonlyMap<string, string>;
    fallback: string;
    heard?: string | null;
    reply?: string;
    room?: number | null;
    rfOnly?: boolean;
    /** the radio whose path this is */
    radio?: number | null;
  }>(),
  {
    heard: null,
    reply: "",
    room: null,
    rfOnly: false,
    radio: null,
  },
);
const emit = defineEmits<{
  set: [call: string, path: string];
  clear: [call: string];
  rfOnly: [call: string, on: boolean];
  draft: [path: string];
}>();

const id = useId();
const effective = computed(() => effectivePath(props.paths, props.fallback, props.call));
/** The station's own path, direct as DIRECT; null when it has none. */
const ownPath = computed(() =>
  !effective.value.own ? null : effective.value.text === "" ? DIRECT : effective.value.text,
);
/** The station's own path as the field writes it, RFONLY last when Radio only: Default is empty, or `DEFAULT,RFONLY`. */
const own = computed(() => {
  if (!props.rfOnly) return ownPath.value ?? "";
  return [ownPath.value ?? DEFAULT_WORD, LIMITS.path.rfOnly].join(",");
});
const draft = ref(own.value);
const parsed = computed(() => parseStationPath(draft.value));
const left = computed(() => textByPath(props.room, draft.value));
const invalid = computed(() => parsed.value === null || (left.value != null && left.value <= 0));
/** Whether the station has anything of its own here: a path or Radio only. */
const changed = computed(() => effective.value.own || props.rfOnly);

watch([() => props.call, own], () => (draft.value = own.value));
watch(draft, (path) => emit("draft", path));

/** Greyed in the empty field: the path the next message takes (the way back, the path heard, else the beacon's). */
const usedNow = computed(() => {
  const path = props.reply !== "" ? props.reply : (props.heard ?? props.fallback);
  return path === "" ? DIRECT : path;
});

/** The one line under the field: what the messages go by. */
const line = computed(() => {
  const word = (path: string): string => (path === "" ? t("route.direct") : path);
  if (effective.value.own) return t("route.own", { path: word(effective.value.text) });
  if (props.reply !== "") return t("route.auto", { path: t("route.via", { hops: props.reply }) });
  if (props.heard === null || props.heard === props.fallback) return t("route.auto", { path: word(props.fallback) });
  if (props.heard === "") return t("route.auto_direct", { path: word(props.fallback) });
  return t("route.auto_via", { heard: props.heard, path: word(props.fallback) });
});

function save(): void {
  const found = parsed.value;
  if (found === null || invalid.value) return;
  const { setting, rfOnly } = found;
  const text = setting.kind === "direct" ? DIRECT : setting.kind === "calls" ? setting.calls.join(",") : "";
  const label = text === "" ? DEFAULT_WORD : text;
  draft.value = rfOnly ? `${label},${LIMITS.path.rfOnly}` : text;
  if (text !== (ownPath.value ?? "")) {
    if (text === "") emit("clear", props.call);
    else emit("set", props.call, text);
  }
  if (rfOnly !== props.rfOnly) emit("rfOnly", props.call, rfOnly);
}

/** Put the built path into the field and save it. */
function build(path: string): void {
  draft.value = path;
  save();
}

/** Back to Default: the path and Radio only both go. */
function useDefault(): void {
  if (effective.value.own) emit("clear", props.call);
  if (props.rfOnly) emit("rfOnly", props.call, false);
}
</script>

<template>
  <div class="pathbox">
    <label :for="id" class="path-label">{{ t("route.path") }}</label>
    <input
      :id="id"
      v-model="draft"
      class="input mono grow"
      :class="{ invalid }"
      type="text"
      :placeholder="usedNow"
      :title="parsed === null ? t('route.calls_hint', { max: LIMITS.path.maxCalls }) : undefined"
      autocomplete="off"
      spellcheck="false"
      @change="save"
    />
    <PathBuilder :value="draft" :usual="reply || fallback" :station="call" :radio="radio" @use="build" />
    <button
      v-if="changed"
      type="button"
      class="xbtn use-default"
      :aria-label="t('route.use_auto')"
      :title="t('route.use_auto')"
      @click="useDefault"
    >
      ×
    </button>
    <span class="path-line muted">{{ line }}</span>
  </div>
</template>
