<script setup lang="ts">
// A radio's path (`radio/<id>/path`, in its box under Radio type) as one choice: Default (the empty
// setting; the path the radio takes then, `recommended`), Direct only, and Custom with a field for
// calls. Default and Direct only apply at once (`choose`); custom calls apply on Enter or blur
// (`commit`), Esc (`cancel`) restores the path in force. A path that is neither of the first two shows
// as Custom. An empty custom field is Default again. The PathBuilder button builds from the path in
// force; Use applies it at once. Radio only is a tick of the builder, RFONLY last in the calls. Its (i) is the
// pop-up of what a path is.
import { computed, ref, watch } from "vue";
import PathBuilder from "@/components/PathBuilder.vue";
import SettingsField from "@/components/SettingsField.vue";
import TabInfo from "@/components/TabInfo.vue";
import { t } from "@/i18n";
import { DIRECT, callListText } from "@/lib/calls";
import { confirms } from "@/lib/ime";
import type { Choice } from "@/lib/settingchoices";
import type { FieldInfo } from "@/lib/settings";

const props = defineProps<{
  id: string;
  info: FieldInfo;
  modelValue: string;
  error: string;
  changed: boolean;
  recommended: string;
  /** the radio whose path it is: the path builder offers the digipeaters it heard */
  radio: number;
}>();
const emit = defineEmits<{
  "update:modelValue": [value: string];
  choose: [value: string];
  commit: [next: EventTarget | null];
  cancel: [];
}>();

const RECOMMENDED_CHOICE = "recommended";
const DIRECT_CHOICE = "direct";
const CUSTOM_CHOICE = "custom";

/** Which of the three choices the setting stands at. */
const kind = computed(() => {
  const text = callListText(props.modelValue);
  return text === "" ? RECOMMENDED_CHOICE : text === DIRECT ? DIRECT_CHOICE : CUSTOM_CHOICE;
});
const typing = ref(kind.value === CUSTOM_CHOICE);
/** The field was changed since Custom was picked: leaving it unchanged sends nothing. */
const edited = ref(false);
const shown = computed(() => (typing.value ? CUSTOM_CHOICE : kind.value));
/**
 * The calls the field starts with: the path in force when custom, else the Default to edit
 * from.
 */
const start = computed(() => (kind.value === CUSTOM_CHOICE ? props.modelValue : props.recommended));
const text = ref(start.value);

const choices = computed<Choice[]>(() => [
  { value: RECOMMENDED_CHOICE, label: t("settings.path.recommended", { path: props.recommended }) },
  { value: DIRECT_CHOICE, label: t("settings.path.direct") },
  { value: CUSTOM_CHOICE, label: t("settings.path.custom") },
]);
const field = computed<FieldInfo>(() => ({ ...props.info, kind: "choice", choices: choices.value }));

// the path in force changes (the daemon took a choice, another page changed it): the field follows
// unless being typed in
watch(
  () => props.modelValue,
  () => {
    if (edited.value) return;
    typing.value = kind.value === CUSTOM_CHOICE;
    text.value = start.value;
  },
);

function pick(value: string): void {
  if (value === CUSTOM_CHOICE) {
    typing.value = true;
    edited.value = false;
    text.value = start.value;
    return;
  }
  typing.value = false;
  edited.value = false;
  emit("choose", value === DIRECT_CHOICE ? DIRECT : "");
}

/** The path built in the path builder, applied at once. */
function build(path: string): void {
  edited.value = false;
  emit("choose", path);
}

function type(event: Event): void {
  if (!(event.target instanceof HTMLInputElement)) return;
  edited.value = true;
  text.value = event.target.value;
  emit("update:modelValue", event.target.value);
}

function leave(event: FocusEvent): void {
  if (edited.value) emit("commit", event.relatedTarget);
  else typing.value = kind.value === CUSTOM_CHOICE;
  edited.value = false;
}

function enter(event: KeyboardEvent): void {
  if (!confirms(event)) return;
  event.preventDefault();
  if (edited.value) emit("commit", null);
  edited.value = false;
}

function escape(event: KeyboardEvent): void {
  event.stopPropagation();
  if (edited.value) emit("cancel");
  edited.value = false;
  typing.value = kind.value === CUSTOM_CHOICE;
  text.value = start.value;
}

// a path the daemon refused stays in the field
watch(
  () => props.error,
  (now) => {
    if (now !== "" && props.changed) {
      typing.value = true;
      edited.value = true;
    }
  },
);
</script>

<template>
  <SettingsField
    :id="id"
    class="pathfield"
    :info="field"
    :model-value="shown"
    fallback=""
    :error="error"
    :changed="changed"
    @update:model-value="pick"
  >
    <template #after>
      <input
        v-if="typing"
        :id="`${id}-typed`"
        class="input mono"
        type="text"
        autocomplete="off"
        spellcheck="false"
        :value="text"
        :placeholder="recommended"
        :aria-label="t('settings.path.custom_label')"
        @input="type"
        @blur="leave"
        @keydown.enter="enter"
        @keydown.esc="escape"
      />
      <PathBuilder :value="modelValue" :usual="recommended" :radio="radio" @use="build" />
      <TabInfo scene="settings.path" />
    </template>
  </SettingsField>
</template>
