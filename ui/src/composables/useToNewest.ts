// A list that is oldest first and shows the newest at its bottom, like the Messages tab: it is
// scrolled to the end when shown and whenever `source` changes, and `toNewest()` does it on
// demand. It stays pinned to the end while its size changes afterwards (a tab shown, late
// fonts), unless the person has scrolled up to read: then it stays until the next change of
// `source`, or with `keepReading` (the chat) until he comes back to the end. A list hidden with
// its tab has no layout and some browsers forget its scroll position: when it is shown again it
// is at the end, or where the reader left it. `el` is the element that scrolls.
import { nextTick, onBeforeUnmount, onMounted, watch, type Ref, type WatchSource } from "vue";
import { keepPlace } from "@/lib/keepplace";

// This close to the end still counts as "at the newest".
const NEAR_END_PX = 24;

export interface ToNewestOptions {
  /** A change of `source` leaves a reader who scrolled up where he is. */
  keepReading?: boolean;
  /** What holds the rows, when it is not the list itself (a table's body). */
  rows?: () => Element | null;
}

export function useToNewest(
  el: Ref<HTMLElement | null>,
  source: WatchSource,
  options: ToNewestOptions = {},
): () => Promise<void> {
  let pinned = true;
  let hidden = false;
  // where the reader left the list while he reads older lines
  let place = 0;
  let back: (() => void) | null = null;
  let observer: ResizeObserver | null = null;
  const placeIn = (box: HTMLElement): (() => void) => keepPlace(box, options.rows?.() ?? box);

  const shown = (box: HTMLElement): boolean => box.clientHeight > 0;

  function scrollToEnd(): void {
    if (el.value) el.value.scrollTop = el.value.scrollHeight;
  }

  async function toNewest(): Promise<void> {
    pinned = true;
    await nextTick();
    scrollToEnd();
    requestAnimationFrame(scrollToEnd);
  }

  function onScroll(): void {
    const box = el.value;
    if (!box || !shown(box)) return;
    pinned = box.scrollHeight - box.scrollTop - box.clientHeight <= NEAR_END_PX;
    place = box.scrollTop;
    back = pinned ? null : placeIn(box);
  }

  function onResize(): void {
    const box = el.value;
    if (!box) return;
    if (!shown(box)) {
      hidden = true;
      return;
    }
    const again = hidden;
    hidden = false;
    if (pinned) scrollToEnd();
    else if (again) {
      box.scrollTop = place;
      back?.();
    }
  }

  function observe(box: HTMLElement): void {
    box.addEventListener("scroll", onScroll, { passive: true });
    if (typeof ResizeObserver === "undefined") return;
    observer = new ResizeObserver(onResize);
    observer.observe(box);
    for (const child of Array.from(box.children)) observer.observe(child);
  }

  onMounted(() => {
    if (el.value) observe(el.value);
    void toNewest();
  });
  onBeforeUnmount(() => {
    observer?.disconnect();
    el.value?.removeEventListener("scroll", onScroll);
  });
  watch(source, () => {
    const box = el.value;
    if (box && observer) for (const child of Array.from(box.children)) observer.observe(child);
    if (pinned || !options.keepReading) {
      void toNewest();
      return;
    }
    if (!box || !shown(box)) return;
    const stay = placeIn(box);
    void nextTick(stay);
  });
  return toNewest;
}
