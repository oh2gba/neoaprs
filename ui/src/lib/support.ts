// The facts only this page knows (`pageInfo`), for the support file of Download logs and for a line
// said to Neo, and the request for the file (`requestBundle`: `POST support/bundle`, same cookie as
// the page), the file name from the answer and saving it as a download. The daemon makes the zip
// (log, settings without the access key, packets); the page adds page.json and page-errors.json via
// `page`.
import { endpoint } from "@/lib/access";
import { pageBuild } from "@/lib/build";
import { pad2 } from "@/lib/format";
import { saveFile } from "@/lib/savefile";
import { sizeOf, type SizeClass } from "@/lib/layout";
import type { Connection } from "@/lib/hub";
import type { PageErrorEntry } from "@/lib/pageerrors";

/**
 * The daemon takes a body of 256 KB at most; the page stays under it by cutting errors, not
 * facts.
 */
export const BODY_MAX_BYTES = 240_000;
/** A line said to Neo goes over the socket, which takes 64 KB: its page facts stay under this. */
export const SAY_PAGE_MAX_BYTES = 48_000;

export interface PageInfo {
  build: string;
  daemonVersion: string;
  userAgent: string;
  language: string;
  timeZone: string;
  /** `Date.now()` of this browser, and the same as ISO 8601. */
  timeMs: number;
  time: string;
  viewport: { width: number; height: number };
  panelWidth: number;
  sizeClass: SizeClass;
  darkScheme: boolean;
  standalone: boolean;
  serviceWorkerControlled: boolean;
  connection: Connection;
  errors: PageErrorEntry[];
}

/** What the browser says of itself; tests give a stand-in. */
export interface InfoHost {
  navigator: { userAgent: string; language: string; standalone?: boolean; serviceWorker?: { controller: unknown } };
  innerWidth: number;
  innerHeight: number;
  matchMedia?: (query: string) => { matches: boolean };
  document: Document;
}

export interface InfoGiven {
  panelWidth: number;
  connection: Connection;
  daemonVersion: string;
  errors: PageErrorEntry[];
}

function timeZone(): string {
  try {
    return Intl.DateTimeFormat().resolvedOptions().timeZone;
  } catch {
    return "";
  }
}

/** The facts about this page and browser that the support file carries as page.json. */
export function pageInfo(given: InfoGiven, host: InfoHost = window, now: number = Date.now()): PageInfo {
  const matches = (query: string): boolean => host.matchMedia?.(query).matches ?? false;
  return {
    build: pageBuild(host.document),
    daemonVersion: given.daemonVersion,
    userAgent: host.navigator.userAgent,
    language: host.navigator.language,
    timeZone: timeZone(),
    timeMs: now,
    time: new Date(now).toISOString(),
    viewport: { width: host.innerWidth, height: host.innerHeight },
    panelWidth: given.panelWidth,
    sizeClass: sizeOf(host.innerWidth, host.innerHeight),
    darkScheme: matches("(prefers-color-scheme: dark)"),
    standalone: matches("(display-mode: standalone)") || host.navigator.standalone === true,
    serviceWorkerControlled: Boolean(host.navigator.serviceWorker?.controller),
    connection: given.connection,
    errors: given.errors,
  };
}

/** The facts within `max` bytes as JSON: the error stacks cut short, then the oldest errors gone. */
export function pageWithin(info: PageInfo, max: number): PageInfo {
  const size = (page: PageInfo): number => new TextEncoder().encode(JSON.stringify(page)).length;
  if (size(info) <= max) return info;
  let page = { ...info, errors: info.errors.map((entry) => ({ ...entry, stack: entry.stack.slice(0, 500) })) };
  while (size(page) > max && page.errors.length > 0) page = { ...page, errors: page.errors.slice(1) };
  return page;
}

/** The request body of the support file, under the daemon's limit. */
export function bodyOf(info: PageInfo): string {
  return JSON.stringify({ page: pageWithin(info, BODY_MAX_BYTES - 16) });
}

type BundleProblem = "access" | "busy" | "unreachable" | "failed";

export type Bundle = { ok: true; blob: Blob; filename: string } | { ok: false; problem: BundleProblem; status: number };

/**
 * The name the daemon gives (`neoaprs-support-CALL-YYYYmmdd-HHMMSSZ.zip`), made the same way
 * from this browser's clock when it did not say.
 */
export function madeName(call: string | null, now: number): string {
  const d = new Date(now);
  const stamp = `${d.getUTCFullYear()}${pad2(d.getUTCMonth() + 1)}${pad2(d.getUTCDate())}-${pad2(d.getUTCHours())}${pad2(d.getUTCMinutes())}${pad2(d.getUTCSeconds())}Z`;
  return `neoaprs-support-${call ? `${call.replace(/[^\w-]/g, "")}-` : ""}${stamp}.zip`;
}

/**
 * The file name of a Content-Disposition header, limited to plain characters; null when there
 * is none.
 */
export function filenameOf(disposition: string | null): string | null {
  const found = /filename\*?=(?:UTF-8'')?"?([^";]+)"?/i.exec(disposition ?? "");
  const name = (found?.[1] ?? "")
    .trim()
    .replace(/^.*[\\/]/, "")
    .replace(/[^\w.-]/g, "_");
  return name === "" || /^\.+$/.test(name) ? null : name;
}

/**
 * Ask the daemon for the support file. Its 401 and 403 mean no access, 429 another file is
 * being made; no answer is an unreachable daemon.
 */
export async function requestBundle(
  info: PageInfo,
  call: string | null,
  fetcher: typeof fetch = fetch,
  now: number = Date.now(),
): Promise<Bundle> {
  let response: Response;
  try {
    response = await fetcher(endpoint("support/bundle"), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: bodyOf(info),
      credentials: "same-origin",
      cache: "no-store",
    });
  } catch {
    return { ok: false, problem: "unreachable", status: 0 };
  }
  if (response.status === 401 || response.status === 403)
    return { ok: false, problem: "access", status: response.status };
  if (response.status === 429) return { ok: false, problem: "busy", status: 429 };
  if (!response.ok) return { ok: false, problem: "failed", status: response.status };
  try {
    const blob = await response.blob();
    return { ok: true, blob, filename: filenameOf(response.headers.get("Content-Disposition")) ?? madeName(call, now) };
  } catch {
    return { ok: false, problem: "unreachable", status: 0 };
  }
}

export { saveFile };
