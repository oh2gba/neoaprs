// What this device does when something tells (Settings, Notifications): the Sound, with the sound
// of its choice, and in a browser the Notification, each a tick kept in the browser's storage so
// that each device decides (lib/alertmode.ts). What is told of belongs to the station: a message to
// us (a reply of Neo too) while Messages is ticked, a line of a chat (Sked, a radio's CQ chat)
// while Chats is ticked, and an alert set on a station always. The sound is made by the page (the
// first click or key press unlocks the audio). The notification is the browser's own and is shown
// only where the browser can show one, and not in a browser on the NeoAPRS computer when that
// computer shows a pop-up of its own (never two). Where no notification is shown, the browser tab
// alerts (useTabAlert). The permission is asked only in a click: on ticking the notification and
// on Test notification. The Test buttons say what happened for a few seconds.
// The desktop app's own window has no notification (nothing in it answers a page that asks for
// one: WebKitGTK leaves the question unanswered, WebView2 has no handler): there the pop-up is the
// computer's, shown by the daemon. The app's engines let the audio run without a click
// (neoaprs/desktop), so the window unlocks it at once.
import { computed, onScopeDispose, getCurrentScope, ref, type Ref } from "vue";
import { t } from "@/i18n";
import type { MessageId } from "@/i18n/catalogue";
import { useTabAlert } from "@/composables/useTabAlert";
import { Chime, type SoundName } from "@/lib/chime";
import { keep, popupWhy, storedDevice, type Device, type Sources } from "@/lib/alertmode";
import { isLoopbackHost, notificationTitle } from "@/lib/pagealert";
import { inApp } from "@/lib/shell";
import { firedText } from "@/lib/stationalert";
import type { ChatFreshMessage, MessageRow, StationAlertMessage } from "@/protocol/protocol";

export type Alerted = Pick<MessageRow, "id" | "from_call" | "text">;

/** What a click on a notification opens. */
export interface Opens {
  conversation: (call: string) => void;
  chat: () => void;
  cq: (radio: number) => void;
  neo: () => void;
}

/** Where the page is: on the NeoAPRS computer, and whether that computer shows a pop-up of its own. */
export interface Computer {
  local: boolean;
  popup: boolean;
}

const testMessage = (): Alerted => ({ id: 0, from_call: "NEOAPRS", text: t("settings.alert.test_message") });
/**
 * After a long disconnect many messages can arrive at once: only so many notifications, the rest
 * stay in the page.
 */
const POPUPS_MAX = 5;
const STATUS_MS = 5000;

/**
 * The words after a Test button, cleared after a few seconds; the id is kept so they follow the
 * language.
 */
function useStatus() {
  const said = ref<MessageId | "">("");
  const text = computed(() => (said.value === "" ? "" : t(said.value)));
  let timer: ReturnType<typeof setTimeout> | undefined;
  const set = (words: MessageId): void => {
    said.value = words;
    clearTimeout(timer);
    timer = setTimeout(() => (said.value = ""), STATUS_MS);
  };
  if (getCurrentScope()) onScopeDispose(() => clearTimeout(timer));
  return { text, set };
}

/**
 * Show a browser notification; false if the browser refuses (some phones want a service worker);
 * `failed` is called if it could not show it after all. A click focuses the page and does `then`.
 * A notification with the tag of one on show replaces it without a sound.
 */
function notify(title: string, body: string, tag: string, then: () => void, failed: () => void): boolean {
  try {
    const popup = new Notification(title, { body, tag, silent: true });
    popup.onerror = failed;
    popup.onclick = () => {
      window.focus();
      popup.close();
      then();
    };
    return true;
  } catch {
    return false;
  }
}

/**
 * The notification of a message: a click opens the conversation for a real message (`open` given).
 */
function showPopup(message: Alerted, open: ((call: string) => void) | null, failed: () => void): boolean {
  const tag = open !== null ? `neoaprs-${message.id}` : `neoaprs-test-${Date.now()}`;
  return notify(notificationTitle(message.from_call), message.text, tag, () => open?.(message.from_call), failed);
}

