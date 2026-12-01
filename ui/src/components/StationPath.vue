<script setup lang="ts">
// Path field for messages to one station. Empty means automatic: the first two attempts use the
// path last heard to reach the station (`heard`), the rest use the beacon path (`fallback`).
// DIRECT is an own path with no digipeaters. Saved on change or Enter; the clear button
// restores the automatic choice. While the radio in force carries no path (`pathless`) the
// automatic choice is the reply path (`reply`) or direct. With `room`, the bytes of text a message
// holds with no path, a path that leaves none is marked and not saved; `draft` says what is typed.
import { computed, ref, useId, watch } from "vue";
import PathBuilder from "@/components/PathBuilder.vue";
import { t } from "@/i18n";
import { DIRECT, parsePathSetting } from "@/lib/calls";
import { effectivePath, textByPath } from "@/lib/messages";
import { LIMITS } from "@/protocol/lists";

const props = withDefaults(
  defineProps<{
    call: string;
    paths: ReadonlyMap<string, string>;
    fallback: string;
    heard?: string | null;
    pathless?: string;
    reply?: string;
    room?: number | null;
    rfOnly?: boolean;
  }>(),
  {
    heard: null,
    pathless: undefined,
    reply: "",
    room: null,
    rfOnly: false,
  },
);
const emit = defineEmits<{ set: [call: string, path: string]; clear: [call: string]; draft: [path: string] }>();

const id = useId();
const effective = computed(() => effectivePath(props.paths, props.fallback, props.call));
/** The station's own path as the field writes it; DIRECT when it has no digipeaters. */
const own = computed(() => (!effective.value.own ? "" : effective.value.text === "" ? DIRECT : effective.value.text));
const draft = ref(own.value);
const setting = computed(() => parsePathSetting(draft.value));
const left = computed(() => textByPath(props.room, draft.value, props.rfOnly));
const invalid = computed(() => setting.value === null || (left.value != null && left.value <= 0));

watch([() => props.call, own], () => (draft.value = own.value));
watch(draft, (path) => emit("draft", path));

/** The one line under the field: what the messages go by. */
const line = computed(() => {
  const word = (path: string): string => (path === "" ? t("route.direct") : path);
  if (effective.value.own) return t("route.own", { path: word(effective.value.text) });
  if (props.pathless !== undefined)
    return t("route.auto", { path: props.reply === "" ? t("route.direct") : t("route.via", { hops: props.reply }) });
  if (props.heard === null || props.heard === props.fallback) return t("route.auto", { path: word(props.fallback) });
  if (props.heard === "") return t("route.auto_direct", { path: word(props.fallback) });
  return t("route.auto_via", { heard: props.heard, path: word(props.fallback) });
});

function save(): void {
  const found = setting.value;
  if (found === null || invalid.value) return;
  if (found.kind === "auto") {
    draft.value = "";
    if (effective.value.own) emit("clear", props.call);
    return;
  }
  const text = found.kind === "direct" ? DIRECT : found.calls.join(",");
  draft.value = text;
  if (text !== own.value) emit("set", props.call, text);
}

/** Put the built path into the field and save it. */
function build(path: string): void {
  draft.value = path;
  save();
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
      :placeholder="t('route.automatic')"
      :title="setting === null ? t('route.calls_hint', { max: LIMITS.path.maxCalls }) : undefined"
      autocomplete="off"
      spellcheck="false"
      @change="save"
    />
    <PathBuilder
      :value="draft"
      :usual="pathless !== undefined && !effective.own ? reply : effective.text"
      :station="call"
      :offer-radio-only="false"
      :most="rfOnly ? LIMITS.path.maxCalls - 1 : LIMITS.path.maxCalls"
      @use="build"
    />
    <button
      v-if="effective.own"
      type="button"
      class="xbtn use-default"
      :aria-label="t('route.use_auto')"
      :title="t('route.use_auto')"
      @click="emit('clear', call)"
    >
      ×
    </button>
    <slot />
    <span class="path-line muted">{{ line }}</span>
  </div>
</template>
