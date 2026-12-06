<script setup lang="ts">
// A text to type elsewhere (an address, a command) in a box that selects on one click, with a
// Copy button that says Copied or Not copied for two seconds in the room of the longest of the
// three (`.twowords`), so nothing beside or under it moves.
import { onBeforeUnmount, ref } from "vue";
import { t } from "@/i18n";
import { copyText } from "@/lib/clipboard";

const props = defineProps<{ text: string }>();

const STATES = ["help.copy", "help.copied", "help.not_copied"] as const;
const state = ref<(typeof STATES)[number]>("help.copy");
let timer: ReturnType<typeof setTimeout> | undefined;

async function copy(): Promise<void> {
  state.value = (await copyText(props.text)) ? "help.copied" : "help.not_copied";
  clearTimeout(timer);
  timer = setTimeout(() => (state.value = "help.copy"), 2000);
}
onBeforeUnmount(() => clearTimeout(timer));
</script>

<template>
  <span class="copyfield">
    <code class="mono">{{ text }}</code>
    <button type="button" class="btn small" @click="copy">
      <span class="twowords"
        ><span
          v-for="one in STATES"
          :key="one"
          :class="{ 'twowords-off': one !== state }"
          :aria-hidden="one !== state || undefined"
          >{{ t(one) }}</span
        ></span
      >
    </button>
  </span>
</template>
