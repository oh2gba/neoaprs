# Hamlib: the rigctld NeoAPRS carries

NeoAPRS reads and sets a radio's frequency, and may key it, through Hamlib's `rigctld`. Every package carries its own,
built from a pinned release, and the daemon starts one for each radio whose Radio control is a radio model. This document
is for the maintainer: what is carried, how it is built, how it runs, where the model list comes from, what tests prove it,
and what only a real radio can show. The operator's side is [the manual's Radio control](manual/radio-control.md).

## What is carried

| What | Value |
|---|---|
| Program | `rigctld` alone (`rigctld.exe` on Windows), the Hamlib library linked in; no other Hamlib program and no library file |
| Pin | `VERSION`, `SOURCE_URL`, `SOURCE_SHA256` in `neoaprs/hamlib.py`; `PREVIOUS_VERSION` and `PREVIOUS_SHA256` the one before (`scripts/build-hamlib --previous`) |
| Source | the release asset `hamlib-<version>.tar.gz` of https://github.com/Hamlib/Hamlib/releases, a configured tarball (no autotools needed), checked by its SHA-256 before it is unpacked |
| Patches | none: the source is built as released |
| Beside it | `COPYING`, `COPYING.LIB`, `LICENSE`, `AUTHORS` from the source, and `SOURCE.txt`, written by the build: the source's address and SHA-256, the configure line, the compiler, "no patches" |
| Licences | the library LGPL-2.1-or-later, the program GPL-2.0-or-later; it runs as a separate program on the loopback, as Direwolf and Mercury do. Named in the README's licence paragraph, `packaging/deb/copyright` and Settings → About |
| Source offer | `SOURCE.txt` names the archive by its address and SHA-256, as Mercury's and Direwolf's do; no source tarball is attached to a release |
| Wheel | carries none: `hamlib.find()` gives None, the page offers no models, only rigctld and flrig run by the operator |

NeoAPRS only ever starts the shipped program, never one from the PATH. Hamlib 4.7 and not 5: Hamlib's README says 5 brings
incompatibilities and that applications stay on 4.7 until they announce support for 5. NeoAPRS speaks rigctld's text
protocol, not the C API, so a move to 5 is a pin change proven by `tests/realrig`.

## How it is built

`scripts/build-hamlib` builds the pin on each target, as `scripts/build-direwolf` and `scripts/build-mercury` do for theirs:

```
./configure --without-libusb --without-cxx-binding --without-readline --without-indi --without-xml-support \
            --disable-shared --enable-static
make            # then tests/rigctld, stripped
```

- `--without-libusb` loses only USB receivers and SDR kits (the SoftRock and Si570 kits, the FUNcube dongles, FiFi-SDR,
  FA-SDR, Elektor SDR-USB, Digital World Traveller): measured by a build with and without it and `rigctld -l` compared. No
  radio with a serial CAT port is lost.
- The configure script asks for a C++ compiler and pkg-config even with `--without-cxx-binding`, so every build container
  has both.
- The build checks what the program links: on Linux the C library alone (`readelf -d`, and the newest glibc it asks for is
  printed), on macOS the system's libraries alone (`otool -L`), on Windows Windows' own DLLs alone (the import table). It
  checks `--version` against the pin and, on Linux, starts the Dummy rig and sees it listen on 127.0.0.1 alone.
- `--install` puts the folder into `.venv/tools/hamlib`, where the tests and a daemon of the tree find it; `--tar` makes the
  tarball the release jobs pass on; `--source FILE` builds from an archive at hand.

