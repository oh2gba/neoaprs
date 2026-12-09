<script setup lang="ts">
// The picture of a box heading's pop-up (TabInfo): the scene's shapes (lib/scenes.ts) in the help pictures' style
// (styles/helppictures.css), 300 wide so that its words keep their size in the dialog of a phone. A pill takes its
// width from its text as drawn; a text drawn wider than its room is squeezed to it. A shape with a motion carries its
// class, which moves or lights it (styles/helppictures.css).
import { computed, nextTick, onMounted, reactive, ref, watch } from "vue";
import { locale } from "@/i18n";
import {
  FRAME_WIDTH,
  PILL_HEIGHT,
  guessWidth,
  sceneOf,
  type Box,
  type Motion,
  type Pill,
  type SceneName,
} from "@/lib/scenes";

const props = defineProps<{ scene: SceneName; call: string; label: string }>();
const drawn = computed(() => sceneOf(props.scene, props.call));

const svg = ref<SVGSVGElement | null>(null);
/** The widths of the texts as the page's fonts draw them, by their place in the scene. */
const measured = reactive<Record<number, number>>({});
function measure(): void {
  for (const text of svg.value?.querySelectorAll<SVGTextContentElement>("[data-fit]") ?? []) {
    if (typeof text.getComputedTextLength !== "function") continue;
    // the natural length, not the squeezed one
    const squeezed = text.getAttribute("textLength");
    text.removeAttribute("textLength");
    const length = text.getComputedTextLength();
    if (squeezed !== null) text.setAttribute("textLength", squeezed);
    // nothing drawn (a hidden page): the guess stands
    if (length > 0) measured[Number(text.dataset["fit"])] = length;
  }
}
onMounted(measure);
watch([() => props.scene, () => props.call, locale], () => void nextTick(measure));

const width = (at: number, text: string, font: "label" | "word"): number => measured[at] ?? guessWidth(text, font);
/** The squeeze of a text wider than its room: its length set to the room. */
const squeeze = (at: number, text: string, font: "label" | "word", max: number) =>
  width(at, text, font) > max ? { textLength: max, lengthAdjust: "spacingAndGlyphs" } : {};
const fontOf = (pill: Pill): "label" | "word" => (pill.chip ? "word" : "label");
const pillWidth = (at: number, pill: Pill): number =>
  Math.ceil(Math.min(width(at, pill.text, fontOf(pill)), pill.max) + 10);
const LOOKS: Record<Box["look"], string> = { card: "hp-card", frame: "hp-frame", map: "hp-map", glow: "hp-glow" };
const MOTIONS: Record<Motion, string> = {
  asked: "hp-motion hp-motion-asked",
  added: "hp-motion hp-motion-added",
  answer: "hp-motion hp-motion-answer",
  reads: "hp-motion hp-motion-reads",
};
const moving = (motion: Motion | undefined): string | undefined => motion && MOTIONS[motion];
/** The plate of a pill and the class of its words: a chip orange or in the accent, else the frame's code. */
const plateOf = (pill: Pill): [string, string] =>
  pill.chip === "travel"
    ? ["hp-chip hp-travel", "hp-word hp-on-travel"]
    : pill.chip === "accent"
      ? ["hp-chip", "hp-word hp-on-accent"]
      : ["hp-solid", "hp-label"];
</script>

<template>
  <svg
    ref="svg"
    class="hp explainpic"
    :viewBox="`0 0 ${FRAME_WIDTH} ${drawn.height}`"
    role="img"
    :aria-label="label"
    :data-scene="scene"
  >
    <template v-for="(shape, at) in drawn.shapes" :key="at">
      <rect
        v-if="shape.kind === 'box'"
        :class="[LOOKS[shape.look], moving(shape.motion)]"
        :x="shape.x"
        :y="shape.y"
        :width="shape.w"
        :height="shape.h"
        :rx="shape.look === 'card' || shape.look === 'glow' ? 6 : 8"
      />
      <path v-else-if="shape.kind === 'stroke'" :class="shape.look" :d="shape.d" />
      <template v-else-if="shape.kind === 'pill'">
        <rect
          :class="[plateOf(shape)[0], moving(shape.motion)]"
          :x="shape.x"
          :y="shape.y"
          :width="pillWidth(at, shape)"
          :height="PILL_HEIGHT"
          rx="4"
        />
        <text
          :class="[plateOf(shape)[1], 'hp-label-start', moving(shape.motion)]"
          :x="shape.x + 5"
          :y="shape.y + 13"
          :data-fit="at"
          v-bind="squeeze(at, shape.text, fontOf(shape), shape.max)"
        >
          {{ shape.text }}
        </text>
      </template>
      <text
        v-else
        :class="[shape.font === 'label' ? 'hp-label' : 'hp-word', { 'hp-label-start': shape.start }]"
        :x="shape.x"
        :y="shape.y"
        :data-fit="at"
        v-bind="squeeze(at, shape.text, shape.font, shape.max)"
      >
        {{ shape.text }}
      </text>
    </template>
  </svg>
</template>