/** The notification of a station alert, with its own title so it does not look like a message. */
function showStationPopup(fired: StationAlertMessage, failed: () => void): boolean {
  const tag = `neoaprs-alert-${fired.call}-${fired.kind}-${fired.at}`;
  return notify(t("station.alert.popup_title", { call: fired.call }), firedText(fired), tag, () => undefined, failed);
}

/** The notification of new lines of a chat, one for the lines of one reading; a click opens the chat. */
function showChatPopup(chat: "sked" | "cq", fresh: ChatFreshMessage, open: () => void, failed: () => void): boolean {
  const title =
    fresh.count === 1
      ? t(chat === "sked" ? "skeds.chat_popup" : "skeds.cq_popup", { call: fresh.call })
      : t(chat === "sked" ? "skeds.chat_popup_more" : "skeds.cq_popup_more", { n: fresh.count, call: fresh.call });
  return notify(title, fresh.text, `neoaprs-${chat}-${fresh.id}`, open, failed);
}

/** What the browser lets the page do with notifications now; denied where it cannot show one. */
function permissionNow(possible: boolean): NotificationPermission {
  return possible ? Notification.permission : "denied";
}

/**
 * A browser lets a page make sound only after a click or key press: unlock on the first, then stop
 * listening. With `now` (the app's window) it is tried at once too.
 */
function useAudioUnlock(chime: Chime, now: boolean): void {
  function unlock(): void {
    void chime.unlock().then((ok) => {
      if (ok) remove();
    });
  }
  function remove(): void {
    window.removeEventListener("pointerdown", unlock, true);
    window.removeEventListener("keydown", unlock, true);
  }
  window.addEventListener("pointerdown", unlock, true);
  window.addEventListener("keydown", unlock, true);
  if (getCurrentScope()) onScopeDispose(remove);
  if (now) unlock();
}

/** What the Notification tick's (i) adds: why it cannot be had yet, else nothing. */
function useNote(device: Ref<Device>, permission: Ref<NotificationPermission>, possible: boolean) {
  return computed(() => {
    if (!device.value.popup || !possible) return "";
    return permission.value === "denied"
      ? t("settings.alert_mode.why_blocked")
      : permission.value === "default"
        ? t("settings.alert.note_not_yet")
        : "";
  });
}

const EVERYTHING: Sources = { messages: true, chats: true };
const ELSEWHERE: Computer = { local: false, popup: false };

