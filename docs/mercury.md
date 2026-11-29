# The Mercury numbers: where each one comes from

NeoAPRS decides a good deal for the operator of a Mercury radio (a radio of the type *Sound card* under *Mercury (DATAC3)*, most often an SSB radio on HF): the mode, the frame, the ports, the sound card and the keying, how long a frame holds the radio, how long the
channel's busy signal is believed, the pace and the retries of messages, the beacon's floor and its random pause, and the frequencies the manual names. This page says, for every one of these values,
what it is, where it comes from, and whether it was measured or chosen. The constants live in `neoaprs/mercury.py`, `neoaprs/mercurymodem.py`, `neoaprs/radiotype.py` and the services; the simulators
that measured them are in `tests/support/hfchannel.py` and `scripts/mercury-measure`, and every measurement here can be made again with the command given. Mercury is Rhizomatica's program, version 1.9.26,
and "Mercury's source" below is that version's tree (the file names are its, the same as 1.9.21's); the measurements were made on 2 and 3 November 2026 against Mercury 1.9.21 as NeoAPRS then built it, on the simulated
channel of the suite, with no radio, and are to be made again ("What 1.9.24 changes for the numbers", "What 1.9.25 changes" and "What 1.9.26 changes", below).

## The table

| value | what | where it comes from | measured or chosen |
|---|---|---|---|
| the mode: DATAC3 (`-m 1`) | the one mode every station is on; 9 carriers at 62.5 symbols a second, 562 Hz wide by Mercury's figure and 500 Hz by codec2's | Mercury's its document MODES (the `docs` folder of its source) and `modem/freedv/ofdm_mode.c`: the narrowest of its modes whose frame carries a whole APRS packet (DATAC4 carries 51 bytes, DATAC15 27, the MFSK modes 95); John's decision that the mode is fixed, since a station on another mode hears nothing and nothing on the air says which mode a station is on | a fact of the mode table and a decision |
| the frame: 126 bytes, 3 of them Mercury's, 123 for the packet | what a DATAC3 frame carries, and the longest AX.25 frame that goes whole; a longer one is cut by Mercury without a word to the client | Mercury's `datalink_broadcast/bcast_modes.h` (the frame), `modem/framer.h` (`HEADER_SIZE` 1, then a two-byte length) and `data_interfaces/tcp_interfaces.c` (the cut, with a warning in Mercury's own log only); its log on the bench: "Padding broadcast frame from 109 to 126 bytes" for a payload of 106 | a fact of the source, confirmed on the bench: a 140-byte frame came out as 123 (`scripts/mercury-bench`) |
| the frame's time on the air: 3.8 s (`FRAME_SEC`) | PTT ON to PTT OFF, whatever the payload's length (a frame is always its full size) | measured: 3.80 s over six frames; the audio itself is 3.41 s (27280 samples), and Mercury's `modem/modem.c` adds 10 ms of TX delay, 100 ms of silence, 110 ms of preamble and of postamble, 200 ms of tail and 100 ms more, 3.82 s by the code. (Mercury's its document MODES says the preamble is 0.66 s, which would make 4.9 s; the code and the measurement agree on 3.8.) | measured: `scripts/mercury-measure frame` |
| the delivery: 3.8 s (`DELIVERY_SEC`) | from the frame handed to Mercury to the packet at the far station's KISS port | measured: 3.68 s on average, 3.78 s at the slowest; 0.14 s from the hand-in to PTT ON (Mercury's transmit thread polls every 100 ms), and the far side decodes the frame 0.26 s before the sender's PTT OFF, while the postamble and the tail are still on the air. That is why an ack made at once collides with the sender's tail, and why acks wait for the channel (`services/acks.py`) | measured: `scripts/mercury-measure frame` |
| the ports: 8100 and 8300, the control port 200 above the KISS port | the first free pair from Mercury's defaults up for a Mercury the daemon starts, kept for a program started again in the place of one that died (the HF Tnc waits on its port and finds the modem where it left it; a pair that something else took meanwhile is the one case of another pair, and the Tnc is pointed at it). The radio's line has no port until the modem has chosen its pair for this start (`Holding.ports_chosen`): a start that is refused (no Mercury in this installation, the sound card held by another radio) connects to nothing, never to 8100 where another radio's modem or another program may listen, and says the modem's problem; a start tried again points the line at the pair it chose. For one something else runs (`--hf-port`, the benches), the control port is taken to be 200 above the KISS port | Mercury's defaults (its its document TNC); the distance of 200 is an assumption of ours for a Mercury we did not start: Mercury's `-b` (broadcast) and `-p` (control; data is one above) are independent options, and only the defaults differ by 200 | a fact and an assumption, said in the code |
| another program on Mercury's own ports: never started over, never talked to | a Mercury the operator started himself listens on 8100 and 8300 and holds the radio's keying port; a second Mercury beside it would fight it for the keying, and the KISS and control lines of the daemon would reach it. A listener beyond the loopback on the KISS or control port of Mercury's own pair (`OWN_PAIR` in `neoaprs/mercuryhelper.py`; upstream Mercury binds every address, the one NeoAPRS ships 127.0.0.1 alone) stops the start with the reason `ports_taken` and it is tried again at the back-off; a listener on the loopback (another NeoAPRS's Mercury: two on one computer each start their own) and another pair with a listener are passed over, as ones that cannot be bound. The control line asks before each connect, and the KISS line before it opens, whether every listener on the two ports is the program the daemon started or one of its children (`neoaprs/tcplisten.py`: iphlpapi's `GetExtendedTcpTable` with its owner on Windows, where the bind probe sees nothing of a listener on every address, and the kernel's table with the sockets of the child on Linux; macOS has no table and is not asked); when it is not, nothing connects and the run is ended. The radio type *Your own program* reaches such a Mercury at its address and KISS port with its control port 200 above, as `--hf-port` does, and starts none | a fact of the Windows station's log (A2 of its analysis) and of Mercury's defaults |
| the busy detector on, at 14 dB (`busy_detect = true` and `busy_threshold_db = 14` in the ini NeoAPRS writes, `BUSY_THRESHOLD_DB`) | Mercury's detector, off by default, says BUSY ON and BUSY OFF on the control port; NeoAPRS holds its frames while it says BUSY whenever the spectrum is not read (the row below): the fallback carrier sense | Mercury's `modem/channel_busy.c`: a spectrum every 50 ms, bands of 150 Hz over 300 to 2700 Hz, a threshold over the noise floor that Mercury's ini takes as `busy_threshold_db` (its default is 10 dB, NeoAPRS writes 14: the table below), 3 dB of hysteresis, 300 ms of debounce, a hang of 1500 ms; its its document TNC says it needs a receive filter of 1.8 kHz or more (a 500 Hz filter makes an empty channel read busy). Measured: BUSY ON 0.48 s after the other station's PTT ON, BUSY OFF 1.55 s after its PTT OFF | a fact of the source; the lag and the hang measured: `scripts/mercury-measure frame` |
| the channel's busy state, while the spectrum is read: a signal as wide as a frame (`neoaprs/channelbusy.py` `OccupancyBusy`: three adjacent 150 Hz bands 4 dB over the quiet ones of the same moment, each band first taken over its own slow floor; 0.3 s to assert, 0.8 s to release) | the UI interface (above) gives the spectrum twenty times a second whether a page has the scope open or not, and the control reads it: a rise of the noise over the whole passband, a step, a drift, static, a carrier and the slopes of a narrow filter are no signal, and a frame is, down to 0 dB SNR. Mercury's own detector stays on and is the channel's state while the spectrum is not read (no interface, or the link lost). The control stands still while the radio transmits and for 0.4 s after (the spectrum then is of our own signal), and costs 0.05 ms a spectrum (0.1 percent of a core). The decision and the table: "What `scripts/mercury-measure autobusy` measured" below; each band's floor does not rise while BUSY, so that a frame does not lift its own floor, until the BUSY has lasted 20 s (`learn_after_sec`): from then on the floors rise with a time constant of 30 s (`learn_rise_sec`, slower than the 17 s of a clear channel), so a step in the noise of a part of the passband that stays (a noisy band, a receiver whose filter or AGC changed) is learnt and the state clears by itself, 30 to 50 s after the hold for a step of 3 to 10 dB, with the line "... now taken as the quiet channel" in the log; before, the floors stayed frozen and BUSY lasted for ever (the owner's station, 28 November 2026: busy for 188.9 s, 739.1 s, then without end). A Mercury frame (3.8 s) and a train of them are never learnt: a message, its repeat and the ack with gaps of a second between them read as one BUSY of about 14 s, which a learning from 12 s on would take for the noise (`tests/test_channelbusy.py`); a strong signal of a minute stays busy past its minute. The learning is not tied to the hold of frames (the row below): ending a hold sooner does not need learning sooner, since a BUSY that no longer holds frames costs nothing but the lamp, and learning a train of frames as the noise would make the next frame unseen. While a BUSY no longer holds frames the radio's state is not busy on the page (`busy_holds`). The line of a cleared BUSY says how wide the signal was ("(4 bands wide)", the longest run of lifted bands in it): a frame is 3 or 4 | measured: `scripts/mercury-measure autobusy`; the numbers 4 dB, 3 bands and 0.8 s are chosen from it |
| the hold on BUSY (`neoaprs/busyhold.py` `HoldBudget`): each BUSY holds our frames for at least 4.5 s (`BUSY_FLOOR_SEC`) or until it clears, and for at most 12 s (`BUSY_HOLD_MAX_SEC`); a BUSY that begins within 30 s (`BUSY_CHAIN_GAP_SEC`) of the end of the one before is of the same chain, and what the chain's BUSYs hold beyond their 4.5 s comes from 12 s for the whole chain; a Mercury frame decoded ends the chain | the floor is a frame of another station (3.8 s, PTT ON to PTT OFF) and the automatic control's mean lag of 0.7 s from its PTT ON to our BUSY (below), so a frame that was seen late is still never talked over; the floor is never taken from the chain's budget and never cut by it. The cap is a frame and its repeat by a digipeater back to back, with the lag and the hang of 1.5 s: 2 × 3.8 + 0.7 + 1.5 = 9.8 s, rounded up. The chain's budget is there because the air test of 29 November 2026 on 40 m held the radio for 48.6 minutes of the day's 92 minutes of busy at 20 s a BUSY, and 252 of the 261 BUSYs under 20 s had no frame decoded: a run of busy in which nothing decodes is mostly not Mercury traffic, so it holds our frames 12 s beyond the floors and then lets them go; Mercury traffic that decodes starts a new chain with the whole budget. Replayed on that day's episodes (`tests/test_busy_29nov.py`), the radio is held 27.7 minutes instead of 48.6, and no BUSY of a frame's size holds less than 4.5 s. Traffic must not be stranded by a detector that misreads the noise | Mercury's `channel_busy.c`: the noise floor rises slowly, so a wideband signal reads BUSY for 60 to 95 s and a step in the noise for 100 to 145 s (its own comment); measured below: a step of 20 dB held a receiver at 14 dB for 108 s of 120. In the simulation a step of 30 dB in the noise held the radio for 56 s before the first beacon went | the floor and the cap are chosen from the frame's time and the measured lag, the chain's budget from the busy episodes of the air test's logs (two of them replayed by `tests/test_busy_29nov.py`); the hold times measured: `scripts/mercury-measure busy` and `scripts/mercury-sim`, the poor-channel step |
| the hold on PTT: 12.6 s at most (`KEYED_MAX_SEC`, three frames' worth) | a PTT ON with no PTT OFF after this long is not believed | Mercury's own safety for a keyed transmitter is its TUNE command's 60 s; a frame keys the radio for 3.8 s, so a PTT that lasts three frames is a lost control line, not a transmission | chosen, not measured |
| the acks wait for a held radio, 60 s at most (`ACK_HOLD_MAX_SEC`) | an ack made while the radio is held (the far side decodes while the sender's tail is on the air, and the detector hangs on 1.55 s more) waits and goes at the next tick that finds the radio free | measured on the bench (every ack of the first round was lost before it) and in the simulation: a message is acked in 9.6 to 10.6 s; an ack that waited longer than the sender's first retry (32 s) would ack a copy that is on its way, so 60 s is the most it waits | measured: `scripts/mercury-measure acks` |
| a copy of a message is acked again after 30 s (`ACK_AGAIN_SEC`) | the sender's retry comes 32 s after the first attempt, so it is acked again, and the message is kept once | the Packet rule (digipeaters drop a duplicate for 30 s); over HF the simulation's lost-ack step: the retry acked on attempt 2, one copy kept | measured: `scripts/mercury-sim` |
| the retry schedule: attempts at 0, 32, 64 and 128 s, then 240 s for the last answer | the same for both radios | the first wait of 32 s is the Packet rule (not 30, the duplicate window); over HF the ack of a first attempt comes in 9.6 to 10.6 s on a flat channel (median 10.2 s, 20 of 20 messages) and 9.2 to 11.2 s on the poor fading channel at 6 dB (18 of 20 on the first attempt, the other two on a retry at 51 and 94 s): the slowest first-attempt ack is at 35 percent of the first wait. A wait that runs while the radio is held is moved on by that time, so our own frame adds its 3.8 s to each wait | measured: `scripts/mercury-measure acks` |
| the pace: 10 s between two attempts of ours (`services/pace.py`), on either radio | several messages written together never go out in a burst; a message on HF right after one on a Packet radio waits the 10 s too | the Packet rule; over HF a message and its ack take the channel for about 10 s, so the next attempt of ours never goes before the last one's ack could have come | a fact of the measured ack delay |
| the beacon's floor: 30 minutes on a Mercury radio (`HF_BEACON_MIN_MIN`) | the one beacon interval of the station is raised to it on a Mercury radio alone; a Packet radio on VHF or UHF keeps the interval set | John's rule for a shared channel where a frame is 3.8 s; HF APRS practice is 10 to 30 minutes between position reports (the 300 baud network's thirty years) | chosen |
| the beacon's random pause: up to 300 s (`HF_BEACON_JITTER_SEC`) | added in every slot of the interval, and before the status and the repeats of our objects and bulletins, so that fixed stations with stable clocks that started together do not key up together every time | measured by Monte Carlo over 20000 station-hours per point: on the 30-minute interval stations that started within one minute of each other lose 14 percent of their beacons without the pause when there are two of them, 23 percent when there are three and 43 percent when five; with the pause of 300 s they lose 0.8, 1.4 and 2.7 percent, within a point of what stations with random phases lose by chance (0.4, 0.8 and 1.6 percent, the floor, which the next beacon makes up for); a pause of 120 s leaves them at 1.3, 2.5 and 5.0 percent, and 600 s gains little more (0.6, 1.1 and 2.1) | measured: `scripts/mercury-measure beacons` |
| no SmartBeaconing, no path, no digipeater over HF (`radiotypes/common.py` `HF_ALLOWED`) | a moving station sends its timed beacon with its fix; every frame goes direct, except a message or an ack to a station heard through a gateway (by the gateway and the digipeaters before it in reverse, or by the path set for the station), with `RFONLY` (7 bytes, counted in the 123) for what is Radio only | HF APRS practice (digipeating floods a channel every station hears; a path costs bytes of a frame that carries 123), and the frame's 3.8 s | chosen, with the practice as the ground |
| the sound card: the one USB sound card that records and plays, else the system's default; on Windows the recording and the playing device of one card are one card (`PAIR` in `neoaprs/mercurycards.py`: Windows lists a card twice, and a device opened the wrong way fails); on Linux a card is kept by its ALSA name (`plughw:CARD=CODEC,DEV=0`, from /proc/asound), not its number, which a reboot changes | the daemon's proposal, which the page stores as the setting when it is empty | the names a radio's sound card gives itself (an IC-7300's "USB Audio CODEC", a DigiRig's or a dongle's C-Media "USB PnP Sound Device") against the computer's own ("HDA Intel"); nothing to measure without the hardware | chosen from the devices' documentation |
| the keying: RTS of the one USB serial port of a radio or an interface when the sound card is a USB one, else VOX | the daemon's proposal, which the page stores as the setting when it is empty | a DigiRig keys on RTS of its CP2102; an IC-7300 or an FT-710 with its USB cable keys on RTS when the radio's USB SEND is set to RTS, which their manuals say to do for digital modes; VOX every radio has. A CM108 chip could be keyed on its GPIO (`cm108`), but not every dongle wires the pin, so the serial line wins where there is one; on the Linux build CM108 keying talks to `/dev/hidrawN` directly (Mercury's `radio_io/cm108_ptt.c`, compiled in without hidapi) and needs the daemon's user to be allowed that device, and on the Windows build it goes through the hidapi that Mercury compiles into the program | chosen from the devices' documentation |
| the lead-in for VOX: 150 ms (`LEADIN_MS` (150 ms), the ini key `tx_leadin_ms`, written only when the keying is VOX) | a steady tone of 1 kHz (the pitch of TUNE) at the frame's RMS level, with 5 ms of ramp at each end, played just ahead of the preamble inside the keyed window, so that the radio's VOX has its attack behind it when the preamble begins; the frame is then 3.95 s on the air (`FRAME_SEC` stays 3.8: 4 percent) | the table below: the DATAC3 preamble is 110 ms; a VOX that loses 60 ms of a frame costs nothing, at 80 ms frames begin to fall (17 of 20 at 20 dB), at 100 ms none are heard at 20 dB and half at 10 dB; with 150 ms of tone nothing is lost up to 200 ms on any of the four channels. Mercury has no such option: `packaging/mercury/leadin.patch`, applied by `scripts/build-mercury`, adds it to the build on every system. | measured: `scripts/mercury-measure vox`; the 150 ms is chosen (the attack of a radio's VOX is not known to NeoAPRS) |
| the wait before the audio through a rig program: 300 ms (`RIG_TX_DELAY_MS`, the ini key `[audio] tx_delay_ms`, written only for the keying `flrig` or `rigctld`; Mercury's own is 10 ms) | Mercury is started with `-P none` and keys nothing; NeoAPRS reads `PTT ON` on the control port and sends the key-down to the operator's flrig (`rig.set_ptt 1`, then `rig.get_ptt`) or rigctld (`T 1`, then `t`), and the key-up on `PTT OFF`. Mercury queues the line `PTT ON` and its control thread sends it at its next pass, a `poll()` of 100 ms with nothing to wake it (`data_interfaces/tcp_interfaces.c`), so the line reaches NeoAPRS up to 100 ms after Mercury keyed; then `tx_delay_ms` and 100 ms of silence come before the preamble. Of the 400 ms to the preamble NeoAPRS takes a few milliseconds (from the line written by the stand-in Mercury to the stand-in program's key-down, `tests/test_mercury_rig.py`), which leaves about 290 ms for the program's command to the radio and its relay. The frame is 4.09 s on the air (`RIG_FRAME_SEC`, 8 percent over `FRAME_SEC`); `KEYED_MAX_SEC` still covers it, and our frames wait while the radio is keyed, so the pace follows the longer frame by itself. A key-down lasts at most `RIG_FRAME_SEC` and 1 s (`RIG_MARGIN_SEC`), the tune tone 11 s, the keying test 2 s: then NeoAPRS sends the key-up itself | chosen: the latency of a real radio's CAT keying was not measured |
| the audio level: the sound card's mixer is the operator's (the sliders of the box where the card has its own levels), the modem's gain is 0 dB unless the operator sets it | the manual: the ALC must not move; the Transmit level of the HF box is the modem's own gain (the transmit level row below) | Mercury plays its OFDM at a peak of 16384 of 32768 (`-6 dBFS`) raised by its own 4 dB (`TX_BASE_GAIN`, `modem/modem.c`); NeoAPRS gives Mercury the operator's gain less 4 dB (`TX_GAIN_TRIM_DB`, `modem_gain`), so the operator's 0 dB is the `-6 dBFS` frame (Mercury's range ±20 dB); measured on the fifo backend at the operator's 0 dB: peak 15739 (-6.4 dBFS), RMS 7276 (-13.1 dBFS), a crest factor of 6.7 dB. Mercury's TUNE is a 1 kHz tone at -15 dBFS for at most 60 s | measured: `scripts/mercury-measure frame` |
| the SNR in the status line | what Mercury's `SN` line says for the latest frame decoded, in dB | Mercury's estimate from the OFDM demodulator, scaled to 3 kHz and calibrated per mode on a flat channel (DATAC3: `1.154 × raw + 0.37`, fitted from -2.1 to 9.9 dB); it stops rising at about 12 dB. Measured: -0.7 dB reported at a true 0 dB, 11.0 dB reported at a true 33 dB. So "SNR 11 dB" means 11 or anything above, and the words beside it (listening, transmitting, channel busy) are the modem's states, not thresholds | measured: `scripts/mercury-measure decode` and `frame` |
| the frequencies: 3.5850, 7.0541, 14.1070, 28.1800 and 50.6200 MHz USB (the HF box shows the project's list, `site/frequencies.json`, else the version page's dial, else `SUGGESTED`: 80, 40, 20, 10 and 6 m) | dial frequencies in the IARU Region 1 digimode segments, between the known neighbours | the band plan and community lists of the neighbours (the study of 2 November 2026; 80 m, above WSPR, FT8, FT4, JS8 and PSK31 and below the automatic segment from 3590 kHz, added on 16 November 2026); 6 m was used on the air on 4 November 2026 (with Mercury 1.9.21); the others are proposals until a listen on each band | chosen; to be confirmed on the air |
| the listeners on 127.0.0.1 only | the Mercury of every download, Linux, macOS and Windows, binds its control, data and KISS ports and the UI interface's to the loopback (`packaging/mercury/loopback.patch`, one patch applied by `scripts/build-mercury` to the source of each; the same two `bind` calls serve every system, Winsock's included, and the patch gives the UI interface's socket the loopback too); `scripts/build-mercury` starts the program once on Linux and reads the kernel's table of sockets, and the release workflow's Windows job starts `mercury.exe` (`packaging/windows/smoke_mercury.py`) and reads `netstat -ano`, before and after the installer; the daemon ends a program of its own that listens elsewhere (`mercuryhelper.foreign_listeners`, where the system has a table to read) | Mercury (1.9.21 to 1.9.26) binds INADDR_ANY (`tcp_interfaces.c`) with no bind option and no password: any host on the LAN could key the radio with `TUNE -15` or a KISS frame, past every interlock of NeoAPRS; a bind option is asked of upstream. | a fact of Mercury's source, and our fix |
| the UI interface: on, on the broadcast port plus 2000 (10100 by default), the spectrum feed off (`[main] ui_enabled`, `ui_port`, `waterfall_enabled` in the ini NeoAPRS writes, `UI_OFFSET`) | Mercury's websocket server (`gui_interface/`, `-G` and `-U` on its command line) is the one way to read its spectrum and its transmit peak and to set its transmit gain while it runs; NeoAPRS reads it as a client on the loopback (`neoaprs/mercuryui.py`) for the scope and the Transmit level of the HF box. The port is chosen by the daemon with the others, free and never shown on the page; every build, Windows included, binds it to 127.0.0.1 (the same patch), and the daemon ends a Mercury that listens on it elsewhere with the other ports. The spectrum feed is switched on (`set_waterfall`) whenever the link is open, because the automatic channel-busy control reads it (it makes twenty frames a second); the rows of the scope are made from it all the time too, and the last ten minutes of them kept, so that a page that opens the scope is sent those of the time its picture shows first (`ScopeHistory`, emptied where the channel's state is cleared). The interface is an extra: a Mercury that has none, a refused connection or a server that does not upgrade is told once in the log, tried again slowly, and nothing else changes (no scope, and a change of the transmit gain starts the modem again, since the ini is the one way to set it). The ini keys are ignored by a Mercury that does not know them. The Windows build is made from the same source with the same makefile (`MERCURY_HOST=standalone` carries the websocket server), so it has the interface as well; the release workflow's Windows job starts it with the interface on and reads the sockets. | a fact of Mercury's source, run against the real Mercury (`tests/test_mercury_scope_real.py`) |
| the receive level and the scope: the 307 bins of 7.8 Hz of the modem over 300 to 2700 Hz, a row of the waterfall for every two spectra, the good range -55 to -25 dBFS (`neoaprs/mercuryscope.py`) | the spectrum frame is the first half of a 1024-point FFT through a Hann window, scaled by Mercury's own full scale (`modem_stats_get_rx_spectrum`); the level in dBFS (RMS of the audio in the passband, a full-scale sine -3) is worked back from the variance each bin stands for; the floor under the bins is the page's (`ui/src/lib/waterfallfloor.ts`: the level of the noise beside the band of a frame, followed within seconds, and the passband's shape learnt over half a minute, so that a carrier, a frame or a step in the noise is not taken for it); the spectrum of a transmission is of our own signal (Mercury feeds its buffer with what it plays), so the rows say `tx` and the level and the floor stand still then. The good range is far enough over the sound card's own noise (-98 dBFS in 16 bits) and leaves 30 dB or more for a crash of static; the bar is red from -10 dBFS, where the card clips | the scale and the level: measured against the simulated channel's noise of known RMS (the scope reads it within 1.5 dB: `tests/test_mercury_scope_real.py`); the good range is chosen, not measured (there is no radio in the simulators) |
| the sound card's own levels: `radio/<id>/tx_card` and `rx_card`, 0 to 100 %, empty by default (never written then) | where the card has a playback control and the modem's gain stands at 0 dB the Transmit level row is its slider in the place of the gain; a gain set off 0 dB keeps its - and + until it is back at 0 dB and the row is out of sight and seen again, and until the modem has run once in this run of the daemon (its card read, or the system's default device, which has no card of its own name) the row shows neither; a capture control has its slider before the scope's receive level bar. Set on the card at once, put back at every start of the modem, never a switch; the same parts as the Sound card radio's ([direwolf.md](direwolf.md)) | the owner's choice, 17 November 2026: the FTX-1's card sat at 38 % after a replug while the page said 0 dB; one transmit level, the card's where it has one |
| the transmit level: `mercury/tx_gain_db`, whole dB from -20 to 20, 0 by default (`[audio] tx_gain_db` in the ini, `set_tx_gain` while it runs, both 4 dB lower: `modem_gain`) | Mercury's limits (so the operator's -17 to -20 are all Mercury's -20); a frame peaks at -6.4 dBFS at 0 dB (the audio level row). The tune tone is kept out of Mercury's gain (`TUNE -15` is -15 dBFS at the sound card, `modem.c`), so the daemon sends the tone at -15 dBFS plus the gain, as far as TUNE takes (-60 to 0): the radio's ALC on the tone moves with the gain as it will on the frames. The source says a second TUNE retunes a tone that is on, but `modem_tune_start` refuses it first ("transmit in progress", seen with the real Mercury), so a tone is retuned by `TUNE OFF` and a new `TUNE`: about a second of silence in which the radio is unkeyed and keyed again, the hold staying on. The tone is 8.6 dB under a frame's peak (-15 against -6.4 dBFS); making the tone a frame's peak (TUNE_LEVEL_DBFS -6) is John's to decide, it would put the tuner's power at a frame's | a fact of Mercury's source and the real Mercury; the tone's level is an earlier choice |
| the Linux build: `HAVE_HAMLIB=0 HAVE_HIDAPI=0 WS_TLS=0`, ALSA only | what `scripts/build-mercury` leaves out of Mercury | hamlib is CAT keying through a rig library linked into Mercury, which NeoAPRS does not use (it keys the radio itself, or through the operator's own flrig or rigctld: the row above); hidapi is CM108 keying on Windows and macOS, which the Linux build does through `/dev/hidraw`; the TLS is `wss://` for Mercury's own UI, which NeoAPRS never starts; PulseAudio is stubbed out (`packaging/mercury/pulse_stub.c`) so that the bundle needs no sound server, PulseAudio and PipeWire both offering an ALSA device | a fact of Mercury's Makefile |
| its log lines read as they are written | Mercury writes its log lines to stderr and never flushes it; Windows's C runtime buffers a pipe, so there the daemon read them only when the program ended, and the line that says the sound card could not be opened (`audio_open_error`) came 20 minutes late on a test station on 3 November 2026, the HF radio showing connected all that time. `packaging/mercury/flush.patch` adds one `fflush(stderr)` after each line, on every system (Linux and macOS leave stderr unbuffered: nothing changes there) | a fact of Mercury's source (1.9.21 to 1.9.26), and our fix |
| it links on a compiler whose default machine has SSE4.2 | the audio code's library declares a name (`_ffcpu_features`) and leaves its definition to the program, and Mercury has none; Ubuntu 26.04's gcc keeps the reference and the link fails (GitHub's runner, 13 November 2026) | `packaging/mercury/ffcpu.patch`: the definition, in `audioio/audioio.c` |
| it unkeys when asked to end on Windows | NeoAPRS asks a Mercury it started to end with Ctrl-Break to the program's own process group, since a Ctrl-C does not reach a program that inherited "ignore Ctrl-C" (the daemon's Run entry starts it in a new process group); Mercury's Windows build handles SIGINT and SIGTERM only, so a Ctrl-Break ended it at once with the transmitter as it stood | `packaging/mercury/sigbreak.patch`: SIGBREAK gets the handler of SIGINT, in `main.c` |
| it ends when its keying cannot be set up | a keying port another program holds (`Cannot open COM10 (Windows error 5)`) or one that is not there (error 2) makes `mercury_engine_init` say `Radio init failed: the engine is exiting` and join the audio threads without setting `mercury_stop`, as its ARQ and TCP failure branches do: the join waits for ever, the capture thread fills a ring nobody reads (`SIGNAL_BUFFER_SIZE` 12,288,000 bytes at 8 kHz int32: "Buffer full in capture buffer!" exactly 384 s after the start) and no port is listened on (a Windows station's log of 26 to 28 November 2026, every start of 24). NeoAPRS reads the two lines (`KEYING_OPEN_WINDOWS`, `KEYING_OPEN_POSIX`, `RADIO_INIT_FAILED` in `neoaprs/mercury.py`, pinned to `radio_io/serial_ptt.c` and `common/mercury_engine.c` by a test), ends the run at once with the reason `keying_in_use`, `keying_missing` or `keying`, and starts it again at the back-off of a start (5 to 30 s) for as long as the radio is on; such a run is never a stall, nor is one whose control port never answered | `packaging/mercury/initfail.patch`: the flag set first, in `common/mercury_engine.c`; the real-modem job starts the build with a keying port that is not there and waits for its end. An unpatched Mercury still hangs, and the daemon still ends it |
| the Windows build: `OS=Windows_NT CC=x86_64-w64-mingw32-gcc`, `HAVE_HAMLIB=0 WS_TLS=0`, hidapi in | `mercury.exe` alone: cross-compiled on Linux by `scripts/build-mercury --windows` (the release workflow's job `mercury-windows`, a `debian:trixie` container with `gcc-mingw-w64-x86-64 mingw-w64-x86-64-dev mingw-w64-common`, the packages of Rhizomatica's own release workflow) the way Mercury's `windows` target makes it, then stripped and linked `-static`, with the C runtime's threads (`libwinpthread.a`) and the compiler's runtime linked in, so that it imports the DLLs of Windows and no other (the script reads the import table of the file to see it); WASAPI, which Mercury uses, is Windows's own, and DirectSound is loaded only when that backend is asked for (`packaging/mercury/dsound.patch`: a program that imports dsound.dll does not start on a Windows without the Media Feature Pack, the "N" editions, where dsound.dll needs the missing ResampleDmo.dll; the build refuses a program that imports it), Mercury compiles its own copy of hidapi into it (CM108 keying), and the licences of Mercury, FreeDV and hidapi and `SOURCE.txt` travel beside it. A few megabytes, with no DLL beside it | a fact of Mercury's Makefile |
| `[store] enabled = false` and `keepalive_s = 10` in the ini | no message store, a quick heartbeat on the control port | Mercury's store is on by default and writes `~/.local/state/mercury/messages.jsonl` outside the data folder; its heartbeat is every 60 s by default (5 to 600) | a fact of `mercury.ini.example` |

## What `scripts/mercury-measure busy` measured: the busy threshold

Seven real Mercury instances, one for each threshold (`busy_threshold_db` 10, 12, 14, 16, 18, 20 and 24 dB), on one simulated channel with a transmitter; the noise stayed where it was while the frames' level changed (a link gain), so no detector was
disturbed by a step it was not asked about. Frames: 6 of each, the numbers are the frames whose BUSY ON came within the frame. The channel did not start a block late in 50,135 blocks.

| a frame at (SNR in 3 kHz) | 10 dB | 12 dB | **14 dB** | 16 dB | 18 dB | 20 dB | 24 dB |
|---|---|---|---|---|---|---|---|
| -3 dB | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 0 dB | 6 | 0 | 0 | 0 | 0 | 0 | 0 |
| 3 dB | 6 | 6 | 0 | 0 | 0 | 0 | 0 |
| 6 dB | 6 | 6 | **6** | 0 | 0 | 0 | 0 |
| 10 dB | 5 | 6 | 6 | 6 | 6 | 1 | 0 |
| 20 dB | 6 | 6 | 6 | 6 | 6 | 6 | 6 |

With no frame, the seconds a receiver read BUSY of the 60 (120 for the steps) it was listened to, after 20 s for the floor to settle:

| the channel | 10 dB | 12 dB | **14 dB** | 16 dB | 18 dB | 20 dB | 24 dB |
|---|---|---|---|---|---|---|---|
| white noise | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| noise through a receiver's 300 to 2700 Hz filter | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| three carriers 6 dB above the noise of their 150 Hz band | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| the same, 9 dB | 60 | 0 | 0 | 0 | 0 | 0 | 0 |
| the same, 12 dB | 60 | 60 | **0** | 0 | 0 | 0 | 0 |
| the same, 15 dB | 60 | 60 | 60 | 26 | 0 | 0 | 0 |
| a step of 10 dB in the white noise | 119 | 69 | **0** | 0 | 0 | 0 | 0 |
| a step of 20 dB | 120 | 120 | 108 | 87 | 66 | 54 | 0 |

A frame's level over its band is about 10 log (1 + 6 SNR): a frame at 6 dB SNR stands 13.5 dB over the noise of its 150 Hz bands (three or four of them), one at 0 dB 8.5 dB, which is why each 2 dB of threshold costs 3 dB of reach. 14 dB is the highest threshold at which a
frame at 6 dB SNR is still seen (DATAC3 delivers its frames from 3 dB on a flat channel and three of four from 6 dB on a poor one: a signal weaker than that is hardly a signal to wait for), and it is quiet on a carrier up to 12 dB over its band and on a step of 10 dB, which
Mercury's own 10 dB read as busy for the whole two minutes. A bigger step cannot be told from a wide signal at any threshold that still sees a frame, so the hold's cap (`BUSY_HOLD_MAX_SEC`, 12 s a BUSY, and 12 s beyond the floors in a chain of BUSYs without a frame decoded) ends that hold. The noise is the channel's model, not a recording of a band:
a measurement of the real 40 m, with a receiver on the antenna, would say more about how often such steps happen.

## What `scripts/mercury-measure autobusy` measured: the automatic channel-busy control

Mercury's detector has one fixed threshold, 14 dB over a floor that follows the noise slowly (the table above): a step in the noise or a carrier beside the signal holds the radio until the 20 s cap, and a frame weaker than 6 dB SNR is not seen
at all, though DATAC3 decodes it. NeoAPRS reads the spectrum itself (`neoaprs/mercuryscope.py` `bands_db`, the bands of Mercury's own detector) and asks another question of it: is there a signal as wide as a frame, whatever the noise round it is doing
(`neoaprs/channelbusy.py`). A band counts as lifted when it stands 4 dB over the quiet reference of the same moment, a signal is a run of three adjacent lifted bands (450 Hz: a frame is 562 Hz and a carrier 20), the bands are averaged over
0.25 s, and each is first taken over its own slow floor (it falls to a lower reading in 2 s and rises in 17 s, not at all while busy), so that the slopes of a receiver's filter are not a lift. Another idea, to adapt Mercury's threshold from how
often BUSY comes with no frame decoded, was not tried: with the spectrum in hand the decision can be made on the spectrum.

The measurement (3 November 2026): one transmitter and six receivers, each a real Mercury at the threshold NeoAPRS writes, on the simulated channel, each receiver with a noise of its own (`tests/support/busyscenes.py`); first 18 frames at 20, 12, 6,
3, 0 and -3 dB SNR in 3 kHz, three each, then 150 s with no frame in which the scene's event takes place. The receivers' spectra were recorded and judged by Mercury's own detector as it ran (its BUSY lines) and by the detectors of
`neoaprs/channelbusy.py` worked again on the same spectra; the replay of Mercury's detector sees the same frames as its real lines in every one of the 20 runs, which is what holds the comparison together. Frames seen (of 3), by the SNR they were sent at:

| the channel | fixed 14 dB: frames seen of 3 at 20 / 12 / 6 / 3 / 0 / -3 dB | automatic: the same |
|---|---|---|
| white noise | 3 3 3 0 0 0 | 3 3 3 3 3 3 |
| noise through the receiver's filter | 3 3 3 0 0 0 | 3 3 3 3 3 0 |
| carriers 6 dB over their band | 3 3 3 0 0 0 | 3 3 3 3 3 0 |
| carriers 9 dB over their band | 3 3 3 0 0 0 | 3 3 3 3 3 0 |
| carriers 12 dB over their band | 3 3 3 3 3 3 | 3 3 3 3 3 0 |
| carriers 15 dB over their band | 3 3 3 3 3 3 | 3 3 3 3 3 0 |
| a step of 10 dB in the noise | 3 3 3 0 0 0 | 3 3 3 3 3 3 |
| a step of 20 dB in the noise | 3 3 3 0 0 0 | 3 3 3 3 3 3 |
| a rise of 12 dB over two minutes | 3 3 3 0 0 0 | 3 3 3 3 3 3 |
| bursts of static 15 dB over the noise | 3 3 3 0 0 0 | 3 3 3 3 3 3 |
| noise that wanders by up to 4 dB | 3 3 3 0 0 0 | 3 3 3 3 3 3 |
| a voice-like signal 12 dB over the noise | 3 3 3 0 0 0 | 3 3 3 3 3 3 |
| a narrow receiver filter (500 to 2300 Hz) | 3 3 3 3 0 0 | 3 3 3 3 2 0 |
| a narrow filter and a voice-like signal 12 dB over the noise | 3 3 3 3 0 0 | 3 3 3 3 3 0 |
| white noise, poor fading | 3 3 3 0 0 0 | 3 3 3 3 3 3 |
| noise through the receiver's filter, poor fading | 3 3 3 0 0 0 | 3 3 3 3 3 0 |
| carriers 6 dB over their band, poor fading | 3 3 3 0 0 0 | 3 3 3 3 3 0 |
| carriers 9 dB over their band, poor fading | 3 3 3 0 0 0 | 3 3 3 3 3 1 |
| carriers 12 dB over their band, poor fading | 3 3 3 3 3 3 | 3 3 3 3 3 0 |
| carriers 15 dB over their band, poor fading | 3 3 3 3 3 3 | 3 3 3 3 3 0 |

(Where the fixed detector sees the frames at 3, 0 and -3 dB in the rows with carriers of 12 and 15 dB, it is busy all the time: it sees everything because it sees nothing else.) What each did with no frame: the seconds busy in the quiet part, the seconds
the radio would be held for (each busy period at most the 20 s cap) and the longest period; and the seconds busy beside the frames, away from them:

| the channel | fixed 14 dB: seconds busy with no frame (of 150), held (cap 20 s), longest | automatic: the same | fixed: busy beside the frames | automatic |
|---|---|---|---|---|
| white noise | 0, 0, 0 | 0, 0, 0 | 0 s | 0 s |
| noise through the receiver's filter | 0, 0, 0 | 0, 0, 0 | 0 s | 0 s |
| carriers 6 dB over their band | 0, 0, 0 | 0, 0, 0 | 0 s | 0 s |
| carriers 9 dB over their band | 0, 0, 0 | 0, 0, 0 | 6 s | 0 s |
| carriers 12 dB over their band | 150, 20, 150 | 0, 0, 0 | 82 s | 0 s |
| carriers 15 dB over their band | 150, 20, 150 | 0, 0, 0 | 84 s | 0 s |
| a step of 10 dB in the noise | 0, 0, 0 | 0, 0, 0 | 0 s | 0 s |
| a step of 20 dB in the noise | 118, 20, 118 | 0, 0, 0 | 0 s | 0 s |
| a rise of 12 dB over two minutes | 0, 0, 0 | 0, 0, 0 | 0 s | 0 s |
| bursts of static 15 dB over the noise | 2, 2, 2 | 0, 0, 0 | 0 s | 0 s |
| noise that wanders by up to 4 dB | 0, 0, 0 | 0, 0, 0 | 0 s | 0 s |
| a voice-like signal 12 dB over the noise | 31, 20, 31 | 31, 20, 31 | 0 s | 0 s |
| a narrow receiver filter (500 to 2300 Hz) | 0, 0, 0 | 0, 0, 0 | 0 s | 0 s |
| a narrow filter and a voice-like signal 12 dB over the noise | 31, 20, 31 | 31, 20, 31 | 9 s | 0 s |

Over all the channels the mean lag from a frame's PTT ON to the beginning of the busy period is 0.5 s for Mercury's and 0.7 s for the automatic control, and the time it stays busy after the frame's PTT OFF is about 1.5 s for both where nothing else
holds Mercury's. Frames of 3 dB and under, which Mercury's 14 dB sees 42 times of 180 (and only where a carrier or a voice keeps it busy anyway), the control sees 144 times of 180: all of those at 3 dB, all but one of those at 0 dB, and some at -3 dB. The variants
tried on the same spectra are the lines under each channel of `scripts/mercury-measure autobusy`: not flattened is busy for ever behind a narrow filter (the middle of the passband stands 20 dB over its slopes); 5 dB and 4 bands lose the frames at 0 dB behind that
filter; 3 dB stays busy for seconds after a frame (noise crosses it now and then); no smoothing stays busy for seconds after a frame; a hang of 1.5 s makes the whole 2.2 s. Ten minutes of made-up noise at each of three levels give no false busy
(`tests/test_channelbusy.py`), and a real frame of a second real Mercury is seen and let go (`tests/test_mercury_scope_real.py`).

The decision: the automatic control is used whenever the spectrum is read, and the fixed 14 dB is the fallback (a Mercury without the UI interface, a link that fails). There is no setting. What it does not show: the channels are the simulator's, steady noise with
the steps, carriers, static and a voice that were made up for it, not a recording of a band; a real 40 m may have a shape that none of them has, and the control has not been on the air. A signal as wide as the whole passband that stays for minutes
(a broadcaster on the dial) is a frame's width and more and is busy, as for Mercury's, and holds our frames until the hold's cap (12 s) and the chain's budget let the radio go; a signal narrower than 450 Hz (RTTY, PSK31, FT8) is not seen, and a station on one of those can still be talked over.

## What `scripts/mercury-measure vox` measured: the VOX radio's attack and the lead-in

A radio keyed by VOX (`mercury/keying = vox`: no PTT line, the radio keys itself on the audio) starts to transmit only when its VOX has heard audio for its attack time, so the first part of what Mercury plays is not on the air. Mercury (`modem/modem.c`,
`send_modulated_data` and `key_and_play`) plays `ptt_on()` (nothing with no PTT line), a sleep of `tx_delay_ms` (10 ms), 100 ms of silence (`TX_HEAD_SILENCE_MS`: a VOX does not hear it), and then the frame's audio, which begins with the preamble that the
receiver acquires on. The DATAC3 preamble is one modem frame of the mode: 5 OFDM symbols of 22 ms (`ts` 16 ms and `tcp` 6 ms in `modem/freedv/ofdm_mode.c`, 176 samples each), 880 samples, **110 ms**; the postamble is as long, and the 29 modem frames
of data between them are 3.19 s (the audio is 3.41 s, 27280 samples). Mercury's receiver (`ofdm_sync_search_burst` in `modem/freedv/ofdm.c`) looks for the preamble and for the postamble, and decodes back from whichever it finds first, which is why a frame
whose preamble is cut is sometimes still heard.

The measurement (3 November 2026): two real Mercury instances on the simulated channel, the sender's link muted for the first N ms of every transmission, counted from the first sample of audio that is not zero (`Attack` in `tests/support/hfchannel.py`), 20 frames for each N, on a flat channel at 20, 10 and
3 dB SNR in 3 kHz and on the poor fading channel at 3 dB; frames delivered of 20, once with Mercury as it is and once with a lead-in of 150 ms (`tx_leadin_ms = 150`, the build with `packaging/mercury/leadin.patch`):

| the first N ms muted | flat 20 dB, as is | flat 20 dB, 150 ms lead-in | flat 10 dB, as is | flat 10 dB, 150 ms lead-in | flat 3 dB, as is | flat 3 dB, 150 ms lead-in | poor 3 dB, as is | poor 3 dB, 150 ms lead-in |
|---|---|---|---|---|---|---|---|---|
| 0 | 20 | 20 | 20 | 20 | 20 | 20 | 18 | 19 |
| 20 | 20 | 20 | 20 | 20 | 20 | 20 | 19 | 20 |
| 40 | 20 | 20 | 20 | 20 | 20 | 20 | 18 | 19 |
| 60 | 20 | 20 | 20 | 20 | 20 | 20 | 18 | 20 |
| 80 | 17 | 20 | 19 | 20 | 20 | 20 | 17 | 19 |
| 100 | 0 | 20 | 10 | 20 | 20 | 20 | 18 | 20 |
| 150 | 0 | 20 | 8 | 20 | 20 | 20 | 16 | 19 |
| 200 | 0 | 20 | 8 | 20 | 20 | 20 | 14 | 20 |
| 250 | 0 | 0 | 7 | 12 | 18 | 20 | 5 | 17 |
| 300 | 0 | 0 | 3 | 5 | 3 | 20 | 4 | 17 |

Reading it: with Mercury as it is, a VOX that loses up to 60 ms of a frame loses nothing, at 80 ms the loss begins on a strong signal (3 frames of 20 at 20 dB), at 100 ms none of the frames are heard at 20 dB and half at 10 dB, and a weak signal holds out longer
(3 dB flat loses nothing up to 200 ms). The poor channel loses a tenth of the frames at any N, the fading's own loss (18 of 20 with nothing muted), and more from 150 ms on. A weak signal surviving a lost preamble better than a strong one is what was measured; it was not
chased further. With 150 ms of tone ahead of the preamble every point up to 200 ms is as good as with nothing muted (the poor channel's one or two frames in 20 are the fading's own), and the loss comes back when the radio loses more than the tone and the 60 to 80 ms the preamble can spare:
from 250 ms on, first on a strong signal (0 of 20 at 20 dB, 12 at 10 dB). 150 ms was chosen for a VOX that needs up to 200 ms; it costs 150 ms of the channel's 3.8 s for every frame of a station on VOX, and nothing for any other keying. The lead-in is audio on purpose: silence does not trigger a VOX. The tone is below the 1219 to 1781 Hz that the mode
occupies, and ends before the preamble begins (the table's 0 ms rows are as good with the tone as without). The key is written only for VOX (`ini_text` in `neoaprs/mercury.py`); Mercury's ini reader asks for the keys it knows and ignores any other (`cfg_read` in `common/cfg_utils.c`), so a Mercury that does not know `tx_leadin_ms` would start and play frames as before, and there a VOX radio would have the table's left-hand columns. The patch changes the broadcast and ARQ data frames, which are what NeoAPRS sends, and not the ARQ keydown or the MFSK acknowledgement.

## The channel the measurements were made on

`tests/support/hfchannel.py` is the air between real Mercury instances on one computer: every station hears the sum of the others at a chosen signal-to-noise ratio, through a gain and a delay per link,
and since this change through a fading channel per link. It was checked against the two simulators Mercury's own figures rest on:

- **The signal-to-noise ratio** is counted as codec2's `ch` (`modem/freedv/ch.c` in Mercury's tree, the simulator behind the delivered-frames table of Mercury's its document MODES) counts it: the signal's
  own power against the noise in 3 kHz. `ch` measures the signal's power over its whole input; the channel's reference is the measured RMS of a DATAC3 frame, 7276 of 32768 (`REFERENCE_RMS`), which is
  within half a decibel of the level `ch`'s rule of thumb `SNR3k = -No - 14.82` stands for (about 7000). Before this change the reference was an assumption of a peak at half scale and a crest factor of
  10 dB (5181), so the channel's "30 dB" was 33 dB; the figures in the earlier notes are 3 dB optimistic.
- **The fading** is the Watterson channel of ITU-R F.1487 as Mercury's own simulator implements it (`common/watterson.c`): two paths of equal power, each multiplied by a complex Gaussian process with a
  Gaussian Doppler spectrum whose spread (twice the standard deviation) is the preset's, the second path delayed. The presets are CCIR 520-2's: good (0.5 ms, 0.1 Hz), moderate (1 ms, 0.5 Hz), poor (2 ms,
  1 Hz), flutter (0.5 ms, 10 Hz); Mercury has the same four as `ccir-good` to `ccir-flutter`. codec2's `--mpp` has the poor channel's parameters, with the spreading functions made by an Octave script whose
  spectrum may be narrower (its filter is designed on the magnitude, which no document resolves). The tests hold the tap process to unit power and to the Gaussian autocorrelation, the transformer that makes
  the analytic signal to within 0.1 dB from 500 to 3500 Hz, and a steady two-path channel to an exact echo.
- **The check against codec2's table:** DATAC3 on the poor channel at 0 dB delivered 19 of 24 beacons (79 percent) in the simulation's step and the frames of the decode measurement below, where
  codec2's table says 74 of 100 single frames. Mercury's own notes give DATAC3 on a flat channel 140 of 149 frames at -3.8 dB and 6 of 143 at -4.8 dB (its its document HARQ-FINDINGS), the cliff the decode
  measurement finds too.

## What `scripts/mercury-measure decode` measured

Frames delivered of 50 sent, one station to another, at each signal-to-noise ratio in 3 kHz (the reported SNR is the mean of Mercury's `SN` lines for the frames it decoded):

| channel | -6 dB | -4 dB | -2 dB | 0 dB | 2 dB | 3 dB | 4 dB | 6 dB | 8 dB | 9 dB | 10 dB | 12 dB | 15 dB |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| flat (noise only) | 0 | 43 | 50 | 50 | 50 | | 50 | 50 | 50 | | 50 | | |
| poor (CCIR 520-2: 2 ms, 1 Hz) | | | | 39 | | 48 | | 50 | | 50 | | 50 | 50 |
| reported SNR, flat | | -3.3 | -2.2 | -0.7 | 1.1 | | 2.9 | 4.7 | 6.2 | | 7.7 | | |
| reported SNR, poor | | | | -0.6 | | 1.6 | | 3.6 | | 5.1 | | 6.2 | 6.8 |

The flat channel's cliff is between -4 and -6 dB, where Mercury's own notes put it; the poor channel loses a fifth of the frames at 0 dB (codec2: 74 of 100) and nothing from 6 dB up. The reported SNR
reads 1 to 2 dB under the true one from 0 to 10 dB and flattens above.

The weak link of `scripts/mercury-sim` is 27 dB below the others, 3 dB of SNR at the channel's 30 dB: inside the flat channel's margin, so that a lost frame there is a finding to read and not a
failure of the run.

## What 1.9.24 changes for the numbers

Every measured figure above was measured on 1.9.21. The source of 1.9.24 (1.9.22 and 1.9.23 included) leaves the DATAC3 waveform and its acquisition as they were: the lower acquisition threshold of 1.9.23
(0.45 to 0.40, `modem/freedv/ofdm_mode.c`) is DATAC15's and DATAC16's only, the frequency shift its notes call 6 dB low was in the bench's tools (`utils/watterson_test`), not in the modem, and a broadcast
frame is framed, padded and keyed by the same code (`send_modulated_data`, `bcast_frame_and_queue`). What can move a figure is the receiver: since 1.9.22 a decoder that loses its sync searches from the start
of its buffer again instead of from old audio (`ofdm_set_sync`), and the busy detector decides as before but logs each verdict. So these are measured again with `scripts/mercury-measure`, and a figure that
moved moves its constant:

- `frame`: the frame's time on the air (3.80 s), the delivery (3.68 s, 3.78 s at the slowest), the RMS of a frame (7276 of 32768, `REFERENCE_RMS` of `tests/support/hfchannel.py`);
- `decode`: the table of frames delivered on the flat and the poor channel, and the reported SNR;
- `busy`: the busy threshold's table (the frame seen from which SNR, the carrier and the noise step that hold the radio);
- `autobusy`: the automatic control's table;
- `vox`: the frames a VOX radio loses to its attack time, with and without the lead-in;
- `acks`: the acks over the poor channel.

`beacons` is arithmetic and stays.

## What 1.9.25 changes

The DATAC3 waveform, its frame of 126 bytes, its SNR estimate, the busy detector and the spectrum are as in 1.9.24 (`modem/freedv/ofdm_mode.c`, `datalink_broadcast/bcast_modes.h`,
`modem/freedv/freedv_700.c`, `modem/channel_busy.c`); the new modes come after the old ones, so `-m 1` is still DATAC3. Broadcast frames pass between 1.9.24 and 1.9.25 both ways: on the
simulated channel 10 of 10 each way at 20 dB and at 3 dB SNR, every payload unchanged. The connected (ARQ) mode does not connect across the two; NeoAPRS does not use it.

Mercury now plays every mode 4 dB louder (`TX_BASE_GAIN`, `modem/modem.c`). NeoAPRS gives it the operator's gain less 4 dB (`TX_GAIN_TRIM_DB`), so a station's levels are what they were:
`scripts/mercury-measure frame` on 1.9.25 measured the frame's peak at -6.4 dBFS and its RMS at 7275, as before; the frame is 3.80 s, the delivery 3.66 s. With the same daemons,
`scripts/mercury-sim` gave the same results on 1.9.24 and 1.9.25 (every expectation held, the same beacons heard on the poor channel, 17 of 24), and `scripts/mercury-bench` the same
times (beacon 3.8 s, message acked 10.9 s). The lead-in still saves a frame whose first 100 ms are cut (5 of 5 at 20 dB).

## What 1.9.26 changes

Nothing that a figure above rests on. The DATAC3 waveform, the broadcast frame, the busy detector, the spectrum and the UI interface are the files of 1.9.25
(`modem/freedv/`, `datalink_broadcast/`, `modem/channel_busy.c`, `gui_interface/websocket/` are unchanged), and so are the command line (`main.c`), the audio
backends and their log lines (`audioio/`) and the log's format (`common/hermes_log.c`). What moved is the connected (ARQ) mode, which NeoAPRS does not use, and the
control port: its commands are now read as whole words (`TUNE OFF junk` is refused), which `TUNE <level>` and `TUNE OFF` as the daemon writes them pass, and a
new `DRIVELEVEL` attenuates the transmit gain, 0 dB unless a host sends it, which the daemon never does. The ini keys the daemon writes are read as before, and
the lines it reads (`PTT ON`, `BUSY ON`, `SN`, `IAMALIVE`, the sound card's lines) are written by the same code. Every patch applies; the loopback and lead-in
patches only moved by some lines. `scripts/mercury-sim` on 1.9.26 (the CI's job `sim`) held every expectation and heard the same
17 of 24 beacons on the poor channel as on 1.9.24 and 1.9.25. The other proofs on GitHub's runners are in [modem-updates.md](modem-updates.md).

## How to make the numbers again

```bash
scripts/mercury-measure frame
```

```bash
scripts/mercury-measure decode --snr -6,-4,-2,0,2,4 --fading poor
```

```bash
scripts/mercury-measure acks --messages 20 --fading poor --snr-one 6
```

```bash
scripts/mercury-measure vox --snr 10 --attack-ms 0,40,80,100,150,200 --leadin-ms 150
```

```bash
scripts/mercury-measure beacons
```

```bash
scripts/mercury-measure autobusy --batch 1 --record work/autobusy
scripts/mercury-measure autobusy --replay work/autobusy.0.json,work/autobusy.1.json
```

Each needs the Mercury of the checkout (`scripts/build-mercury --install`) but `beacons`, which is arithmetic; `--report FILE` writes the result as JSON, `--first-port N` lets two runs share the
machine, and a `decode` point of 50 frames takes about four and a half minutes, so a table is made by several runs at once with different ports. The simulation itself is `scripts/mercury-sim`
(`scripts/check --stage sim`, the CI job `sim`; `scripts/mercury-measure busy` makes the busy-threshold table above, about twenty minutes): `docs/development.md`, "The simulators".
