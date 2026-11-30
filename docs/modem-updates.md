# What proves a modem update

NeoAPRS carries three programs of other projects: Rhizomatica's Mercury (the HF modem), WB2OSZ's Direwolf (the sound-card
modem for 1200 and 300 baud) and Hamlib's rigctld (the radio's control by a radio model). Their pins are the constants at the
head of `neoaprs/mercury.py`, `neoaprs/direwolf.py` and `neoaprs/hamlib.py`; [MAINTAINING.md](MAINTAINING.md) has the steps of
moving the modems' pins, and [Taking a Hamlib update](#taking-a-hamlib-update) below those of Hamlib's. This page says which runs prove a new version, and what is still
proven by hand or not at all, so that an update is a change of the pins and a green run of these workflows:

- `ci.yml`: the suite on Linux and Windows, the job `sim` (the HF net of `scripts/mercury-sim` on the real Mercury) and the job
  `rig` (the pinned rigctld built, the model list checked against it, `tests/realrig` on Hamlib's Dummy rig);
- `realmodems.yml`: on every push to master, every night and by hand; the release waits for it (`scripts/release`, step
  `realmodems`). Linux: the stations on virtual cables ([realmodems.md](realmodems.md)), the program tests of
  `tests/realmodems/test_mercury_program.py`, the suite's tests of the real programs; Windows: `tests/realmodems/test_windows.py`
  on the builds for Windows, and `smoke_hamlib.py` on the rigctld built for Windows;
- `release.yml`: the builds for every system, and the smoke tests of the installed programs.

## The table

Linux x86-64 is GitHub's `ubuntu-26.04`, arm64 its `ubuntu-24.04-arm`, Windows `windows-2025`, macOS `macos-26`. NeoAPRS carries no
Direwolf on macOS.

| modem | what | Linux x86-64 | Windows | macOS | Linux arm64 |
|---|---|---|---|---|---|
| Mercury | builds, every patch applies and is found in the source | realmodems, sim, release | realmodems (`windows-builds`), release | release | release |
| Mercury | starts and ends cleanly | realmodems (`test_mercury_program`), sim | realmodems: ends in order on Ctrl-Break, the daemon's way | release: `mercury -V` | release: `-V` and its sockets |
| Mercury | carries frames between two stations | realmodems: the daemons on two ALSA ends of a cable; sim: daemons on the fifo backend | no (below) | no | no |
| Mercury | the pinned version against the previous, both ways | realmodems (`test_old_and_new`: G new and B old, then G old and B new; a message and its ack each way) | no | no | no |
| Mercury | the patches hold | loopback: refused from the runner's own address, and the build reads the socket table; lead-in: `tests/test_mercury_leadin.py`; ffcpu: the build links on Ubuntu 26.04; initfail: `test_mercury_program` (a keying port that is not there ends the program) | loopback: `smoke_mercury.py` (realmodems, release); sigbreak and flush: `test_windows`; dsound: the build refuses a program that imports dsound.dll | the build | the build, and the socket table |
| Mercury | the lines NeoAPRS reads still appear | realmodems (`test_mercury_program`): the start lines, `PTT ON` and `OFF`, `BUSY ON` and `OFF`, `SN`, `IAMALIVE`, `TUNE` and `TUNE OFF`, a sound card that is not there, a keying port that is not there (`Cannot open`, `Radio init failed`); the suite reads the lines of both systems in the pinned source | no | no | no |
| Direwolf | builds, every patch applies and is found in the source | realmodems, release | realmodems (with `atest.exe`), release | — | release |
| Direwolf | starts and ends cleanly | the build's quit run, `tests/test_direwolf_real.py` (realmodems) | release: `direwolf -h` | — | the build's quit run |
| Direwolf | carries frames between two stations | realmodems: 1200 baud (A and G) and 300 baud (H1 and H2) | its demodulator decodes `tests/fixtures/audio/` (`atest.exe`) | — | no |
| Direwolf | the pinned version against the previous | the pinned build decodes audio made by Direwolf 1.8.1 (`tests/fixtures/audio/`), exact counts | the same, on Windows | — | no |
| Direwolf | the patches hold | loopback, quit, rxlevel and confpath: `tests/test_direwolf_real.py`; txlevel and flush: the build reads the source | the build reads the source; `-h` names `-Q`, `-G`, `-R` | — | the build |
| Direwolf | the lines NeoAPRS reads still appear | partly: `test_direwolf_real` (ready, level), realmodems (`Channel 0: 300 baud`, no `Line N:` complaint) | no | — | no |
| Hamlib | builds from the pinned archive, the library inside, nothing the system lacks | ci (`rig`), release (`hamlib`: libc and libm alone, the newest glibc) | realmodems (`windows-builds`), release (`hamlib-windows`: the import table, Windows DLLs alone) | release (`macos`: `otool -L`, the system's libraries alone) | release (`hamlib`) |
| Hamlib | the pinned version answers as the Dummy rig on 127.0.0.1 alone | ci (`rig`: the build's check); release: `smoke_hamlib.py` in the AppImage, the .deb, a bare Debian 12 and the container image | release: `smoke_hamlib.py` in the app folder and the installed app (with `netstat -ano`); realmodems | release: `smoke_hamlib.py` in the app | release: the build's check, `smoke_hamlib.py` in the .deb |
| Hamlib | NeoAPRS finds it where it looks | release: the .deb's Python, the AppImage's doctor | release: the frozen app's doctor | release: the app's doctor | release: the .deb's Python |
| Hamlib | the text protocol NeoAPRS speaks | ci (`rig`): `tests/realrig` (the identity line, every `-C` token read back, `F` and `f`, `T` and `t`, a rigctld killed while keyed) | no (below) | no | no |
| Hamlib | the model list is the program's | ci (`rig`): `scripts/gen-rigmodels --check` | — | — | — |

## What is still by hand, or not proven

- **Windows, two stations live.** A virtual sound cable would let the daemons carry frames between two stations on the Windows
  runner, which has no sound device. VB-CABLE is donationware whose terms ask a paid licence for professional use and for use
  in an organisation, so the job installs none. Nor can mercury.exe be given a recording: its `fifo` backend opens the path
  with `O_NONBLOCK`, which Mercury's `common/os_interop.h` defines for Windows as `0200000`, the C runtime's `_O_WTEXT`, so
  the audio is read as wide text and the read fails ("Invalid argument", seen on the runner). So on Windows only
  Direwolf's demodulator is proven on audio (`atest.exe` on the recordings); Mercury there is proven to start, listen on
  127.0.0.1 alone, write its log as it runs and end in order. The installed programs on real sound cards are the
  Windows 11 N VM's (`scripts/check-windows`, [direwolf.md](direwolf.md)).
- **Mercury's lines of a lost sound card** (`the capture device delivers no audio`, `is no longer listed`, a reopen that fails with
  `AUDCLNT_E_DEVICE_INVALIDATED`) and **`Buffer full in capture buffer!`** come only from real hardware; `-z` (the list of cards)
  needs real cards. They are compared by hand with the source of a new version (MAINTAINING.md).
- **macOS and arm64** are built and started, never carrying frames.
- **Direwolf against an older Direwolf on the air**: the recordings prove the new demodulator on the old modulator's audio, not
  the new modulator heard by an old demodulator (there is one pinned Direwolf; Direwolf has had no release since 1.8.1).
- **The measured figures** of [mercury.md](mercury.md) (`scripts/mercury-measure`) are measured again by hand when a new
  Mercury changes the waveform, the busy detector or the gain.
- **Hamlib on a real radio.** The Dummy rig proves the program and the text protocol, not a back-end: a radio's CAT, the line
  states on a real port and the band change of a Yaesu are a hand check on one real radio. On macOS rigctld runs only in the
  release's smoke test: no workflow but the release has a Mac, so `tests/realrig` does not run there. On Windows the tests give
  the Dummy a CAT port that is a file path, which NeoAPRS refuses there (only a COM port is a serial port), and the suite's
  guard refuses a COM port on a rigctld command line, so `tests/realrig` runs on Linux alone; Windows proves the program
  with `smoke_hamlib.py` (realmodems, the release, the VM).

## Taking a Hamlib update

Every Hamlib 4.7 release is taken, proven by the runs above; Hamlib 5 the same way once `tests/realrig` shows the text protocol
unchanged (its README warns of incompatibilities; NeoAPRS speaks rigctld's text protocol, not the C API). The steps, in one
commit:

1. In `neoaprs/hamlib.py`, the values of `VERSION` and `SOURCE_SHA256` move to `PREVIOUS_VERSION` and `PREVIOUS_SHA256`, and
   `VERSION` becomes the new release; `SOURCE_URL` is made from it (the release asset `hamlib-<version>.tar.gz`, a configured
   tarball). `SOURCE_SHA256` is the SHA-256 of that file: `curl -L -o hamlib.tar.gz <SOURCE_URL>`, then `sha256sum hamlib.tar.gz`.
2. `.venv/bin/python scripts/build-hamlib --source hamlib.tar.gz --install` builds it into `.venv/tools/hamlib` with the options
   of `CONFIGURE` (no libusb, no readline, no C++ binding, no INDI, no XML-RPC, the library linked in); it stops when the
   archive is not the one with the SHA-256 given, when the program needs a library beyond the system's C library, and when
   `--version` or the Dummy rig's listener on 127.0.0.1 is not what it must be. A new back-end that needs libusb shows as a
   model fewer than Hamlib's own list (a build without `--without-libusb`, its `rigctld -l` compared).
3. `scripts/gen-rigmodels --source hamlib.tar.gz` writes `neoaprs/rigmodels.json` again, and its diff is read: a model renamed
   keeps its id and only changes the page's list; a model renumbered or dropped is a migration of the settings that name it
   (`radio/<id>/rig` = `hamlib:<id>`); a status that drops to Alpha or Untested gives its name the word "not yet tried".
4. `.venv/bin/python -m pytest -m realrig tests/realrig` here, then the runs on the branch: `ci.yml` (its job `rig` builds
   the pin, checks the model list and runs `tests/realrig`), `realmodems.yml` (the build for Windows, started on the Dummy
   rig) and a build for testing of `release.yml` (the jobs `hamlib`, `hamlib-windows` and `macos` build it for every system,
   with the link checks; every package's smoke test starts it): `gh workflow run ci.yml --ref <branch>`, the same for
   `realmodems.yml` and `release.yml`.
5. The hand check on one real radio when the release notes touch the Yaesu, Icom or Kenwood back-ends, or rigctld itself
   (Hamlib's `rigctld.c` and `rigctl_parse.c`): Test, a frequency chosen and read back, a band change, keying by the radio's
   control, and with keying by RTS of the CAT port, a watch for a short key at the moment the control opens the port
   ([the whole hand check](hamlib.md#the-hand-check-on-real-radios)).
6. `grep -rn` for the old version: the tarball names in `tests/test_hamlib_build.py` and `tests/test_hamlib_packaging.py`,
   and the documents. `packaging/deb/copyright` and the source offer (`SOURCE.txt`, written by the build) name no version.

The source of the carried rigctld is named by `SOURCE.txt` beside it (the release archive's address and SHA-256), as
Mercury's and Direwolf's are; no source tarball is attached to a release.

The Windows build is a cross build on Linux (`scripts/build-hamlib --windows`, MinGW-w64: `gcc-mingw-w64-x86-64
g++-mingw-w64-x86-64 mingw-w64-x86-64-dev mingw-w64-common pkg-config` on Debian), linked with `-all-static`, so that neither
winpthread nor the compiler's runtime travels as a DLL; the build reads the import table and refuses any DLL that does not
come with Windows. The clean Windows 11 N VM checks the installed program (`scripts/check-windows`, step `hamlib`).

## The recordings

`tests/fixtures/audio/` holds what Direwolf 1.8.1's `gen_packets` played of the frames NeoAPRS sends (a position, a message,
its ack and a status) at 1200 and at 300 baud, and 20 frames of 1200 baud under rising noise. The pinned Direwolf must decode
the four frames of each file unchanged and 5 of the 20. When a new Direwolf decodes more of the noisy ones, the count in
`tests/support/direwolfaudio.py` moves up with it; fewer is a finding. `python -m tests.support.direwolfaudio GEN_PACKETS FOLDER`
makes the files again.

## The previous Mercury

`PREVIOUS_VERSION`, `PREVIOUS_COMMIT` and `PREVIOUS_SHA256` in `neoaprs/mercury.py` are the Mercury pinned before the current one;
`scripts/build-mercury --previous --install` builds it into `.venv/tools/mercury-previous` with the same patches. Moving the pin
moves the old values there. A patch that no longer applies to the old source keeps its old form, under the same name, in a
folder `previous` beside the patches, which the old build takes first.
