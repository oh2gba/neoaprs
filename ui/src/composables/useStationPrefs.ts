// What the operator has set per station: its own path, the radios it is Radio only on, and its alert. The
// daemon sends them in one topic, `station_prefs`; this splits it into the maps and the set the
// page works with, and sends the changes.
import { computed } from "vue";
import type { AlertWhen, Command, StationPref } from "@/protocol/protocol";

export function useStationPrefs(prefs: ReadonlyMap<string, StationPref>, send: (command: Command) => boolean) {
  const paths = computed(() => {
    const own = new Map<string, string>();
    for (const [call, pref] of prefs) if (pref.path !== null) own.set(call, pref.path);
    return own;
  });

  /** Whether what is sent to the station on the radio is Radio only. */
  const rfOnlyOn = (call: string, radio: number): boolean => prefs.get(call)?.rf_only.includes(radio) ?? false;

  const alerts = computed(() => {
    const set = new Map<string, AlertWhen>();
    for (const [call, pref] of prefs) if (pref.alert !== null) set.set(call, pref.alert);
    return set;
  });

  return {
    paths,
    rfOnlyOn,
    alerts,
    setAlert: (call: string, alert: AlertWhen): boolean => send({ cmd: "set_station_alert", call, ...alert }),
    setRfOnly: (call: string, on: boolean, radio: number): boolean =>
      send({ cmd: "set_station_rf_only", call, on, radio }),
    setPath: (call: string, path: string): boolean => send({ cmd: "set_station_path", call, path }),
    clearPath: (call: string): boolean => send({ cmd: "clear_station_path", call }),
  };
}

export type StationPrefs = ReturnType<typeof useStationPrefs>;
