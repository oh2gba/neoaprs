// A letter or digit typed anywhere on the page goes to a tab's search box (`box`) while the box is in
// sight: it takes the focus on the key, so the character lands in it. A key keeps its own place in a
// field, a dialog or a menu, under an open dialog, as a shortcut and as a space (a button's key).
import { onBeforeUnmount, onMounted, type Ref } from "vue";

const startsText = (event: KeyboardEvent): boolean =>
  !(event.defaultPrevented || event.ctrlKey || event.altKey || event.metaKey || event.isComposing) &&
  [...event.key].length === 1 &&
  event.key !== " ";

function keepsKey(target: EventTarget | null): boolean {
  if (document.querySelector('[aria-modal="true"]') !== null) return true;
  if (!(target instanceof HTMLElement)) return false;
  if (target.isContentEditable || ["INPUT", "TEXTAREA", "SELECT"].includes(target.tagName)) return true;
  return target.closest('[role="dialog"], [role="menu"]') !== null;
}

export function useTypeToSearch(box: Ref<HTMLInputElement | null>, on: () => boolean = () => true): void {
  function typed(event: KeyboardEvent): void {
    const field = box.value;
    if (field === null || !on() || !startsText(event) || keepsKey(event.target)) return;
    if (field.checkVisibility?.() ?? true) field.focus();
  }
  onMounted(() => document.addEventListener("keydown", typed));
  onBeforeUnmount(() => document.removeEventListener("keydown", typed));
}
