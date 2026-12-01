<script setup lang="ts">
// The closed fold under an Ask: the request's Path. The path is calls or aliases separated by
// commas, or DIRECT for none; empty is each radio's own path (`usual`, null while the radios
// differ; the builder then starts from `first`, the path of the first radio it goes on that carries
// one). The request always goes with RFONLY after the path. An invalid path is orange with the
// reason in its title. The fold starts open when a path is typed. While the radio carries no path
// (`disabled`) the row is greyed with its value kept.
import { useId } from "vue";
import DisclosureBox from "@/components/DisclosureBox.vue";
import InfoTip from "@/components/InfoTip.vue";
import PathBuilder from "@/components/PathBuilder.vue";
import { t } from "@/i18n";
import { LIMITS } from "@/protocol/lists";

const props = withDefaults(
  defineProps<{
    path: string;
    usual: string | null;
    first?: string;
    problem: string;
    disabled?: boolean;
    pathless?: string;
  }>(),
  {
    first: "",
    disabled: false,
    pathless: undefined,
  },
);
const emit = defineEmits<{ "update:path": [path: string] }>();
const id = useId();
const opened = props.path.trim() !== "";
const about = (label: string): string => t("settings.about", { label });

function typed(event: Event): void {
  if (event.target instanceof HTMLInputElement) emit("update:path", event.target.value);
}
</script>

<template>
  <DisclosureBox class="settings-fold" :title="t('settings.fold.advanced')" :open="opened">
    <div
      class="field"
      :class="{ invalid: problem !== '', disabled }"
      :title="problem || (disabled ? pathless : undefined)"
    >
      <label :for="`${id}-path`">{{ t("route.path") }}</label>
      <div class="field-control">
        <input
          :id="`${id}-path`"
          class="input mono"
          type="text"
          :value="path"
          :placeholder="
            usual === null ? t('route.default') : t('route.default_path', { path: usual || t('route.direct') })
          "
          :aria-invalid="problem !== ''"
          :disabled="disabled"
          autocomplete="off"
          spellcheck="false"
          @input="typed"
        />
        <PathBuilder
          :value="path"
          :usual="usual ?? first"
          :disabled="disabled"
          :why="pathless"
          :offer-radio-only="false"
          :most="LIMITS.path.maxCalls - 1"
          @use="emit('update:path', $event)"
        />
        <InfoTip :label="about(t('route.path'))"
          ><span class="info-line">{{ t("route.request_path_tip") }}</span></InfoTip
        >
      </div>
    </div>
  </DisclosureBox>
</template>
