// Which stations, objects and items the map shows: those that one of the ticked radios (or the
// Internet) heard AND whose kind is ticked. Ours and those of an open card always show, and so does a
// thing no tick stands for (heard only by a radio since removed), so that nothing is left out for good.
import { kindOf, type Kind } from "@/lib/layers/kinds";
import type { StationRow } from "@/protocol/protocol";

export const INTERNET = "internet";

/** What is switched off: the ids of radios (as the stations' `heard` has them) and "internet", and kinds. */
export interface Hidden {
  sources: ReadonlySet<string>;
  kinds: ReadonlySet<Kind>;
}

/** The sources the row was heard by that have a tick (`ticks`: the radio ids listed and "internet"). */
function heardBy(row: StationRow, ticks: ReadonlySet<string>): string[] {
  const found = Object.keys(row.heard).filter((id) => ticks.has(id));
  return row.heard_is > 0 && ticks.has(INTERNET) ? [...found, INTERNET] : found;
}

export function shown(row: StationRow, hidden: Hidden, ticks: ReadonlySet<string>): boolean {
  if (row.is_me || row.own) return true;
  if (hidden.kinds.has(kindOf(row))) return false;
  const by = heardBy(row, ticks);
  return by.length === 0 || by.some((id) => !hidden.sources.has(id));
}
