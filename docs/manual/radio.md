# The radios

How to add a radio, set it up and what to choose for each kind. Wiring of each radio and TNC: [`docs/RADIOS.md`](../RADIOS.md).

## A radio in NeoAPRS

A radio is one box in **Settings → Radio**: the radio with its TNC or modem, the way NeoAPRS reaches it, and what it may do on the air. Every station any radio hears is on one map and in one station book.

| Part | Meaning |
|---|---|
| Kind | Packet, Mercury or LoRa. Fixed when the radio is added; to change it, add a radio of the other kind and remove the old one. It says who hears the radio and what it may carry (a path, a digipeater, SmartBeaconing, short beacon intervals). |
| Type | The line of the list that matches the device, such as *KISS TNC* under Packet or *Sound card* under Mercury. Changeable within the kind; a radio keeps the values of a type it leaves. Where it stands alone (the box's **Radio type**, the log) the kind comes first: *Packet, KISS TNC*, *Mercury, sound card*. |
| Name | A short word the page calls the radio by: its tags, a station's Path box, the **Send on** lists. A radio with no name is called by its kind: "Packet", "Mercury", "LoRa", and "Packet 2" for the second of a kind. |

- A packet radio is heard by every classic APRS station, on VHF/UHF or HF. A Mercury radio is heard only by stations running the Mercury modem on the same frequency. A LoRa radio is heard only by LoRa APRS stations.
- With one radio only the tags of how a packet or a station came name it ("Packet", or its name). With several radios on, every tag, message, object and Monitor line says which radio it belongs to.

## The Radio group

Settings → Radio holds one box for each radio, in the order they were added, and **Add radio** last. The box is titled by its kind ("Packet radio", "Mercury radio", "LoRa radio", "Packet radio 2" for the second of a kind), or by its name when the station has several radios. The setup guide's Radio step shows the same boxes ([start.md](start.md#the-setup-guide)).

A box of a radio that is on holds, from the top:

- **Enable**, and with several radios **Name** and **Remove** ([below](#name-enable-remove));
- **Radio type**;
- **Path**, for a radio that sends ([below](#the-path));
- the status line ([The radio status](#the-radio-status));
- closed rows that open by their arrow, each where the type has it: **Spectrum** and **PSK Reporter** (a Mercury radio's), **Terminal**, **Timetable** (a radio whose frequency is chosen on its mark, [radio-control.md](radio-control.md#the-timetable));
- last **Set-up**: everything the type needs to reach the radio. A type shows only what it has.

Set-up has thin lines with a word where it holds more than one kind of row:

| Line | Holds |
|---|---|
| **Connection** | address and port of a program you run yourself |
| **Sound** | the sound card, or the sound from and to the radio |
| **Control** | Radio control and what comes with it |
| **Keying** | how the radio is switched to transmit, with **Test** |
| **Level** | **Tune** and the receive and transmit levels |

A type with only a port (a TNC on a serial cable) has no lines.

- Set-up is closed while the radio is connected. It opens by itself while the radio is not connected, when one of its settings has a complaint, and when the page leads you to something in it. The **PSK Reporter** row opens by itself for a complaint about its tick or frequency.
- The box of a radio that is off is its Enable alone (with Name and Remove).
- A box folds by the arrow before its name (remembered in this browser). A right click in the tab offers **Collapse all** and **Expand all**. A box opens by itself while its radio is on and not connected, when a setting is refused, and when the page leads you to it.

### Adding a radio

**Add radio** is a choice of type with an **Add** button beside it. Choosing a type adds nothing; **Add** adds the radio, opens its box, brings it into view and puts the keyboard on its Enable. A new radio is on. Fill in what its type asks for and watch its status line.

The list has five groups: **Packet, VHF/UHF**, **Packet, HF**, **Mercury (DATAC3)**, **LoRa**, and **Without a radio** (the [Dummy radios](#the-dummy-radios)). In a group, receive-only types come last. A type this installation cannot run is not offered: the Sound card of a Packet radio only on Linux and Windows and only where the installation carries Direwolf, and on Android only **KISS TNC** and the Dummy packet radio.

### Name, enable, remove

- **Enable** switches the radio on and off; its settings are kept while off. The Enable of the only radio that is on is greyed, with the hover text "The station's only radio that is on": a station keeps one radio on.
- **Name** and **Remove** are in every box once the station has more than one radio. The name is at most 8 printable ASCII characters, such as `20 m` or `Mobile`, saved when you leave the field or press Enter. Its placeholder is the label without a name. A name another radio has, or the name of a kind ("Packet", "LoRa 2"), is refused under the field.
- **Remove** asks twice: it reads **Really remove?** after the first press. It is off for the only radio that is on. A removed radio's packets and messages keep its name.

### The path

Each radio that sends has its own **Path**, under its Radio type: the digipeaters that may repeat what the radio sends to everyone (the beacon, the status, your objects and bulletins, Ask around, Local info, answers to queries). A message goes by it when nothing better is known for the station ([messages.md](messages.md#how-the-path-of-a-message-is-chosen)). A radio that only receives has none.

| Choice | Sends |
|---|---|
| **Default (WIDE2-2)** | on a Packet radio, whatever your symbol |
| **Default (WIDE1-1)** | on a Mercury radio, a LoRa radio and Packet on HF |
| **Direct only (no digipeaters)** | no digipeater |
| **Custom…** | a field of up to 8 calls separated by commas, each with an optional SSID: `WIDE1-1,WIDE2-1`. A path that is neither of the first two shows as Custom. |

- Default and Direct only apply at once; custom calls apply on Enter or when the field is left. Esc leaves the field unchanged. An empty custom field is Default again.
- The button beside the choice opens the [path builder](messages.md#the-path-builder), which starts from the path in force. **Use** applies the built path at once (the builder's **Default** is Default, no digipeater is Direct only, any other path Custom). It offers the digipeaters that radio heard, not those other radios heard.
- Its **Radio only** tick puts `RFONLY` at the end of the path, so no iGate puts what this radio sends on the Internet. The Path then shows as Custom with `RFONLY` last, also from Default (`WIDE2-2,RFONLY`). Each radio keeps its own tick.
- On a Mercury radio a packet too long for one frame is packed to fit, and two waiting packets can share a frame ([below](#the-mercury-radios-box)). A message of the full 67 characters always fits, whatever its path.
- To have your Mercury packets cross another station's [gateway](repeating.md#gateways) onto its other radio, put that station's call in your Mercury radio's path (`Q2GATE`, or `WIDE1-1,Q2GATE`).
- The way back through a gateway: [repeating.md](repeating.md#messages-and-their-answers).
- Setting `radio/<id>/path` holds the calls, `DIRECT` for direct only, and is empty for Default: an empty path is never "no digipeaters".
- Default is `WIDE2-2` for every symbol. A moving station that wants the other usual path chooses Custom and types `WIDE1-1,WIDE2-1`.

### What goes on which radio

Each thing the station sends of its own has its own **Send on** list of the radios that can send, in the row of the button that sends it:

- the beacon, under the Beacon choice of the My station tab ([beacon.md](beacon.md#the-beacon-on-several-radios));
- the status report, under the Status choice of the same tab;
- Ask around, before Ask in the Nearby tab; Local info, before Ask in its box of the Objects tab;
- each object, in its form in the Objects tab ([objects.md](objects.md)); each bulletin, in the Post box of the Bulletins tab ([bulletins.md](bulletins.md)).

Email goes on one radio, chosen before **Send**, **Check email** or **Add** in the Email tab ([email.md](email.md#which-radio)).

- Where a thing may go on several radios at once (all but Ask around), the list ends with **All radios**. A choice of some radios but not all, kept from earlier ticks, is one entry named by its radios until you pick another.
- With one radio that can send on, everything goes on it and no list is shown.
- With several, each thing goes on the radios chosen for it that are on, and on none while none of them is.
- A radio you add or switch on stops nothing: what went on the radios that were on goes on there. A new radio starts with its beacon alone. A new object or bulletin starts with the radios of the one you saved last.
- A message to a call no radio heard, and a text to `CQ`, `ALL` or `QST`, go on the radio that can send whose box is highest in the group ([messages.md](messages.md#the-radio-of-a-message)).

## What each radio does, and what the station does once

Each radio has its own:

- **beacon choice**: **Send on** in the Beacon group of the My station tab, while several radios are on ([beacon.md](beacon.md#the-beacon-on-several-radios)).
- **antenna**: power, height, gain and direction, its line under the Antenna heading of the My station tab, which its beacon carries as PHG ([beacon.md](beacon.md#power-height-and-gain-phg)).
- **beacon interval in force**: the station has one interval; a radio with a floor raises it to that floor. A fixed station's beacon on a Mercury or LoRa radio goes at most every 30 minutes; a moving station's on a LoRa radio follows SmartBeaconing, as on a packet radio on VHF. A packet radio on VHF or UHF keeps the interval you chose; one on HF is held to 30 minutes like Mercury. Every timed send has a random pause: up to 30 seconds on a packet radio on VHF or UHF, up to 5 minutes on HF, Mercury and LoRa ([beacon.md](beacon.md#the-random-pause)).
- **path**: its **Path** ([above](#the-path)). The way to each station is learned for each radio apart ([messages.md](messages.md#how-the-path-of-a-message-is-chosen)). What is Radio only goes with `RFONLY` after the path ([Radio only](messages.md#radio-only)).
- **digipeater**: the Digipeater group of the Repeating tab has a choice **Disabled**, **Fill-in** or **Wide** for each Packet radio on VHF or UHF, and a choice **Disabled** or **Enabled** (Fill-in at the slow pace) for each Mercury radio, LoRa radio and Packet radio on HF that is on ([repeating.md](repeating.md#the-digipeater)). A packet reaches one radio from another only through the station's [gateway](repeating.md#gateways), which the Gateway group of the same tab makes.
- **status line, statistics and Terminal**, and what it heard of each station: when, by which route, and the path that reaches it.

The station has once: the call, position and symbol, the comment, the beacon interval, the GPS and SmartBeaconing, the status text and its interval, **RX only**, Internet (APRS-IS) (whose **Send what I hear** gates what every radio hears) and the alerts.

A message goes on one radio: the one you choose in the station's Path box, else the radio that heard the station lately ([messages.md](messages.md#the-radio-of-a-message)). An ack or an answer goes back on the radio the message came in on.

A radio that only receives (a Yaesu FTM, the LoRa iGate on USB) is left out wherever the page offers a choice of radio. Beside one other radio there is no **Send on** and no radio to choose in a station's Path box. A message heard only on it is acked on the radio a message to that station would take; a query heard only on it is not answered.

## The types

A new installation has no radio. Add each with its type: **Add radio** under the boxes (in the setup guide's Radio step too), or `neoaprs db radios add TYPE`. The kind follows from the type.

### A TNC on a serial port

For: a radio with a KISS TNC inside (Kenwood TH-D74, TH-D75, Mobilinkd TNC3 and TNC4, NinoTNC, TNC-Pi), or a TNC on a serial cable or over Bluetooth.

Choose the type of the TNC under **Packet, VHF/UHF**, or under **Packet, HF** for a TNC on an HF radio:

- *KISS TNC*: a TNC that is in KISS when switched on.
- *TM-D710, TH-D72* or *TH-D7, TM-D700, TNC-2* (the Kenwood radios of these names, the TS-2000, the TNC-2 and its clones), or *Kantronics KPC-3+*: a TNC that NeoAPRS puts into KISS itself ([The TNC type](#the-tnc-type)).

Then **Port** and, only when the TNC's manual says so, **Speed** (a NinoTNC needs 57600). On Linux the Port may stay *find automatically*. On Windows and macOS pick the port from the list or press **Find my radio** ([below](#find-my-radio)). A port is a device, or a `socket://`, `ble://` or `bt://` address.

- **On HF** (a type chosen under **Packet, HF**, classic APRS at 300 baud): held as a Mercury radio is: beacon every 30 minutes at the most often, a random pause of up to 5 minutes before what goes by the clock, a pause before each retry of a message, no SmartBeaconing. Its frames go by `WIDE1-1` while its path is Default. Every type above and *Direwolf* are under both headings.
- The box's **Radio type** adds the band after the type: *Packet, KISS TNC (HF)*. Choosing the same type under the other heading moves the radio to the other band.
- Works when the status line says *connected* and "Last packet 2 min ago". A TNC in KISS says nothing until it hears a packet.

### Your own Direwolf or soundmodem

For: a program you run yourself that speaks KISS on the network: Direwolf, UZ7HO SoundModem or QtSoundModem, a serial server such as `ser2net`.

Choose *Direwolf* under Packet (for a sound modem too), then **Address** (the computer it runs on, `127.0.0.1` for this one) and **Port**: Direwolf listens on 8001, the sound modems on 8100 (their KISS port, not their AGW port). Works when the status line says *connected* as soon as the program answers. NeoAPRS writes only KISS frames to it and opens the line again whenever it drops.

### Sound card

For: a radio on a sound-card interface (Digirig, AIOC, SignaLink, a USB sound card, the radio's own USB audio) with no TNC of its own: an FM radio on VHF or UHF, or an SSB radio for classic APRS on HF. On Windows and Linux NeoAPRS carries and starts Direwolf. The sound card is not a TNC: opening its serial port as one would key the transmitter.

On a Mac there are no *Sound card* types under Packet: run Direwolf yourself ([`docs/RADIOS.md`](../RADIOS.md#your-own-direwolf)) and add a radio of the type *Direwolf* with **Port** 8001; the same holds for a Direwolf of your own anywhere.

On Windows and Linux NeoAPRS carries Direwolf. Choose *Sound card, 1200* under **Packet, VHF/UHF** (FM radio), or *Sound card, 300* under **Packet, HF** (SSB radio on HF, usual dial 10.1476 MHz USB). Set-up holds:

- **Sound card**, the interface's card, proposed for you. When no card could be the radio's, the radio waits for one rather than play to the computer's speakers. A card is one radio's: a card a Mercury radio holds is refused, and the other way round.
- On Linux with PipeWire or PulseAudio the sound is two choices, **Sound from the radio** and **Sound to the radio**. Each lists the sound cards and the desktop's own sound devices by the names its sound settings show, devices you made yourself too. A device of more than two channels is also offered one channel at a time (*Rubix44, channel 1*): choose the radio's, and nothing else on the device is mixed in. When a chosen device is gone the radio waits, as for a card that is not there, and never plays to the loudspeakers.
- **Radio control**, **None** unless you choose your radio's model and its **CAT port**, or your own rigctld or flrig: NeoAPRS then reads the radio's frequency for the status and can key the radio by its commands ([radio-control.md](radio-control.md)).
- **Keying**, proposed from what is plugged in: the CM108 pin of an AIOC, RTS of the interface's own serial port (a Digirig), else VOX. On Linux the lines of serial ports on one USB hub with the sound card come first in its list. With a Radio control the list ends with **By the radio's control**, and for a model **RTS of the CAT port** and **DTR of the CAT port** ([keying by the control](radio-control.md#keying-by-the-control)). **Test** keys the radio for a second.
- **Tune**: ten seconds of Direwolf's two tones, for the audio level or finding the radio's sound card.
- **Transmit level**: where the sound card has a playback level of its own, a slider from 0 to 100 %; else Direwolf's own level, from -20 to 0 dB with **-** and **+**. A radio whose Direwolf level you moved off 0 dB keeps **-** and **+** until it is back at 0 dB and you open the box again; then the slider is there. Until the radio has run once since NeoAPRS started, the row shows neither.
- **Receive level**: the level of the audio arriving now, on a bar with its good range in green; a packet should reach the green, and with the radio off the bar is empty. The bar follows the audio ten times a second. Where the sound card has a capture level of its own, its slider stands before the bar.

The two sliders are the sound card's own levels, the ones the desktop's sound settings move too (Linux and Windows; a card without such a control has no slider). Each starts where the card is.

Once moved, NeoAPRS keeps the value and sets it again at each radio start. A radio set to a sound card another radio is using leaves that card's levels alone. A slider changes nothing else: Direwolf is not restarted, and the card's own mute or automatic gain stay (with automatic gain on, the receive slider does less). Several presses of **-** and **+** in a row make the radio stop listening once, when you stop pressing.

- Each transmission: 300 ms of flags from the moment the radio is keyed, the packet, then 200 ms of flags before the radio is let go. Keyed by the radio's control the first flags last 400 ms.
- On Linux a radio keyed by RTS or DTR is not keyed while its modem starts: the keying line is held off first. When another program holds the sound card, the status line says *Sound card in use by another program* and the modem starts by itself once the card is free. A sound card that does not open is tried again without keying.
- **On HF** (*Sound card, 300*): 300 baud modem, tones 1600 and 1800 Hz, seven decoders 30 Hz apart, so a station up to about 100 Hz off the dial is still decoded; the status line says *AFSK300*. Held as under the TNC above: frames by `WIDE1-1` at Default. A radio with a Radio control has its frequency on its mark in the top bar ([radio-control.md](radio-control.md#the-frequency-on-the-radios-mark)).
- Works when the status line says *connected* and a packet Direwolf decodes is on the map a moment later.

### The Mercury modem

For: a radio with a sound card or interface (Digirig, SignaLink, the radio's own USB audio), to reach stations running the same modem: most often an SSB radio on shortwave, but through any radio's audio on any band (6 m, 2 m, FM too). The modem comes inside NeoAPRS, which starts and stops it.

Choose *Sound card* under Mercury (DATAC3). **Sound card** and **Keying** are chosen for you; check they are the radio's. Tune the radio to a dial of **Suggested frequencies**, or choose your radio's model in **Radio control** and pick the dial on the radio's mark in the top bar ([radio-control.md](radio-control.md)). Only stations on the same modem and frequency hear each other.

Works when the status line says *Listening*, then the signal-to-noise ratio of each frame heard: "DATAC3 · Listening · Last packet 2 min ago · SNR 3 dB". Details: [The Mercury radio's box](#the-mercury-radios-box).

### Your own Mercury

For: a Mercury you start yourself, such as Rhizomatica's Mercury for Windows, which keys the radio and has the sound card itself.

Choose *Your own program* under Mercury (DATAC3), then **Address** (the computer it runs on, `127.0.0.1` for this one) and **Port**, its KISS port: 8100 unless started on another. Its control port must be 200 above (8300 for 8100), as Mercury has them unless told otherwise; so the Port is at most 65335. The box has no sound card, keying, tune, level or spectrum: those are your Mercury's. **Radio control** is there, for the frequency alone: a model on a CAT port of this computer, or your rigctld or flrig ([radio-control.md](radio-control.md)).

- NeoAPRS starts no Mercury for this radio and never keys the radio itself; a Radio control that does not answer holds back no frame.
- It is a Mercury radio in every other way: the slow pace of the beacon, packed frames, no frame while your Mercury transmits or hears another station, PSK Reporter.
- Your Mercury must run DATAC3, the mode of every station NeoAPRS talks to; NeoAPRS does not ask its version.
- Works when the status line says *Listening* as soon as your Mercury answers on its control port. Until then the radio waits and the line says *The Mercury program does not answer*: start your Mercury, or check Address and Port.

### A LoRa APRS board

For: an ESP32 board with a LoRa chip (LilyGO LoRa32 or T-Beam, Heltec WiFi LoRa 32) running the CA2RXU iGate or Tracker, DL9SAU's tracker or esp32_loraprs. A LoRa radio hears only LoRa APRS stations, on 433.775 MHz in Europe.

Three types of the kind LoRa:

| type | for | what to fill in |
|---|---|---|
| *Device on Wi-Fi* | the CA2RXU iGate on WiFi, its TNC server set to KISS | **Address**: the board's address, which you type (nothing opens until then); **Port** 8001 |
| *Device on USB or Bluetooth* | the CA2RXU Tracker's TNC image, the CA2RXU iGate's TNC on USB, DL9SAU's tracker, esp32_loraprs | **Port**: the serial port, or a `bt://` or `ble://` address |
| *iGate on USB (RX only)* | the CA2RXU iGate on USB as it comes, its TNC off | **Port**. Only receives: nothing is ever sent on it, and it is left out of every choice of radio ([above](#what-each-radio-does-and-what-the-station-does-once)) |

- Set the board to KISS. A board left in TNC2 text is heard and sends nothing; its status says "The board sends text lines: set it to KISS". A CA2RXU Tracker on classic Bluetooth is turned to KISS by NeoAPRS itself.
- On the CA2RXU iGate: *LoRa Tx* on, or what you send goes nowhere; a callsign of its own, or *Accept own frames*; the *APRS bridge* off.
- The frequency and LoRa settings (433.775 MHz, SF12, 125 kHz in Europe) are set on the board, not here.
- Our frames go by `WIDE1-1` while the radio's path is Default. A fixed station's beacon goes at most every 30 minutes, each timed send with a random pause of up to 5 minutes; a moving station follows SmartBeaconing.
- A frame over 250 bytes (252 of text, 256 of KISS with escapes) has its comment shortened, or is not sent.
- Its digipeater is **Disabled** or **Enabled** (Fill-in at the slow pace) in the Repeating tab, **Disabled** at the start ([repeating.md](repeating.md#the-digipeater)). A packet from another radio reaches it only through a [gateway](repeating.md#gateways).
- A board on USB is never searched for: choose its port.
- Works when the status line says *connected*. Packets come with their signal where the board gives it: the CA2RXU iGate on the network, DL9SAU's tracker, esp32_loraprs and the iGate on USB; the CA2RXU Tracker gives none. [`docs/RADIOS.md`](../RADIOS.md) has each firmware's settings.

### A Yaesu FTM, or a TNC that has no KISS

For: a Yaesu FTM-100, FTM-400 or FTM-500 on the data cable that comes with it (the FTM-300 has not been tried), or a TAPR TNC-2 (or clone), a Kantronics or an AEA PK-232 left in its own monitor mode. They print what they hear as text and cannot be sent through.

Choose *Yaesu FTM, receive only* under Packet (for a TNC in monitor mode too), then **Port** and **Speed** (9600 for an FTM). On the FTM set Setup → DATA → COM PORT SETTING to OUTPUT PACKET at 9600. Settings: [`docs/RADIOS.md`](../RADIOS.md).

- What the radio hears is on the map; with **Send what I hear** on, the station gates what it hears to APRS-IS. NeoAPRS writes nothing to the line, not even a carriage return.
- The radio is never a message's, beacon's, object's or bulletin's: no Path row, no row in the Repeating tab, left out of every choice of radio ([above](#what-each-radio-does-and-what-the-station-does-once)). It has no **Find my radio**.
- While it is the only radio on, nothing is sent and the switch at the top right of the page reads **RX only**.

### The Dummy radios

A Dummy is a radio that is not there: NeoAPRS makes up the traffic itself, around your position (around Helsinki until you set one), on any system, with no port, nothing on the air. One for each kind.

- Every call is made up on the prefix Q (`Q1ABC`, `Q3TKU`), which no country has.
- What you send to a Dummy is swallowed. Its status line says so in a muted pill, its stations have the tag **Dummy**, and the header's radio mark is dashed while every radio is a Dummy.
- Switch a Dummy off or remove it and what it made up goes: the stations only it heard, their tracks and weather, its packets and the messages of its stations. A station a real radio heard too stays.

#### The Dummy packet radio

*Dummy packet radio*:

- A few stations that stay (a house, a club, a cottage), three cars and a walker on routes round the position, a weather station that reports every 5 minutes, two digipeaters that repeat the others, two objects, a bulletin now and then and a status. Something is on the air within half a minute, then a few packets a minute.
- The stations that take messages answer: a message to one is acked after a moment and answered with "Hello from the dummy radio".
- The club station Q1CLB answers local info, with its categories 70 cm repeater and Food ([objects.md](objects.md#asking-for-local-info)).
- A digipeater is heard now and then repeating a beacon of yours.
- Status line: **Dummy radio: made-up traffic, nothing goes on the air**.

#### The Dummy Mercury radio

*Dummy Mercury radio*: APRS over HF with no radio and no other station on the air.

- Six fixed stations at their own places whatever your position (Turku, Kuopio, Oulu, Stockholm, Hamburg, Warsaw), each beaconing every half hour to an hour, every frame direct; the first beacons come within two minutes.
- Q3TKU in Turku answers a message: an ack about eight seconds later and "Hello from the dummy Mercury radio" after it. The others take messages and stay quiet.
- On Linux your own frames are played through the computer's speakers as the modem's real audio; nothing is keyed. On Windows it runs without the sound.
- Its mark in the top bar has a frequency and the suggested frequencies in its menu, as a radio with a Radio control has ([radio-control.md](radio-control.md#the-frequency-on-the-radios-mark)).
- Status line: **Dummy Mercury radio: made-up distant stations, your frames on the speakers, nothing goes on the air**.

#### The Dummy LoRa radio

*Dummy LoRa radio*: a few made-up LoRa APRS stations round your station, among them an iGate that repeats your beacon. Your frames go by `WIDE1-1`, as on a real LoRa radio.

## The port

A radio on a serial line has one choice, **Port**, in its Set-up: setting `radio/<id>/port` (`neoaprs db set radio/1/port ...` for radio 1).

| port | what it is |
|---|---|
| a serial port | `/dev/ttyUSB0`, `/dev/brainbox_3`, `COM3` or a macOS `/dev/cu.*` port |
| `socket://host:port` | KISS over TCP (`tcp://host:port` too), such as a bridge made with `ser2net`. Works with every TNC type |
| `bt://AA:BB:CC:DD:EE:FF` | Linux and Windows: a Bluetooth radio or TNC paired with the computer, listed by its name. `bt://AA:BB:CC:DD:EE:FF/2` names the RFCOMM channel. No COM port, no `rfcomm bind`, no root |
| `ble://AA:BB:CC:DD:EE:FF` | a Bluetooth LE KISS TNC (Mobilinkd TNC4 in LE mode, the LoRa APRS tracker, the PicoAPRS V4 in its LE mode and the like). `ble://AA:BB:CC:DD:EE:FF/nus` names the profile (`mobilinkd` or `nus`) or a GATT service by its UUID. The downloads have Bluetooth LE; an install with pip or uv needs `pip install 'neoaprs[ble]'` or `uv tool install 'neoaprs[ble]'`. On macOS the address is the UUID the system gives the device |

The Port choice offers *find automatically* on Linux (*not set* on Windows and macOS, and for a LoRa board), the ports the system lists, the paired Bluetooth devices that have a serial port (by name, Linux and Windows), and *Other...* for a typed path or `socket://` or `ble://` address (a Bluetooth LE device is never listed). **Refresh** asks again. Beside an automatic port it says `found: PORT` when NeoAPRS has found the radio before. A port another radio of the station is set to is refused, with that radio's name.

- **Network port** (`socket://`, or a type with Address and Port): no speed, never searched for. Only KISS frames are sent, so there is no keep-alive check. A connection that closes is a dropped line and is opened again after the back-off.
- **Bluetooth port**: no speed, never searched for or opened to list it. NeoAPRS uses the serial channel the radio lists and no other; a radio whose list cannot be read is tried again later ([which channel](../RADIOS.md#which-channel)). A link that drops is opened again like any other and the log says how it was lost, and when the device does not answer at all. On macOS use the paired device's `/dev/cu.*` port ([`docs/RADIOS.md`](../RADIOS.md#bluetooth)).
- **Bluetooth on Windows**: pair the device in Windows first (Settings, Bluetooth & devices). It then appears in the Port list as *Bluetooth: NAME* and NeoAPRS connects to it directly; the two COM ports Windows made for it are not offered beside it. A radio already set to one of those COM ports keeps working; the one that reaches no device (the computer's incoming port) says to choose another. Status lines when the device cannot be reached:
  - *Another program has the port: close it*: a terminal, APRSIS32 or a rig program has the COM port open.
  - *The device does not answer: switched off, asleep or out of range*: switch it on, wake it or bring it nearer; NeoAPRS keeps trying.
  - *The device is not paired with this computer*: pair it in Windows again.
  - *The device refused the connection*: its serial port is busy (a phone app has it) or it offers none on that channel; close the phone app.
  - *The port could not be opened*: anything else; the log has Windows' own words and number.
- **Bluetooth LE port**: not paired like a classic device; NeoAPRS looks for the device by its address when the port is opened and uses the KISS service it finds. A device that another program or a phone is connected to cannot be reached: LE allows one connection at a time.
- **Virtual COM port on Windows** (com0com, hub4com, VSPE) is listed by its name alone. NeoAPRS never picks one by itself, for keying or in Find my radio, since it may be another program's; choose it and it is opened like any port. It needs a COM name (`COM5`): a com0com pair keeps `CNCA0` and `CNCB0` until you give it COM names in its setup.
- **Serial port**: speed in baud, 8N1. Empty means the type's own, 9600 for every serial type. A NinoTNC needs 57600; the Mobilinkd and the TH-D74/D75 ignore it.
- DTR and RTS are set low as soon as the port is open, because a sound-card interface keys the transmitter on RTS.

## Finding the radio

With no port given, on Linux NeoAPRS listens to all ports that match setting `serial/pattern` at the same time, for as long as it takes, for the one that sends KISS frames. The default pattern is `/dev/serial/by-id/* /dev/ttyUSB* /dev/ttyACM*` (separated by spaces). One radio searches at a time; a second radio with no port waits, and its status says so.

- A TNC in KISS mode sends nothing until it hears a packet: on a quiet band the search takes long.
- With a TNC type that can be asked (Kenwood, Kantronics) a carriage return is sent to every port after 10 seconds of silence; a TNC in command mode answers and is switched to KISS. With any other type the ports are only listened to.
- Skipped: a port another program or radio holds, and a development board known by its USB ids (ESP32, Arduino, Raspberry Pi Pico and similar), whose console resets the chip when the port is opened. The log says which were left out and why. A port named in a radio's Port or in `--port` is never left out.
- The port found is remembered and tried first next time. A port is opened once at a time: a radio's own retry, the search and Find my radio wait for each other, and listing the ports opens none. A port that cannot be opened is followed by the search; a line that drops is opened again after 5, 10, 20, 30 seconds.
- `serial/skip` lists ports the search never opens (a rotator's adapter, the GPS receiver of a moving station), separated by commas. A pattern of your own such as `/dev/brainbox_*` is set with `neoaprs db set serial/pattern "..."`. Neither is on the page.

On Windows and macOS NeoAPRS listens to no port it was not told of, because it could write into a GPS or a rig interface that keys a transmitter. The radio is the port you chose, the one remembered, or the one **Find my radio** finds when you press it. A COM port that another program has open is reported as in use by another program.

## Find my radio

**Find my radio** is in the Set-up of a radio on a serial line, in the Settings tab and the setup guide's Radio step alike. It finds the port, speed and TNC type by itself and puts them in that radio's settings like any other change (no toast, no Undo). Linux, Windows and macOS. Nothing happens unless you press it.

- **Linux**: the ports of the search above one after the other (the by-id name first), then the paired Bluetooth devices. Ports of development boards, those `serial/skip` names and those another program or radio holds are left out.
- **Windows**: the COM ports the system lists, USB adapters first, then the paired Bluetooth devices by name, last because connecting can take seconds. A COM port another program has open is passed over, with "in use by another program" in the log.
- **macOS**: the `/dev/cu.*` devices in the same way.
- Each serial port is opened at 9600, 57600, 19200, 38400, 115200, 4800 and 1200 baud in turn, listened to for a second, sent one carriage return and listened to 1.5 seconds more: a port nobody answers on costs about 18 seconds.
- It stops at the first answer. A TNC that sends a KISS frame is *KISS TNC*. A TNC that answers the carriage return with text is in command mode, and the Kenwood and Kantronics types are tried on it in turn. Nothing is sent to the air.
- The toast says which port at which speed it is trying, with **Cancel**; with several radios on it names the radio. One search runs at a time, and the other boxes' buttons are off meanwhile.

## The radio status

Each box of a radio that is on has one line under its Radio type and Path.

- A coloured state word: *stopped*, *connecting*, *connected*, *waiting*, *silent*; a Dummy shows a muted **Dummy** pill.
- Then one plain line: "Last packet 2 min ago" (*No packet yet* before the first), "Searching for the radio…", "Connecting…", "Not connected" with the reason, or since when a silent radio said nothing. A modem radio's line starts with its mode and state: "AFSK1200 · Listening · Last packet 2 min ago", "DATAC3 · Listening · Last packet 2 min ago · SNR 3 dB". The second part, after the mode, reads *Transmitting…*, *Channel busy, waiting*, *Tuning…*, *Keyed* or *Changing frequency…* while that is so, else *Listening*; while the Radio control does not answer, **Radio control: silent** is added.
- Hover text: the counts (packets heard, bytes in and out, digipeated).
- A port that takes no data (a write waits more than 2 seconds) shows the radio as waiting, with "The port takes no data: nothing went through in 2 s", until something goes through or comes from the radio. Frames are still handed to it meanwhile.
- Under it, damaged frames from the radio since NeoAPRS started ("12 damaged frames"); with none the line is empty. A damaged frame was spoilt on its way from the radio (cut short, zeros for bytes, start lost). It is no packet: counted, logged, shown in the Terminal, and goes no further (not the map, Packets tab, a digipeater, a gateway or the Internet).
- **Terminal**, a closed row, shows the latest 100 lines of what the TNC saw and did, in your browser's time.

## The Mercury radio's box

No port, speed or host. Under its status line:

- **Spectrum**, a closed row: the radio's audio from 300 to 2700 Hz as a waterfall, with the call and SNR of each station heard where its frame ended and a mark at the edge for your own transmissions. Under it **Receive level**, a bar with its good range in green, with the slider of the sound card's own capture level before it where the card has one. **Monitor** in the map's menu shows the same larger ([the monitor card](page.md#the-monitor-card)). Both are full at once, the card as far back as it is tall (up to ten minutes).
- **PSK Reporter**, the next row: **Enable** and, without a Radio control, **Frequency** ([below](#psk-reporter)).

**Set-up**, last, closed once the radio works, parted into **Sound**, **Control**, **Keying** and **Level** ([above](#the-radio-group)):

- **Sound card**: chosen among the cards the modem finds (hold the pointer over one for its id); **Refresh** reads the list again. On Linux with PipeWire or PulseAudio it is two choices, the sound from and to the radio, as in the Sound card radio's box. NeoAPRS proposes the one USB sound card that records and plays, else the system's default device, and stores it when none is set. A card another radio holds is refused.
- **Radio control**, after the sound card: your radio's model with **CAT port** and **Speed**, or your own rigctld or flrig, with **Test** beside it. The frequency is shown and chosen on the radio's mark in the top bar ([radio-control.md](radio-control.md)).
- **Keying**: *The radio keys itself (VOX)*, *CM108 sound chip*, RTS or DTR of a serial port (on Linux those of ports on one USB hub with the sound card first), or a keying of a Radio control ([keying by the control](radio-control.md#keying-by-the-control)). Proposed: RTS of the one USB serial port of an interface when the sound card is a USB one, else VOX. The keying port's other line is low while NeoAPRS runs, so an interface supplied from that line needs a supply of its own.
- **Test**, beside Keying, keys the radio for a second; the line says *Keyed*. With VOX it sends the tuning tone for that second.
- **Tune** keys the radio and sends a steady tone for ten seconds, for an antenna tuner, the audio level or finding the radio's sound card; a second press, on **Stop**, ends it. No frame of yours goes out under the tone. Refused while a frame is on the air or the channel is busy.
- **Transmit level**: how strong the modem's audio is to the radio, -20 to 20 dB. Press **-** or **+** while Tune runs and watch the radio's ALC: it should hardly move. **Peak** turns orange at 0 dBFS, where the sound card clips. Slider and **-**/**+** rules as in the [Sound card box](#sound-card).
- **Suggested frequencies**, last: a button **Show** opens the dials the project suggests, a line for each band (*40 m 7.0410 MHz USB*). They are not read from your radio and are not a setting. NeoAPRS fetches them a minute after it starts, at each update check and when a page shows this row, at most once in 15 minutes ([privacy.md](privacy.md)). With a Radio control the row is not there: the same dials are in the menu of the radio's mark.
- Test and Tune are off while the station is RX only and while the modem is not running.

The status line says what you can act on: the mode, *Listening*, *Transmitting…*, *Channel busy, waiting* while another station's signal is on the channel, *Tuning…* or *Keyed*, the last packet and the SNR of the latest frame.

Mercury stations share one frequency and take turns:

- While the channel is busy your frames wait, at least as long as another station's frame takes, at most 12 seconds. When the channel reads busy again and again with nothing to decode, the 12 seconds are for the whole run: noise that looks like a signal does not hold your messages long.
- Once clear, a frame waits a random moment more, up to two frames' time. After a frame of your own it waits one frame's time longer, so the other station can answer. An ack waits least.
- Order: acks, messages, what is passed or repeated, the beacon. A frame that has waited longer than it is of use (a minute for a message) is not sent, and the Terminal says so.

Lines that say what is in the way:

- **Keying device could not be opened: choose another way of keying**: the keying device of the radio cannot be opened; choose another in the Keying part of Set-up.
- *Sound card could not be opened: choose another*: the modem is tried again after a while with the card chosen then.
- *Sound card in use by another program* (Linux): the modem waits and starts by itself once the card is free.
- *Keying port in use by another program*: the keying serial port is open in another program (a Mercury, a rig or CAT program you started). Close it; NeoAPRS tries again after 5, 10 and 20 seconds, then every 30 seconds while the radio is on.
- *Keying port not found*: the port is not there (unplugged, or another number). Plug the interface in or choose the port again in **Keying**.
- *Another program is already using the modem's ports*: a program listens where NeoAPRS starts its Mercury, most likely a Mercury you started yourself (the one NeoAPRS starts listens on this computer only, so a second NeoAPRS is no such program). NeoAPRS starts no second one beside it and sends it no frame. Close that program, or choose [*Your own program*](#your-own-mercury) as the type.
- *Mercury hears nothing (its receive side stalled): it is started again shortly*: NeoAPRS restarts it, never while it transmits and at most every 10 minutes; after three restarts in an hour the line says *Mercury hears nothing, even after restarts: switch the radio off and on again*.

A radio whose Mercury is not running sends nothing and is not shown connected: what was due waits. On Linux it is not keyed while the modem starts ([above](#sound-card)).

- Its frames go by its [path](#the-path), `WIDE1-1` at Default. What is Radio only (Ask around, Local info, a station marked Radio only) goes with `RFONLY` after the path. The way back through a gateway: [repeating.md](repeating.md#messages-and-their-answers).
- Its beacon goes at most every 30 minutes, each timed send with a random pause of up to 5 minutes. It has no SmartBeaconing: a moving station's Mercury beacon says where it is now.
- A packet too long for the modem's frame is packed ([below](#packed-frames)).
- On macOS the system asks once whether NeoAPRS may use the microphone (its sound input). Allow it, or the radio hears nothing.

### Packed frames

A Mercury frame carries 123 bytes, and each call of a path takes 7. Only NeoAPRS speaks APRS on Mercury, so a packet too long for one frame is packed (calls and message written shorter) and goes whole.

- A packet that fits as it is goes as it is. Two packets waiting at the same moment that fit together share one frame.
- A message of 67 characters, the most a message has, always fits.
- Where a long passed packet still does not fit, the oldest calls it already went through are left out of its path. The Packets tab marks it with a dotted mark ([the Packets tab](page.md#packets)).
- A beacon, status or object that does not fit even packed is sent with the end of its comment cut, and the log says so.
- A NeoAPRS older than the one that packs cannot read a packed frame and drops it: every Mercury station should run the latest NeoAPRS.

### PSK Reporter

Open the row **PSK Reporter** and tick **Enable**. Without a Radio control, choose the **Frequency** the radio is tuned to: a suggested dial, or **Other** and the number in MHz (always USB). With one, there is no Frequency: each report carries the frequency the radio was on ([radio-control.md](radio-control.md#psk-reporter)). Every station the radio hears then shows on the map of [pskreporter.info](https://pskreporter.info/pskmap) as heard by you, under the mode *NEOAPRS*, with "Using: NeoAPRS <version>".

The row's status reads **Off**, **Nothing to report yet**, "Last report {time} · {n} stations", **Sending failed at {time}**, or **Held back:** no call set, the station has no position, or no frequency known.

- Only a station heard directly is reported: not one that came through a digipeater, a gateway or the internet, and never your own call.
- The station is placed where its packet says, or where your radio heard it last; your own place is your station's position. Without a position of your own nothing is reported.
- A station is reported at most once every five minutes on a band; reports go out together about every five minutes.
- It works while the station is RX only, and without either tick of Internet (APRS-IS).
- Untick it, or leave the frequency empty on a radio without a control, and nothing is reported.
- While it is ticked, the arrow of its status row opens a list of the stations reported since NeoAPRS started (the newest 200 reports, the newest at the bottom): time, call, frequency, SNR. Until one went it says *No station reported yet.*

## Radio control

A Sound card radio of either kind (Packet or Mercury) and *Your own program* under Mercury can have a **Radio control**: your radio's model on its CAT port, run through the rigctld NeoAPRS carries, or a rigctld or flrig you run yourself. NeoAPRS then reads and sets the radio's frequency, shows it on the radio's mark in the top bar, and can key the radio by its commands: [radio-control.md](radio-control.md).

## The TNC type

The type of a packet radio (key in brackets, as `neoaprs db radios` shows it) says what, if anything, is written to the TNC to put it in KISS, whether the TNC is asked if it is there, and how it is reached. Choose it when you add the radio (setup guide, Settings → Radio, or `neoaprs db radios add TYPE`). A device that needs nothing is sent nothing.

| type | for | to enter KISS (wait after each step) | to leave | asked if it is there |
|---|---|---|---|---|
| *KISS TNC* (`kiss`) | Mobilinkd TNC3 and TNC4, NinoTNC (speed 57600), TNC-Pi, TNC-X, Kenwood TH-D74 and TH-D75 with KISS switched on at the radio (TH-D74: `[F]` then `[TNC]`; TH-D75: `[F]` then `[LIST]`), any TNC that is in KISS when switched on | nothing | nothing | no |
| *TM-D710, TH-D72* (`kenwood-d710`) | Kenwood TM-D710A/E/G/GA/GE, TH-D72A/E | `TC 1` (1 s), `TN 2,0` (3 s), `HBAUD 1200` (1 s), `KISS ON` (1 s), `RESTART` (1 s), each ended by a carriage return | `C0 FF C0` | yes; the check enters again with the whole sequence |
| *TH-D7, TM-D700, TNC-2* (`kenwood-tnc2`) | Kenwood TH-D7, TM-D700, TS-2000; TAPR TNC-2 and the MFJ-1270B/1274/1278 and PacComm clones | `\rKISS ON\rRESTART\r` (3 s) | `C0 FF C0` | yes |
| *Kantronics KPC-3+* (`kantronics`) | Kantronics KPC-3+ | `\rINTFACE KISS\rRESET\r` (3 s) | `C0 FF C0` | yes |
| *Direwolf* (`kiss-tcp`) | Direwolf (8001), UZ7HO SoundModem and QtSoundModem (8100) | nothing | nothing | no |
| *Yaesu FTM, receive only* (`tnc-text`) | a Yaesu FTM-100, -300, -400 or -500 with its data port on Output PACKET, a TAPR TNC-2, Kantronics or PK-232 left in its own monitor mode | nothing, ever | nothing | no |

- **RX only** (*Yaesu FTM, receive only*): nothing at all is written to the line, not even a carriage return, and no frame is sent on it ([above](#a-yaesu-ftm-or-a-tnc-that-has-no-kiss)). The text it prints of each packet is read in every form a TNC-2, Kantronics, PK-232 and Yaesu print, and a 7-bit line with parity is recognised by itself. Settings: [`docs/RADIOS.md`](../RADIOS.md#yaesu-ftm-receive-only).
- **A TNC that is not asked** (*KISS TNC*, *Direwolf*): only KISS frames are written. No keep-alive check and no silent state; the open line is all NeoAPRS can know of the radio.
- A TNC in command mode that sends text is told in the radio status; it is not answered. The TH-D74 and TH-D75 have no command mode and cannot be asked: put them in KISS at the radio.
- The wait after the last step is the settle time: what the TNC says meanwhile is thrown away and no frame is sent.
- The TNC-2 sequence is the one the Kenwood TNC-2 takes; the TM-D710 one is that of the tmd710_tncsetup project, copied as it is and not tried on a radio; the Kantronics one is from the KPC-3+ manual (a reset has been reported to change the host speed on some units).
- The strings are from manufacturers' manuals and users' reports, not a promise that a device works; [`docs/RADIOS.md`](../RADIOS.md) marks which is which.

## Is the radio there?

A switched-off radio leaves its USB port in place, a power-cycled one comes back with its TNC in command mode, and a TNC in KISS says nothing until it hears a packet: a quiet line proves nothing, so for a type that can be asked NeoAPRS asks. *KISS TNC* and *Direwolf* are usable as soon as the line is open.

- **Keep-alive**: after 10 minutes with nothing at all on the line (and a random minute or two more) NeoAPRS takes the TNC out of KISS, sends a carriage return and puts it back in KISS. A TH-D7 that is on answers within about a second. Never while packets flow.
- **A line just opened** has not shown that the radio is there. Until a byte arrives the radio is connected but not usable: the beacon, status, messages, acks and answers to queries wait.
- **A silent radio**: nothing within 2 seconds of the check means *silent*, and the header says so. Nothing is sent on it: the beacon that is due waits, and messages wait without using up an attempt.
- **Coming back**: while silent, NeoAPRS probes every 30 seconds, and every fifth probe also closes the port and opens it again. The first byte ends the silence: KISS is entered again and a beacon that fell due in the night goes out then.
- **A port that goes away and comes back** (USB adapter pulled and replugged) is tried again every 5 to 30 seconds. Where NeoAPRS does not look for the radio by itself (Windows, macOS), an adapter that comes back as another COM port is found by its serial number, or as the only adapter of its kind. If two look alike, choose the port in its box.

The log says `the radio is silent: nothing heard since 18:43 UTC, no answer to a check; probing every 30 s` once when the silence begins, and `the radio answers again after 17 min; entering KISS` when it ends.
