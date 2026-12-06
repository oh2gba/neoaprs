// The page's own alert for a message to us (the daemon's alert command runs on the server, not
// where the person is when the page is open on a laptop or phone): which messages are new, the
// words of the notification and browser tab, and the default for this address. The sound is
// lib/chime.ts; the switches and notification are composables/useBrowserAlerts.ts; the tab is
// composables/useTabAlert.ts.
import { t } from "@/i18n";
import { isGroupCall } from "@/lib/chats";
import type { MessageRow } from "@/protocol/protocol";

/**
 * Whether the page is open on the machine it is served from (localhost, 127.x.x.x, ::1), where the
 * daemon's alert and the desktop app notify.
 */
export function isLoopbackHost(hostname: string): boolean {
  const host = hostname.toLowerCase().replace(/^\[|\]$/g, "");
  return host === "localhost" || host.endsWith(".localhost") || host === "::1" || /^127(\.\d{1,3}){3}$/.test(host);
}

/** A message that came in addressed to us, as opposed to one of ours or one only overheard. */
function isForUs(row: MessageRow): boolean {
  return row.direction === "in" && row.state === "received";
}

/** A line of a CQ chat that another station sent: to CQ, ALL or QST, heard on a radio. */
function isGroupLine(row: MessageRow): boolean {
  return row.direction === "in" && row.radio_id !== null && isGroupCall(row.to_call);
}

/**
 * What the page has already announced: ids up to `mark`. `null` before the first state of the topic
 * (the baseline).
 */
export interface Scan {
  mark: number | null;
  /** The messages to us that arrived after the mark, oldest first. */
  fresh: MessageRow[];
  /** The lines of CQ chats of others that arrived after the mark, oldest first. */
  group: MessageRow[];
}

/**
 * The messages to us that are new (ids above the mark), and the new mark: the highest id of any
 * row. The first scan alerts nothing: what the page loaded with is not new. If the highest id is
 * below the mark the database was restored or reset: those rows become the baseline.
 */
export function scan(rows: Iterable<MessageRow>, mark: number | null): Scan {
  const all = [...rows];
  const top = all.reduce((most, row) => Math.max(most, row.id), 0);
  if (mark === null || (all.length > 0 && top < mark)) return { mark: top, fresh: [], group: [] };
  return {
    mark: Math.max(top, mark),
    fresh: all.filter((row) => row.id > mark && isForUs(row)).sort((a, b) => a.id - b.id),
    group: all.filter((row) => row.id > mark && isGroupLine(row)).sort((a, b) => a.id - b.id),
  };
}

export function notificationTitle(from: string): string {
  return t("settings.alert.notification_title", { call: from });
}

/**
 * The text the browser tab shows while alerting: "✉ OH2DPN" for a message, "🔔 OH2XYZ" for a station
 * alert.
 */
export function flashTitle(from: string, bell = false): string {
  return `${bell ? "🔔" : "✉"} ${from}`;
}

/** The browser tab's icon with a red dot at its corner. */
export const DOT_ICON =
  "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3E%3Ccircle cx='8' cy='8' r='7' fill='%231565c0'/%3E%3Ccircle cx='8' cy='8' r='2.5' fill='white'/%3E%3Ccircle cx='12' cy='4' r='3.5' fill='%23d32f2f' stroke='white' stroke-width='1'/%3E%3C/svg%3E";
