<script setup lang="ts">
// The station cards over the map. On a tablet and desktop they form a row at the left of the map,
// oldest at the left. Weather cards share the same value axes. A card has a cross; two or more
// cards add Close all and Message these N. A row wider than the map closes its oldest card
// (`overflow`), a satellite's first while two or more are open. Cards can be dragged by the head or moved with Alt and the arrows (useCardDrag) and
// keep their places (`places`) for the session. Moving a card never moves another: the first move
// pins every open card where it stands, a closing card leaves the others, and an opened card takes
// the first free slot. A layer card (aircraft or ship) and the cards of satellites are more cards of
// the row. On a phone the cards are a bottom sheet, the newest on top (useSheetStack); a swipe down
// on the folded sheet closes the card on top.
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";
import LayerCard from "@/components/LayerCard.vue";
import MessageGlyph from "@/components/MessageGlyph.vue";
import SatelliteCard from "@/components/SatelliteCard.vue";
import StationCard from "@/components/StationCard.vue";
import { useDaemonContext } from "@/composables/useDaemonContext";
import { useCardDrag, type Places } from "@/composables/useCardDrag";
import { useResized } from "@/composables/useResized";
import { useSheetStack } from "@/composables/useSheetStack";
import { provideWxSpan } from "@/composables/useWxSpan";
import { t } from "@/i18n";
import { type Place } from "@/lib/cardmove";
import { CARDS_FREE_SIDE, CARD_GAP, type SizeClass } from "@/lib/layout";
import { SWIPE_MIN, sheetMove, type SheetMove } from "@/lib/sheet";
import { SIGNAL_HOURS } from "@/lib/signal";
import { tripHours } from "@/lib/speed";
import { HISTORY_HOURS } from "@/lib/stats";
import { canMessage } from "@/lib/stations";
import { isWeatherStation, sharedRanges } from "@/lib/weather";
import type { StationRow } from "@/protocol/protocol";

const props = defineProps<{
  rows: readonly StationRow[];
  size: SizeClass;
  /** The calls of the pinned cards (tablet and desktop): they stay open past Esc and Close all. */
  pinned?: readonly string[];
}>();
const {
  now,
  aging,
  weatherSeries,
  packetHistoryByCall,
  speedSeriesByCall,
  signalSeriesByCall,
  stations,
  prefs,
  send,
  traffic,
  satellites,
} = useDaemonContext();
const thing = traffic.card;
const orbiting = satellites.cards;
/** The cards of things and satellites, which the row holds beside the stations'. */
const layerCards = computed(() => (thing.value ? 1 : 0) + orbiting.value.length);
/**
 * A card asks for its station's packets by the hour when it opens and each minute (kept by call).
 */
const askPackets = (call: string): boolean => send({ cmd: "packet_history", call, hours: HISTORY_HOURS });
/**
 * A moving station's card asks for its speeds over its trip, when it opens and at each new
 * position.
 */
function askSpeed(call: string): void {
  const row = props.rows.find((r) => r.call === call);
  if (row !== undefined) send({ cmd: "speed_series", call, hours: tripHours(row, now.value) });
}
/**
 * A card of a station with a signal reading asks for the last day's readings, when it opens and at
 * each new one.
 */
const askSignal = (call: string): boolean => send({ cmd: "signal_series", call, hours: SIGNAL_HOURS });
// Forget, Message, Edit and the like are the card's own events and go on
const emit = defineEmits<{
  close: [call: string];
  closeAll: [];
  messageAll: [calls: string[]];
  forget: [call: string];
  edit: [name: string];
  kill: [name: string];
  message: [call: string];
  pin: [call: string, on: boolean];
  weather: [call: string, hours: number];
  overflow: [];
}>();

/** Close all: the station cards, the card of a thing and those of the satellites. */
function closeAll(): void {
  traffic.close();
  satellites.closeAll();
  emit("closeAll");
}

/**
 * The stations of the open cards that a message can go to: not ourselves, not stations the daemon
 * says can't be messaged.
 */
const askable = computed(() => props.rows.filter(canMessage).map((row) => row.call));

// the weather graphs of all open cards share one span, and with two or more weather stations open
// the same value axes
const span = provideWxSpan();
const ranges = computed(() => {
  const weather = props.rows.filter(isWeatherStation);
  return weather.length < 2
    ? undefined
    : sharedRanges(
        weather.map((row) => weatherSeries.value.get(row.call) ?? null),
        Number(span.value),
      );
});

