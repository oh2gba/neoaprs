// What this device does for an alert (Settings, Notifications): the Sound (a tick and which of the
// sounds) and, in a browser, the Notification (a tick), kept in the browser's storage so that each
// device decides. What is told of (Messages, Chats) and the computer's own Notification and Command
// belong to the station.
import { t } from "@/i18n";
import { DEFAULT_SOUND, isSoundName, type SoundName } from "@/lib/chime";
import { readStored, removeStored, writeStored } from "@/lib/storage";
import type { ConfigValues } from "@/protocol/protocol";

/** What this device does: the sound, which one, and the browser's notification. */
export interface Device {
  sound: boolean;
  name: SoundName;
  popup: boolean;
}

/** What the station tells of: a message to us (a reply of Neo too) and a line of a chat. */
export interface Sources {
  messages: boolean;
  chats: boolean;
}

/**
 * What the station says it tells of; nothing until the settings have come, so that nothing sounds
 * against a choice not yet known.
 */
export function sourcesOf(config: Pick<ConfigValues, "values"> | null): Sources {
  return config === null
    ? { messages: false, chats: false }
    : {
        messages: config.values["messages/alert"] !== "false",
        chats: config.values["messages/chat_alert"] !== "false",
      };
}

const SOUND_KEY = "alert.sound.on";
const NAME_KEY = "alert.sound.name";
const POPUP_KEY = "alert.popup.on";

const ON = "on";
const OFF = "off";

/**
 * Why this browser cannot show a notification, else undefined: `possible` is a secure context with
 * the API, `permission` the browser's answer so far.
 */
export function popupWhy(possible: boolean, permission: NotificationPermission): string | undefined {
  if (!possible) return t("settings.alert_mode.why_off");
  return permission === "denied" ? t("settings.alert_mode.why_blocked") : undefined;
}

/** The choice of an earlier page as one word. */
type OldMode = "off" | "sound" | "both" | "popup";
const OLD_MODES: readonly OldMode[] = ["off", "sound", "both", "popup"];
const OLD_MODE_KEY = "alert.mode";
const OLD_SWITCHES = ["alert.web", "alert.sound", "alert.notify"] as const;

/**
 * The choice from the three oldest switches (web alert, Sound, Notifications; a missing one had its
 * default), or null if none was ever stored.
 */
function fromSwitches(here: boolean): OldMode | null {
  const web = readStored("alert.web");
  const sound = readStored("alert.sound");
  const notify = readStored("alert.notify");
  if (web === null && sound === null && notify === null) return null;
  if (!(web === "on" || (web === null && !here))) return "off";
  const chime = sound !== "off";
  const popup = notify !== "off";
  return chime ? (popup ? "both" : "sound") : popup ? "popup" : "off";
}

/**
 * The two ticks the choice of an earlier version makes: a browser's one choice (off, sound, sound
 * and notification, notification only) is its Sound tick and its Notification tick.
 */
function ticksOf(mode: OldMode): { sound: boolean; popup: boolean } {
  return { sound: mode === "sound" || mode === "both", popup: mode === "both" || mode === "popup" };
}

/**
 * What this device kept; else what the choice of an earlier version makes of it (kept under the new
 * keys, the old ones removed); else the default: the sound on (off in a browser on the NeoAPRS computer), and the
 * notification where the browser can show one. A notification this address cannot show is dropped from a migrated choice.
 * The app's window has no notification of its own and reads no earlier choice (it never counted
 * there). `here` is whether the page is on the computer the daemon runs on, for the oldest switches.
 */
export function storedDevice(here: boolean, why: string | undefined, app = false): Device {
  const sound = readStored(SOUND_KEY);
  const popup = readStored(POPUP_KEY);
  const name = readStored(NAME_KEY);
  if (sound === null && popup === null && !app) {
    const old = oldChoice(here);
    if (old !== null) {
      const ticks = ticksOf(old);
      const device = { sound: ticks.sound, name: DEFAULT_SOUND, popup: ticks.popup && why === undefined };
      keep(device);
      [OLD_MODE_KEY, ...OLD_SWITCHES].forEach(removeStored);
      return device;
    }
  }
  return {
    sound: sound === null ? app || !here : sound !== OFF,
    name: isSoundName(name) ? name : DEFAULT_SOUND,
    popup: app ? false : popup === null ? why === undefined : popup === ON,
  };
}

function oldChoice(here: boolean): OldMode | null {
  const stored = readStored(OLD_MODE_KEY);
  return OLD_MODES.find((m) => m === stored) ?? fromSwitches(here);
}

/** Keeps the device's choices. */
export function keep(device: Device): void {
  writeStored(SOUND_KEY, device.sound ? ON : OFF);
  writeStored(NAME_KEY, device.name);
  writeStored(POPUP_KEY, device.popup ? ON : OFF);
}
