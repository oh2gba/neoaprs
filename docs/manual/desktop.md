# The desktop app

`neoaprs app` (or `neoaprs-app`, the same without a console window) is NeoAPRS for people who do not want to run a daemon. It is the page in a window of its own and an icon in the tray.

The window is not a second program. It is the same page that the daemon serves, in the system's own web engine, so anything the page does in a browser it does here.

The Windows installer, the AppImage and the Mac app have it inside; the .deb, made for a machine without a screen, does not. A clone of the repository needs the extra `app` (`uv sync --extra app`).

## Attach or start

- With a daemon holding the data folder (a service, `neoaprs run` in a terminal, `neoaprs open`), the app **attaches**. It finds the page's address in the log, as `neoaprs open` does, and shows it. **Quit leaves that daemon running**, and a systemd user service keeps running.
- With none, the app **starts** one, detached, and owns it. **Stop and quit** stops it (the same end as `neoaprs stop`). While it runs, the app notices when something else stops it (`neoaprs stop`, the uninstaller, the Start menu's Stop NeoAPRS) and ends too.
- The daemon outlives a crash of the window, and a crashed app leaves a daemon that the next `neoaprs app` attaches to.

## The window

- The window is there at once. Until NeoAPRS has started it shows the NeoAPRS mark and name, and the page takes their place in the same window. A window closed while it waits goes to the tray (with no tray, the app ends). If NeoAPRS does not start, the window closes and the app says why.
- The Windows program shows a small window with the name first, while it loads. It goes when the real window is shown, and after 15 seconds at the most. It is not shown for `--tray`, `--quit`, `--help` or a second start.
- The window is titled NeoAPRS, 1280x800 in the middle of the screen the first time, then the size and place it was closed with, maximized if it was. A window closed while minimised comes back as it was before.
- On Windows the size, the place and the maximize are Windows' own window placement: it is read from Windows when the window is closed to the tray, at Quit and when it has stopped moving, and given back to Windows as it was when the window is opened again or the app starts. A window whose monitor is gone is moved onto one that is there by Windows. A file from an earlier version has no placement: the first start after the update opens the window at 1280x800 in the middle (maximized if it was), and from then on it is kept.
- On Linux and macOS a place that is on no monitor any more (one was unplugged) is not used. On Wayland the window comes back at its size but not at its place, which no app can choose there.
- On Windows the app's log, `neoaprs-app.log`, has a line beginning `window:` for each save and restore of the window: the placement read, the one applied with the monitor's area, the work area without the taskbar and the display scaling (DPI), and what Windows says right after. If the window comes back wrong, **Collect support logs** in the tray menu puts that log in the support file ([support.md](support.md)).
- What the page keeps in the browser (the language, the panel's width and tab, the map's view, the messages and bulletins seen) is kept by the window's web view, so it survives a restart: in the folder `webkit/` of the data folder on Linux, `webview/` on Windows, and on a Mac in macOS's own store for the app, which every data folder there shares.
- What the page keeps belongs to the page's address, `127.0.0.1` and the port. A page that moves to another port (7303 was taken) starts with a clean slate there. After Update now, and after any other restart of NeoAPRS by itself, the page is on the port it was on; if that one cannot be had, the window follows NeoAPRS to the new one.
- On Linux and macOS that store is new with the system's web view. After the update to it the page's own choices (the language, the panels, the map's view) start fresh once, and the messages already there are not shown as unread. The old window's folder `webview/` stays in the data folder for now; a later version removes it.
- Closing the window **hides** it. NeoAPRS goes on listening in the tray. With no tray, closing it quits ([When there is no window](#when-there-is-no-window)).
- A right-click shows the page's own menus (the map's, a station's). In the Linux window the web engine's own menu is not there: in a text field cut, copy and paste are Ctrl+X, Ctrl+C and Ctrl+V.
- After **Update now** of an AppImage the app that started NeoAPRS starts again as the new version, the window and the tray icon too ([Updating](install.md#updating)). On Windows the installer does it.
- A link to another site (the QRZ page of a call, the credits of the map) and a link that asks for a new tab open in the system's browser and never in the window. `file:` and `javascript:` addresses are dropped.
- **Download certificate** in the guide to the secure connection and **Download logs** open a save dialog for the file.

## The tray menu

- *Open NeoAPRS* shows the window. On Windows a click on the icon does the same; on Linux a click on the icon opens this menu.
- *Open in browser* shows the page in the browser.
- *Start at sign-in* is a checkbox.
- *Collect support logs* saves the support file to the Desktop and shows it in the file manager ([support.md](support.md)).
- *Stop and quit* stops the daemon if the app started it and ends the app. For an attached daemon the last item reads *Quit (NeoAPRS keeps running as a service)* and only ends the app.

The menu and its notices speak your system's language when it is one of the page's nine, else English.

**Start at sign-in** makes the app start in the tray, with the window hidden, when you sign in: `neoaprs-app --tray`.

- On Windows it is the value `NeoAPRS` of the same login list that the installer's task and `neoaprs service install` write to, so there is one start at sign-in. The checkbox replaces a daemon entry from `neoaprs service install` with the app's.
- On Linux it is an autostart file, `~/.config/autostart/neoaprs.desktop` (`$XDG_CONFIG_HOME`), which KDE, GNOME and the others read.
- macOS has none and the item is not there.
- The daemon is not a second thing to start: the app starts it.

## One app

A second `neoaprs-app` on the same data folder raises the first one's window and ends (with `--tray` it only ends). `neoaprs app --quit` ends the app that is running and waits until it has ended; the Windows uninstaller and an update use it.

## Alerts

The tray shows no toast of its own. The alert command of the daemon ([notifications.md](notifications.md)) runs whether the app is open, hidden in the tray or not installed at all, and is configured and tried in one place, the Settings tab. On Linux and Windows the window adds NeoAPRS's chime to it, under the same **Notify me**, for a message, a station alert and the HF tests chat ([In the app's window](notifications.md#in-the-apps-window)). The tray's only notices are about itself: the support file saved or not made, NeoAPRS not stopped, and *Start at sign-in* not changed.

## When there is no window

The app chooses what the computer can run and says what it chose, and why, in `neoaprs-app.log`.

- **The window and the tray** when the computer has the web engine. On Windows that is the WebView2 runtime, which Windows 11 and every current Windows 10 have; on Linux WebKitGTK, which a KDE desktop may need installed ([AppImage](install.md#linux-appimage)); a Mac always has it.
- **The tray and the page in the browser** without the web engine (*Open NeoAPRS* is the browser then).
- **The page in the browser and nothing else** without any toolkit, with the daemon left running and the way to end it (`neoaprs stop`) printed. A window whose toolkit fails to start is the same fallback, with exit code 1.
- **Neither a window nor a tray icon** on Linux without WebKitGTK on a desktop that shows no tray icons. The app runs on and opens the page in the browser (at sign-in after waiting a minute for the tray). A second start opens the page again; `neoaprs app --quit` ends it. The log and `doctor` say so, and name what gives the window and what gives the tray.
- **No display** at all (an SSH session, a service): no window and no tray icon are tried. The app prints the page's address and leaves the daemon running (`neoaprs stop` ends it).
- A desktop with no system tray (GNOME without its extension) gets the window, and closing it quits, there being nothing to bring it back from. At sign-in the tray is waited for for a minute, since the panel may start after the app.

## Which toolkit

- **Linux and macOS:** pywebview on the system's own web view (WebKitGTK on Linux, WKWebView on macOS) and pystray for the tray icon, as on Windows. The AppImage carries everything but WebKitGTK, GTK and GObject introspection's library, which come from the system.
- **Windows:** pywebview, which uses the Edge engine that is already on the computer, and pystray for the tray icon: about 9 MB of wheels, with the Pillow that pystray asks for. The installed app carries no browser and no Pillow.

## Files in the data folder

`neoaprs-app.log` (the app's log, rotating, 1 MB), `neoaprs-app.json` (the window's size, place and whether it is maximized; on Windows also `normal`, the rectangle of Windows' window placement in Windows' own pixels), `neoaprs-app.lock`, `neoaprs-app.port` and `neoaprs-app.secret` (the one-app rule: a second app tells the first one to show its window only with the secret, readable by you alone), and the web view's storage (`webkit/` on Linux, `webview/` on Windows). The daemon's own lock, `neoaprs.lock`, is separate.

On Windows, the app is `neoaprs-app.exe`, not `NeoAPRS.exe`, because Windows file names ignore case and that would be the console program `neoaprs.exe`.