// a row wider than the map is not squeezed: the oldest card closes, the oldest satellite's while
// two or more are open, else the oldest station's (the page does that on `overflow`); a moved card
// is out of the row and takes no room in it
const stack = ref<HTMLElement | null>(null);
// (one card closes at a time: the row is measured again once it is drawn without it)
let closing = false;
function overflow(): void {
  if (closing) return;
  closing = true;
  void nextTick(() => (closing = false));
  const oldest = orbiting.value.length > 1 ? orbiting.value[0] : undefined;
  if (oldest) satellites.closeCard(oldest.id);
  else emit("overflow");
}
function fit(): void {
  const el = stack.value;
  if (!el || props.size === "phone") return;
  const cards = [...el.querySelectorAll<HTMLElement>(":scope > .card:not(.moved)")];
  if (cards.length < 2) return;
  const room = el.clientWidth - CARDS_FREE_SIDE;
  const total = cards.reduce((sum, card) => sum + card.offsetWidth, 0) + CARD_GAP * (cards.length - 1);
  if (el.clientWidth > 0 && total > room) overflow();
}

// Where the moved cards stand (tablet and desktop only; kept by the page for the session and used
// for how many cards the row holds). A closed card forgets its place.
const places = defineModel<Places>("places", { default: () => ({}) });
const movable = computed(() => props.size !== "phone");
const placeOf = (call: string): Place | undefined => (movable.value ? places.value[call] : undefined);
const placeStyle = (place: Place | undefined) => (place ? { left: `${place.x}px`, top: `${place.y}px` } : undefined);
const drag = useCardDrag(stack, places, () => movable.value);
const isPinned = (call: string): boolean => props.pinned?.includes(call) ?? false;
/**
 * Pin a card where it stands (it gets its place first so the cards around it never move it), or
 * unpin it.
 */
function pin(call: string): void {
  const on = !isPinned(call);
  if (on) drag.pinHere(call);
  emit("pin", call, on);
}
function resized(): void {
  drag.keepInside();
  fit();
}
useResized(stack, resized);
// The cards behind a closing card are pinned where they stand before the page is drawn without it;
// an opened card takes the first free slot once it is in the page. Watched as one string so that a
// packet more from the same call is no change.
const callsKey = (): string => JSON.stringify(props.rows.map((row) => row.call));
const callsIn = (key: string | undefined): string[] => (key === undefined ? [] : (JSON.parse(key) as string[]));
watch(callsKey, (key, was) => {
  const calls = callsIn(key);
  const before = callsIn(was);
  const gone = before.filter((call) => !calls.includes(call));
  if (gone.length === 0) return;
  // one write: what the page is told is seen only after the next draw
  const kept = Object.entries({ ...places.value, ...drag.pinAfter(gone, calls) }).filter(([call]) =>
    calls.includes(call),
  );
  const next = Object.fromEntries(kept);
  if (kept.length !== Object.keys(places.value).length || kept.some(([call, at]) => places.value[call] !== at))
    places.value = next;
});
// A card that stands where it was put grows downwards (Details, weather graphs): keep it inside the
// map.
let sizes: ResizeObserver | null = null;
function watchSizes(): void {
  sizes?.disconnect();
  sizes = null;
  if (typeof ResizeObserver !== "function" || !stack.value) return;
  const observer = new ResizeObserver(() => drag.keepInside());
  for (const card of stack.value.querySelectorAll(":scope > .card")) observer.observe(card);
  sizes = observer;
}
watch(
  callsKey,
  (key, was) => {
    const before = callsIn(was);
    drag.placeNew(callsIn(key).filter((one) => !before.includes(one)));
    watchSizes();
  },
  { flush: "post" },
);
onMounted(watchSizes);
onBeforeUnmount(() => sizes?.disconnect());
watch(
  () => props.rows.length + layerCards.value,
  () => void nextTick(fit),
);
onMounted(() => void nextTick(fit));

const expanded = ref(false);
const newest = (): string | undefined => props.rows.at(-1)?.call;
const thingKey = computed(() => (thing.value ? `thing:${thing.value.layer}:${thing.value.thing.id}` : null));
// the sheet takes the way of the card opened last: a station's or a thing's card starts folded
watch(newest, () => (expanded.value = false));
watch(thingKey, (key) => {
  if (key !== null) expanded.value = false;
});
// a satellite's card opens with its rows on a phone (what to tune is below the pass's times)
watch(
  () => satellites.opened.value.at(-1),
  (id, was) => {
    if (id !== undefined && id !== was) expanded.value = props.size === "phone";
  },
);