| Target | Built in | Shipped in | Folder on disk | Tarball |
|---|---|---|---|---|
| Linux x86_64 (AppImage, .deb, container) | `ubuntu:22.04` container, gcc | `tools/hamlib/` | 12.0 MB | 1.5 MB |
| Linux arm64 (.deb, Raspberry Pi) | `ubuntu:22.04` container on an arm64 runner | `tools/hamlib/` | 11.7 MB | 1.4 MB |
| Windows x86_64 | `debian:trixie` container, MinGW-w64, `LDFLAGS=-all-static` | `bin\hamlib\` | 11.2 MB | 1.4 MB |
| macOS arm64 | the `macos` job, clang, `MACOSX_DEPLOYMENT_TARGET=14.0` | `Contents/Resources/tools/hamlib/` | 10.6 MB | 1.2 MB |

The sizes are those the build printed (MiB) in the release test build of 30 November 2026, nearly all of it the program; a package grows by about the tarball's size. On Windows
`-all-static` links the library, winpthread and the compiler's runtime in, so no DLL travels beside the program.
`packaging/windows/smoke_hamlib.py` runs in every package's smoke test: `--version`, then the Dummy rig on a loopback port,
which must listen on nothing else. The CI jobs that build and carry it are in [`docs/development.md`](development.md)
(`hamlib`, `hamlib-windows`, `macos`, and `rig` in `ci.yml`).

## How NeoAPRS runs it

One rigctld for each radio whose Radio control is a model (`radio/<id>/rig` = `hamlib:<id>`). The radio's driver owns the
control (`neoaprs/rigcontrol.py`): it starts it before the modem and stops it after, so a modem restart leaves it running.
The parts: `neoaprs/rigprogram.py` the child program, `neoaprs/riglink.py` the one connection to it,
`neoaprs/rigbackends.py` the four backends (our own rigctld, the operator's rigctld, flrig, and the Dummy types' made-up
radio), `neoaprs/rigkeyer.py` the keying.

**The command line**, made by `hamlib.command()` and nowhere else:

```
rigctld -m MODEL -r CATPORT [-s SPEED] -T 127.0.0.1 -t PORT [-P RTS|DTR -p CATPORT] \
        -C cache_timeout=0,poll_interval=0,disable_yaesu_bandselect=1[,rts_state=OFF][,dtr_state=OFF]
