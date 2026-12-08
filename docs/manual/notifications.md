# Being told of a new message, or of a station

NeoAPRS can tell you when a message comes, so you do not have to watch the page: with a sound, a small notice on the screen, or a command of your own that, for instance, pushes it to your phone. All of it is in the **Notifications** group of the Settings tab.

## What tells you

**Notify me of**, at the top of the group, says what is worth telling, for the whole station and on every device. Both are ticked at first:

- **Messages**: a message to you, the first copy only, and a reply in the [Neo](messages.md#neo) conversation. Not a bulletin, an ack, a reject, a query that NeoAPRS answers, a message you only overheard, or one of your own. A repeat of a retry or another digipeater's copy does not tell you again.
- **Chats**: a new line of another station in [Sked](messages.md#sked) or in a [CQ chat](messages.md#the-cq-chats). Lines of Sked that come together tell you once. Your own lines, and those that were there when you first started NeoAPRS, never do.

An alert you set on a station (**Alert me when…** in the Stations table, [page.md](page.md#alerts-on-a-station)) always tells you, whatever these ticks say: it comes on the air, comes near, or is heard direct. It has a title of its own, "APRS alert: OH2XYZ", and is not counted as a message. Whatever the choices below, the toast at the bottom of the page says what happened, with the time.

## How it tells you

One alert is one sound. What you get depends on where you look at NeoAPRS:

| where | the boxes of the group |
|---|---|
| the desktop app's window | **Alert me by**: Sound, Notification and Command ([below](#in-the-apps-window)) |
| a browser on another device, a phone or a laptop | **In this browser**: Sound and Notification ([below](#in-this-browser)) |
| a browser on the NeoAPRS computer | **In this browser**: Sound; and **On the NeoAPRS computer**: Notification and Command ([below](#on-the-neoaprs-computer)) |

- **Sound** plays one of eight sounds that NeoAPRS makes itself: Chime, Bell, Ping, Drop, Rise, Doorbell, Pulse or Beep. Pick it from the list beside the tick; **Test** plays it. It is kept on each device apart, so a phone can chime while the laptop stays quiet.
- **Notification** is a small notice with the title and the text, always silent, since the sound is the Sound row's. A click on it brings the page to the front and opens the conversation.
- **Command** runs a command of your own on the NeoAPRS computer for each alert ([below](#the-command)).
- The ticks **Notify me of**, the computer's **Notification** and the **Command** belong to the station; **Sound** and the browser's **Notification** belong to the device.

A browser on the NeoAPRS computer has no Notification of its own: the computer's notice is shown already, and you never get two. Its Sound is unticked at first, since the app's window or the computer tells already; tick it and the browser plays its sound too.

### In the app's window

The desktop app (the AppImage, the .deb, the Windows and the macOS app) shows the page in a window of its own, on the computer NeoAPRS runs on. Its group has one box, **Alert me by**:

- **Sound**, ticked at first, with the list and **Test**. The window plays it without a click in it first, so the first message after the start is heard too.
- **Notification**, ticked at first, with **Test**: the notice NeoAPRS shows by itself on Linux and on Windows. A Mac has no such row.
- **Command**, unticked at first. Tick it and its line comes, with **Test** ([below](#the-command)).

## On the NeoAPRS computer

This box is shown only to a browser on the computer NeoAPRS runs on. Its rows are the station's, and act whether a page is open or not:

- **Notification** shows NeoAPRS's own silent notice on that computer's desktop, on Linux and on Windows. Linux needs a desktop session with `notify-send` or `kdialog`, which most desktops have. A computer with no desktop (a server, Docker) and a Mac have no such row. **Test** shows one now.
- **Command**, with its line and **Test** once it is ticked.

So with NeoAPRS as a service on a Raspberry Pi with a desktop, the notice shows on the Pi's screen even with no page open; a sound needs a page or the app's window open somewhere.

### The command

While **Command** is ticked, NeoAPRS runs the shell line in its field for each alert (`messages/alert_command`, at most 1000 characters; empty runs nothing). It gets these in its environment:

| variable | what it holds |
|---|---|
| `NEOAPRS_KIND` | `message` for a message to you or a reply of Neo, `station` for an alert set on a station, `chat` for lines of Sked or a CQ chat |
| `NEOAPRS_TITLE` | the title: "APRS message from OH2XYZ", "APRS alert: OH2XYZ", "Sked: OH2XYZ" ("Sked: 3 new lines" for several), "CQ chat: OH2XYZ", or "Neo" |
| `NEOAPRS_FROM` | the sender's call, or the station's |
| `NEOAPRS_TEXT` | the text, or what happened: "OH2XYZ is on the air", "OH2XYZ is 8.2 km from you", "OH2XYZ is heard direct" |
| `NEOAPRS_AT` | when it was heard, ISO 8601 in UTC (`2026-10-21T12:00:00Z`) |
| `NEOAPRS_MSG_ID` | the id the sender gave it; empty when it had none, and for anything but a message |

The text is in the environment and not in the command line, so what a stranger wrote is never read as shell. Quote the variables in your own command. **On Windows** the command is a PowerShell script: read the variables as `$env:NEOAPRS_TITLE`, `$env:NEOAPRS_TEXT` and so on. A step that fails ends the script with status 1, and `exit N` gives its own status.

- The command gets 20 seconds and is then killed with everything it started (60 seconds on Windows). Its output is in the log at debug level.
- A command that fails (it cannot start, exits with a status other than 0, runs out of time) is a warning in the log once an hour and a debug line otherwise. It never touches NeoAPRS.
- Its environment is not NeoAPRS's: only the names a program needs to find the desktop (`PATH`, `HOME`, `DISPLAY`, `WAYLAND_DISPLAY`, `DBUS_SESSION_BUS_ADDRESS`, `XDG_*` ...) and the six variables above.
- At most 5 alerts run at once; more are dropped.

**Test** beside the line runs the command as it is saved, exactly as for a real message: `NEOAPRS_KIND` is `message`, `NEOAPRS_TITLE` is `APRS message from NEOAPRS`, `NEOAPRS_FROM` is `NEOAPRS`, `NEOAPRS_TEXT` is `This is a test of the NeoAPRS alert`, `NEOAPRS_AT` is now and `NEOAPRS_MSG_ID` is empty. It works whatever **Notify me of** says, and is off while the field differs from the saved command.

The toast at the bottom of the page says how it went: "The alert command ran", "The alert command ended with exit code 3: no display" (the first line of what it wrote to its error output), "The alert command did not end within 20 s and was stopped", or "The alert command could not run". The **Test** of Notification says "The notification was shown" or "The notification could not be shown".

## In this browser

When NeoAPRS is a service on a Raspberry Pi and the page is open on a laptop or a phone, you are not at the NeoAPRS computer. So the page tells you by itself, once for each message that arrives while the page is open, in a background tab too. What the page loaded with, and what it is told again after a reconnect, is not new.

- **Sound**: ticked at first. A browser lets a page make a sound only after you have clicked or pressed a key in it, so the sound is silent until then.
- **Notification**: ticked at first where the browser can show one. Ticking it is the click that asks the browser for the permission; the page never asks by itself, and a refusal leaves it unticked. While it is ticked without the permission, its (i) says why: "The browser has not allowed notifications yet" or "Notifications are blocked for this page in the browser". Where the browser cannot show one at all, the tick is off, with the reason as its hover title: "Notifications are off in this browser for this address" or "Notifications are blocked for this page in the browser".
- Where the reason is the address (a page opened over plain http from another computer), **Enable notifications…** stands beside the tick and opens the steps for your browser, inside the page ([below](#notifications-need-a-secure-address)).
- While the page is hidden or not in focus and no notification was shown, the browser tab tells you: its title alternates between "✉ OH2DPN" (a station's alert: "🔔 OH2XYZ") and the usual one, and its icon has a dot, until the page is seen again. The count of messages not seen stays in the title.
- A notification of Sked reads "Sked: OH2XYZ", of a CQ chat "CQ: OH2XYZ", or the number of lines when several came; a reply of Neo is "Neo".

Each **Test** says what happened in the toast at the bottom of the page, not beside the button, so that nothing moves:

| button | what it does | what the toast says |
|---|---|---|
| **Test** of Sound | plays the sound chosen now | `played`; `sound locked: click the page once` when the browser will not let the audio run yet |
| **Test** of Notification | shows a notification now, "APRS message from NEOAPRS", asking for the permission first if the browser has not been asked. Where none can be shown it flashes the browser tab for a few seconds | `notification sent`; `notification blocked` when the permission is refused or the browser will not show it; `notifications are off for this address` |

On a phone over the secure connection both work. Over plain http a phone has the sound and the flashing tab.

### Notifications need a secure address

Browsers show notifications only on `localhost`, over HTTPS, or at an address you have told the browser to treat as secure. A page opened at `http://<pi-address>:7303` is not one. Two ways out:

- Turn on **Allow access from the network** ([network.md](network.md#the-secure-connection-https)), and install NeoAPRS's certificate on the device, or continue past the browser's warning.
- Tell the browser to treat the address as secure. **Enable notifications…** shows these steps in the page, for the browser in use, with the host or the address ready to copy.

1. **Firefox** (a computer): open a new tab, type `about:config`, press Enter and click "Accept the Risk and Continue". Search for `dom.securecontext.allowlist`. If it is not there choose "String", click "+", put in the host name or address alone, without the port (`neoaprs-pi.local` or `192.168.1.20`) and click the tick. If it has text already, add a comma and the host at the end. Come back to the page and reload it.
2. **Chrome, Edge, Brave and Opera** (a computer): paste `chrome://flags/#unsafely-treat-insecure-origin-as-secure` (`edge://flags/...`, `brave://flags/...`, `opera://flags/...`) in the address bar. A page cannot open it for you. In the box put the origin of the page with its port (`http://192.168.1.20:7303`), set the choice to Enabled, click Relaunch, and reload the page.
3. **On a phone** the sound and the tab alert work. Notifications need HTTPS (and many phone browsers want a service worker for them), which a page served on plain http does not have.

After the reload the **Notification** tick can be ticked and its **Test** works. Tick it and answer the browser's question.

### Notifications do not appear?

When the **Test** of Notification says `notification sent` and nothing shows, the browser has handed the notification on and something outside the page holds it back. Look at, in this order:

1. the site's permission in the browser (the padlock of the address bar: notifications must be Allow);
2. the desktop's do-not-disturb or focus mode;
3. for **Firefox installed as a Flatpak on KDE Plasma**, the desktop portal. Firefox hands its notifications to it, and the KDE portal accepts them and never shows them (seen with Plasma 6.3).

The cure for the portal is to let Firefox talk to the notification service itself and tell it not to use the portal, then restart Firefox:

```
flatpak override --user --talk-name=org.freedesktop.Notifications org.mozilla.firefox
flatpak override --user --env=NOTIFY_IGNORE_PORTAL=1 org.mozilla.firefox
```

`neoaprs doctor` checks this and prints the two commands when the overrides are missing; it only reads them. To undo it: `flatpak override --user --no-talk-name=org.freedesktop.Notifications org.mozilla.firefox` and `flatpak override --user --unset-env=NOTIFY_IGNORE_PORTAL org.mozilla.firefox`. A browser from the system's own packages does not go through the portal.

## When no page is open

The page tells you only while it is open somewhere. To be told on your phone when no page is open, tick **Command** and let it push the alert there. For example, with the [ntfy](https://ntfy.sh/) app subscribed to a topic, the command can be:

```
curl -s -H "Title: $NEOAPRS_TITLE" -d "$NEOAPRS_TEXT" https://ntfy.sh/<your-random-topic>
```

An ntfy.sh topic is public to whoever guesses its name, so make it long and random, or run your own ntfy server. What a message says goes through that server.
