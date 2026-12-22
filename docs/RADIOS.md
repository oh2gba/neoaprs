# Radios and TNCs

**Settings** tab, **Radio** group, **Add radio** lists the types under five headings: **Packet, VHF/UHF**, **Packet, HF**, **Mercury (DATAC3)**, **LoRa**, **Without a radio**. Choose the **Radio type**, then by type: **Port** and **Speed** (serial); **Sound card** and **Keying** (sound card); **Address** and **Port** (a program or board on the network). On Linux an empty **Port** means NeoAPRS searches the USB serial ports; on Windows pick the COM port from the list. **Find my radio** (Settings tab and setup guide; Linux, Windows, macOS) tries the ports for you. Without a radio, a Dummy radio makes up traffic (nothing goes on the air).

## Which radio or TNC do you have?

| Radio / TNC | Works? | Radio type | Connects by |
|---|---|---|---|
| Kenwood TH-D7 | yes | TH-D7, TM-D700, TNC-2 | PC cable PG-4W, serial 9600 |
| Kenwood TM-D700 | yes | same | PC port (DE-9), serial 9600 |
| Kenwood TM-D710, TH-D72 | yes with notes | TM-D710, TH-D72 | COM socket (D710) or USB (D72), 9600 |
| Kenwood TH-D74, TH-D75 | yes | KISS TNC | USB-C or Bluetooth (classic); KISS switched on at the radio. Bluetooth LE only through a B.B. Link adapter |
| Kenwood TS-2000 | yes with notes (unverified) | TH-D7, TM-D700, TNC-2 | COM port, shared with CAT |
| Kenwood TM-D750E | unknown | – | announced, nothing known |
| Mobilinkd TNC3, TNC4 | yes | KISS TNC | USB, Bluetooth (classic) or Bluetooth LE (`ble://`, needs the extra `ble`; LE untested) |
| NinoTNC | yes | KISS TNC | USB, 57600 |
| TNC-X, TNC-Pi, other TNC already in KISS | yes | KISS TNC | serial or USB; TNC-Pi baud unverified (19200 reported) |
| MFJ-1270B/1274/1278, TAPR TNC-2 clones | yes with notes | TH-D7, TM-D700, TNC-2 | RS-232; depends on the firmware |
| Kantronics KPC-3+ | yes | Kantronics KPC-3+ | RS-232 |
| A sound-card interface on an FM radio: Digirig, SignaLink, AIOC, a radio's data port or USB audio, a USB sound dongle | yes | Sound card, 1200 (VHF/UHF) | NeoAPRS carries Direwolf and starts it itself: nothing to install (Windows, Linux; [Sound card](#sound-card)) |
| A sound-card interface on an SSB radio, classic APRS on HF (300 baud, usually 10.1476 MHz USB) | untested on the air | Sound card, 300 (HF) | the same Direwolf with its 300 baud modem, paced as a Mercury radio ([Sound card](#sound-card)) |
| Yaesu FTX-1 (its own USB sound card) | yes, tried on the air on FM | Sound card, 1200 (VHF/UHF) | the radio's USB cable: its sound card, keyed by RTS on the second of its two serial ports, after one setting on the radio ([Yaesu FTX-1](#yaesu-ftx-1)) |
| Yaesu FTDX101 (its own USB sound card) | yes, used on HF | Sound card, under Mercury (DATAC3) | the radio's USB cable: its sound card, keyed by RTS on the second of its two serial ports, after one setting on the radio ([Yaesu FTDX101](#yaesu-ftdx101)) |
| A Direwolf or a soundmodem you run yourself, on this computer or another (on a Mac: the way for a sound-card interface) | yes | Direwolf | the program serves KISS on the network ([Your own Direwolf](#your-own-direwolf)) |
| A radio with a sound card and the Mercury modem (Rhizomatica): an SSB radio on shortwave, on 6 m or 2 m, or an FM radio's audio | yes | Sound card, under Mercury (DATAC3) | NeoAPRS carries Mercury and starts it itself; only stations with the same modem on the same frequency hear you ([Mercury modem](#mercury-modem)) |
| A Mercury you run yourself (Rhizomatica's Mercury for Windows, a build of your own), which has the radio's sound card and keying | yes | Your own program, under Mercury (DATAC3) | NeoAPRS starts no Mercury and reaches yours at its address and KISS port (8100), its control port 200 above ([Mercury modem](#mercury-modem)) |
| BTech UV-PRO, Vero VR-N76, Radioddity GA-5WB (one radio under three names) | untested, reports say it works | KISS TNC | Bluetooth (classic), users' reports only; Bluetooth LE (`ble://`) untested |
| PicoAPRS V4 | untested, follows the manual | KISS TNC | Bluetooth (classic), USB-C or TCP; Bluetooth LE (`ble://`) untested |
| LoRa APRS boards: the CA2RXU iGate and Tracker, DL9SAU's T-Beam tracker, esp32_loraprs | untested on a board, tested against each firmware's bytes | Device on Wi-Fi, Device on USB or Bluetooth, or iGate on USB (RX only), under LoRa | a radio of its own kind, LoRa ([LoRa APRS boards](#lora-aprs-boards)) |
| Yaesu FTM-100, FTM-400, FTM-500 | yes, receive only | Yaesu FTM, receive only | the data cable that comes with the radio, 9600 ([receive only](#yaesu-ftm-receive-only)); nothing is sent from the PC. To transmit, use a sound-card interface and the type Sound card, 1200 (VHF/UHF) |
| Yaesu FTM-300 | untested | Yaesu FTM, receive only | as the FTM-400 |
| Yaesu FT1D, FT2D, FT3D, FT5D | no | – | their data port output is incomplete. A sound-card interface and the type Sound card, 1200 (VHF/UHF) work as for any radio |
| A TNC in its own monitor mode: TAPR TNC-2 and clones, Kantronics KPC-3, AEA PK-232 | yes, receive only | Yaesu FTM, receive only | RS-232; the TNC keeps its own digipeater and mailbox ([receive only](#yaesu-ftm-receive-only)) |
| Icom (D-STAR radios, IC-9700, IC-705) | no | – | D-PRS is not APRS packets. A sound-card interface and the type Sound card, 1200 (VHF/UHF) work as for any radio |
| Icom ID-5200A | unverified | – | has a KISS TNC (USB, Bluetooth); entry and speed not known, needs a tester |

Tried on the air: Kenwood TH-D7, Yaesu FTX-1, Yaesu FTDX101. The rest follows manuals and users' reports; "unverified" marks a detail nobody confirmed.

NeoAPRS sends and receives over RF, can show the stations of the internet round you on the map, marked as such, and can put what your radios hear on APRS-IS ([Internet (APRS-IS)](manual/igate.md)). Nothing from the internet goes to the radio.

## Kenwood TH-D7 and TM-D700

1. Connect the PC port to the computer: the PG-4W cable on the TH-D7, a serial cable on the TM-D700 (a USB-serial adapter does).
2. **Radio type** *TH-D7, TM-D700, TNC-2* (the TS-2000 too). **Port**: your adapter. **Speed**: 9600.
3. Switch the radio on with the TNC in packet mode (display shows PACKET). Nothing else: NeoAPRS sends `KISS ON` and `RESTART` itself, waits 3 s, and later checks that the radio is still there.

- TM-D700: leave the COM speed at 9600 (menu 1-9-5). A Bluetooth module without handshake lines needs RTS and CTS joined. A serial module paired with the computer is a Bluetooth port like the others ([Bluetooth](#bluetooth); the module's speed is set on the module).
- TH-D7: a forum report says the TNC is unstable in KISS at 9600 bps on air and fine at 1200. Unverified.

## Kenwood TM-D710 and TH-D72

1. **TM-D710:** use the COM mini-DIN socket on the rear of the control panel, not the PC port on the main unit. Set menu 929 (COM port speed) to 9600; menu 920 (PC port speed) has no effect here.
   **TH-D72:** connect USB; on Windows install the Kenwood driver first. Press [TNC] until the display shows PACKET12.
2. **Radio type** *TM-D710, TH-D72*. **Speed**: 9600.
3. NeoAPRS sends `TC 1`, `TN 2,0` (packet on band A), `HBAUD 1200`, `KISS ON`, `RESTART`, with pauses (the Debian tool tmd710_tncsetup's sequence, which lists both radios as working; Kenwood documents none of it). First entry: about 7 s.

- In KISS the port carries KISS only: NeoAPRS cannot tune the radio, and the radio's own APRS is off.
- Outpost reports a rare D710 fault: the bytes `TC 0` plus carriage return inside KISS data throw the radio out of TNC mode. Unverified.
- The menu numbers are from the TM-D710GA/GE manual. The TM-D710 without G was not read.

## Kenwood TH-D74 and TH-D75

KISS only, no command mode. NeoAPRS cannot enter KISS or ask the radio anything, so it sends nothing and a silent line is normal.

1. Menu 983: choose **USB** or **Bluetooth** for KISS (one at a time).
2. USB: menu 980 to *COM + AF/IF Output* (not Mass Storage). Connect USB-C. **Windows:** install the Kenwood virtual COM driver *before* the first plugging in. **Linux:** the port is a ttyACM device, under `/dev/serial/by-id` named like `usb-JVCKENWOOD_TH-D75-if00` (D75; the D74's name is unverified). The **Speed** setting is ignored.
   Bluetooth: pair it once with the system ([Bluetooth](#bluetooth)). At the radio:
   - **TH-D74:** menu 931 on, then menu 934 pairing mode.
   - **TH-D75:** menu 930 on, then menu 932 search.
3. **Radio type** *KISS TNC*. **Port**: the serial port, the COM port, or on Linux the paired radio in the list (`bt://AA:BB:CC:DD:EE:FF`; NeoAPRS finds its serial channel, usually 2, itself).
   The radio's own Bluetooth is classic only. The B.B. Link adapter (an ESP32 joining the radio's classic Bluetooth serial to Bluetooth LE) speaks the BLE KISS service, so it is reached as `ble://`; untested.
4. Switch KISS on at the radio: press the keys until the display shows KISS.
   - **TH-D74:** **[F]** then **[TNC]**.
   - **TH-D75:** **[F]** then **[LIST]**. Menu 505 data speed 1200 or 9600, menu 506 data band A or B, menu 508 TX delay.

- While KISS is on, the radio takes no PC commands and sends no GPS or APRS output.
- Several COM ports can appear after pairing; only one works.
- Several D75 radios on one PC report the same USB serial number: use `/dev/serial/by-path`.

## Mobilinkd TNC3 and TNC4

1. **USB:** connect it. Linux: a ttyACM device; Windows: a COM port. Three short blue blips = USB.
2. **Bluetooth:** pair it ([Bluetooth](#bluetooth)); if a passkey is asked for, it is `123456`. Double blip = connected. One connection at a time: close the phone app.
   Linux: pick the paired TNC in **Port** (`bt://AA:BB:CC:DD:EE:FF`; channel usually 1). Windows: the TNC by its name, *Bluetooth: NAME*.
3. **Radio type** *KISS TNC*. **Speed**: any, the default is fine.

The TNC4 guide describes Bluetooth serial as working, but one project calls the TNC4 BLE-only. If it is not among the paired devices as a serial device, or the `bt://` connection fails, use Bluetooth LE (`ble://AA:BB:CC:DD:EE:FF`, [Bluetooth LE](#bluetooth-le)) or USB. The TNC3 and TNC4 are the devices the BLE KISS service was made for, the one the aprs.fi app uses. They have one address for both kinds of Bluetooth; use either, one at a time. LE is untested.

## BTech UV-PRO, Vero VR-N76, Radioddity GA-5WB

One radio under these names, with a KISS TNC reached over Bluetooth. **Untested.** Users report it working over classic Bluetooth serial (SPP) with APRSdroid and with Linux software through an RFCOMM port. The BLE KISS specification lists it for Bluetooth LE, while a RadioMail developer wrote in 2024 that it then did classic only: if `bt://` fails, try `ble://AA:BB:CC:DD:EE:FF`.

1. **KISS on:** Menu, General Settings, *KISS TNC*: switch it on and save (UV-PRO menu; the VR-N76's names may differ).
2. **Pair:** on the radio Menu, *Pairing*, OK (discoverable about two minutes); then pair it with the computer ([Bluetooth](#bluetooth)). It is named `UV-PRO` or `VR-N76`. If a code is asked for, try `0000` or `1234`.
3. **Disconnect the radio's own phone app** first: a Bluetooth serial link serves one program at a time.
4. **NeoAPRS:** **Radio type** *KISS TNC*, **Port**: `bt://AA:BB:CC:DD:EE:FF`. Reports give RFCOMM channel 1 (a user says another number did not work); NeoAPRS uses the channel the radio lists ([which channel](#which-channel)), and the log (`neoaprs.log`) says which connected. To force one, write `bt://AA:BB:CC:DD:EE:FF/1` with *Other...*.
5. A small telephone icon beside the power level shows the link is up. A silent line is normal until it hears a packet.
6. Bluetooth LE: `ble://AA:BB:CC:DD:EE:FF` (address from `bluetoothctl devices` or a scan, [Bluetooth LE](#bluetooth-le)); untested with this radio.

- Linux: a desktop that connects the radio as a headset (audio) can get in the way; one report fixes it with `Disable=Headset` in the `[General]` section of `/etc/bluetooth/input.conf`, then restarting Bluetooth. Unverified.
- One report says Direwolf received through the radio's KISS but did not transmit; another saw APRS messages arrive with a `(NOT AX.25)` mark. Whether NeoAPRS is affected is not known.
- The vendors do not document TX delay and similar KISS parameters; NeoAPRS does not set them.

## PicoAPRS V4

DB1NTO's pocket APRS device (VHF, 0.5 or 1 W, GPS, a KISS TNC). **Untested;** follows the V4 manual. Its menu offers KISS over USB-C, TCP, **Bluetooth Classic** and **Bluetooth LE**; NeoAPRS uses the classic one, USB-C, TCP, or LE as `ble://` (untested).

1. **Mode:** device mode *TNC*, then choose *Bluetooth* (not *Bluetooth LE*). Bluetooth works only in TNC mode and switches on with it.
2. **Pair:** it is visible for 4 minutes after TNC mode is switched on, then switches Bluetooth off to save power (the Bluetooth icon in its main menu switches it on again). Pair it within that time ([Bluetooth](#bluetooth)): it is named `PicoAPRS`, both sides show a PIN, and the **right-hand button (Confirm)** confirms it.
3. **NeoAPRS:** **Radio type** *KISS TNC*, **Port**: `bt://AA:BB:CC:DD:EE:FF` as listed under its name. NeoAPRS uses the channel the device lists ([which channel](#which-channel)), and the log says which connected (name it with `/1` if need be).
4. Bluetooth LE mode needs no pairing and is not among the paired devices: `ble://AA:BB:CC:DD:EE:FF` ([Bluetooth LE](#bluetooth-le); which service it uses is not known). USB-C (a virtual COM port, 115200, ignored by the device) is the other way.

## NinoTNC

1. Connect USB. Set the mode on its DIP switches (or by KISS command; see the NinoTNC wiki).
2. **Radio type** *KISS TNC*. **Speed: 57600.**
3. On Linux add the udev rules from the wiki, and see [Permissions on Linux](#permissions-on-linux).

## LoRa APRS boards

A LoRa APRS board is an ESP32 board with a LoRa chip (LilyGO LoRa32 or T-Beam, Heltec WiFi LoRa 32 etc.) running a LoRa APRS firmware. It is a radio of the kind **LoRa**: **Add radio**, one of three types. **Not yet tried on a board;** each type is tested against the bytes its firmware's source says it writes. It is not 1200 baud AFSK: a packet is the APRS text after a three-byte header, on 433.775 MHz in Europe (SF12, 125 kHz, CR 4/5), heard only by LoRa APRS stations. The firmware gives the computer KISS (AX.25 frames it made of the text) or the text itself.

| type | the board | what is set on the board |
|---|---|---|
| Device on Wi-Fi (`lora-tcp`, the default) | the CA2RXU LoRa APRS iGate on WiFi or Ethernet: its TNC server on port 8001 | *TNC*: *Enable TNC server*, *Protocol* KISS |
| Device on USB or Bluetooth (`lora-serial`, speed 115200) | the CA2RXU Tracker's `_TNC` image over Bluetooth, the CA2RXU iGate's TNC on USB (`tnc.enableSerial`), DL9SAU's T-Beam tracker (KISS on USB and Bluetooth by default), esp32_loraprs | KISS; the port is the serial device, `bt://` or `ble://` |
| iGate on USB (RX only) (`lora-console`, speed 115200) | the CA2RXU iGate on USB with its TNC off as it comes: it writes a line for each packet it hears, with its signal | nothing: this radio only receives, nothing is ever written to it |

**On the CA2RXU iGate** (its page, or `igate_conf.json`):
- *Protocol* KISS (`tnc.kissProtocol`). Left at TNC2, the board is heard but nothing is sent on it: the radio status says "The board sends text lines: set it to KISS".
- *LoRa Tx* on (`lora.txActive`, off as it comes), or what NeoAPRS sends goes nowhere; the board says nothing back, so NeoAPRS cannot know.
- A callsign of its own (an SSID such as `-10`), or *Accept own frames* (`tnc.acceptOwn`): the board drops a frame from its own call.
- *APRS bridge* off (`tnc.aprsBridgeActive`): otherwise it hands NeoAPRS the lines of APRS-IS too, which NeoAPRS passes over, counted in the terminal.
- Eco mode off: the TNC and the web server stop in it.
- The TNC server has no password: keep it inside your network.

**The signal.** A packet from the CA2RXU iGate on the network shows its SNR and strength: after each packet NeoAPRS asks the board's list of the packets it heard last (`/received-packets.json`). Without that list, packets come without the signal, with one log line. DL9SAU's tracker puts the signal in the path of each packet (an element such as `QA7L2`, removed before the packet is kept); esp32_loraprs sends it in a KISS command after each frame; the iGate's USB log has it on each line. The CA2RXU Tracker and the iGate's KISS line on USB give none. Nothing else is asked of a board, never its configuration.

**The CA2RXU Tracker.** Boards without GPS take its `_TNC` images (`ttgo-lora32-v21_TNC`, `heltec_wifi_lora_32_V3_TNC` and others). On classic Bluetooth (`bt://`, Linux) it starts in TNC2 text; NeoAPRS writes it one KISS frame that changes nothing on the air and turns its answers to KISS. Over Bluetooth LE (`ble://`) set *KISS* (`bluetooth.useKISS`): its KISS service is the aprs.fi one. Its other service (a Nordic UART, characteristics the other way round) carries TNC2 text: heard, and nothing is written to it: the Tracker sends whatever is written there as a packet.

**esp32_loraprs.** Its default air form is AX.25 without the header, which does not hear the text network the other boards use; its text mode turns KISS off on its line. Over Bluetooth LE it asks for a passkey (`123456`): pair it with the system first. USB and TCP need a build of its own.

**The digipeater.** A LoRa radio's digipeater is a tick in the Repeating tab: ticked, it repeats as a fill-in does, what asks for WIDE1-1 or your call, at the slow pace of a shared channel, and never a frame too long for LoRa ([the manual](manual/repeating.md#the-digipeater)). A packet from another radio reaches it only through a gateway ([the manual](manual/repeating.md#gateways)). Our frames go by WIDE1-1 while the radio's path is at Default, which the network's iGates and the board's own digipeater (CA2RXU mode 1) repeat.

**Frequency and modem settings** are the board's own, set on its page or in its menu; NeoAPRS offers none: no firmware takes them from a program safely (the iGate's page replaces every setting at once and restarts the board).

**On USB:** whether opening the port restarts an ESP32 board is not known; NeoAPRS holds DTR and RTS low before it opens any port. A board on USB is never searched for: choose its port. The beacon goes out on a LoRa radio at most every 30 minutes; every timed send has a random pause of up to 5 minutes (30 seconds on FM), as a LoRa frame takes 2 to 4 s on the channel. A frame over 250 bytes, with over 252 bytes of text, or over 256 bytes in KISS (the iGate clears its input past 255 bytes, escapes counted) has its comment shortened, or is not sent.

## Sound card

For a radio on a sound-card interface (Digirig, AIOC, SignaLink, a USB dongle, a radio's USB audio). NeoAPRS carries and runs Direwolf, on Windows and Linux; nothing to install.

1. **Settings → Radio → Add radio**: *Sound card, 1200* under Packet, VHF/UHF (FM radio) or *Sound card, 300* under Packet, HF (classic APRS on an SSB radio); then **Add**.
2. In the radio's box: **Sound card** (the interface's card is proposed), **Keying** (RTS of a Digirig's serial port, the CM108 pin of an AIOC, or VOX; proposed from what is plugged in), **Transmit level**, **Receive level**. Where the sound card has levels of its own, **Transmit level** has a slider for its playback level and **Receive level** one for its capture level; NeoAPRS puts what you set back on the card at every start.
3. **Tune** sends alternating tones for 10 seconds (sets the deviation); **Test** keys the radio for 1 second. **Receive level** shows the arriving audio, ten times a second while you look at it: a packet should reach the green.

- One sound card belongs to one radio: a card that another radio (Mercury or Sound card) uses is refused.
- Linux with PipeWire or PulseAudio (`pactl` installed): the sound is two choices, **Sound from the radio** and **Sound to the radio**, among the sound cards and the sound server's devices, also ones you made (remap, null sink). A source of more than two channels is also offered one channel at a time.
- Such a device of the sound server needs the server's ALSA plug-in: `libasound2-plugins` (Debian, Ubuntu), `pipewire-alsa` or `alsa-plugins-pulseaudio` (Fedora), `pipewire-alsa` or `alsa-plugins-pulse` (openSUSE), `alsa-plugins` or `pipewire-alsa` (Arch). The Mercury radio has the same two choices.
- **Never choose the Digirig's serial port as a serial TNC.** Opening it keys the transmitter through RTS; its keying belongs to the Sound card radio.
- Linux, keying by a CM108 pin (AIOC, dongle): your user must be allowed to write the chip's `/dev/hidraw` device (a udev rule); without it the radio waits and says its keying could not be opened.
- Mac: no Sound card types under Packet yet; run your own Direwolf ([below](#your-own-direwolf)).
- **Radio control (CAT)**: choose the radio's model and **CAT port** in **Radio control**; NeoAPRS reads frequency and mode through the rigctld it carries and can key by CAT (**By the radio's control**) or by RTS or DTR of the CAT port. If another program holds the CAT port (flrig, beside Winlink Express or VarAC), choose **flrig** or **rigctld** and an **Address** when it is not on this computer at its own port (flrig 12345, rigctld 4532); NeoAPRS then starts nothing and opens no serial port.
- Keyed by the control, Direwolf sends 400 ms of flags first instead of 300. If the control does not answer, the frames wait, the radio's line says so, and a key-up is asked again until confirmed. Same for a Mercury radio. All of it: [radio control](manual/radio-control.md).
- **On HF** (*Sound card, 300*): 300 baud, tones 1600 and 1800 Hz, seven decoders 30 Hz apart, so a station up to about 100 Hz off the dial is still decoded ([direwolf.md](direwolf.md#300-baud-on-hf)). Usual dial: 10.1476 MHz USB.
- A packet takes seconds, so the radio is paced as a Mercury radio: beacon every 30 minutes at the most often, a random pause up to 5 minutes, a pause before each retry. Its digipeater is a tick that repeats as a fill-in at that pace; no SmartBeaconing; frames go by WIDE1-1 while the path is Default. A KISS TNC on an HF radio gets the same: *KISS TNC* under **Packet, HF** (in **Radio type**: *KISS TNC (HF)*).

### Yaesu FTX-1

The USB cable is all it takes: the computer sees a sound card ("USB Audio Device"), two serial ports (CP2105) and one port more.

1. NeoAPRS: Add radio *Sound card, 1200 (VHF/UHF)*. **Sound card**: *USB Audio Device*. **Keying**: RTS on the second of the two serial ports (Linux: the name under /dev/serial/by-id ends in if01-port0).
2. Radio: hold FUNC: RADIO SETTING → MODE FM → RPTT SELECT: *RTS* (OFF when new; the radio then ignores the keying). Leave MOD SOURCE on AUTO: RTS keying sends the computer's audio, the microphone's PTT the microphone's, so voice works as before.
3. Levels, on the radio under MODE FM: USB OUT LEVEL (what the computer hears), USB MOD GAIN (what the radio sends); 0 to 100, 50 when new.

- VOX instead: OPERATION SETTING → TX GNRL → VOX SELECT: *USB* (MIC when new), and **Keying** VOX. RTS is more dependable.
- Linux: the card's output volume may stand low (38 % on the first one tried); raise it with the **Transmit level** slider.
- Tried 17 November 2026 on 144.800 MHz FM: a beacon came back from two digipeaters within four seconds. [The tech note](https://neo.oh2gba.eu/yaesu-ftx-1.html).

### Yaesu FTDX101

The USB cable is all it takes: a sound card ("USB AUDIO CODEC") and two serial ports, the first the Enhanced COM Port (CAT), the second the Standard COM Port (keying).

1. NeoAPRS: Add radio *Sound card* under Mercury (DATAC3). **Sound card**: *USB AUDIO CODEC*. **Keying**: RTS on the second serial port (Linux: name under /dev/serial/by-id ends in if01-port0; Windows: Device Manager's "Standard COM Port").
2. Radio: RADIO SETTING → MODE PSK/DATA → RPTT SELECT: *RTS* (DAKY when new; the radio then ignores the keying; the other value is DTR). The item exists once per mode: change the one of the mode the radio is in (USB or LSB: under MODE SSB).

- VOX worked too; RTS is more dependable. [The tech note](https://neo.oh2gba.eu/yaesu-ftdx101.html).
- Radio control for the frequency: *FTDX-101D* or *FTDX-101MP* under Yaesu, **CAT port** the first serial port, **Speed** default. Keying stays on RTS of the second port.

### Your own Direwolf

For a Direwolf you run yourself (Mac, another machine, own configuration):

1. Install. Linux: `sudo apt install direwolf`. Windows: download the release from github.com/wb2osz/direwolf and unpack it.
2. Write direwolf.conf:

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
4. NeoAPRS: radio type *Direwolf*, **Address** `127.0.0.1`, **Port** `8001`. For HF choose *Direwolf* under **Packet, HF**.
5. Direwolf on another machine (a Pi): enter its address as **Address**. Port 8001 is open to the whole network: keep it inside your LAN.

- Channels, TX delay and the like are Direwolf's own: see its User Guide.

## UZ7HO soundmodem (Windows)

1. In the soundmodem choose the sound card and PTT as for any modem, and switch on its KISS server.
2. NeoAPRS: *Direwolf*, **Address** `127.0.0.1`, **Port** as in the soundmodem's setting. Reports say 8100 (unverified); the AGW port (8000) is not the KISS port. If NeoAPRS does not connect, check that the KISS port is on and differs from the AGW port.
3. QtSoundModem works the same way.

## Mercury modem

NeoAPRS sends and receives its normal APRS packets over HF with the [Mercury](https://github.com/Rhizomatica/mercury) modem of Rhizomatica (GPL-3), a software modem for a radio with a sound card: an interface (DigiRig, SignaLink, CM108 dongle) or a radio's own USB audio (IC-7300, FT-710). Mostly an SSB radio on shortwave, but it works on any band through any radio's audio (SSB on 6 m or 2 m, FM too).

Only stations on the same modem and frequency hear you. It is not the 300 baud HF APRS network (another signal, another frequency). Nobody had sent APRS over Mercury before NeoAPRS: the frequencies below are proposals until confirmed on the air; a word to Rhizomatica's hermes-general list before a group settles on one is the courteous thing.

**Status.** On the air: two stations 40.8 km apart on 6 m, 4 November 2026 ([first test](https://neo.oh2gba.eu/first-test.html)), and on 40 m, 29 November 2026. The modem this NeoAPRS carries has not been on the air yet; it was tried on one computer against the Mercury program and its simulators. 20 m has not been tried on the air.

**Getting Mercury.** Nothing to get: it is inside the AppImage, the .deb (amd64, arm64), the macOS app (macOS 14 and newer) and the Windows installer: one pinned version, built from Rhizomatica's source for Linux, macOS and Windows, needing nothing installed (on Linux no sound library either), with its GPL-3 licence beside it. NeoAPRS installs, fetches and changes nothing on the system for it, and a new Mercury comes only with a new NeoAPRS. A copy installed from a wheel (`pip`, `uv tool`, the old install line) carries no Mercury: the radio's status says so; use one of the four installs.

On a Mac the radio's sound card counts as a microphone: macOS asks once. On Linux Mercury reaches the card through ALSA (`plughw:` devices), so the desktop's sound server must not be using the radio's card. NeoAPRS starts Mercury when the radio type is chosen and at every start, restarts it when it dies, and stops it with itself. Two NeoAPRS on one computer each start their own.

**Who can reach Mercury.** Mercury listens on TCP ports for its KISS and control lines. The Mercury NeoAPRS ships listens on this computer only (loopback), on every system; nothing needs setting in a firewall. A program NeoAPRS started that is found listening on any other address is ended and not run again (status *Not run: the modem would be open to the network*). A Mercury of your own is yours to keep to loopback: its ports have no password and whoever reaches them can key the transmitter.

**A Mercury of your own.** One you start yourself holds the keying port and listens on 8100 and 8300 on every address. NeoAPRS starts no second one beside it: the radio says *Another program is already using the modem's ports*, and nothing is sent to that program. To work through it, give the radio the type *Your own program* under Mercury (DATAC3), with **Address** (`127.0.0.1` for this computer) and KISS **Port** (8100; the control port must be 200 above).

NeoAPRS then treats it as any Mercury radio (pace, 123-byte frame, busy hold through the control port, PSK Reporter), says *Not connected* while it does not answer, and leaves sound card, keying and level to it. Both ends must run DATAC3. On Windows NeoAPRS tells its own Mercury from another program by the process that owns the port.

**Set-up.** In the Radio group of Settings, **Add radio**: *Sound card* under Mercury (DATAC3), then **Add** (*Dummy Mercury radio* is for trying it with no radio, below). Most stations need nothing more. NeoAPRS chooses the **Sound card** (the one USB card that records and plays, else the system's default) and **Keying** (RTS of the one USB serial port when the card is a USB one, as with a DigiRig or an IC-7300's USB cable, else VOX) and keeps both as settings.

Change the card from the list Mercury gives; keying to VOX, a CM108 sound chip, or RTS or DTR of a listed serial port. The mode (DATAC3) is fixed, so that every NeoAPRS station hears every other. With several radios on, a message goes out on the radio that heard the station in the last six hours, Packet or LoRa before Mercury; the iGate gates what every radio hears. **Never choose the DigiRig's serial port as a serial TNC**: opening it keys the transmitter.

- **Test** (beside **Keying**) keys the radio for 1 second (next to no audio on a keying line, the tuning tone on VOX, which keys on audio): you see it go to transmit and come back.
- **Tune** keys the radio through the same keying and sends a steady 1000 Hz tone for 10 seconds or until pressed again (**Stop**): for an antenna tuner, setting the drive with the ALC still, and telling the right sound device by the tone on the monitor and the meter.
- Both are off while RX only is ticked and while Mercury is not running.

**Trying it with no radio.** *Dummy Mercury radio* makes up six fixed stations hundreds of kilometres away (Turku, Kuopio, Oulu, Stockholm, Hamburg, Warsaw; calls on the Q prefix, which is nobody's), beaconing every half hour to an hour with the HF pause, the first within two minutes. The nearest answers a message with an ack after a frame's time each way, and a reply.

Nothing is keyed and nothing goes on the air. Your own frames play through the computer's speakers as the bundled Mercury's real audio, handed to the system's player (`pw-play`, `paplay` or `aplay`, which Linux has and a Mac has only when one was installed); on Windows nothing is played and the radio runs without sound ([radio.md](manual/radio.md#the-dummy-mercury-radio)).

**Where to find each other.** The radio's box shows the project's suggested frequencies (<https://neo.oh2gba.eu/frequencies.json>), refreshed when the box is opened so a move needs no new release; until it has answered, the last list or, the first time, the five below. They are suggestions, not read from the radio: tune the radio to one, upper sideband (USB). These are dial frequencies; the signal sits 1.2 to 1.8 kHz above.

| Band | Dial (USB) |
|---|---|
| 80 m | 3.5850 MHz |
| 40 m | 7.0410 MHz |
| 20 m | 14.1070 MHz |
| 10 m | 28.1850 MHz |
| 6 m | 50.6200 MHz |

10.1476 MHz USB is classic APRS at 300 baud, another signal, for a radio of the type *Sound card, 300 (HF)* ([Sound card](#sound-card)).

**The rules to keep**

- **Stay in the right part of the band.** The frequencies follow the IARU Region 1 band plan. The signal is about 500 Hz wide: on 40 m and 20 m use the 2700 Hz digital segments (7050-7060 kHz, 14101-14112 kHz); 80 m 3580-3590 kHz and 10 m 28070-28190 kHz are for signals of 500 Hz at most, so measure the width on a spectrum display first. Outside Region 1, use your own band plan.
- **Listen first.** NeoAPRS holds its frames while a signal as wide as a frame is on the channel; this is no substitute for a look at the waterfall. A signal narrower than about 450 Hz (RTTY, PSK31, FT8) is not seen, and a station on one of those can be talked over. A Mercury of your own (*Your own program*, or `--hf-port`) uses Mercury's own detector: it wants the radio's normal SSB filter (1.8 kHz or wider), and a step in the band noise holds frames up to 12 seconds.
- **Use little power.** The signal is continuous, like a carrier. Set the drive so the ALC does not move, turn off speech processing and noise reduction, and run far below rated power.
- **Your call sign.** Every packet carries it: make sure the call in Settings is your own.
- **Only to other amateurs.** The iGate passes what your radio hears to APRS-IS. Nothing from the internet is sent to the radio.

**How it behaves**

- A packet keys the radio for 3.8 seconds and carries 123 bytes. A packet that does not fit as plain AX.25 is first packed ([mercury-packing.md](mercury-packing.md)), the path cut; only a message that still does not fit is refused with the reason, and a beacon's comment, a status or an object's comment is cut at its end.
- VOX keying: the modem plays a steady tone of 150 ms before every frame, so the radio is already transmitting when the frame starts.
- Keyed by the radio's control: Mercury keys nothing itself and waits 300 ms instead of 10 before the audio, so the CAT command and the relay come first; NeoAPRS keys on Mercury's `PTT ON` and lets go on `PTT OFF`. The frame is then 4.1 s on the air ([mercury.md](mercury.md)).
- The beacon is the one **Beacon** choice in the My station tab, for every radio. On a Mercury radio it is 30 minutes at the least (a shorter one is raised, with a line in the log); a packet radio on VHF or UHF keeps the interval chosen. Every timed send (beacon, status, repeats of objects and bulletins) waits a random pause: up to 5 minutes on a Mercury radio, 30 seconds on a packet radio on VHF or UHF.
- Over HF the beacon is timed, no SmartBeaconing; a moving station's HF beacon says where it is now and sends nothing without a fresh fix. A message and its ack take the channel about 10 seconds; the ack comes inside the first wait of 32 seconds, so the retries are the usual ones.
- Every frame goes by the radio's **Path**: `WIDE1-1` at Default, one hop by a Mercury fill-in digipeater for stations that cannot hear each other. Choose Direct only where everyone hears everyone. The radio's digipeater is a tick, off until ticked: it repeats as a fill-in, waits a random pause and stays unsent when another station's copy is heard first ([the manual](manual/repeating.md#the-digipeater)).
- A packet reaches HF from another radio of the station only through its gateway, when its path names the station's call: every message and ack, and at most two other packets in any five minutes ([the manual](manual/repeating.md#gateways)). A message or ack of ours goes back through the gateway its station came by. To cross another station's gateway from HF, put its call in the Mercury radio's path.
- On 40 m and 20 m, distant stations are usually heard 1000 to 2000 km away, not nearby. An iGate that hears you puts you on aprs.fi.
- The status says what Mercury does: the mode, listening, transmitting, channel busy, tuning or keyed, the signal-to-noise ratio of the latest frame, and the last packet. Problems it shows: *Not running*; *This installation does not carry this radio's modem* (a wheel install); *Keying port in use by another program* (Mercury's `Cannot open COM10 (Windows error 5)`, then `Radio init failed`; error 2 is *Keying port not found*): the run, which would otherwise hang, is ended and tried again every half minute while the radio is on.
- A radio whose Mercury does not run sends nothing and is not shown connected.
- A sound card Mercury cannot open (it runs deaf and mute, saying `[ERR] [audio-play] error in audio->open()`) ends it with *Sound card could not be opened: choose another*, tried again after a while; also *Sound card in use by another program*.
- The log has Mercury's own lines and the ports it was started on. NeoAPRS writes Mercury's configuration at every start into `mercury.ini` in the radio's folder of the data folder (`radios/<id>`, its number); the busy detector is on there.
- Two frames keyed at the same moment are both lost. Pace and loss figures from the bench and the simulated HF net: [mercury.md](mercury.md).

## Yaesu FTM, receive only

For a Yaesu FTM, or a TNC without KISS left in its own monitor mode. Plug in the data cable or the TNC's serial cable, pick *Yaesu FTM, receive only*, and see what the radio hears on the map; with **Send what I hear** on, the station gates it to APRS-IS.

NeoAPRS reads the text the device prints for each packet and writes nothing to it, not even a carriage return: the box has no Path, no Digipeater and no beacon tick, and while it is the only radio on, nothing is sent. The text of a TAPR TNC-2, a Kantronics, a PK-232 and a Yaesu FTM is read in every form (one line or two, a time stamp, `<UI>`, `cmd:`); a TNC on a 7-bit line with parity is recognised by itself.

Set once at the device (a TNC keeps it over a power cycle):

| Device | Set | Why |
|---|---|---|
| Yaesu FTM-100/300/400/500 | Setup → DATA → COM PORT SETTING: OUTPUT PACKET, SPEED 9600; APRS modem on | the radio prints what it hears on its data port |
| TAPR TNC-2 and clones | `MALL OFF` | with MALL ON a connected frame between two other stations prints like a UI frame and would be gated |
| | for letters outside ASCII: `AWLEN 8`, `PARITY 0`, `RESTART` | the factory line is 7 bits with parity |
| Kantronics KPC-3, KPC-3+ | `INTFACE TERMINAL`, `MXMIT OFF`, `MALL OFF` | MXMIT ON prints the TNC's own beacons and digipeats as if heard |
| AEA PK-232 | `MONITOR 1` | only unconnected frames |
| Kenwood TM-D700, TH-D7 (packet mode) | `MALL OFF` | as for the TNC-2 |

Leave the rest at default: MONITOR ON, MRPT ON, MHEADER ON, MCOM OFF, MNONAX25 OFF, PID OFF, MPROTO OFF, FILTER OFF, the Kantronics' 8BITCONV ON, TRACE OFF. MRPT OFF loses the path. FILTER ON and MFILTER `$80` take out bytes that Mic-E positions are made of.

What text cannot carry: a CR or LF inside a packet ends its line there and the rest is lost; a 7-bit line loses letters outside ASCII (Mic-E positions come through); a TNC's own transmissions (Kantronics MXMIT ON) count as heard.

## Kantronics KPC-3+

1. Connect RS-232 (the KPC-3XE has USB).
2. Radio type *Kantronics KPC-3+*; speed: the terminal port's speed.
3. NeoAPRS sends `INTFACE KISS` and `RESET`; the TNC stays in KISS across power cycles. A user reports the host baud seemed to change after the RESET: if the TNC goes silent, set the baud again. Unverified.

KISS exit is `C0 FF C0`, or a hard reset.

## Bluetooth

| Kind | Port form | For |
| --- | --- | --- |
| Classic Bluetooth serial (SPP/RFCOMM), Linux and Windows | `bt://AA:BB:CC:DD:EE:FF` | Kenwood TH-D74/D75, Mobilinkd TNC3, TM-D700 with a Bluetooth serial module |
| [Bluetooth LE](#bluetooth-le) | `ble://AA:BB:CC:DD:EE:FF` | devices that carry KISS over LE: Mobilinkd TNC3/TNC4, LoRa APRS Tracker, others in the specification |

A `bt://` or `ble://` port is used only when chosen: the search for the radio does not look at Bluetooth devices. A radio keeps one connection at a time: close the phone app or other program first.

**Linux**

1. Pair the radio once with the system. KDE Plasma: System Settings, Bluetooth, *Add New Device*, choose the radio, *Pair*. GNOME: Settings, Bluetooth. Or in a terminal, with the radio in pairing mode:

   ```
   bluetoothctl
     power on
     agent on
     scan on                      # note the radio's address
     pair AA:BB:CC:DD:EE:FF       # TH-D75: confirm on the radio within 30 s
     trust AA:BB:CC:DD:EE:FF
     quit
   ```

2. **Settings** tab, **Radio** group, **Port**: choose the radio by its name, listed as `bt://AA:BB:CC:DD:EE:FF` (Refresh if it is new). The setup guide's radio step lists it too; the list is read from the system's records, no device is connected to for it.

- The list holds the devices paired in any desktop (BlueZ) that have a serial port, including a device the system has not yet looked into.
- NeoAPRS opens the link itself: no `rfcomm bind`, no root, no dialout group.
- The channel is read from the radio when the port opens ([which channel](#which-channel)). To name it, choose *Other...* and write it after the address: `bt://AA:BB:CC:DD:EE:FF/2` (1 to 30).
- The link drops when the radio sleeps or goes out of range; NeoAPRS opens it again.
- "Connection refused": the channel is wrong, name it. "Host is down" or "no answer": the radio is off, out of range or its Bluetooth is off.
- Fallback when another program of the system must share the link, or your Python has no Bluetooth sockets: `sudo rfcomm bind /dev/rfcomm0 AA:BB:CC:DD:EE:FF 2` (last number is the channel; `sdptool browse AA:BB:CC:DD:EE:FF` lists them), then the port is `/dev/rfcomm0`. `rfcomm` is deprecated in BlueZ but works.

**Windows**

1. Settings, Bluetooth & devices: add the radio or TNC and pair it. An older PC may ask for the PIN `0000` (some trackers use `1234`).
2. **Port**: choose *Bluetooth: NAME* (Refresh if it is new). NeoAPRS connects directly on the channel the device lists ([which channel](#which-channel)); the two COM ports Windows made for it are not offered beside it. A device that has no serial port (no COM port of its own) is not listed.
3. A radio already set to the device's *Outgoing* COM port keeps working. That port counts as connected while Windows says the device is there (CTS, DSR and CD lines) or bytes come in, and is given up when the lines read off for 30 seconds with no byte. The *Incoming* port reaches no device and is not offered.

Status lines: *Another program has the port: close it*; *The device does not answer: switched off, asleep or out of range*; *The device is not paired with this computer*; *The device refused the connection* (a phone app or other program has its serial port). The log keeps Windows' own error number. A KISS device that sends text (a tracker set to monitor text, GPS sentences or KISS as hex) is connected and says *The device sends text, not KISS: set it to KISS*; set its Bluetooth output to KISS (Venus X1C5 trackers: *KISS Hex*).

**macOS:** pair the radio in System Settings, Bluetooth; the serial port is the `/dev/cu.*` one named after it.

### Which channel

- NeoAPRS uses the serial channel the radio lists and no other (TH-D74/D75 list 2, Mobilinkd 1), because another channel may be the hands-free service.
- Only a radio that answers with an empty list is tried on channels 1 to 3 in turn.
- If the list cannot be read (radio off, asleep, out of range) or the channel refuses, the port is not opened and NeoAPRS tries again later, as for a link that dropped.
- A channel named after the address is used as it is.
- The log says which channel connected and how it was found: `connected on RFCOMM channel 2 (from the service directory)`. A lost link says `the other end closed the link` or `the link was reset or failed:` with the system's words, then how long it was open, when the last byte came and how many came in.

### Bluetooth LE

A KISS device offers two characteristics: NeoAPRS writes KISS bytes to one and is notified on the other.

| Service | UUID | Used by |
| --- | --- | --- |
| BLE KISS service (aprs.fi apps, Mobilinkd TNC3/TNC4) | `00000001-ba2a-46c9-ae49-01b0961f68bb`; writes `00000002-...`, notifies `00000003-...` | the devices in the specification of KISS over BLE: Mobilinkd TNC3/TNC4, PicoAPRS V4, RPC Electronics ESP32-APRS tracker, CA2RXU LoRa APRS Tracker, B.B. Link adapter for TH-D74/D75, UV-PRO/VR-N76/GA-5WB, do-it-yourself ESP32 adapter |
| Nordic UART Service | `6e400001-b5a3-f393-e0a9-e50e24dcca9e`; write `6e400002-...`, notify `6e400003-...` | homebrew BLE-to-serial TNCs; no device of this guide uses it for KISS |

The LoRa APRS Tracker's Nordic UART Service carries TNC2 text lines: NeoAPRS hears them and sends nothing on it.

1. **The library** (bleak) is not in the base install: `pip install 'neoaprs[ble]'`, or `uv tool install 'neoaprs[ble]'` for an install made with uv. Without it a `ble://` port does not open and says so. The deb, AppImage, macOS app and Windows installer include it.
2. **Linux** needs BlueZ running (`systemctl status bluetooth`) and an LE adapter. Any user can use it: no root, no `bluetooth` group (on an old distribution whose BlueZ D-Bus policy differs, add the user to `bluetooth`). **Windows 10/11** and **macOS** use the system's LE; macOS asks once whether the program may use Bluetooth.
3. **Switch the device on, put it in LE mode and close the phone app.** A BLE device talks to one program at a time and stops advertising meanwhile; one connected to a phone cannot be found.
4. **Find its address.** Linux: `bluetoothctl`, `scan le`, and note the address by name (Mobilinkd TNC3 advertises as `TNC3`, the LoRa APRS Tracker as `LoRaTracker` unless renamed). macOS gives an identifier like `6E6C9C1A-0E5D-4A3B-9D6C-0123456789AB`, which is the address there. A device that asks for a PIN is paired once with the system first (`pair AA:BB:CC:DD:EE:FF` in `bluetoothctl`; Mobilinkd's PIN is `123456`).
5. **In NeoAPRS**, **Settings** tab, **Radio** group: Radio type *KISS TNC*, **Port**, *Other...*, type `ble://AA:BB:CC:DD:EE:FF`. For one run: `neoaprs --port ble://AA:BB:CC:DD:EE:FF`. A LE device is not listed in the Port choice (finding one takes a scan of several seconds).

- The port finds the device by address (up to 10 s), connects and uses the first of the BLE KISS service and the Nordic UART Service that it has. The log (`neoaprs.log`) says which: `connected, using the BLE KISS service ... (none was named)`.
- To force one, or another service, write it after the address: `ble://AA:BB:CC:DD:EE:FF/nus`, `ble://AA:BB:CC:DD:EE:FF/mobilinkd`, or a GATT service UUID such as `ble://AA:BB:CC:DD:EE:FF/ffe0` (an HM-10 module); the write and notify characteristics are taken by what they can do (the LoRa Tracker's UART service has them the other way round).
- Bytes are written without a response where the characteristic allows it, in pieces of what the link takes (20 bytes at least).
- A device that goes out of range, is switched off or is taken by a phone counts as a dropped line; NeoAPRS reopens it after 5, 10, 20, 30 seconds, then every 30 (the steps start again after a minute connected).
- Failures give bleak's words, or "the device does not answer (is it switched on, in range and not connected to a phone?)".

Not every radio's LE is KISS. The BTech UV-PRO family also has the vendor's own LE protocol for its app and settings; NeoAPRS speaks only KISS (a UV-PRO needs its KISS TNC switched on). **Status: untested by us.** No LE hardware was at hand; the port is tested against a fake device that behaves as the specification says (profile search, notifications, writes in pieces, a lost link).

## A GPS receiver

A moving station ([the My station tab](manual/beacon.md#mobile-operation)) takes its position from a GPS, which is not a radio and is not connected like one. In the My station tab choose **Position**:

| Choice | Set | Notes |
| --- | --- | --- |
| **A GPS via gpsd** | **gpsd address** | `127.0.0.1:2947` for gpsd on this computer, or the address of one on another computer. On Linux gpsd reads a USB or serial receiver and serves it on TCP port 2947. |
| **A GPS on a serial port** | **GPS port**, **GPS speed** | Any receiver that sends NMEA (u-blox USB stick, GPS puck). Port from the list (Refresh after plugging it in), or *Other...* for a typed path or `socket://host:port` of a receiver behind a TCP serial server. Speed: 4800 is NMEA's own, many USB receivers speak 9600; a wrong speed shows as no fix. |

- The GPS has a port of its own, apart from the radio's: radio on `/dev/ttyUSB0`, GPS on `/dev/ttyUSB1`. Naming the radio's port in the Settings tab keeps the search for the radio from listening to the GPS ([Not working?](#not-working), item 5).
- The beacon status at the top of the My station tab says whether the receiver is connected and has a fix. With no fix nothing is sent, and never the position given for a fixed station.

## Permissions on Linux

- **dialout:** `sudo usermod -aG dialout $USER`, then log out and in (Arch: group `uucp`). Without it the port opens with "permission denied".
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
5. **Port search finds the wrong device:** name the port in the Settings tab, Radio group, or keep the search away from it: `neoaprs db set serial/skip /dev/ttyUSB2`.
6. **A port is not searched:** the search leaves out development boards, because opening their USB console resets the chip (an ESP32 on USB Serial/JTAG restarts at every open). A TNC built on one works when its port is chosen by name (**Port** in the Settings tab, or `--port`): a named port is never left out.
   - Left out: Espressif (303a), Arduino (2341, 2a03), Raspberry Pi Pico (2e8a), Adafruit (239a), Teensy (16c0:0483), SEGGER J-Link (1366), ST-Link (0483:3744, 3748, 374b, 374d, 374e, 374f, 3752, 3753).
   - Searched: USB-serial cables and the TNCs' own ports (FTDI, Silicon Labs, WCH, Prolific, Mobilinkd's ST 0483:5740, Kenwood radios).
   - The log says `skipping /dev/ttyACM0: an ESP32 development board (USB 303a:1001)`; `neoaprs doctor` marks the port.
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
- Mobilinkd BLE service: [iosTncConfig, UUIDKey.swift](https://github.com/mobilinkd/iosTncConfig/blob/master/Mobilinkd%20TNC%20Config/UUIDKey.swift), [BLEConfig, BluetoothService.kt](https://github.com/mobilinkd/BLEConfig/blob/master/app/src/main/java/com/mobilinkd/bleconfig/BluetoothService.kt), [tnc3-firmware](https://github.com/mobilinkd/tnc3-firmware)
- [B.B. Link, BLE adapter for the Kenwood TH-D74/D75](https://github.com/islandmagic/bb-link), [kiss-ble-uart-tnc](https://github.com/tomasgeci/kiss-ble-uart-tnc)
- [LoRa APRS iGate (CA2RXU): tnc_utils.cpp, configuration.cpp, data_embed/index.html](https://github.com/richonguzman/LoRa_APRS_iGate), [LoRa APRS Tracker (CA2RXU): ble_utils.cpp, kiss_utils.cpp, configuration.cpp](https://github.com/richonguzman/LoRa_APRS_Tracker)
- [DL9SAU's T-Beam tracker: TTGO_T-Beam_LoRa_APRS.ino](https://github.com/dl9sau/TTGO-T-Beam-LoRa-APRS), [esp32_loraprs: config.h, loraprs_service.cpp, kiss_processor.cpp](https://github.com/sh123/esp32_loraprs)
- [benlink, library for the UV-PRO family's vendor Bluetooth protocol](https://pypi.org/project/benlink/)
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
