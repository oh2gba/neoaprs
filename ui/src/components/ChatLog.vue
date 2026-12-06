<script setup lang="ts">
// The lines of a chat (Sked, a CQ chat), oldest to newest, each with its time, who wrote it and the
// text (always as text); ours on the tinted row as our messages are. The list follows the newest line
// while the reader is at its end and stays where he scrolled while he reads older ones; `toNewest`
// takes it to the end (after Send). `empty` is said while there is no line; null says nothing.
import { ref } from "vue";
import { useToNewest } from "@/composables/useToNewest";
import { dateTimeText, hourMinuteText } from "@/lib/format";

export interface ChatLine {
  id: number;
  at: string;
  call: string;
  text: string;
  ours: boolean;
}

const props = defineProps<{ lines: readonly ChatLine[]; label: string; empty: string | null }>();
const list = ref<HTMLElement | null>(null);
const toNewest = useToNewest(list, () => props.lines.at(-1)?.id, { keepReading: true });
defineExpose({ toNewest });
</script>

<template>
  <ol ref="list" class="chat-lines" tabindex="0" :aria-label="label">
    <li v-if="lines.length === 0 && empty !== null" class="empty">{{ empty }}</li>
    <li v-for="line in lines" :key="line.id" class="chat-line" :class="{ ours: line.ours }">
      <time class="chat-at mono" :datetime="line.at" :title="dateTimeText(line.at)">{{ hourMinuteText(line.at) }}</time>
      <span class="chat-call">{{ line.call }}</span>
      <span class="chat-text">{{ line.text }}</span>
    </li>
  </ol>
</template>
