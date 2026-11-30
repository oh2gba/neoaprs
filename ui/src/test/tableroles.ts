// Whether a table says what it is by its roles, as a screen reader takes it when its CSS lays it out
// as blocks: the table, its row groups, rows, column heads and cells.
import type { DOMWrapper } from "@vue/test-utils";

const ROLES: [string, string][] = [
  ["table", "table"],
  ["thead, tbody", "rowgroup"],
  ["tr", "row"],
  ["th", "columnheader"],
  ["td", "cell"],
];

/** The elements of the table that lack their role, by tag; empty when each has it. */
export function missingRoles(table: DOMWrapper<Element>): string[] {
  const all = [table.element, ...table.element.querySelectorAll("*")];
  return ROLES.flatMap(([tags, role]) =>
    all.filter((e) => e.matches(tags) && e.getAttribute("role") !== role).map((e) => e.tagName.toLowerCase()),
  );
}
