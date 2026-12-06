// A row of the conversation list dragged onto the map, where it becomes a card (ChatCard.vue). With a
// mouse or pen the row is pressed and moved; on touch it is pressed and held still first (HOLD_MS) and
// then moved, so that a plain drag keeps scrolling the list. While it is dragged a small label with its
// name follows the pointer; let go over the map it is dropped there. A drag ends without a click, so a
// plain click still opens the conversation in the tab.
import { onBeforeUnmount } from "vue";

/** How far a pointer moves before the press is a drag, and a finger before the hold is lost, px. */
const SLOP_PX = 6;
/** How long a finger is held still before it may drag, ms. */
export const HOLD_MS = 400;

interface Press {
  id: string;
  name: string;
  pointer: number;
  x: number;
  y: number;
  /** a finger that has not been held long enough yet */
  waiting: boolean;
  timer: ReturnType<typeof setTimeout> | null;
  label: HTMLElement | null;
  began: () => void;
}

/** Whether the point is over the map, not over a card on it. */
function overMap(x: number, y: number): boolean {
  const under = document.elementFromPoint(x, y);
  return under instanceof Element && under.closest(".mapwrap") !== null && under.closest(".card") === null;
}

function swallowClick(event: MouseEvent): void {
  event.stopPropagation();
  event.preventDefault();
}

/** `drop(id)`: the conversation `id` was let go over the map; `enabled()`: a card may be made now. */
export function useDragToMap(drop: (id: string) => void, enabled: () => boolean) {
  let press: Press | null = null;

  function place(label: HTMLElement, x: number, y: number): void {
    label.style.transform = `translate(${x + 12}px, ${y + 12}px)`;
  }

  function begin(at: Press, x: number, y: number): void {
    const label = document.createElement("div");
    label.className = "dragtomap";
    label.textContent = at.name;
    document.body.append(label);
    at.label = label;
    place(label, x, y);
    document.documentElement.classList.add("dragging-to-map");
    at.began();
  }

  function end(): void {
    if (press === null) return;
    if (press.timer !== null) clearTimeout(press.timer);
    press.label?.remove();
    document.documentElement.classList.remove("dragging-to-map");
    window.removeEventListener("pointermove", move);
    window.removeEventListener("pointerup", up);
    window.removeEventListener("pointercancel", end);
    window.removeEventListener("touchmove", still, { capture: true });
    press = null;
  }

  /** A finger held long enough does not scroll the list as it moves. */
  function still(event: TouchEvent): void {
    if (press !== null && !press.waiting) event.preventDefault();
  }

  function move(event: PointerEvent): void {
    if (press === null || event.pointerId !== press.pointer) return;
    const far = Math.hypot(event.clientX - press.x, event.clientY - press.y) > SLOP_PX;
    if (press.waiting) {
      if (far) end();
      return;
    }
    if (press.label === null) {
      if (!far) return;
      begin(press, event.clientX, event.clientY);
    }
    if (press.label !== null) place(press.label, event.clientX, event.clientY);
  }

  function up(event: PointerEvent): void {
    if (press === null || event.pointerId !== press.pointer) return;
    const { label, id } = press;
    end();
    if (label === null) return;
    window.addEventListener("click", swallowClick, { capture: true, once: true });
    setTimeout(() => window.removeEventListener("click", swallowClick, { capture: true }), 0);
    if (overMap(event.clientX, event.clientY)) drop(id);
  }

  /** The pointerdown of a row: `id` the conversation, `name` what the label says; `began` when it drags. */
  function down(event: PointerEvent, id: string, name: string, began: () => void = () => undefined): void {
    if (!enabled() || event.button > 0 || press !== null) return;
    const waiting = event.pointerType === "touch";
    const at: Press = {
      id,
      name,
      pointer: event.pointerId,
      x: event.clientX,
      y: event.clientY,
      waiting,
      timer: null,
      label: null,
      began,
    };
    press = at;
    if (waiting)
      at.timer = setTimeout(() => {
        at.timer = null;
        at.waiting = false;
      }, HOLD_MS);
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", up);
    window.addEventListener("pointercancel", end);
    window.addEventListener("touchmove", still, { capture: true, passive: false });
  }

  onBeforeUnmount(end);
  return { down };
}
