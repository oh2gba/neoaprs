<script setup lang="ts">
// The lines of a chat (Sked, a CQ chat), oldest to newest, each with its time, who wrote it and the
// text (always as text); ours on the tinted row as our messages are. The list follows the newest line
// while the reader is at its end and stays where he scrolled while he reads older ones; `toNewest`
// takes it to the end (after Send). `empty` is said while there is no line; null says nothing. A line
// with the day stands before the first line of each day, since a line itself shows only its time. Right-click
// copies a line's text or its call (CopyMenu).
import { computed, ref } from "vue";
import CopyMenu from "@/components/CopyMenu.vue";
import { useCopyMenu } from "@/composables/useCopyMenu";
import { useToNewest } from "@/composables/useToNewest";
import { dateTimeText, dayText, hourMinuteText, sameDay } from "@/lib/format";

interface ChatLine {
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

/** The id of each line that opens a day, with that day as the language writes it. */
const days = computed(() => {
  const found = new Map<number, string>();
  let before: number | null = null;
  for (const line of props.lines) {
    const at = Date.parse(line.at);
    if (Number.isNaN(at)) continue;
    if (before === null || !sameDay(before, at)) found.set(line.id, dayText(new Date(at)));
    before = at;
  }
  return found;
});
/** The copy menu of a line: its text and who wrote it. */
const copy = useCopyMenu((item) => {
  const line = props.lines.find((l) => String(l.id) === item.dataset["id"]);
  return line === undefined
    ? []
    : [
        { kind: "message", text: line.text },
        { kind: "call", text: line.call },
      ];
});
</script>

<template>
  <ol ref="list" class="chat-lines" tabindex="0" :aria-label="label">
    <li v-if="lines.length === 0 && empty !== null" class="empty">{{ empty }}</li>
    <template v-for="line in lines" :key="line.id">
      <li v-if="days.has(line.id)" class="chat-day">{{ days.get(line.id) }}</li>
      <li class="chat-line copysource" :class="{ ours: line.ours }" :data-id="line.id" v-on="copy.on.value">
        <time class="chat-at mono" :datetime="line.at" :title="dateTimeText(line.at)">{{
          hourMinuteText(line.at)
        }}</time>
        <span class="chat-call">{{ line.call }}</span>
        <span class="chat-text">{{ line.text }}</span>
      </li>
    </template>
  </ol>
  <CopyMenu v-if="copy.menu.value" :key="copy.key.value" v-bind="copy.menu.value" @close="copy.close()" />
</template>
