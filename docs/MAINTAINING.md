# Maintaining

NeoAPRS is described in several places, and they drift apart unless each change that a user would notice goes through this list. How it is built, checked and
packaged is in [`docs/development.md`](development.md).

## After a change a user would notice

| what | where | how |
|---|---|---|
| the front page | `README.md` | the pointer to the project page, the downloads, a short feature list, the radios in a line, two screenshots |
| the release notes | `CHANGELOG.md` | a line under `## Unreleased`, written by the rule of `CONVENTIONS.md` ("Documents, scripts, units"): one short line for a thing a user can see or do, and none for a change nobody can notice (`tests/test_changelog_brief.py` holds the form, here and again under the version at the release; what is worth a line is the writer's care). The release workflow reads the section of the version (`scripts/release-notes.py`) and makes it the notes of the GitHub release. Before a release the section is tidied: the sentence that sums the release up written first, overlapping lines merged, and only the final behaviour kept (no line for a state that a later change took away) |
| the manual and the radio guide | `docs/manual/`, `docs/RADIOS.md` | the file of the manual that the change touches, in plain words and short paragraphs; the description of a tab follows the tab |
| the table of settings | `docs/manual/settings.md` | generated: `scripts/doc-settings --write`; a new setting also needs its words in `tests/support/settingsdoc.py` |
| how the daemon behaves | `docs/daemon.md` | the technical details behind the manual, with the names the code uses |
| how it is built and released | `docs/development.md` | the stages, the scripts table, the workflows |
| the roadmap | `ROADMAP.md` | take out what is done |
| the wire protocol | `PROTOCOL.md`, `ui/src/protocol/` | generated: `scripts/gen-protocol.py` |
| the architecture tables | `docs/ARCHITECTURE.md` | generated: `scripts/doc-arch --write` |
| the page | `neoaprs/page/` | built: `scripts/build-page` |
| the screenshots | `docs/screenshots/`, `site/shots/` | `scripts/screenshots.py` (a made-up day from `scripts/demoscene.py`; nothing reaches a real radio) when the page changed in a way a shot shows (`docs/screenshots/taken-from.json` holds the SHA-256 of the page build they were taken from; `scripts/screenshots.py --check`, in the gate's stage `page`, fails once `neoaprs/page/` is built anew, until they are all retaken or `scripts/screenshots.py --still-current REASON` says why no shot shows the change); the version beside Check now is hidden in the shots and the update shot's newer number is made from `VERSION`, so a new version by itself makes no shot old |
| the project page | `site/` | <https://neo.oh2gba.eu/>, uploaded by `server/deploy.sh --site` (the old address <https://oh2gba.github.io/neoaprs/> redirects there: `.github/workflows/pages.yml`, by hand); the features, the shots, the download names |
| the version page | `server/` | <https://neo.oh2gba.eu/version.php> (the copies before 0.16 ask <https://oh2gba.eu/neoaprs/version.php>, which one redirect file in that folder sends here): the update check of every installed copy asks it and it names the latest GitHub release by itself, so a release needs nothing done there; the project page's download buttons go straight to GitHub (`releases/latest/download/NeoAPRS-Setup.exe`, `NeoAPRS-x86_64.AppImage` and the other copies under fixed names that every release carries); `server/usage-report.sh` counts the starts and, by the id in the log, the installations, leaving out the id 0 and the ids of an ignore file (`USAGE_IGNORE` of the settings, or `--ignore FILE`); the same host takes the support files that Send logs posts (`neo/support/send.php`, stored in `private/support/`, one mail to the project for each), which `server/support-fetch.sh` fetches; and the sked board (`neo/api/v1/skeds.php`, each sked stored in `private/skeds/`, the board written to `skeds.json` in the root of the site and never uploaded), which `server/skeds.sh` moderates over SFTP: `--list`, `rm`, `close` and `open`, `block` and `unblock`; and the chat Sked of the Messages tab (`neo/api/v1/chat.php`, its lines in `private/chat/`, the chat written to `chat.json` in the root of the site and never uploaded), which `server/chat.sh` moderates the same way: `--list`, `rm ID`, `close` and `open`, `block` and `unblock` (the board's list), `reserve CALL HASH` and `reserved` (a call, any SSID, that only the listed installations may use in the chat and on the board: `private/reserved.json`, `{"CALL": ["<SHA-256 of an installation id>", ...]}`; no file, nothing reserved); and Neo, the help and feedback conversation (`neo/neo/say.php`, `read.php` and `tick.php`, each chat the file `neo/c/<SHA-256 of the id>.json`, read through `read.php` with the installation id and the chat's key in headers, and as a plain file only by the copies before 0.44.0 while it has no key; the keys' hashes in `private/neo/keys/` with a mark `<hash>.keyed` beside the chat that Apache refuses to serve as a file, which `scripts/site-check` proves with the probe chats of `neo/c/`; the queue, logs and list in `private/neo/`, the AI service's key and the pack in `private/keep/`, never served), which `server/neo.sh` runs over SFTP: `reply WHO TEXT`, `list`, `block` and `unblock` (shared with Sked, `private/ids/blocked.txt`), `unkey WHO` (an installation whose data folder came back from an older backup: its chat takes the next key that comes), `off` and `on` |
| the announcement | the NeoAPRS post on <https://oh2gba.eu/> | everything it says must stay true; a large release gets a post of its own |

The manual's files name the version only as `<version>`, so a release changes none of them. `tests/test_docs.py` holds that, the length of the manual's
paragraphs, and the paths and names the documents put in backticks.

## The download names

The files of a release are `NeoAPRS-Setup-<version>.exe`, `NeoAPRS-<version>-x86_64.AppImage`, `NeoAPRS-<version>-arm64.dmg`,
`neoaprs_<version>_arm64.deb` and `neoaprs_<version>_amd64.deb` (`ui/src/lib/update.ts` links them in the update panel); the README, the project page and the announcement link the copies under fixed names (below). `SHA256SUMS` and `SHA256SUMS.sig` are beside them, named by Update now (`CHECKSUMS` and `SIGNATURE` of `neoaprs/updateasset.py`), `scripts/release` and the workflow; the source tarball
`neoaprs-<version>.tar.gz` is on the release page too, unadvertised, for packagers. These are the supported installs since 0.16, the ones that carry Mercury: the install line of the earlier releases
is gone and its script is no longer a file of the release (a copy installed that way is sent to the release page by the update window; the kinds `uv-tool` and `pip` stay recognised). A new name is changed in all of
them and in `.github/workflows/release.yml`. A pre-release (`0.10.0-rc1`) keeps its version as written in all of them but one: the build names the sdist (and the wheel it builds the
AppImage and the packages from) in PEP 440, `neoaprs-0.10.0rc1.tar.gz`, which `wheel_version` of `neoaprs/updateasset.py` gives, and the workflow asks it for the name. The .deb's own
version is `0.10.0~rc1`, so that it sorts before `0.10.0` for apt, while its file name has the version as written. The installer, the AppImage, the macOS app and the two packages are also attached as `NeoAPRS-Setup.exe`,
`NeoAPRS-x86_64.AppImage`, `NeoAPRS-arm64.dmg`, `neoaprs_amd64.deb` and `neoaprs_arm64.deb`, which the README's links and the project page's buttons go to. The AppImage stays attached as `NeoAPRS-<version>-x86_64.AppImage` too: Update now
of every installed copy since 0.29.0 asks for that name (`asset_name` of `neoaprs/updateasset.py`), and a release without it cannot be installed by them.

## What the update trusts

Update now (`neoaprs/updatefetch.py`, `neoaprs/services/selfinstall.py`) downloads the file of exactly the announced version from the project's release page over TLS (the host is checked again at every redirect, the size is capped), with `SHA256SUMS` and `SHA256SUMS.sig`. It believes the list only with the project's Ed25519 signature over the line `NeoAPRS SHA256SUMS v<version>` and the list (`PUBLIC_KEY`, `SPARE_PUBLIC_KEY` and `signed_message` of `neoaprs/updateasset.py`; [The update keys](#the-update-keys)), for the version it asked for, and installs the file only when its SHA-256 is the one the signed list gives. So a release replaced on GitHub, or an older release offered as the newer one, installs nothing. The secret half of the key is in Bitwarden Secrets Manager and on no runner; `scripts/release` signs (step 9 below). The workflow's build attestations are not checked by the daemon, the Windows installer is not code-signed, and the macOS app is signed only ad hoc, by no publisher's certificate: Windows SmartScreen and macOS still warn at the first install. Copies of 0.18.2 and older check the SHA-256 only, as before ([Update now](development.md#update-now)).

## The update keys

The program trusts two Ed25519 keys for the signature of `SHA256SUMS` (`PUBLIC_KEY` and `SPARE_PUBLIC_KEY` of `neoaprs/updateasset.py`; a signature by either holds). The key in use signs every release; its secret half is in one Bitwarden Secrets Manager account, the one `scripts/release` reads. The spare is for a lost or leaked key only: its secret half is kept in another place than the key in use (another Bitwarden account), on no machine that builds or releases, and it signs nothing else.

NeoAPRS is released by John alone. Nobody else has either key; if that ever changes, the new releaser gets his own key put into this list with a release first, never a copy of a secret half.

**When the key in use is lost or leaked**, in this order and without waiting for a convenient version:

1. **Sign with the spare.** Put the spare's secret half into the secret that `NEOAPRS_SIGNING_SECRET_ID` names (or point the variable at another secret), and make the release as usual: `scripts/release` signs with a key whose public half is either of the two. An update signed with the spare is accepted by every copy that has the spare's public half, that is every copy since 0.40.0.
2. **Take the old key out.** In that same release the spare becomes the key in use: `PUBLIC_KEY` is the spare's public half and `SPARE_PUBLIC_KEY` the public half of a new spare. Copies that update to it no longer believe the old key. Copies older than 0.40.0 know only the old key, and a leaked key can sign an update they accept: such a copy has to be told to install the new version by hand from the project page.
3. **Make a new spare**, on a machine you trust, and put its secret half in the other place at once (the second command prints the public half and nothing else):

   ```
   (umask 077; .venv/bin/python -I -c 'import base64; from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey as K; from cryptography.hazmat.primitives.serialization import Encoding as E, PublicFormat as F; k = K.generate(); open("new-spare", "x").write(base64.b64encode(k.private_bytes_raw()).decode() + "\n"); print(base64.b64encode(k.public_key().public_bytes(E.Raw, F.Raw)).decode())')
   ```

   Then store `new-spare` in the other Bitwarden account, delete the file, and delete the old key's secret.
4. **Tell users.** A line in the changelog that says plainly that the update key was changed and why, the same on the project page and on GitHub, and the new public keys in [Verify your download](manual/install.md#verify-your-download) (`tests/test_docs.py` fails while the manual and the program differ). Anyone who checks a download by hand needs the new key.

If the spare is lost or leaked while the key in use is fine, step 3 is a release that carries a new `SPARE_PUBLIC_KEY`, signed with the key in use, and step 4.

## A build for testing

Every file of a release can be built on GitHub without releasing anything: start the release workflow by hand on `master` or any branch (Actions, release, *Run workflow*, choose the branch; or
`gh workflow run release.yml --ref master`). The run is named "build for testing" in the list of runs. It builds the Windows installer, the AppImage, the macOS app, the two .deb packages with Mercury inside, the source
tarball and `SHA256SUMS` (and the wheel they are built from, which is not a file of the release), and runs every smoke and update test on them, exactly as a tag's run does; what it skips is the `verify` job (the tag's checks) and the `release` job, so no
release, no tag and nothing on the version page come of it. About twenty minutes. The files are the artifacts of the run: `gh run list --workflow release.yml` names the run,
`gh run download RUN_ID -n release-files` fetches the folder with every file and the notes (kept three days; the pieces it is made of, `-n windows-installer`, `-n appimage`, `-n macos-app`, `-n deb-amd64`, `-n deb-arm64` or `-n dist`, one day), and the
Actions page of the run lists them under *Artifacts*. A tag started by hand (`--ref v<version>`) is not a build for testing but the tag's release run again.

## Moving the Mercury pin

The Mercury that every release carries is the four constants at the head of `neoaprs/mercury.py`: `VERSION`, `SOURCE_COMMIT`, `SOURCE_URL` and `SOURCE_SHA256`. The address is made from the commit, so three are typed. The same source is built for Linux, macOS and Windows, so there is no other pin. A new Mercury is a change of them in one commit, with these steps:

1. `VERSION` is Rhizomatica's tag, `SOURCE_COMMIT` the commit that tag points at, `SOURCE_SHA256` the SHA-256 of the archive at `SOURCE_URL`, and `SOURCE_FILES_SHA256` the SHA-256 over the files in it (`files_sha256` of `scripts/buildtool.py` with `SOURCE_VARYING` of `scripts/build-mercury`; GitHub's generated archives are not byte-stable, so a file with either is the pinned one). The values they had move to `PREVIOUS_VERSION`, `PREVIOUS_COMMIT`, `PREVIOUS_SHA256` and `PREVIOUS_FILES_SHA256`, the Mercury the real-modem job runs against the new one ([modem-updates.md](modem-updates.md)).
2. Look for the old version and the old commit in the whole tree (`grep -rn`) and change what names them: `packaging/deb/copyright` (the source address), `docs/RADIOS.md`, the profile's description and comments in `neoaprs/tncprofile.py` and `neoaprs/mercury.py`, the fake in `tests/support/fakemercury.py` and the file names of the tarballs in `tests/test_mercury_build.py`, `tests/test_deb.py`, `tests/test_appimage.py` and `tests/test_release.py`.
3. `scripts/build-mercury --install` builds the new source into the venv and stops when the archive is not the one with the SHA-256 given. If it fails to link, `packaging/mercury/pulse_stub.c` no longer covers what Mercury asks of PulseAudio. Every flag that `command()` of `neoaprs/mercury.py` starts the program with has to be in the new `mercury -h`.
4. Run the suite, then the real thing: `scripts/mercury-bench` and `scripts/check --stage sim`, and `.github/workflows/realmodems.yml` on the branch (`gh workflow run realmodems.yml --ref <branch>`): what each of its proofs covers is in [modem-updates.md](modem-updates.md).
5. Measure again what [`docs/mercury.md`](mercury.md) quotes (`scripts/mercury-measure` `frame`, `decode`, `busy`, `autobusy`, `vox` and `acks`, the lists under "What 1.9.24 changes for the numbers", "What 1.9.25 changes", "What 1.9.26 changes" and "What 1.9.27 changes" of that document; `beacons` is arithmetic) and move the constants of `neoaprs/mercury.py` and `neoaprs/radiotype.py` and the table of the document when a figure has moved.
6. The seven patches (`packaging/mercury/loopback.patch`, `packaging/mercury/leadin.patch`, `packaging/mercury/dsound.patch`, `packaging/mercury/flush.patch`, `packaging/mercury/ffcpu.patch`, `packaging/mercury/sigbreak.patch`, `packaging/mercury/initfail.patch`) must still apply, and the Windows build must still link: `scripts/build-mercury --windows` needs the MinGW-w64 cross compiler (`gcc-mingw-w64-x86-64 mingw-w64-x86-64-dev mingw-w64-common` on Debian), and a build for testing (above) runs it as the job `mercury-windows`, together with the Linux build for both architectures; the `windows` job then starts the program and checks that it listens on 127.0.0.1 only.

## Moving the Hamlib pin

The rigctld that every release carries is pinned in `neoaprs/hamlib.py`; the steps of a new Hamlib are in [Taking a Hamlib update](modem-updates.md#taking-a-hamlib-update). What is carried, how it is built and run, and the hand check on real radios are in [`docs/hamlib.md`](hamlib.md).

## Moving the Direwolf pin

The Direwolf that every release carries is the four constants at the head of `neoaprs/direwolf.py`: `VERSION`, `SOURCE_COMMIT`, `SOURCE_URL` and `SOURCE_SHA256`, with `BANNER`, the program's banner as its format string. The same source is built for Linux and Windows. A new Direwolf is a change of them in one commit, with these steps:

1. `VERSION` is WB2OSZ's tag, `SOURCE_COMMIT` the commit that tag points at (`git ls-remote https://github.com/wb2osz/direwolf refs/tags/<tag>`), `SOURCE_SHA256` the SHA-256 of the archive at `SOURCE_URL`: fetch it once (`curl -L -o direwolf.tar.gz <SOURCE_URL>`), then `sha256sum direwolf.tar.gz`; `BANNER` is the line `direwolf.c` prints first (`Dire Wolf Release %d.%d.%d, <month> <year>`).
2. Look for the old version and the old commit in the whole tree (`grep -rn`) and change what names them: `docs/direwolf.md`, the fake in `tests/support/fakedirewolf.py`, the tarball names in `tests/test_direwolf_build.py`.
3. `scripts/build-direwolf --source direwolf.tar.gz --install` builds it into the venv; it stops when the archive is not the one with the SHA-256 given, when a patch of `packaging/direwolf/` no longer applies or is not held in the source after it, and when the program's banner, its links or its quit run are not what they must be. Every option that `command()` of `neoaprs/direwolf.py` starts the program with has to be in the new `direwolf -h`, and the lines its parsers read (`ready_port`, `bind_failed`, `audio_open_error`, `keying_open_error`, `level_of`, `ptt_of`, `dcd_of`, the Windows device lists) have to be the same words in the new source. `.github/workflows/realmodems.yml` on the branch then runs the stations at 1200 and 300 baud and the new demodulator on the recordings of `tests/fixtures/audio/` on Linux and Windows ([modem-updates.md](modem-updates.md)).
4. `scripts/build-direwolf --windows` needs the MinGW-w64 cross compilers (`gcc-mingw-w64-x86-64 g++-mingw-w64-x86-64 mingw-w64-x86-64-dev mingw-w64-common` on Debian); a build for testing runs it as the job `direwolf-windows`, with the Linux build for both architectures, and the Windows 11 N VM checks the installed program ([direwolf.md](direwolf.md#the-build)).

## When GitHub moves an image

GitHub's runners and the container of `scripts/check-in-container` follow `packaging/ci/runner.json`. When the two part, one of three says so: the first step of the CI's jobs `python` and `sim` (`scripts/runner-facts --here`: a red push), the weekly job `latest` of `audit.yml` (a `-latest` label is no longer the system we name), or the weekly stage `audit` (`--published`: GitHub's readme of the image lists another gcc, glibc or PHP; `--announcements`: an announcement that names one of our runners and is not read). Then:

1. Read what parted. An announcement is read, acted on, and added to `announcements` with the day until which it stays read (`null` when it needs nothing more); a retirement keeps a day a month before its first brownout, so that the audit says it again in time.
2. In one commit: `runner.json` (the labels, `latest`, `image_version`, the facts), in `packaging/ci/Dockerfile` the `FROM` tag with its digest (`docker buildx imagetools inspect ubuntu:SERIES`) and the comment above it with the moment it was taken (`date -u +%Y%m%dT%H%M%SZ`), `UBUNTU_SNAPSHOT` at that moment or later (an older snapshot than the base leaves apt with unmet dependencies), the three ARGs `GCC_MAJOR`, `GCC_MARCH` and `GLIBC`, and the workflows' `runs-on` labels. The tests refuse a commit that moves one without the others.
3. `scripts/check-in-container`, `scripts/check-in-container --job sim`, `scripts/check-installs` and `scripts/check-windows`, all green.
4. Push to a `ci/**` branch first and read the lines of the facts step there.

Dated: from December 2026 GitHub's `windows-2025` label moves to Visual Studio 2027 (announcement 15373, marked read until 2027-01-12 in `runner.json`; on 14 December 2026 the label still gave Visual Studio 2026). The same day holds announcement 15315 (drive `D:` as ReFS). Dispatch `release.yml` on a branch and read the `windows` job (the compile of PyInstaller's bootloader finds the compiler) before that announcement is marked read for good.

The container image's base moves with the releases: `FROM debian:<stable>-slim@sha256:...` of `packaging/container/Dockerfile` takes the digest of `docker buildx imagetools inspect debian:<stable>-slim` in the commit of a release's level check; nothing rebuilds an image between releases. After a release, the run of `container.yml` must be green and `docker pull ghcr.io/oh2gba/neoaprs:<version>` answer.

uv moves the same way, in one commit: `UV_VERSION` and `UV_SHA256` of the Dockerfile, `UV` of `scripts/check-windows` and the `version:` of every setup-uv step (the tests hold them together).

Dated: two updates are held back in `scripts/level-allowed.txt`, each with its reason. TypeScript 7 until 2026-12-28 (vue-tsc and typescript-eslint do not take it yet: try it for real again then), PyGObject 3.51 and later until 2027-04-30 (they need GLib 2.80, and the AppImage takes its libraries from Ubuntu 22.04, whose standard support ends in April 2027). When the stage `level` names one again, take it with proof or give it a new date and today's reason.

## The server's login

The scripts of `server/` that reach the project's host (`deploy.sh`, `support-fetch.sh`, `usage-report.sh`, `skeds.sh`, `chat.sh`, `neo.sh`) log in over SFTP with a login of the site alone: its root is the site's folder, and nothing beside or above it is reachable. Nothing about the host, the account or the maintainer's own setup is in this repository; it all comes from one settings file on the maintainer's computer, `~/.neoaprs/settings` (another with `NEOAPRS_SERVER_SETTINGS`). What they share is `server/lib.sh`.

The settings file is lines of `KEY=value`; a line that starts with `#` is a comment. A value is taken as it is written, without quotes or expansion, except that a leading `~/` is the home folder. The file is read, never run. The keys, with made-up values:

```
# where the Bitwarden machine account's token is (default: secrets beside this file)
TOKEN_FILE=~/.neoaprs/secrets
# the Bitwarden Secrets Manager entry that holds the site's login
LOGIN_ENTRY=example_site_login
# the ignore list of usage-report.sh (default: usage-ignore beside this file)
USAGE_IGNORE=~/.neoaprs/usage-ignore
```

A token file holds the machine account's access token on its first line that is not a comment (`BWS_ACCESS_TOKEN=` before it is allowed), and, where the account is not on bws's default server, a line `BWS_SERVER_URL=https://bitwarden.example.org`. The token goes to `bws` in its environment, never on a command line.

The login entry's value is one JSON object, with made-up values:

```
{"protocol": "sftp", "host": "sftp.example.org", "port": 22, "user": "example-site", "password": "...", "folder": "/"}
```

`folder` is the site's folder as the login sees it (`/` or empty when its root is the site); `port` may be left out (22). Only `sftp` is spoken. The login goes to curl as a config on its standard input, never on its command line, and is never printed. A missing settings file, key, token file, entry or field stops a script with one line that names the file and what is missing, before anything is asked of the host. `server/deploy.sh --list`, `usage-report.sh --local` and every `--help` need no settings.

Neo's pack and language files lie in the site's closed folder `private/keep/` (mode 600, put there by `deploy.sh --site` in a session of its own before the code that reads them). Three things keep them from being served: the rule of `private/` (`Require all denied`), the folder's own `.htaccess` with the same rule, and the mode, which lets only the account read them. Nothing that git tracks may lie in that folder but its `.htaccess`.

Neo's key (`hetzner-inference.key`, the Hetzner Inference Token) never lies in the web folder at all: it is a file of mode 600 in a folder of the account's home beside a copy of `pack.txt`, outside everything the web serves, and `deploy.sh` never uploads it (the site's login does not reach that folder). `neo.php` finds it there and looks for it nowhere else. To change the key, put the new file there by hand with the account's main login, and keep no copy on a computer; the key's one other home is the secret store.

## A chat's key, claimed or lost

A chat of Neo belongs to the first key that came for it (`private/neo/keys/<hash>`, with the mark `neo/c/<hash>.keyed`). An installation whose data folder came back from an older backup has no key or another one: its page says the chat is locked to an earlier installation and asks to write to neo@oh2gba.eu, and its log says so. The operator writes to neo@oh2gba.eu; check that the installation number is his (the hash in the mail of his line), then `server/neo.sh unkey WHO`: it removes the key and the mark, says which it removed, and stops with an error when it could remove neither. His next line, after a restart, claims the chat with the key it has now. A key someone else claimed (a copied data folder) is handled the same way, after the owner of the chat has said so: the chat goes to whoever writes next, so unkey only on his word.

## A release

**Before the notes:** a control that was taken off the page since the last release has a migration that reset its stored value to the default, or a control on the page still. Never leave a user with a state the page cannot change (`CONVENTIONS.md`, "Removing a control from the page"; `tests/test_settings_reachable.py` holds the list of what the page leaves out).

**Before a release that changes what goes on the air** (the digipeater, the gateways, messages and acks, beacons, the radios and modems): the nightly tests green on the release's commit, which the gate and CI leave out (`gh workflow run nightly.yml --ref BRANCH`, or `uv run pytest -n 4 -m nightly` here). And for every release, vitest once more in UTC (`cd ui && TZ=UTC npx vitest run`): the gate runs it in `America/St_Johns`, a zone that is neither the tests' viewer's nor UTC, so a test that reads the machine's zone fails in one of the two.


**The way** is `scripts/ship VERSION`, from the tree you work in (any branch: it pushes `HEAD` to `master`, never by force), with a clean tree that descends from `origin/master` and the notes under `## Unreleased`:

    scripts/ship 0.9.2 [--dry-run] [--rerun] [--from STAGE] [--no-nightly REASON] [--vm-before-tag | --no-vm-before-tag]

Run it again after any stop and it goes on where it stopped. Each stage writes one line into `~/.local/state/neoaprs/ship/VERSION.log` (with the time) and its output into `VERSION/STAGE.log` beside it; `VERSION.json` there holds what each stage did, on which commit and tree, when and how long. A stage on this machine (check, browser) is kept by the tree it proved: a tree that changed is proven again. A stage on GitHub is asked again each time.

1. **gate** (seconds): the tree clean, `HEAD` descends from `origin/master`, notes under `## Unreleased`, the version greater than the newest release and its tag nowhere else, GitHub's switches, `gh auth`, the server's `neo/read.php`, the last `nightly.yml` and `realmodems.yml` runs on `master` green (a red nightly is refused with the name of the failed job; `--no-nightly REASON` lets it through and writes the reason into the log), the committed page what `ui/` builds (built into a temporary folder, only when `ui/` or the page changed since the last tag), the screenshots taken from that page (`docs/screenshots/taken-from.json`), every private command set and found, the clean Windows machine answering (`winvm --who`), 10 GB free. A red `realmodems.yml` run of the release's own commit is let through with `--rerun`: the stage wait runs it again.
2. **commit** `<version>: the changelog section and the version` (`VERSION` and the changelog section), first: every proof after it carries the real version.
3. **check**: `scripts/check` on that tree; a test over 5 s without `@pytest.mark.slow` and a reason, or a run over the budget, fails it, and the tests over 2 s without a reason are named in the stage's result, to mark or make fast. **browser**: `scripts/check --stage browser`, only when `ui/`, `neoaprs/page/` or `tests/browser/` changed since its last green run.
4. **push**: the commit to `master` (ci.yml and realmodems.yml start; a ci.yml run that was going on `master` is superseded and the new one waited for), the test build (`release.yml` on `master`), and the private `deploy` (the server and the site, when `site/` or `server/` changed since the last deploy).
5. **wait**: ci.yml, realmodems.yml and the test build of the commit, green. When one of them is red:
   - read the failed test in the stop message (`gh run view RUN --attempt 1 --log-failed` keeps the first attempt);
   - a runner's fault or a flaky test: `scripts/ship VERSION --rerun` runs the failed jobs of every red run of the commit again at once, once, and waits; the test gets its row in `docs/flakes.md`;
   - a fault of the code: a fix committed on top, and the same command.
6. **trial**: when `packaging/` (but `packaging/ci/`, the runners') or `scripts/build-*` changed since the last release (or `--vm-before-tag`), the test build's installer on the clean Windows machine before the tag, so that a fault of the installer does not use up the version number.
7. **tag** `v<version>` and its release run, which leaves a draft. A tag is never moved.
8. **vm**: the draft's installer, checked against the draft's `SHA256SUMS`, installed on the clean Windows machine, and an update to it from the previous release's public installer.
9. **publish**: the version page held at the previous version (`hold`), `SHA256SUMS` signed with the key read through the environment of `signing_env`, the release published, the published installer the same bytes as the one proven, the release checked (`scripts/release --verify`), the hold lifted (`unhold`), the container image started.
10. **after**: the site deployed again only when `site/` or `server/` changed since the push, the release's database (`scripts/make-release-db`) and the install check's pin (`scripts/check-installs --pin`) committed and pushed, the caches of GitHub refs that no longer exist deleted, and the release's notes printed to take off the backlog.

`--dry-run` runs the gate, prints the table of the stages with what is recorded, and changes nothing (no state, no log). `--from STAGE` starts there when every stage before it is recorded as passed for this release. A fix after a red run: commit it on top (same `VERSION`, same changelog section once the release commit is on `master`) and run the same command; the changed tree is proven again and the tag goes on the fix.

**The private part.** What names a server, an account or a key is a command in `~/.config/neoaprs/ship.toml`, outside every tree and never in git. Every key is needed; a missing one stops the gate before anything is pushed. An example, with made-up commands:

```toml
# ~/.config/neoaprs/ship.toml (an example: every path here is made up)
[commands]
deploy = "/opt/example/deploy-server-and-site --check"  # the server and the site, and their check
hold = "/opt/example/version-page hold {version}"      # keep the version page at {version}, the previous release
unhold = "/opt/example/version-page unhold"
winvm = "/opt/example/windows-machine"                   # takes --who, and --install FILE / --upgrade OLD NEW with --snapshot clean
signing_env = "/opt/example/print-signing-env"           # prints BWS_ACCESS_TOKEN=... and NEOAPRS_SIGNING_SECRET_ID=... (BWS_SERVER_URL=... if needed)
```

The output of `signing_env` is read into ship's memory for the signing alone; it is never printed or logged, and only `bws` gets it.

**scripts/release**, the older way and ship's library, still makes a release alone, on `master` with a clean tree that is up to date with origin and has the notes of the release under `## Unreleased` in `CHANGELOG.md` (a one-sentence summary line first, then one short line for each thing a user can see or do;
`scripts/release-notes.py` prints it as GitHub will show it; overlapping lines merged and only the final behaviour kept):

    scripts/release 0.9.2 [--dry-run] [--rerun] [--deploy] [--run-limit MINUTES]
    scripts/release 0.9.2 --verify

It uses your own `gh` (`gh auth login` once): the anonymous API of a sandbox hit GitHub's rate limit, so the script refuses to start without a login and waits and asks again when GitHub answers with 403 and its rate limit.
Each step says in one line what it does, and every one is skipped when it is done already, so after any failure the same command goes on where it stopped:

1. **checks**: on `master`, the tree clean (only the files of an earlier stop of this same release may be changed), up to date with origin, notes under `## Unreleased`, the version new and greater than the newest release,
   and no tag `v<version>` on another commit, and the project's server ready for the release's copies: `https://neo.oh2gba.eu/neo/read.php` answers a GET without headers with 400 (404 while it is not deployed). Deploy the server (`server/deploy.sh --site`) before the tag, so that no copy of the new version meets a server that cannot read its chat.
   Straight after it the step **switches** reads the repository's switches on GitHub back, read only through `gh api`, and stops with the name of each one that is off or that GitHub's answer does not let it read: secret scanning and its push protection, Dependabot's alerts, code scanning (default setup), unchangeable releases, actions pinned by commit required. It runs in a dry run too, since it changes nothing, and on every resume, even when the release is far on. A permission that is missing (403) is named at once and is not waited out as a rate limit.
2. **version**, **changelog**: `VERSION` in `neoaprs/__init__.py` (the one place it is written), and `## Unreleased` renamed to `## <version>` (the notes of the release are that section) with a fresh empty one above.
3. **page**: only when `ui/` changed since the last tag, the page is built and must be what is committed. A version bump changes nothing in `neoaprs/page/` (the page has no version in it, `ui/` is what it is built from),
   so the release commit holds no page; a committed page that is not what `ui/` builds stops the release, with the tree as it was: run `scripts/build-page`, commit `neoaprs/page/`, run the command again.
4. **check**: `scripts/check`, which includes the stages `security` and `smoke`: run it outside a sandbox that keeps uv from its cache, and run `scripts/security-tools` once before (it fetches the programs of `security`). It reads the notes once more, now under `## <version>` (`tests/test_changelog_brief.py`): notes that are not brief stop the release here; correct them in that section and run the command again. The simulation of the HF net (`scripts/check --stage sim`, about six minutes) is not in it; the CI job `sim` runs it on every push to master, so a green CI run of the release commit covers it.
5. **commit** `<version>: the changelog section and the version`, **push** `master`.
6. **ci**: waits for the CI run of that commit (`gh run watch`). A failure prints the failed jobs and the lines of the failed tests and stops; `--rerun` runs the failed jobs of that run again once, for a flaky test. A run that has not ended after `--run-limit` minutes (240) stops the script with its address; once it has ended, the same command goes on.
   **realmodems**: then for the run of `.github/workflows/realmodems.yml` of that commit (every push to master starts one: the real Direwolf and Mercury on virtual cables, the old Mercury against the new, the modems for Windows; [modem-updates.md](modem-updates.md)), the same way.
7. **tag** `v<version>` on that commit and **push the tag**. A tag is never moved: one that names another commit stops the script, and a failure of the release run is never answered with a new tag of the same number.
   **A fix after the release commit** (its CI run failed, the fix is on `master` and pushed, no tag yet): run the same command; when `HEAD` has the same `VERSION` and the same section of the changelog (nothing under `Unreleased`), `HEAD` is the release, and steps 6 and 7 are about it (the output says "the release is HEAD"; `--dry-run` shows it). A `HEAD` that changed either is refused, and a tag that exists is never moved.
8. **release**: waits for the release run the same way (`--rerun` for its failed jobs). `.github/workflows/release.yml` builds, smoke-tests and publishes; its first job, `verify`, stops in seconds a tag whose number is not `VERSION`,
   a changelog with notes still under `## Unreleased`, a committed page that is not what `ui/` builds, a commit that is not on `master`, and a commit whose CI run is red or missing. The release is made as a draft and stays one:
   it is not published by the workflow.
9. **sign**: the draft must have its 14 files, no other file (one left by an earlier run, such as an `install.sh`: remove it with `gh release delete-asset`), and a `SHA256SUMS` that names each of them once. The signing key is read at that moment from Bitwarden Secrets Manager by `bws secret get`, into memory only: the secret
   whose id `NEOAPRS_SIGNING_SECRET_ID` names, with bws's token in `BWS_ACCESS_TOKEN` and, where the account is not on the default server, its address in `BWS_SERVER_URL`. A key whose public half is neither
   `PUBLIC_KEY` nor `SPARE_PUBLIC_KEY` of `neoaprs/updateasset.py` signs nothing. bws is the only program the script hands those two variables to: `scripts/check`, git and its hooks, gh and `server/deploy.sh` run without them. `SHA256SUMS.sig` is uploaded, checked with the program's public key, and then the release is published. A draft signed already is only published; a
   published release is never signed after the fact. Run it outside a sandbox: bws needs the network ([Update now](development.md#update-now) has what is signed).
10. **verify**: the release is published, not a draft, has its 15 files (the Windows installer, the AppImage, the macOS app, the two packages, the experimental Android APK, the five again under the names `NeoAPRS-Setup.exe`, `NeoAPRS-x86_64.AppImage`, `NeoAPRS-arm64.dmg`, `neoaprs_amd64.deb` and `neoaprs_arm64.deb`, the source tarball, the wheel, `SHA256SUMS` and `SHA256SUMS.sig`), the signature holds with the program's public key and every download link answers.
    `scripts/release <version> --verify` does this step alone, for a release published earlier, and changes nothing.
11. **image**: starts `.github/workflows/container.yml` on the tag (`gh workflow run container.yml --ref v<version> -f tag=v<version>`), once; it pushes `ghcr.io/oh2gba/neoaprs` for both architectures when its checks pass. A failed run touches nothing of the release: read it, mend the cause, and start it again by the same line ([The container image](development.md#the-container-image)).
12. **deploy**: with `--deploy`, `server/deploy.sh` uploads the version page (it needs the operator's Bitwarden session; without the flag the command is printed). The version page names the new release by itself within
    ten minutes (`curl 'https://neo.oh2gba.eu/version.php?v=0.0.1&os=linux&id=0'` says the new version), and a copy of the new version does not offer itself.

`--dry-run` prints the steps and what is done already, names what a real run would refuse, and changes nothing (it asks GitHub only for the switches of the repository, read only). `scripts/release` has tests with a fake `gh` and a fake origin
(`tests/test_release_script.py`): the order of the steps, the dry run, the resume after a failure at each step and the refusals; the step sign and `--verify` with a fake `bws` and a key the test makes
(`tests/test_release_sign.py`).

**After the tag**, the release's own database for the upgrade tests: `scripts/make-release-db v<version>` (outside a sandbox
that keeps uv from its cache; a minute at most), then commit `tests/fixtures/releases/` ([Every release's
database](development.md#every-releases-database)). The next release's check stops while one is missing; before
the tag is made, `--rev COMMIT v<version>` makes it from the release's commit.

Around the script, by hand: the project page and the screenshots brought up to date (above), the screenshots retaken only when the page changed since they were last taken (they show no version: `update.png` alone names
one, the made-up next version and the installed one in its dialog, so a release with no change to the page leaves them as they are), the download links of the README, the project page and the announcement tried once, and
the announcement post.

**The manual way**, when the script cannot be used (the same steps by hand):

1. The version in `neoaprs/__init__.py` (the one place it is written). Read `## Unreleased` of `CHANGELOG.md` as release notes (a one-sentence summary line first; `scripts/release-notes.py` prints it as GitHub will show it),
   rename it to `## <version>` (the notes of the release are that section) and add a fresh `## Unreleased` above it. The page has no version in it, so nothing is rebuilt for the number; if `ui/` changed since the last tag,
   `scripts/build-page` must leave `neoaprs/page/` as it is committed (`tests/test_page_build.py` fails otherwise).
2. `scripts/check` green, commit, push `master` (the tag's workflow waits for this commit's CI run, so the tag may follow at once).
3. A tag `v<version>` on that commit, pushed. Watch the run with `gh run watch`, then open the release and read the notes. A run that failed for a reason outside the code (a runner, a download, a flaky test) is run
   again with *Re-run failed jobs* (`gh run rerun RUN_ID --failed`); one that needs a change in the code gets the change and a tag of the next number. **A tag is never moved.**
   `gh workflow run release.yml --ref v<version>` runs the tag's workflow again by hand, which makes the draft (or writes its files over) without a new tag.
   The draft is signed and published by `scripts/release <version>` (the steps before sign are skipped as done); by hand there is no signing, since the key is read into memory by the script alone.
4. Every download link of the README, the project page and the announcement tried once.
5. `server/deploy.sh` if `server/version.php` changed; the version page names the new release (curl as above).

The jobs of the release workflow are in [`docs/development.md`](development.md#packaging-and-releases).
