# Installing NeoAPRS

Every file is on the [releases page](https://github.com/oh2gba/neoaprs/releases/latest). `<version>` below stands for the number of the release you download.

| system | what to get |
|---|---|
| Windows | `NeoAPRS-Setup-<version>.exe` ([Windows](#windows)) |
| Linux with a desktop | `NeoAPRS-x86_64.AppImage` ([AppImage](#linux-appimage)) |
| Mac with Apple silicon | `NeoAPRS-<version>-arm64.dmg` ([macOS](#macos)) |
| Raspberry Pi, Debian, Ubuntu | `neoaprs_<version>_arm64.deb` or `_amd64.deb` ([.deb](#raspberry-pi-debian-ubuntu-deb)) |
| a Linux server or NAS with Docker | the image `ghcr.io/oh2gba/neoaprs` ([Docker](#docker-linux)) |
| an Android phone or tablet (experimental) | `neoaprs-<version>-android-experimental.apk` ([Android](#android-experimental)) |

These are the supported ways: each carries its own Python, the Mercury modem and Hamlib's rigctld for radio control, and all but the Mac's also carry Direwolf for a packet radio on a sound card. A Mac with an Intel processor has no file yet. The release page also has the source tarball, for packagers.

After installing, [start.md](start.md) takes you through the first start. The data you make (settings, messages, packets, the map) is kept in the data folder, which no installer, update or removal touches.

## Windows

Run `NeoAPRS-Setup-<version>.exe`. It installs for your user only, so it needs no administrator rights, into `%LOCALAPPDATA%\Programs\NeoAPRS`.

The installer is not signed. Windows SmartScreen may say "Windows protected your PC" the first times: choose **More info**, then **Run anyway**.

- The Start menu group NeoAPRS has **NeoAPRS** (the [desktop app](desktop.md), which starts the daemon if none is running), **Stop NeoAPRS**, **NeoAPRS support logs** (collects the logs into one file on your Desktop, to send when something does not work: [support.md](support.md)) and the uninstaller.
- The task **Desktop shortcut** is off by default.
- The task **Start NeoAPRS when I sign in** is on by default. It starts the app in the tray when you sign in. Only a first install offers it: an update, by hand or by **Update now**, keeps the start at sign-in as it was, off if you turned it off, and with its own data folder if it had one.
- The last page offers **Open NeoAPRS now**.
- Installing over an older version ends the running app and daemon first, by itself and cleanly (the daemon the way **Stop NeoAPRS** ends it), before Setup looks for files in use, so that you are not asked to close two programs. **Open NeoAPRS now** on the last page starts the app again; a silent update leaves that to the next sign-in, except the one of **Update now** ([Updating](#updating)), which starts again what was running.
- The uninstaller ends the app and the daemon, removes the program, the start at sign-in and the service entry, and leaves the data folder `%LOCALAPPDATA%\NeoAPRS`.

A silent install: `NeoAPRS-Setup-<version>.exe /VERYSILENT /SUPPRESSMSGBOXES /CURRENTUSER`. Add `/TASKS=""` for no start at sign-in and no desktop shortcut, `/DIR=` for another folder, `/LOG=FILE` for an install log.

The installer puts three programs in the folder: `neoaprs.exe` (the command, with a console), `neoaprsw.exe` (the same without a console window; it starts the daemon) and `neoaprs-app.exe` (the desktop app).

Windows asks whether to let NeoAPRS through its firewall the first time you allow access from the network. Allow it on private networks ([network.md](network.md)).

A radio on a serial cable or USB is a COM port. The page lists the ports of the computer to pick from ([radio.md](radio.md)).

## Linux AppImage

`NeoAPRS-x86_64.AppImage` is one file with Python, NeoAPRS and the Mercury modem inside (about 50 MB). Nothing is installed. The window is the system's own web view, WebKitGTK. It runs on x86_64 Linux with glibc 2.35 or newer (Ubuntu 22.04, Debian 12, Fedora 36 and newer) and the usual desktop libraries.

```bash
chmod +x NeoAPRS-x86_64.AppImage
./NeoAPRS-x86_64.AppImage                 # no arguments: the desktop app
./NeoAPRS-x86_64.AppImage doctor          # arguments: the neoaprs command (--version, open, stop, service install, map ...)
```

- **Data** is where every install keeps it, `~/.local/share/neoaprs` (`$XDG_DATA_HOME/neoaprs`). A newer AppImage in place of the old one finds its settings, messages and map, and the file can be deleted without touching them.
- **The radio's port** needs the group that owns serial devices: `sudo usermod -aG dialout $USER` (`uucp` on Arch), then log out and in. `doctor` says so.
- **FUSE.** The file mounts itself with `fusermount`, which the `fuse3` (or `fuse`) package provides; `libfuse2` is not needed. Without FUSE (a container, a minimal install) start it with `--appimage-extract-and-run` as the first argument, which unpacks it into a temporary folder at every start. Or run `--appimage-extract` once and start `squashfs-root/AppRun`.
- **Start at login.** `./NeoAPRS-x86_64.AppImage service install` writes a user service that starts the AppImage file. The tray menu's *Start at sign-in* writes the same file into the autostart entry. Move the file where you want it first, then run the command from there; after an update by hand run it again from the new file (**Update now** keeps the file's name, so there is nothing to do).
- **The window** needs WebKitGTK, GTK 3's introspection files and GObject introspection's library, which GNOME, Ubuntu and Xfce desktops have. KDE desktops (Kubuntu, Debian with KDE) usually lack WebKitGTK and can lack the other two: there the AppImage starts with the tray icon and opens the page in the browser.
- **The window's packages** on Debian and Ubuntu: `sudo apt install libwebkit2gtk-4.1-0 gir1.2-gtk-3.0 libgirepository-1.0-1`; on Fedora: `sudo dnf install webkit2gtk4.1 gtk3 gobject-introspection`. `doctor` and the app's log name the first one missing, for example `install libwebkit2gtk-4.1-0 (Debian, Ubuntu) or webkit2gtk4.1 (Fedora)`.
- **WebKitGTK 2.40 or newer** is what the window needs: Ubuntu 22.04 has it with its updates, not as first released.
- **No window and no tray icon.** A desktop that shows no tray icons (GNOME without `gnome-shell-extension-appindicator` turned on in Extensions, a window manager alone) and has no WebKitGTK gets neither. NeoAPRS runs all the same and opens the page in the browser. Start the file again to open the page again; `./NeoAPRS-x86_64.AppImage app --quit` ends NeoAPRS. With no display at all (an SSH session) the app shows nothing, prints the page's address and leaves NeoAPRS running: `./NeoAPRS-x86_64.AppImage stop` ends it.
- **The window's sandbox.** The page runs in WebKit's sandbox where the system allows user namespaces and has bubblewrap. Where it refuses them (the AppArmor of Ubuntu 24.04) the page runs without it, which is safe because the window shows only NeoAPRS's own page: every other address opens in the browser.
- **A blank window**, or one that draws wrongly (seen with some NVIDIA drivers): start the file as `WEBKIT_DISABLE_DMABUF_RENDERER=1 ./NeoAPRS-x86_64.AppImage`.
- **The menu entry.** At each start the AppImage puts NeoAPRS into the desktop's application menu, pointing at the file. Moved or deleted, the file drops out of the menu, and the next start writes the entry for its new place. With two AppImages side by side, the entry follows the one started last.

## macOS

`NeoAPRS-<version>-arm64.dmg` is the app for a Mac with Apple silicon (an M1 or newer) on macOS 14 or newer, with Python, NeoAPRS and the Mercury modem inside. The window is the system's own web view. Open the file and drag **NeoAPRS** to **Applications**. Nothing else is installed.

The app is not signed by Apple, so the first start takes a right-click on **NeoAPRS** in Applications and **Open**. macOS 15 and newer then say the app could not be verified: **Open Anyway** is under System Settings, Privacy & Security, once. After that it opens like any app.

- **Data** is `~/Library/Application Support/NeoAPRS`. A newer app in the place of the old one finds its settings, messages and map, and the app can be moved to the Bin without touching them.
- **What the page keeps in the window** (the language, the panels, the map's view) is in macOS's own store for the app, not in the data folder, so two data folders on one Mac share it.
- **The command line.** `/Applications/NeoAPRS.app/Contents/MacOS/NeoAPRS doctor` runs the `neoaprs` command (`--version`, `open`, `stop`, `service install`, `map` ...); with no arguments it is the desktop app.
- **A Mercury radio's sound card.** The first time a radio on a sound card is switched on, macOS asks whether NeoAPRS may use the microphone, which is what a sound input is to it. Allow it, or the radio hears nothing.
- **Start at login.** `/Applications/NeoAPRS.app/Contents/MacOS/NeoAPRS service install` writes a launchd agent that starts the daemon at login ([Start at login](#start-at-login)). The tray menu has no *Start at sign-in* item on a Mac.
- **The radio's port** is a `/dev/cu.*` device. The page lists the ports of the computer to pick from ([radio.md](radio.md)).

## Raspberry Pi, Debian, Ubuntu (.deb)

`neoaprs_<version>_arm64.deb` is for a Raspberry Pi with 64-bit Raspberry Pi OS, `neoaprs_<version>_amd64.deb` for a PC with Debian or Ubuntu. It is meant for a machine without a screen. Debian 12, Ubuntu 22.04 and Raspberry Pi OS (Bookworm) and newer are supported. The 32-bit Raspberry Pi OS is not supported: there is no package for it, and the AppImage is for x86_64 only.

NeoAPRS needs Python 3.13, which Raspberry Pi OS and Debian 12 do not have, so the package brings its own Python and libraries, and the Mercury modem (about 30 MB to download). It uses nothing of the system's Python and does not include the desktop app.

```bash
sudo apt install ./neoaprs_<version>_arm64.deb      # apt, not dpkg -i; the file name must start with ./
neoaprs service install --linger                    # as your own user, not root: starts it at boot and keeps it running
neoaprs doctor                                      # what is wrong with this computer, if anything
```

- **What is installed.** Everything is in `/opt/neoaprs`, plus a link `/usr/bin/neoaprs` and the documents in `/usr/share/doc/neoaprs` (the licence, the manual, the README, the changelog). There is no manual page and no system service.
- **The service is yours.** The package writes nothing in anyone's home and starts nothing at install. `neoaprs service install` makes a user service from your own account. The installer ends by saying so, with the `usermod -aG dialout $USER` line for the serial port.
- **Upgrading.** `sudo apt install ./neoaprs_<new>.deb` replaces the files and restarts the NeoAPRS service of each logged-in user who has one running. Where that cannot be done it says that a running NeoAPRS keeps the old version until you run `systemctl --user restart neoaprs`.
- **Removing.** `sudo apt remove neoaprs` takes the program, the link and the documents away and leaves your data and the unit in your home, which can no longer start. Run `neoaprs service remove` before removing the package, or afterwards `systemctl --user disable --now neoaprs && rm ~/.config/systemd/user/neoaprs.service`.

## Docker (Linux)

For a Linux server, a Raspberry Pi 4 or 5 with 64-bit Raspberry Pi OS, or a NAS that runs Docker or Podman, the image `ghcr.io/oh2gba/neoaprs` holds the same program as the .deb, for amd64 and arm64. It has no desktop window and no Bluetooth radio. It is not for Docker Desktop on Windows or a Mac, which passes no USB device or sound card to it: use the installer there.

Everything NeoAPRS keeps is in the volume `neoaprs-data`, mounted at `/data`: keep the volume and you keep your settings, messages and stations, whatever happens to the container. `TZ` sets the time zone of its log.

### A network radio only

A KISS TNC on the network, a LoRa iGate on Wi-Fi, or a Direwolf on the same machine:

```bash
docker run -d --name neoaprs --init --restart unless-stopped \
  -p 7303:7303 -v neoaprs-data:/data -e TZ=Europe/Helsinki \
  --add-host host.docker.internal:host-gateway \
  ghcr.io/oh2gba/neoaprs:latest
```

Open `http://<the machine's address>:7303` from any device of your network. A Direwolf of the machine itself is the radio type *KISS TNC over network* at the address `host.docker.internal`, port 8001; it must listen on more than 127.0.0.1.

### The access key

In a container the page is always open to the network and asks each device for the access key once. The key is in the container's log at the first start, and can be read at any time:

```bash
docker logs neoaprs 2>&1 | grep 'access key'
docker exec neoaprs neoaprs db get web/key
```

The page answers to the machine's address. To open it by a name, such as `mynas.local`, give the names: `-e NEOAPRS_ALLOWED_HOSTS=mynas.local` (several separated by commas).

### A USB TNC

Plug the TNC in before the container starts, and give it to the container with its group number:

```bash
docker run -d --name neoaprs --init --restart unless-stopped \
  -p 7303:7303 -v neoaprs-data:/data -e TZ=Europe/Helsinki \
  --device /dev/serial/by-id/usb-FTDI_FT232R_USB_UART_A12345-if00-port0:/dev/ttyUSB0 \
  --group-add "$(stat -L -c %g /dev/serial/by-id/usb-FTDI_FT232R_USB_UART_A12345-if00-port0)" \
  ghcr.io/oh2gba/neoaprs:latest
```

`ls /dev/serial/by-id/` shows the name of yours. In NeoAPRS its port is `/dev/ttyUSB0`. After you unplug it and plug it in again, `docker restart neoaprs`.

### A sound card radio

A Digirig, an AIOC or a radio with its own sound card, keyed by RTS on its serial port:

```bash
docker run -d --name neoaprs --init --restart unless-stopped \
  -p 7303:7303 -v neoaprs-data:/data -e TZ=Europe/Helsinki \
  --device /dev/snd --group-add "$(getent group audio | cut -d: -f3)" \
  --device /dev/ttyUSB0 --group-add "$(stat -L -c %g /dev/ttyUSB0)" \
  ghcr.io/oh2gba/neoaprs:latest
```

A radio keyed by VOX needs no serial port. The sound card is the container's alone while it runs: the machine's own sound system must not hold it. A CM108 key (an AIOC, a dongle) also needs its `/dev/hidraw` device and the udev rule of [radio.md](radio.md).

### A compose file

The same as the sound card radio above, in `compose.yaml`; leave out `devices` and `group_add` for a network radio:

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

`getent group audio dialout` shows the group numbers of your machine.

### Updating the image

A container is not updated in place: a new image takes its place, and the volume keeps everything. The update window says the same.

```bash
docker compose pull && docker compose up -d        # with a compose file, in its folder
docker pull ghcr.io/oh2gba/neoaprs:latest          # with docker run: then remove the container
docker rm -f neoaprs                                # and start it again with the same line
```

### Updating by itself (Watchtower)

To have the container take a new NeoAPRS without you, run Watchtower beside it. Once a day it looks for a newer image, fetches it and starts the container again with the same options; the volume keeps everything. Watchtower is a project of its own, not part of NeoAPRS. The original, `containrrr/watchtower`, is no longer maintained; the lines here use its maintained successor, `nickfedor/watchtower`.

First mark the NeoAPRS container, so that Watchtower updates it and nothing else on the machine: add this to its run line and start it again once.

```bash
--label com.centurylinklabs.watchtower.enable=true
```

Then start Watchtower:

```bash
docker run -d --name watchtower --restart unless-stopped \
  -v /var/run/docker.sock:/var/run/docker.sock -e TZ=Europe/Helsinki \
  nickfedor/watchtower --label-enable --cleanup --schedule "0 4 * * *"
```

- `--label-enable` updates only the containers that carry the label.
- `--schedule "0 4 * * *"` looks at four in the morning, by the clock of `TZ`. Without it Watchtower looks every 24 hours from its own start.
- `--cleanup` removes the old image after an update.

With a compose file, both go in `compose.yaml`:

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

Two things to know. NeoAPRS is off the air for about a minute while it is started again, so choose an hour when that does not matter. And Watchtower gets the machine's Docker socket, which lets it control every container there; that is how it works, and it is why the label keeps its work to NeoAPRS. A NeoAPRS pinned to one release (`:<version>` in place of `:latest`) is never updated this way.

With Podman, use Podman's own auto-update in place of Watchtower.

### Podman

The same lines work with `podman`. Rootless, `--group-add keep-groups` gives the container your own groups, and a NeoAPRS of the machine is at `host.containers.internal`. On a host with SELinux, devices also need `--security-opt label=disable`.

## Android (experimental)

NeoAPRS as an app on the phone itself: the same page as on a computer, with a radio or TNC on Bluetooth. It is experimental: expect rough edges, and tell us what you find.

**What you need:** Android 8 or newer on a phone or tablet with a 64-bit ARM processor (every phone of the last years), and for the air a radio or TNC with KISS over Bluetooth: a Kenwood TH-D74 or TH-D75, a Mobilinkd TNC3 or TNC4, a LoRa tracker with a Bluetooth TNC, and the like.

**Install:**

1. On the phone, open the [releases page](https://github.com/oh2gba/neoaprs/releases/latest) and tap `neoaprs-<version>-android-experimental.apk` under *Assets*.
2. When the download is done, tap it (in the browser's download list, or in the Files app under Downloads).
3. Android asks whether your browser may install apps, because the app is not from the Play Store: tap **Settings**, switch on **Allow from this source**, go back, and tap **Install**. Play Protect may ask too: choose **Install anyway**.
4. Tap **Open**. From now on NeoAPRS is among your apps.

**The first start:**

1. Android asks for two permissions. **Nearby devices** is Bluetooth: without it the app cannot reach your radio. **Notifications** shows the line "NeoAPRS: Running" while the app works in the background.
2. The setup guide starts: call, position, symbol, radio. Nothing is sent until a call is set.
3. For the radio: pair the radio or TNC with the phone first, in Android's own Bluetooth settings. Then, in NeoAPRS, choose the type **KISS TNC** and pick the device by its name in the Port list. No radio at hand? Choose **Dummy**: it makes up the traffic of a station near you, and sends nothing.

**Using it:**

- NeoAPRS keeps running when you leave the app or switch the screen off; the notification says so. Messages come in and beacons go out meanwhile.
- If Android stops it after some hours, take it off the battery saver: Android Settings, Apps, NeoAPRS, Battery, **Unrestricted**.
- To stop it: Android Settings, Apps, NeoAPRS, **Force stop**.
- Your settings, messages and map stay on the phone, in the app's own storage. Removing the app removes them.

**Updating:** download the newer APK the same way and install it over the old one. Settings and messages are kept.

**What the app does not have:** the Sound card radio, Mercury on HF and LoRa boards are for a computer; a radio on a USB cable is not reached. The phone's position is not read: set your position by hand, or let a radio with GPS send its own.

## Start at login

`neoaprs service install` sets NeoAPRS up to start when you log in and keeps it running, the way each system does it. It runs the same Python and the data folder given with `--data` (else the default).

- `neoaprs service remove` takes it away again and leaves the data. `neoaprs service status` says whether it is set up and whether the daemon answers; the exit code is 0 when both are true. `neoaprs service logs` prints the end of the log.
- **Linux** writes a systemd user unit, `~/.config/systemd/user/neoaprs.service` (`$XDG_CONFIG_HOME/systemd/user`), and runs `systemctl --user daemon-reload` and `enable --now`, then `try-restart` when what the unit does changed. Running it again after an update brings the unit up to date. A file there that `neoaprs service install` did not write is never touched; the command stops and says so.
- `--linger` on Linux also runs `loginctl enable-linger`, so the service starts at boot and survives a logout. It checks that you are in the group that owns the serial devices and prints the exact `usermod` command when you are not. `journalctl --user -u neoaprs -f` is the journal.
- **Windows** adds the value `NeoAPRS` to your login list (the key `HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Run`, which Settings, Apps, Startup shows) and starts the daemon at once if none runs. It is not a Windows service, because a service has no desktop and not your profile, and the COM port, the data folder and the page belong to the logged-in user. `remove` deletes the value; a daemon that is running goes on until you stop it or log out.
- **macOS** writes a launchd agent, `~/Library/LaunchAgents/eu.oh2gba.neoaprs.plist`. It is loaded with `launchctl bootstrap gui/UID` and unloaded with `bootout`. It starts at login and starts again 30 seconds after a crash. When the daemon refuses to start (another NeoAPRS runs on the data folder, the database cannot be used, the data folder cannot be made), it stays stopped: `neoaprs service status` says why, and `neoaprs service install` starts it again. Its own output, such as an error before the daemon logs anything, is `launchd.log` in the data folder.

The page is on port 7303, on this computer only unless you allow access from the network ([network.md](network.md)). `--web-port N` takes another port for one run. The service does not restart when the daemon refuses to start: exit code 2 means the database cannot be used or another NeoAPRS is running on the same data folder (under launchd the daemon ends with 0 instead, since launchd restarts every other end).

## Verify your download

**Update now** checks every file it downloads. You can check a file you downloaded yourself the same way, in two steps: the file against the list of checksums, and the list against the project's key. Download `SHA256SUMS` and `SHA256SUMS.sig` from the release page into the folder of the file, and open a terminal there.

### The file against the list

Each command says `OK` (Linux and macOS) or prints the file's line of the list (Windows) when the file is the one of the release; anything else, or nothing, means the file is not.

- **Linux:** `sha256sum --check --ignore-missing SHA256SUMS`
- **Windows (PowerShell):** `Select-String -SimpleMatch -Path SHA256SUMS -Pattern (Get-FileHash NeoAPRS-Setup.exe).Hash`
- **macOS (Terminal):** `grep ' NeoAPRS-arm64.dmg$' SHA256SUMS | shasum -a 256 -c`

Use the name of the file you downloaded in place of the one shown.

### The list against the project's key

The list is signed with an Ed25519 key of the project. The check needs OpenSSL 3, which most Linux systems have. On macOS, `brew install openssl@3` and run `$(brew --prefix openssl@3)/bin/openssl` where the commands say `openssl`; the `openssl` that macOS comes with is too old. On Windows, Git for Windows brings it: open **Git Bash** and use the Linux commands below.

Replace `<version>` with the version of the release. The signature is of the line `NeoAPRS SHA256SUMS v<version>` and the list.

```
printf -- '-----BEGIN PUBLIC KEY-----\nMCowBQYDK2VwAyEAy+tv2daKD9MoQhAL7NBZrNMl1/RvvCRoMU0QN8NwZyc=\n-----END PUBLIC KEY-----\n' > neoaprs-key.pem
printf 'NeoAPRS SHA256SUMS v<version>\n' | cat - SHA256SUMS > signed-text
base64 -d SHA256SUMS.sig > signature
openssl pkeyutl -verify -pubin -inkey neoaprs-key.pem -rawin -in signed-text -sigfile signature
```

`Signature Verified Successfully` means the list is the project's. Anything else (`Signature Verification Failure`) means it is not, and no file that it names should be trusted.

The project has a second, spare key, which signs only if the first is ever lost or leaked. For a release the project announces as signed with the spare, write the key file with this line instead of the first one above, and run the other three as they are:

```
printf -- '-----BEGIN PUBLIC KEY-----\nMCowBQYDK2VwAyEAfR+DhwBkBw5rsCB5AWhcrzA8Euvw8shbH/4EcRk5ycI=\n-----END PUBLIC KEY-----\n' > neoaprs-key.pem
```

## Updating

NeoAPRS asks every six hours whether a newer version is out ([the update check](#the-update-check)). When one is, an **Update** mark appears at the top of the page, which opens the update window at once; so does **Update** beside the version in Settings → Update check.

A click opens a window in the middle of the page: **NeoAPRS <version> is available**, the version you have, what is new (the project's note, and the release notes of every version between yours and the new one, fetched from the project's changelog on GitHub; when they cannot be fetched, a button to the release page), and what to do for the way this copy was installed. Your settings, messages, packets and map stay in every case, and open pages load the new version by themselves.

What the first start of the new version does with your data, and the way back, are in [start.md](start.md#after-an-update).

**What's new, after the update.** The first time a browser opens the page after an update, a quiet line at the bottom says **Updated to NeoAPRS <version> · What's new**: the link opens the same window with the release notes of every version since the one you had before (the older of the one NeoAPRS was updated from and the one that browser saw last), and the line does not come back once you open them or dismiss it.

The window stands at the bottom left beside the work (a sheet at the bottom on a phone) and blocks nothing: the page stays as it is, and its cross or Esc closes it. Drag it by its title to put it elsewhere (not on a phone); it stays there. **What's new** beside the version in Settings → Update check opens the same notes at any time: those of every version since the one NeoAPRS was updated from, or those of the version you run when it does not know that one (an update from 0.42 or older).

### Update now (Windows installer, AppImage)

Where NeoAPRS can update itself, the window has an **Update now** button. NeoAPRS then:

1. downloads the file of exactly the announced version from the project's release page on GitHub, and the release's list of checksums (`SHA256SUMS`), showing how far the download is (**Cancel** stops it);
2. checks that the list is signed by the project, so that only a release of the project is ever installed, and that the file's SHA-256 checksum is the one the list gives it. A file that does not match is deleted and nothing is installed;
3. installs it and starts again:
   - **Windows:** the installer runs without a window. It ends the app and the daemon, replaces the program and starts again what was running (the app, or the daemon alone), on the same data folder. The page says *Installing… NeoAPRS restarts in a moment* and connects again by itself;
   - **AppImage:** the new file takes the place of the old one, under the old file's name, so that a service or a start at login finds it. The old file is kept beside it as `<name>.old` until the new version has started. NeoAPRS then starts the file again with the same arguments, the way it ran before: a file that was mounted is mounted again, and takes no room in the temporary folder.

**The page stays where it was.** After the restart NeoAPRS serves the page on the port it was on, so a page left open and the app's window find it again by themselves. Only when another program has taken that port in the meantime does the page come back on another one: the app's window follows it there, and a page in a browser has to be opened again (`neoaprs open` shows where).

**The app after an update of the AppImage.** When the app started NeoAPRS itself, it starts again as the new version while NeoAPRS restarts: the window closes and comes back once, with the new page, and so does the tray icon. The update from an older version still shows the page reloading first. **Stop and quit** still stops NeoAPRS. An app that only attached to NeoAPRS (a service, one started by hand) goes on as it was until you quit it and start it again.

Nothing is downloaded or installed unless you press the button. When something goes wrong the window says so in plain words and offers **Try again**; the steps by hand are under it. An AppImage in a folder you cannot write to has no Update now: the window shows the steps.

### By hand

The window shows the steps for this copy, each file as a button and each command with a **Copy** button. Under Update now they are folded away as **Or update by hand**.

| installed as | the steps |
|---|---|
| Windows installer | download `NeoAPRS-Setup-<version>.exe` and run it; it ends the running app and daemon and replaces the program; **Open NeoAPRS now** on its last page starts the app again |
| AppImage | download `NeoAPRS-x86_64.AppImage`, make it executable (in its file properties, or `chmod +x`), quit NeoAPRS and start the new file instead of the old one, then delete the old file. If a service starts the AppImage (the service names the old file), run `./NeoAPRS-x86_64.AppImage service install` once in the folder of the new file |
| macOS app | download `NeoAPRS-<version>-arm64.dmg`, quit NeoAPRS, open the file and drag NeoAPRS to Applications in the place of the old one, then start it from Applications again. If a launchd agent runs the daemon, restart it (the window shows the command) |
| .deb (Raspberry Pi, Debian, Ubuntu) | download the package for your computer (`neoaprs_<version>_arm64.deb` on a Raspberry Pi, `_amd64.deb` on a PC; the window picks the right one) and run `sudo apt install ./neoaprs_<version>_arm64.deb` in the folder you downloaded it to. It replaces `/opt/neoaprs` and restarts a running service; if the service still runs the old version, `systemctl --user restart neoaprs` |
| the install line or the wheel of an older release | releases before 0.16 offered an install line and a wheel. A copy installed that way is sent to the release page: install the AppImage or the .deb (or the Windows installer), which find the data folder as it is, and remove the old copy (`uv tool uninstall neoaprs`, or `pip uninstall neoaprs`) |
| Docker image | a new image in the place of the old one: `docker compose pull && docker compose up -d`, or `docker pull` and the same run line again ([Docker](#updating-the-image)); there is no Update now, but [Watchtower](#updating-by-itself-watchtower) can do it for you |
| a clone of the repository | `git pull`, `uv sync`, then `systemctl --user restart neoaprs` for a service, else quit and start it again |

**Open pages follow by themselves.** NeoAPRS serves the page it started with, so a page and the NeoAPRS it talks to always go together, and a page left open when NeoAPRS is updated or restarted loads the new one by itself, once, in a browser tab and in the desktop app's window alike. It does so for the next update too. If a page still does not go with NeoAPRS after that (an old copy that the browser kept), it says "This page and NeoAPRS do not match" with a **Reload** button: reload it, and if the message stays, restart NeoAPRS.

## The update check

Every six hours the daemon asks the project's version page whether a newer NeoAPRS is out, so that you hear of it and the project can count how many copies are in use. The first question comes a minute after the daemon starts, then one every 6 hours. A desktop app and the daemon it starts count once, and opening the page asks nothing. Everything else NeoAPRS sends out is in [What leaves your computer](privacy.md).

- **What is sent.** One request with the version and the kind of system in the address, `https://neo.oh2gba.eu/version.php?v=<version>&os=linux`, a User-Agent that says the same, and the number in the header `X-NeoAPRS-Id`, never in the address. The system is `windows`, `macos`, `linux`, `linux-appimage`, `linux-arm` (a Raspberry Pi), `linux-container` (the Docker image) or `android`. The number is a random number made once for this installation (so that installations can be counted; it says nothing about you). Nothing else: no call, no position, no setting.
  - A clone of the repository, and an installation marked as a test machine (`neoaprs db set update/not_counted true`), send `0` in place of the number, which is not counted.
- **What comes back.** The latest version, the address of the project page, an optional short note, and whether a [Neo](messages.md#neo) conversation waits for this installation, so that one that never wrote to Neo still sees a line the project wrote to it.
- **What is kept.** The server adds a line with the time (to the minute, UTC), the version, the system and the first 16 characters of the number's SHA-256 checksum (not the number) to a log, from which the project counts its installations, and keeps the time it first saw the number under its checksum. The server keeps a scrambled form of your address for a day, to limit how many new installation numbers one address can make. The source of the page is `server/version.php` in the repository.
- **The answer** is a few lines of JSON: the latest release, the address of the project page and an optional note. When it is newer than yours, the page shows the **Update** mark and the note is in the update window. A page that cannot be reached, or answers something else, is ignored: nothing is shown and the next question comes six hours later.
- **Switching it off.** The tick **Connect to the NeoAPRS server** in the Update check group ends all contact with the project's server: no update check, no Sked and no Neo; turning it off asks once, and help is then an e-mail to neo@oh2gba.eu. `NEOAPRS_UPDATE_CHECK=0` in the environment, meant for tests, does the same for one run and also stops the aircraft and ship services and the reports to PSK Reporter. The setting `update/url` can point at a page of your own (`neoaprs db set update/url ADDRESS`).
- **Check now** is a button in the Settings tab, in the Update check group. It asks at once and says next to the button, after the version of NeoAPRS, `checking…` and then `up to date`, `<version> available` with an **Update** button that opens the update window, or why there was no answer. It works with the regular check switched off for a run, and does not move its schedule; while the tick is off it is not there.
