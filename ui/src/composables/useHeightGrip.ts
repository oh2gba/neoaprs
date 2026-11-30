// The height of a box chosen by a grip on its lower edge, or on its upper one with `edge` "top" (the
// chat's, whose box stands on the tab's foot): dragged, or Ctrl and Alt with Up and Down a rem at a
// time, the edge going the arrow's way (the keys of the sized cards, useCardSize). The height stays
// between `least` and the room the page has for it (`room.measure`, again whenever `room.el` or
// `room.also` changes size; a hidden one keeps the last), is remembered under `key` in pixels when
// the gesture ends (the pointer up, cancelled or lost; a new pointer takes over from one that never
// came up), and a remembered one out of bounds is shown clamped, as is the box's own height
// (`natural`) when the room is less.
import { computed, onBeforeUnmount, onMounted, ref, type Ref } from "vue";
import { sizeKeyStep } from "@/composables/useCardSize";
import { useResized } from "@/composables/useResized";
import { readStored, writeStored } from "@/lib/storage";

const SIZING = "card-sizing";

function readHeight(key: string): number | null {
  const found = /^\d{1,5}$/.exec(readStored(key) ?? "");
  return found ? Number(found[0]) : null;
}

function remPx(): number {
  return parseFloat(getComputedStyle(document.documentElement).fontSize) || 16;
}

export interface HeightRoom {
  el: Readonly<Ref<Element | null>>;
  measure: () => number | null;
  also?: Readonly<Ref<Element | null>>;
}

export function useHeightGrip(
  box: Readonly<Ref<HTMLElement | null>>,
  key: string,
  least: number,
  room: HeightRoom,
  enabled: () => boolean,
  edge: "top" | "bottom" = "bottom",
  natural: number | null = null,
) {
  const way = edge === "top" ? -1 : 1;
  const height = ref<number | null>(readHeight(key));
  const space = ref<number | null>(null);
  // the box's height when last measured, before one was chosen
  const seen = ref<number | null>(null);
  let sizing: { pointer: number; from: number; start: number; handle: Element | null } | null = null;

  const fit = (value: number): number =>
    Math.round(Math.max(least, space.value === null ? value : Math.min(space.value, value)));

  function measure(): void {
    const now = room.measure();
    if (now !== null && now > 0) space.value = now;
    seen.value = current() ?? seen.value;
  }

  function current(): number | null {
    const shown = box.value?.getBoundingClientRect().height;
    return shown ? shown : null;
  }

  function stop(): void {
    sizing = null;
    document.body.classList.remove(SIZING);
  }

  function down(event: PointerEvent): void {
    const start = current();
    if (!enabled() || event.button > 0 || sizing?.pointer === event.pointerId || start === null) return;
    measure();
    const handle = event.currentTarget instanceof Element ? event.currentTarget : null;
    sizing = { pointer: event.pointerId, from: event.clientY, start, handle };
    document.body.classList.add(SIZING);
    event.preventDefault();
    try {
      handle?.setPointerCapture?.(event.pointerId);
    } catch {
      // The pointer is gone already.
    }
  }

  function move(event: PointerEvent): void {
    if (!sizing || event.pointerId !== sizing.pointer) return;
    event.preventDefault();
    height.value = fit(sizing.start + way * (event.clientY - sizing.from));
  }

  function up(event: PointerEvent): void {
    if (!sizing || event.pointerId !== sizing.pointer) return;
    try {
      sizing.handle?.releasePointerCapture?.(event.pointerId);
    } catch {
      // It is released already.
    }
    lost(event);
  }

  /** The gesture ends: up, cancelled, or its pointer lost to the page. */
  function lost(event: PointerEvent): void {
    if (!sizing || event.pointerId !== sizing.pointer) return;
    if (height.value !== null) writeStored(key, String(height.value));
    stop();
  }

  function keydown(event: KeyboardEvent): void {
    const step = enabled() ? sizeKeyStep(event) : null;
    const start = step && step.dy !== 0 ? current() : null;
    if (!step || start === null) return;
    event.preventDefault();
    measure();
    height.value = fit(start + way * Math.sign(step.dy) * remPx());
    writeStored(key, String(height.value));
  }

  useResized(room.el, measure);
  if (room.also) useResized(room.also, measure);
  onMounted(measure);
  onBeforeUnmount(stop);

  const style = computed(() => {
    const squeezed = natural !== null && space.value !== null && space.value < natural ? natural : null;
    const shown = height.value ?? squeezed;
    return enabled() && shown !== null ? { height: `${fit(shown)}px` } : undefined;
  });
  /** Where the height stands between the least and the room, 0 to 100 (the grip's aria-valuenow). */
  const share = computed(() => {
    const now = height.value ?? seen.value;
    const top = space.value;
    if (now === null || top === null || top <= least) return 0;
    return Math.round((100 * (fit(now) - least)) / (top - least));
  });
  /** The listeners of the grip (`v-on="handle"`) besides its pointerdown. */
  const handle = { pointermove: move, pointerup: up, pointercancel: up, lostpointercapture: lost };

  return { height, share, style, handle, down, keydown };
}

export type HeightGrip = ReturnType<typeof useHeightGrip>;
