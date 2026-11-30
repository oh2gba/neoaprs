<script setup lang="ts">
// A scene of a gateway's pop-up (PairInfo). A station on the first radio sends with the path as it
// is typed over it; the gateway, your station under its call, is between the two radios. With the
// gateway's call in the path the packet crosses to the second radio, its path as sent under it and
// a tick; with `stopped` the path does not name the call and the way to the second radio is
// crossed out. Drawn in the help pictures' style (styles/helppictures.css), 300 wide so that its
// words keep their size in the dialog of a phone; the paths' pills and the gateway's frame take
// their widths from their labels as drawn, and a radio's name is cut to fit its box (never in the
// dialog's title).
import { computed, nextTick, onMounted, reactive, ref, watch } from "vue";
import HelpLabel from "@/help/HelpLabel.vue";
import { arrow } from "@/help/draw";
import { t } from "@/i18n";

const props = defineProps<{ first: string; second: string; call: string; stopped?: boolean }>();
const NAME_MAX = 14;
const cut = (name: string): string => (name.length > NAME_MAX ? `${name.slice(0, NAME_MAX - 1)}…` : name);
const a = computed(() => cut(props.first));
const b = computed(() => cut(props.second));
/** The path as the sender types it, and as the gateway sends it on. */
const typed = computed(() => (props.stopped ? "WIDE2-1" : `${props.call},WIDE2-1`));
const sent = computed(() => `${props.call}*,WIDE2-1`);

/** The widths of the labels as the page's font draws them; until they are measured, 7.3 px a
 * character of the 12 px label. */
const svg = ref<SVGSVGElement | null>(null);
const drawn = reactive<Record<string, number>>({});
const widthOf = (key: string, text: string): number => drawn[key] ?? text.length * 7.3;
function measure(): void {
  for (const label of svg.value?.querySelectorAll<SVGTextContentElement>("[data-fit]") ?? []) {
    const key = label.dataset["fit"];
    if (key !== undefined && typeof label.getComputedTextLength === "function")
      drawn[key] = label.getComputedTextLength();
  }
}
onMounted(measure);
watch(
  () => [props.call, props.stopped],
  () => void nextTick(measure),
);

/** A pill as wide as its text and 5 px at each side. */
const typedPill = computed(() => Math.ceil(widthOf("typed", typed.value) + 10));
const sentPill = computed(() => Math.ceil(widthOf("sent", sent.value) + 10));
/** The gateway's frame, centred, as wide as its call and 6 px at each side, 74 at least. */
const frame = computed(() => {
  const width = Math.max(74, Math.ceil(widthOf("call", props.call) + 12));
  return { x: 150 - width / 2, width, end: 150 + width / 2 };
});
</script>

<template>
  <svg
    ref="svg"
    class="hp pairpic"
    :class="stopped ? 'pairpic-stays' : 'pairpic-crosses'"
    :viewBox="stopped ? '0 0 300 60' : '0 0 300 84'"
    role="img"
    :aria-label="
      stopped
        ? t('settings.pair.explain.picture_stop', { first, call })
        : t('settings.pair.explain.picture', { first, second, call })
    "
  >
    <rect class="hp-solid" x="2" y="2" :width="typedPill" height="18" rx="4" />
    <HelpLabel :x="7" :y="16" :text="typed" start data-fit="typed" />
    <rect class="hp-card" x="2" y="26" width="98" height="30" rx="6" />
    <text class="hp-word" x="51" y="46">{{ a }}</text>
    <path class="hp-flow" :d="arrow(102, 41, frame.x - 2, 41)" />
    <rect class="hp-frame" :x="frame.x" y="26" :width="frame.width" height="30" rx="8" />
    <HelpLabel :x="150" :y="45" :text="call" data-fit="call" />
    <g :class="{ 'hp-faded': stopped }">
      <rect class="hp-card" x="200" y="26" width="98" height="30" rx="6" />
      <text class="hp-word" x="249" y="46">{{ b }}</text>
    </g>
    <template v-if="stopped">
      <path class="hp-dim hp-dash" :d="arrow(frame.end + 2, 41, 198, 41)" />
      <path class="hp-bad" :d="`M${frame.end + 2} 36l9 10m0-10l-9 10`" />
    </template>
    <template v-else>
      <path class="hp-flow" :d="arrow(frame.end + 2, 41, 198, 41)" />
      <path class="hp-ok" d="M258 13l5 5 10-10" />
      <rect class="hp-solid" :x="298 - sentPill" y="62" :width="sentPill" height="18" rx="4" />
      <HelpLabel :x="303 - sentPill" :y="76" :text="sent" start data-fit="sent" />
    </template>
  </svg>
</template>
