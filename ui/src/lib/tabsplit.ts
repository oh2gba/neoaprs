// Which tabs stay in the row and which go under the "More" button when the row cannot hold all. The
// tabs stay in the order of KEEP_ORDER as long as they fit, and both lists keep the order of the
// offered tabs (lib/layout.ts `offeredTabs`); the tab on show is always in the row: if it is not
// among those kept it takes the last place.
// Widths are measured by composables/useTabsFit.ts; this is only the arithmetic.
import { TAB_IDS, type TabId } from "@/lib/layout";

export interface TabSizes {
  /** The width of each tab, with its count, as in the row. */
  tabs: Record<TabId, number>;
  /** The width of the More button. */
  more: number;
  /** What the count on the More button adds to its width. */
  moreCount: number;
}

export interface TabSplit {
  /** The tabs in the row, in order, the tab on show last when it was brought in. */
  shown: TabId[];
  /** The tabs under More, in order. */
  hidden: TabId[];
}

/** The order in which the tabs keep their place in a row too narrow for all: the Repeating tab, set
 * once and looked at seldom, goes first, and Settings stays while the row holds four. */
const KEEP_ORDER: readonly TabId[] = [
  "messages",
  "stations",
  "nearby",
  "settings",
  "email",
  "bulletins",
  "skeds",
  "objects",
  "beacon",
  "packets",
  "digipeater",
];

function fit(tabs: Record<TabId, number>, space: number, open: TabId, order: readonly TabId[]): TabSplit {
  const kept: TabId[] = [];
  let used = 0;
  for (const id of KEEP_ORDER.filter((one) => order.includes(one))) {
    if (used + tabs[id] > space) break;
    kept.push(id);
    used += tabs[id];
  }
  const brought = !kept.includes(open);
  if (brought) {
    for (let last = kept.at(-1); last !== undefined && used + tabs[open] > space; last = kept.at(-1)) {
      kept.pop();
      used -= tabs[last];
    }
  }
  const shown = order.filter((id) => kept.includes(id));
  if (brought) shown.push(open);
  return { shown, hidden: order.filter((id) => !shown.includes(id)) };
}

/**
 * The split of the tabs for a row `room` px wide. All stay when they fit; else the More button
 * takes its width (and its count's, once a tab under it has one) and the rest is filled from the
 * first tab on. The tab on show is always in the row. `order` is the offered tabs (all unless
 * said); with `withMore` the More button is there in any case and takes its width.
 */
export function splitTabs(
  sizes: TabSizes,
  room: number,
  open: TabId,
  counts: Partial<Record<TabId, number>>,
  order: readonly TabId[] = TAB_IDS,
  withMore = false,
): TabSplit {
  const all = order.reduce((sum, id) => sum + sizes.tabs[id], 0);
  if (all <= room - (withMore ? sizes.more : 0)) return { shown: [...order], hidden: [] };
  const plain = fit(sizes.tabs, room - sizes.more, open, order);
  if (!plain.hidden.some((id) => (counts[id] ?? 0) > 0)) return plain;
  return fit(sizes.tabs, room - sizes.more - sizes.moreCount, open, order);
}
