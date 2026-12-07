<script setup lang="ts">
// The picture of a box heading's pop-up (TabInfo): the scene's shapes (lib/scenes.ts) in the help pictures' style
// (styles/helppictures.css), 300 wide so that its words keep their size in the dialog of a phone. A pill takes its
// width from its text as drawn; a text drawn wider than its room is squeezed to it.
import { computed, nextTick, onMounted, reactive, ref, watch } from "vue";
import { locale } from "@/i18n";
import { FRAME_WIDTH, PILL_HEIGHT, guessWidth, sceneOf, type SceneName } from "@/lib/scenes";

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
const pillWidth = (at: number, text: string, max: number): number =>
  Math.ceil(Math.min(width(at, text, "label"), max) + 10);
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
        :class="`hp-${shape.look}`"
        :x="shape.x"
        :y="shape.y"
        :width="shape.w"
        :height="shape.h"
        :rx="shape.look === 'card' ? 6 : 8"
      />
      <path v-else-if="shape.kind === 'stroke'" :class="shape.look" :d="shape.d" />
      <template v-else-if="shape.kind === 'pill'">
        <rect
          class="hp-solid"
          :x="shape.x"
          :y="shape.y"
          :width="pillWidth(at, shape.text, shape.max)"
          :height="PILL_HEIGHT"
          rx="4"
        />
        <text
          class="hp-label hp-label-start"
          :x="shape.x + 5"
          :y="shape.y + 13"
          :data-fit="at"
          v-bind="squeeze(at, shape.text, 'label', shape.max)"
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
