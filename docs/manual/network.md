# Network access and the secure connection

## Opening the page from another device

Default: the page answers on this computer only. Tick **Allow access from the network** (Settings tab, **Web page** group) to open it from another device on the same network, for example a phone while NeoAPRS runs on a Raspberry Pi. It counts at once, without a restart.

- Other devices use https on every interface (IPv4 and IPv6), on the port after the page's own: 7304 for 7303 ([The secure connection](#the-secure-connection-https)). The plain http port answers on this computer only; in the Docker container it is the only port, on every interface, with no secure connection.
- The **Access key**: three groups of four letters and digits (`k7m2-x9pq-4hrt`), made when the switch is first turned on. Case, blanks and dashes are ignored when it is typed.
- **Open on a phone**: a code for a phone's camera; it opens the page there, logged in ([On a phone](#on-a-phone)). **Link** is the same address as text, with **Copy**, for a device without a camera.
- **New key** (asks "sure?") makes another key and logs every other device out at once: their open pages close. The device that pressed it stays in.
- Without the link, another device opens `https://NAME.local:7304/` or the address in the log line `network access is on: other devices open the page at ...`, and types the key into the key screen (**Open**). The login lasts a year (the session cookie; it belongs to the key, so it survives a restart and ends with the key), so each device asks once. `neoaprs db get web/key` prints the key on a computer without a screen.
- A key of your own: `neoaprs db set web/key abcd-efgh-jkmn` (three groups of four letters and digits without `0 1 i l o`), read when the daemon next starts; it works like **New key**.

A page on another device changes every setting except those that name a program or an address NeoAPRS runs or fetches from: the alert command (`messages/alert_command`, its tick, `messages/alert_popup`, and **Test**), `update/url`, `map/source`, `map/aircraft_host`, `map/ships_host`, `web/allowed_hosts`, `web/proxy`. It does not show them, nor the box **On the NeoAPRS computer**; **Notify me of**, **In this browser**, and the **Source** of Aircraft and Ships with the receiver's state are there.

Set the others on the NeoAPRS computer (without a screen: `neoaprs db set messages/alert_command "LINE"`, then restart NeoAPRS). The alert command runs there; a page alerts in its own browser ([notifications.md](notifications.md)).

Switching the network off closes the pages that came in by it. On a page opened from another device the page asks first: "This device will lose the page. Turn off?".

### On a phone

Point the camera at the code and tap the link it shows; the page opens logged in. The code holds the address with the key after `#`, which the page removes from the address bar at once. If the key screen comes instead (the key was renewed, or the code is an old photo), type the key once.

Add the page to the home screen with the phone's menu:

- **iPhone, iPad** (Safari): Share, *Add to Home Screen*, *Add*.
- **Android** (Chrome): menu, *Add to home screen* (or *Install* where Chrome offers it), *Add*.

The icon opens the address that was in the code, without the key, and needs the daemon to be reachable as the page does in a tab:

- If the router gives the computer another address, the icon opens nothing: scan the code again and add it again. A DHCP reservation keeps the address.
- Keep the default port: with `web/port` 0 it changes at every fresh start.
- A VPN that takes all the computer's traffic (a full-tunnel WireGuard) puts the VPN's address in the code, which the phone cannot open. Turn the VPN off while scanning, or open `https://NAME.local:7304/` on the phone.
- Without the certificate on the phone the browser warns first: continue, and type the key if the key screen comes (also if the icon shows it).

### What is refused

