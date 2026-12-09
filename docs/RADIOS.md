# Radios and TNCs

How to connect your radio or TNC to NeoAPRS, on Linux, Windows or macOS. In the page, **Settings** tab, **Radio** group, **Add radio** lists the types under five headings, **Packet, VHF/UHF**, **Packet, HF**, **Mercury (DATAC3)**, **LoRa** and **Without a radio**; choose the **Radio type** and, for a serial one, the **Port** and **Speed**; for a sound card, the **Sound card** and **Keying**; for a program or a board on the network, the **Address** and **Port**. On Linux an empty serial port means NeoAPRS searches the USB serial ports; on Windows pick the COM port from the list. **Find my radio**, in the Settings tab and in the setup guide, tries the ports for you (Linux, Windows, macOS). With no radio at all, a *Dummy* radio makes up traffic to try NeoAPRS with.

## Which radio or TNC do you have?

| Radio / TNC | Works? | Radio type | Connects by |
|---|---|---|---|
| Kenwood TH-D7 | yes | TH-D7, TM-D700, TNC-2 | PC cable PG-4W, serial 9600 |
| Kenwood TM-D700 | yes | same | PC port (DE-9), serial 9600 |
| Kenwood TM-D710, TH-D72 | yes with notes | TM-D710, TH-D72 | COM socket (D710) or USB (D72), 9600 |
| Kenwood TH-D74, TH-D75 | yes | KISS TNC | USB-C or Bluetooth (classic); KISS switched on at the radio. Bluetooth LE only through a B.B. Link adapter |
| Kenwood TS-2000 | yes with notes (unverified) | TH-D7, TM-D700, TNC-2 | COM port, shared with CAT |
| Kenwood TM-D750E | unknown | – | announced, nothing known |
| Mobilinkd TNC3, TNC4 | yes | KISS TNC | USB, Bluetooth (classic) or Bluetooth LE (`ble://`, needs the extra `ble`; LE untested by us) |
| NinoTNC | yes | KISS TNC | USB, 57600 |
| TNC-X, TNC-Pi, other TNC already in KISS | yes | KISS TNC | serial or USB; TNC-Pi baud unverified (19200 reported) |
| MFJ-1270B/1274/1278, TAPR TNC-2 clones | yes with notes | TH-D7, TM-D700, TNC-2 | RS-232; depends on the firmware |
| Kantronics KPC-3+ | yes | Kantronics KPC-3+ | RS-232 |
| A sound-card interface on an FM radio: Digirig, SignaLink, AIOC, a radio's data port or USB audio, a USB sound dongle | yes | Sound card, 1200 (VHF/UHF) | NeoAPRS carries Direwolf and starts it itself: nothing to install (Windows, Linux; [Sound card](#sound-card)) |
| A sound-card interface on an SSB radio, for classic APRS on HF (300 baud, usually 10.1476 MHz USB) | untested on the air | Sound card, 300 (HF) | the same Direwolf with its 300 baud modem, paced as a Mercury radio ([Sound card](#sound-card)) |
| Yaesu FTX-1 (its own USB sound card) | yes, tried on the air on FM | Sound card, 1200 (VHF/UHF) | the radio's USB cable: its sound card, keyed by RTS on the second of its two serial ports, after one setting on the radio ([Yaesu FTX-1](#yaesu-ftx-1)) |
| Yaesu FTDX101 (its own USB sound card) | yes, used on HF | Sound card, under Mercury (DATAC3) | the radio's USB cable: its sound card, keyed by RTS on the second of its two serial ports, after one setting on the radio ([Yaesu FTDX101](#yaesu-ftdx101)) |
| A Direwolf or a soundmodem you run yourself, on this computer or another (on a Mac: the way for a sound-card interface) | yes | Direwolf | the program serves KISS on the network ([Your own Direwolf](#your-own-direwolf)) |
| A radio with a sound card and the Mercury modem (Rhizomatica): an SSB radio on shortwave, on 6 m or 2 m, or an FM radio's audio | yes | Sound card, under Mercury (DATAC3) | NeoAPRS carries Mercury and starts it itself; only stations with the same modem on the same frequency hear you ([Mercury modem](#mercury-modem)) |
| A Mercury you run yourself (Rhizomatica's Mercury for Windows, a build of your own), which has the radio's sound card and keying | yes | Your own program, under Mercury (DATAC3) | NeoAPRS starts no Mercury and reaches yours at its address and KISS port (8100), its control port 200 above ([Mercury modem](#mercury-modem)) |
| BTech UV-PRO, Vero VR-N76, Radioddity GA-5WB (one radio under three names) | untested, reports say it works | KISS TNC | Bluetooth (classic), users' reports only; the BLE KISS specification also lists the radio for Bluetooth LE (`ble://`), untested |
| PicoAPRS V4 (DB1NTO) | untested, follows the manual | KISS TNC | Bluetooth (classic), USB-C or TCP; Bluetooth LE (`ble://`) is listed by the BLE KISS specification, untested |
| LoRa APRS boards: the CA2RXU iGate and Tracker, DL9SAU's T-Beam tracker, esp32_loraprs | untested on a board, tested against each firmware's bytes | Device on Wi-Fi, Device on USB or Bluetooth, or iGate on USB (RX only), under LoRa | a radio of its own kind, LoRa ([LoRa APRS boards](#lora-aprs-boards)) |
| Yaesu FTM-100, FTM-400, FTM-500 | yes, receive only | Yaesu FTM, receive only | the data cable that comes with the radio, 9600 ([receive only](#yaesu-ftm-receive-only)); nothing is sent from the PC. To transmit, use a sound-card interface and the type Sound card, 1200 (VHF/UHF) |
| Yaesu FTM-300 | untested | Yaesu FTM, receive only | as the FTM-400 |
| Yaesu FT1D, FT2D, FT3D, FT5D | no | – | their data port output is incomplete (ygate's tests). A sound-card interface and the type Sound card, 1200 (VHF/UHF) work as for any radio |
| A TNC in its own monitor mode: TAPR TNC-2 and clones, Kantronics KPC-3, AEA PK-232 | yes, receive only | Yaesu FTM, receive only | RS-232; the TNC keeps its own digipeater and mailbox ([receive only](#yaesu-ftm-receive-only)) |
| Icom (D-STAR radios, IC-9700, IC-705) | no | – | D-PRS is not APRS packets. A sound-card interface and the type Sound card, 1200 (VHF/UHF) work as for any radio |
| Icom ID-5200A | unverified | – | has a KISS TNC (USB, Bluetooth); entry and speed not known, needs a tester |

Tried on the air: the Kenwood TH-D7, the Yaesu FTX-1 and the Yaesu FTDX101. The other entries follow the radios' manuals and users' reports; "unverified" marks a detail nobody has confirmed.

NeoAPRS sends and receives over RF, and can show the stations of the internet round you on the map, marked as such, and put what your radios hear on APRS-IS ([Internet (APRS-IS)](manual/igate.md)). Nothing from the internet goes to the radio.

## Kenwood TH-D7 and TM-D700

1. Connect the PC port to the computer: the PG-4W cable on the TH-D7, a serial cable on the TM-D700 (a USB-serial adapter does).
2. Radio type: *TH-D7, TM-D700, TNC-2* (the TS-2000 too). Port: your adapter. Speed: 9600.
3. Switch the radio on with the TNC in packet mode (the display shows PACKET). Nothing else: NeoAPRS sends `KISS ON` and `RESTART` itself, waits 3 s, and later checks that the radio is still there.

- TM-D700: leave the COM speed at 9600 (menu 1-9-5). A Bluetooth module without handshake lines needs RTS and CTS joined. A serial module that is paired with the computer is a Bluetooth port like the others ("Bluetooth" below; the module's own speed is set on the module).
- TH-D7: a forum report says the TNC is unstable in KISS at 9600 bps on air and fine at 1200. Unverified.

## Kenwood TM-D710 and TH-D72

1. **TM-D710:** use the COM mini-DIN socket on the rear of the control panel, not the PC port on the main unit. Set menu 929 (COM port speed) to 9600. Menu 920 is the speed of the PC port and has no effect here.
   **TH-D72:** connect USB; on Windows install the Kenwood driver first. Press [TNC] until the display shows PACKET12.
2. Radio type: *TM-D710, TH-D72*. Speed: 9600.
3. NeoAPRS sends `TC 1`, `TN 2,0` (packet on band A), `HBAUD 1200`, `KISS ON`, `RESTART`, with pauses. This is the sequence of the Debian tool tmd710_tncsetup, which lists both radios as working. Kenwood documents none of it, and what `TC` means is described differently in different sources, so NeoAPRS copies it unchanged. The first entry takes about 8 s.

- In KISS the port carries KISS only: NeoAPRS cannot tune the radio, and the radio's own APRS is off.
- Outpost reports a rare D710 fault: the bytes `TC 0` plus carriage return inside KISS data throw the radio out of TNC mode. Unverified here.
- The menu numbers are from the TM-D710GA/GE manual. The TM-D710 without G was not read.

## Kenwood TH-D74 and TH-D75

KISS only, no command mode. NeoAPRS cannot enter KISS or ask the radio anything, so it sends nothing and a silent line is normal.

1. Menu 983: choose **USB** or **Bluetooth** for KISS (one at a time).
2. USB: menu 980 to *COM + AF/IF Output* (not Mass Storage). Connect USB-C. **Windows:** install the Kenwood virtual COM driver *before* the first plugging in. **Linux:** the port is a ttyACM device, under `/dev/serial/by-id` named like `usb-JVCKENWOOD_TH-D75-if00` (D75; the D74's name is unverified). The baud setting is ignored.
   Bluetooth: pair it once with the system as in "Bluetooth" below (radio side: menu 930 on, 932 search; D74: menu 931 on, 934 pairing mode).
3. Radio type: *KISS TNC*. Port: the serial port, the COM port, or on Linux the paired radio in the list (`bt://AA:BB:CC:DD:EE:FF`; NeoAPRS finds its serial channel, which is usually 2, itself).
   The radio's own Bluetooth is classic only. The B.B. Link adapter (an ESP32 that joins the radio's classic Bluetooth serial to Bluetooth LE, made for iPhones) speaks the BLE KISS service, so it can be reached as `ble://`; untested by us.
4. On the radio press **[F]** then **[LIST]** until the display shows KISS (D75; D74: **[F]** then **[TNC]**). Menu 505 data speed 1200 or 9600, menu 506 data band A or B, menu 508 TX delay (D75).

- While KISS is on, the radio takes no PC commands and sends no GPS or APRS output.
- Several COM ports can appear after pairing; only one works.
- Several D75 radios on one PC all report the same USB serial number: use `/dev/serial/by-path`.

## Mobilinkd TNC3 and TNC4

1. **USB:** connect it. Linux: a ttyACM device; Windows: a COM port. Blue LED: three short blips = USB.
2. **Bluetooth:** pair it ("Bluetooth" below); if a passkey is asked for, it is `123456`. Double blip = connected. One connection at a time: close the phone app.
   Linux: pick the paired TNC in **Port** (`bt://AA:BB:CC:DD:EE:FF`; its channel is usually 1). Windows: the TNC by its name, *Bluetooth: NAME*.
3. Radio type: *KISS TNC*. Speed: any, the default is fine.

The TNC4 guide describes Bluetooth serial as working, but one project calls the TNC4 BLE-only. If it does not show up among the paired devices as a serial device, or the `bt://` connection fails, use its Bluetooth LE mode (`ble://AA:BB:CC:DD:EE:FF`, see "Bluetooth LE" below) or USB. The TNC3 and TNC4 are the devices the BLE KISS service was made for: NeoAPRS uses the same service as the aprs.fi app does. The TNC3 and TNC4 have one address for both kinds of Bluetooth; use either, one at a time. **Status of LE: untested by us** (no hardware; it follows the Mobilinkd source and the specification).

## BTech UV-PRO, Vero VR-N76, Radioddity GA-5WB

One radio sold under these names (the GA-5WB too). It has a KISS TNC that is reached over Bluetooth. **Status: untested by us.** Users report it working over classic Bluetooth serial (SPP) with APRSdroid and with Linux software through an RFCOMM port; the radio also has Bluetooth LE. The specification of KISS over Bluetooth LE (see "Bluetooth LE" below) lists it among the devices that implement it, while a RadioMail developer wrote in 2024 that it then did classic Bluetooth only, so what your radio's firmware offers is settled by trying: if `bt://` fails, try `ble://AA:BB:CC:DD:EE:FF`. Please report what you find.

1. **KISS on:** Menu, General Settings, *KISS TNC*: switch it on and save (the UV-PRO's menu; the VR-N76's names may differ slightly).
2. **Pair:** on the radio Menu, *Pairing*, OK (it stays discoverable about two minutes); then pair it with the computer as in "Bluetooth" below. The device is named `UV-PRO` or `VR-N76`. If a code is asked for, try `0000` or `1234`.
3. **Disconnect the radio's own app** (the phone app) first. A Bluetooth serial link serves one program at a time; the vendors do not say so, it is the rule for the others.
4. **NeoAPRS:** Radio type *KISS TNC*, **Port**: the radio, `bt://AA:BB:CC:DD:EE:FF`. Reports give RFCOMM channel 1 (a user who bound it by hand says another number did not work); NeoAPRS uses the channel the radio lists ([which channel](#which-channel)), and the log (`neoaprs.log`) says which channel connected. If it is not the right one, write it: `bt://AA:BB:CC:DD:EE:FF/1` with *Other...*.
5. The radio shows a small telephone icon beside the power level when the link is up. A silent line is normal until it hears a packet.
6. Bluetooth LE: address the radio as `ble://AA:BB:CC:DD:EE:FF` (its address is in `bluetoothctl devices` or a scan, "Bluetooth LE" below). Nothing here has been tried with this radio's LE.

- On Linux a desktop that connects the radio as a headset (audio) can get in the way: one report fixes it with `Disable=Headset` in the `[General]` section of `/etc/bluetooth/input.conf`, then restarting Bluetooth. Unverified here.
- One report says that Direwolf received through the radio's KISS but did not transmit; another saw APRS messages arrive with a `(NOT AX.25)` mark. Whether NeoAPRS is affected is not known.
- The TX delay and similar KISS parameters are not documented by the vendors; NeoAPRS does not set them.

## PicoAPRS V4

DB1NTO's pocket APRS device (VHF, 0.5 or 1 W, GPS, a KISS TNC). **Status: untested by us;** this follows the manual of the V4 (November 2023, and later firmware). It offers its KISS TNC over USB-C, TCP, **Bluetooth Classic** and **Bluetooth LE**, as four choices in its menu; NeoAPRS uses the classic one (or USB-C, or KISS over TCP, or LE as `ble://`, which is untested). The manual does not give the RFCOMM channel.

1. **Mode:** device mode *TNC*, then choose *Bluetooth* (not *Bluetooth LE*). Bluetooth works only in TNC mode and switches on with it.
2. **Pair:** the PicoAPRS is visible for 4 minutes after TNC mode is switched on and then switches Bluetooth off to save power; the Bluetooth icon in its main menu switches it on again. Pair it with the computer as in "Bluetooth" below, in that time: it is named `PicoAPRS`, both sides show a PIN, and the **right-hand button (Confirm)** on the device confirms it.
3. **NeoAPRS:** Radio type *KISS TNC*, **Port**: `bt://AA:BB:CC:DD:EE:FF` as listed under its name. NeoAPRS uses the channel the device lists ([which channel](#which-channel)), and the log says which one connected (name it with `/1` if need be).
4. The Bluetooth LE mode needs no pairing and does not appear among the paired devices; it is reached as `ble://AA:BB:CC:DD:EE:FF` ("Bluetooth LE" below; the specification of KISS over LE lists the PicoAPRS V4, the manual does not say which service it uses). The USB-C port (a virtual COM port, 115200, ignored by the device) is the other way.

## NinoTNC

1. Connect USB. Set the mode on its DIP switches (or by KISS command; see the NinoTNC wiki).
2. Radio type: *KISS TNC*. **Speed: 57600.**
3. On Linux add the udev rules from the wiki, and see "Permissions on Linux".

## LoRa APRS boards

A LoRa APRS board is an ESP32 board with a LoRa chip (a LilyGO LoRa32 or T-Beam, a Heltec WiFi LoRa 32 and others) running a LoRa APRS firmware. It is a radio of the kind **LoRa**: add it with *Add radio* and one of three types, whose device is the board, a tracker or an iGate. **Status: not yet tried on a board;** every type is tested against the bytes each firmware's source says it writes. LoRa APRS is not the 1200 baud AFSK of the other radios here: a packet is the APRS text itself after a header of three bytes, on 433.775 MHz in Europe (SF12, 125 kHz, CR 4/5), heard only by LoRa APRS stations. The firmware takes the packet apart and gives the computer KISS (AX.25 frames it made of the text) or the text itself.

| type | the board | what is set on the board |
|---|---|---|
| Device on Wi-Fi (`lora-tcp`, the default) | the CA2RXU LoRa APRS iGate on WiFi or Ethernet: its TNC server on port 8001 | *TNC*: *Enable TNC server*, *Protocol* KISS |
| Device on USB or Bluetooth (`lora-serial`) | the CA2RXU Tracker's `_TNC` image over Bluetooth, the CA2RXU iGate's TNC on USB (`tnc.enableSerial`), DL9SAU's T-Beam tracker (KISS on USB and Bluetooth by default), esp32_loraprs | KISS; the port is the serial device, `bt://` or `ble://` |
| iGate on USB (RX only) (`lora-console`) | the CA2RXU iGate on USB with its TNC off, as it comes: it writes a line for each packet it hears, with its signal | nothing: this radio only receives, and nothing is ever written to it |

**On the CA2RXU iGate** (its page, or `igate_conf.json`):
- *Protocol* KISS (`tnc.kissProtocol`). Left at TNC2, the board is heard and nothing is sent on it: the radio status says "the board sends text lines: set it to KISS".
- *LoRa Tx* on (`lora.txActive`, off as it comes), or what NeoAPRS sends goes nowhere: the board says nothing back, so NeoAPRS cannot know.
- A callsign of its own (an SSID such as `-10`), or *Accept own frames* (`tnc.acceptOwn`): the board drops a frame from its own call.
- *APRS bridge* off (`tnc.aprsBridgeActive`): it would hand NeoAPRS the lines of APRS-IS as well, which NeoAPRS passes over, counted in the terminal.
- The eco mode off: the TNC and the web server stop in it.
- The TNC server has no password: keep it inside your network.

**The signal.** A packet from the CA2RXU iGate on the network shows its SNR and strength: after each packet NeoAPRS asks the board's own list of the packets it heard last (`/received-packets.json` on its web server; nothing else of the board is asked, never its configuration). A board without that list gives packets without the signal, with one line of the log. DL9SAU's tracker puts the signal in the path of each packet (an element such as `QA7L2`, taken off by NeoAPRS before the packet is kept); esp32_loraprs sends it in a KISS command after each frame; the iGate's log has it on each line. The CA2RXU Tracker and the iGate's KISS line on USB say none.

**The CA2RXU Tracker.** Boards without GPS take its `_TNC` images (`ttgo-lora32-v21_TNC`, `heltec_wifi_lora_32_V3_TNC` and others). On classic Bluetooth (`bt://`, Linux) it starts in TNC2 text; NeoAPRS writes it one KISS frame that changes nothing on the air and turns its answers to KISS. Over Bluetooth LE (`ble://`), set *KISS* (`bluetooth.useKISS`): its KISS service is the aprs.fi one. Its other service, a Nordic UART with the two characteristics the other way round, carries TNC2 text: it is heard, and nothing at all is written to it, since the Tracker sends whatever is written there as a packet.

**esp32_loraprs.** Its default air form is AX.25 without the header, which does not hear the text network the other boards use, and its text mode turns KISS off on its line. Over Bluetooth LE it asks for a passkey (`123456`): pair it with the system first. USB and TCP need a build of its own.

**The digipeater.** A LoRa radio's digipeater is a tick in the Repeating tab: ticked, it repeats as a fill-in does, what asks for WIDE1-1 or your call, at the slow pace of a shared channel, and never a frame too long for LoRa ([the manual](manual/repeating.md#the-digipeater)). A packet from another radio reaches it only through a gateway ([the manual](manual/repeating.md#gateways)). Our frames go by WIDE1-1 while the radio's path is at Default, which the network's iGates and the board's own digipeater (CA2RXU mode 1) repeat.

**The frequency and the modem settings** are the board's own, set on its page or in its menu: no firmware takes them from a program safely (the iGate's page replaces every setting at once and restarts the board), so NeoAPRS offers none.

**On USB:** whether opening the port restarts an ESP32 board is not known; NeoAPRS holds DTR and RTS low before it opens any port. A board on USB is never searched for: choose its port. The beacon goes out on a LoRa radio at most every 30 minutes; every timed send has a random pause of up to 5 minutes (30 seconds on FM), as a LoRa frame takes 2 to 4 s on the channel. A frame of more than 250 bytes, with more than 252 bytes of text, or of more than 256 bytes in KISS (the iGate clears its input past 255 bytes, its escapes counted) has its comment shortened, or is not sent.

## Sound card

For a radio on a sound-card interface (Digirig, AIOC, SignaLink, a USB dongle, a radio's USB audio): NeoAPRS carries Direwolf and runs it for you, on Windows and Linux. There is nothing to install.

1. Settings → Radio → Add radio: *Sound card, 1200* under Packet, VHF/UHF for an FM radio, or *Sound card, 300* under Packet, HF for classic APRS on an SSB radio on HF; then Add.
2. In its box: the Sound card (the interface's card is proposed), the Keying (RTS of a Digirig's serial port, the CM108 pin of an AIOC, or VOX; proposed from what is plugged in), the Transmit level and the Receive level. Where the sound card has levels of its own, the Transmit level is a slider for its playback level and the Receive level has a slider for its capture level; NeoAPRS puts what you set back on the card at every start.
3. Tune sends alternating tones for ten seconds, to set the deviation; Test keys the radio for a second. The Receive level shows the audio as it arrives, ten times a second while you look at it: a packet should reach the green.

- One sound card is one radio's: a card that another radio uses, a Mercury radio or another Sound card radio, is refused.
- On Linux with PipeWire or PulseAudio (`pactl` installed) the sound is two choices, from and to the radio, among the sound cards and the sound server's devices, also ones you made (a remap or null sink). A source of more than two channels is offered one channel at a time too. Such a device needs the server's ALSA plug-in (`libasound2-plugins` on Debian and Ubuntu, `pipewire-alsa` or `alsa-plugins-pulseaudio` on Fedora, `pipewire-alsa` or `alsa-plugins-pulse` on openSUSE, `alsa-plugins` or `pipewire-alsa` on Arch). The Mercury radio has the same two choices.
- **Never choose the Digirig's serial port as a serial TNC.** Opening it keys the transmitter through RTS. Its keying is the Sound card radio's.
- On Linux, keying by a CM108 pin (an AIOC, a dongle) needs your user to be allowed to write the chip's `/dev/hidraw` device, which a udev rule gives; without it the radio waits and says its keying could not be opened.
- A Mac has no Sound card types under Packet yet: run your own Direwolf there, as below.
- **Radio control (CAT)**: choose the radio's model and its CAT port in **Radio control**, and NeoAPRS reads the radio's frequency and mode through the rigctld it carries, and can key the radio by CAT (**By the radio's control**) or by RTS or DTR of the CAT port. For a station whose CAT port another program holds (flrig, with Winlink Express or VarAC beside it), choose **flrig** or **rigctld** there instead, and an **Address** if the program is not on this computer at its own port (flrig 12345, rigctld 4532); NeoAPRS then starts nothing and opens no serial port for it. Keyed by the control, Direwolf sends 400 ms of flags first instead of 300; if the control does not answer, the radio's frames wait and its line says so, and a key-up is asked for again until it is confirmed. The same works for a Mercury radio (below); the manual has it all ([radio control](manual/radio-control.md)).
- **On HF** (*Sound card, 300*): Direwolf's 300 baud modem, the tones 1600 and 1800 Hz with seven decoders 30 Hz apart, so that a station up to about 100 Hz off the dial is still decoded ([direwolf.md](direwolf.md#300-baud-on-hf)). The usual dial is 10.1476 MHz USB. A packet takes seconds there, so the radio is paced as a Mercury radio: the beacon every 30 minutes at the most often, a random pause of up to 5 minutes, a pause before each retry; its digipeater is a tick that repeats as a fill-in at that pace, it has no SmartBeaconing, and its frames go by WIDE1-1 while its path is at Default. A KISS TNC on an HF radio gets the same with the tick **On HF** in its box.

### Yaesu FTX-1

The FTX-1's USB cable is all it takes: the computer sees one hub with a sound card ("USB Audio Device"), two serial ports (a CP2105 chip) and one port more.

1. In NeoAPRS, Add radio: *Sound card, 1200 (VHF/UHF)*. Sound card: *USB Audio Device*. Keying: RTS on the second of the radio's two serial ports (on Linux the one whose name under /dev/serial/by-id ends in if01-port0).
2. On the radio, hold FUNC: RADIO SETTING → MODE FM → RPTT SELECT: *RTS* (it is OFF when the radio is new, and the radio then ignores the computer's keying). Leave MOD SOURCE on AUTO: keyed by RTS the radio sends the computer's audio, keyed by the microphone's PTT the microphone's, so voice works as before.
3. The levels are on the radio, under MODE FM: USB OUT LEVEL (what the computer hears) and USB MOD GAIN (what the radio sends), each 0 to 100, 50 when new.

- VOX instead of RTS: OPERATION SETTING → TX GNRL → VOX SELECT: *USB* (MIC when new), and Keying VOX in NeoAPRS. RTS is the more dependable.
- On Linux the sound card's own output volume may stand low (38 % on the first one tried): raise it with the **Transmit level** slider in the radio's box, which NeoAPRS puts back at every start.
- Tried on 17 November 2026 on 144.800 MHz FM: a beacon came back from two digipeaters within four seconds. More in [the tech note](https://neo.oh2gba.eu/yaesu-ftx-1.html).

### Yaesu FTDX101

The FTDX101's USB cable is all it takes: the computer sees a sound card ("USB AUDIO CODEC") and two serial ports, the first the Enhanced COM Port (CAT), the second the Standard COM Port (keying).

1. In NeoAPRS, Add radio: *Sound card* under Mercury (DATAC3). Sound card: *USB AUDIO CODEC*. Keying: RTS on the second of the radio's two serial ports (on Linux the one whose name under /dev/serial/by-id ends in if01-port0; on Windows the one Device Manager calls "Standard COM Port").
2. On the radio: RADIO SETTING → MODE PSK/DATA → RPTT SELECT: *RTS* (it is DAKY when the radio is new, and the radio then ignores the computer's keying; the other value is DTR). The item exists once per mode: change the one of the mode the radio is in; for USB or LSB it is under MODE SSB.

- VOX instead of RTS worked too. RTS is the more dependable. More in [the tech note](https://neo.oh2gba.eu/yaesu-ftdx101.html).
- Radio control, for the frequency on the radio's mark: *FTDX-101D* or *FTDX-101MP* under Yaesu, CAT port the first serial port (the Enhanced COM Port), Speed (default). The keying stays on RTS of the second port.

### Your own Direwolf

For a Direwolf you run yourself (on a Mac, on another machine, or with your own configuration):

1. Install. Linux: `sudo apt install direwolf`. Windows: download the release from github.com/wb2osz/direwolf and unpack it.
2. Write a file, direwolf.conf:

```
# Linux: card number from "arecord -l".  Windows: the device list is printed at the start; try ADEVICE USB
ADEVICE plughw:1,0
CHANNEL 0
MYCALL N0CALL
MODEM 1200
# PTT: pick one
PTT /dev/ttyUSB0 RTS      # Digirig Mobile; Windows: PTT COM5 RTS
#PTT CM108                # Digirig Lite, CM108 dongles (GPIO 3)
KISSPORT 8001
```

3. Start it: `direwolf -c direwolf.conf` (Windows: `direwolf.exe -c direwolf.conf`). It prints "Ready to accept KISS client application on port 8001".
4. NeoAPRS: Radio type *Direwolf*, Address `127.0.0.1`, Port `8001`. For a Direwolf of your own on HF, choose *Direwolf* under **Packet, HF**.
5. Direwolf on another machine (a Pi): enter its address as the Address. Port 8001 is open to the whole network: keep it inside your LAN.

- Channels, TX delay and the like are Direwolf's: see its User Guide.

## UZ7HO soundmodem (Windows)

1. In the soundmodem settings choose the sound card and the PTT as for any modem, and switch on its KISS server.
2. NeoAPRS: *Direwolf*, Address `127.0.0.1`, Port as in the soundmodem's setting. Reports say 8100 (unverified; the AGW port is 8000, do not use it). If NeoAPRS does not connect, check that the KISS port is on and the AGW port is not the same number.
3. QtSoundModem works the same way.

## Mercury modem

NeoAPRS can send and receive its normal APRS packets over HF with the [Mercury](https://github.com/Rhizomatica/mercury) modem of Rhizomatica (GPL-3), a software modem for a radio with a sound card, most often an SSB radio on shortwave (it works through any radio's audio, on any band: an SSB radio on 6 m or 2 m, an FM radio too): a sound-card interface (DigiRig, SignaLink, a CM108 dongle) or a radio's own USB audio (IC-7300, FT-710 and the like). Only stations that use the same modem, on the same frequency, can hear you. It is not the 300 baud HF APRS network, which is a different signal on a different frequency, and nobody had sent APRS over Mercury before NeoAPRS: the frequencies below are proposals until they are confirmed on the air, and a word to Rhizomatica's hermes-general list before a group settles on one is the courteous thing. **Status: tried on one computer against the Mercury program and its simulators, and on the air once, with Mercury 1.9.21: two stations 40.8 km apart on 6 m, 4 November 2026 ([the first test](https://neo.oh2gba.eu/first-test.html)), and on 40 m in an air test of 29 November 2026. Mercury 1.9.27, which this version carries, has not been on the air yet, and 20 m has not been tried on the air.**

**Getting Mercury.** Nothing to get: NeoAPRS carries Mercury 1.9.27 inside its own release files, the AppImage, the .deb (amd64 and arm64), the macOS app and the Windows installer, one pinned version that NeoAPRS's release workflow builds from Rhizomatica's source for Linux (with its own ALSA library and configuration beside it, so that the machine needs no sound library installed), for macOS (CoreAudio, for macOS 14 and newer) and for Windows (cross-compiled, one program that needs nothing installed), with Mercury's licence (GPL-3) beside the program. The Mercury that runs is the one NeoAPRS's tests and simulators ran against; a new Mercury comes with a new NeoAPRS and never from the operator's computer, and NeoAPRS installs, fetches and changes nothing on the system for it. A copy installed from the wheel of an older release (`pip`, `uv tool`, the install line of releases before 0.16) carries no Mercury: the radio's status line says so, and one of the four installs above is the way. On a Mac the radio's sound card counts as a microphone: macOS asks once whether NeoAPRS may use it. On Linux Mercury reaches the sound card through ALSA (the `plughw:` devices it lists), so the desktop's sound server must not be using the radio's sound card. NeoAPRS starts Mercury when the radio type is chosen and at every start, restarts it when it dies, and stops it with itself. Two NeoAPRS on one computer each start their own.

**Who can reach Mercury.** Mercury listens on TCP ports for its KISS and control lines and has no password of its own, so whoever could reach those ports could key the transmitter past everything NeoAPRS checks. The Mercury NeoAPRS ships is built to listen on this computer only (the loopback), on Linux, macOS and Windows alike: NeoAPRS builds it from Rhizomatica's source with a change that binds every port it opens to 127.0.0.1 (`packaging/mercury/loopback.patch`), so nothing on the network can reach it, and nothing has to be set in a firewall or anywhere else. A Mercury of the operator's own (the type *Your own program*, or `--hf-port` for one run) is the operator's to keep to the same; a program that NeoAPRS started and finds listening on any other address is ended and not run again.

**A Mercury of your own.** A Mercury you start yourself holds the radio's keying port and listens on Mercury's ports, 8100 and 8300, on every address. NeoAPRS then starts no second one beside it: the radio says *Another program is already using the modem's ports*, and nothing is sent to that program, since NeoAPRS did not start it. To work through your own Mercury, give the radio the type *Your own program* under Mercury (DATAC3), with its **Address** (`127.0.0.1` for this computer) and its KISS **Port** (8100; the control port must be the one 200 above). NeoAPRS then treats it as any Mercury radio (the pace, the frame of 123 bytes, the busy hold through its control port, PSK Reporter), says *Not connected* while it does not answer, and leaves the sound card, the keying and the level to it. Both ends must run DATAC3. On Windows NeoAPRS tells its own Mercury from another program by the process that owns the port.

**Set-up.** In the Radio group of the Settings tab, **Add radio**: *Sound card* under Mercury (DATAC3), then **Add** (the type *Dummy Mercury radio* is for trying it with no radio: below). That is all for most stations: NeoAPRS chooses the radio's **Sound card** (the one USB sound card that records and plays, else the system's default device) and how the radio is keyed (**Keying**: RTS of the one USB serial port of a radio or an interface when the sound card is a USB one, as a DigiRig or an IC-7300 with its USB cable is keyed, else VOX) and keeps both as the settings. Both can be changed: the sound card from the list Mercury gives, the keying as VOX, a CM108 sound chip, or the RTS or DTR line of one of the serial ports listed. The mode (DATAC3) is fixed so that every NeoAPRS station can hear every other. With several radios on, a message goes out on the radio that heard the station in the last six hours, Packet or LoRa before Mercury, and the iGate gates what every radio hears. **Never choose the DigiRig's serial port as a serial TNC**: opening it keys the transmitter. Two buttons try the set-up with no station on the other end: **Test**, beside Keying, keys the radio for a second (with next to no audio on a keying line, with the tuning tone on VOX, which keys on audio), so you see it go to transmit and come back; **Tune** keys it through the same keying and sends a steady 1000 Hz tone (Mercury's own TUNE command) through the sound card for ten seconds, or until pressed again, so that an antenna tuner finds its match, the drive is set with the radio's ALC still, and the right sound device is told from the others by the tone on the monitor and the meter. Both are off while RX only is ticked and while Mercury is not running.

**Trying it with no radio.** The radio type *Dummy Mercury radio* (**Add radio**, as above) makes up six fixed stations hundreds of kilometres away (Turku, Kuopio, Oulu, Stockholm, Hamburg, Warsaw; calls on the Q prefix, which is nobody's), beaconing every half hour to an hour with the HF pause, the first within two minutes; the nearest answers a message with an ack after a frame's time each way and a reply. Nothing is keyed and nothing goes on the air; your own frames are played through the computer's speakers as Mercury's real audio (the bundled Mercury: its transmit audio is handed to the system's player, `pw-play`, `paplay` or `aplay`, which Linux has and a Mac has only when one was installed; on Windows, which has no named pipes for Mercury's audio, nothing is played and the Dummy Mercury radio runs without the sound), so you hear what the modem sounds like ([radio.md](manual/radio.md#the-dummy-mercury-radio)).

**Where to find each other.** A Mercury radio's box shows the suggested frequencies of the project page (<https://neo.oh2gba.eu/frequencies.json>), updated when the box is opened, so a move reaches every copy without a new release; until that has answered, it shows the list it got last or, the first time, the five built in for 80 m, 40 m, 20 m, 10 m and 6 m. They are suggestions, not read from the radio: tune the radio to one, upper sideband (USB). These are dial frequencies; the signal sits 1.2 to 1.8 kHz above them.

| Band | Dial (USB) |
|---|---|
| 80 m | 3.5850 MHz |
| 40 m | 7.0410 MHz |
| 20 m | 14.1070 MHz |
| 10 m | 28.1850 MHz |
| 6 m | 50.6200 MHz |

10.1476 MHz USB is classic APRS at 300 baud, another signal: a radio of the type *Sound card, 300 (HF)* is for it ([Sound card](#sound-card)).

**The rules to keep**

- **Stay in the right part of the band.** These frequencies follow the IARU Region 1 band plan. The signal is about 500 Hz wide: on 40 m and 20 m it belongs in the digital segments of 2700 Hz (7050-7060 kHz, 14101-14112 kHz); on 80 m it belongs in 3580-3590 kHz and on 10 m in 28070-28190 kHz, both for signals of 500 Hz at most, so measure the signal's width on a spectrum display before settling on 80 m or 10 m. Outside Region 1, use your own band plan.
- **Listen first.** NeoAPRS holds its frames while a signal as wide as a frame is on the channel, which is no substitute for a look at the waterfall. A signal narrower than about 450 Hz (RTTY, PSK31, FT8) is not seen, and a station on one of those can be talked over. A Mercury you run yourself (*Your own program*, or `--hf-port`) uses Mercury's own detector: it wants the radio's normal SSB filter (1.8 kHz or wider), and a step in the band noise holds the frames for up to 12 seconds.
- **Use little power.** The signal is continuous, like a carrier. Set the drive so the radio's ALC does not move, turn off speech processing and noise reduction, and run far below the radio's rated power.
- **Your call sign.** Every packet carries it. Make sure the call in Settings is your own.
- **Only to other amateurs.** NeoAPRS's iGate passes what your radio hears on to APRS-IS. Nothing from the internet is sent to the radio.

**How it behaves**

- A packet keys the radio for 3.8 seconds, and the radio carries 123 bytes of it. A message that would not fit is refused with the reason; a beacon's comment, a status or an object's comment is cut at its end to fit with the path.
- With VOX keying the modem plays a steady tone of 150 ms just ahead of every frame, so that the radio is already transmitting when the frame itself begins.
- Keyed by the radio's control, Mercury keys nothing itself and waits 300 ms instead of 10 before the frame's audio (its `tx_delay_ms`), so that the CAT command and the radio's relay come first; NeoAPRS keys on Mercury's `PTT ON` and lets go on `PTT OFF`. The frame is then 4.1 s on the air ([mercury.md](mercury.md)).
- The beacon is the station's one Beacon choice in the My station tab, for every radio; on a Mercury radio it is 30 minutes at the least (a shorter one is raised there, with a line in the log) while a packet radio on VHF or UHF keeps the interval chosen. Every timed send (the beacon, the status, the repeats of objects and bulletins) waits a random pause, up to five minutes on a Mercury radio and 30 seconds on a packet radio on VHF or UHF, so that fixed stations do not key up together. Over HF it is a timed beacon: no SmartBeaconing; a moving station's HF beacon says where it is now and sends nothing without a fresh fix. A message and its acknowledgement take the channel for about 10 seconds; the acknowledgement comes back well inside the first wait of 32 seconds, so the retries are the usual ones.
- Every frame of ours goes by the radio's own **Path** in its box, `WIDE1-1` at Default: one hop by a Mercury fill-in digipeater, for stations on the frequency that cannot hear each other. Choose Direct only where everyone hears everyone. The radio's digipeater is a tick, off until you tick it, which repeats as a fill-in: a repeat there waits a random pause and stays unsent when another station's copy is heard first, so that two digipeaters do not send at once ([the manual](manual/repeating.md#the-digipeater)). A packet reaches HF from another radio of the station only through its gateway, when the packet's path names the station's call: every message and ack, and at most two other packets in any five minutes ([the manual](manual/repeating.md#gateways)); a message or an ack of ours goes back through the gateway its station came by. To cross another station's gateway from HF, put that station's call in the Mercury radio's path.
- On 40 m and 20 m, distant stations are usually heard 1000 to 2000 km away and not nearby. An iGate that hears you puts you on aprs.fi.
- The radio status says what Mercury does and nothing of the plumbing: the mode, listening, transmitting, channel busy, tuning or keyed, the signal-to-noise ratio of the latest frame, and the last packet. When Mercury has stopped, or this installation carries none (a wheel install), the status says so; a keying port Mercury cannot open (`Cannot open COM10 (Windows error 5)`, then `Radio init failed`) is *Keying port in use by another program* (error 5) or *Keying port not found* (error 2): the run, which would otherwise hang, is ended and tried again every half minute while the radio is on, and a radio whose Mercury does not run sends nothing and is not shown connected; a sound card Mercury cannot open (it runs on deaf and mute, saying `[ERR] [audio-play] error in audio->open()`) ends it with the status "Sound card could not be opened: choose another", and it is tried again after a while; the log has Mercury's own lines and the ports it was started on. Mercury's configuration is written by NeoAPRS at every start into `mercury.ini` in the radio's folder of the data folder (`radios/<id>`, its number); the busy detector is switched on there.
- Two Mercury instances on one computer over a loopback audio path carry NeoAPRS's packets between two daemons (`scripts/mercury-bench`, a developer's bench with no radio); that is how the program side was tried: a beacon crossed in 3.8 seconds, a message was acknowledged in about 10 seconds and the longest message too, a 140-byte frame given to Mercury came out as 123 bytes, and two frames keyed at the same moment were both lost. A simulated HF net (`scripts/mercury-sim`: five real Mercury instances and five daemons on one channel with noise, fading and collisions) carries every beacon to every station in 3.8 seconds, acks a message in about 10, loses both frames of two stations keyed at the same moment and carries the message between them afterwards, acks a message again when the first ack was lost and keeps it once, keeps a station whose Mercury died off the air until it is back (3 seconds after the program returns), goes on with a message after its daemon was restarted, decodes every frame down to 3 dB of signal-to-noise on a steady channel and four of five at 0 dB on a poor fading one, and gates to the APRS-IS through one of the stations; the same run passes against the installed .deb in a bare Debian 12 without a sound library. Where every number comes from and what was measured: [`docs/mercury.md`](mercury.md).

## Yaesu FTM, receive only

For a Yaesu FTM, or a TNC without KISS left in its own monitor mode. Plug in the radio's data cable or the TNC's serial cable, pick *Yaesu FTM, receive only* and see what the radio hears on the map; with Send what I hear on, the station gates what it hears to APRS-IS. NeoAPRS reads the text the device prints of each packet it hears and writes nothing to it, not even a carriage return: the box has no Path, no Digipeater and no beacon tick, and while it is the only radio on, nothing is sent. The text of a TAPR TNC-2, a Kantronics, a PK-232 and a Yaesu FTM is read in every form they print (one line or two, a time stamp, `<UI>`, `cmd:`), and a TNC whose serial line is 7 bits with parity is recognised by itself.

What to set once, at the device (the TNC keeps it over a power cycle):

| Device | Set | Why |
|---|---|---|
| Yaesu FTM-100/300/400/500 | Setup → DATA → COM PORT SETTING: OUTPUT PACKET, SPEED 9600; APRS modem on | the radio prints what it hears on its data port |
| TAPR TNC-2 and clones | `MALL OFF` | with MALL ON a connected frame between two other stations prints like a UI frame and would be gated |
| | for letters outside ASCII: `AWLEN 8`, `PARITY 0`, `RESTART` | the factory line is 7 bits with parity |
| Kantronics KPC-3, KPC-3+ | `INTFACE TERMINAL`, `MXMIT OFF`, `MALL OFF` | MXMIT ON prints the TNC's own beacons and digipeats as if heard |
| AEA PK-232 | `MONITOR 1` | only unconnected frames |
| Kenwood TM-D700, TH-D7 (packet mode) | `MALL OFF` | as for the TNC-2 |

Leave the rest at its defaults: MONITOR ON, MRPT ON, MHEADER ON, MCOM OFF, MNONAX25 OFF, PID OFF, MPROTO OFF, FILTER OFF, the Kantronics' 8BITCONV ON, TRACE OFF. With MRPT OFF the path is lost. FILTER ON and MFILTER `$80` take out bytes that Mic-E positions are made of.

What text cannot carry: a CR or LF inside a packet ends its line there, so the rest of that packet is lost; a 7-bit line loses the letters outside ASCII (Mic-E positions come through); a TNC's own transmissions (Kantronics MXMIT ON) count as heard.

## Kantronics KPC-3+

1. Connect RS-232 (the KPC-3XE has USB).
2. Radio type: *Kantronics KPC-3+*, speed: the speed of the terminal port.
3. NeoAPRS sends `INTFACE KISS` and `RESET`. The TNC stays in KISS across power cycles. A user reports that the host baud seemed to change after the RESET; if the TNC goes silent, set the baud again. Unverified.

KISS exit is `C0 FF C0`, or a hard reset.

## Bluetooth

NeoAPRS uses two kinds of Bluetooth. **Classic Bluetooth serial** (the Serial Port Profile, SPP/RFCOMM, `bt://`, Linux and Windows) is for the Kenwood TH-D74/D75, the Mobilinkd TNC3, a TM-D700 with a Bluetooth serial module. **Bluetooth LE** (`ble://`, "Bluetooth LE" at the end of this section) is for the devices that carry KISS over it: the Mobilinkd TNC3/TNC4, the LoRa APRS Tracker and the others the specification lists.

**Linux**

1. Pair the radio once with the system. **KDE Plasma:** System Settings, Bluetooth (or the Bluetooth icon in the tray), *Add New Device*, choose the radio, *Pair*; GNOME: Settings, Bluetooth. Or in a terminal, with the radio in pairing mode:

   ```
   bluetoothctl
     power on
     agent on
     scan on                      # note the radio's address
     pair AA:BB:CC:DD:EE:FF       # TH-D75: confirm on the radio within 30 s
     trust AA:BB:CC:DD:EE:FF
     quit
   ```

2. In NeoAPRS, **Settings** tab, **Radio** group, **Port**: choose the radio, listed by its name as `bt://AA:BB:CC:DD:EE:FF` (Refresh if it is new). The setup guide's radio step lists it too.

The list is the system's own (BlueZ, which KDE's Bluedevil and the other desktops use), so a radio paired in any of them appears. NeoAPRS opens the Bluetooth link itself: no `rfcomm bind`, no root, no dialout group. The serial channel is read from the radio when the port is opened ([which channel](#which-channel)). To name it, write it after the address, `bt://AA:BB:CC:DD:EE:FF/2`, with *Other...* in the list. The link is made when NeoAPRS opens the port and drops when the radio sleeps or goes out of range; NeoAPRS opens it again. The list holds the paired devices that have a serial port (a device the system has not yet looked into is listed too). It is read from BlueZ's records and no device is connected to for it. The search for the radio does not look at Bluetooth devices: a `bt://` port is used only when it is chosen. A radio keeps one connection at a time: close the phone app or the other program first. If the open fails with "Connection refused", the channel is wrong (name it); "Host is down" or "no answer" means the radio is off or out of range or its Bluetooth is off.

The older way still works as a fallback, when a program of the system has to share the link or your Python has no Bluetooth sockets: `sudo rfcomm bind /dev/rfcomm0 AA:BB:CC:DD:EE:FF 2` (the last number is the channel; `sdptool browse AA:BB:CC:DD:EE:FF` lists them), then the port is `/dev/rfcomm0`. `rfcomm` is deprecated in BlueZ but still works.

**Windows**

1. Settings, Bluetooth & devices, add the radio or TNC and pair it. An older PC may ask for the PIN `0000` (some trackers use `1234`).
2. In NeoAPRS, **Port**: choose the device by its name, *Bluetooth: NAME* (Refresh if it is new). NeoAPRS connects to it directly, on the channel the device lists, as on Linux ([which channel](#which-channel)), and the two COM ports Windows made for it are not offered beside it. A device without a COM port of its own has no serial port and is not listed.
3. A radio already set to the device's *Outgoing* COM port keeps working. The port is called connected while Windows says the device is there on it (its DSR and CD lines) or bytes come in; it is given up when the lines read off for 30 seconds with no byte. The *Incoming* port reaches no device and is not offered.

The status line says *Another program has the port* (close it), *The device does not answer* (switched off, asleep or out of range), *The device is not paired with this computer* or *The device refused the connection* (a phone app or another program has its serial port); the log keeps Windows' own error number. A KISS device that sends text instead (a tracker set to monitor text, GPS sentences or KISS written as hex) is connected and says *The device sends text, not KISS: set it to KISS*: set its Bluetooth output to KISS (on the Venus X1C5 trackers: *KISS Hex*).

**macOS:** pair the radio in System Settings, Bluetooth; the serial port is the `/dev/cu.*` one named after it.

### Which channel

A Bluetooth radio lists its serial channels, and NeoAPRS uses the channel the radio lists and no other (the TH-D74/D75 list 2, the Mobilinkd 1). Another channel may be the radio's hands-free service, so it is never tried in its place. Only a radio that answers with an empty list is tried on channels 1 to 3 in turn.

When the list cannot be read (the radio is off, asleep or out of range) or the channel refuses, the port is not opened, and NeoAPRS tries again later, as for a link that dropped. A channel you name after the address is used as it is.

The log says which channel connected and how it was found (`connected on RFCOMM channel 2 (from the service directory)`). A link that is lost says how: `the other end closed the link`, or `the link was reset or failed:` with the system's words, then how long it was open, when the last byte came and how many came in.

### Bluetooth LE

A Bluetooth LE device offers a *GATT service*, and a KISS TNC has one with two *characteristics*: NeoAPRS writes KISS bytes to one and is notified of KISS bytes on the other, as a serial line. The service the radios and TNCs of this guide use is the **BLE KISS service** of the aprs.fi apps and the Mobilinkd TNC3 and TNC4: service `00000001-ba2a-46c9-ae49-01b0961f68bb`, the TNC takes writes on `00000002-...` and notifies on `00000003-...` (the specification of KISS over BLE, hessu/aprs-specs, lists the Mobilinkd TNC3 and TNC4, the PicoAPRS V4, the RPC Electronics ESP32-APRS tracker, the CA2RXU LoRa APRS Tracker, the B.B. Link adapter for the Kenwood TH-D74/D75, the UV-PRO/VR-N76/GA-5WB and a do-it-yourself ESP32 adapter). NeoAPRS also knows the **Nordic UART Service** (`6e400001-b5a3-f393-e0a9-e50e24dcca9e`, write `6e400002-...`, notify `6e400003-...`), which homebrew BLE-to-serial TNCs use; no device of this guide does for KISS (the LoRa APRS Tracker's Nordic UART Service carries TNC2 text lines, which NeoAPRS hears and sends nothing on; its two characteristics are the other way round, and NeoAPRS takes each by what it can do).

1. **The library.** The BLE library (bleak) is not part of the base install: `pip install 'neoaprs[ble]'`, or `uv tool install 'neoaprs[ble]'` for an install made with uv. Without it a `ble://` port does not open and says so. Every download has it: the deb, the AppImage, the macOS app and the Windows installer.
2. **Linux** needs BlueZ running (`bluetoothd`, `systemctl status bluetooth`) and a Bluetooth adapter that does LE. NeoAPRS talks to BlueZ over the system's D-Bus as any user: BlueZ's own D-Bus policy lets every user do that, so no root and no `bluetooth` group (an old distribution's policy may differ; then add the user to the `bluetooth` group). **Windows 10/11** and **macOS** use the system's own Bluetooth LE, and macOS asks once whether the program may use Bluetooth.
3. **Switch the device on, put it in LE mode and close the phone app.** A BLE device is connected to one program at a time and stops advertising meanwhile; a device that is connected to a phone cannot be found.
4. **Find its address.** Linux: `bluetoothctl`, `scan le`, and note the address of the device by its name (the Mobilinkd TNC3 advertises itself as `TNC3`; the LoRa APRS Tracker as `LoRaTracker` unless renamed). **macOS** does not give the address: the system gives the device an identifier like `6E6C9C1A-0E5D-4A3B-9D6C-0123456789AB`, which is the address of the port there. A device that asks for a PIN is paired once with the system first (`pair AA:BB:CC:DD:EE:FF` in `bluetoothctl`; the Mobilinkd's is `123456`).
5. **In NeoAPRS**, **Settings** tab, **Radio** group: Radio type *KISS TNC*, **Port**, *Other...*, and type `ble://AA:BB:CC:DD:EE:FF`. Or for one run: `neoaprs --port ble://AA:BB:CC:DD:EE:FF`. A Bluetooth LE device is not listed in the Port choice (finding one takes a scan of several seconds), and the search for the radio does not look for them.

The port is opened by finding the device by its address (up to 10 s), connecting, looking at its services and using the first of the Mobilinkd/aprs.fi service and the Nordic UART Service that it has; the log (`neoaprs.log`) says which: `connected, using the BLE KISS service ... (none was named)`. To use one only, or another service, write it after the address: `ble://AA:BB:CC:DD:EE:FF/nus`, `ble://AA:BB:CC:DD:EE:FF/mobilinkd`, or the UUID of a GATT service (`ble://AA:BB:CC:DD:EE:FF/ffe0`, as an HM-10 module has: the characteristic that can be written and the one that notifies are then found by what they can do). Bytes are written without a response where the characteristic allows it, in pieces of what the link takes (20 bytes at least). A device that goes out of range, is switched off or is taken by a phone is a line that dropped, and NeoAPRS opens it again after 5, 10, 20, 30 seconds. Failures say what bleak said, or "the device does not answer (is it switched on, in range and not connected to a phone?)".

Not every radio's Bluetooth LE is KISS. The BTech UV-PRO family also has a Bluetooth LE protocol of the vendor for the radio's own app and for settings; NeoAPRS speaks none of it, only KISS (a UV-PRO needs its KISS TNC switched on). **Status: untested by us.** There was no Bluetooth LE hardware at hand, so the port is tested with a fake device that behaves as the specification says (the profile search, notifications, writes in pieces, a lost link), and the services above are read from the sources listed below.

## A GPS receiver

A moving station ([the My station tab](manual/beacon.md#mobile-operation)) takes its position from a GPS. It is not a radio and is not connected the way a radio is.

1. **gpsd.** On Linux the GPS service gpsd reads a USB or serial receiver and serves its fixes on TCP port 2947. In the My station tab choose **Position**, **A GPS via gpsd**; the **gpsd address** is `127.0.0.1:2947` for a gpsd on this computer, or the address of the one on another computer.
2. **A receiver on a serial port.** Any receiver that sends NMEA sentences (a u-blox USB stick, a GPS puck) can be read directly: **Position**, **A GPS on a serial port**, then the **GPS port** from the list (Refresh after plugging it in, *Other...* for a typed path or `socket://host:port` of a receiver behind a TCP serial server) and the **GPS speed**: 4800 is the speed of NMEA itself, and many USB receivers speak 9600. A wrong speed shows as no fix.
3. **Keep it apart from the radio.** One device cannot be both: the GPS has a port of its own. With the radio on `/dev/ttyUSB0` the GPS may be `/dev/ttyUSB1`; naming the radio's port in the Settings tab keeps the search for the radio from listening to the GPS ([Not working?](#not-working), item 5).

The beacon status at the top of the My station tab says whether the receiver is connected and has a fix. With no fix nothing is sent, and never the position you gave for a fixed station.

## Permissions on Linux

- **dialout:** `sudo usermod -aG dialout $USER`, then log out and in. (Arch: group `uucp`.) Without it the port opens with "permission denied".
- **brltty** takes some USB serial chips (CP210x, FTDI) as a braille display, and the port vanishes a moment after plugging in. Remove it: `sudo apt remove brltty`, or `sudo systemctl mask brltty-udev.service`.
- **ModemManager** probes new serial ports with AT commands, which a TNC answers badly, and holds the port. Either `sudo systemctl disable --now ModemManager`, or tell it to leave your device alone with a udev rule (idVendor and idProduct from `lsusb`):

```
# /etc/udev/rules.d/99-tnc.rules
SUBSYSTEM=="tty", ATTRS{idVendor}=="10c4", ATTRS{idProduct}=="ea60", ENV{ID_MM_DEVICE_IGNORE}="1"
```

Then `sudo udevadm control --reload` and plug the device in again.

## Not working?

1. **Settings tab, Radio group:** the state at the top. *connecting* or *waiting*: the port cannot be opened (wrong port, permissions, another program holds it). *connected* with no packets: normal for a KISS TNC until it hears something. *silent*: the line is open but the radio says nothing; check the cable, the baud and that the radio is on.
2. **Log:** `neoaprs.log` in the data folder; start with `--debug` for more. It names the port, the entry sequence sent and what came back.
3. **Wrong baud or port:** garbage or nothing. The TH-D75 and Mobilinkd ignore the baud on USB and Bluetooth; the NinoTNC needs 57600; Kenwood serial 9600.
4. **TH-D74/D75, Mobilinkd, NinoTNC:** NeoAPRS cannot check that they are there. KISS must be on at the radio, and a radio that was switched off must have KISS switched on again.
5. **Port search finds the wrong device:** name the port in the Settings tab, Radio group, or keep the search away from that device: `neoaprs db set serial/skip /dev/ttyUSB2`.
6. **A port is not searched:** the search leaves out development boards, because opening their USB console resets the chip (an ESP32 on a USB Serial/JTAG port restarts at every open): Espressif (303a), Arduino (2341, 2a03), Raspberry Pi Pico (2e8a), Adafruit (239a), Teensy (16c0:0483), SEGGER J-Link (1366) and ST-Link (0483:3744, 3748, 374b, 374d, 374e, 374f, 3752, 3753). The log says `skipping /dev/ttyACM0: an ESP32 development board (USB 303a:1001)`, and `neoaprs doctor` marks the port. USB-serial cables and the TNCs' own ports (FTDI, Silicon Labs, WCH, Prolific, the Mobilinkd's ST 0483:5740, Kenwood radios) are searched. A TNC built on one of these boards works when you choose its port by name (**Port** in the Settings tab, or `--port`): a named port is never left out.
7. **Nothing transmitted:** the call must be set (not `N0CALL`); see the manual.

## Sources

- [PicoAPRS V4 manual (WiMo)](https://www.wimo.com/media/akeneo_connector/media_files/P/i/PicoAPRS_V4_User_Manual_May2024_9d06.pdf)
- [VR-N76 (UV-PRO) KISS-TNC under Linux (hamradiotech.de)](https://www.hamradiotech.de/posts/2025-09-11-VR-N76-KISS-TNC/), [btkiss](https://github.com/8ff/btkiss), [VR-N76 with APRSdroid (hamradio.my)](https://hamradio.my/setting-up-bluetooth-kiss-tnc-on-verotelecom-vgc-vr-n76-with-aprsdroid/)
- [Kenwood TH-D75 manual, chapters 12, 15, 18](https://kasc.kenwood.com/files/prod/3692/5/THD75E_User_manuals_English.pdf)
- [Kenwood TM-D710GA/GE manual](https://kasc.kenwood.com/files/prod/2681/5/TM-D710GE_GA_Instruction_Manual_CD-ROM_V1.01.pdf)
- [Kenwood TM-D700 APRS/packet manual](https://www.repeater-builder.com/kenwood/pdfs/tm-d700a-aprs-packet-manual.pdf)
- [tmd710_tncsetup](https://github.com/fmarier/tmd710_tncsetup)
- [TH-D74 on Linux (habets.se)](https://blog.habets.se/2020/06/Amateur-packet-radio-walkthrough.html), [K1CHN](https://www.k1chn.com/posts/winlink-on-the-th-d74-with-raspberry-pi/)
- [kiss-tnc-bridge](https://github.com/kotfu/kiss-tnc-bridge)
- [Specification of KISS over BLE (hessu/aprs-specs, BLE-KISS-API.md)](https://github.com/hessu/aprs-specs/blob/master/BLE-KISS-API.md), [KISS over TCP with DNS-SD](https://github.com/hessu/aprs-specs/blob/master/TCP-KISS-DNS-SD.md)
- Mobilinkd's BLE service in its own code: [iosTncConfig, UUIDKey.swift](https://github.com/mobilinkd/iosTncConfig/blob/master/Mobilinkd%20TNC%20Config/UUIDKey.swift), [BLEConfig, BluetoothService.kt](https://github.com/mobilinkd/BLEConfig/blob/master/app/src/main/java/com/mobilinkd/bleconfig/BluetoothService.kt), [tnc3-firmware](https://github.com/mobilinkd/tnc3-firmware)
- [B.B. Link, the BLE adapter for the Kenwood TH-D74/D75](https://github.com/islandmagic/bb-link), [kiss-ble-uart-tnc](https://github.com/tomasgeci/kiss-ble-uart-tnc)
- [LoRa APRS iGate (CA2RXU): tnc_utils.cpp, configuration.cpp, data_embed/index.html](https://github.com/richonguzman/LoRa_APRS_iGate), [LoRa APRS Tracker (CA2RXU): ble_utils.cpp, kiss_utils.cpp, configuration.cpp](https://github.com/richonguzman/LoRa_APRS_Tracker)
- [DL9SAU's T-Beam tracker: TTGO_T-Beam_LoRa_APRS.ino](https://github.com/dl9sau/TTGO-T-Beam-LoRa-APRS), [esp32_loraprs: config.h, loraprs_service.cpp, kiss_processor.cpp](https://github.com/sh123/esp32_loraprs)
- [benlink, a library for the vendor's own Bluetooth protocol of the UV-PRO family](https://pypi.org/project/benlink/)
- [bleak, the Bluetooth LE library](https://github.com/hbldh/bleak), [BlueZ D-Bus policy](https://github.com/bluez/bluez/blob/master/src/bluetooth.conf)
- [Mobilinkd TNC4 guide](https://mobilinkd.s3.amazonaws.com/TNC4/MobilinkdTNC4.pdf), [TNC3 guide](https://mobilinkd.s3.amazonaws.com/TNC3/MobilinkdTNC3.pdf)
- [NinoTNC wiki](https://wiki.oarc.uk/packet:ninotnc)
- [Direwolf](https://github.com/wb2osz/direwolf), [Direwolf User Guide](https://packet-radio.net/wp-content/uploads/2018/10/Direwolf-User-Guide.pdf)
- [Mercury (Rhizomatica)](https://github.com/Rhizomatica/mercury) with its TNC document (the broadcast port) and its MODES document (the modes and their frames), [IARU Region 1 HF band plan](https://www.irts.ie/dnloads/IARU-R1-Bandplan-HF-2020.pdf)
- [Soundmodem ports (Digirig forum)](https://forum.digirig.net/t/soundmodem-and-pinpoint-aprs-with-digirig-will-not-tx-aprs-packets/2340), [QtSoundModem](https://wiki.oarc.uk/packet:qtsoundmodem)
- [G7JJF TNC init strings](https://g7jjf.com/tncsetup.htm), [Kantronics KPC-3+ KISS](https://manualzz.com/doc/o/22vn6v/kantronics-kpc%E2%80%933-plus-user-manual-kiss-mode)
- [Icom ID-5200A](https://www.icomjapan.com/lineup/products/ID-5200A/), [D-PRS](https://www.aprs-is.net/dprs.aspx)
- [Yaesu receive-only gateway (ygate)](https://github.com/craigerl/ygate)
- Yaesu FTM-400DR/DE Operating Manual, "Setting the COM port"; TNC Commands v1.1.7a (TAPR TNC-2, compiled by G1DIL); Kantronics KPC-3 Plus User's Guide v8.2; AEA PK-232 Operating Manual Rev G
