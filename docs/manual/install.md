# Installing NeoAPRS

Every file is on the [releases page](https://github.com/oh2gba/neoaprs/releases/latest). `<version>` stands for the release number. Each file also exists without the version in its name (`NeoAPRS-Setup.exe`, `NeoAPRS-x86_64.AppImage`, `NeoAPRS-arm64.dmg`, `neoaprs_amd64.deb`, ...) as the latest. The source tarball and a wheel are for packagers.

| system | what to get |
|---|---|
| Windows | `NeoAPRS-Setup-<version>.exe` ([Windows](#windows)) |
| Linux with a desktop | `NeoAPRS-x86_64.AppImage` ([AppImage](#linux-appimage)) |
| Mac with Apple silicon | `NeoAPRS-<version>-arm64.dmg` ([macOS](#macos)) |
| Raspberry Pi, Debian, Ubuntu | `neoaprs_<version>_arm64.deb` or `_amd64.deb` ([.deb](#raspberry-pi-debian-ubuntu-deb)) |
| a Linux server or NAS with Docker | the image `ghcr.io/oh2gba/neoaprs` ([Docker](#docker-linux)) |
| an Android phone or tablet (experimental) | `neoaprs-<version>-android-experimental.apk` ([Android](#android-experimental)) |

- Each carries its own Python, the Mercury modem and Hamlib's rigctld, and all but the Mac's also carry Direwolf for a packet radio on a sound card. A Mac with an Intel processor has no file.
- After installing, [start.md](start.md) takes you through the first start.
- The data (settings, messages, packets, map) is in the data folder, which no installer, update or removal touches.

## Windows

Run `NeoAPRS-Setup-<version>.exe`. It installs for your user only, with no administrator rights, into `%LOCALAPPDATA%\Programs\NeoAPRS`. The installer is not signed: SmartScreen may say "Windows protected your PC": choose **More info**, then **Run anyway**.

- The Start menu group NeoAPRS has **NeoAPRS** (the [desktop app](desktop.md), which starts the daemon if none runs), **Stop NeoAPRS**, **NeoAPRS support logs** (collects the logs into one file on your Desktop: [support.md](support.md)) and the uninstaller.
- Task **Create a desktop shortcut**: off by default.
- Task **Start NeoAPRS when I sign in**: on by default; starts the app in the tray at sign-in. Only a first install offers it; the last page offers **Open NeoAPRS now**. An update (by hand or **Update now**) keeps the start at sign-in as it was, off if you turned it off, and keeps the data folder given with `--data`.
- Installing over an older version first ends the running app and daemon cleanly, so no program need be closed. A silent update leaves the restart to the next sign-in, except **Update now**, which starts again what was running ([Updating](#updating)).
- The uninstaller ends the app and daemon, removes the program and the start at sign-in (the login-list value `NeoAPRS`, which `neoaprs service install` also writes), and leaves the data folder `%LOCALAPPDATA%\NeoAPRS`.

Silent: `NeoAPRS-Setup-<version>.exe /VERYSILENT /SUPPRESSMSGBOXES /CURRENTUSER`; add `/TASKS=""` for no start at sign-in and no desktop shortcut, `/DIR=` for another folder, `/LOG=FILE` for an install log.

Programs: `neoaprs.exe` (the command, with a console), `neoaprsw.exe` (without a console; starts the daemon), `neoaprs-app.exe` (the desktop app).

Windows asks about its firewall the first time you allow access from the network: allow private networks ([network.md](network.md)). A radio on a serial cable or USB is a COM port, listed on the page ([radio.md](radio.md)).

## Linux AppImage

`NeoAPRS-x86_64.AppImage`: one file of about 50 MB with Python, NeoAPRS and the Mercury modem. Nothing is installed. It runs on x86_64 Linux with glibc 2.35 or newer (Ubuntu 22.04, Debian 12, Fedora 36 and newer). The window is the system's own web view, WebKitGTK.

```bash
chmod +x NeoAPRS-x86_64.AppImage
./NeoAPRS-x86_64.AppImage                 # no arguments: the desktop app
./NeoAPRS-x86_64.AppImage doctor          # arguments: the neoaprs command (--version, open, stop, service install, map ...)
```

- **Data**: `~/.local/share/neoaprs` (`$XDG_DATA_HOME/neoaprs`), as in every Linux install; a newer AppImage finds it, deleting the file leaves it.
- **Radio's port**: your user needs the group that owns serial devices: `sudo usermod -aG dialout $USER` (`uucp` on Arch), then log out and in; `doctor` says so.
- **FUSE**: the file mounts itself with `fusermount` (package `fuse3` or `fuse`; `libfuse2` is not needed). Without FUSE (a container, a minimal install) start it with `--appimage-extract-and-run` as the first argument (unpacks into a temporary folder at every start), or run `--appimage-extract` once and start `squashfs-root/AppRun`.
- **Start at login**: `./NeoAPRS-x86_64.AppImage service install` writes a user service that starts the AppImage file; the tray menu's **Start at sign-in** writes the autostart entry for the same file. Move the file to its place first and run the command from there; run it again after an update by hand (**Update now** keeps the name).
- **The window** needs WebKitGTK 2.40 or newer (Ubuntu 22.04 only with its updates), GTK 3's introspection files and GObject introspection's library. GNOME, Ubuntu and Xfce desktops have them; KDE desktops (Kubuntu) usually lack WebKitGTK and can lack the others: the AppImage then starts with the tray icon and opens the page in the browser.
- **Window packages**: Debian, Ubuntu `sudo apt install libwebkit2gtk-4.1-0 gir1.2-gtk-3.0 libgirepository-1.0-1`; Fedora `sudo dnf install webkit2gtk4.1 gtk3 gobject-introspection`. `doctor` and the app's log name the first one missing.
- **No window and no tray icon**: a desktop with no tray icons (GNOME without `gnome-shell-extension-appindicator` turned on, a window manager alone) and no WebKitGTK gets neither. NeoAPRS runs all the same and opens the page in the browser; start the file again to open it again, and `./NeoAPRS-x86_64.AppImage app --quit` ends NeoAPRS. With no display at all (an SSH session) the app prints the page's address and leaves NeoAPRS running; `./NeoAPRS-x86_64.AppImage stop` ends it.
- **The window's sandbox**: the page runs in WebKit's sandbox where the system allows user namespaces and has bubblewrap and xdg-dbus-proxy, else without (the AppArmor of Ubuntu 24.04 refuses them). Every address other than NeoAPRS's own page opens in the browser.
- **Blank or wrongly drawn window** (some NVIDIA drivers): start it as `WEBKIT_DISABLE_DMABUF_RENDERER=1 ./NeoAPRS-x86_64.AppImage`.
- **Menu entry**: each start puts NeoAPRS into the application menu, pointing at the file. Moved or deleted, the file drops out of the menu at once; the next start writes the entry for its new place. With two AppImages the entry follows the one started last.

## macOS

`NeoAPRS-<version>-arm64.dmg`: the app for a Mac with Apple silicon (M1 or newer) on macOS 14 or newer, with Python, NeoAPRS and the Mercury modem. The window is the system's own web view. Open the file and drag **NeoAPRS** to **Applications**; nothing else is installed.

The app is not signed by Apple: the first start takes a right-click on **NeoAPRS** in Applications, then **Open**. macOS 15 and newer then say it could not be verified: **Open Anyway** is under System Settings, Privacy & Security, once.

- **Data**: `~/Library/Application Support/NeoAPRS`; a newer app finds it, moving the app to the Bin leaves it.
- **What the page keeps in the window** (language, panels, map view) is in macOS's own store for the app, not the data folder: two data folders on one Mac share it.
- **Command line**: `/Applications/NeoAPRS.app/Contents/MacOS/NeoAPRS doctor` runs the `neoaprs` command (`--version`, `open`, `stop`, `service install`, `map` ...); no arguments: the desktop app.
- **Sound card of a Mercury radio**: when one is first switched on, macOS asks whether NeoAPRS may use the microphone (what a sound input is to it). Allow it, or the radio hears nothing.
- **Start at login**: `/Applications/NeoAPRS.app/Contents/MacOS/NeoAPRS service install` writes a launchd agent that starts the daemon ([Start at login](#start-at-login)). No **Start at sign-in** item in the Mac's tray menu.
- **Radio's port**: a `/dev/cu.*` device, listed on the page ([radio.md](radio.md)).

## Raspberry Pi, Debian, Ubuntu (.deb)

`neoaprs_<version>_arm64.deb` for a Raspberry Pi with 64-bit Raspberry Pi OS, `neoaprs_<version>_amd64.deb` for a PC with Debian or Ubuntu. For a machine without a screen; no desktop app. Debian 12, Ubuntu 22.04 and Raspberry Pi OS (Bookworm) and newer; 32-bit Raspberry Pi OS has no package.

It brings its own Python 3.13, libraries and the Mercury modem (about 30 MB to download) and uses nothing of the system's Python.

```bash
sudo apt install ./neoaprs_<version>_arm64.deb      # apt, not dpkg -i; the file name must start with ./
neoaprs service install --linger                    # as your own user, not root: starts it at boot and keeps it running
neoaprs doctor                                      # what is wrong with this computer, if anything
```

### Open the page from a laptop or phone

After the install the page answers on the Raspberry Pi itself only (`http://localhost:7303`). For a Pi without a screen, turn network access on there, for example over ssh:

```bash
neoaprs db set web/network true
systemctl --user restart neoaprs
neoaprs db get web/key                              # the access key
```

Then open `https://NAME.local:7304` on the laptop or phone (NAME is the Pi's name; its IP address works too), accept the browser's warning about the certificate and type the access key once. Not `http` and not 7303: that port answers on the Pi only. With a screen on the Pi, tick **Allow access from the network** instead (Settings tab, **Web page** group). More in [network.md](network.md#opening-the-page-from-another-device).

### The package

- **Installed**: `/opt/neoaprs`, the link `/usr/bin/neoaprs`, documents (licence, manual, README, changelog) in `/usr/share/doc/neoaprs`. No manual page, no system service.
- **The service is yours**: the package writes nothing in anyone's home and starts nothing at install. `neoaprs service install` makes a user service from your account. The install ends by saying so, with the `sudo usermod -aG dialout $USER` line for the serial port.
- **Upgrading**: `sudo apt install ./neoaprs_<new>.deb` replaces the files and restarts the NeoAPRS service of each logged-in user who has one running; where it cannot, it says a running NeoAPRS keeps the old version until `systemctl --user restart neoaprs`.
- **Removing**: `sudo apt remove neoaprs` takes the program, the link and the documents away and leaves your data and the unit in your home, which can no longer start. Run `neoaprs service remove` first, or afterwards `systemctl --user disable --now neoaprs && rm ~/.config/systemd/user/neoaprs.service`.

## Docker (Linux)

The image `ghcr.io/oh2gba/neoaprs` (amd64, arm64) holds the same program as the .deb, for a Linux server, a Raspberry Pi 4 or 5 with 64-bit Raspberry Pi OS, or a NAS that runs Docker or Podman. No desktop window, no Bluetooth radio. Docker Desktop on Windows or a Mac passes no USB device or sound card: use the installer there.

- Everything NeoAPRS keeps is in the volume `neoaprs-data`, mounted at `/data`: keep the volume and you keep it all, whatever happens to the container.
- `TZ` sets the time zone of its log.
- The program runs as the user `neoaprs` (uid 1000).

### A network radio only

A KISS TNC or LoRa iGate on the network, or a Direwolf on the same machine:

```bash
docker run -d --name neoaprs --init --restart unless-stopped \
  -p 7303:7303 -v neoaprs-data:/data -e TZ=Europe/Helsinki \
  --add-host host.docker.internal:host-gateway \
  ghcr.io/oh2gba/neoaprs:latest
```

Open `http://<the machine's address>:7303` from any device on the network. A Direwolf of the machine itself is the radio type **Direwolf** under **Packet**, at the address `host.docker.internal`, port 8001; it must listen on more than 127.0.0.1.

### The access key

In a container the page is always open to the network (plain http) and asks each device for the access key once. The key is in the log at the first start and can be read any time:

```bash
docker logs neoaprs 2>&1 | grep 'access key'
docker exec neoaprs neoaprs db get web/key
```

The page answers to the machine's address only. For a name such as `mynas.local`: `-e NEOAPRS_ALLOWED_HOSTS=mynas.local` (several separated by commas).

### A USB TNC

Plug the TNC in before the container starts; give it to the container with its group number:

```bash
docker run -d --name neoaprs --init --restart unless-stopped \
  -p 7303:7303 -v neoaprs-data:/data -e TZ=Europe/Helsinki \
  --device /dev/serial/by-id/usb-FTDI_FT232R_USB_UART_A12345-if00-port0:/dev/ttyUSB0 \
  --group-add "$(stat -L -c %g /dev/serial/by-id/usb-FTDI_FT232R_USB_UART_A12345-if00-port0)" \
  ghcr.io/oh2gba/neoaprs:latest
```

`ls /dev/serial/by-id/` shows the name of yours. In NeoAPRS its port is `/dev/ttyUSB0`. After you unplug and replug it: `docker restart neoaprs`.

### A sound card radio

A Digirig, an AIOC or a radio with its own sound card, keyed by RTS on its serial port:

```bash
docker run -d --name neoaprs --init --restart unless-stopped \
  -p 7303:7303 -v neoaprs-data:/data -e TZ=Europe/Helsinki \
  --device /dev/snd --group-add "$(getent group audio | cut -d: -f3)" \
  --device /dev/ttyUSB0 --group-add "$(stat -L -c %g /dev/ttyUSB0)" \
  ghcr.io/oh2gba/neoaprs:latest
```

- A radio keyed by VOX needs no serial port.
- The container has the sound card alone while it runs: the machine's own sound system must not hold it.
- A CM108 key (an AIOC, a dongle) also needs its `/dev/hidraw` device and the udev rule of [radio.md](radio.md).

### A compose file

The sound card radio above in `compose.yaml`; leave out `devices` and `group_add` for a network radio:

```yaml
services:
  neoaprs:
    image: ghcr.io/oh2gba/neoaprs:latest   # or :<version> to stay on one release
    container_name: neoaprs
    init: true
    restart: unless-stopped
    stop_grace_period: 30s
    ports: ["7303:7303"]
    volumes: ["neoaprs-data:/data"]
    environment:
      TZ: Europe/Helsinki
      # NEOAPRS_ALLOWED_HOSTS: mynas.local
    devices: ["/dev/snd", "/dev/ttyUSB0"]
    group_add: ["29", "20"]                 # the machine's audio and dialout group numbers
    extra_hosts: ["host.docker.internal:host-gateway"]
volumes:
  neoaprs-data:
```

`getent group audio dialout` shows your machine's group numbers.

### Updating the image

A new image takes the container's place; the volume keeps everything. No **Update now**; the update window shows these steps.

```bash
docker compose pull && docker compose up -d        # with a compose file, in its folder
docker pull ghcr.io/oh2gba/neoaprs:latest          # with docker run: then remove the container
docker rm -f neoaprs                                # and start it again with the same line
```

### Updating by itself (Watchtower)

Watchtower is a project of its own, not part of NeoAPRS. Run beside NeoAPRS, it looks once a day for a newer image, fetches it and starts the container again with the same options; the volume keeps everything. `containrrr/watchtower` is no longer maintained; these lines use its successor `nickfedor/watchtower`.

Mark the NeoAPRS container first, so Watchtower updates it and nothing else: add this to its run line and start it again once.

```bash
--label com.centurylinklabs.watchtower.enable=true
```

Then start Watchtower:

```bash
docker run -d --name watchtower --restart unless-stopped \
  -v /var/run/docker.sock:/var/run/docker.sock -e TZ=Europe/Helsinki \
  nickfedor/watchtower --label-enable --cleanup --schedule "0 4 * * *"
```

- `--label-enable`: only containers that carry the label.
- `--schedule "0 4 * * *"`: four in the morning, by the clock of `TZ`. Without it Watchtower looks every 24 hours from its own start.
- `--cleanup`: removes the old image after an update.

With a compose file, in `compose.yaml`:

```yaml
services:
  neoaprs:
    # ... as above, and:
    labels:
      com.centurylinklabs.watchtower.enable: "true"
  watchtower:
    image: nickfedor/watchtower
    container_name: watchtower
    restart: unless-stopped
    volumes: ["/var/run/docker.sock:/var/run/docker.sock"]
    environment:
      TZ: Europe/Helsinki
    command: --label-enable --cleanup --schedule "0 4 * * *"
```

- NeoAPRS is off the air for about a minute while it starts again.
- Watchtower gets the machine's Docker socket, which controls every container there; the label limits its work to NeoAPRS.
- A NeoAPRS pinned to one release (`:<version>` in place of `:latest`) is never updated this way.
- With Podman use Podman's own auto-update in place of Watchtower.

### Podman

The same lines work with `podman`. Rootless, `--group-add keep-groups` gives the container your own groups; the machine itself is at `host.containers.internal`. With SELinux, devices also need `--security-opt label=disable`.

## Android (experimental)

NeoAPRS on the phone itself: the same page as on a computer, with a radio or TNC on Bluetooth.

**Needs**: Android 8 or newer with a 64-bit ARM processor, and for the air a radio or TNC with KISS over Bluetooth (Kenwood TH-D74 or TH-D75, Mobilinkd TNC3 or TNC4, a LoRa tracker with a Bluetooth TNC).

**Install:**

1. On the phone, open the [releases page](https://github.com/oh2gba/neoaprs/releases/latest) and tap `neoaprs-<version>-android-experimental.apk` under *Assets*.
2. Tap the download (browser's list, or Files under Downloads).
3. Android asks whether your browser may install apps (the app is not from the Play Store): tap **Settings**, switch on **Allow from this source**, go back, tap **Install**. Play Protect may ask too: **Install anyway**.
4. Tap **Open**.

**First start:**

1. Two permissions: **Nearby devices** (Bluetooth; without it the app cannot reach your radio) and **Notifications** (shows "NeoAPRS: Running" while the app works in the background).
2. The setup guide starts: call, position, symbol, radio. Nothing is sent until a call is set.
3. Pair the radio or TNC with the phone first, in Android's own Bluetooth settings. Then in NeoAPRS choose the type **KISS TNC** and pick the device by its name in **Port**. No radio at hand: choose **Dummy packet radio**; it makes up the traffic of a station near you and sends nothing.

**Using it:**
- NeoAPRS keeps running when you leave the app or switch the screen off (the notification says so); messages come in and beacons go out.
- If Android stops it after some hours: Android Settings, Apps, NeoAPRS, Battery, **Unrestricted**.
- To stop it: Android Settings, Apps, NeoAPRS, **Force stop**.
- Settings, messages and map stay in the app's own storage; removing the app removes them.

**Updating**: install the newer APK over the old one; settings and messages stay.

**Not in the app**: the **Sound card** types, Mercury on HF and LoRa boards (for a computer), and a radio on a USB cable. The phone's position is not read: set yours by hand, or let a radio with GPS send its own.

## Start at login

`neoaprs service install` sets NeoAPRS up to start when you log in and keeps it running, the way each system does it, with the Python of the install that ran the command, on the data folder given with `--data` (else the default). In a container it refuses (except `logs`): the container is the service (`--restart unless-stopped`).

| command | does |
|---|---|
| `neoaprs service install` | sets it up and starts it |
| `neoaprs service remove` | takes it away; the data stays |
| `neoaprs service status` | says whether it is set up and whether the daemon answers; exit code 0 when both are true |
| `neoaprs service logs` | prints the end of the log (`-n` sets the lines, default 50) |

- **Linux**: writes the systemd user unit `~/.config/systemd/user/neoaprs.service` (`$XDG_CONFIG_HOME/systemd/user`), runs `systemctl --user daemon-reload` and `enable --now`, then `try-restart` when what the unit does has changed. Running it again after an update brings the unit up to date. A file there that `neoaprs service install` did not write is never touched: the command stops and says so.
- **Linux `--linger`**: also runs `loginctl enable-linger`, so the service starts at boot and survives a logout (without it the command prints how). It prints the `usermod` command when you are not in the group that owns the serial devices. `journalctl --user -u neoaprs -f` is the journal.
- **Windows**: adds the value `NeoAPRS` to your login list (`HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Run`, shown under Settings, Apps, Startup) and starts the daemon at once if none runs. It is not a Windows service (the COM port, data folder and page belong to the logged-in user). `remove` deletes the value; a running daemon goes on until you stop it or log out. A value `NeoAPRS` that is not NeoAPRS's is not overwritten.
- **macOS**: writes the launchd agent `~/Library/LaunchAgents/eu.oh2gba.neoaprs.plist`, loaded with `launchctl bootstrap gui/UID` and unloaded with `bootout`. It starts at login and starts again 30 seconds after a crash. When the daemon refuses to start (another NeoAPRS runs on the data folder, the database cannot be used, the data folder cannot be made) it stays stopped: `neoaprs service status` says why and `neoaprs service install` starts it again. Early output goes to `launchd.log` in the data folder.

The page is on port 7303, on this computer only unless you allow access from the network ([network.md](network.md)); `--web-port N` takes another port for one run. The systemd unit starts the daemon again 5 seconds after any end except a refusal to start; after 5 starts within 10 minutes it stays failed (`systemctl --user status neoaprs` says "start request repeated too quickly"; `systemctl --user reset-failed neoaprs` clears it).

Exit code 2 means the database cannot be used or another NeoAPRS runs on the same data folder (under launchd it ends with 0 instead, since launchd restarts every other end).

## Verify your download

Two steps, as **Update now** does for its own downloads: the file against the list of checksums, and the list against the project's key. Download `SHA256SUMS` and `SHA256SUMS.sig` from the release page into the file's folder and open a terminal there.

### The file against the list

`OK` (Linux, macOS) or the file's line of the list (Windows) means the file is the release's; anything else or nothing means it is not. Use your file's name in place of the one shown.

- **Linux:** `sha256sum --check --ignore-missing SHA256SUMS`
- **Windows (PowerShell):** `Select-String -SimpleMatch -Path SHA256SUMS -Pattern (Get-FileHash NeoAPRS-Setup.exe).Hash`
- **macOS (Terminal):** `grep ' NeoAPRS-arm64.dmg$' SHA256SUMS | shasum -a 256 -c`

### The list against the project's key

The list is signed with an Ed25519 key of the project. The check needs OpenSSL 3 (most Linux systems have it). macOS: `brew install openssl@3` and run `$(brew --prefix openssl@3)/bin/openssl` where the commands say `openssl` (macOS's own is too old). Windows: Git for Windows brings it; open **Git Bash** and use the commands below.

Replace `<version>` with the version of the release. The signature is of the line `NeoAPRS SHA256SUMS v<version>` and the list.

```
printf -- '-----BEGIN PUBLIC KEY-----\nMCowBQYDK2VwAyEAy+tv2daKD9MoQhAL7NBZrNMl1/RvvCRoMU0QN8NwZyc=\n-----END PUBLIC KEY-----\n' > neoaprs-key.pem
printf 'NeoAPRS SHA256SUMS v<version>\n' | cat - SHA256SUMS > signed-text
base64 -d SHA256SUMS.sig > signature
openssl pkeyutl -verify -pubin -inkey neoaprs-key.pem -rawin -in signed-text -sigfile signature
```

`Signature Verified Successfully` means the list is the project's. Anything else (`Signature Verification Failure`) means it is not: trust no file it names.

A second, spare key signs only if the first is lost or leaked. For a release announced as signed with the spare, write the key file with this line instead of the first and run the other three as they are:

```
printf -- '-----BEGIN PUBLIC KEY-----\nMCowBQYDK2VwAyEAfR+DhwBkBw5rsCB5AWhcrzA8Euvw8shbH/4EcRk5ycI=\n-----END PUBLIC KEY-----\n' > neoaprs-key.pem
```

## Updating

NeoAPRS asks every six hours whether a newer version is out ([the update check](#the-update-check)). When one is, an **Update** mark appears at the top of the page; so does **Update** beside the version in **Settings** → **Update check**. Either opens the update window.

**The update window** is centred over a dimmed page (the whole screen on a phone). It shows **NeoAPRS <version> is available**, the version you have, what is new (the project's note and the release notes of every version between yours and the new one, fetched from the changelog on GitHub; a release-page button when they cannot be), and what to do for the way this copy was installed. The cross, Esc or a click beside it closes it and does not stop an update.

Drag it by its title to move it (not on a phone); it stays there. Your data stays in every case. What the first start of the new version does with it, and the way back: [start.md](start.md#after-an-update).

**What's new**: the first time a browser opens the page after an update, a quiet line at the bottom says **Updated to NeoAPRS <version> · What's new**. The link opens the release notes of every version since the one you had before (the older of the one NeoAPRS was updated from and the one that browser saw last). The link and the cross end the line for good.

**What's new** beside the version in **Settings** → **Update check** opens notes at any time (every version since the one NeoAPRS was updated from; only the version you run when it does not know that one, as after an update from a version that did not record it). The notes window (also opened by the **What's new** link) stands at the bottom left (a sheet at the bottom on a phone), dims and blocks nothing, closes by its cross or Esc, and can be dragged too.

### Update now (Windows installer, AppImage)

Where NeoAPRS can update itself, the window has **Update now**. NeoAPRS then:

1. downloads the file of exactly the announced version from the project's release page on GitHub, and `SHA256SUMS`, with progress (**Cancel** stops it);
2. checks that the list is signed by the project and that the file's SHA-256 is the one the list gives it. A file that does not match is deleted, nothing is installed;
3. installs it and starts again:
   - **Windows:** the installer runs without a window, replaces the program and starts again what was running (the app, or the daemon alone) on the same data folder. The page says **Installing… NeoAPRS restarts in a moment** and connects again by itself. Installers kept from earlier updates are deleted.
   - **AppImage:** the new file takes the place of the old one under the old file's name, so a service or start at login finds it. The old file stays beside it as `<name>.old` until the new version has started. NeoAPRS then starts the file again with the same arguments; a file that was mounted is mounted again, and takes no room in the temporary folder.

- **The page stays where it was**: after the restart NeoAPRS serves it on the same port, so an open page and the app's window find it. If another program has taken that port the page comes back on another one: the app's window follows, a browser page has to be opened again (`neoaprs open` shows where).
- **The app after an AppImage update.** An app that started NeoAPRS itself starts again as the new version: the window and tray icon close and come back once. **Stop and quit** still stops NeoAPRS. An app that only attached to NeoAPRS (a service, one started by hand) goes on as it was until quit and started again.
- Nothing is downloaded or installed until you press the button.
- On a failure the window says so in plain words and offers **Try again**; the steps by hand are under it.
- An AppImage in a folder you cannot write to has no **Update now**: the window shows the steps.
- With contact to the project's server off, no version is announced: no **Update now**.

### By hand

The window shows the steps for this copy, each file as a button and each command with **Copy**; under **Update now** they are folded away as **Or update by hand**.

| installed as | the steps |
|---|---|
| Windows installer | download `NeoAPRS-Setup-<version>.exe` and run it ([Windows](#windows)) |
| AppImage | download `NeoAPRS-x86_64.AppImage`, make it executable (file properties, or `chmod +x`), quit NeoAPRS, start the new file instead of the old one, delete the old file. If a service starts the old file, run `./NeoAPRS-x86_64.AppImage service install` once in the new file's folder |
| macOS app | download `NeoAPRS-<version>-arm64.dmg`, quit NeoAPRS, open the file, drag NeoAPRS to Applications in place of the old one and start it again. If a launchd agent runs the daemon, restart it (the window shows the command) |
| .deb | download the package (the window picks `_arm64` or `_amd64`) and run `sudo apt install ./neoaprs_<version>_arm64.deb` in its folder; if the service still runs the old version, `systemctl --user restart neoaprs` ([.deb](#raspberry-pi-debian-ubuntu-deb)) |
| the install line or wheel of an early release | the window sends you to the release page: install the AppImage, the .deb or the Windows installer, which find the data folder as it is, and remove the old copy (`uv tool uninstall neoaprs`, or `pip uninstall neoaprs`) |
| Docker image | a new image ([Docker](#updating-the-image)); [Watchtower](#updating-by-itself-watchtower) can do it for you |
| a clone of the repository | `git pull`, `uv sync`, then `systemctl --user restart neoaprs` for a service, else quit and start it again |

**Open pages follow by themselves.** A page left open when NeoAPRS is updated or restarted loads the new one by itself, once, in a browser tab and in the app's window alike. If a page still does not go with NeoAPRS (an old copy the browser kept), it says "This page and NeoAPRS do not match (page <version>, NeoAPRS <version>). Reload the page; if this stays, restart NeoAPRS." with a **Reload** button.

## The update check

The daemon asks the project's version page whether a newer NeoAPRS is out, so you hear of it and the project can count copies in use: a minute after the daemon starts, then every 6 hours. The desktop app and the daemon it starts count once; opening the page asks nothing. All else NeoAPRS sends out: [What leaves your computer](privacy.md).

- **What is sent**: one request with the version and the kind of system in the address, `https://neo.oh2gba.eu/version.php?v=<version>&os=linux`, a User-Agent that says the same, and the installation number in the header `X-NeoAPRS-Id`, never in the address. The system is `windows`, `macos`, `linux`, `linux-appimage`, `linux-arm` (a Raspberry Pi), `linux-container` (the Docker image) or `android`. The installation number is random, made once for this installation. No call, position or setting.
  - A clone of the repository, and an installation marked as a test machine (`neoaprs db set update/not_counted true`), send `0` in place of the number, which is not counted.
- **What comes back**: the latest version, the address of the project page, an optional short note, and whether a [Neo](messages.md#neo) conversation waits for this installation (so a line from the project shows even if you never wrote to Neo). When the version is newer than yours, the page shows the **Update** mark and the note is in the update window. A page that cannot be reached, or answers something else, is ignored: nothing is shown.
- **What is kept**: the server logs the time (to the minute, UTC), the version, the system and the first 16 characters of the number's SHA-256 checksum (not the number), from which the project counts installations, and the time it first saw the number under its checksum. A scrambled form of your address is kept for a day, to limit new installation numbers per address.
- **Switching it off**: the tick **Connect to the NeoAPRS server** (**Update check** group) ends all contact with the project's server: no update check, no Sked and no Neo, no suggested frequencies, no satellites; turning it off asks once, and help is then an e-mail to neo@oh2gba.eu. Until the station has a call (the setup guide saves it) the server counts as off. With it off no newer version is known, and the **New version** row (**Check now**, the version line, **What's new**) is replaced by **Feedback**: a button with neo@oh2gba.eu and **Download logs**.
  - `NEOAPRS_UPDATE_CHECK=0` in the environment (meant for tests) does the same for one run and also stops the aircraft and ship services and the reports to PSK Reporter. The setting `update/url` can point at a page of your own (`neoaprs db set update/url ADDRESS`).
- **Check now**: button in **Settings**, **Update check**, row **New version**. It asks at once and shows beside the version `checking…`, then `up to date`, `<version> available` with an **Update** button that opens the update window, or `no answer` (or `no answer from the update server; is there a connection?`, `the update server gave no usable answer; try again later`). The outcome clears after 8 seconds; a newer version stays. It works with `NEOAPRS_UPDATE_CHECK=0` and does not move the 6-hour schedule.
