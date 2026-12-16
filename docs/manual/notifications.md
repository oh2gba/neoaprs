# Being told of a new message, or of a station

Alerts are in the **Notifications** group of the Settings tab. An alert can play a sound, show a small notice, or run a command of your own on the NeoAPRS computer.

## What tells you

**Notify me of** (whole station, every device; both ticked by default):

- **Messages**: a message to you (first copy only) and a reply in the [Neo](messages.md#neo) conversation. Not told: a bulletin, an ack, a reject, a query that NeoAPRS answers, a message you only overheard, one of your own, a repeat of a retry, another digipeater's copy.
- **Chats**: a new line of another station in [Sked](messages.md#sked) or a [CQ chat](messages.md#the-cq-chats). Lines that come together tell once. Your own lines and those that were there when NeoAPRS first started never tell.

An alert set on a station (**Alert me when…** in the Stations table, [page.md](page.md#alerts-on-a-station)) always tells, whatever these ticks say. Its title is "APRS alert: OH2XYZ", and its text is "OH2XYZ is on the air", "OH2XYZ is 8.2 km from you" or "OH2XYZ is heard direct". Whatever is ticked, a toast at the bottom of the page shows what happened, with the time.

The computer's Notification and Command are told of at most 3 alerts a minute from one sender (Sked counts as one sender) and 10 a minute in all; more are dropped and the messages stay in the list.

## How it tells you

One alert is one sound. The boxes depend on where you look at NeoAPRS:

| where | the boxes |
|---|---|
| the desktop app's window | **Alert me by**: Sound, Notification, Command ([below](#in-the-apps-window)) |
| a browser on another device | **In this browser**: Sound, Notification ([below](#in-this-browser)) |
| a browser on the NeoAPRS computer | **In this browser**: Sound (and Notification where the computer shows none of its own); **On the NeoAPRS computer**: Notification, Command ([below](#on-the-neoaprs-computer)) |

- **Sound** plays one of eight sounds: Chime, Bell, Ping, Drop, Rise, Doorbell, Pulse, Beep. The list is greyed while Sound is unticked; **Test** plays the chosen one.
- **Notification** is a small silent notice with the title and text. A click on a browser notification focuses the page; for Sked, CQ and Neo it opens that conversation.
- **Command** runs your command on the NeoAPRS computer ([below](#the-command)).
- **Sound** and the browser's **Notification** are kept in each browser or window, so a phone can chime while a laptop stays quiet. **Notify me of**, the computer's **Notification** and **Command** belong to the station.
- A browser on the NeoAPRS computer has no Notification where the computer shows its own, so you never get two. Its Sound is unticked by default; tick it to hear the browser too.

### In the app's window

The desktop app (AppImage, .deb, Windows, macOS) shows the page in its own window on the NeoAPRS computer. **Alert me by**:

- **Sound**: ticked by default, with the list and **Test**. It plays without a click first.
- **Notification**, **Command**: as in [On the NeoAPRS computer](#on-the-neoaprs-computer); the same defaults.

## On the NeoAPRS computer

Shown only to a page on the NeoAPRS computer itself (a page on another device does not show this box or change its settings). Rows act whether a page is open or not:

- **Notification**: NeoAPRS's own silent notice on the computer's desktop, ticked by default. Linux needs a desktop session with `notify-send` or `kdialog`; Windows always has it. A Mac and a computer without a desktop (a server, Docker) have no such row, and the Android app has no **Command** row. **Test** shows one now.
- **Command**: unticked by default; ticking it shows its line and **Test**.

A Raspberry Pi with a desktop shows the notice on its screen with no page open. A sound needs a page or the app's window open somewhere.

### The command

While **Command** is ticked, the shell line in its field runs for each alert (at most 1000 characters; empty runs nothing). The setting key is `messages/alert_command`. The alert comes in the environment, not on the command line, so what a stranger wrote is never read as shell. Quote the variables.

| variable | holds |
|---|---|
| `NEOAPRS_KIND` | `message` (a message to you or a reply of Neo), `station` (an alert set on a station), `chat` (lines of Sked or a CQ chat) |
| `NEOAPRS_TITLE` | "APRS message from OH2XYZ", "APRS alert: OH2XYZ", "Sked: OH2XYZ" ("Sked: 3 new lines" for several), "CQ chat: OH2XYZ", "Neo" |
| `NEOAPRS_FROM` | the sender's call, or the station's |
| `NEOAPRS_TEXT` | the text, or what happened (as for a station alert above); for several Sked lines the newest, as "CALL: text" |
| `NEOAPRS_AT` | when it was heard, ISO 8601 in UTC (`2026-10-21T12:00:00Z`) |
| `NEOAPRS_MSG_ID` | the sender's message id; empty when it had none and for anything but a message |

- **On Windows** the line is a PowerShell script: `$env:NEOAPRS_TITLE`, `$env:NEOAPRS_TEXT`. A failing step ends the script with status 1; `exit N` gives its own status. On Linux and macOS a failing step ends the line (`set -e`).
- Time limit: 20 seconds (60 on Windows); then it is killed with everything it started.
- Environment: only `PATH`, `HOME`, `DISPLAY`, `WAYLAND_DISPLAY`, `DBUS_SESSION_BUS_ADDRESS`, `XDG_*` and the like, and the six variables above, not NeoAPRS's own.
- At most 5 alerts run at once; more are dropped.
- Output goes to the log at debug level. A failure (cannot start, status other than 0, out of time) is one warning an hour in the log, otherwise debug; NeoAPRS is unaffected.

**Test** beside the line runs the saved command for a made-up message: `NEOAPRS_KIND` `message`, `NEOAPRS_TITLE` "APRS message from NEOAPRS", `NEOAPRS_FROM` `NEOAPRS`, `NEOAPRS_TEXT` "This is a test of the NeoAPRS alert", `NEOAPRS_AT` now, `NEOAPRS_MSG_ID` empty. It works whatever **Notify me of** says and is off while the field differs from the saved command.

The toast says how it went: "The alert command ran", "The alert command ended with exit code 3: no display" (first line of its error output), "The alert command did not end within 20 s and was stopped" or "The alert command could not run". The **Test** of Notification says "The notification was shown" or "The notification could not be shown".

## In this browser

On a laptop or phone you are not at the NeoAPRS computer, so the page tells you itself, once for each message that arrives while it is open, also in a background tab. What the page loaded with, or is told again after a reconnect, is not new. After a long disconnect at most 5 notifications show.

- **Sound**: ticked by default. A browser allows sound only after a click or key press in the page; until then it is silent.
- **Notification**: ticked by default where the browser can show one. Ticking it is the click that asks for permission; the page never asks by itself and a refusal leaves it unticked. Ticked without permission, its (i) says "The browser has not allowed notifications yet" or "Notifications are blocked for this page in the browser". Where the browser cannot show one at all the tick is off, its hover title saying "Notifications are off in this browser for this address" or "Notifications are blocked for this page in the browser".
- When the address is the reason (plain http from another computer), **Enable notifications…** appears beside the tick and opens the steps for your browser inside the page ([below](#notifications-need-a-secure-address)).
- With the page hidden or unfocused and no notification shown, the tab title alternates between "✉ OH2DPN" (a station alert: "🔔 OH2XYZ") and the usual one, and the icon has a dot, until the page is seen again. The count of unseen messages stays in the title.
- Notification titles: "APRS message from OH2XYZ", "Sked: OH2XYZ" or "Sked: 3 new lines, the last from OH2XYZ", "CQ: OH2XYZ" or "CQ: 3 new lines, the last from OH2XYZ", "APRS alert: OH2XYZ", "Neo".

Each **Test** answers in the toast, not beside the button, so nothing moves:

| button | does | toast |
|---|---|---|
| **Test** of Sound | plays the chosen sound | `played`; `sound locked: click the page once` |
| **Test** of Notification | shows "APRS message from NEOAPRS", asking for permission first if needed; where none can be shown it flashes the tab for a few seconds | `notification sent`; `notification blocked` (permission refused or browser will not show it); `notifications are off for this address` |

On a phone over the secure connection both work. Over plain http a phone has the sound and the flashing tab.

### Notifications need a secure address

Browsers show notifications only on `localhost`, over HTTPS, or at an address you told the browser to treat as secure. `http://<pi-address>:7303` is not one. Either:

- Turn on **Allow access from the network** ([network.md](network.md#the-secure-connection-https)) and install NeoAPRS's certificate on the device, or continue past the browser's warning.
- Tell the browser to treat the address as secure; **Enable notifications…** shows these steps with the host or address ready to copy:

1. **Firefox** (computer): new tab, `about:config`, Enter, "Accept the Risk and Continue". Search `dom.securecontext.allowlist`. If missing choose "String", click "+", enter the host name or address without the port (`neoaprs-pi.local`, `192.168.1.20`) and click the tick. If it has text, add a comma and the host at the end. Reload the page.
2. **Chrome, Edge, Brave, Opera** (computer): paste `chrome://flags/#unsafely-treat-insecure-origin-as-secure` (`edge://`, `brave://`, `opera://` likewise) in the address bar; a page cannot open it for you. Enter the page's origin with its port (`http://192.168.1.20:7303`), set the choice to Enabled, click Relaunch, reload the page.
3. **On a phone** notifications need HTTPS; sound and tab alert work without.

Afterwards tick **Notification** and answer the browser's question; its **Test** works.

### Notifications do not appear?

When **Test** says `notification sent` and nothing shows, something outside the page holds it back. Check in order:

1. the site's permission (padlock of the address bar: notifications must be Allow);
2. the desktop's do-not-disturb or focus mode;
3. for **Firefox installed as a Flatpak on KDE Plasma**, the desktop portal accepts the notification and never shows it (seen with Plasma 6.3).

For the portal, let Firefox talk to the notification service itself and skip the portal, then restart Firefox:

```
flatpak override --user --talk-name=org.freedesktop.Notifications org.mozilla.firefox
flatpak override --user --env=NOTIFY_IGNORE_PORTAL=1 org.mozilla.firefox
```

`neoaprs doctor` reads the overrides and prints the two commands when they are missing. To undo: `flatpak override --user --no-talk-name=org.freedesktop.Notifications org.mozilla.firefox` and `flatpak override --user --unset-env=NOTIFY_IGNORE_PORTAL org.mozilla.firefox`. A browser from the system's own packages does not use the portal.

## When no page is open

The page tells you only while it is open. To be told on your phone with no page open, tick **Command** and push the alert from it. For example, with the [ntfy](https://ntfy.sh/) app subscribed to a topic:

```
curl -s -H "Title: $NEOAPRS_TITLE" -d "$NEOAPRS_TEXT" https://ntfy.sh/<your-random-topic>
```

An ntfy.sh topic is public to whoever guesses its name: make it long and random, or run your own ntfy server. The message text goes through that server.
