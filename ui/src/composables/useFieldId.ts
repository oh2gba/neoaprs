// The id of a conversation view's field: the tab's own, and another in a conversation's card over the map (ChatCard
// provides the suffix), so that a card and the tab showing views of the same kind never share an id.
import { inject, provide, type InjectionKey } from "vue";

const SUFFIX: InjectionKey<string> = Symbol("field id suffix");

/** Called by the card: the views inside it give their fields ids of their own. */
export const provideFieldSuffix = (suffix: string): void => provide(SUFFIX, suffix);

/** The id `base` in the tab, with the card's suffix in a card. */
export const useFieldId = (): ((base: string) => string) => {
  const suffix = inject(SUFFIX, "");
  return (base) => `${base}${suffix}`;
};
