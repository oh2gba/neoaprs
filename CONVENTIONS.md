# NeoAPRS conventions

Read this before writing a module. `docs/ARCHITECTURE.md` has the layers, `docs/development.md` how it is built and checked, `tests/README.md` the tests, `ROADMAP.md` what is planned.

## Language and tools

- Python 3.13, the venv in `.venv` of a development clone, made by `uv sync --frozen` (`docs/development.md`, "Set up and run"). `pyproject.toml` and `uv.lock`
  are the only list of dependencies. Standard library first.
- A mature library is fine where the standard library would mean writing a driver. These are the exceptions, and where each lives (`tests/test_architecture.py`
  holds the first three, bleak and the toolkits to it; the list is in `docs/ARCHITECTURE.md`):
  - **pyserial** (`serial`) for the radio's serial port, only in the adapters layer (`neoaprs/serialport.py`);
  - **Tornado** for the page's server, only in `neoaprs/web/`;
  - **pydantic** v2 (with its `pydantic_core`, `annotated-types` and `typing-inspection`) in the wire modules of `neoaprs/web/` and nowhere else; the rest of
    `neoaprs/` stays pydantic-free, because the core knows nothing of the wire format. Why: a model for every command and message gives validation with an error
    that names the field, one place where the format is written down, and the JSON Schema and TypeScript types for the page, generated;
  - **cryptography** for the certificates of the secure connection (`neoaprs/web/tls.py`), encrypted messages (`neoaprs/cipher.py`) and the signature of an update (`neoaprs/updateasset.py`, `neoaprs/services/selfupdate.py`, `neoaprs/services/selfinstall.py`);
  - **bleak** (the extra `ble` of `pyproject.toml`) for a Bluetooth LE KISS TNC as a port, only in `neoaprs/btle.py`, imported when such a port is opened, so that everything
    else runs and is tested without it (`tests/test_architecture.py` holds it to that module);
  - the desktop app's toolkits (pywebview and pystray on every system, the extra `app` of `pyproject.toml`; `gi` on Linux, built for the AppImage by
    `scripts/build-gi`, and pyobjc on macOS) only in the shells of `neoaprs/desktop/`, so that everything else of the app runs and is tested without them.
- No `aprslib`, no `pyserial-asyncio`. The APRS parser is ours (`neoaprs/ax25.py`, `neoaprs/aprs*.py`, tested against captured frames). The serial line is read
  and written by a thread of its own that hands the bytes to the one event loop with `call_soon_threadsafe` (`neoaprs/serialport.py`); no descriptor goes to the
  loop, which Windows could not wait for.
- SQL is written in one place: a statement is a function of a connection in `neoaprs/storesql.py` (and the `*sql.py` modules beside it), run by the database
  thread (`await db.read(fn)`, `await db.write(fn)`, `db.write_nowait(fn)`). No other module imports `sqlite3`, calls `execute` or holds a string that begins
  like a statement (`tests/test_architecture.py`).
- The layers are in `docs/ARCHITECTURE.md`. The size limits are here, and `tests/test_size_ratchet.py` holds them: a module of `neoaprs/` has at most **500
  lines of code**, a class **400**, a function **80** (blank lines, comments and docstrings do not count), and a function a cyclomatic complexity of at most **12**.
- The code is formatted by `ruff format` at 120 columns (`pyproject.toml`); the gate checks it. The frozen migration steps and the generated data tables are not reformatted.
- NeoAPRS is an installable package with one command: `pip install` or `uv tool install` of the wheel gives `neoaprs`, and `neoaprsw` (the same without a
  console window, for Windows) and `neoaprs-app` (the desktop app, with the extra `app`). `python -m neoaprs` is the same command, and in a clone the venv has
  it installed in editable mode.
- Everything the program needs at run time is inside `neoaprs/`, among it the built page `neoaprs/page/` (committed, package data, built by
  `scripts/build-page`) and the unit template `neoaprs/cli/neoaprs.service`. The version is `VERSION` in `neoaprs/__init__.py` and nowhere else
  (`pyproject.toml` reads it); the build backend is hatchling.
