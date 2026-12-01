<script setup lang="ts">
// The picture of the path builder, in the drawings of the Masterclass's PATH deck: you (the car) at
// the left, one station per hop (the house with an antenna for a fill-in digipeater, the tower for
// a wide-area or named one) with the element as it reads when the packet reaches it, and the other
// station (the house) at the right. It plays in a loop: the reach and the waves of whoever sends,
// station after station, then the tick at the other station. A hop has an × that removes it.
// The drawing is as wide as its frame (300 to 560 units), one unit a pixel, so that a phone gets
// readable labels and an × a finger can press; labels and roles show where they have the room.
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { useElementWidth } from "@/composables/useElementWidth";
import { t } from "@/i18n";
import type { MessageId } from "@/i18n/catalogue";
import { stationsOf, type StationKind } from "@/lib/pathreach";

const props = defineProps<{ path: readonly string[] }>();
const emit = defineEmits<{ remove: [hop: number] }>();

type Kind = StationKind | "car" | "house";
interface Spot {
  kind: Kind;
  label: string;
  x: number;
  top: number;
}

const TOWER = "M-10 0L0-106L10 0M-8.3-18L6.4-38L-4.5-58L2.6-78L-0.9-96M-16 0H16";
const HOUSE = "M-20 0v-22l20-14 20 14V0z";
const ROLE: Partial<Record<Kind, MessageId>> = {
  fill: "pathbuilder.role.fill",
  wide: "pathbuilder.role.wide",
  named: "pathbuilder.role.named",
};
const GROUND = 104;
const WIDEST = 560;
const NARROWEST = 300;
/** Below this the × is drawn larger, for a finger. */
const NARROW = 480;
const SEND_MS = 1700;
const HEARD_MS = 2200;

const tall = (kind: Kind): boolean => kind === "wide" || kind === "named";
const sizeFor = (n: number): number => (n <= 4 ? 1 : n <= 6 ? 0.8 : n <= 10 ? 0.62 : 0.45);
const frame = ref<HTMLElement | null>(null);
const measured = useElementWidth(frame);
const view = computed(() =>
  measured.value > 0 ? Math.round(Math.min(WIDEST, Math.max(NARROWEST, measured.value))) : WIDEST,
);
const left = computed(() => (view.value < NARROW ? 36 : 50));
const spots = computed<Spot[]>(() => {
  const who: { kind: Kind; label: string }[] = [
    { kind: "car", label: t("chain.you") },
    ...stationsOf(props.path),
    { kind: "house", label: t("pathbuilder.station") },
  ];
  const n = who.length;
  return who.map((one, i) => ({
    ...one,
    x: left.value + ((view.value - 2 * left.value) * i) / (n - 1),
    top: (tall(one.kind) ? 62 : 36) * sizeFor(n),
  }));
});
const scale = computed(() => sizeFor(spots.value.length));
/** The room between two stations, in units. */
const spacing = computed(() => (view.value - 2 * left.value) / Math.max(1, spots.value.length - 1));
const labelSize = computed(() => {
  const n = spots.value.length;
  const byCount = n <= 5 ? 13 : n <= 8 ? 11 : 9;
  return Math.min(byCount, spacing.value >= 60 ? 13 : spacing.value >= 42 ? 11 : 9);
});
const showLabels = computed(() => spots.value.length <= 10 && spacing.value >= 34);
const showRoles = computed(() => spots.value.length <= 5 && spacing.value >= 60);
const xScale = computed(() => (view.value < NARROW ? 1.4 : 1));
const inner = (spot: Spot): string =>
  `translate(${spot.x} ${GROUND}) scale(${(tall(spot.kind) ? 0.58 : 0.78) * scale.value})`;
const roleOf = (kind: Kind): string => {
  const key = ROLE[kind];
  return key === undefined ? "" : t(key);
};

/** Which station sends now (its index), or -1 while the other station has it. */
const sending = ref(0);
let timer: ReturnType<typeof setTimeout> | undefined;

