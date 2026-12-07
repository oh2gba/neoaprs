<script setup lang="ts">
// An (i) that opens an ExplainDialog: the title, one picture (the slot) and the lines under it. The (i) is the
// notes' own button, with a name for screen readers and no hover text; a press on it never folds the summary of a
// fold that it stands in.
import { ref } from "vue";
import ExplainDialog from "@/components/ExplainDialog.vue";

defineProps<{ label: string; title: string; lines: readonly string[] }>();
const button = ref<HTMLButtonElement | null>(null);
const open = ref(false);
</script>

<template>
  <span class="infotip explaininfo">
    <button
      ref="button"
      type="button"
      class="info-toggle"
      :aria-expanded="open"
      :aria-label="label"
      @click.prevent="open = true"
      v-text="'i'"
    ></button>
    <Teleport v-if="open" to="body">
      <ExplainDialog :title="title" :opener="button" @close="open = false">
        <slot></slot>
        <p v-for="line in lines" :key="line">{{ line }}</p>
      </ExplainDialog>
    </Teleport>
  </span>
</template>