```

- `-T 127.0.0.1` always: rigctld has no authentication. The port is one the system gives on the loopback; it is never
  stored, shown or offered to anyone.
- `cache_timeout=0` and `poll_interval=0`: with Hamlib's cache on, a read right after a set only echoes the request, and the
  poll thread would turn the cache back on. With it off the keyer's key-up confirmation is a real read.
- `disable_yaesu_bandselect=1`: a band change on most Yaesu radios would recall the band stack, and with it a stored mode.
  NeoAPRS changes the mode only as `radio/<id>/rig_mode` asks, after the frequency.
- `rts_state=OFF`, `dtr_state=OFF`: Hamlib leaves the lines as the system's open leaves them, and Linux raises both. Left
  out for the line that keys (`-P RTS`, `-P DTR`) and RTS for a model whose handshake is hardware, which `rig_open` refuses.
- `-s` only for a speed the operator chose. The CAT port must name a serial device (`/dev/...` or `COMn`): Hamlib takes
  anything else without a `/` for a network host, so the setting refuses it.

**Starting.** On Linux a CAT port whose RTS or DTR keys (`rig:rts`, `rig:dtr`) is first left at speed 0, as a modem's
keying port is (docs/mercury.md), so its open raises neither line. The child is started with the pid file `rig.pid` in the radio's folder. It is taken only once the listener
on its port is the child's alone (polled for up to 5 s; on Windows a listener of the child's own child counts, for the
venv's launcher). An exit within that time or a foreign listener: another port, three in all, then the control is silent
and the log says why. On every connection the first line is `\get_conf rig_pathname`, and nothing else goes until the answer
names our CAT port (compared as bytes). A program that names another one is ended; after three such runs in a row it is not
started again.

**Running.** One connection, one command at a time: key commands first, then a frequency set, then the reader's `f` and
`m` every 2 s (not while the radio is keyed, nor for 1 s after a key-up). A frequency is never written while the radio is
keyed. With `radio/<id>/rig_mode` set, each frequency chosen (the present one too) is followed by `M <mode> -1`: -1 is
`RIG_PASSBAND_NOCHANGE`, so the operator's filter stays, and Hamlib 4.7 writes nothing when the rig is already in that
mode (the carried 4.7.2: `include/hamlib/rig.h` defines `RIG_PASSBAND_NOCHANGE` as -1, `src/rig.c` `rig_set_mode`
returns at once for it when the mode is already set, and rigctld(1) says "-1 for no change"). A second after it, and not
while keyed nor a second after a key-up, the dial is read once; a dial the mode moved gets the frequency once more, and no
more. The whole step ends within the 30 s of the choice: a write starts only with 6 s of it left, else it is left out and
the reader's next reading shows the dial. A refused mode is one line in the log; the frequency stays chosen. flrig gets
the rig's own name from `rig.get_modes` (`FLRIG_NAMES` in `neoaprs/rigptt.py`: DATA-U, USB-D and the like for PKTUSB,
FM-N or NFM for FM where plain FM is not listed). A connection closed without an answer is the radio off or its cable out: the state is `silent` and the link tries
again after 1, 2, 4, 8, then every 10 s.

**A crash.** An exit after the start is restarted after 1, 2, 5, 10, then 30 s, and at once while a key-up is owed (the
keyer's marker `rig-keyed`), so the owed key-up goes through the new program. The keyers' address `own:<radio id>` outlives
the program and the modem run, so a key-up owed by one modem run is taken over by the next.

**Stopping.** The modem stops first and its keyer's key-up is confirmed; the control then waits until no keyer of its
address owes one, at most 10 s (beyond that the log says the radio may still be keyed and the marker stays for the next
start); the link closes; the program gets SIGTERM and is killed after 3 s. On Windows it is ended as a tree at once: rigctld
has no clean stop there. Hamlib's `rig_close` drops an RTS or DTR keying line but does nothing for a CAT key-down, which is
why the key-up comes first.

**Never left behind.** At the daemon's start, before any keyer, every radio folder's `rig.pid` is read and a rigctld it
names is ended, known as ours by its `-C` value (on Windows by the shipped program's path, and ended as a tree). This matters on
Windows, where Hamlib opens a COM port without sharing and an orphan would hold the port; on Linux and macOS an orphan and a
new rigctld would both write to the radio.

**No devices.** Under the no-devices switch (`neoaprs/nodevices.py`) only Hamlib's Dummy (model 1) may start. A station
never stores model 1 as its control (`neoaprs/rigsetting.py` refuses it); the Dummy radio types use their own made-up radio.

## The model list

`scripts/gen-rigmodels` writes `neoaprs/rigmodels.json` from the pinned build: the ids from `rigctld -l`, the rest of each
record from `rigctld -m <id> -u` (dump caps, which opens no port), the PTT type from the pinned source. The file is
committed, so the tests and the page work without a build, and names the Hamlib version at its top.

- Kept: a model on a serial port (`Port type: RS-232`, which USB serial ports are) that can set and get the frequency and
  whose status is not Buggy. Left out: Hamlib's software back-ends (its own rigctl and flrig back-ends and the like) and
  network-only or USB-only models. At the pin that is 265 models and the Dummy.
- A record: id, maker, name, status (Alpha, Untested, Beta, Stable), the serial speeds, the handshake (none, xonxoff,
  hardware), whether the model can be keyed by command, and whether it takes a data key (`T 3`; the TS-590 family among
  others). The page marks Alpha and Untested as "not yet tried", offers no keying by command for a model that has none and
  no RTS of the CAT port where RTS is the handshake.
- The Dummy (1) stays in the file for the tests and is never in the page's list.
- `scripts/gen-rigmodels --check` fails on any difference; the `rig` job of `ci.yml` runs it against the program it built.
  `neoaprs/rigmodels.py` loads the file.

## The tests

- **The scripted fake rigctld**, `tests/support/fakerig.py`: it speaks the text protocol on 127.0.0.1, records every line
  with its time, and behaves as told: answers, radio off, cable pulled, a hand on the dial, Hamlib's cache, refusals, slow
  answers, a foreign program, an exit, an empty mode. Every test of the control, the link, the keying order, the frequency
  change and the stop order runs against it; the program's own tests run a small stand-in program in the test's folder.
- **The guard**, `tests/support/guards.py`: a test that is not a `realrig` one and starts a shipped rigctld fails, and so
  does a test that reaches the rigctld of the machine it runs on.
- **`tests/realrig`**, marker `realrig`: the shipped rigctld on Hamlib's Dummy alone, skipped where it was not built
  (`scripts/build-hamlib --install`). It listens on 127.0.0.1 alone and names the CAT port it was given; each `-C` token is
  read back with `\get_conf`; a set frequency reads back exactly; the key commands are taken; a rigctld killed while keyed
  is started again at once and the key-up goes through the new one. Linux only: Windows refuses the Dummy's file path as a
  CAT port; `smoke_hamlib.py` covers Windows and macOS.
- `tests/test_hamlib.py` (the command line, every row of the line states), `tests/test_hamlib_build.py` (the build's names,
  checks and refusals), `tests/test_rigmodels.py` (the filter, the records, the version against the pin) and
  `tests/test_hamlib_packaging.py` (rigctld in every package).

A new Hamlib is taken as [Taking a Hamlib update](modem-updates.md#taking-a-hamlib-update) says.

## The hand check on real radios

What only a real radio shows, for the owner's FTDX101 (`FTDX-101D` or `FTDX-101MP`) and FTX-1, and for a user's FT-710 and
Icom (IC-7300 or IC-705). Each step: what to do, then what to see.

1. Radio control: the model; CAT port: the first ("Enhanced") port; Speed: (default). Press Test: "Radio answers:" with the radio's frequency and mode.
2. Watch the radio while pressing Test: its VFO, split and mode do not change and it does not transmit.
3. Note the mode word Test shows in DATA-U and in plain USB (expected `PKTUSB` and `USB`; on the Icom in USB-D).
4. Choose 14.1070 on the mark's menu: the radio goes to 14.107.00, mode and filter as before.
5. From 14.107 choose 7.0410: the band changes and the mode stays (no band-stack recall); the antenna is the one used on 40 m.
6. Turn the dial by hand: the mark follows within 2 s; the next PSK Reporter spot has the new frequency.
7. Choose a frequency, then turn the dial at once: the mark ends where you turned it; the radio is not put back.
8. Set the radio to LSB, then CW: the mark turns to the warning colour; a beacon still goes out.
9. Keying RTS on the second ("Standard") port, radio in DATA-U: a beacon goes out and is heard (PSK Reporter or another station).
10. Keying By the radio's control, radio in DATA-U: the same; the audio sent is the sound card's (no room noise on the monitor).
11. Same keying, radio in plain USB: the mark warns; transmit once and note whether the radio sends the microphone or the sound card.
12. Choose a frequency while a beacon is on the air: the change waits until the beacon ends.
13. Switch the radio off during a beacon: the mark's frequency greys, frames wait; switch it on: the frequency is back and the radio is not left keyed.
14. Pull the CAT USB cable during a beacon keyed by the control: note how long until the radio stops by itself (its time-out).
15. Kill the daemon hard while idle and start it again: it starts normally and the radio answers.
16. Linux, nothing else open: switch the radio on, then start NeoAPRS: the radio does not key when its CAT port opens (RTS and DTR stay low).
17. FTX-1 (its CAT port has no hardware handshake): Keying RTS of the CAT port; watch the TX light when the control starts (at the radio's start, after a restart of NeoAPRS and after a change of the radio's settings): the TX light does not flash, not even for a moment. Then a beacon goes out keyed by that line.
18. With a keying line on the radio's second port, watch the radio when the modem starts (the radio enabled, a Radio control changed): the keying port's line does not key it.
19. Linux: open WSJT-X on the same CAT port while NeoAPRS controls it: note what happens (both may talk; expected to misbehave).
20. Windows: steps 1, 4, 9, 10 and 16, with the radio's COM port above COM9 if the machine has one.
21. Windows, FTX-1: Keying RTS of the CAT port, stop the radio in NeoAPRS during a beacon: the line drops and the radio stops sending.
22. Mode USB data in the radio's box, radio in USB: choose a frequency on the mark: the radio goes there in DATA-U (USB-D on the Icom), the filter as before, and the dial stays exactly on the frequency chosen.
23. With that Mode, switch the radio to LSB by hand and choose the frequency it is on again: it jumps back to DATA-U; Mode Leave as it is: the same choice changes no mode.

FT-710: steps 1, 2, 4, 5, 6, 10. Icom: steps 1, 2, 3, 4, 6, 10 with its one USB port for CAT; keyed by the control, the audio
sent is the USB audio in USB-D and the microphone in plain USB.