const keys = (): string[] => [
  ...props.rows.map((row) => `station:${row.call}`),
  ...(thingKey.value ? [thingKey.value] : []),
  ...orbiting.value.map((card) => `satellite:${card.id}`),
];
const several = computed(() => props.size === "phone" && props.rows.length + layerCards.value > 1);
const sheet = useSheetStack(
  stack,
  keys,
  () => several.value,
  () => !expanded.value,
);

/** Close the card on top of the sheet. */
function closeTop(): void {
  const top = props.size === "phone" ? sheet.order.value[0] : `station:${newest() ?? ""}`;
  if (top === undefined) return;
  const [kind, ...rest] = top.split(":");
  const id = rest.join(":");
  if (kind === "satellite") satellites.closeCard(Number(id));
  else if (kind === "thing") traffic.close();
  else if (id !== "") emit("close", id);
}

function apply(move: SheetMove): void {
  if (move === "close") closeTop();
  else expanded.value = move === "toggle" ? !expanded.value : move === "expand";
}

let startY: number | null = null;
let swiped = false;
function down(event: PointerEvent): void {
  startY = event.clientY;
  swiped = false;
  (event.currentTarget as HTMLElement | null)?.setPointerCapture?.(event.pointerId);
}
function up(event: PointerEvent): void {
  if (startY === null) return;
  const dy = event.clientY - startY;
  startY = null;
  if (Math.abs(dy) < SWIPE_MIN) return;
  swiped = true;
  apply(sheetMove(dy, expanded.value));
}
function cancel(): void {
  startY = null;
}
/** A tap, or Enter (a swipe has done its work already). */
function tap(): void {
  if (swiped) swiped = false;
  else apply("toggle");
}
</script>

<template>
  <div v-if="rows.length + layerCards > 1 && size !== 'phone'" class="cards-actions">
    <button
      v-if="layerCards > 0 || rows.some((row) => !isPinned(row.call))"
      type="button"
      class="btn cards-closeall"
      @click="closeAll"
    >
      {{ t("station.cards.close_all") }}
    </button>
    <button
      v-if="askable.length > 1"
      type="button"
      class="btn msgbtn cards-message"
      @click="emit('messageAll', askable)"
    >
      <MessageGlyph :size="14" /> {{ t("station.cards.message_all", { n: askable.length }) }}
    </button>
  </div>
  <div
    v-if="rows.length > 0 || layerCards > 0"
    ref="stack"
    class="cardstack"
    :class="{
      sheet: size === 'phone',
      expanded,
      several,
      bounded: size === 'phone' && (orbiting.length > 0 || several),
    }"
    @pointerdown="drag.down"
    @pointermove="drag.move"
    @pointerup="drag.up"
    @pointercancel="drag.up"
    @keydown="drag.key"
  >
    <button
      v-if="size === 'phone'"
      type="button"
      class="sheet-grip"
      :aria-expanded="expanded"
      :aria-label="expanded ? t('station.cards.fold') : t('station.cards.open')"
      @pointerdown="down"
      @pointerup="up"
      @pointercancel="cancel"
      @click="tap"
    >
      <span aria-hidden="true"></span>
    </button>
    <StationCard
      v-for="row in rows"
      :key="row.call"
      :data-call="row.call"
      :class="{ moved: placeOf(row.call) !== undefined }"
      :style="sheet.orderOf(`station:${row.call}`) ?? placeStyle(placeOf(row.call))"
      :movable="movable"
      :pinned="isPinned(row.call)"
      :alert="prefs.alerts.value.get(row.call) ?? null"
      :row="row"
      :stations="stations"
      :now="now"
      :aging="aging"
      :weather-series="weatherSeries.get(row.call) ?? null"
      :packet-history="packetHistoryByCall.get(row.call) ?? null"
      :speed-series="speedSeriesByCall.get(row.call) ?? null"
      :signal-series="signalSeriesByCall.get(row.call) ?? null"
      :ranges="ranges"
      @close="emit('close', row.call)"
      @forget="emit('forget', $event)"
      @edit="emit('edit', $event)"
      @kill="emit('kill', $event)"
      @message="emit('message', $event)"
      @pin="pin(row.call)"
      @weather="(call, hours) => emit('weather', call, hours)"
      @packets="askPackets"
      @speed="askSpeed"
      @signal="askSignal"
    />
    <LayerCard
      v-if="thing"
      :open="thing"
      :now="now"
      :style="thingKey ? sheet.orderOf(thingKey) : undefined"
      @close="traffic.close()"
    />
    <SatelliteCard
      v-for="card in orbiting"
      :key="`satellite:${card.id}`"
      :card="card"
      :now="satellites.now.value"
      :style="sheet.orderOf(`satellite:${card.id}`)"
      @close="satellites.closeCard(card.id)"
    />
  </div>
</template>
