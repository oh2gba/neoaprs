// Keyboard handling of a dialog over a dimmed page: focus goes into it on open (to `first`, else
// the dialog) and back on close (to `back`, else where it was; the nearest control around it while
// that is off); Tab and Shift+Tab stay inside; Escape closes it. `onKey` handles these keys. An Escape it takes is marked handled, so it does
// not also close what the dialog was opened from. The keys reach the dialog on top also while the
// focus fell out of it or stays on a button that turned off.
import { nextTick, onBeforeUnmount, onMounted, type Ref } from "vue";

/** The dialogs open, the one on top last. */
const open: object[] = [];

const FOCUSABLE =
  "a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), summary, " +
  "[tabindex]:not([tabindex='-1'])";

/** `target`, or while it is off the nearest control around it (in its row, else its group). */
function usable(target: Element | null): Element | null {
  if (!(target instanceof HTMLElement) || !target.matches(":disabled")) return target;
  for (let around = target.parentElement; around !== null; around = around.parentElement) {
    const found = around.querySelector(FOCUSABLE);
    if (found) return found;
  }
  return target;
}

export interface DialogFocus {
  first?: () => HTMLElement | null;
  back?: () => HTMLElement | null;
}

export function useDialogFocus(
  dialog: Readonly<Ref<HTMLElement | null>>,
  close: () => void,
  { first = () => null, back = () => null }: DialogFocus = {},
) {
  let before: Element | null = null;

  function focusables(): HTMLElement[] {
    return [...(dialog.value?.querySelectorAll<HTMLElement>(FOCUSABLE) ?? [])];
  }

  function keepFocus(event: KeyboardEvent): void {
    const items = focusables();
    const head = items[0];
    const last = items[items.length - 1];
    if (!head || !last) return;
    const inside = dialog.value?.contains(document.activeElement) ?? false;
    if (event.shiftKey && (document.activeElement === head || !inside)) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && (document.activeElement === last || !inside)) {
      event.preventDefault();
      head.focus();
    }
  }

  function onKey(event: KeyboardEvent): void {
    if (event.key === "Escape" && !event.defaultPrevented) {
      event.preventDefault();
      event.stopPropagation();
      close();
    } else if (event.key === "Tab") keepFocus(event);
  }

  const self = {};
  function lost(event: KeyboardEvent): void {
    const focused = document.activeElement;
    const gone = focused === null || focused === document.body || focused.matches(":disabled");
    if (open.at(-1) === self && gone && !dialog.value?.contains(focused)) onKey(event);
  }

  onMounted(async () => {
    open.push(self);
    document.addEventListener("keydown", lost);
    before = document.activeElement;
    await nextTick();
    (first() ?? dialog.value)?.focus();
  });
  onBeforeUnmount(() => {
    document.removeEventListener("keydown", lost);
    open.splice(open.indexOf(self), 1);
    const target = usable(back() ?? before);
    if (target instanceof HTMLElement && target.isConnected) target.focus();
  });
  return { onKey };
}