export function useBrowserAlerts(
  opens: Partial<Opens> = {},
  sources: () => Sources = () => EVERYTHING,
  computer: () => Computer = () => ELSEWHERE,
) {
  const chime = new Chime();
  const tab = useTabAlert();
  const app = inApp();

  const secure = window.isSecureContext === true;
  /** Notifications can be shown: a secure context with the API, and not the app's window. */
  const possible = !app && typeof Notification !== "undefined" && secure;
  const permission = ref<NotificationPermission>(permissionNow(possible));
  const why = computed(() => popupWhy(possible, permission.value));
  const device = ref<Device>(
    storedDevice(isLoopbackHost(location.hostname), popupWhy(possible, permission.value), app),
  );
  /** The computer shows its own pop-up and this browser is on it: this browser shows none. */
  const computersOwn = computed(() => computer().local && computer().popup);
  const popupOn = computed(
    () => possible && device.value.popup && permission.value === "granted" && !computersOwn.value,
  );
  const note = useNote(device, permission, possible);
  const soundStatus = useStatus();
  const popupStatus = useStatus();

  useAudioUnlock(chime, app);

  function change(next: Partial<Device>): void {
    device.value = { ...device.value, ...next };
    keep(device.value);
  }

  const allow = async (): Promise<boolean> => possible && (await askPermission(permission)) === "granted";

  /** The tick, in a click: it asks for the permission and stays unticked if refused. */
  async function setPopup(on: boolean): Promise<void> {
    change({ popup: on });
    if (on && !(await allow())) change({ popup: false });
  }

  /**
   * The sound if the device has it ticked, notifications where they can be shown, else the tab
   * alert for `call`. Nothing for a source that is not ticked: a station alert is never one.
   */
  function ring(
    source: keyof Sources | "station",
    call: string,
    popups: (failed: () => void) => boolean[],
    bell = false,
  ): void {
    if (source !== "station" && !sources()[source]) return;
    if (device.value.sound) void (app ? chime.playNow(device.value.name) : chime.play(device.value.name));
    if (app || !(device.value.sound || device.value.popup)) return;
    const tabAlert = () => tab.start(call, false, bell);
    permission.value = permissionNow(possible);
    const shown = popupOn.value && popups(tabAlert).includes(true);
    if (!shown) tabAlert();
  }

  function announce(fresh: readonly Alerted[]): void {
    const last = fresh[fresh.length - 1];
    if (last !== undefined)
      ring("messages", last.from_call, (failed) =>
        fresh.slice(-POPUPS_MAX).map((message) => showPopup(message, opens.conversation ?? noop, failed)),
      );
  }

  /** New lines of Sked, told by the daemon (`chat_fresh`). */
  const announceChat = (fresh: ChatFreshMessage): void =>
    ring("chats", fresh.call, (failed) => [showChatPopup("sked", fresh, opens.chat ?? noop, failed)]);

  /** New lines of a radio's CQ chat. */
  const announceCq = (radio: number, fresh: ChatFreshMessage): void =>
    ring("chats", fresh.call, (failed) => [showChatPopup("cq", fresh, () => opens.cq?.(radio), failed)]);

  /** A new reply of Neo, as a message. */
  function announceNeo(text: string): void {
    ring("messages", "Neo", (failed) => [notify("Neo", text, `neoaprs-neo-${Date.now()}`, opens.neo ?? noop, failed)]);
  }

  async function testSound(): Promise<void> {
    const ok = await chime.playNow(device.value.name);
    soundStatus.set(ok ? "settings.alert.sound_played" : "settings.alert.sound_locked");
  }

  /**
   * Test notification, in a click: a notification now; where none can be shown, say why and alert
   * the tab.
   */
  async function testPopup(): Promise<void> {
    if (!possible) return popupStatus.set("settings.alert.popup_off");
    const failed = () => {
      tab.start(testMessage().from_call, true);
      popupStatus.set("settings.alert.popup_blocked");
    };
    if (!(await allow())) return failed();
    if (showPopup(testMessage(), null, failed)) popupStatus.set("settings.alert.popup_sent");
    else failed();
  }

  return {
    app,
    device,
    why,
    note,
    popupOn,
    possible,
    secure,
    computersOwn,
    soundStatus: soundStatus.text,
    popupStatus: popupStatus.text,
    tabTitle: tab.shown,
    announce,
    /**
     * What a station alert does in this browser: the sound, its own notification, or the tab bell.
     */
    announceStation: (fired: StationAlertMessage): void =>
      ring("station", fired.call, (failed) => [showStationPopup(fired, failed)], true),
    announceChat,
    announceCq,
    announceNeo,
    setSound: (on: boolean): void => change({ sound: on }),
    setName: (name: SoundName): void => change({ name }),
    setPopup,
    testSound,
    testPopup,
  };
}

/** Ask the browser for the permission unless it was asked, and read the answer. Only in a click. */
async function askPermission(permission: Ref<NotificationPermission>): Promise<NotificationPermission> {
  if (Notification.permission === "default")
    permission.value = (await Notification.requestPermission()) ?? Notification.permission;
  else permission.value = Notification.permission;
  return permission.value;
}

function noop(): void {
  return undefined;
}

export type BrowserAlerts = ReturnType<typeof useBrowserAlerts>;
