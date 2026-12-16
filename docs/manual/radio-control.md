# Radio control

NeoAPRS reads the radio's frequency and mode over its CAT port and sets the frequency (and the mode, if you choose one) when you choose a frequency on the radio's mark. It can also key the radio by its CAT commands, so a radio whose only cable is USB needs no other keying line.

## What it needs

- A radio with a CAT port: the USB cable of many radios gives the computer one or two serial ports, the first for CAT. An older radio needs its CAT interface cable.
- A radio of the type *Sound card* (Packet, either speed), *Sound card* under Mercury, or *Your own program* under Mercury. **Radio control** is in its box's **Set-up**, after the sound card and before **Keying**.
- Nothing to install: NeoAPRS carries Hamlib's rigctld and starts one for each radio whose control is a model. An installation with pip or uv carries none, and its list has only **None**, **rigctld** and **flrig**.

## Choosing the radio

**Radio control** is one list:

- **None**: no control. The frequency for PSK Reporter is then set in the radio's row **PSK Reporter** ([radio.md](radio.md#psk-reporter)).
- **rigctld** and **flrig**: a program you run holds the radio ([below](#your-own-rigctld-or-flrig)).
- The radio models, under their makers. Type the first letters of a model to jump to it. A model Hamlib marks as early says **(not yet tried)** after its name.

With a model chosen:

| row | what it is |
|---|---|
| **CAT port** | the radio's serial port (`/dev/ttyUSB0`, `COM4`), chosen as other ports are, with **Refresh**. Only a serial port is accepted. On a Yaesu with two ports it is the first (Yaesu's Enhanced COM Port). One CAT port is one radio's |
| **Speed** | **(default)** is the model's own, right for most radios. Choose another only when the radio's menu sets another CAT speed |

A change of Radio control, CAT port or Speed restarts the radio's control.

## Test

**Test**, beside Radio control, asks the radio for its frequency and mode now and answers on the same row for 15 seconds. Nothing on the radio changes.

- **14.1070 MHz PKTUSB**: the frequency and mode as the radio reports them.
- **No answer**: the radio is off, the cable is out, or the CAT port or speed is not the radio's.
- **Transmitting**: the radio is sending; nothing is asked.

Test is greyed while the radio is off in NeoAPRS or its control is not running yet.

## Your own rigctld or flrig

Choose **flrig** to share a radio that flrig already holds for WSJT-X, fldigi or VarAC, or **rigctld** for a Hamlib rigctld you start yourself. NeoAPRS starts neither and opens no serial port for them. Two radios never share one program.

**Address** is where the program listens. Empty means this computer on the program's usual port: 12345 for flrig, 4532 for rigctld. Type `host:port` for another computer or port; an IPv6 address goes in brackets (`[fd00::5]:4532`). A wrong address is marked in red and not taken. While flrig has no radio connected it answers with a made-up frequency; NeoAPRS reads nothing from it then.

## The frequency on the radio's mark

A radio with a control shows its frequency on its mark in the top bar, after its name (**Mercury 14.107**). On a narrow bar, such as a phone, the mark shows the frequency alone, on the narrowest screens with two decimals (**14.11**). With three or more radios the menu of the **Radios** mark first lists each radio with its frequency; choose one for its lines.

The mark's menu ([page.md](page.md#the-radios-menu); keyboard: Enter, Space or Arrow Down opens it, the arrows move, Escape closes it) has, in order:

1. **The suggested frequencies**, each with its band (**14.1070 (20 m)**), as in the radio's **Suggested frequencies** ([radio.md](radio.md#the-mercury-radios-box)). A *Sound card, 300* radio has none: its list is the Mercury net's.
2. **The frequency the radio is on**, when it is none of the above. It follows the radio and is replaced, never added to.
3. **Timetable**, while the radio has one: checked while the radio follows it.
4. **Other**: type MHz (`14.107` or `14,107`) and press Enter.
5. **Radio settings**: opens the radio's box.
6. **Beacon now** and **Send status now**: send on this radio alone ([beacon.md](beacon.md#beacon-now)). Both are off while **RX only** is on, or the radio cannot send or is not connected.

The line the radio is on is checked to the nearest 100 Hz, unless the radio follows its timetable. Choosing it again sends the exact value again. While a choice waits for the radio the frequency lines and **Other** are off.

A *Sound card, 1200* radio on VHF or UHF has no frequency lines, only Radio settings, Beacon now and Send status now. Its control still keys the radio and gives the status its frequency.

## Following the dial

The radio is the truth. NeoAPRS reads it every two seconds, so a turn of the dial by hand shows on the mark within that, and NeoAPRS never puts the radio back where you chose last. The last frequency read is kept across a restart: the mark shows it, greyed, until the radio answers.

Without a **Mode** ([below](#the-mode)) only the frequency is sent. NeoAPRS never changes the radio's filter or VFO, and asks a Yaesu not to recall the mode stored for a band when the band changes.

## The timetable

A radio whose frequency you choose on its mark can change it by itself at set times. Open the row **Timetable** in the radio's box, under Terminal. Each row is a time and a frequency in MHz. **Add time** adds one at the next free hour on the frequency the radio is on; the cross beside a row removes it. A row's frequency opens the same frequencies as the mark's menu, with **Other**; what you choose is the row's and the radio is not changed now.

- At most 24 rows. A row holds from its time until the next row's, around midnight. The bar under the rows shows the day with a line at now.
- The times follow the page's clock, UTC or your own by **Use UTC**. They are stored in UTC, so a timetable made in your own time keeps its UTC times when the clocks change.
- While followed, the radio changes to a row's frequency when the row begins, right after NeoAPRS starts and when you change the timetable. It never changes while the radio sends ([below](#a-frequency-change-and-the-frames)). A row the radio refuses or does not confirm is tried again after a minute, then after twice as long each time, to an hour at most. A dial you turn by hand stays until the next row begins.
- Choosing a frequency in the mark's menu unticks **Timetable**: the radio stays where you put it until you choose **Timetable** again, and it then goes at once to the row in force.
- During one of your HF tests on the test board of [Sked](messages.md#sked) the timetable waits and a frequency chosen meanwhile keeps it ticked; when the test ends the timetable takes over again.

## A frequency change and the frames

A frequency is never changed while the radio transmits. A choice waits until the frame on the air has ended, and from the choice on new frames for that radio wait, acks too. The status line says **Changing frequency…** meanwhile.

If the radio does not come free within 30 seconds, or does not confirm the frequency, the change is dropped and the mark shows the radio's frequency again. A choice the radio refuses ends the same way, and the log says why.

## The mode

**Mode**, in the radio's Set-up under Radio control, is for a radio whose frequency you choose on its mark. With a mode set, choosing a frequency also puts the radio back in that mode, even when you choose the frequency it is already on.

- **Leave as it is** (the default): NeoAPRS never changes the mode.
- **USB**, **LSB**, **FM** and their data forms **USB data**, **LSB data**, **FM data** (the radio's DATA-U, USB-D or DATA-FM, whatever it calls it). For a Yaesu or an Icom on HF with the sound card, **USB data** is the usual choice.

Each time you choose a frequency NeoAPRS sets the frequency, then the mode, then sets the frequency again if the mode change moved it. The mode waits for the radio to be free like the frequency, and the filter stays as you set it. If the radio has no such mode or refuses it, the frequency is set all the same, the log says why, and the mark shows the radio's real mode.

NeoAPRS also looks at the mode. When it differs from the one under **Mode**, or, with **Leave as it is**, is one in which the radio would not send the sound card's audio, the mark turns to the warning colour and the menu shows the mode as the radio reports it. Frames go out all the same.

- Keyed by a line of the sound card's own (RTS, DTR, VOX, CM108): USB and the data modes are right.
- Keyed by the radio's control, or by RTS or DTR of the CAT port (the radio's menu set to key on that line): only the data modes are right (`PKTUSB`, DATA-U, USB-D), since many radios send the microphone in plain USB. A radio that takes a data key by CAT (the Kenwood TS-590 and TS-890, among others) is right in plain USB too.

## Keying by the control

With a control chosen, **Keying** offers more:

- **By the radio's control**: NeoAPRS keys by CAT commands, through the rigctld it carries for a model, or through your program.
- **RTS of the CAT port** and **DTR of the CAT port**, for a model only: that line of the CAT port keys the radio while the port carries CAT.

Not offered for a model:

- **By the radio's control**, when Hamlib cannot key that model by command: the control then reads and sets the frequency only.
- **RTS of the CAT port**, when the model's CAT port uses RTS for its handshake.
- RTS or DTR of the CAT port as a plain serial line: that port is the control's.

A Yaesu keyed on its second port keeps that keying; the control on the first port adds the frequency. *Your own program* under Mercury has no Keying: that Mercury keys the radio itself, the control only reads and sets the frequency, and its frames never wait for it.

Keyed by the control, the modem waits a little longer before its audio, so a Mercury frame is about 4.1 seconds on the air instead of 3.8.

## When the radio is silent

A radio that is off or unplugged does not answer. Its status line then says **Radio control: silent**, and the mark keeps the last frequency, greyed. No error is shown; NeoAPRS asks again every few seconds and carries on once the radio answers.

- Keyed by the control, the radio's frames wait: **The rig program does not answer: frames wait**. The same line shows when the control refuses a key-down or does not confirm a key-up. With keying by control and no control (none set, or a model this NeoAPRS no longer knows): **No radio control: frames wait**.
- Keyed by a line, frames go out as usual; only the frequency is not read.
- A frequency chosen meanwhile is dropped within 30 seconds.

NeoAPRS never leaves the radio keyed: a key-down ends with its frame, when the modem stops and when the radio stops, and a key-up is asked for again until the radio confirms it. **The radio stayed keyed too long and was let go** says a transmission outlasted its time.

## PSK Reporter

With a control, each station a Mercury radio reports to PSK Reporter carries the exact frequency the radio was on when it heard the station. A turn of the dial changes nothing already heard, and a station heard again on another band is reported again there. A radio whose frequency is not known reports nothing. Without a control the frequency is the one in the radio's **PSK Reporter** box ([radio.md](radio.md#psk-reporter)).

## The status and the messages

- With **the frequency from my radio** as the **Status**, each radio's status gives that radio's own frequency and mode ([beacon.md](beacon.md#the-status)).
- After a band change, a station the radio heard on the old band no longer counts as heard on it, for the radio of a message and for answers through a gateway ([messages.md](messages.md#the-radio-of-a-message)).

## Other programs on the same CAT port

While NeoAPRS's own rigctld holds the CAT port, another program cannot open it on Windows. On Linux and macOS both may open it and the radio may answer the wrong one. To use WSJT-X or fldigi beside NeoAPRS, run flrig, give both programs flrig, and choose **flrig** as Radio control here.

## Checking the control

`neoaprs doctor` says for each radio with a control whether its program answers, or whether the CAT port of its model is there ([commands.md](commands.md#neoaprs-doctor)).