function step(at: number): void {
  sending.value = at;
  const last = spots.value.length - 1;
  const next = at === -1 ? 0 : at + 1 < last ? at + 1 : -1;
  timer = setTimeout(() => step(next), at === -1 ? HEARD_MS : SEND_MS);
}

function restart(): void {
  clearTimeout(timer);
  step(0);
}

function key(event: KeyboardEvent, hop: number): void {
  if (event.key !== "Enter" && event.key !== " ") return;
  event.preventDefault();
  emit("remove", hop);
}

onMounted(restart);
onBeforeUnmount(() => clearTimeout(timer));
watch(() => props.path.join(","), restart);
</script>

<template>
  <div ref="frame">
    <svg
      class="pathbuild-picture"
      :viewBox="`0 0 ${view} 150`"
      :style="{ aspectRatio: `${view} / 150` }"
      role="group"
      :aria-label="t('pathbuilder.drawing_label')"
    >
      <template v-for="(spot, i) in spots" :key="`${i}-${spot.kind}-${spot.label}`">
        <ellipse
          v-if="i < spots.length - 1"
          class="pathbuild-reach"
          :class="{ on: sending === i }"
          :cx="spot.x + ((spots[i + 1]?.x ?? spot.x) - spot.x) / 2"
          cy="78"
          :rx="((spots[i + 1]?.x ?? spot.x) - spot.x) / 2 + 34"
          ry="52"
        />
        <g class="pathbuild-ink" :class="`pathbuild-${spot.kind}`" :transform="inner(spot)">
          <template v-if="spot.kind === 'car'">
            <path class="solid" d="M-28-7v-8q0-2 2-2h8l7-8h21l8 8h8q2 0 2 2v8z" />
            <path d="M0-25v8M20-17l4-27" />
            <circle class="solid" cx="-16" cy="-6" r="5" />
            <circle class="solid" cx="16" cy="-6" r="5" />
          </template>
          <template v-else-if="spot.kind === 'fill' || spot.kind === 'house'">
            <path class="solid" :d="HOUSE" />
            <path :d="spot.kind === 'fill' ? 'M-4 0v-11h8V0M9-29v-29' : 'M-4 0v-11h8V0'" />
          </template>
          <path v-else :d="TOWER" />
        </g>
        <g
          v-if="i < spots.length - 1"
          class="pathbuild-wave"
          :class="{ on: sending === i }"
          :transform="`translate(${spot.x + (spot.kind === 'car' ? 16 : 6) * scale} ${GROUND - spot.top - 8})`"
        >
          <path d="M8-4a8 8 0 0 1 0 12" />
          <path d="M14-9a15 15 0 0 1 0 22" />
        </g>
        <text
          v-if="showLabels"
          class="pathbuild-label"
          :x="spot.x"
          y="122"
          text-anchor="middle"
          :style="{ fontSize: `${labelSize}px` }"
        >
          {{ spot.label }}
        </text>
        <text
          v-if="showRoles && roleOf(spot.kind) !== ''"
          class="pathbuild-role"
          :x="spot.x"
          y="137"
          text-anchor="middle"
        >
          {{ roleOf(spot.kind) }}
        </text>
        <g
          v-if="i > 0 && i < spots.length - 1"
          class="pathbuild-x"
          tabindex="0"
          role="button"
          :aria-label="t('pathbuilder.remove', { call: spot.label })"
          :transform="`translate(${spot.x + (tall(spot.kind) ? 15 : 24) * scale} ${GROUND - spot.top - 4}) scale(${xScale})`"
          @click="emit('remove', i - 1)"
          @keydown="key($event, i - 1)"
        >
          <circle r="8" />
          <path d="M-3-3L3 3M3-3L-3 3" />
        </g>
        <path
          v-if="i === spots.length - 1"
          class="pathbuild-heard"
          :class="{ on: sending === -1 }"
          :d="`M${spot.x - 10} 34l7 8 13-15`"
        />
      </template>
    </svg>
  </div>
</template>
