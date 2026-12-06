// The four kinds the map's Layers box sorts the things by. Every station, object and item is exactly
// one, by the rule of the daemon's ALOHA circle (neoaprs/aloha.py kind_of): the digipeater symbol is
// a digipeater; the weather symbol, or weather data, is weather; a symbol of something that moves is
// mobile; all else is fixed, so that no symbol falls outside.
import { isMobileSymbol } from "@/lib/symbols";
import type { StationRow } from "@/protocol/protocol";

export const KINDS = ["mobile", "fixed", "weather", "digis"] as const;
export type Kind = (typeof KINDS)[number];

const DIGI_CODE = "#";
const WEATHER_CODE = "_";

export function kindOf(row: Pick<StationRow, "symbol_table" | "symbol_code" | "weather">): Kind {
  if (row.symbol_code === DIGI_CODE) return "digis";
  if (row.symbol_code === WEATHER_CODE || row.weather !== null) return "weather";
  return isMobileSymbol(row.symbol_table, row.symbol_code) ? "mobile" : "fixed";
}
