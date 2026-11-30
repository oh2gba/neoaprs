// The phone's bottom sheet holding two or more cards (components/StationCards.vue): the cards stand
// one under the other, the newest on top. A card there never grows shorter while it is open, so the
// cards under it stay where they are as its text changes; the hold is let go when the sheet is folded
// or opened, a card comes or goes, or the sheet's width changes.
import { nextTick, onBeforeUnmount, ref, watch, type Ref } from "vue";

export function useSheetStack(
  stack: Readonly<Ref<HTMLElement | null>>,
  keys: () => readonly string[],
  on: () => boolean,
  folded: () => boolean,
) {
  /** The open cards' keys, the newest first. */
  const order = ref<string[]>([]);
  watch(
    () => keys().join(" "),
    () => {
      const now = keys();
      const kept = order.value.filter((key) => now.includes(key));
      order.value = [...now.filter((key) => !kept.includes(key)).reverse(), ...kept];
    },
    { immediate: true },
  );
  /** Where a card stands in the sheet (the grip is above them all); nothing outside a sheet of several. */
  const orderOf = (key: string): { order: number } | undefined =>
    on() ? { order: order.value.indexOf(key) + 1 } : undefined;

  let observer: ResizeObserver | null = null;
  let width = 0;
  const cards = (el: HTMLElement): HTMLElement[] => [...el.querySelectorAll<HTMLElement>(":scope > .card")];
  function hold(): void {
    observer?.disconnect();
    observer = null;
    const el = stack.value;
    if (!el) return;
    for (const card of cards(el)) card.style.minHeight = "";
    if (!on() || typeof ResizeObserver !== "function") return;
    width = el.clientWidth;
    observer = new ResizeObserver((entries) => {
      if (el.clientWidth !== width) {
        width = el.clientWidth;
        for (const card of cards(el)) card.style.minHeight = "";
        return;
      }
      for (const entry of entries) {
        const card = entry.target as HTMLElement;
        if (card === el) continue;
        if (card.offsetHeight > (parseFloat(card.style.minHeight) || 0))
          card.style.minHeight = `${card.offsetHeight}px`;
      }
    });
    observer.observe(el);
    for (const card of cards(el)) observer.observe(card);
  }
  watch([() => keys().join(" "), on, folded], () => void nextTick(hold), { immediate: true, flush: "post" });
  onBeforeUnmount(() => observer?.disconnect());

  return { order, orderOf };
}
