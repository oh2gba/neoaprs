// The one switch for all contact with the project's server (the setting `update/server`, in the Update check
// group): while it is off the page offers neither Sked nor Neo, and help is an e-mail to the project.
import type { ConfigValues } from "@/protocol/protocol";

export const SERVER_KEY = "update/server";
export const PROJECT_MAIL = "neo@oh2gba.eu";
export const PROJECT_MAIL_LINK = `mailto:${PROJECT_MAIL}`;

/** Whether contact with the project's server is off, as the settings in force say (on until they are known). */
export function serverOff(config: ConfigValues | null | undefined): boolean {
  return config?.values[SERVER_KEY] === "false";
}

/** The help the page offers: Neo, or the project's e-mail address while contact is off; none before the settings. */
export type HelpWay = "neo" | "mail" | null;

export function helpWay(config: ConfigValues | null | undefined): HelpWay {
  return config == null ? null : serverOff(config) ? "mail" : "neo";
}
