// The menu of the Settings tab, whose boxes fold (SidePanel gives it to no other tab): a right-click on the tab's page opens it at the pointer with Collapse all and
// Expand all for the boxes of that tab (the folding legends, `.groupfold`). A text field, a link, a picture and
// selected text keep the usual menu, and so does a tab without a folding box. `on` are the page's listeners, `menu`
// is what the owner gives FoldMenu, and `key` makes a reopened menu a new one.
import { ref } from "vue";
import { inTextField, onLinkOrMedia, preventedByRuleOnly } from "@/lib/appmenu";
import { menuPoint } from "@/lib/copy";

export interface FoldMenuState {
  pane: HTMLElement;
  x: number;
  y: number;
}

const FOLDS = "button.groupfold[aria-expanded]";

/** Opens or closes every folding box of `pane`: a click on each legend that is not as asked. */
export function foldAll(pane: HTMLElement, open: boolean): void {
  for (const button of pane.querySelectorAll<HTMLElement>(FOLDS))
    if ((button.getAttribute("aria-expanded") === "true") !== open) button.click();
}

export function useFoldMenu() {
  const menu = ref<FoldMenuState | null>(null);
  const key = ref(0);

  function onContextMenu(event: MouseEvent): void {
    const pane = event.currentTarget;
    if (!(pane instanceof HTMLElement)) return;
    if (event.defaultPrevented && !preventedByRuleOnly(event)) return;
    if (inTextField(event.target) || onLinkOrMedia(event.target)) return;
    if (pane.querySelector(FOLDS) === null) return;
    const selection = window.getSelection();
    if (selection !== null && !selection.isCollapsed) return;
    event.preventDefault();
    const { x, y } = menuPoint(event, pane);
    menu.value = { pane, x, y };
    key.value++;
  }
  const close = (): void => {
    menu.value = null;
  };

  return { menu, key, on: { contextmenu: onContextMenu }, close };
}