- The page's files are free (they hold the key screen). The data connection and the base map answer `401` to a device that has not logged in.
- This computer needs no key when the page is opened from NeoAPRS: its window, **Open in browser** in the tray, or `neoaprs open`. These give the browser a one-time link, good for about a minute, and a cookie of this computer (30 days, renewed at each opening from NeoAPRS until 90 days after the first link; then open the page from NeoAPRS again). Programs of this computer use the secret ([Programs of your own](#programs-of-your-own)).
- The cookie of this computer goes to every address of this computer, so a browser that NeoAPRS opened before gets in at a typed `127.0.0.1` or `localhost` while it lasts. A browser without it gets the key screen with **Allow access from the network** on, and otherwise "Open this page from NeoAPRS on this computer.". With the network off, the page opened under another name of this computer (its name, its network address) is sent on to `http://127.0.0.1` and the port.
- The page answers only to an IP address, `localhost`, the computer's name and `NAME.local`, and the names in `web/allowed_hosts` (comma or space separated, read at start; in the container also `NEOAPRS_ALLOWED_HOSTS`). Another name is refused, and the log says so once, with the command that adds it.
- **Wrong keys.** Five in a minute from one address shut that address out for five minutes, even for the right key; the page says "Wrong key.", then "Too many tries. Wait a few minutes.". In the container, where all devices may come from one address, five wrong keys slow that address to one try every five seconds instead. The log has every wrong key and the shutting out, never the key.
- **A reverse proxy** on this computer is refused unless `neoaprs db set web/proxy true`. A request counts as the proxy's when it sends `X-Forwarded-For`, `Forwarded`, `X-Real-Ip`, `X-Forwarded-Host`, `X-Forwarded-Proto` or `Via`. With the setting on:
  - the visitor is the last entry of `X-Forwarded-For`; without it the last `for=` of `Forwarded`; without both `X-Real-Ip`. The proxy must set or append the first of these it sends, or a visitor can name an address of his own;
  - `X-Forwarded-Proto: https` counts as the secure connection, and the visitor gets the key screen;
  - a request whose visitor cannot be read (none of the three, or `unknown`) is refused, and the log says why.
- A proxy that sends none of these and asks for `127.0.0.1` itself is a program on this computer without the secret and gets no data. One that passes on the name the visitor typed (`proxy_set_header Host $host;`) gets the key screen. For nginx add `proxy_set_header X-Forwarded-For $remote_addr;`.

### Be careful

- Reach the Pi from outside through a VPN; never forward a port to it.
- Whoever is logged in can work the radio and change the other settings: give the key to your own devices only.
- **Windows** may ask to let NeoAPRS through its firewall when the switch is first on: allow private networks.

### Programs of your own

A program on this computer reads the secret from the file `neoaprs-web.secret` in the data folder (readable only by you) and sends `Authorization: Bearer SECRET`. Details and an example: [PROTOCOL.md](../../PROTOCOL.md#connection-the-host-and-the-headers).

### Another port

The page is on port 7303: `neoaprs db set web/port N` (0 takes a free port at once; not on the page; read at start), or `--web-port N` for one run. A port in use moves the page to the first free one of the ten after it, and the log says which (`web page at http://127.0.0.1:PORT/`). After a restart the page stays on the port it had when that is free. When none is free the daemon runs without the page.

## The secure connection (https)

The secure connection starts with **Allow access from the network**; there is no tick of its own. A phone needs it for notifications and installing the page. If it cannot start, other devices cannot open the page, and Settings says why under the access key: the installation lacks the library, the computer's clock is not set (it starts when it is), the certificates could not be made or read, or no port is free.

- The secure port is the first free of the ten after the plain one. http on this computer already counts as a secure address for the browser.
- NeoAPRS makes its own certificate authority, "NeoAPRS local CA", and a certificate of this computer that it signs, in `tls/` of the data folder (readable only by you). The authority lasts ten years and is made again only when it has less than 30 days left; devices then trust the new one once.
- The computer's certificate lasts 800 days. It is made again at 30 days left, or when a name or address it should have is missing (checked hourly). It names this computer, `NAME.local`, `localhost`, the address it reaches the network by and the names in `web/allowed_hosts`.
- A new authority signs only for this computer's name, `localhost`, names ending in `.local`, the names in `web/allowed_hosts` and addresses of a home or local network (the private ranges and the addresses it had when made). A name added later is left out of the certificate; the log and `neoaprs doctor` say which.
- An authority from an older installation has no such limit and keeps working. To get a limited one: stop NeoAPRS, move the folder `tls/` away and start it; each device then trusts the new authority once.

Browsers warn the first time. Continue past the warning, or install the authority's certificate on the device. The certificate is the file `NeoAPRS-CA.crt`, from `/neoaprs-ca.crt` on either port (public part only). In Settings, under the access key, the box **Install the certificate on a device** has **Download certificate**, the fingerprint to compare and the steps for the device you choose: Android, iPhone and iPad, Windows, macOS, Linux (Chrome), Firefox.

## Install the page as an app

An installed page opens in a window of its own with an icon. Once opened, its shell opens while the daemon is away; the page shows "NeoAPRS: offline" and connects again by itself.

A browser installs a page only from a secure address: `http://127.0.0.1:7303/` or `http://localhost:7303/` on the computer that runs NeoAPRS, or an `https://` address (the secure connection above, or a reverse proxy with its name in `web/allowed_hosts`).

- **On the computer that runs NeoAPRS** (Chrome, Edge, Brave, Opera): the install icon at the end of the address bar, the browser's menu, or **Install app** in the Settings tab, **In this browser**, shown only when the browser offers the install. Firefox and Safari on a computer do not install pages. The [desktop app](desktop.md) is a window already.
- **On a phone** the browser installs the page once the certificate is installed there; without it the browser may refuse, and the page works as before, with no message. A phone can still put it on the home screen ([On a phone](#on-a-phone)).
- **What the browser keeps.** The page's numbered files after first use; the shell, manifest, icons, symbol sheets and glyph files only as a fallback while the daemon cannot be reached, so an update is never hidden behind an old page. The data connection, the login and the base map are never kept. A new release deletes the old files at once. To clear them: the browser's site settings, *Clear data* for the address.