- Type hints on every function. `mypy --strict` must pass on `neoaprs/` and `tests/support/`; the test files are read by mypy too, for Linux and for `--platform win32`, for what is wrong with their names (no signature is demanded, and the types of a test's doubles are not checked). A name that only POSIX has (`signal.SIGHUP`, `os.mkfifo`, `os.geteuid`) is used in a test file by way of `tests/support/ptyline.py`, never at import without it: Windows collects the file.
- pytest, `asyncio_mode = auto`: an `async def test_*` just works. Run `.venv/bin/pytest -q tests/test_x.py`.
- Comments are few and short, in plain, conventional technical English. A comment says why, where the code cannot: a protocol rule with its
  specification section, a platform quirk, an invariant, a unit, a security reason. It never restates the code and never tells history: no dates,
  people, callsigns of real stations, releases, reviews, or "was X, now Y". Longer rationale belongs in `docs/design-notes.md`.
- A module docstring is at most four lines and says what the module is for. Other docstrings are at most three lines (what it returns or does,
  what it raises) and only where the name and signature do not already say it. A trailing comment is short; a longer one goes on its own line above.
- A commit message has a short imperative subject ("Add build switch for encrypted messages"), then a body that says what changed and why.
- Names: modules and functions `snake_case`, classes `CapWords`. Fields in `snake_case`. Enums are `enum.Enum` classes with the names in CAPS: `Source.State.CONNECTED`.

## Words

One word for one thing, in the code, the page and the documents. The wire and database names are not renamed, because that is a protocol change.

| word | means | not to be confused with |
|---|---|---|
| **settings**, **config** | what the operator sets: the rows of the table `settings`, the immutable value `Config` (`neoaprs/config.py`), the topic `config` and the command `set_config`; the page's Settings tab and the My station tab show them. "Settings" in text, `config` in code | `Store.settings()` is the rows, `Config` the value made of them |
| **timeout**, **hide** | how long a station stays on the map after its last position. The operator reads "timeout". It is the one setting `map/station_hours` (1, 3, 6, 12 or 24 hours, chosen in the Stations tab); there is no per-station value | the page's `aging`, which is how a marker dims on the way to it |
| **radio**, **TNC**, **rig** | the **radio** is what transmits and what the operator talks of ("the radio is silent", the radio mark, the radio status). The **TNC** is the box that speaks KISS: `Tnc` is the feed of packets, the topic is `tnc`, the setting `tnc/profile` says what kind it is. `Radio` is the small Protocol that the services need of the `Tnc`. A **rig** is a radio whose control (`rigcontrol`, the Radio control of its settings) reads its frequency and may key it; its **dial** is the frequency it is on (`radiodial`) | the TNC of a radio built in (TH-D7) and a separate TNC |
| **status** | three things, each with its own word: the **status** or **status report** is the APRS packet that says what we are doing (`station/status`, `status/*`, `status_now`); the **radio status** is the state of the TNC link (the topic `tnc`, the Settings tab, the radio mark's "Packet: ..."); the **`status` message** is what the daemon tells every page every 10 seconds (cost of the process, the newest version) | |
| **path**, **route**, **chain** | the **path** is the digipeaters we ask for in a packet we send (`beacon/path`, a station's path, `via`). The **route** is what a received packet went by (`neoaprs/route.py`, `last_route`, "via OH2RCH-2"). The **chain** is the hops of a message of ours that were heard back (`neoaprs/chain.py`, "the chain of digipeaters") | |
| **email gateway** | the APRS-IS station `EMAIL-2`. The page has an **Email tab** that sends mail through it and keeps the addresses used before as its address book. The gateway's own **shortcuts** (names for addresses) are not used by the page | |
| **sender** | the station a message or bulletin is from. The part that spaces our own frames is `Sender` (`neoaprs/services/sender.py`), the frame scheduler | |
| **heard**, **overheard** | a packet we received is **heard**. A message to another station that we only received is **overheard** | |

## Time

- Every `datetime` is timezone-aware UTC. `neoaprs.clock.utcnow()` gives one. Never `datetime.now()` without `tz=UTC`, never naive datetimes.
- Anything that depends on the time takes a clock: `Clock = Callable[[], datetime]`, default `utcnow`. Tests pass a fixed clock (`tests/support/clock.py` has `FixedClock`).
- Durations are `int` seconds or `float` seconds in names ending `_sec`. Milliseconds appear only inside asyncio sleeps and in the busy time of SQLite (`busy_ms`).

## Numbers that are not settings

A number the program decides (how long things are kept, the keep-alive time, the attempts of a message) is a named constant in the module that owns it, and the
ones that several layers need are in `neoaprs/policy.py`. A number the page checks a value against is written once, in the daemon, and reaches the page through
`scripts/gen-protocol.py` (`LIMITS` in `ui/src/protocol/lists.ts`), never typed again in the page. A rule that is code, not a number, gets conformance vectors
that both the daemon and the page are tested against (`ui/src/protocol/vectors.json`).

## Signals, tasks, sources

- `neoaprs.signal.Signal[[Args]]` is the only observer: `s = Signal[[Packet]]()`, `s.connect(fn)`, `s.emit(packet)`; synchronous, exceptions in a handler are
  logged and do not stop the others. Signals are connected in one place, the composition root (`neoaprs/wiring.py`).
- A timer is an asyncio task with `await asyncio.sleep(...)` in a loop. Every task a part starts is in a `TaskSet` (`neoaprs/tasks.py`, given the logger that
  tells a task's failure) and is cancelled when the part stops. The Controller's `tasks` is the one for the parts it makes.
- Every feed of packets derives from `neoaprs.source.Source` (read it): `async def start()`, `async def stop()`, `async def send(data) -> bool`,
  `describe() -> str`; inside: `_set_state`, `_set_problem`, `_note`, `_saw`, `_reject`, `self.stats`, `self.now()`.
- Reconnection uses `neoaprs.source.Backoff`. A source never raises out of its tasks: it logs, sets `WAITING` with the problem text, and retries.

## Errors and the wire

- A refusal that the operator can cause carries a stable code and its values: `CodedError(text, code, **params)` (`neoaprs/coded.py`), and for a setting
  `SettingError` (`neoaprs/config.py`), which adds the key. The English `text` is for the log; the page goes by `cmd`, `key` and `code`, never by parsing the words,
  and says a code it has no sentence for with the plain words of `error.failed`, never the English (`docs/development.md`, "The wire"). A refusal the operator can do
  nothing about (a race, the database, a page that is not the daemon's) is `failed`. A why that is passed on before it becomes a refusal (why a radio takes no frame now,
  why nothing may be transmitted) is a `Reason` of `neoaprs/coded.py`, a string with its code, so that the log keeps its sentence and the refusal its code; a refusal
  that only passes another's on ("nothing was sent", and why) sends that one's code as `why`.
- No sentence of the daemon's travels on the wire for the page to show: a reason, a note, a state's why goes as a code (a `Literal` of the model) with the values of its
  sentence beside it, and the page says it from its catalogue; the English stays in the log. `tests/test_wire_words.py` holds every text field of the wire to a kind
  that may travel (the operator's or a station's own text, a name or a value, a device's own words, a route), and `ui/src/i18n/codes.test.ts` every code to words in every language.
- Every word the page says to a person is a message of the catalogue (`ui/src/i18n/en/`), asked for by `t("area.thing.detail", { values })`: never written into a
  template or a `lib/` function, never a sentence glued from pieces (a plural is `{ one, other }`, a number or a name a `{value}`), and the page never decides
  by the words of a text (`docs/development.md`, "Translations").
- Wire rows are built from the domain objects through their models in `neoaprs/web/*wire.py`. A field is added to the model and the object only, and the
  golden-file test of `tests/test_wire_rows.py` shows the JSON.

## The page's controls

- One height for every text button, input and select of a form or a toolbar: `--control-h` (32 px, `ui/src/styles/tokens.css`), set once on `.btn` and `.input` in `controls.css`. A button is `.btn` (secondary) or `.btn primary` (filled; `danger` for the second press of
  a destructive one); only `.btn.small` (`--control-h-small`, 24 px) is lower, and only inside a list row, a bubble or a line of text. An icon-only button is `IconButton` (`.xbtn`, 32 px; 28 px in the rows of the Stations table).
- A form of fields is a **group box** on every tab (a fieldset with a legend, the look of the Settings groups; `ComposeBar` makes it for the forms of Bulletins, Email and Objects, the filters of Stations and Packets are one too), its fields rows of label, control and (i). The chat line under a conversation (`ComposeBar inline`: one field, the counter and Send) is no form of fields and has no box; a dialog is a box itself. `ui/src/components/FormsBoxedGuard.test.ts` lists the forms.
- No stylesheet but `controls.css` gives a `.btn` a height, padding or font size, and no component gives a button an inline style (`ui/src/styles/buttons.test.ts` holds both); a new kind of button is a class that changes colour or width, never size.
- An action that is a row of its own in the Settings tab or the setup guide (Download map, Check now, Download logs) is an `ActionRow` (`ui/src/components/ActionRow.vue`): its own label, the button first in the control column with the left edge of the fields and at least `--action-w` wide, the (i) after it, and the quiet lines of its outcome (progress, "Map downloaded 21 Oct", "Saved FILE.") under it in the same column; on a phone the button fills the column. A button that belongs to a field (the Test of the command, Refresh of the port, the new access key, Request a passcode) stays beside that field and is not a row (`ui/src/components/ActionRow.test.ts`).

## The palette

`ui/src/styles/tokens.css` is the only place a colour is written in `ui/src` (the map's own style, `lib/basemapstyle.ts`, and the map layers that read the tokens, `lib/*layers.ts`, are the listed exceptions; `ui/src/styles/palette.test.ts` fails for a literal anywhere else, for a token without a dark value, for a word under 4.5:1 on any ground it stands on or on its plate, for a text colour it does not check, for a lime word, and for a variable that is not defined). The colours are the project page's (`site/style.css`, petrol, white and grey, mint, sage, sky and blue, lime, orange); a tone is one of them, mixed toward another, or laid on white or petrol at a lower alpha, with the recipe beside the solid value. The dark theme is the site's (page `#0e1f2c`, panel `#0a2a3d`). `docs/palette.md` has every token with its recipe. The set:

- **Neutrals:** `--bg` (behind), `--panel` (a surface, the header too), `--raised` (what stands over one), `--text`, `--muted`, `--border`, `--row-hover`, `--row-selected`, `--selection` (a drag across text), `--input-bg`.
- **One accent**, the blue: `--accent` with `--accent-text`; links, tickboxes and our own packets take it.
- **Four meanings**, `ok`, `warn`, `bad`, `info`: the strong `--ok` (the plain text), `--warn` (lime: a line or a plate, never a word itself), `--bad` (the orange), `--info`, and for a tag the soft pair `--NAME-soft-bg` with `--NAME-soft-fg`, which the accent, the neutral and the LoRa radio have as well. A warn word is the soft pair, its word on its plate (a shadow round its own box, never padding): petrol on a lime plate in the light theme, lime on a dark lime plate in the dark theme.
- **Tags** (`TagMark`) are soft pairs by meaning: a count is `accent`, a label (RF, Beacon off) `neutral`, the internet `info`, a Mercury radio `hf` (the site's inverse pill: petrol in the light theme, mint in the dark, told from every other tag by its lightness; a Packet radio is neutral), the LoRa radio `lora` (sage), a made-up thing (Dummy) `dummy` (neutral, dashed), RX only `warn`, a GPS fix `ok`. Never a hue chosen for itself.
- **Shapes:** three corners, `--radius` (a control), `--radius-box` (a group, a card, a menu, a bubble), `--radius-pill` (the tag); no corner is written as a number elsewhere but `0` and `50%` (`ui/src/styles/radii.test.ts`), and the instruments' own (`HfLevelBar.vue`, `HfScope.vue`), which the test lists. The fonts are `--font` and `--mono`, the shadow `--shadow` (petrol). A look changes colours, corners and shadows, never a size: a button's hover is its colour only (`buttons.test.ts`).
- `--map-*`, `--wx-*`, `--level-*`, `--waterfall-*` and `--code-*` are what the map, the weather graphs, the receive level bar, the waterfall and the phone code draw with: their own colours, which the palette does not reach.

## On/off and state controls on the page

- Every on/off is a **tickbox**, on the first row of its group, with its (i) after it, labelled **Enable** when the group's title already names the feature (Digipeater) and with its own name when it does not (Alert, the two of Internet (APRS-IS)); ticked shows the rest of the group and unticked hides it (the Beacon choice greying what it does not time is the one exception). No On/Off dropdown, no switch drawn as a pill, no word "Off" as a control.
- The RX only switch at the top right of the header (`RxSwitch.vue`) is the one on/off that is not a tickbox: a switch of the whole station, on every tab, a tag that says the state in words (RX + TX, RX only), one press to RX only and two ("sure?") back.
- A dropdown is a real choice of three values or more (or a list of what is found, a port or a path).
- A **state** in a group is one row under the tickbox, the same everywhere (`StatusFold`): the state as a word in its palette colour, a quiet line and an arrow that opens the details, which is there only when there are details (`StatusFoldGuard.test.ts`). It is shown only while the feature is on; the marks of state are the tags in the top bar of the page (Daemon in a browser, Radio, Beacon off, GPS, Internet, and the RX only switch). `ui/src/components/ControlsGuard.test.ts` holds this.
- An action that is a row of its own is an `ActionRow` (above).

## Removing a control from the page

Removing a control from the page: add a migration that resets the stored value to its default, or keep a control. Never leave a user with a state the page cannot change. A setting that can block a feature the page offers (transmit, the switch at the top right; the beacon, messaging, the Internet switch, the digipeater) stays on the page; `tests/test_settings_reachable.py` lists what the page leaves out, each with its reason, and fails for one that can block something.

## Tests

- What tests are built from lives in `tests/support/` (the `Env` daemon, the clock, the guards, the storage helpers), not in test modules. Fixtures are in
  `tests/fixtures`; `tests/support/files.py` has `fixture_bytes(name)`. `tests/README.md` describes the suite.
- Four guards run for every test (`tests/support/guards.py`): nothing leaves this machine, no task and no database thread is left running, no ERROR is logged
  unless the test says `@pytest.mark.expects_errors`, and no test opens the operator's radio, reaches a port of this machine where a real modem may listen or starts a modem program of the installation. Markers `unit` / `integration` / `safety` are given automatically
  (`pytest -m unit`).
- A test waits for a condition (`until`), never for a time; what is a time is named (`idle_for`).
- Property tests (Hypothesis, from the `dev` group of `pyproject.toml`) live in `tests/test_properties_*.py`; the docstring of each says the property in one line.
- A signal's handler cannot fail a test: `Signal` logs and goes on. A test that checks what a handler sees collects the faults in a list and asserts on it afterwards.

## Documents, scripts, units

- A document gets a row in `docs/README.md` and is changed in the same commit as the code it describes. What is planned is in `ROADMAP.md` and nowhere else.
- A release gets a section in `CHANGELOG.md`, newest first, with no commit hashes. The section is the notes of the release, which the operator reads on the release page and in the update window, so it is brief: one sentence
  that sums the release up, then one line for each thing a user can see or do, in the operator's words; neither is longer than 25 words (the section of 0.9.1 is the model). A line says what the user gets, and gives no
  mechanism, no measurement and no reason. Nothing is written for what a user cannot notice: refactoring, tests, tooling, the wire, the database, internal names (a setting's key only where the user types it). A release that
  changes nothing a user can see has its summary sentence and at most one line. `tests/test_changelog_brief.py` holds, for `## Unreleased` and for the section of every release after 0.18.2, the one sentence, the one line, the 25 words and that neither names the source (a path, a file of code, a module, a test, a document for developers, a refactoring or a checker); the rest is the writer's care. `scripts/release` writes the version over `## Unreleased` before it runs the gate, so notes that are not brief stop the release before its commit. A section that has been released is left as it was written.
- The manual for the person who runs NeoAPRS (`docs/manual/`) is written in short paragraphs, headings and lists, in plain words. It names no component,
  function or source file, and no version number (`<version>` stands for it). The table of settings in it is made from the code (`scripts/doc-settings`). How
  things work inside goes to `docs/daemon.md` and `docs/development.md`. `tests/test_docs.py` holds all of this.
- A script in `scripts/` starts with a comment (or a docstring) that says what it is for, answers `--help` without doing anything else, and has a row in the
  table "Scripts" of `docs/development.md`. A unit (`neoaprs/cli/neoaprs.service`, the template that `neoaprs service install` fills in) has a row in
  `systemd/README.md`. A script that only calls a command of the package (`scripts/install.sh`, `scripts/neoaprs-db`, `scripts/replay`, `scripts/gps-replay`, `scripts/capture`,
  `scripts/fetch-basemap`) stays a thin wrapper: the code is in `neoaprs/cli/`. `tests/test_hygiene.py` and `tests/test_docs.py` fail when one is missing.
- The repository is public at https://github.com/oh2gba/neoaprs (GPL-3.0-or-later); commits go to `master`.

## Environment variables

Every `NEOAPRS_*` variable the code, the scripts, the units or the tests use is in this table, and only here (the manual and the other documents point to it).
`tests/test_docs.py` fails for a name used anywhere that is not in the table, and for a name in the table that nothing uses.

| variable | read by | what it does |
|---|---|---|
| `NEOAPRS_ANDROID_BRIDGE` | the daemon in the Android app (`neoaprs/androidbt.py`) | `PORT TOKEN` of the Bluetooth bridge of the app's shell (`packaging/android`), set by `neoaprs/androidapp.py`: a `bt://` or `ble://` port is opened through it. Elsewhere it is not set and means nothing |
| `NEOAPRS_ANDROID_NO_RUST` | `packaging/android/build-wheels` | `1` leaves pydantic-core out of the Android wheels, so that the rest can be checked on a computer without the Android NDK; the app built from them does not start. Not set in a build for the app |
| `NEOAPRS_ANDROID_PAGE` | the daemon in the Android app (`neoaprs/web/access.py`) | the token of the app's own page, made by the app's shell at each start and set by `neoaprs/androidapp.py`: on Android only a request from the phone itself that carries it in the cookie `neoaprs_app` is the operator's. Elsewhere it is not read. |
| `NEOAPRS_DATA_DIR` | the daemon and the commands | the data folder of `neoaprs` and `python -m neoaprs` (the daemon, `service`, `db`, `map`, `doctor`), else `~/.local/share/neoaprs` (`$XDG_DATA_HOME/neoaprs`) on Linux, `%LOCALAPPDATA%\NeoAPRS` on Windows, `~/Library/Application Support/NeoAPRS` on macOS; `--data` wins. The scripts use `./data` |
| `NEOAPRS_DEBUG` | the daemon | `1` is `--debug`: more is logged; any other value, `0` too, is off |
| `NEOAPRS_SERIAL_PATTERN` | the daemon, `capture` and the tests | the globs the search for the radio listens to (space-separated, like `serial/pattern`); when set and not empty it is used instead of `serial/pattern` and the default, but not instead of a port that was named. `tests/conftest.py` sets it to a pattern that matches nothing, so that no daemon or command a test starts opens a serial device of the machine (`scripts/demo-daemon` too); a test of the search gives its own pattern (a folder of pseudo-terminals) or clears the variable |
| `NEOAPRS_ALSA_ROOT` | the daemon and the tests | the folder the names of the sound cards are read from (default `/proc/asound`: `cardN/id`, so that a card is kept by its name, not its number), and whether another program holds a modem's card (`cardN/pcmDc|p/subS/status`); the tests point it at a folder that is not there, so that no test reads the machine's cards |
| `NEOAPRS_SYS_ROOT` | the daemon and the tests | the folder the places of the USB devices are read from (default `/sys`), which tie a Sound card radio's serial port to its sound card, and the names of the sound cards when the folder of `NEOAPRS_ALSA_ROOT` has none (a container hides `/proc/asound`); the tests point it at a folder that is not there, so that no test reads the machine's devices |
| `NEOAPRS_PLAYER_PATH` | the daemon (`neoaprs/mercuryspeaker.py`) and the tests | where the Dummy Mercury radio looks for the system's player of its audio (`pw-play`, `paplay`, `aplay`) instead of the PATH; the tests point it at a folder that is not there, so that nothing they send is played on the developer's speakers |
| `NEOAPRS_ENCRYPTION` | the build (`hatch_build.py`, `ui/vite.config.ts`, `scripts/build-page`) | `1` at `uv build` puts encrypted messages into the wheel (`neoaprs/cipher.py`, `neoaprs/services/keyring.py`), and at `scripts/build-page` their parts into the page (the Key menu, the padlock); a switched-on wheel is refused unless its page was built so. Off by default and in every release, the committed page too: for exceptional circumstances only. Not read at run time; the daemon's `--encryption` help names it |
| `NEOAPRS_LAUNCHD` | the daemon (`neoaprs/cli/servicelaunchd.py`) | `1` is set by the launchd agent of `neoaprs service install` on macOS: a refusal to start then ends with 0 and leaves its reason in `launchd.refused` for `neoaprs service status`, since launchd restarts every other end |
| `NEOAPRS_UPDATE_CHECK` | the daemon (`neoaprs/services/updatecheck.py`, `neoaprs/services/frequencies.py`, `neoaprs/services/pskreporter.py`, `neoaprs/services/satellites.py`, `neoaprs/services/chat.py`, `neoaprs/services/skeds.py`, `neoaprs/services/registration.py`), the smoke scripts and the workflows | `0` switches the update check, the asking for the suggested frequencies, the reading and saying of the chat Sked of the Messages tab with its test board, the registration for Sked and Neo, and the fetching of the satellites file off for this run, and the reports to PSK Reporter unless `NEOAPRS_PSKREPORTER` names where they go (the check is otherwise always on); `tests/conftest.py` sets it for every test and every process a test starts, and `ProcessGuard` refuses a `neoaprs` that a test starts without it, so that no test asks the version page on the internet. `scripts/smoke.py`, `scripts/smoke-appimage`, `scripts/screenshots.py`, `scripts/demo-daemon`, the stage `smoke` of `scripts/check`, `scripts/check-in-container` (inside its container) and the workflows set it too |
| `NEOAPRS_NO_DEVICES` | the daemon (`neoaprs/nodevices.py`) | `1` (any value sets it but an empty one and `0`, so that a `true` or a `yes` does not leave the doors open) is for a daemon on the bench (a test's, the smoke test's, the one of the screenshots, a proof on a copy of a real data folder): whatever its settings say, it opens no serial port, Bluetooth device or sound card, does not start the Mercury modem program, connects to nothing but this computer (not to APRS-IS, the version page, Send logs or the map) and does not run the default alert command. The Dummy radios, whatever is on the loopback and the page's own server stay, but not a TCP port of this computer where a real modem may listen: Direwolf's own 8001 and 8000 (KISS, AGW), Mercury's own UI port 10000, and the ports NeoAPRS starts its own Direwolf and Mercury on (`nodevices.modem_port`); a fake listens on a port the system hands out or one a bench chooses outside them. A door that is shut behaves as when its device is not there, and the log says which, once. `tests/conftest.py` sets it for every process a test starts; `scripts/smoke.py`, `scripts/screenshots.py`, `scripts/demoscene.py`, `scripts/demo-daemon` (the daemon of the browser pane), the stage `smoke` of `scripts/check` and `scripts/check-in-container` (inside its container) set it too |
| `NEOAPRS_INSTALL_KIND` | the daemon (`neoaprs/cli/installkind.py`, `neoaprs/services/selfinstall.py`) | for development only (the screenshots of the update's steps): the install kind the daemon says it is, instead of the one it finds, with words after it (`deb arm64 service`, `appimage /home/ham/NeoAPRS.AppImage`). Update now of a simulated kind is a rehearsal: the file is downloaded and checked, then deleted; nothing is installed and nothing restarts |
| `NEOAPRS_CONTAINER` | the daemon and the commands (`neoaprs/cli/installkind.py`, `neoaprs/cli/servicecmd.py`), set by `packaging/container/Dockerfile` | `1` says the program runs in the project's container image: the install kind is `container` (the update window shows how to replace the image, there is no Update now), the page is always on the network with its access key (the key is said once on stderr, the container's log, when it is made), `NEOAPRS_ALLOWED_HOSTS` is read, `neoaprs service` refuses, and the update check reports the platform `linux-container`. Any other value is not set |
| `NEOAPRS_ALLOWED_HOSTS` | the daemon (`neoaprs/web/server.py`), only with `NEOAPRS_CONTAINER=1` | host names the page answers to besides `web/allowed_hosts`, comma or space separated (`mynas.local`), for a container, whose page no browser reaches as this computer, so that the setting cannot be changed from it |
| `NEOAPRS_UPDATE_FROM` | the daemon (`neoaprs/services/selfinstall.py`) | for development and tests only, and only together with `NEOAPRS_INSTALL_KIND` (a rehearsal) or `NEOAPRS_UPDATE_TEST=1` (a real install): the address of a folder that holds a folder `v<version>` of release files and their `SHA256SUMS`, where Update now downloads from instead of GitHub. Only http or https on `127.0.0.1` or `localhost` is taken (a fake server of this computer); any other address, or no switch, leaves GitHub |
| `NEOAPRS_NEO_URL` | the daemon (`neoaprs/services/neo.py`) | for development and tests only: the address of a fake server on this computer, ending in `/`, where Neo's chat is read (`c/<hash>.json`) and a line is posted (`say.php`) instead of the project's server (`NEO_URL` of `neoaprs/neo.py`). Only http or https on `127.0.0.1` or `localhost` is taken; any other value leaves the project's server |
| `NEOAPRS_FREQUENCIES_URL` | the daemon (`neoaprs/services/frequencies.py`) | for development and tests only: the address of a fake server on this computer, where a Mercury radio's box asks for the project's suggested frequencies instead of `FREQUENCIES_URL` (`neoaprs/versions.py`, the file `site/frequencies.json`). Only http or https on `127.0.0.1` or `localhost` is taken; any other value leaves the project's server. `NEOAPRS_UPDATE_CHECK=0` switches the asking off with the update check |
| `NEOAPRS_CHAT_URL` | the daemon (`neoaprs/services/chat.py`) | for development and tests only: the address of a fake server on this computer, where the chat Sked of the Messages tab is read instead of the project's server (`CHAT_URL` of `neoaprs/chat.py`; a line is posted to `/api/v1/chat.php` on the same server). Only http or https on `127.0.0.1` or `localhost` is taken; any other value leaves the project's server. `NEOAPRS_UPDATE_CHECK=0` switches the reading and saying off with the update check |
| `NEOAPRS_SKEDS_URL` | the daemon (`neoaprs/services/skeds.py`) | for development and tests only: the address of a fake server on this computer (`tests/support/fakeskeds.py`), where the test board of the conversation Sked is read and posted to instead of the project's server (`SKEDS_URL` of `neoaprs/skeds.py`). Only http or https on `127.0.0.1` or `localhost` is taken; any other value leaves the project's server. `NEOAPRS_UPDATE_CHECK=0` switches the board off with the update check |
| `NEOAPRS_REAL_MODEMS` | `tests/realmodems/` | `1` lets the tests of `tests/realmodems/` be collected; they then still refuse to start unless the computer has no sound card and the virtual cables of `.github/workflows/realmodems.yml` are set up (`docs/realmodems.md`); `test_windows.py` runs only on Windows, on the builds `NEOAPRS_WINDOWS_MODEMS` names. Set by that workflow alone |
| `NEOAPRS_SOUND_RIG` | `tests/support/soundrig.py`, `.github/workflows/ci.yml` | `1` lets the tests of `tests/test_soundrig.py` start a PipeWire of their own (pipewire, WirePlumber without its device monitors, pipewire-pulse, under the test's folder and a session bus of its own) that holds only the virtual devices they make; they are still skipped where the computer has sound devices (`/dev/snd`) or a program is missing. Set by the CI job `soundrig`, or in a container with no device; never on a computer whose sound session a person uses |
| `NEOAPRS_WINDOWS_MODEMS` | `tests/realmodems/test_windows.py` | the folder of the modems built for Windows (`mercury/mercury.exe`, `direwolf/dev/atest.exe`) that the workflow's Windows job tests. Set by that workflow alone |
| `NEOAPRS_BROWSER` | `tests/browser/` | `1` lets the tests of `tests/browser/` be collected (the browser suite: Chromium on the page of `scripts/demo-daemon`); `scripts/check --stage browser` sets it |
| `NEOAPRS_PSKREPORTER` | the daemon (`neoaprs/services/pskreporter.py`), `scripts/pskreporter-probe` | for development and tests only: `host:port` where a Mercury radio's reports go instead of `report.pskreporter.info:4739`. While `NEOAPRS_UPDATE_CHECK=0` and this is not set nothing is reported; `tests/conftest.py` takes it away from every test, which gives a stand-in on this computer, and `scripts/demo-daemon` starts its daemon without it. Under `NEOAPRS_NO_DEVICES` only an address of this computer is sent to |
| `NEOAPRS_LAYERS_URL` | the daemon (`neoaprs/services/layers.py`) | for development and tests only: the address of a fake server on this computer, asked in the place of the map's aircraft and ships services (adsb.fi, adsb.lol, Fintraffic: their scheme, host and port replaced, their paths kept), even while `NEOAPRS_UPDATE_CHECK=0` switches the services off; `scripts/demo-daemon --traffic` sets it to its made-up traffic (`scripts/demotraffic.py`). Only http or https on `127.0.0.1` or `localhost` is taken; any other value is ignored |
| `NEOAPRS_OPENWATERS_URL` | the daemon (`neoaprs/services/layers.py`) | for development and tests only: the address of a stand-in on this computer (`tests/support/fakeopenwaters.py`), connected to in the place of Open Waters' `wss://ais.openwaters.io/v1/stream` for the ships of `map/ships` `openwaters`, even while `NEOAPRS_UPDATE_CHECK=0` switches the services off. Only ws or wss on `127.0.0.1` or `localhost` is taken; any other value leaves Open Waters, which `NEOAPRS_UPDATE_CHECK=0` then keeps from being asked |
| `NEOAPRS_IMAGERY_URL` | the daemon (`neoaprs/services/imagery.py`) | for development and tests only: the address of a stand-in on this computer, with `{z}`, `{x}` and `{y}`, asked for the map's satellite pictures in the place of EOX's `s2cloudless_3857` tiles, even while `NEOAPRS_UPDATE_CHECK=0` switches the services off. Only http or https on `127.0.0.1` or `localhost` is taken; any other value leaves EOX, which `NEOAPRS_UPDATE_CHECK=0` then keeps from being asked |
| `NEOAPRS_SATELLITES_URL` | the daemon (`neoaprs/services/satellites.py`) | for development and tests only: the address of a fake server on this computer, where the map's satellites layer fetches the satellites file instead of `SATELLITES_URL` (`neoaprs/satellitelist.py`, the endpoint `server/neo/api/v1/satellites.php`), even while `NEOAPRS_UPDATE_CHECK=0` switches the fetching off. Only http or https on `127.0.0.1` or `localhost` is taken; any other value leaves the project's server |
| `NEOAPRS_UPDATE_TEST` | the daemon (`neoaprs/services/selfinstall.py`), `scripts/update-e2e.py` | test only, never for a user's install: `1` lets `NEOAPRS_UPDATE_FROM` stand in for GitHub while Update now installs for real (the Windows installer runs, the AppImage is replaced). The release workflow's end-to-end test of Update now sets it for the daemon of the old version it updates (docs/development.md, "Update now") |
| `NEOAPRS_UPDATE_KEY` | the daemon (`neoaprs/services/selfinstall.py`), `scripts/update-e2e.py` | test only: the base64 of the 32 raw bytes of an Ed25519 public key, which Update now believes in place of the project's (`PUBLIC_KEY` of `neoaprs/updateasset.py`) for the signature of `SHA256SUMS`. Taken only while `NEOAPRS_UPDATE_FROM` is in effect (the fake release of this computer); from GitHub only the project's key is believed, and a value that is no key is ignored. The end-to-end test of Update now signs its fake release with a key it makes and sets it (docs/development.md, "Update now") |
| `NEOAPRS_SERVER_SETTINGS` | `server/lib.sh` (the scripts of `server/` that reach the project's host) | the settings file that names the token file and the Bitwarden entries of the site's login and Neo's key, else `~/.neoaprs/settings` (docs/MAINTAINING.md, "The server's login"); the tests point it at a made-up one |
| `NEOAPRS_SIGNING_SECRET_ID` | `scripts/release` | the id of the secret in Bitwarden Secrets Manager that holds the key the release's `SHA256SUMS` is signed with (the base64 of its 32-byte seed); the step sign reads it with `bws secret get` into memory, with bws's own `BWS_ACCESS_TOKEN` and `BWS_SERVER_URL` (docs/MAINTAINING.md, "A release") |
| `NEOAPRS_OUT` | `ui/vite.config.ts`, `scripts/build-page`, `tests/test_page_build.py` | the folder Vite builds the page into: `scripts/build-page` points it at a temporary folder that it renames to `neoaprs/page/`, the page test at a temporary folder to compare with it; else `ui/dist` |
| `NEOAPRS_PYTHON` | `scripts/check`, `scripts/dup-check`, `scripts/neoaprs-db`, `scripts/replay`, `scripts/gps-replay`, `scripts/capture`, `scripts/fetch-basemap` | the Python they run, else the uv venv |
| `NEOAPRS_JSCPD` | `scripts/dup-check` | the command that stands in for jscpd (`tests/test_dup_check.py` gives it a stand-in that writes a report); else the jscpd of `ui/node_modules` |
| `NEOAPRS_TEST_WORKERS`, `NEOAPRS_TEST_WORKERS_MAX` | `scripts/check` | how many tests the pytest stage runs side by side: the cores, at most 12; 0 is one after the other, and `scripts/check` then runs its stages one after the other too (`--serial`) |
| `NEOAPRS_CHECK_STAGES` | `scripts/check`, `tests/test_check_script.py` | for the tests of the gate's runner only: a file of shell functions that stand in for the stages of `scripts/check`, read after every real stage and the installing of `ui/node_modules` have been taken away, so that the runner is tried without running one of them. Taken only by a copy of the script in a folder with neither `pyproject.toml` nor `neoaprs/` beside `scripts/` (what the tests make); in a tree a set variable stops the script with exit code 2, so that it cannot turn the gate or a release green with nothing checked |
| `NEOAPRS_WINVM` | `scripts/check-windows` | the VirtualBox name of the Windows machine the tests are run on; unset means the Windows check is not set up on this computer (the script says so and ends with 2) |
| `NEOAPRS_WINVM_SSH_PORT`, `NEOAPRS_WINVM_SSH_KEY`, `NEOAPRS_WINVM_KNOWN_HOSTS` | `scripts/check-windows` | how that machine is reached: the port on this computer that is forwarded to its SSH (it is reached at 127.0.0.1), the private key to log in with, and the known_hosts file that holds its host key; all three are needed with `NEOAPRS_WINVM`, and the key is a path the script only hands to ssh |
| `NEOAPRS_WINVM_USER` | `scripts/check-windows`, `scripts/check-windows-virtualports` | the user on that machine, needed with the three above; its profile folder `C:\Users\USER` holds the runs and uv |
| `NEOAPRS_VALIDATE_OUT`, `NEOAPRS_VALIDATE_RAISE` | `neoaprs/web/outbound.py` | `1` checks every message the daemon sends to a page against the `Message` union of `neoaprs/web/protocol.py` (and the `state` and `patch` of a topic against the type of its value); a mismatch is logged once for each message type, and with `NEOAPRS_VALIDATE_RAISE=1` it raises. `tests/conftest.py` sets both to `1`; `NEOAPRS_VALIDATE_OUT=0 pytest` runs the tests the way production runs |
| `NEOAPRS_KIND`, `NEOAPRS_TITLE`, `NEOAPRS_FROM`, `NEOAPRS_TEXT`, `NEOAPRS_AT`, `NEOAPRS_MSG_ID` | the command of `messages/alert_command` (`neoaprs/services/alerts.py`) | set by the daemon for the command it runs when a message to us or a chat line arrives or an alert set on a station fires, not read: `message`, `station` or `chat`, the title of a notification ("APRS message from OH2XYZ", "APRS alert: OH2XYZ"), the sender's or the station's call, the text or what happened, when it was heard (ISO 8601, UTC) and the message id (empty when the message had none, and for a station) |
| `NEOAPRS_SCRIPT` | the Windows PowerShell that runs `messages/alert_command` (`neoaprs/alertcommand.py`) | set by the daemon on Windows, not read: the alert command itself, which PowerShell runs from there because it would decode the command on its standard input in the console's code page and lose its accented letters |
| `NEOAPRS_BUILD_CACHE` | `scripts/build-appimage`, `scripts/build-macos-app`, `scripts/security-tools` (and through it `scripts/security-check`), `scripts/make-release-db` | the folder the pinned build tools (CPython, appimagetool, the AppImage runtime) are kept in once downloaded, in its folder `security-tools/` the programs of the security checks, and in `release-db/` the environment of each release; else `~/.cache/neoaprs-build`. `tests/test_security_check.py` points it at a folder of stand-ins |
| `NEOAPRS_GI_WORK` | `scripts/build-gi` | the work folder of the gi tarball's build (default `build/gi/work/`); `--docker` sets it to a folder inside the container, so that the checkout, mounted read-only there, is not written |
| `NEOAPRS_TEST_LIMIT_SEC` | `tests/support/timelimit.py` | seconds one test may run before the run ends it with the test's name and the stack of every thread (600 when unset; `0` is no limit) |
| `NEOAPRS_TEST_SECOND_TRY` | `tests/support/secondtry.py` | `1` (GitHub's `ci.yml` and `nightly.yml`) gives a failed test one second try, alone, and names it; unset, a failed test fails the run |
| `NEOAPRS_SOAK_RECORD` | `tests/test_soak.py` | the file the soak writes its record of the simulated hours to, one line of JSON each (the nightly workflow keeps it); else the test's folder |
| `NEOAPRS_SOAK_PLANT` | `tests/test_soak.py` | `packets` plants a leak in the soak (every packet heard kept in a list), to see it fail by the objects it holds; unset, nothing is planted |
| `NEOAPRS_SOAK_DAYS` | `tests/test_soak.py` | the soak's simulated days, 7 when unset; any other number is a short try that judges only the warnings, the errors and the tables |
| `NEOAPRS_UBUNTU_SOURCES` | `packaging/ci/ubuntu-sources` | the file of the runner's package sources, for the script's tests |
| `NEOAPRS_APT_MIRRORS` | `packaging/ci/ubuntu-sources` | the runner's list of mirrors, for the script's tests |
| `NEOAPRS_OS_RELEASE` | `packaging/ci/ubuntu-sources` | the file that names the system's release, for the script's tests |
| `NEOAPRS_TEST_SEED` | `scripts/check` | the seed of the random order of the stage `pytest` (pytest-randomly); unset, a new one each run, printed |
| `NEOAPRS_TEST_BUDGET_SEC` | `tests/support/timebudget.py` | seconds the tests of a run may take in sum, and the switch for the 5 s limit of a test without a slow or nightly marker; `scripts/check` sets it to the budget measured on the project's machine, `0` (and CI) none |
| `NEOAPRS_TEST_RUN_PID` | `tests/conftest.py`, `tests/support/children.py` | the process of the test run: a stand-in program a test starts ends by itself when it is gone (set by the suite) |
| `NEOAPRS_TEST_ORDER` | `tests/conftest.py` | `reverse` or `shuffle[:SEED]` runs the test files in another order, to find a test that depends on an earlier one |
| `NEOAPRS_PROBE_SOCK` | `scripts/windowprobe/neoaprs_window_probe.py`, set by `scripts/smoke-macos-app` | the unix socket on which the smoke test's copy of the macOS app answers scripts evaluated in its window's web view; unset, the probe does nothing (it is never in the shipped app) |
| `NEOAPRS_PROBE_RECORD` | the same | the file of `scripts/windowprobe/record.js`, put into the window's page before its own scripts |
| `NEOAPRS_PROBE_TRACE` | the same | the file into which the probe writes each routing and download step of the window it traces |

## Data

All of it in the one database `neoaprs.sqlite` in the data folder (`docs/manual/start.md`, "The data folder"): the settings as rows, every packet, and the
stations (a cache of the station book that the daemon rebuilds from the packets and a later migration may drop). Only the log of the program is a file,
`neoaprs.log`, rotated (20 MB, five files).

## The database schema

- A schema change is a new function at the end of `MIGRATIONS` in `neoaprs/migrations.py`, never an edit of one that has been released:
  `tests/test_migrations.py::test_an_applied_migration_is_frozen` fails on an edited migration. Everything a migration needs is inside it or frozen beside it
  (the SQL as text, not a constant that other code uses).
- Tables of data the operator would mourn are `STRICT`, with `CHECK`s for what the program can produce (and only that) and a name on each CHECK so that the
  error says which. Rows go in through a gate that makes the types right.
- A migration that rebuilds a table runs in the transaction `open_database` opens, repairs what the new table would refuse (keeping the original in the row),
  checks that every row came through, and raises on any doubt: the rollback leaves the old table. Every step is a transaction of its own, and a file that holds
  anything is copied whole into `backup/` before the first step runs.
- Every migration gets a test with a database of the version before it, seeded with realistic rows and compared with a database made fresh.
