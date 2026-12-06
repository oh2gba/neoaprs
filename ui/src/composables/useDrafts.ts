// The unsent texts of the side panel's boxes (a message, the group text, a bulletin, an email), kept
// while the panel is folded and its panes are gone: the panel provides one store, and a box takes
// its draft from it by name. A box with no panel around it keeps its own.
import { inject, provide, type InjectionKey } from "vue";

type Drafts = Map<string, unknown>;
const KEY: InjectionKey<Drafts> = Symbol("drafts");

export function provideDrafts(): void {
  provide(KEY, new Map());
}

/** The draft kept under `name`, made by `make` the first time. */
export function useDraft<T>(name: string, make: () => T): T {
  const drafts = inject(KEY, null);
  if (drafts === null) return make();
  if (!drafts.has(name)) drafts.set(name, make());
  return drafts.get(name) as T;
}
