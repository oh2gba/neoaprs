# Radio control

A friend asks you to meet on 20 m. You click the radio's mark at the top of the page, choose 14.1070, and the radio goes there. Later you turn the dial by hand to look round the band, and the mark follows. The status other stations read says where you are, and PSK Reporter places each station you hear on the frequency you heard it on.

That is radio control: NeoAPRS reads the radio's frequency and mode over its CAT port, and sets the frequency, and the mode if you want, when you choose one. It can also key the radio by its CAT commands, so a radio whose only cable is USB needs no other keying line.

## What it needs

- A radio with a CAT port: on many radios the USB cable gives the computer one or two serial ports, the first of them for CAT. An older radio needs its CAT interface cable.
- A radio of the type *Sound card* (Packet, either speed), *Sound card* under Mercury, or *Your own program* under Mercury. **Radio control** is in its box's **Set-up**, after the sound card and before **Keying**.
- Nothing else to install. NeoAPRS carries Hamlib's rigctld, which knows the radios by their models, and starts one for each radio whose control is a model. An installation with pip or uv carries none: its list has only **None**, **rigctld** and **flrig**.

## Choosing the radio

**Radio control** is one list:

- **None**: no control. The frequency for PSK Reporter is then chosen in the radio's row **PSK Reporter** ([radio.md](radio.md#psk-reporter)).
- **rigctld** and **flrig**: a program you run yourself holds the radio, and NeoAPRS asks it ([below](#your-own-rigctld-or-flrig)).
- Then the radio models, under their makers: Yaesu, Icom, Kenwood, Elecraft and the others. Type the first letters of the model to jump to it. A model whose support Hamlib marks as early says **(not yet tried)** after its name: it may work, and nobody has told Hamlib so.

With a model chosen, two more rows are filled in:

- **CAT port**: the radio's serial port, chosen from the list as the other ports of the page are, with **Refresh** beside it. On a Yaesu with two ports it is the first, which Yaesu calls the Enhanced COM Port. It must be a serial port of this computer (`/dev/ttyUSB0`, `COM4`). One CAT port is one radio's.
- **Speed**: **(default)** is the model's own and right for most radios. Choose another only when the radio's menu is set to another speed for CAT.

A change of Radio control, CAT port or Speed starts the radio again. The rows keep their places whatever you choose, so nothing jumps under the pointer.

## Test

**Test**, beside Radio control, asks the radio for its frequency and mode now. It answers in the line under the rows:

- the frequency and the mode, exactly as the radio reports them (**14.1070 MHz PKTUSB**). Nothing on the radio changes.
- **No answer**: the radio is off, the cable is out, or the CAT port or speed is not the radio's.

While the radio is transmitting the line says **Transmitting** instead, and nothing is asked. Test is greyed while the radio is off in NeoAPRS or its control is not running yet.

## Your own rigctld or flrig

If flrig already holds your radio for WSJT-X, fldigi or VarAC, choose **flrig** and NeoAPRS shares the radio through it. **rigctld** is the same for a Hamlib rigctld you start yourself. NeoAPRS starts neither program and opens no serial port for them.

**Address** is where the program listens. Left empty it is this computer on the program's usual port: 12345 for flrig, 4532 for rigctld. Type `host:port` for another computer or another port; an IPv6 address goes in brackets (`[fd00::5]:4532`). A wrong address is marked in red and not taken. Two radios never share one program.

flrig answers with a made-up frequency while it has no radio connected; NeoAPRS knows this and reads nothing from flrig then.

## The frequency on the radio's mark

A radio with a control has its frequency on its mark in the top bar, after its name: **Mercury 14.107**. The frequency keeps the room of six figures, so a new one moves nothing. Where the top bar is narrow, as on a phone, the mark shows the frequency alone, and on the narrowest screens two decimals of it (**14.11**). With three or more radios the menu of the one mark **Radios** first lists each radio with its frequency: choose one for its lines.

A click or a tap on the mark opens its menu ([the radio's menu](page.md#the-radios-menu)):

1. **The suggested frequencies**, each with its band: **14.1070 (20 m)**. NeoAPRS reads them from the project page when it starts and again every 6 hours. A *Sound card, 300* radio has none here: the list is the Mercury net's.
2. **The frequency the radio is on**, when it is none of the above. It follows the radio and is replaced, never added to.
3. **Timetable**, while the radio has one ([below](#the-timetable)): checked while the radio follows it.
4. **Other**: type a number in MHz (`14.107` or `14,107`) and press Enter.
5. **Radio settings**, which opens the radio's box.
6. **Beacon now** and **Send status now**, which send on this radio alone ([beacon.md](beacon.md#beacon-now)).

The line the radio is on is checked, to the nearest 100 Hz, unless the radio follows its timetable. Choosing it again sends the frequency again, which puts the radio back on the exact value. The keyboard works as in every menu of the page: Enter, Space or Arrow Down opens it, the arrows move, Escape closes it.

A *Sound card, 1200* radio on VHF or UHF has no frequencies in its menu, only Radio settings, Beacon now and Send status now: its frequency is not something one changes during a session. Its control still keys the radio and gives the status its frequency.

## Following the dial

The radio is the truth. NeoAPRS reads it every two seconds, and a turn of the dial by hand shows on the mark within that. NeoAPRS never puts the radio back where you chose last.

Unless you choose a **Mode** ([below](#the-mode)), NeoAPRS sends the frequency alone. It never changes the radio's filter or VFO, and it asks a Yaesu not to recall the mode stored for a band when the band changes.

The last frequency the control read is kept across a restart: the mark shows it, greyed, until the radio answers again.

## The timetable

Low bands at night, high bands by day: a radio whose frequency you choose on its mark can change it by itself at set times. Open **Timetable** in the radio's box, under Terminal. Each row is a time and a frequency in MHz; **Add time** adds one at the next free hour on the frequency the radio is on, and the cross beside a row removes it.

A row's frequency opens the same frequencies as the radio's menu, with **Other** to type one: what you choose there is the row's, and the radio is not changed now.

Up to 24 rows. A row holds from its time until the next row's time, around midnight, and the bar under the rows shows the day with a line at now.

The times are on the page's clock, UTC or your own by the setting **Times in UTC**; NeoAPRS keeps them in UTC, so a timetable made in your own time stays put in UTC when the clocks change for summer.

While the timetable is followed, the radio changes to a row's frequency when the row begins, right after NeoAPRS starts and when you change the timetable. It never changes while the radio sends: it waits until the frame has ended ([below](#a-frequency-change-and-the-frames)). A dial you turn by hand stays until the next row begins.

Choosing a frequency in the radio's menu takes the tick from **Timetable**: the radio stays where you put it until you choose **Timetable** again, and then goes at once to the row in force. During one of your HF tests on the test board of [Sked](messages.md#sked) the test has its say: the timetable waits, a frequency chosen meanwhile keeps the timetable ticked, and when the test ends the timetable takes over again.

## A frequency change and the frames

A frequency is never changed while the radio transmits. A choice waits until the frame on the air has ended, and from the choice on new frames for that radio wait, acks too, so that nothing goes out on the frequency you are leaving. The status line says **Changing frequency…** meanwhile.

If the radio does not come free within 30 seconds, the change is dropped and the mark shows the radio's frequency again. A choice the radio refuses ends the same way; the log says why.

## The mode

You pressed a button on the radio during a QSO, and now it is in plain USB instead of DATA-U. With **Mode** set in the radio's box, choosing a frequency on the mark puts the mode back: choose the frequency the radio is already on and the mode jumps back to yours.

**Mode** is in the radio's Set-up under Radio control, for a radio whose frequency you choose on its mark:

- **Leave as it is**: NeoAPRS never changes the mode. This is where every radio starts.
- **USB**, **LSB** and **FM**, or their data forms **USB data**, **LSB data** and **FM data**: the radio's DATA-U, USB-D or DATA-FM, whatever your radio calls it. For a Yaesu or an Icom on HF with the sound card, **USB data** is the usual choice, as in WSJT-X.

Each time you choose a frequency, NeoAPRS sets the frequency, then the mode, and then checks the frequency once more, since some radios move it a little when the mode changes. The mode waits for the radio to be free, just as the frequency does, and the filter stays as you set it. If the radio has no such mode, or refuses it, the frequency is set all the same, the log says why, and the mark shows the radio's real mode.

NeoAPRS also looks at the mode. When the radio is in another mode than the one you chose under **Mode**, or, with **Leave as it is**, in a mode in which it would not send the sound card's audio, the mark turns to the warning colour and the menu shows the mode word as the radio reports it. Nothing is held back: frames go out all the same.

- Keyed by a line (RTS, DTR, VOX, CM108) or by RTS or DTR of the CAT port: USB and the radio's data modes are right.
- Keyed by the radio's control: only the data modes are right (`PKTUSB` and the like, the radio's DATA-U or USB-D). Keyed by CAT in plain USB many radios send the microphone, not the sound card. A radio that takes a data key by CAT (the Kenwood TS-590 and TS-890, among others) is right in plain USB too.

## Keying by the control

With a control chosen, **Keying** offers more:

- **By the radio's control**: NeoAPRS keys the radio by its CAT commands. For a model, through the rigctld it carries; for rigctld or flrig, through your program.
- **RTS of the CAT port** and **DTR of the CAT port**, with a model only: that line of the CAT port keys the radio, while the same port carries CAT. This is for a radio set to key on that line of its CAT port.

What is not offered for a model:

- **By the radio's control** for a model that Hamlib cannot key by command: it reads and sets the frequency only.
- **RTS of the CAT port** for a model whose CAT port uses RTS for its handshake.
- RTS or DTR of the CAT port as a plain serial line: that port is the control's.

A Yaesu keyed on its second port keeps that keying; the control on the first port adds the frequency. *Your own program* under Mercury has no Keying: that Mercury keys the radio itself, and its control only reads and sets the frequency. Its frames never wait for the control.

Keyed by the control, the modem waits a little longer before its audio, so that the radio is transmitting when the frame begins: a Mercury frame is about 4.1 seconds on the air instead of 3.8.

## When the radio is silent

A radio that is switched off, or whose cable is out, does not answer. Its control is then **silent**: the radio's status line says **Radio control: silent**, and the mark keeps the last frequency, greyed. No error is shown, since there is nothing to do but switch the radio on; NeoAPRS asks again every few seconds and goes on by itself once it answers.

- Keyed by the control, the radio's frames wait while it is silent: **The rig program does not answer: frames wait**.
- Keyed by a line, frames go out as usual. Only the frequency is not read.
- A frequency chosen meanwhile is dropped within 30 seconds.

The radio is never left keyed by NeoAPRS: a key-down by the control ends with its frame, when the modem stops and when the radio stops, and a key-up is asked for again until the radio confirms it. **The radio stayed keyed too long and was let go** says that a transmission outlasted its time.

## PSK Reporter

With radio control, each station a Mercury radio reports to PSK Reporter carries the exact frequency the radio was on when it heard the station, to the hertz the radio gave. A turn of the dial changes nothing already heard, and a station heard again on another band is reported again there. A radio whose frequency is not known reports nothing. Without a control the frequency is the one chosen in the radio's **PSK Reporter** box ([radio.md](radio.md#psk-reporter)).

## The status and the messages

- With **the frequency from my radio** as the Status, each radio's status says that radio's own frequency and mode ([beacon.md](beacon.md#the-status)).
- After a band change, a station that a radio heard on the old band no longer counts as heard on it, for the radio of a message and for answers through a gateway ([messages.md](messages.md#the-radio-of-a-message)).

## Other programs on the same CAT port

While NeoAPRS's own rigctld holds the CAT port, another program cannot open it on Windows. On Linux and macOS both may open it, and the radio may answer the wrong one. To use WSJT-X or fldigi beside NeoAPRS, run flrig, give both programs flrig, and choose **flrig** as the Radio control here.

## Checking the control

`neoaprs doctor` says for each radio with a control whether its program answers, or whether the CAT port of its model is there ([commands.md](commands.md#neoaprs-doctor)).
