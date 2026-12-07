// The Send on list of a row that sends (SendOnRow.vue) as a test reads it: the entries it offers by
// name (not the Choose entry, which cannot be picked), the one shown, and a pick by name.
import type { DOMWrapper, VueWrapper } from "@vue/test-utils";

type Scope = VueWrapper | DOMWrapper<Element>;

export function sendOnList(scope: Scope, row = ".sendon-row") {
  const list = () => scope.find(row).find<HTMLSelectElement>("select.sendon-list");
  const options = () =>
    list()
      .findAll("option")
      .filter((one) => !one.element.disabled);
  return {
    list,
    shown: () => list().exists(),
    names: () => options().map((one) => one.text()),
    chosen: () => list().element.selectedOptions[0]?.text ?? "",
    pick: async (name: string) => {
      const one = options().find((option) => option.text() === name);
      if (one === undefined) throw new Error(`no entry ${name}`);
      await list().setValue(one.element.value);
    },
  };
}
