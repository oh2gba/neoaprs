# The desktop app

`neoaprs app` (or `neoaprs-app`, the same without a console window) shows the daemon's page in a window of its own, with an icon in the tray. The window is the same page a browser gets, in the system's own web engine.

The Windows installer, the AppImage and the Mac app have it inside; the .deb (for a machine without a screen) does not. A clone of the repository needs the extra `app` (`uv sync --extra app`).

## Attach or start

- A daemon already holds the data folder (a service, `neoaprs run`, `neoaprs open`): the app **attaches** and shows its page. Quitting the app leaves that daemon running.
- None: the app **starts** one, detached, and owns it. **Stop and quit** stops it (as `neoaprs stop`). If something else stops it (`neoaprs stop`, the uninstaller, the Start menu's **Stop NeoAPRS**), the app ends too.
- A crash of the window leaves the daemon running; the next `neoaprs app` attaches to it.

## The window

- It appears at once, showing the NeoAPRS mark and name until the page takes their place. Closed meanwhile, it goes to the tray (no tray: the app ends). If NeoAPRS does not start, the window closes and the app says why.
- The Windows program first shows a small window with the name. It goes when the real window shows, after 15 seconds at the latest. It is not shown for `--tray`, `--quit`, `--help` or a second start.
- Title NeoAPRS. First start: 1280x800 in the middle of the screen. Later: the size and place it was closed with, maximized if it was; closed while minimised, it returns as it was before.
- Windows: the size, place and maximize are Windows' own window placement, saved when the window is closed to the tray, at Quit and when it stops moving, and given back when the window opens or the app starts. A window whose monitor is gone is moved onto a present one.
- Linux and macOS: a saved place on no monitor (one was unplugged) is not used. Wayland: the size comes back, the place does not (no app can choose it there).
- Windows: `neoaprs-app.log` has a `window:` line for each save and restore (placement read and applied, monitor area, work area without the taskbar, DPI scaling, and what Windows says right after). If the window comes back wrong, **Collect support logs** puts that log in the support file ([support.md](support.md)).
- Zoom: Ctrl + and Ctrl - (Cmd on a Mac) step from 50% to 300% (50, 67, 75, 80, 90, 100, 110, 125, 150, 175, 200, 250, 300), Ctrl 0 sets 100%. The level is kept.
- What the page keeps in the browser (language, panel width and tab, map view, messages and bulletins seen) survives restarts, stored by the web view: `webkit/` of the data folder on Linux, `webview/` on Windows, on a Mac in macOS's own store for the app (shared by every data folder).
- That storage belongs to the page's address, `127.0.0.1` and the port. A page on another port (7303 was taken) starts empty there. After **Update now** or any other restart of NeoAPRS by itself the port stays; if it cannot, the window follows to the new one.
- Closing the window **hides** it; NeoAPRS keeps listening in the tray. On Windows the close button always hides. On Linux and macOS with no tray, closing quits ([When there is no window](#when-there-is-no-window)).
- A right-click shows the page's own menus (the map's, a station's), not the web engine's. In the Linux window cut, copy and paste in a text field are Ctrl+X, Ctrl+C and Ctrl+V.
- After **Update now** of an AppImage the app restarts as the new version, window and tray icon too ([Updating](install.md#updating)). On Windows the installer does it.
- Links to another site (a call's QRZ page, the map's credits) and links asking for a new tab open in the system's browser, never in the window. `file:` and `javascript:` addresses are dropped.
- **Download certificate** (guide to the secure connection) and **Download logs** open a save dialog.

## The tray menu

On a Mac the tray icon sits in the menu bar.

- *Open NeoAPRS* shows the window. On Windows a click on the icon does the same; on Linux a click opens this menu.
- *Open in browser* shows the page in the browser. It is there only when the app has a window and the page is served to the network.
- *Start at sign-in* is a checkbox.
- *Collect support logs* saves the support file to the Desktop (the home folder if there is none) and shows it in the file manager ([support.md](support.md)).
- *Stop and quit* stops the daemon if the app started it and ends the app. For an attached daemon the item reads *Quit (NeoAPRS keeps running as a service)* and only ends the app.

Until the page is up the menu has only *Open NeoAPRS* and *Quit*. The menu and its notices use the system's language when it is one of the page's nine, else English.

**Start at sign-in** starts `neoaprs-app --tray` (window hidden) when you sign in. The daemon is not a second thing to start: the app starts it.

- Windows: the value `NeoAPRS` of the login list that the installer's task and `neoaprs service install` also write to, so there is one start at sign-in. The checkbox replaces a daemon entry from `neoaprs service install` with the app's. A `NeoAPRS` entry that is not NeoAPRS's is not replaced: remove it in Settings > Apps > Startup first.
- Linux: `~/.config/autostart/neoaprs.desktop` (`$XDG_CONFIG_HOME`), read by KDE, GNOME and the others.
- macOS has none; the item is not there.

## One app

A second `neoaprs-app` on the same data folder raises the first one's window and ends (with `--tray` it only ends). `neoaprs app --quit` ends the running app and waits (40 s at most) until it has ended; the Windows uninstaller and an update use it.

## Alerts

The tray shows no toast of its own. In the window, Settings has the Notifications group with one box, **Alert me by**: **Sound** (played by the window), NeoAPRS's own silent pop-up (**Notification**, Linux and Windows) and a **Command** of your own ([notifications.md](notifications.md)). Pop-up and command come from NeoAPRS itself and work with the window open, hidden in the tray, or the app not running; the sound needs the window. What triggers them is chosen under **Notify me of**.

The tray's only notices: *Support file saved: NAME*, *The support file could not be made*, *NeoAPRS did not stop*, *Start at sign-in could not be changed*.

## When there is no window

The app logs what it chose, and why, in `neoaprs-app.log`.

- **The window and the tray** with the web engine: on Windows the WebView2 runtime (Windows 11 and every current Windows 10 have it); on Linux WebKitGTK 2.40 or newer, which a KDE desktop may need installed ([AppImage](install.md#linux-appimage)); a Mac always has it.
- **The tray and the page in the browser** without the web engine (*Open NeoAPRS* is the browser then).
- **The page in the browser only** without any toolkit: the daemon keeps running and the way to end it (`neoaprs stop`) is printed. A window whose toolkit fails to start gives the same, exit code 1.
- **Neither window nor tray icon** on Linux without WebKitGTK on a desktop that shows no tray icons: the app runs on and opens the page in the browser at once; started at sign-in, it first waits a minute for the tray. A second start opens the page again; `neoaprs app --quit` ends it. The log and `doctor` name what gives the window and what gives the tray.
- **No display** (an SSH session, a service): no window and no tray icon are tried. The app prints the page's address and leaves the daemon running (`neoaprs stop` ends it).
- A desktop with no system tray (GNOME without its extension) gets the window, and closing it quits. At sign-in the tray is waited for a minute, as the panel may start after the app.

## Which toolkit

- **Linux and macOS:** pywebview on the system's own web view (WebKitGTK on Linux, WKWebView on macOS) and pystray for the tray icon. The AppImage carries everything but WebKitGTK, GTK and GObject introspection's library, which come from the system.
- **Windows:** pywebview, which uses the Edge engine already on the computer, and pystray for the tray icon: about 9 MB of wheels, with the Pillow that pystray asks for. The installed app carries no browser and no Pillow.

## Files in the data folder

`neoaprs-app.log` (rotating, 1 MB), `neoaprs-app.json` (window size, place, maximized, zoom; on Windows also `normal`, Windows' placement rectangle in Windows' own pixels), `neoaprs-app.lock`, `neoaprs-app.port`, `neoaprs-app.pid` and `neoaprs-app.secret` (the one-app rule: a second app can tell the first to show its window only with the secret, readable by you alone), and the web view's storage (`webkit/` on Linux, `webview/` on Windows). The daemon's own `neoaprs.lock` is separate.

On Windows the app is `neoaprs-app.exe`, not `NeoAPRS.exe`: file names ignore case, and that would be the console program `neoaprs.exe`.
