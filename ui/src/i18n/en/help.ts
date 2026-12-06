// The guides that tell a person what to do outside the page: the pop-ups of the browser, the certificate of the secure connection, the update, the install as an app. A sentence with markup in it (`{link}`, `{code}`, `{reload}`) is one
// message; RichMessage puts the pieces where the message names them. The menus of the systems are in the words of the systems: a language gives the steps the way its systems write them.
export const help = {
  "help.close": "Close",
  "help.copy": "Copy",
  "help.copied": "Copied",
  "help.me": "This station",
  "help.picture.object":
    "Your station sends an object, a repeater with its frequency, and it shows on the maps of the stations near you.",
  "help.picture.bulletin":
    "Your station sends a bulletin, BLN1, and it shows on the board of every station that hears it.",
  "help.picture.bulletingroup":
    "Your station sends a group bulletin, BLN3HAMS, and it shows on the board of the stations that follow the group HAMS.",
  "help.picture.beacon": "Your station sends its position every so often and shows on the map of the others.",
  "help.picture.path":
    "Your packet goes out with the path WIDE1-1,WIDE2-1: a fill-in digipeater nearby repeats it first, then a wide-area one.",
  "help.picture.status": "Your status, QRV 145.500, shows under your station on the map of the others.",
  "help.picture.range":
    "A car inside the digipeater's range reaches it, and the digipeater repeats the packet to another station in its range.",
  "help.picture.request":
    "A station asks for local info, and your station answers with the object it keeps until asked.",
  "help.picture.ssid":
    "One call sign, YOURCALL, for three stations: the plain call is a house, -9 a car, -10 an iGate.",
  "help.picture.symbol": "You pick the car among the symbols, and the others see a car on their map.",
  "help.picture.network":
    "The computer that runs NeoAPRS, connected over the network to a phone, a tablet and a laptop that open its page.",
  "help.picture.accesskey":
    "The key is typed once on a phone; after that the phone opens the page and stays logged in.",
  "help.picture.igate": "A car's packet goes by radio to an iGate, which passes it on to the internet, APRS-IS.",
  "help.picture.radius":
    "A map with the station in the middle: the detailed map reaches the circle around it, the world map the rest.",
  "help.picture.position": "A GPS gives your car its position, and the beacons follow it along the way.",
  "help.picture.digipeater":
    "A car sends with WIDE1-1 in its path; your station repeats it with your call in its place, and the wide-area digipeater takes it on.",
  "help.picture.logs": "A log file that goes, attached, in an e-mail.",
  "help.picture.beaconoff": "Your station sends a beacon, waits the same time, and sends the next one.",
  "help.picture.internet":
    "APRS-IS sends the stations within your map's radius, and they show on your map with a dotted ring.",
  "help.picture.channels":
    "A station heard by radio is tagged with the radio's kind, Packet; one from the internet is tagged APRS-IS and has a dotted ring.",
  "help.picture.mercury": "Your Mercury signal goes up and comes down far away, at a station that has Mercury too.",
  "help.picture.scope":
    "A distant station sends: the waterfall shows its frame in the marked band, and the receive level stands in its good range.",
  "help.picture.tworadios":
    "Your packet radio reaches a car nearby; your Mercury radio reaches a distant station by a signal that goes up and comes down.",
  "help.picture.gated": "An iGate puts a packet from the internet, APRS-IS, on the air, and your radio hears it.",
  "help.picture.dummy": "Made-up stations, in the dashed frame, hear your station and answer it.",
  "help.picture.notifications":
    "A message from a station arrives, and this device plays a sound and shows a notification.",
  "help.picture.encrypt":
    "You and the other station hold each other's keys: your message goes out locked, and that station reads it.",
  "help.picture.qru":
    "Your station asks for local info, and a server station nearby answers with its objects, a repeater and an event.",
  "help.not_copied": "Not copied",

  "help.install.label": "App",
  "help.install.title": "Open NeoAPRS in a window of its own, with an icon",
  "help.install.button": "Install app",

  "help.https.label": "Install the certificate",
  "help.https.download": "Download certificate",
  "help.https.for_device": "for",
  "help.https.fingerprint": "Fingerprint",
  "help.https.or_just": "Or just {link} and continue past the warning.",
  "help.https.open_secure": "open the secure page",
  "help.https.install_title": "Install the certificate on a device",

  "help.cert.android1":
    'Open Settings → Security → Encryption & credentials → Install a certificate → CA certificate (or search the settings for "CA certificate").',
  "help.cert.android2": 'Tap "Install anyway" and choose {file} from Downloads.',
  "help.cert.android3": "Open the secure page again.",
  "help.cert.ios1": "Open this page in Safari, tap Download certificate and Allow.",
  "help.cert.ios2": "Open Settings → Profile Downloaded → Install.",
  "help.cert.ios3": 'Open Settings → General → About → Certificate Trust Settings and switch on "NeoAPRS local CA".',
  "help.cert.windows1": "Open {file} → Install Certificate → Current User or Local Machine → Next.",
  "help.cert.windows2":
    'Choose "Place all certificates in the following store" → Browse → Trusted Root Certification Authorities → Next → Finish.',
  "help.cert.windows3": "Restart the browser.",
  "help.cert.mac1": "Open Keychain Access and import {file} into the System keychain (File → Import Items).",
  "help.cert.mac2": 'Double-click "NeoAPRS local CA", open Trust and choose Always Trust.',
  "help.cert.mac3": "Restart the browser.",
  "help.cert.linux1": "Open Settings → Privacy and security → Security → Manage certificates → Authorities.",
  "help.cert.linux2": 'Click Import, choose {file} and tick "Trust this certificate for identifying websites".',
  "help.cert.linux3": "Restart the browser.",
  "help.cert.firefox1": "Open Settings → Privacy & Security → Certificates → View Certificates → Authorities.",
  "help.cert.firefox2": 'Click Import, choose {file} and tick "Trust this CA to identify websites".',

  "help.popup.title": "Enable notifications",
  "help.popup.title_in": "Enable notifications in {browser}",
  "help.popup.secure_page": "Open the secure page: {link}",
  "help.popup.remove_warning": "Remove the browser's warning",
  "help.popup.keep_http": "Or keep http",
  "help.popup.firefox1": 'Open a new tab, type {config} and press Enter, then click "Accept the Risk and Continue".',
  "help.popup.firefox2": "Search for {key}.",
  "help.popup.firefox3a": 'If it is not there, choose "String" and click "+". Put in this and click the tick:',
  "help.popup.firefox3b": "If it has text already, add a comma and this at the end.",
  "help.popup.chromium1": "Open a new tab and paste this in the address bar:",
  "help.popup.chromium2": 'In the box put this, and set the choice beside it to "Enabled":',
  "help.popup.chromium3": 'Click "Relaunch" at the bottom.',
  "help.popup.back": "Come back here and {reload}",
  "help.popup.reload": "Reload",
  "help.popup.phone":
    "Phones show notifications only for https pages, and this page is not one. The sound and the tab alert work here.",
  "help.popup.other":
    "This browser has no way to allow notifications for this address. The sound and the tab alert work here. Firefox, Chrome and Edge on a computer can allow them.",
  "help.popup.still": "If the notification still doesn't show",
  "help.popup.flatpak":
    "Firefox installed as a Flatpak (KDE) needs these two commands in a terminal, then a restart of Firefox:",

  "help.update.title": "NeoAPRS {version} is available",
  "help.update.installed": "You have NeoAPRS {version}",
  "help.update.news": "What's new",
  "help.update.news_link": "What's new in {version}",
  "help.update.news_loading": "Fetching what is new…",
  "help.update.news_failed": "What is new could not be fetched; the release page has it:",
  "help.update.notes_title": "What's new in NeoAPRS {version}",
  "help.update.notes_since": "Since NeoAPRS {version}",
  "help.update.updated": "Updated to NeoAPRS {version}",
  "help.update.now": "Update now",
  "help.update.retry": "Try again",
  "help.update.cancel": "Cancel",
  "help.update.downloading": "Downloading… {percent} %",
  "help.update.downloading_size": "Downloading… {mb} MB",
  "help.update.verifying": "Checking the download…",
  "help.update.installing": "Installing…",
  "help.update.restarting": "NeoAPRS restarts in a moment",
  "help.update.restarting_installer": "Installing… NeoAPRS restarts in a moment",
  "help.update.reconnecting": "NeoAPRS is restarting",
  "help.update.problem.download":
    "The update could not be downloaded. Try again, or download it from the project page.",
  "help.update.problem.unverified":
    "This update could not be checked, so nothing was installed. Download it from the project page.",
  "help.update.problem.checksum":
    "The download is not the release's file, so it was deleted and nothing was installed. Try again.",
  "help.update.problem.install": "The update could not be installed. Update by hand.",
  "help.update.problem.no_restart":
    "The update is installed, but NeoAPRS did not restart. Quit NeoAPRS and start it again.",
  "help.update.by_hand": "Or update by hand",
  "help.update.steps": "How to update",
  "help.update.restart_service": "Restart the service",
  "help.update.restart": "Quit NeoAPRS and start it again",
  "help.update.win.download": "Download the installer",
  "help.update.win.run": "Run it. Your settings and messages stay.",
  "help.update.win.restart": "When it is done, NeoAPRS starts again.",
  "help.update.appimage.download": "Download the new AppImage",
  "help.update.appimage.executable": "Make it executable (in its file properties, or in a terminal)",
  "help.update.appimage.start": "Quit NeoAPRS and start the new file instead of the old one",
  "help.update.appimage.service": "A service starts the old file: run this once in the folder of the new one",
  "help.update.appimage.delete_old": "Then delete the old file, {name}",
  "help.update.deb.download": "Download the package",
  "help.update.deb.download_here": "Download the package for your computer from the release page",
  "help.update.deb.install": "Install it from the folder you downloaded it to (it asks for your password)",
  "help.update.deb.service": "The service restarts by itself. If it still shows the old version:",
  "help.update.container.new_image":
    "A container is updated by a new image: your settings and messages stay in its data volume",
  "help.update.container.compose": "Started with a compose file: in its folder",
  "help.update.container.run":
    "Started with docker run: fetch the image, then remove the container and run the same line again",
  "help.update.macos.download": "Download the new app",
  "help.update.macos.replace":
    "Quit NeoAPRS, open the download and drag NeoAPRS to Applications in the place of the old one",
  "help.update.macos.start": "Start NeoAPRS from Applications again",
  "help.update.source.pull": "In the folder of the clone",
  "help.update.source.sync": "Bring the environment up to date",
  "help.update.release_page": "Get the new version from the release page",
} as const;
