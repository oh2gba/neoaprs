# Development

How NeoAPRS is built, checked, packaged and released. The rules the code is written by are in [`CONVENTIONS.md`](../CONVENTIONS.md), the layers in
[`docs/ARCHITECTURE.md`](ARCHITECTURE.md), the tests in [`tests/README.md`](../tests/README.md), the daemon's behaviour in [`docs/daemon.md`](daemon.md), and
what to keep up to date after a change in [`docs/MAINTAINING.md`](MAINTAINING.md).

NeoAPRS is one process with one asyncio loop: the standard library first, pyserial for the serial port, Tornado for the page, pydantic for the wire only,
cryptography for the secure connection's certificates, encrypted messages and the signature of an update, a database actor, a systemd user unit, and `scripts/check` as the one gate.

## Set up and run

```bash
uv sync --frozen            # the venv in .venv, from uv.lock
scripts/security-tools      # once: the pinned programs of the stage security (needs the network)
scripts/check               # every stage of the table below: the one gate
scripts/check --stage mypy  # one stage
.venv/bin/pytest -q tests/test_store.py
.venv/bin/python -m neoaprs --data data
```

`uv sync --frozen` makes `.venv` with the package installed in editable mode, so `.venv/bin/neoaprs` and `.venv/bin/python -m neoaprs` are the same command.
Dependencies are in `pyproject.toml` and `uv.lock` only.

- **At run time:** tornado, pydantic, pyserial and cryptography. The extra `app` is the desktop app: pywebview and pystray on every system (with Pillow, which pystray requires; the frozen Windows app leaves it
  out). `uv sync --frozen --extra app` installs it, which CI does; a plain `uv sync` takes it out again. PyGObject (`gi`), which the Linux window needs, is
  not in it: `scripts/build-gi` builds it from pinned source for the AppImage, and the tests stand in for it. The extra `ble` is bleak, for a Bluetooth LE KISS TNC as a port (`ble://`, `neoaprs/btle.py`); CI installs it too (`--extra app --extra ble`), and the tests of the port use a fake
  bleak (`tests/support/fakeble.py`) and need it only for the one test that looks at the real library's interface. Neither extra is in the deb, the AppImage or the Windows installer.
- **For development:** pytest, pytest-asyncio, pytest-xdist, mypy, ruff, hypothesis and coverage.
- **The build backend** is hatchling. `uv build` makes the sdist and the wheel, about 1.3 MB with the page in it. `tests/test_package.py` installs the wheel
  into a fresh venv and runs `neoaprs --version`, `neoaprs doctor` and the daemon from it.

### Encrypted messages are a build switch

Encrypted messages are for exceptional circumstances only, and the released packages do not contain them. The switch is the environment variable `NEOAPRS_ENCRYPTION` at build time, and it is off by default:

```bash
uv build                                    # the released wheel: no neoaprs/cipher.py, no neoaprs/services/keyring.py
NEOAPRS_ENCRYPTION=1 scripts/build-page     # in a clone: the page with the Key menu and the padlock
NEOAPRS_ENCRYPTION=1 uv build               # a wheel that includes them
```

`pyproject.toml` excludes the two modules from every wheel and `hatch_build.py` adds them back when the switch is `1`. The page follows the same switch: `ui/vite.config.ts` turns `__ENCRYPTION__` in the page's source into `true` or `false` before anything is compiled, so the gates in the components are constants and a page built without the switch has none of their code (the words stay in the catalogues). The committed page is built without it; `hatch_build.py` refuses a switched-on wheel whose page was, and `tests/test_page_build.py` holds both pages. The page's tests run with the switch on. Every package (the Windows installer, the AppImage, the .deb, the macOS app) is made from the wheel, so the one switch covers them all. The sdist and a development clone always have the code. At run time `neoaprs/services/keys.py` checks whether the cipher module is present: without it the daemon uses `NoKeys`, treats every message as plain text, and accepts `--encryption` without effect. `tests/test_build_switch.py` and `tests/test_package.py` hold this.

A new `git worktree` is made ready with `scripts/worktree-setup`: `uv sync --frozen --all-extras` and a real `ui/node_modules` from `npm ci` (from the caches
when they have everything), never a symlink to another checkout.

## The gate

`scripts/check` is the one entry point for "is this tree good": what is run before a push, and what `scripts/release` runs before it commits. It prints one line for each stage with the stage's own time, in the
order of the table below, and under the line of a stage that failed what that stage wrote. The last line is `all green in Ns`; when a stage failed it is `failed in Ns:` with the names, and the exit code is 1.

```
ok    lock            0.1s
FAIL  mypy           21.4s
      | neoaprs/tnc.py:88: error: Incompatible return value type
ok    architecture    4.4s
```

Most of the stages run at once. The default run has three steps:

1. **Alone, one after the other:** `lock`, then `npm ci` when `ui/node_modules` is missing (its line is `npm-ci`; it is no stage). `npm ci` takes the folder away and writes it again, and every stage of the page runs
   from it, so it is done once, before they start. When it fails, each of those stages (`ui-types` to `dup-py`) fails with one line that says so, and the others still run.
2. **At once:** every stage from `ruff` to `links`. On 32 threads about 28 are busy: the 12 workers of `pytest`, the 8 of `ui-tests`, the two runs of `mypy`, and one or two for each of the others.
3. **Alone:** `smoke`. It starts a daemon and gives it real seconds to answer, which a machine busy with step 2 may not leave it.

Every stage runs to its end, whatever the others say, and has a log of its own; the lines still come in the order of the list, each as soon as its stage and the ones before it are done. What two stages of step 2
would write into the same place is kept apart:

- **mypy** keeps its cache by folder and Python version, not by platform, so the run for Windows has a cache folder of its own (`.mypy_cache/win32`); beside the other stages the two runs go side by side.
- **`.pytest_cache`** belongs to the stage `pytest`: `architecture` and `page`, which are pytest runs too, run without the cache plugin.
- **vite** builds twice: the stage `ui-build` into `ui/dist`, the page test into a folder of its own (`NEOAPRS_OUT`). The stage `pytest` leaves `tests/test_page_build.py` to the stage `page`, so the suite builds
  nothing. Nothing else reads `ui/dist`.
- **`sim`, `audit` and `flaky`** run only by name, so alone: the simulation keeps the pace of a sound card and fails on a machine that is busy with anything else, and the hunt takes the cores of the machine for its containers.

The other ways to run it:

- `scripts/check --serial` runs the same stages one after the other in the order of the list and stops at the first failure, with its output as the end of the run; `NEOAPRS_TEST_WORKERS=0` implies it. It is for a
  machine with few cores, where step 2 asks for more than there is, and for reading the output of one failing test in order.
- `scripts/check --stage NAME` runs one stage, `scripts/check --list` prints the names.

A run that is interrupted (Ctrl+C, or a signal that ends it) ends the stages it started and takes its temporary folder away, and a second signal while it does so changes nothing; a TERM sent to the script alone waits for `lock` or `smoke` to end when one of them is running. A signal that its parent ignores or blocks (nohup ignores HUP) the run ignores too.

Three things it needs of the machine:

- **`uv sync --frozen` once**, and node 22.22.2 or newer for the stages of the page.
- **`scripts/security-tools` once** (it needs the network): the stage `security` runs pinned programs that this script fetches into the build cache, and the system's php with its XML extensions for Psalm (Debian
  and Ubuntu: the package `php-xml`) or, where php lacks them, docker and the php image pinned in `scripts/security-tools`. A check whose program is not there fails: a check that could not run is never a pass.
- **No sandbox between uv and its cache** (`~/.cache/uv`). The stages `lock` and `smoke` and the package tests of the suite go through uv; with an empty cache and no network they fail or are skipped for a reason
  that is the sandbox's and not the tree's.

The runner itself is tested without one real stage (`tests/test_check_script.py`): `NEOAPRS_CHECK_STAGES` names a file of shell functions that stand in for the stages. The script takes the variable only as a copy
in a folder that has nothing to check, neither `pyproject.toml` nor `neoaprs/` beside `scripts/`, which is what the tests make. In a tree a variable that is set stops the script with exit code 2 before
anything runs, whatever was asked: one left in a shell cannot turn the gate, or the release that asks it, green with nothing checked.

### The stages of scripts/check

| stage | what it checks |
|---|---|
| `lock` | `uv.lock` is current with `pyproject.toml` |
| `ruff` | `ruff format --check` (120 columns) and `ruff check` over the tree: pycodestyle, pyflakes, bugbear and the security rules (S), the Python tools of `scripts/` without `.py` included (`extend-include` in `pyproject.toml`, held exact by `tests/test_lint_scope.py`); what is switched off and why is in `pyproject.toml` |
| `mypy` | `mypy --strict` over `neoaprs/` and `tests/support/`, and over the test files for what is wrong with their names (a function or a constant that Windows lacks, a module or an attribute that is not there; how a test types its doubles is not asked), for Linux and again for `--platform win32`, each run with a cache of its own. A name that only POSIX has is used in a test file by way of `tests/support/ptyline.py` (`SIGHUP`, `mkfifo`, `is_root()`, ...), which imports on Windows too |
| `architecture` | the layers and the size limits (`tests/test_architecture.py`, `tests/test_size_ratchet.py`) |
| `pytest` | the rest of the suite (all but the files of `architecture` and `page`), side by side on the cores of the machine, 12 workers at most, with `--dist loadgroup` so that `tests/test_package.py` stays on one worker (`xdist_group`); a test that still runs after two minutes has the stack of every thread printed (`faulthandler_timeout` in `pyproject.toml`), so that one that hangs says where |
| `ui-types` | `vue-tsc --noEmit` over `ui/`: TypeScript strict, the types of the protocol from `ui/src/protocol/` only |
| `ui-lint` | eslint with no warnings (it also refuses the ways besides `v-html` to make markup or code of a text, `ui/eslint.config.js`), prettier `--check`, knip (nothing unused) over `ui/`, and `scripts/css-unused.py` (no rule in `ui/src/styles/` of a class that no source file writes) |
| `ui-tests` | vitest: the logic of `ui/src/lib`, the composables, the components, and the lint rules that keep a station's text a text, run on made-up sources (`ui/src/lib/lintrules.test.ts`); 8 workers at most beside the other stages |
| `ui-build` | `vite build` into `ui/dist` (the build works) |
| `page` | `neoaprs/page/`, what the daemon serves, is what `ui/` builds, and lives under the daemon's Content-Security-Policy (`tests/test_page_build.py`); the test skips its build where there is no node or no `ui/node_modules`, so the stage fails there: nothing was compared. First, the font files of the page and the site are what `scripts/make-fonts` builds (`--check`, which fetches the pinned fonts into the build cache once) |
| `dup` | jscpd over `ui/src`: duplicated code over the threshold of `ui/.jscpd.json` fails |
| `dup-py` | `scripts/dup-check`: the duplication ratchet of the Python half, jscpd over `neoaprs/` and `tests/support/` against `scripts/dup-baseline.json` (`docs/ARCHITECTURE.md`) |
| `security` | `scripts/security-check`, the security checks that need a program of their own and ask nobody: no password, token or key gets to GitHub (no file or folder named `.secrets`, or `.secrets` with anything after it, is tracked or left unignored; the script itself looks for the access token of the secrets manager in every commit `origin` does not have yet, in the index and in every tracked file (`--all-history`: in every commit there is); gitleaks reads the commits of the branch, their messages and the tracked files that are changed or staged), `php -l` and Psalm's taint reports over `server/`, shellcheck over the shell scripts and zizmor over the workflows (neither reads a settings file: a tracked one is a finding), the last two against `scripts/security-baseline.json` ([`docs/security-checks.md`](security-checks.md)) |
| `links` | `scripts/linkcheck.py`: every outside link the page offers (the one module `ui/src/lib/links.ts`, which `ui/src/lib/links.test.ts` holds every other source file of the page to), the manual (`docs/manual`, not an address inside code), the site (`site/`, the `href` and `src` of its pages and the text of `llms.txt`) and the README offer, asked four at a time with HEAD and then GET where HEAD is refused, 15 s each, with a browser's name: one that answers not found (404, 410) or whose host does not exist fails the stage; one that refuses robots (401, 403, 429), is slow or cannot be reached otherwise is reported and does not fail; `scripts/links-allowed.txt` lists links known to refuse robots, each with its reason, which never fail; with no network the stage says so and passes. `--list` prints the links and where each is. The CI job `page` runs it |
| `level` | `scripts/levelcheck.py`: every direct dependency (`pyproject.toml`, `ui/package.json`) and pinned tool (the programs of `scripts/security-tools`, the CPython and AppImage tools of the build scripts, uv wherever it is pinned, Mercury and Direwolf, Node of the CI container against the newest of its own line on nodejs.org, Inno Setup of the Windows release, PyGObject and Meson of the GTK build) against its newest release on PyPI, npm, nodejs.org or GitHub, asked four at a time with a generic client name and each address once; pre-releases, yanked and deprecated versions do not count. It prints a table of what is behind (ours, the newest, the days the newest has been out, the days since the first release after ours) and fails for one behind for longer than 14 days; a younger one is listed and passes, so a release of an hour ago does not break a build. `scripts/level-allowed.txt` lists a version that cannot be taken yet, with the date its entry ends and its reason; with no network, or a registry that does not answer, it says so and passes. `--list` prints the pins and where each is, and then what is pinned by a digest or an exact version and not followed, each with its reason (`NOT_FOLLOWED` in the script: the actions' SHAs and the lock files are Dependabot's, the base images are digests of tags, and so on; a test fails for a file that pins a digest and is in neither). The CI job `page` runs it ([Staying level](#staying-level)) |
| `smoke` | the wheel as a user gets it, as the CI job `smoke` does it: built into a temporary folder, installed into a fresh environment there (uv takes what its cache has, and asks the net only when that is not everything), and `scripts/smoke.py` run against the installed command ([The smoke test](#the-smoke-test)); the daemon it starts opens no device of the machine (`NEOAPRS_NO_DEVICES=1`) and does not ask the version page (`NEOAPRS_UPDATE_CHECK=0`) |
| `sim` | only by name (`scripts/check --stage sim`, not in the default run): `scripts/mercury-sim`, the HF net with real Mercury instances ([The simulators](#the-simulators)); about six minutes, Linux only, the Mercury of the venv built first when it is not there (`scripts/build-mercury --install`, which needs gcc, make and libasound2-dev); the report is left in `build/mercury-sim.json` |
| `audit` | only by name (`scripts/check --stage audit`, not in the default run): `scripts/security-check --audit`, osv-scanner asks the advisory lists about every package of `uv.lock` and `ui/package-lock.json`; and `scripts/runner-facts --published --announcements`, GitHub's readme of the runner's image and its open announcements against `packaging/ci/runner.json`; it needs the network, and `osv-scanner.toml` lists the advisories set aside, each with its reason; `.github/workflows/audit.yml` runs it every Monday |
| `flaky` | only by name (`scripts/check --stage flaky`, not in the default run): `scripts/flaky`, 20 runs of the CI's command for the tests in the container of `scripts/check-in-container`, half in file order and half shuffled (`tests/support/shuffle.py`, the seed is the number of the run), half the runner's size and half starved, four containers side by side on cores of their own, each run under a time limit; it prints a table of every test that failed with its count, the settings it failed in and its first failing line, and a run that hung or did not reach the tests with its evidence; the logs and `report.txt` are in `build/flaky/`; an hour or more, Linux and docker only |
| `browser` | only by name (`scripts/check --stage browser`, not in the default run): the browser suite ([The browser suite](#the-browser-suite)), Chromium on the built page of `scripts/demo-daemon`; the group `browser` of `pyproject.toml` is added to the venv first (`uv sync --inexact --group browser`); with no Chromium installed every test skips with the line that says so, and nothing is downloaded; some minutes |

The stages from `ui-types` to `dup-py` need node 22.22.2 or newer (on the `PATH`, else the newest in `~/.nvm`) and `ui/node_modules`.

### In a container the size of GitHub's runner

`scripts/check-in-container` runs the commands of the CI's Linux job (`uv sync --frozen --extra app --extra ble`, then the stages `lock`, `ruff`, `mypy`, `architecture` and `pytest` of `scripts/check`, which is what the workflow calls) on a copy of the tree, in a Docker container that has the system, the compiler, the user, the tools, the threads and the memory of GitHub's runner, so that a test that fails or is skipped there does the same here first. `--job sim` runs the CI's job `sim` instead (`uv sync --frozen`, `scripts/build-mercury --install` with the runner's compiler, `scripts/mercury-sim`; about six minutes plus the first build). `-- COMMAND...` runs another command in the same place (it makes its own environment: `uv sync` first, or `uv run`), `--starved` gives it half a runner, `--image-only` only builds the image, `--prune` removes the images of other Dockerfiles that no container uses.

- **What it follows.** `packaging/ci/runner.json` is the one place that says which runner the container copies: the labels every workflow may run on (`ubuntu-26.04`, `ubuntu-24.04-arm`, `ubuntu-22.04`, `windows-2025`, `macos-26`; no `-latest` but in the weekly job that watches them), what each `-latest` label is while those names hold, and the facts of the runner's system a test can feel, each at the precision that holds for a whole Ubuntu series: the series, gcc's major, gcc's default `-march`, glibc, PHP. The first line of a run says it: `check-in-container: follows ubuntu-26.04 (gcc 15, x86-64-v3, glibc 2.43, image 20261111.196.1)`. The tests hold the Dockerfile, every `runs-on` and every setup-uv's `version` to it, so that a commit that moves one without the others fails. Where the runner and the file part, `scripts/runner-facts` says so (below).

- **The machine.** `packaging/ci/Dockerfile`: the Ubuntu of `runner.json` (26.04), pinned by its digest, with its packages taken at a date of Ubuntu's snapshot service and in their amd64v3 builds, as on the runner, whose image is Canonical's cloud image: so gcc makes x86-64-v3 code unless told otherwise, as it does there (a program built here takes the same paths of its code as one built there; Mercury's audio library is one that differs). The build stops when gcc's version, its default `-march` or glibc are not the facts of `runner.json`. On it: the system libraries the job `python` installs and the tools the job `sim` installs, both word for word, git, curl, PHP, uv and node 22 each pinned by version and SHA-256, the Python the workflows name, and the ordinary user `runner` with uid 1001 (as root the tests of file rights are skipped). The image is built when it is missing or the Dockerfile has changed (its tag is the Dockerfile's digest) and without a build context, so no file of the project is in it. The build needs the network. A first build takes about 6 minutes (measured on 15 November 2026) and the image is about 1.6 GB.
- **The processor.** The image's programs are x86-64-v3 builds, so it runs only on a processor with x86-64-v3 (AVX2 and its kin, and a system that saves their registers). Before docker is asked anything the script asks the system's loader (`/lib64/ld-linux-x86-64.so.2 --help`, the check Ubuntu gives for its amd64v3 builds); without it the script says `check-in-container: this computer's processor lacks x86-64-v3, which the runner's programs need` and ends with 2.
- **The size.** Four threads that are two cores with their siblings, read from `/sys/devices/system/cpu` and given as a CPU set, 16 GB with no swap beyond it, an init process, and 1 GB of `/dev/shm` for a web engine. A CPU set and not a quota: under `--cpus` `pytest -n auto` still counts every thread of the machine and starts a worker for each. `--starved` is two threads of one core and 7 GB, where the tests that depend on time fail first.
- **The tree.** What goes in is the tree as it is on disk, the tracked files and the untracked ones that are not ignored (git's own list), packed here before docker is asked for anything and unpacked inside the container as a repository of one commit (the tests ask git which files are tracked). The working tree is never mounted: a run cannot change it and does not see this machine's `.venv` or `ui/node_modules`; it makes its own from uv's and npm's caches, which are the volumes `neoaprs-ci-uv` and `neoaprs-ci-npm` and make the second run fast. The build cache, where `scripts/build-mercury` keeps Mercury's source archive, is the volume `neoaprs-ci-build`, so `--job sim` downloads it once.
- **What stays here.** An untracked file that an ignore rule names is never packed, and neither is a file of access tokens (`.secrets` and whatever follows that name, in any folder), tracked or not and whether an ignore rule names it or not. Every other untracked file goes in, so a key or a token under another name is kept on this machine by a line in `.gitignore` (as `/work/` is). No variable of this machine's environment is passed into the container.
- **Side by side.** A container has no name, publishes no port and has a loopback of its own, so any number of runs, of one worktree or of several, cannot meet on a port. Each takes cores that no other run holds (a label on the container says which threads it has).
- **Inside**, `NEOAPRS_UPDATE_CHECK=0`, `NEOAPRS_NO_DEVICES=1` and `UV_FROZEN=1` are set, and there is no display and no terminal. The output streams through, with a line before and after each command that gives its exit code and its seconds. The exit code is that of the first command that failed; 125 means docker could not build the image, start the container or list the images, 2 that docker, git or the list of cores is missing, that the processor lacks x86-64-v3, that the folder is not the working tree of a git repository, or that a file of the tree cannot be read or a folder of it not listed; the last two are said in one line (`check-in-container: nothing was run: ...`) before an image is asked for or a container started. A signal that ends the script removes its container.

```bash
scripts/check-in-container                                                                 # the CI's Linux job
scripts/check-in-container --job sim                                                       # the CI's simulation, Mercury built with the runner's compiler
scripts/check-in-container --starved -- uv run pytest -n auto tests/test_serialport.py     # one file on half a runner
scripts/runner-facts --published --announcements                                           # what GitHub publishes of the runner, against runner.json
```

`docker volume rm neoaprs-ci-uv neoaprs-ci-npm neoaprs-ci-build` empties the caches. The images of other Dockerfiles (other worktrees, earlier commits) are never removed by a run, since another worktree, `scripts/check-installs` or `scripts/flaky` may be using one; a run says in one line how many there are and how much disk they take, and `--prune` removes those that no container uses. A run that has found its image but not yet started its container fails with 125 when `--prune` takes the image in between, so prune when no `check-in-container`, `check-installs` or `flaky` is starting.

**When the runner parts from the copy.** `scripts/runner-facts` compares the runner with `runner.json` (the standard library only; its lines are for engineers, in the log and as GitHub's annotations with `--github`):

- `--here` reads this machine (`/etc/os-release`, `gcc -dumpfullversion`, gcc's default `-march`, `ldd --version`, `php`) and fails when a fact parts. It is the first step of the CI's jobs `python` (on Linux) and `sim`, so a runner that is no longer the copy turns the push red; the runner's image version is a notice. Run here, it names every fact of this machine that is not the runner's; run in the container (`scripts/check-in-container -- uv run --no-project python scripts/runner-facts --here`) it must find none.
- `--latest LABEL` fails when a `-latest` label is no longer the system `runner.json` names for it; the weekly `audit.yml` runs it on `ubuntu-latest`, `windows-latest` and `macos-latest`, which keeps the early warning of a moving label without making a push depend on the day GitHub moves it.
- `--published` reads GitHub's readme of the image (the series, gcc, glibc, PHP; the `-march` is in no readme) and `--announcements` the open announcements of GitHub's runner images that name one of our runners and are not in `announcements` of `runner.json` as read (each with the day until which it stays read, `null` for good). Both need the network and fail when a page cannot be fetched or read.

What to do when one of them fails is in `docs/MAINTAINING.md`, "When GitHub moves an image".

### On a real Windows

`scripts/check-windows` runs what the CI's two Windows jobs run on a real Windows, a VirtualBox machine of this computer reached over SSH, so that a test that fails on `windows-2025` fails here first. It is never a stage of `scripts/check`: it needs a machine that only some developers have, and about six minutes.

- **Where the machine is.** Only from the environment, and nothing is guessed: `NEOAPRS_WINVM` (the machine's VirtualBox name), `NEOAPRS_WINVM_SSH_PORT` (the port on this computer that is forwarded to its SSH), `NEOAPRS_WINVM_SSH_KEY`, `NEOAPRS_WINVM_KNOWN_HOSTS` (a login with a host key that is not in that file fails) and `NEOAPRS_WINVM_USER` (default `John`). With `NEOAPRS_WINVM` unset the script says that the check is not set up here and ends with 2.
- **Power.** A machine that is off is started without a window (`VBoxManage startvm NAME --type headless`), the script waits for its SSH and until the machine has been up for two minutes (Windows restarts its SSH service once in its first minute), and when the run is over shuts it down with Windows's own shutdown, asked from inside over SSH and, when that has not turned it off, by the ACPI power button, and waits for it; never a hard power-off, and a machine that does not go off in time is left as it is and said. A machine that was running is left running. `--snapshot NAME` puts the machine back to that snapshot before it starts, for a clean Windows at every run, and is refused while the machine runs. One run at a time on a machine: a lock file in the build cache; a second run says so and stops.
- **The tree.** Packed here as `scripts/check-in-container` packs it (git's list: the tracked files and the untracked ones that are not ignored; never what an ignore rule names, and never a file of access tokens, `.secrets` and whatever follows that name, in any folder), copied with `scp` and unpacked by Windows's own `tar.exe` into `C:\Users\USER\neoaprs-check\RUN-<UTC time>\neoaprs`. Where the machine has git, the tree there is a repository of one commit made of the tracked files; where it has none, the tests that ask git for the tracked files fail there, as they do on a runner without git. The folders of older runs are removed but the newest two. uv is `C:\Users\USER\neotest\uv\uv.exe` in the version the script pins (with its SHA-256, as `scripts/security-tools` pins its programs); when the machine has another or none, the zip is fetched once into the build cache, checked and copied over.
- **The steps**, each a line as `scripts/check` prints it, the output of a failed one under its line, the whole log of every step in a folder of this computer that the first line names: `sync` (`uv sync --frozen --extra app --extra ble`), `lock` (`uv lock --check` with `UV_FROZEN` unset), `ruff`, `pytest` (`uv run pytest -n auto -p no:cacheprovider`), `smoke` (`uv build --wheel`, a fresh environment, the wheel installed, `scripts/smoke.py` with the installed command). A failed step stops none of the later ones but `sync`. Every step runs with `NEOAPRS_NO_DEVICES=1`, `NEOAPRS_UPDATE_CHECK=0`, `UV_PYTHON_PREFERENCE=only-managed` and `UV_PYTHON` set to the Python the workflow names (3.13: a clean machine would otherwise get the newest the project allows). Where the machine has Git for Windows, the folder of its `sh` and `bash` is on the PATH of every step, as it is on GitHub's runner (`tests/test_install_line.py` reads a script with `sh -n`). mypy is not run: the workflow runs it on Linux only, for both systems.
- **A console for Ctrl+Break.** Tests that end a child they started in its own process group (`tests/support/proc.py`) send it Ctrl+Break, which Windows delivers only inside a console. Before the pytest step the script runs a probe of that in a plain SSH session and, when it does not pass there, in one with a pseudo console (`ssh -tt`), and runs pytest in the one that passes; `--tty` skips the plain try.
- **The exit code** is 0 when every step passed, 1 when a step failed, 2 when the check cannot run (not set up, a missing file or program, a machine that is in no state to be used, a second run, SSH that does not answer).

- **The install proof** (`--install NeoAPRS-Setup-VERSION.exe --snapshot NAME`), instead of the CI's steps: the clean install that every Windows trim of [what is shipped](#what-is-shipped) passes, and every later build too. The machine is put back to its clean snapshot (required), the installer is copied over and run silently (`/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /LOG=...`), and then each a step with its line: `install` (the files, the tray's icon among them, the Start menu, the installed size), `defender` (real-time protection must be on; `MpCmdRun -Scan -ScanType 3` of the program folder only when the account is an administrator, never through a UAC prompt), `daemon` (Stop NeoAPRS with nothing running, `neoaprsw.exe run` on the default data folder, the page, the world map it ships, its name in Task Manager, the seconds to the page on this first start), `commands` (`neoaprs.exe --version`, `doctor`, `support`), `app` (`neoaprs-app.exe --tray` starts its daemon, its name, nothing uncaught in its log, which is where a tray icon that failed in its own thread shows, `neoaprs.exe stop` ends both), `map` (a cut, `--dry-run`), `direwolf` (`neoaprs.exe db radios add direwolf` on a fresh folder: the installed app finds its own Direwolf, or the type Sound card (Direwolf) is not offered; and the installed `direwolf.exe -h` says the pinned release's banner), `smoke` (`scripts/smoke.py` against the installed `neoaprs.exe`), `mercury` (`packaging/windows/smoke_mercury.py` on the installed `mercury.exe`) and `uninstall` (with the app running: nothing left in the program folder, the start at sign-in and the processes gone, the data folder kept). The steps before `smoke` run on a machine with nothing but Windows and the app: uv and its Python are put there only for the two smoke scripts, in folders of their own. Nothing follows a failed install.
- **The upgrade proof** (`--upgrade OLD-SETUP.exe NEW-SETUP.exe --snapshot NAME`), instead of the CI's steps: the one test, before a release is public, that a station of the release before comes through the update on Windows. Both installers are named `NeoAPRS-Setup-VERSION.exe`, the old one's version before the new one's; the snapshot is required. Each step needs the one before, so the first that fails ends the proof (the machine is shut down all the same): `old` (the installer of the release before run silently, its programs, `neoaprs.exe --version`), `station` (with that release's own command line only, `neoaprs.exe db --data FOLDER`: the call, a position, the beacon, and its radios as that release has them, below; its daemon `neoaprsw.exe run --data FOLDER --web-port 0` for 40 s with the update check off, so that its database is made at its own schema version with made-up stations in it; `neoaprs.exe stop`; then what it says of the station, kept in files of the run's folder), `update` (the new installer silently over it, no uninstall: the files, `--version`, the Apps list), `migrate` (the new daemon's first start on the folder, with `NEOAPRS_NO_DEVICES=1` too: the page, no ERROR or Traceback, what the log says of a migration), `data` (`db radios`, `db list`, `db restore`, `db stations`, `doctor` of the new release, held to what the old one said, below; every station kept, no FAIL), `daemon` (a second start: the page, no ERROR or Traceback, stations of the old run heard again, nothing migrated) and `uninstall` (as the install proof's). The data folder is the run's own (`data-upgrade`). The version in the old installer's name says which kind of release it is, and with it how the station is made and what is held; there is no option for it. From a release before 0.20.0, which keeps a radio's settings in flat keys (the commands are those 0.18.2 takes): `db set` of the flat keys, the Dummy radio as the FM radio and the Dummy HF radio as the HF one; its `db list` and `db stations`; the migration and its copy must be in the log of the first start; the settings that kept their names, radio 1 the FM Dummy and radio 2 the HF Dummy with the old flat values, exactly one copy `premigrate-v<old schema>` marked as taken before the update. From a release that has radios (0.20.0 on; `db set beacon/path` is refused there): `db radios add dummy Proof`, `db radios add dummy-hf`, `db set radio/1/path WIDE1-1` and `db set radio/2/beacon true` after the station's own keys, its daemon with `NEOAPRS_NO_DEVICES=1`, then its `db radios`, `db list`, `db stations` and `doctor`; the new release must list the same radios (number, kind, type, on or off, position: the keys it prints, and the name that was typed, never a word of the release, which calls the radio without a name HF in 0.20.0 and Mercury in 0.20.1), every setting the old one listed for the station and for each radio, a line of the doctor for each radio, and a copy `premigrate-v<old schema>` only when the two doctors name different versions of the database (0.20.0 and 0.20.1 both keep version 33: nothing migrates, and no copy may be there).

```bash
scripts/check-windows                                          # the CI's two Windows jobs
scripts/check-windows -- tests/test_replay.py tests/test_scripts.py     # two test files only (sync, then pytest with these arguments)
scripts/check-windows --only smoke --only lock                 # two steps
scripts/check-windows --install NeoAPRS-Setup-0.20.0.exe --snapshot clean       # the install proof of a build
scripts/check-windows --upgrade NeoAPRS-Setup-0.18.2.exe NeoAPRS-Setup-0.20.0.exe --snapshot clean       # the upgrade proof: a station of 0.18.2 through the update to the build
scripts/check-windows --upgrade NeoAPRS-Setup-0.20.0.exe NeoAPRS-Setup-0.20.1.exe --snapshot clean       # the same from a release that has radios: its station is made with `db radios add`
```

**Virtual COM ports.** `scripts/check-windows-virtualports ZIP` proves on the same machine how NeoAPRS lists and opens the virtual ports a rig shared between programs gives (com0com, hub4com, VSPE). ZIP is com0com's signed release, `com0com-3.0.0.0-i386-and-x64-signed.zip` from <https://sourceforge.net/projects/com0com/files/com0com/3.0.0.0/>, fetched by hand and refused unless its SHA-256 is the one the script pins. The machine is put back to `clean`, gets the tree (`--only sync`), and `scripts/virtualports-probe.py` runs there: first a value written to `HKLM\HARDWARE\DEVICEMAP\SERIALCOMM` alone (listed by name, cannot be opened, removed again); then com0com, installed silently only when Windows calls its signature valid (the signer is added to the machine's trusted publishers, nothing else is changed), with one pair in the Ports class and one in com0com's own class, which pyserial does not list: all four offered, a KISS frame through each pair, a port another process holds, DTR and RTS across. At the end the machine is powered off and put back to `clean`. Run it through the machine's runner, `work/vmtest/winvm --hold scripts/check-windows-virtualports ZIP`; it is never part of the normal run.

### Clean installs in Docker

`scripts/check-installs` tries what a user does with the files of a release, before a tag, in containers that have nothing of NeoAPRS: the wheel in a fresh environment and the AppImage in the image of `scripts/check-in-container` (the runner's Ubuntu, 26.04), then the AppImage's window in a container of each desktop system (Debian 12 and 13, Ubuntu 22.04, 24.04 and 26.04, Fedora; each as it comes and, for KDE, with what the manual names; with a tray host and no WebKitGTK the tray and the browser, with neither the browser alone), the .deb installed with apt in a clean Debian 12 and a clean Ubuntu 24.04, the older LTS as the release's arm64 `deb` job has it, pinned by its digest (with the release's checks of the package, Mercury and its libraries, a service install, an install over itself and the removal), and the upgrade. The files are built here by the scripts the release workflow runs (`uv build --wheel`, `scripts/build-mercury --tar`, `scripts/build-deb`, `scripts/build-gi --docker`, `scripts/build-appimage`) and mounted read-only; no container has a device or a port.

The upgrade starts from the last release, a .deb that is fetched once into the build cache and used only when its SHA-256 is the one pinned in `packaging/ci/old-release.json`, and is tried on Debian 12 and 13 and Ubuntu 22.04 and 24.04, a container and a log each. After a release `scripts/check-installs --pin VERSION` fetches that release's two .deb files (amd64, arm64) and its `SHA256SUMS` and writes the pin once they agree; until then the check fails, since one that could not run is not a pass. The old daemon is started with a fake TNC for the FM radio and the Dummy HF radio, is given a call, hears stations and sends a message; this build is installed over it with apt, and its daemon must say it is this version and have the stations, the message and the settings; every file of this build's package must be the one installed (a build of the same version number is installed over with `--reinstall`), and the database must be of this build's version with both radios. `scripts/check-installs --update-from SOURCE` runs the upgrade alone from another start: a .deb file, or a commit of this repository, whose .deb is built here without Mercury from `git archive` of it (in `build/installs/update-from/`, used again by the next run): `--update-from 56a362a4` is the build before the round of the radios. `--deb FILE` runs the upgrade alone to a .deb built elsewhere, of either architecture, and builds nothing: the release workflow's `deb` job runs it on each of its runners with the package it made. arm64 (but in that job), macOS and Windows are not tried here.

```bash
scripts/check-installs                      # every check
scripts/check-installs --only upgrade       # one
scripts/check-installs --only appimage      # the AppImage, then its window on each desktop
scripts/check-installs --update-from REV    # the upgrade alone, from a commit (built here) or a .deb file
scripts/check-installs --deb FILE           # the upgrade alone, to this .deb (the release's deb job)
scripts/check-installs --pin 0.18.2         # after a release, with the network
```

### Local and CI

`.github/workflows/ci.yml` runs on every push to `master` and to a `ci/**` branch, and on every pull request. On Linux its steps are stages of `scripts/check` (`scripts/check --stage NAME`), so that what runs there cannot differ from what is run before a push or in the container; Windows has no bash script and runs the commands themselves.

| job | where | what |
|---|---|---|
| `python` | Linux and Windows, Python 3.13 | `uv sync --frozen --extra app --extra ble`; on Linux the stages `lock`, `ruff`, `mypy` (both systems, the test files too), `architecture` and `pytest`; on Windows `uv lock --check`, `ruff` and `pytest -n auto --dist loadgroup` |
| `smoke` | Linux and Windows | `uv build --wheel`, the wheel installed into a fresh venv, then `scripts/smoke.py --command <venv>/bin/neoaprs` (`Scripts\neoaprs.exe`) |
| `page` | Linux | type check, lint, prettier, knip and the page's tests, the two duplication stages (`scripts/check --stage dup` and `dup-py`), the page's own test (`scripts/check --stage page`), the outside links and the newest releases of the pins (`links`, `level`), and the committed `neoaprs/page/` is what `ui/` builds |
| `sim` | Linux | the pinned Mercury built from source into the venv (`scripts/build-mercury --install`, as the release's `mercury` job builds it, on the runner's own system), (kept between runs under a key of what the build reads: the script, `neoaprs/mercury.py`, `packaging/mercury/` and the runner's image), then `scripts/mercury-sim` to the end ([The simulators](#the-simulators)); about six minutes, of which the build is one; the report and the log are the artifact `mercury-sim`, and the folders of the run (the daemons' logs, Mercury's output) are `mercury-sim-folders` when it failed |
| `browser` | Linux | the group `browser`, Chromium from Playwright's own installer (kept between runs under a key of the Playwright of `uv.lock`) with its system libraries, then `scripts/check --stage browser` |
| `rig` | Linux | the pinned Hamlib's rigctld built from source into the venv (`scripts/build-hamlib --install`, as the release's `hamlib` job builds it; kept between runs under a key of the script, `scripts/buildtool.py`, `neoaprs/hamlib.py` and the runner's image), `rigctld --version` the pinned version, `scripts/gen-rigmodels --check` (`neoaprs/rigmodels.json` is what that program and the pinned source say), then `pytest -m realrig tests/realrig` on Hamlib's Dummy rig; no rigctld is given a device |
| `container` | Linux | a .deb of the tree without the modems and rigctld (`scripts/build-deb --no-mercury --no-direwolf --no-hamlib`), the image of `packaging/container/Dockerfile` built from it, then `scripts/check-container --no-modems` ([The container image](#the-container-image)); nothing is logged in to or pushed |

What only `scripts/check` runs: the `css-unused` check of `ui-lint`, the stage `security` and the stages that run only by name (`sim` and `browser` are also jobs of their name; `audit` is the weekly workflow `audit.yml`). What only CI runs: the Windows halves of `python` and `smoke`. The workflow can also be started by hand
on any branch (Actions, ci, *Run workflow*, or `gh workflow run ci.yml --ref BRANCH`).

What only makes sense on a POSIX system is marked `posix_only` (`tests/support/ptyline.py`) and skipped on Windows: pseudo-terminals and device files, `/proc`,
file modes, shell scripts and the stand-ins that are shell scripts (the fake `systemctl`), the checks of the repository itself (documents,
scripts, the unit files) and the ones that need `git` and `bash`. Everything else runs on both systems; `tests/README.md` has the details.

The daemon, when a test starts it as a process, is stopped on Windows with Ctrl+Break in a process group of its own (`tests/support/proc.py`): `terminate()` there is a kill.

`NEOAPRS_TEST_WORKERS` and `NEOAPRS_TEST_WORKERS_MAX` set how many tests the `pytest` stage runs side by side (the cores, at most 12: the ports of the Mercury tests are laid out for twelve workers); 0 runs them
one after the other, and the stages of `scripts/check` too, which is what to do to read the output of one failing test in order. `NEOAPRS_PYTHON` is the Python the gate runs, else the one of `.venv`. The stage
`smoke` sets `NEOAPRS_NO_DEVICES=1` and `NEOAPRS_UPDATE_CHECK=0` for the daemon it starts, and `NEOAPRS_CHECK_STAGES` is for the tests of the runner only (in a tree it stops the script). The table "Environment variables" of `CONVENTIONS.md`
lists every variable.

### Coverage

`scripts/coverage` runs the Python suite under coverage.py, side by side like the `pytest` stage, and prints the table of every module of `neoaprs/` (lines, branches, the missing line numbers) and the total.
The rules are `[tool.coverage]` in `pyproject.toml`: branches count, and the daemons and commands that tests start as processes are measured too (`patch = subprocess`). `scripts/coverage -- tests/test_db.py` runs only
the tests after the `--`; `scripts/coverage --ui` is the page's vitest coverage (`src/lib`, `composables`, `components`, `help`, `protocol`, `App.vue`, `AccessGate.vue`, `main.ts`). It is slower than the tests
alone, so it is not a stage of `scripts/check`; nothing is excluded, and there is no floor yet.

### Planted faults

Coverage says a line ran, not that a test would notice it wrong. `scripts/mutants kiss` has mutmut plant every small fault it
can in `neoaprs/kiss.py` (a flipped comparison, a constant changed, a call left out), one at a time, in a copy of the tree under
`build/mutants/`, and runs the module's short list of tests from `scripts/mutants.toml` against each: the score is the share of
faults the tests caught, and the survivors are listed by name. `--show` prints the change of each survivor. A run on one module
takes seconds to a minute and the whole table some minutes, but it is no stage of the gate. The workflow `mutants.yml` runs every
group of the table each night (one group or all by hand), prints the change of every survivor and fails when a module's score
falls below its floor. The floor is the score recorded in the table (`--record` writes the scores of a run); it is raised when
tests are added and never lowered without a reason in the commit. The target for every module of the table is 90 %. A survivor
gets a test of the behaviour it would break; a refusal's English is held to the page's sentence by `tests/support/english.py`. A
line all of whose faults change nothing anyone can observe (a default never read, a symmetric swap, a bound no input reaches)
ends in `# pragma: no mutate`, and mutmut plants nothing there.

### Flakes, order and time

A red run is never just run again: the test that failed is mended, or quarantined with a reason and a date, and the flake gets its
row in [`docs/flakes.md`](flakes.md), which also has the forms that make a test flaky and the right ones; `tests/test_flake_rules.py`
refuses those it can tell from the source. The stage `pytest` runs the suite in an order of its own each time (pytest-randomly): the
seed is printed at the start and at the end, and `NEOAPRS_TEST_SEED=N scripts/check --stage pytest` (or `pytest -p randomly
--randomly-seed=N`) runs that order again. It prints the 30 slowest tests and fails when the tests took longer in sum than
`NEOAPRS_TEST_BUDGET_SEC` (the budget measured on the project's machine, in the script; not on CI), or when a test over 5 s carries
neither `@pytest.mark.slow("why")` nor `@pytest.mark.nightly("why")`: a test over 2 s says why it is slow, or goes to the nightly
set, which the gate and CI leave out and `nightly.yml` runs each night on both systems (`tests/README.md`, "Time").

### The soak

`tests/test_soak.py` (nightly, Linux) runs one station for seven simulated days on the test's clock, in about seven minutes:
six Dummy radios (two of each kind), the digipeater, the gateway to a fake APRS-IS that sends four lines a minute (a hundred
stations that stay and twenty new ones a day, a message to us every three hours), a GPS, the aircraft layer, the satellites, the
HF tests board, the chat and the update check against stand-ins, a message of ours every hour that its Dummy world acks and
answers, our bulletin each day, a page connected all week and one that comes and goes each hour. The controller's rounds (the
care of the database every six hours, the recount) wait on the same clock; packets and stations are kept a day instead of
seven and a station's track holds five places instead of fifty, so that the pruned tables and the tracks are level after the
warm-up (a track of fifty fills for over a week on this station, bounded but slow). Each simulated hour `tests/support/soak.py` records the resident
memory, the forty most numerous types of object, the open files and sockets, the threads and tasks, the database's size, the rows
of each table and the age of the oldest row of each pruned one, and the log's lines by level with the text of each WARNING and
ERROR; `NEOAPRS_SOAK_RECORD` names the file (the nightly workflow keeps it as the artefact `soak-hours`). It fails when a
measure's least-squares line over the last five days rises more than its margin (`MARGINS` in `tests/support/soak.py`: some two and a half
times the most that three runs here rose, which was 13 MB of memory, 2.9 MB of the file and 2,551 objects of one type), when a WARNING comes more often than its rule in `RULES` (each with its reason), on any ERROR, and when a pruned table
holds a row older than what is kept and one prune more. `tests/test_soak_judges.py` (in the gate, under a second) proves each
judge with a planted fault of its kind on a week made in a moment: a list that grows by one per packet, a file left open each
hour, a task never awaited, a table never pruned, a warning each minute, an error. `NEOAPRS_SOAK_DAYS=1` is a short try that
judges only the warnings, the errors and the tables, and `NEOAPRS_SOAK_PLANT=packets` plants a leak in the real daemon (every
packet heard kept). Run it with `NEOAPRS_TEST_LIMIT_SEC=2400 pytest -m nightly -p no:logging -o faulthandler_timeout=0
tests/test_soak.py`: pytest's capture of the log would keep every line of the week, and its stack dump after two minutes once
ended the run with a segmentation fault.

### Every release's database

`tests/fixtures/releases/` holds a small database made by each release's own code, and two large ones (50,000 packets) of
0.18.2 and 0.28.0, compressed with xz (a database is mostly empty pages: 55 files of 6 to 9 KB, the large ones 0.7 MB each);
`manifest.json` says for each what was put in and the file's SHA-256. `scripts/make-release-db TAG` makes one: `git archive` of
the tag into `build/release-db/`, that tag's own locked environment (kept in `$NEOAPRS_BUILD_CACHE/release-db/`, under a second
each from uv's cache), and `scripts/release-db-fill.py` run there, which builds the daemon as that release's tests build it
(`tests/support/env.py`), changes settings from their defaults, adds a Mercury and a Packet radio where the release has radios,
plays a capture of the air with a weather station, a status and an object, takes in a message and a bulletin, sends messages that
end acked, sent and waiting, and posts a bulletin and an object of ours. `--all` makes every tag the manifest lacks, `--large TAG`
the large one. `tests/test_release_databases.py` (in the gate, a few seconds) opens each with today's code, which migrates it,
and finds every setting (but the three that migration 12 takes away for good), radio, station, packet, message with its state and
attempts, and bulletin as the manifest says; it opens the large ones within their time, refuses a file of a newer schema without
touching it, and fails when a release before this version has no database.

### The browser suite

The page's own tests run in happy-dom, which lays nothing out. `tests/browser/` drives Chromium (Playwright, the
group `browser` of `pyproject.toml`) on the built page `neoaprs/page/` of a daemon started by `scripts/demo-daemon`
(`--any-port --traffic --satellites`) on a folder of its own: a call, a place, the three Dummy radios, the made-up
aircraft, ships and satellites. Nothing opens a device or reaches a server but this computer's.

```
scripts/check --stage browser                                   # the whole suite, as CI's job `browser`
NEOAPRS_BROWSER=1 .venv/bin/pytest tests/browser -k "de and 390"  # a part (after uv sync --inexact --group browser)
```

It is collected only with `NEOAPRS_BROWSER=1`. Chromium is the build the pinned Playwright wants, else the newest
one installed under Playwright's folder of browsers (`~/.cache/ms-playwright`, or `PLAYWRIGHT_BROWSERS_PATH`); with
none every test skips and says so. The suite never downloads a browser: `uv run playwright install chromium` does,
asked for.

What it holds the page to:

- `test_every_screen.py`: every tab at 390 and 1280 px in all nine languages, light, then with every (i) that opens
  in place and every disclosure open; the map in both themes and the settings in the dark. Element by element
  (`tests/browser/page.js`, `NeoChecks`): no box past the screen or past the box that clips it; no text cut (wider
  than its box where the box hides the rest, or drawn outside its box); no select narrower than an entry it offers;
  no two siblings in the flow over each other; no text at the very side of the box that shows its edge; every (i)
  named by `aria-label` and without a `title`; no two elements with one id; no daemon code, catalogue id, address,
  port or path shown; in a language other than English no English word of the catalogue that the language's
  catalogue lacks. Every test fails for a console error, an uncaught error or a failed request of the page.
- `test_nothing_moves.py`: every tick and every choice of Settings, My station, Objects, Nearby and Bulletins, each
  way and back, in English and the two languages whose catalogues have the most letters (`drive.LONGEST`), at both widths: no box
  that was there moves or changes its size, but the groups round the control as rows come or go. A control that
  shows or hides the rest of its group by design (`rules.REVEALS`) may lay out its own group anew and move
  what is under the group up or down, never sideways; those controls are tried last in their tab, so that what they
  start (a radio that starts again) is not taken for the next control's doing.
- `test_typed_text.py`: words typed in every field of the forms stay in their field through another tab and back,
  the page hidden and shown, and the connection lost and found again; a conversation's words stay its own through
  another conversation and Write.
- `test_axe.py`: axe-core's serious and critical findings on every tab at both widths, the map and the dark
  settings too.
- `test_map.py`: each layer of the Layers box ticks on and off (this browser keeps the tick, the map draws it) with
  nothing in the box moving; an aircraft glides (it moves at four steps of its motion in five, not only at its reports); an open aircraft's
  card and its trail outlive a hidden tab; two satellite cards stay inside the map and hold together; on a phone (390x844 and
  360x740) a ship's card and five satellites' cards stand in the sheet, the newest on top, each cross reachable, the map
  above, and nothing in the sheet moves while the ship's age counts.

A hidden tab is simulated (the page is told so, as the browser would tell it; a headless browser has no window to
hide, so its timers are not slowed), and a lost connection is the page's socket closed under it: the suite says so
where it does either.

To add a screen: a tab joins `drive.TABS` and is then walked by every check; a state that needs a setting gets it
from `Demo(settings=...)` before the daemon starts; something to open (a card, a dialog) is opened in a test of its
own that then runs `findings` of `test_every_screen.py` on the page, as the satellite cards' test does. Wait for the
thing itself (`page.wait_for_function`, `drive.settle`), never for a time.

The lists of what is accepted are in `tests/browser/rules.py`, each entry with its reason, and they stay short:
`ELLIPSIS` (text cut with an ellipsis by design: words of a station or of the operator of any length), `SELECTS`
(selects that may be narrower than an entry they do not show, never than the one they show), `SELECTS_CUT` and
`CUT` (known faults: a select or words cut), `REVEALS`, `RESHAPES`, `KNOWN_MOVES`, `NOT_TRIED`, `QUIET` (the demo's own 404 of
the base map), `NAMES` and `MAY_SHOW` (words that look like a code or an address but are a name the operator knows,
or a field where they type one), and `AXE`. An entry
is added only for what is meant so, or for a fault that is known and waits for a decision, which the entry names;
a fault found is otherwise mended, and the entry goes when it is.

### The smoke test

`scripts/smoke.py` is the check an installer or a package must pass. The stage `smoke` of `scripts/check` and the CI job `smoke` run it against the wheel, installed into a fresh environment.

1. It starts a fake KISS TNC on a free TCP port (it plays `tests/fixtures/kiss/thd7-2026-10-21.bin`).
2. It starts the daemon on a temporary data folder with `--port socket://127.0.0.1:PORT --web-port 0`, and reads the page's port from the log line `web page at`.
3. It fetches `/` (200, `<div id="app"`, the Content-Security-Policy header) and the first script under `/assets/`.
4. It opens `/ws` and waits for the TNC to be `connected` and for a packet.
5. It stops the daemon (SIGTERM; Ctrl+Break on Windows) and checks exit code 0, `NeoAPRS ended` as the last line of the log, and `PRAGMA integrity_check` on the database.

Run it against a clone with `.venv/bin/python scripts/smoke.py`, or against an installed command with `--command PATH` (and the Python that has NeoAPRS
installed: it uses Tornado's WebSocket client). It prints what it checks and exits 0, or says the first thing that was wrong with the end of the daemon's log
and exits 1.

### Staying level

Three parts keep every library and pinned tool at its newest release, and each does one thing:

- **The stage `level` says that we are behind.** It runs in every gate, so in CI on every push and in `scripts/release` before a release is committed, and fails once a release after ours has been out for more than 14 days. A version that cannot be taken yet (a plugin that is not ready for a new major, a peer dependency) goes into `scripts/level-allowed.txt` with its reason and the date on which it is asked about again.
- **Dependabot proposes the change.** `.github/dependabot.yml` has the three ecosystems, each on Monday: `uv` (`pyproject.toml` and `uv.lock`), `npm` (`ui/`) and the GitHub actions (pinned by commit, the release in the comment beside it). The minor and patch steps of an ecosystem come as one pull request; a major step comes as a pull request of its own. Nothing is merged automatically. The pins of `scripts/security-tools`, the build scripts and uv in the workflows are not Dependabot's: `level` names them, and they are moved by hand with their digests.
- **The tests prove it.** A Dependabot pull request runs `ci.yml` like any other; a step of the page's build tools also rebuilds `neoaprs/page/` (`scripts/build-page`) in the same commit, which the job `page` holds. The desktop app's libraries are proven by `release.yml` on a branch (`gh workflow run release.yml --ref BRANCH`), which builds every platform.

## The wire

The page and the daemon talk by JSON over one WebSocket: commands from the page, messages from the daemon, topics that are kept in step.
[`PROTOCOL.md`](../PROTOCOL.md) is the reference. It is generated, with everything else that describes the wire, from the pydantic models of `neoaprs/web/`
(`neoaprs/web/protocol.py` lists them) by `scripts/gen-protocol.py`.

| generated file | what it is |
|---|---|
| `PROTOCOL.md` | the reference: the prose, then the commands and the messages from the models' docstrings and field descriptions |
| `ui/src/protocol/schema.json` | the JSON Schema of the `Command` and `Message` unions and of the value of each topic |
| `ui/src/protocol/protocol.ts` | the TypeScript types made from it (no node, no json-schema-to-typescript) |
| `ui/src/protocol/lists.ts` | the lists the daemon owns and the page shows (the settings' keys, the TNC profiles, the symbol names) and `LIMITS` |
| `ui/src/protocol/errors.json` | the refusals of the daemon that carry a code: for each code the values it passes and the English sentence it writes, found in the source by `scripts/errorcodes.py`; the page's catalogue is held to it by `ui/src/i18n/errors.test.ts` |
| `ui/src/i18n/en/symbols.ts` | the names of the APRS symbols as messages of the English catalogue (`symbol.primary.3e`: the table and the code in hex), written from `SYMBOL_NAMES` of the daemon; `lib/symbols.ts` `symbolText` says one |
| `ui/src/protocol/vectors.json` | conformance vectors for the rules that are code |

Run `.venv/bin/python scripts/gen-protocol.py` after a change to a wire model, a limit or a list; `--check` writes nothing and exits 1 when a file is out of
date, which `tests/test_protocol.py` does inside pytest. `npm run protocol` in `ui/` runs it with `uv run`. The lists are one item to a line, so two edits to
them seldom conflict; after a merge, regenerate rather than resolve by hand.

- **`LIMITS`** is every number the page checks a value against: the ranges of the settings, the lengths of a comment, a message and a status, the minimum
  interval, the object and bulletin limits. It is written from the daemon's own constants (`neoaprs/config.py`, `neoaprs/policy.py`, `neoaprs/ownobject.py`,
  `neoaprs/ownbulletin.py` ...). The page types none of them again.
- **`vectors.json`** holds the rules that are code and not numbers: whether this is a call, the PHG text of this antenna, the beacon these settings make, the
  object and bulletin text rules. Python makes it, and `tests/test_vectors.py` and `ui/src/protocol/vectors.test.ts` hold the daemon and the page to it (the page to the rules
  it has of its own: the PHG text and the beacon are the daemon's alone), and a drift is a test failure.
- **Errors.** An `error` message carries `cmd` (the command it answers; empty for a frame that was no command), `key` (the setting it is about, or null), `code`
  (a stable word such as `setting.range`, `call.ssid` or `message.too_long`; `failed` for one the operator can do nothing about), `params` (the values the sentence is made of,
  by name; `why`, the code of the reason, for a refusal that passes another's on, such as `status.not_sent`) and `text` (the English sentence, for the log). The page goes by
  `cmd`, `key` and `code`, never by the words of `text`, and says a code it has no sentence for with the plain words of `error.failed`. `neoaprs/coded.py` has `CodedError` and
  `Reason` (a why with its code, passed on as a string until it becomes a refusal), and `neoaprs/config.py` a `SettingError` that adds the key.
- **No sentence of the daemon's.** A reason, a note or a state's why goes on the wire as a code (a `Literal`: `GpsState.reason`, `IgateState.reason`, `HttpsState.reason`,
  `MapState.problem`, `UpdateResultMsg.reason`, `AlertResultMsg.outcome`, `DecodedUndecoded.code`) with the values of its sentence, never as English; the log keeps the
  sentence. `tests/test_wire_words.py` fails for a text field of the wire that is not one that may travel, and `ui/src/i18n/codes.test.ts` for a code without words in every language.
- **Directed queries.** `query` (`call`, `kind`: `position`, `status`, `heard` or `trace`) sends `?APRSP`, `?APRSS`, `?APRSD` or `?APRST` to a station as a message through `Asking.ask` (`neoaprs/services/asking.py`): the normal path of
  a message (the interlock, the radio's state, the pacing, the station's path), but once, with no message id and one attempt, so that no ack is waited for and none is retried (the specification's queries are not
  numbered); the row is kept as `unconfirmed`, an `out` message with no `msg_id` whose text is one of the four, which the page shows as a note and not a bubble. One query of a kind to a station in 60 seconds
  (`QUERY_EVERY_SEC`), else `query.too_soon` with `call` and `seconds`; a call that is not in the station book is `station.unknown`, one that takes no messages (an object, an item, ourselves, a station whose
  position says it takes none) `query.not_capable`. The answers are the packets and messages the stations send, which the daemon treats as it treats any.
- **Asking QRU.** `qru_ask` (`text`) sends one message to `QRU` through `QruAsk.ask` (`neoaprs/services/qruask.py`): no id, not kept, once, RFONLY after the path of messages; the refusals are `transmit.off` and the interlock's, the radio's reason, and
  `qru.too_soon` with `seconds`. What the servers answer is in the topic `qru` (with how many objects of each answer arrived); the answers are not messages.
- **A radio** is its row of the topic `radios`: a search is its problem `radio.searching` and `lines` the latest 100 as `{at, text}`; the page parses no sentence for either.
- **The rows** of `stations`, `packets` and the other topics are built from the domain objects through their models (`neoaprs/web/*wire.py`), so a field is
  added to the model and the object only. A golden-file test (`tests/test_wire_rows.py`) holds the JSON of every row kind.
- **Validation.** `NEOAPRS_VALIDATE_OUT=1` checks every message the daemon sends to a page against the `Message` union (and the `state` and `patch` of a topic
  against the type of its value). A mismatch is logged once for each message type, and with `NEOAPRS_VALIDATE_RAISE=1` it raises. `tests/conftest.py` sets both;
  `NEOAPRS_VALIDATE_OUT=0 pytest` runs the tests the way production runs.

## The page

The source is `ui/`: Vue 3, TypeScript strict, Vite, vitest, eslint (no warnings), prettier, knip and jscpd, versions pinned in `ui/package.json` and
`ui/package-lock.json`. `cd ui && npm run dev` serves the source with hot reload on port 5173 and proxies `/ws`, `/basemap.pmtiles` and `/basemap-world.pmtiles`
to a daemon on port 7303.

- `ui/src/lib` is logic without Vue: the socket client `hub.ts`, the symbol sprites, the sorting of the table, the map style, the field checks (`fieldcheck.ts`, driven by `LIMITS`).
- `ui/src/composables` is state and behaviour. `useDaemon` holds the topics as reactive maps, reconnects with a backoff and shows "Daemon offline" in the
  footer. `useDaemonContext` is the one typed context that `App.vue` provides and the panes inject, so the panes take no chain of props. `usePanel`,
  `useSelection`, `useMessagesView`, `useEmail`, `useBulletins`, `useOwnObjects` and `useAppShell` run the panel, the station picked, and the tabs.
- `ui/src/components` has the single-file components, none over 400 lines at 120 columns. They take props and emit events.
- `ui/src/help/` has the small pictures that an (i) note can show under its text (`InfoTip` takes one by name, `help/names.ts`): each is inline SVG 280 by 150 in the colours of the page
  (`styles/helppictures.css`, so that it follows light and dark), its symbols are cut from the map's own sheets, and it has no words in it but calls and codes; its
  description for a screen reader is `help.picture.<name>` in the catalogues. A tab says what it is for in an (i) bar at its top (`TabHelp`).
- `ui/src/styles/` has the CSS by area, imported in order from `main.ts`; `scripts/css-unused.py` (in the stage `ui-lint`) fails for a rule of a class that no
  source file writes. The classes the page builds at run time (`hop-${kind}`, ...) are in its `PREFIXES`, with the file that builds each.
- The tests of `App.vue` are split by tab and area (`ui/src/App.<area>.test.ts`), with a shared harness in `ui/src/test/app.ts`.
- Every type of the wire comes from `ui/src/protocol/`: there is no hand-written copy of a row.
- **The layout** is chosen from the size of the window by `lib/layout.ts` and `composables/useViewport.ts`. The root of the page carries `size-phone`,
  `size-tablet` or `size-desktop`, and the stylesheets go by that class and not by media queries of their own, so that the script and the style never disagree.
  The sizes themselves are in [the manual](manual/page.md#a-phone-a-tablet-and-a-desktop). The page is the height of the window (`100dvh`), keeps clear of the notch and the home bar (`viewport-fit=cover`, `env(safe-area-inset-*)`), gives a touch screen (`pointer: coarse`) controls of at least 40 px and fields of 16 px, and the installed app (`display: standalone`) uses the same layout.

**How it is built.** `scripts/build-page` does `vue-tsc` and `vite build` into a temporary folder and renames it to `neoaprs/page/`, so a test never sees half a
page (`NEOAPRS_OUT` says where Vite writes). `neoaprs/page/` is committed, so the machine that runs NeoAPRS needs no node. `npm ci` runs only when
`ui/node_modules` is not what the lockfile says (`scripts/node-modules-current.mjs` answers that), never through a symlink; `--clean` forces it.

Beside the page `neoaprs/page/` has the manifest and the icons (`ui/public/manifest.webmanifest`, `ui/public/icons/`, made from `site/favicon.svg`) and the
service worker `sw.js`. `vite.config.ts` writes it from `ui/sw/sw.js` once the rest is written, with the build of the page in it (a hash of every other file, which names its two caches): a changed page is a changed worker, and a new version of NeoAPRS that changed nothing in `ui/` is not. The daemon serves them with
`Cache-Control: no-cache`, the manifest as `application/manifest+json`. The worker keeps the hashed files under `assets/`; the shell, the manifest, the icons,
the symbol sheets and the glyph files are asked of the daemon every time and a kept copy is shown only when the daemon cannot be reached; the socket, the login,
the base map and every request that is not a GET are never touched.

**The gates.** The stages `ui-types`, `ui-lint`, `ui-tests`, `ui-build`, `page` and `dup` hold the page. `page` fails (`tests/test_page_build.py`) when
`neoaprs/page/` is not what `ui/` builds, so a change to `ui/` is not done until `scripts/build-page` has run and `neoaprs/page/` is committed with it. The same
test holds the page to the Content-Security-Policy of `neoaprs/web/headers.py`: no inline script, no eval, and MapLibre's worker is a file of
`neoaprs/page/assets`, because it would make one from a blob otherwise, which the policy forbids.

**The browsers.** The page is built for Chrome and Edge 87, Firefox 78 and Safari 14 or newer: `build.target` in `ui/vite.config.ts`
is `es2020, edge88, firefox78, chrome87, safari14`. The desktop app's window is well inside it: WebKitGTK on Linux is 2.40 or newer (what pywebview needs), WKWebView on
macOS 14 is Safari 17's engine, and WebView2 on Windows follows Edge. `tests/test_page_browsers.py` holds the three together.

**The assets.** The symbol sheets are in `ui/public/symbols/` (three sprite sheets, 48 px a symbol), with `SOURCE.txt` and `COPYRIGHT.txt` beside them;
`src/lib/symbols.ts` is the one file that knows their layout. The glyph files for the map labels are in `ui/public/fonts/` with `OFL.txt`. The credits shown in
the map's (i) are in [the manual](manual/page.md#credits).

**The fonts.** The page writes in its own fonts, Atkinson Hyperlegible Next and Atkinson Hyperlegible Mono (SIL OFL 1.1), so it looks the same on every system:
`ui/src/assets/fonts/` has the two WOFF2 files, cut to the Latin letters and signs the page and the languages use with the weight axis kept, and their `OFL.txt`,
which the build writes beside them into `assets/`. `scripts/make-fonts` makes them, and the site's copies in `site/fonts/`: it fetches the upstream fonts at the
commits pinned in it, with their SHA-256, into the build cache (`NEOAPRS_BUILD_CACHE`, else `~/.cache/neoaprs-build`) and cuts them with fonttools and brotli at
the versions of the lock (the dev group); the output is the same bytes on every run. Run it after a new character on the page (`--check` names one neither font
has; a symbol they lack on purpose goes in its `SYSTEM_GLYPHS`, and comes from the system's font through the stacks of `ui/src/styles/tokens.css`), then
`scripts/build-page`. `ui/index.html` preloads both files, so the service worker keeps them from its install on, and the page is mounted once they are there
(`ui/src/lib/fontwait.ts`): fonts that take longer than the block period of `font-display: block` are not used by that page, which shows the system's fonts
instead, so no text changes its font once shown. Japanese is the system's (`Hiragino Sans`, `Yu Gothic UI`, `Meiryo`, `Noto Sans CJK JP`), as are the glyph
files of the map's labels above.

## Translations

The words of the page are in a catalogue, so that a language is a file and not a hunt through the components. Only the page is translated: the manual, the README, the log, the command line, the desktop app's menus, `ui/index.html` (its
`lang` stays `en`; the page sets `<html lang>` at run time) and the page the daemon serves when none is built stay English.

- **The layer** is `ui/src/i18n/`, a small one of our own on `Intl` (no dependency: the needs are plurals, values, numbers and a language that can be switched). `index.ts` has `t(id, values)`, the reactive `locale`, `setLocale`,
  `formatNumber(n, decimals)` and `weekdayShort(date)`; `en/` is the English catalogue by area, `en.ts` joins them (the type of every id comes from it), `locales.ts` lists the languages, `message.ts` reads a message,
  `pseudo.ts` is the pseudo-locale and `errortext.ts` says the daemon's refusals. `t` reads `locale`, so whatever shows its result is drawn again when the language changes; a text kept in a module constant stays in the
  language it was made in, so a function makes the text when it is asked for.
- **An id** is `area.thing.detail` in lower case (`pill.radio_waiting`, `error.setting.range`); the area is the part of the page, not the file. A message is a string with `{value}`s; a plural `{ one: "{n} message", other:
  "{n} messages" }`, chosen by the value `n` and the plural rules of the language (a language with more forms has them, `"=0"` is an exact number); or a choice by the text of a value `{ select: "kind", object: "...",
  other: "..." }`. `{{` and `}}` are a literal brace. A number is given as a number and is written with the language's decimal point and no thousands separator; one with a fixed number of decimals goes through
  `formatNumber` first. A message is a whole sentence with its values: never two messages put together (word order and agreement differ), never `n === 1` in the code, never a unit or a word taken from the middle of a sentence.
  The units of measure (km, MB, hPa) and the compass letters are written in the code. The daemon sends no sentence for the page to show: the summary of a packet is made of its decoded facts (`lib/packetview.ts`), the reason a packet could not be read, the shape and colour of an area and the kind of another packet are codes the catalogue has words for; a route (`direct`, `via A → B`) is taken apart and worded by `routeWords` in `lib/routes.ts`.
- **A new text**: write the English in the file of its area in `ui/src/i18n/en/` (a new area is a file and a line in `en.ts`) and use `t("id")` in the template (`{{ t("header.no_call") }}`, `:title="t('...')"`). A function of
  `lib/` that makes a sentence calls `t` itself, so the component stays a view. `ids.test.ts` fails for an id that is asked for and is not there, and for one that nobody asks for.
- **The daemon's refusals** carry `cmd`, `key`, `code` and `params` besides the English `text`. `errortext.ts` says a refusal from the catalogue (`error.<code>`, the values from `params`, and the sentence of `error.<why>` as its
  `{reason}`) when it has the code, and with the plain words of `error.failed` when it has not (a code without a sentence of a newer or older daemon); the page never shows the daemon's `text` and never decides by its words. The codes and their sentences are found in the daemon's source by `scripts/errorcodes.py` and written
  to `ui/src/protocol/errors.json` by `scripts/gen-protocol.py`; `ui/src/i18n/errors.test.ts` fails for a code that has no sentence on the page and for a sentence that does not read as the daemon's. A sentence that lists
  something (the settings, the TNC profiles, the characters a message may not have) takes the list from `lists.ts`.
- **A language**: a file `ui/src/i18n/xx.ts` with `export const xx: Catalogue = { ... }` (the type is made from `en.ts`, so a missing or an unknown id does not compile; copy the English and translate; a catalogue over the 400 lines the linter allows a file is split like `en/`: `xx/area.ts` for each area, typed `Record<keyof typeof source, Message>` from the English one, and `xx.ts` joins them; `es`, `fi`, `it`, `ja`, `nl` and `pt-BR` are made so), and in `locales.ts` its
  import and one line `{ code: "xx", name: "Its own name", messages: xx }`. `catalogues.test.ts` holds it to the same ids, the same `{values}` in each message and the plural forms of its language; a text not translated yet is the English (in the language's typography: the Italian apostrophe), and `ui/src/i18n/untranslated.json` lists its id under the language, which the test holds both ways (a listed text that is no longer the English, and a refusal in English that is not listed, fail) and the translators work from; `english.test.ts` fails, with the id, for English left inside a translated text (two English words, or a name beside an English word: "RX only"), and its short allow-list gives the reason of each text rightly so; at run time a message it lacks
  falls back to English. The language is chosen in the Settings tab ("Language", kept in this browser like the other choices of the page); until then it is the first of the browser's languages (`navigator.languages`: `de-AT`
  is `de`, `pt` is `pt-BR`) that the page has, else English.
- **The guard rails.** The tests read English: `src/test/setup.ts` pins it. `literals.test.ts` fails for a word written into a template (a text node, `title`, `placeholder`, `aria-label`, `label`, `alt`, and a string of an
  interpolation or a bound attribute that reads as text); the brand and the units are allowed (`src/test/literals.ts`). A component that is not converted yet is in `ui/src/i18n/unconverted.json` with the number of literals it
  has, a ratchet that only goes down: whoever converts a component takes it out (`I18N_UPDATE=1 npx vitest run src/i18n/literals.test.ts` writes the file from what is found, `I18N_REPORT=1` lists every literal with its line).
  `App.pseudo.test.ts` draws every tab in the pseudo-locale `en-XA` (every message accented, a third longer and in `[!! ... !!]`; it is offered in the Settings tab in development and is not in the built page) and fails for a
  text that is the English of a message of the catalogue; the words of a component that is not converted yet and are the same as a message that is are in its `STILL_ENGLISH` until then.
- **Known limit: the map's labels.** The glyph files of the map (`ui/public/fonts/NotoSans-*`) cover three ranges of Noto Sans (0-255, 256-511, 1024-1279): Latin and Cyrillic. A station name in Japanese, Greek or Arabic is
  not drawn on the map, whatever the language of the page. Fonts for more ranges are a separate decision.

## Scripts

| script | what it is for |
|---|---|
| `scripts/check` | the one gate ([The gate](#the-gate)): the stages of the default list, most of them at once, with a line for each in the order of the list; `--serial` one after the other, stopping at the first failure; `--stage NAME`, `--list` |
| `scripts/check-installs` | the clean installs of a release in Docker: the wheel in a fresh environment, the .deb with apt in `debian:bookworm-slim` and `ubuntu:24.04` as the release's job `deb` does it, the AppImage on a computer with no NeoAPRS and its window on each desktop system, and an upgrade (the last release of `packaging/ci/old-release.json` installed and started with both radios, a station and a message, this build installed over it, `scripts/install-probe.py`); `--only NAME`, `--no-mercury`, `--pin VERSION` pins the old release by its SHA-256; `--update-from SOURCE` the upgrade alone from a .deb file or a commit built here ([Clean installs in Docker](#clean-installs-in-docker)) |
| `scripts/check-in-container` | runs the commands of the CI's Linux job (or `--job sim`, or `-- COMMAND...`) in a Docker container that copies GitHub's runner of `packaging/ci/runner.json`, on a copy of the tree as it is on disk; `--starved` is half a runner, `--image-only` builds the image of `packaging/ci/Dockerfile`, `--prune` removes the images of other Dockerfiles ([In a container the size of GitHub's runner](#in-a-container-the-size-of-githubs-runner)) |
| `scripts/check-container` | proves a built container image on this machine's Docker: `IMAGE VERSION [--no-modems]`, the checks of [The container image](#the-container-image); never a stage of `scripts/check` |
| `scripts/shipped-size` | what a download carries ([What is shipped](#what-is-shipped)): a folder's size by group (`--depth N` folders deep) and its 30 largest files, a file's size, and with `--pyi-archive` the Python archive of a program of PyInstaller by top package (`pyi-archive_viewer -l -r`), every module besides with `--modules`; `--absent NAME` fails when NAME is there; into `$GITHUB_STEP_SUMMARY` too when that is set |
| `scripts/check-windows` | runs the CI's two Windows jobs (sync, lock, ruff, `pytest -n auto`, the smoke test of the wheel) on a real Windows in a VirtualBox machine of this computer, over SSH, on a copy of the tree as it is on disk; `--only NAME`, `-- ARGS` for pytest, `--snapshot NAME`; `--install SETUP` the install proof of a build and `--upgrade OLD NEW` the upgrade proof from the release before; never a stage of `scripts/check`, and "not set up" (exit 2) where `NEOAPRS_WINVM` is not set ([On a real Windows](#on-a-real-windows)) |
| `scripts/check-windows-virtualports` | the proof of virtual COM ports on the Windows machine with com0com's signed release, by `scripts/virtualports-probe.py` ([On a real Windows](#on-a-real-windows)) |
| `scripts/virtualports-probe.py` | the half of that proof that runs on Windows: `registry NAME` (a value only in the registry map) and `pairs A B C D` (two com0com pairs) |
| `scripts/runner-facts` | says where GitHub's runner and `packaging/ci/runner.json` part: `--here` this machine's system, `--latest LABEL` a `-latest` label, `--published` GitHub's readme of the image, `--announcements` the announcements not yet read; `--github` for annotations ([In a container the size of GitHub's runner](#in-a-container-the-size-of-githubs-runner)) |
| `scripts/flaky` | the hunt for tests that fail on some runs only (the stage `flaky` of `scripts/check`): 20 runs in the container of `scripts/check-in-container`, four settings (runner or starved, file order or shuffled), four containers at once, a table of what failed |
| `scripts/install-probe.py` | what the upgrade check of `scripts/check-installs` runs inside its container: `seed` gives the old daemon something to keep over its WebSocket, its HF radio among it, `verify` finds all of it in the new one and its version, on the wire each daemon's hello names |
| `scripts/linkcheck.py` | the stage `links` of `scripts/check`: every outside link the page, the manual, the site and the README offer, asked; `--list` prints them and where each is |
| `scripts/links-allowed.txt` | the links the stage `links` never fails on: each line a link and why it is known to refuse a program that asks it while it opens in a browser |
| `scripts/levelcheck.py` | the stage `level` of `scripts/check`: every direct dependency and pinned tool against its newest release on PyPI, npm, nodejs.org or GitHub; fails for one behind for longer than 14 days; `--list` prints the pins and where each is |
| `scripts/level-allowed.txt` | the versions the stage `level` does not count yet: each line a package or tool, the version (or its leading part), the date the entry ends and why it cannot be taken |
| `scripts/security-check` | the security checks that need a program of their own, one line each (the stages `security` and `audit` of `scripts/check`): no file or folder named `.secrets`, or `.secrets` with anything after it, tracked or left unignored; the script itself looks for the access token of the secrets manager in every commit `origin` does not have yet, in the index and in every tracked file (`--all-history`: in every commit there is); gitleaks reads the commits of the branch, their messages and the tracked files that are changed or staged; `php -l` and Psalm's taint reports over `server/`, shellcheck over the shell scripts and zizmor over the workflows (neither reads a settings file: a tracked one is a finding), the last two against `scripts/security-baseline.json` (`--update` writes it and never makes it larger unless `--allow-growth`); `--audit` is osv-scanner over both lock files, `--only NAME` one check ([`docs/security-checks.md`](security-checks.md)) |
| `scripts/security-tools` | fetches the programs of `security-check` (gitleaks, shellcheck, zizmor, osv-scanner, Psalm) from their GitHub releases into the build cache, each pinned by version and SHA-256 in the script; `--list` shows each with its version and whether it is there; nothing is installed on the system |
| `scripts/site-check` | compares the live project page with what is committed (every file the last commit has under `site/`, fetched over https, by SHA-256: not what is edited on the disk) and asks the private places (the stored support files and logs, PHP's settings, the version page's logs, each tracked `.htaccess` and PHP helper of `server/neo/`) whether they answer 403: `scripts/site-check https://neo.oh2gba.eu`, after `server/deploy.sh --site` and now and then; not a stage of the gate; exit 1 for a finding, 2 when it could not ask; a new endpoint under `server/neo/` goes in `PUBLIC_PHP` in the script |
| `server/deploy.sh` | uploads the version page, and with `--site` the project page, to the shared host: only regular files that git tracks, the others of the folders are named and skipped, and a tracked link, submodule or name with a control character stops `--site` and `--list` with exit code 2; `--list` shows the upload without the network |
| `scripts/coverage` | the Python suite under coverage.py with the table of every module and the total (`-- ARGS` for pytest); `--ui` is the page's vitest coverage ([Coverage](#coverage)) |
| `scripts/mutants` | planted faults (mutmut) for the critical modules of `scripts/mutants.toml`, each against its short list of tests: the score of each against its floor, the survivors by name (`--show` their changes); `MODULE...`, `--group N`, `--all`, `--check`, `--record`; needs `uv sync --frozen --group mutants`; not a stage of the gate ([Planted faults](#planted-faults)) |
| `scripts/mutants.toml` | the table of `scripts/mutants`: each critical module's path, its group of the nightly run, its tests and its floor |
| `scripts/worktree-setup` | makes a fresh git worktree ready for `scripts/check`: `uv sync --frozen --all-extras` and a real `ui/node_modules` (`npm ci`, from the cache when it can), no symlinks |
| `scripts/install.sh` | a clone's wrapper of `neoaprs service install --data ./data --linger` (`--remove` is `service remove`): installs the daemon as a user service that starts at boot; the code is `neoaprs/cli/servicesystemd.py` |
| `scripts/doc-arch` | prints, writes (`--write`) or checks (`--check`) the tables of `docs/ARCHITECTURE.md` that are the data of the architecture test |
| `scripts/doc-settings` | prints, writes (`--write`) or checks (`--check`) the table of settings and the list of fixed values in `docs/manual/settings.md`, made from `neoaprs/config.py` and the constants of the program |
| `scripts/dup-check` | the duplication ratchet of the Python half: jscpd (from `ui/node_modules`) over `neoaprs/` and `tests/support/` against `scripts/dup-baseline.json`; `--update` tightens the baseline and never makes it larger |
| `scripts/errorcodes.py` | the part of `gen-protocol.py` that finds the daemon's refusals with a code in its source, each with the values it passes and the English sentence it writes (`ui/src/protocol/errors.json`) |
| `scripts/dup-compare.py` | the decision of `dup-check`: compares a jscpd report with the baseline, clone by the pair of files it joins |
| `scripts/css-unused.py` | the unused-class check of the page's style sheets (`ui/src/styles/*.css`), run by the stage `ui-lint`: lists the classes that a rule names and no `.vue`, `.ts` or `.html` file of `ui/` writes; the classes the page builds at run time (`hop-${kind}`, ...) are in its `PREFIXES`, with the file that builds each |
| `scripts/neoaprs-db` | a clone's wrapper of `neoaprs db` with `--data` set to the clone's `./data` (a `--data` of your own wins) |
| `scripts/make-icon.py` | draws every raster icon from the one drawing of `ui/public/icons/icon.svg`, in one run: the desktop app's `neoaprs/desktop/icon.png` and `icon.ico`, the project page's `site/favicon.ico` and `apple-touch-icon.png`, and the page's `ui/public/favicon.ico` and `ui/public/icons/*.png` (all committed; `scripts/build-page` carries the page's into `neoaprs/page/`); it first checks that the two SVG files are its drawing and writes nothing when they are not; `--out DIR` writes them under another folder; needs Pillow: `uv run --with Pillow scripts/make-icon.py` |
| `scripts/screenshots.py` | takes the screenshots of the README and of the project page with Playwright, on a daemon of its own and a made-up day on the air ([the project page](#the-project-page)); the version beside Check now is hidden in them, so they are retaken when the page changes, not at each release. The station of the shots has three Dummy radios (Packet, Mercury, LoRa), never a type that starts a modem; a run with no `--only` retakes everything it owns and says what it left and why; `--check` needs no browser |
| `scripts/demoscene.py` | the day on the air that `screenshots.py` plays: a KISS TNC on a TCP port of the loopback and a daemon on a clock moved back in time, with stations on the move, weather, messages, email, bulletins and objects, items and bulletins of our own; its radio is reached by its id (radio 1), and each object of ours names its radios |
| `scripts/site-sounds` | makes the clips and waterfall pictures of `site/signals.html` again, into `site/signals/`, after a modem update: in a Docker container with no device and no network (`--network none`), the pinned Mercury and Direwolf built from the archives of `~/.cache/neoaprs-build` by `build-mercury` and `build-direwolf`, one broadcast frame of a made-up beacon (`N0CALL>APZNEO:=6000.00N/02500.00E-NeoAPRS`) from Mercury on the fifo channel of the benches, the same packet from Direwolf at 1200 and 300 baud with the configuration NeoAPRS writes and ALSA's `file` plugin as its sound card (resampled to 12 kHz by sox); each set in 2.5 s of receiver noise before and after, made with a fixed seed (HF: an SSB passband's noise under the signal too, 18 dB below it in the signal's band; VHF: an open FM squelch's hiss, quieted while the packet is on); each clip is decoded back (a second Mercury, `atest`) before it is written, and the run prints its length, its band and its tones; `--keep` leaves the work folder `work/sounds/`; the image (the Ubuntu of `check-in-container`, sox, numpy, cwebp) is built once and needs the network then |
| `scripts/aisstream-probe` | this checkout's AISStream source (`neoaprs/services/layeraisstream.py`) run for a while round a position with a key from `--key-file` or `AISSTREAM_KEY`, which it never prints: `scripts/aisstream-probe --key-file KEYFILE --lat 60.17 --lon 24.94 --radius 300 --seconds 60` prints the connections, whether the key was refused, the position reports, the ships in the box and within the Radius, and three of them with their fields; `--url` points it at a stand-in. A developer's tool; no test reaches AISStream with it |
| `scripts/pskreporter-probe` | one datagram of PSK Reporter's upload protocol made by `neoaprs/pskreport.py` and sent to `HOST:PORT`, its bytes printed: `scripts/pskreporter-probe pskreporter.info:14739 --call OH2GBA --locator KP20le --dial "28.1800 MHz USB" --heard OH2ABC/KP20le/-7` (the test listener, whose analysis page shows how the server reads it); `--dry-run` prints and sends nothing, `--source 129` marks the records a test. A developer's tool for the proofs of [`docs/pskreporter.md`](pskreporter.md); no test sends with it |
| `scripts/mercury-bench` | the bench of APRS over the Mercury modem with no radio (Linux): two real Mercury instances cross-wired through named pipes and two daemons with the Mercury radio type attached to them, driven through their sockets: a beacon heard, a message acked with the time it took, the longest message acked; `--keep` keeps the folders of the run. Mercury has to be installed ([`docs/RADIOS.md`](RADIOS.md#mercury-modem)) |
| `scripts/mercury-sim` | the simulation of an HF net with no radio (Linux): N real Mercury instances (5 by default) joined by one simulated channel (`tests/support/hfchannel.py`: every station hears the sum of the others with noise at the chosen SNR and, when asked, through a fading channel, a keyed station hears nothing, two keyed at once collide), a daemon on each, and a scenario checked against what the net must do: every beacon heard by every other station, the longest message around the ring acked, two stations keyed at the same moment losing both frames and a message between them going through after it, an ack lost on its way back (the retry acked, the message kept once), a station whose Mercury dies and comes back, a daemon stopped and started again with a message on its way, a weak link, a poor fading channel at 0 dB (some beacons lost, a message through on its retries, the busy detector's hold on a step in the noise), the first stations with the FM radio too on a KISS hub that is their FM air (`--fm N`: a message to a station heard on FM goes on FM, one to a station heard on HF alone over HF), the first station gating to a fake APRS-IS; `--daemon /usr/bin/neoaprs` runs it against an installed NeoAPRS, `--mercury PATH` against any Mercury, `--fading poor --snr 6` the whole scenario on a fading channel, `--first-port N` beside another run, `--report FILE` writes the counts as JSON, `--keep` keeps the folders. Exit 0 when every expectation held; about six minutes. The CI job `sim` and `scripts/check --stage sim` run it. The radios are read through the readers of `scripts/smoke.py` and `tests/support/realmercury.py`, on either wire |
| `scripts/demo-daemon` | the daemon of this checkout for a look at the page (the browser pane, the browser suite): `scripts/demo-daemon --data DIR [--web-port PORT] [--traffic] [--satellites] [--any-port]` (7390 by default) runs `python -m neoaprs` under `NEOAPRS_NO_DEVICES=1`, with the update check off and a search for the radio that finds no port, so that choosing a Mercury or Sound card type there opens no sound card and starts no modem of the machine; `--satellites` writes made-up satellites into the folder (`scripts/demosatellites.py`), `--any-port` puts the page and the made-up traffic on ports the system hands out (the page's address is in the log, `web page at`); a TERM is passed on to the daemon; it refuses the system's data folder of NeoAPRS and a folder `data` of a checkout |
| `scripts/demotraffic.py` | the made-up traffic of the map's layers that `demo-daemon --traffic` starts in a process of its own (on ports the system hands out with `--any-port`): an HTTP server on `127.0.0.1:7391` with an own aircraft receiver's `/tar1090/data/aircraft.json`, a Radarcape's list (with the airports of three aircraft) and the paths of the aircraft services, a dozen aircraft round Espoo moving each second (one on the ground, one squawking 7700, one without a track, one with a registration only), Fintraffic's two paths with eight ships off Helsinki, and an own AIS receiver on `127.0.0.1:7392` sending six of them; the daemon asks it in the services' place (`NEOAPRS_LAYERS_URL`), and its line on standard error says what to type for My own receiver (aircraft and ships) |
| `scripts/demoships.py` | the ships of `demotraffic.py`: Fintraffic's answers and the made-up AIS receiver's sentences (a module of that script, not run on its own) |
| `scripts/demosatellites.py` | the satellites of `demo-daemon --satellites`: the project's list merged with the elements of `tests/fixtures/satellites/`, as the server merges them, every epoch moved to an hour ago so that the daemon draws them on any day; for the screenshots one of them is moved along and round its orbit to pass over the station a set time ahead (a module of that script, not run on its own) |
| `scripts/sim-radios` | a station of six made-up radios on the real program: two Dummy packet radios, three Dummy Mercury radios and one Dummy LoRa radio made over the page's WebSocket on a daemon of a data folder of its own (`work/sim-radios/` by default; `NEOAPRS_NO_DEVICES`, a free port of the loopback); every radio connected, hearing its own made-up world, Beacon now out on each by its own rules, a message to each Packet and LoRa world's home station out on its radio and acked; a line per radio and a clean stop. `--keep` leaves the daemon up for the page until Ctrl+C; `--command` another neoaprs. The same station over a simulated day is `tests/test_six_radios.py` |
| `scripts/mercury-measure` | the measurements behind the numbers NeoAPRS fixes for Mercury ([`docs/mercury.md`](mercury.md)), on the same channel: `autobusy [--batch N] [--record F \| --replay F,F]` (the automatic channel-busy control against Mercury's fixed 14 dB, on the same recorded spectra: `--replay` judges recordings again with no Mercury), `frame` (one frame's levels and times: the RMS and the peak Mercury plays, PTT ON to PTT OFF, the delivery, the busy detector's lag and hang), `decode --snr 0,3,6 [--fading poor]` (frames delivered of 50 at each SNR), `acks` (two daemons: the time to each ack of N messages against the retry schedule), `vox --attack-ms 0,100 --snr 10,3 [--leadin-ms 150]` (frames delivered of 20 when a VOX radio loses the first milliseconds of every transmission, with Mercury's own frame or with the lead-in tone), `beacons` (no Mercury: the random pause against the beacons lost to overlaps over thousands of simulated hours); `--report FILE` writes JSON, `--first-port N` lets runs share the machine |
| `scripts/make-release-db` | the database of a release made by that release's own code, for `tests/fixtures/releases/`: `scripts/make-release-db TAG...`, `--all` for every tag the manifest lacks, `--large TAG` for one of 50,000 packets, `--rev COMMIT TAG` for a release whose tag is not made yet; needs the network or uv's cache ([Every release's database](#every-releases-database)) |
| `scripts/release-db-fill.py` | what `scripts/make-release-db` runs inside a release's tree with that release's environment: its daemon built as its tests build it, filled, and what was put in written out |
| `scripts/migration-size` | how long the migrations of the radio round (31 to 33) take on a big database and how much room they need: `scripts/migration-size FOLDER` builds a database of version 30 of a gigabyte there (`--mb N` for another size; never a folder on a RAM disk), copies it, runs the three steps on the copy as the runner does, and prints the time of each, the most the file and its write-ahead log held beyond the file, and whether every packet, message, station, path and object says what it said; it removes both files (`--keep` leaves them) |
| `scripts/smoke.py` | the smoke test of an installed NeoAPRS, on any system: a fake KISS TNC on a TCP port plays the capture, the daemon runs on a temporary data folder, the page, its script and `/ws` are checked, the daemon is stopped as its system stops a program and must end with exit code 0, `NeoAPRS ended` and a database that passes `integrity_check`; `--command` names the installed `neoaprs`. Its readers of the page's socket (`PageSocket`, `radio_of`, `heard_on`, `give_radio`) are the other scripts': they read the radios in the topic `radios` and give a radio by the radio commands |
| `scripts/build-mercury` | builds the pinned Mercury (the pins in `neoaprs/mercury.py`) from Rhizomatica's source for Linux with ALSA as its one sound system (PulseAudio replaced by `packaging/mercury/pulse_stub.c`; the TCP listeners bound to the loopback by `packaging/mercury/loopback.patch` on either system, since Mercury has no bind option and no password on its ports; no hamlib, hidapi or OpenSSL) and lays out the folder `mercury/` (the program with RUNPATH `$ORIGIN/lib`, `lib/libasound.so.2`, `share/alsa`, `LICENSE`, `SOURCE.txt`, `dev/watterson_test` for the simulators), or on a Mac with CoreAudio alone, for macOS 14 and newer (the program, `LICENSE`, `SOURCE.txt`); `--windows`, on Linux, cross-compiles `mercury.exe` for 64-bit Windows with MinGW-w64 (`x86_64-w64-mingw32-gcc` and `-ar` on the `PATH`; the Makefile's own `OS=Windows_NT` build, hamlib and TLS left out, hidapi in for a CM108 chip, stripped and `-static`) and lays out `mercury/` with `mercury.exe`, the licences (Mercury, FreeDV, hidapi) and `SOURCE.txt` only, after reading the import table of the file (the DLLs of Windows and no other); `--tar` makes `mercury-<version>-linux-<arch>.tar.gz` (`-macos-arm64` on a Mac, `-windows-x86_64` with `--windows`) for the AppImage, the .deb, the macOS app, the Windows installer (`packaging/windows/bundle_mercury.py`) and the release workflow, `--install` (the default, not with `--windows`) puts the folder in `<venv>/tools/mercury` for the daemon run from the checkout; every run ends by starting the program (`-V`, and on Linux once on its fifo backend to see its four ports (the UI interface's included) listen on 127.0.0.1 only; the sound cards are not listed, and the bundled `share/alsa/alsa.conf` has to be there and not empty). Needs gcc, make, patch, libasound2-dev (for Windows the cross compiler instead of gcc and libasound2-dev); 7 s on 32 cores. |
| `scripts/build-direwolf` | builds the pinned Direwolf (the pins in `neoaprs/direwolf.py`) from WB2OSZ's source with CMake for Linux (RUNPATH `$ORIGIN/lib`, `lib/libasound.so.2`, `lib/libudev.so.1`, `share/alsa`, the data files, the licences, `SOURCE.txt`, `dev/` with `gen_packets`, `atest` and `cm108`), or with `--windows` cross-compiled with MinGW-w64 (`packaging/direwolf/mingw-w64.cmake`, `-static -s`), after the four patches of `packaging/direwolf/` (every listener on the loopback, each line flushed, `-Q`, `-G`); `--tar` makes `direwolf-<version>-linux-<arch>.tar.gz` (`-windows-x86_64`) for the AppImage, the .deb, the Windows installer (`packaging/windows/bundle_tool.py direwolf`) and the release workflow, `--install` (the default) puts the folder in `<venv>/tools/direwolf`; every Linux run ends by starting the program (its banner, its quit run on the UDP audio input listening on 127.0.0.1 alone, `dev/cm108`), a Windows one by reading its import table ([direwolf.md](direwolf.md#the-build)). Needs cmake, gcc, g++, make, patch, pkg-config, libasound2-dev, libudev-dev. |
| `scripts/build-hamlib` | builds Hamlib's rigctld, the library linked in (the pins in `neoaprs/hamlib.py`), from the release's source archive with `--without-libusb` and the other extras left out, for Linux, macOS or (cross-compiled with MinGW-w64) Windows; checks that it needs only the system's C library, says the pinned version and, on Linux, that the Dummy rig listens on 127.0.0.1 alone; `--tar`, `--out DIR`, `--install` (into `.venv/tools/hamlib`), `--source FILE`, `--previous` |
| `scripts/gen-rigmodels` | writes `neoaprs/rigmodels.json`, the radio models of the shipped rigctld: the ids from `rigctld -l`, the rest from `rigctld -m ID -u`, the PTT type from the caps in the pinned source archive (the dump says None for every model); `--check` writes nothing and exits 1 when the file is not what the build says |
| `scripts/buildtool.py` | the parts of `scripts/build-mercury` and `scripts/build-direwolf` that are not one program's (the pinned source fetched and checked, unpacked and patched; the libraries of a Linux program, its RUNPATH and glibc; the import table of a program for Windows; the kernel's table of sockets; the tarball), imported by each script by its path |
| `scripts/build-appimage` | builds `dist-appimage/NeoAPRS-<version>-x86_64.AppImage` from the wheel (`--wheel FILE`, else it builds one; `--out DIR`), the tarball of `scripts/build-gi` (`--gi FILE`, required) and the Mercury tarball of `scripts/build-mercury --tar` (`--mercury FILE`, put in `usr/tools/mercury` without its `dev/` folder; `--no-mercury` for a developer's file without it, one of the two is required so that a release cannot lack it), or with `--retag FILE VERSION` the same file saying another version (for the update test); the tools it fetches are pinned by version and SHA-256 in the script and cached in `~/.cache/neoaprs-build` ([the AppImage](#the-appimage)) |
| `scripts/build-gi` | what the AppImage carries of GTK's world: PyGObject 3.50.2 built for the AppImage's CPython without pycairo, and from Ubuntu 22.04 the tray's AppIndicator library with what it needs, its typelib and the WebKitGTK 4.1 typelibs, with each package's version and copyright, as `dist-gi/gi-3.50.2-linux-x86_64.tar.gz` (`--out DIR`); `--docker` runs it in a fresh `ubuntu:22.04`, pinned by its digest, with the carried packages at the versions the script names (those of a dated snapshot of the archive), taken from the archive while it has them and from that snapshot once it has moved on; every download is pinned by version and SHA-256 in the script; the link of `_gi` and of each library is checked with readelf |
| `scripts/build-deb` | builds `dist-deb/neoaprs_<version>_<arch>.deb` for `--arch amd64` or `arm64` (this machine's by default; either can be made on either) from the wheel (`--wheel FILE`, else it builds one; `--out DIR`) and the Mercury tarball of the same architecture (`--mercury FILE`, put in `/opt/neoaprs/tools/mercury`; `--no-mercury`; one of the two is required); the CPython it fetches is pinned by version and SHA-256 per architecture in the script and cached in `~/.cache/neoaprs-build` ([the .deb](#the-deb)) |
| `scripts/build-macos-app` | builds `dist-macos/NeoAPRS-<version>-arm64.dmg` on a Mac with Apple silicon from the wheel (`--wheel FILE`, else it builds one; `--out DIR`) and the Mercury tarball of `scripts/build-mercury --tar` made on a Mac (`--mercury FILE`, put in `Contents/Resources/tools/mercury` without its `dev/` folder; `--no-mercury` for a developer's app without it, one of the two is required so that a release cannot lack it): the CPython it fetches is pinned by version and SHA-256 in the script and cached in `~/.cache/neoaprs-build`; the launcher is built from `packaging/macos/launcher.c`, the icon by `packaging/macos/make_icns.py`, the pruning is `packaging/appimage/prune.py --macos`, and everything is signed ad hoc ([the macOS app](#the-macos-app)) |
| `scripts/smoke-macos-app` | the smoke test of such an image on a Mac: the image opened and the app copied out, the signature verified, `--version`, the bundled Mercury (`Contents/Resources/tools/mercury/mercury -V` says the pinned version and loads the system's frameworks alone; `--no-mercury` for an app built without it), the install kind, `smoke.py`, the daemon with no radio, the launchd agent `service install` writes, the app with its window on the system's WKWebView and no error in its log, the map drawn (read back from its WebGL canvas through `scripts/windowprobe/`), two links reaching a stand-in browser and two downloads saved where the save panel is answered (`--screenshot FILE` keeps a picture of the screen and, beside it, the web view's own picture of itself: GitHub's Mac shows WebKit's map grey on its screen, Safari's whole page too); on a home folder of its own |
| `scripts/update-e2e.py` | the end-to-end test of Update now with the real files of a release (`windows OLD.exe NEW.exe`, `appimage OLD NEW [--extract-and-run] [--app]`, `--known-old` for an old file of 0.20.1 or before, and with `--app` for an app of 0.20.2 or before): installs the old version, updates it from a fake release on the loopback over the page's socket and checks the new daemon (its page on the port the old one served it on, an AppImage mounted or unpacked as the old one ran), the data and the machine ([Update now end to end](#update-now-end-to-end)); the FM radio and its port are read on the wire each version speaks (`serial/port` of the old release, `radio/1/port` after it); on a CI runner only |
| `scripts/smoke-appimage` | the smoke test of such a file: `--version`, the bundled Mercury (`usr/tools/mercury/mercury -V` with its own ALSA configuration says the pinned version; `--no-mercury` for a file built without it), `smoke.py`, the daemon with no radio, the unit `service install` writes, the app with its window on an Xvfb and a session bus of its own, the world map on the screen within 60 s (`scripts/windowprobe/mapdrawn.py`), no error in its log and its menu entry pointing at the file; `--desktop-only` runs that last part alone, on a system that has what a desktop has, `--expect tray` where it has no WebKitGTK (the log names the package and the app goes on with the tray), `--screenshot FILE` keeps a picture of the screen; without FUSE it extracts the file and runs its `AppRun` |
| `scripts/release` | makes a release in one command (`scripts/release 0.9.2 [--dry-run] [--rerun] [--deploy]`): checks master, writes the version and the changelog section, builds the page only when `ui/` changed since the last tag, runs `scripts/check`, commits, pushes, waits for the CI run, tags and pushes the tag, waits for the release run, signs the draft's `SHA256SUMS` with the key `bws` reads from Bitwarden into memory and publishes it, checks the published release, its signature and its links, and with `--deploy` uploads the version page; run again after a failure it skips what is done; `--verify` checks a published release alone ([A release](MAINTAINING.md#a-release)) |
| `scripts/verify-download.py` | checks a file downloaded from a release by hand as Update now does (`FILE [--sums SHA256SUMS] [--signature SHA256SUMS.sig] [--version VERSION]`, the lists beside the file by default): the signature of `SHA256SUMS` with the program's public key, for the version the file's name carries (a file under a fixed name, `NeoAPRS-Setup.exe`, needs `--version`), then the file's SHA-256; nothing is fetched ([Update now](#update-now)) |
| `scripts/release-notes.py` | prints the section of `CHANGELOG.md` for a version (the newest section without one): the notes of the GitHub release, which the release workflow gives to `gh release create`; exit 1 when there is none |
| `scripts/replay` | a clone's wrapper of `neoaprs replay`: plays a capture as a KISS TNC on a TCP port (`--pty`: a pseudo-terminal), so that the daemon runs without the radio |
| `scripts/gps-replay` | a clone's wrapper of `neoaprs gps-replay`: plays a synthetic drive as a gpsd on a TCP port (2948 by default), so that the daemon beacons as a moving station without a car or a GPS ([Trying mobile operation without a vehicle](#trying-mobile-operation-without-a-vehicle)) |
| `scripts/gen-devices.py` | refreshes `neoaprs/devicedata.py`, the snapshot of the APRS device identification list (`tocalls.yaml` of aprsorg/aprs-deviceid, CC BY-SA 2.0) that names a station's device on its card: fetches the list (or reads `--from FILE`) and writes the module with the credit in its head; the only thing that fetches it, the daemon never does; `--check FILE` exits 1 when the module is not what that file makes |
| `scripts/gen-airports.py` | refreshes `neoaprs/airportdata.py`, the snapshot of the airports (`airports.csv` of OurAirports, public domain) that names the place of an aircraft's departure and destination on its card: fetches the list (or reads `--from FILE`), keeps the large and medium airports with a four-character ICAO code and writes the module with the source in its head; the only thing that fetches it, the daemon never does; `--check FILE` exits 1 when the module is not what that file makes |
| `scripts/gen-protocol.py` | writes `PROTOCOL.md` and the files of `ui/src/protocol/` (`schema.json`, `protocol.ts`, `lists.ts`, `errors.json`, `vectors.json`, and `ui/src/i18n/en/symbols.ts`) from `neoaprs/web/protocol.py` and the program's constants; run it after a change to a wire model or a limit (`tests/test_protocol.py` fails when they are stale) |
| `scripts/build-page` | builds the page from `ui/` (type check, Vite) into a temporary folder and swaps it in as `neoaprs/page/` with a rename: what the daemon serves and the wheel carries; run it after a change to `ui/` and commit `neoaprs/page/`. `--clean` forces `npm ci` |
| `scripts/make-fonts` | makes the font files of the page (`ui/src/assets/fonts/`) and the site (`site/fonts/`) from Atkinson Hyperlegible Next and Mono at pinned upstream commits ([The page](#the-page), "The fonts"); `--check` (in the stage `page`) fails when the committed files are not what it builds or the page writes a character neither font has that `SYSTEM_GLYPHS` does not leave to the system's font |
| `scripts/node-modules-current.mjs` | the question `build-page` and `worktree-setup` ask: is `ui/node_modules` what `ui/package-lock.json` says (exit 0), or not (exit 1) |
| `scripts/fetch-worldmap` | a clone's wrapper of `neoaprs map --world`: makes the world map that ships with the program ([The world map](#the-world-map)) into `neoaprs/maps/`; run it to refresh the map, commit the two files |
| `scripts/fetch-basemap` | a clone's wrapper of `neoaprs map` with `--data` set to `./data` unless given: makes the base map as the page's Download button does |
| `scripts/capture` | a clone's wrapper of `neoaprs capture`: records the radio's serial port into a file byte for byte, to make test fixtures from a real radio |

In a clone, `scripts/replay`, `scripts/gps-replay`, `scripts/neoaprs-db`, `scripts/capture`, `scripts/fetch-basemap` and `scripts/fetch-worldmap` are the commands of the same name (`gps-replay` is `neoaprs gps-replay`) with the clone's `.venv` and
`./data`. `tests/test_service.py` and `tests/test_install.py` run `scripts/install.sh` against a fake HOME and a fake `systemctl`.

### Trying mobile operation without a vehicle

`scripts/gps-replay` (the command `neoaprs gps-replay`) is a gpsd that is not one. It listens on `127.0.0.1:2948`, prints that address as its first line, and tells a client that asks to watch (`?WATCH={"enable":true,"json":true}`,
as the daemon does) a TPV report a second and a SKY report every fifth, of a synthetic drive (`neoaprs/cli/gpstrip.py`): a car that stands still for 10 seconds, sets off, and goes round a rectangle of 1200 by 800 metres at
`--kmh` (50 by default), slowing for each corner and stopping for 90 seconds in the middle of the last leg, lap after lap. `--at LAT,LON` moves the start (60.43,24.145 by default), `--port` the port, and `--interval S` the
seconds between two reports, each a second of driving, so `--interval 0.2` drives five times faster than the clock. The drive begins when the first client asks to watch, and stands still while none does.

```
scripts/gps-replay                                        # in one terminal: prints 127.0.0.1:2948
scripts/neoaprs-db set gps/source gpsd                    # in another, on the data folder of the clone, before the daemon starts (it reads the settings at its start) ...
scripts/neoaprs-db set gps/host 127.0.0.1:2948
python -m neoaprs --data data --port socket://127.0.0.1:PORT      # ... with scripts/replay for the radio, or the real one
```

The same two settings are on the page's My station tab (the Position choice alone makes the beacon a moving station's; the car preset, `beacon/travel`, is the default). The daemon then reads the fixes as it would a gpsd's, shows them in the topic `gps`, moves its own row on the map, and beacons by SmartBeaconing: the first fix at once, a turn at
each corner, then by time (about every two minutes at 50 km/h), nothing while the car stands. With the replay stopped the fix is stale after two minutes and nothing is sent. Nothing is transmitted unless a TNC takes the
frames: use `scripts/replay` as the radio (it takes what the daemon writes) or switch `station/transmit` off to see only the page. `tests/test_gpsreplay.py` runs the same drive through the daemon's feed, the GPS service and the beacon.

## The simulators

Mercury is tried on three layers, none of which keys a radio:

| layer | what it is | what it proves | where it runs |
|---|---|---|---|
| the fake Mercury (`tests/support/fakemercury.py`, the world of `tests/support/mercuryworld.py`) | a Mercury that is not one: its two ports on the loopback, one air with the frame's time, the cut at 123 bytes, no carrier sense (two frames that overlap are both lost), the control lines; two or three daemons on it with their clocks in the test's hand, and an FM air beside it for a station with both radios | the daemon's side of the exchange at the test's pace: the beacon, a message and its ack, the retry after a collision, the hold while a frame is on the air, an ack lost on its way back, a station that never acks (the four attempts of the schedule, then failed), a daemon started again with a message on its way, the iGate, the frame cap, the choice of radio (`tests/test_mercury_world.py`, `tests/test_two_radios.py`) | the suite, every run, both systems |
| the channel (`tests/support/hfchannel.py`) | the air between real Mercury instances on Mercury's `fifo` audio backend: a thread at a sound card's pace that reads what each transmits and writes what each hears, the sum of the others through a gain, a delay and a Watterson fading channel per link (`Fading`: the CCIR 520-2 presets good, moderate, poor, flutter, as Mercury's own simulator has them), white noise at a chosen SNR in 3 kHz against the measured level of a frame, a keyed station deaf, two keyed in one block a collision | the channel itself: a tone heard at the gain with the asked SNR, the fading's power and spectrum, the collisions, the pace (`tests/test_hfchannel.py`, pure Python, no Mercury; the pipe tests on Linux only) | the suite |
| the real Mercury (`tests/support/realmercury.py`, `scripts/mercury-bench`, `scripts/mercury-sim`, `scripts/mercury-measure`) | the pinned Mercury built by `scripts/build-mercury --install`, two of them cross-wired (the bench) or N on the channel (the simulation), real daemons attached to them with `--hf-port`, driven through their pages' sockets | what Mercury really does with NeoAPRS's frames and in real time: the frame's 3.8 s, the ack in 10 s, the cut, the collisions, the busy detector, a Mercury that dies, a daemon restarted, a fading channel at 0 dB, both radios, the iGate, against the checkout or the installed .deb; and the numbers of [`docs/mercury.md`](mercury.md) | by hand, `scripts/check --stage sim`, and the CI job `sim` on every push to master |

What the real layer has shown so far: the simulation of five stations passed on every run here (142 s before the fading and restart steps, 375 s with them) and against the .deb in a bare Debian 12. It reports the channel's late blocks (a block that started a whole block late or more) and fails above one per mille of them (`LATE_BLOCKS_MAX_PER_MILLE` of `scripts/mercury-sim`: a busy runner stalls the pace now and then). The ports are the one thing two runs on one machine fight over (`--first-port`). A run's figures move by a second or so between runs (the daemons' tickers and
Mercury's 100 ms polls), which is why the scenario checks what happened and reports how long it took rather than holding the times. The fake Mercury's tests moved two things in the daemon's tests on the
way: a test that jumps the clock must do it while the radio is free (a wait that runs while the radio is held is moved on by that time, the frame's 3.8 s on the air), and the modem's tests each ask for
free ports from a base of their own, so that two of them side by side do not both find 8100 free.

## Packaging and releases

What a release holds, on <https://github.com/oh2gba/neoaprs/releases>: `NeoAPRS-Setup-<version>.exe` (the Windows installer),
`NeoAPRS-<version>-x86_64.AppImage`, `NeoAPRS-<version>-arm64.dmg` (the macOS app), `neoaprs_<version>_arm64.deb` and `neoaprs_<version>_amd64.deb`, the installer, the AppImage, the macOS app and the two packages again under fixed names,
`neoaprs-<version>.tar.gz` (the sdist, unadvertised, for packagers), the wheel and `install.sh` (the update of a copy installed with the install line before 0.16 runs `releases/latest/download/install.sh`, which installs the wheel) `SHA256SUMS` and `SHA256SUMS.sig` (its signature, made by `scripts/release`), 15 files, with build provenance attached to each file built
(`gh attestation verify FILE --repo oh2gba/neoaprs`). `.github/workflows/release.yml` makes all of it when a tag `v*` is pushed, and nothing is built by hand.
The steps to take around it are in [`docs/MAINTAINING.md`](MAINTAINING.md#a-release); `scripts/release` takes them in one command.

The installer, the AppImage, the macOS app and both packages carry the Mercury modem of the version `neoaprs/mercury.py` pins, so that nothing is fetched or installed when it is used, each built from the pinned source: the `mercury-windows` job's cross-compiled `mercury.exe` in `bin\mercury\`
of the Windows app, the `mercury` job's build in `usr/tools/mercury` of the AppImage and `/opt/neoaprs/tools/mercury` of the packages, and the `macos` job's own build (CoreAudio alone) in
`Contents/Resources/tools/mercury` of the macOS app (`neoaprs/bundled.py` finds it in each: `<sys.prefix>/tools`). All of them bind their ports to the loopback (`packaging/mercury/loopback.patch`), so no system has a firewall rule or a firewall check for Mercury.

| job | where | what |
|---|---|---|
| `verify` | Linux, tags only | in seconds, before anything is built: the tag without the `v` is `VERSION` in `neoaprs/__init__.py`; `CHANGELOG.md` has a section for that version and nothing left under `## Unreleased`; `neoaprs/page/` is what `ui/` builds (a fresh `scripts/build-page` changes nothing; the page has no version in it); the commit is on `master`; and `ci.yml` has a successful run for it (a run still going is waited for, 30 seconds at a time, 20 minutes at most; none, or a red one, fails) |
| `wheel` | Linux | `uv build` (the sdist, and the wheel built from it); the wheel is installed into a fresh environment and `scripts/smoke.py` runs against it |
| `windows` | Windows | the wheel and the locked dependencies (`uv export --frozen --no-dev`, with the extra `app` and the group `pyinstaller`) go into a build environment, every file installed by the hash the lock holds (`--require-hashes`), PyInstaller from its source with them (it is in a group of the lock, not a dependency of the project). `packaging/windows/neoaprs.spec` freezes them into `dist\NeoAPRS` with three programs, `neoaprs.exe` (console), `neoaprsw.exe` (no console: the daemon) and `neoaprs-app.exe` (no console, with the icon: the desktop app), and the page, the icon and the sample capture as data. `scripts/shipped-size` prints the folder and each program's Python archive by package (and every module of the app's, in a folded group) and fails if Pillow is in either; `must_ship.py --excluded` fails when anything but pystray's backends of other systems imports PIL, by PyInstaller's warn file; `packaging/windows/must_ship.py` fails the build when a file of `must-ship.txt` is missing, and prints the list this build would make ([What is shipped](#what-is-shipped)). `bundle_mercury.py` puts the tarball of the `mercury-windows` job in `bin\mercury\` (it takes nothing from the net: it refuses a tarball that is not the pinned Mercury's, by its name, its `SOURCE.txt` and its files): `mercury.exe`, the licences and `SOURCE.txt`. `mercury.exe -V` must say the pinned version, and `packaging/windows/smoke_mercury.py` starts it with no sound card (`-x null`) and reads `netstat -ano`: its four ports (with the UI interface on) must be listening, on 127.0.0.1 and on nothing else; before the installer and again from the installed app. The folder is smoke tested. Inno Setup, the pinned version from its GitHub release checked by its SHA-256 and installed into a folder of the job (never the runner image's), makes the installer from `packaging/windows/neoaprs.iss` (its size printed, and the installed folder's); it is run silently (`/VERYSILENT /SUPPRESSMSGBOXES /CURRENTUSER`), and the files, the Start menu entries and the Run key (`neoaprs-app.exe --tray`) are checked. `scripts/smoke.py` runs against `%LOCALAPPDATA%\Programs\NeoAPRS\neoaprs.exe`, `open` and `stop` are tried on a data folder of their own, and `neoaprs-app.exe --tray` is started silently and must start a daemon whose page answers, refuse a second app and end together with its daemon at `neoaprs stop` (started over a daemon that was running, it attaches and leaves it running at `--quit`). The silent uninstall, with the app running, must take the Run key, the files, the app and the daemon away and leave `%LOCALAPPDATA%\NeoAPRS`. Last, [Update now end to end](#update-now-end-to-end): a second installer of the next version is built from the same environment with only `VERSION` changed, and the installed version updates itself to it |
| `mercury-windows` | Linux in a `debian:trixie` container, as Rhizomatica's own release workflow builds its Windows zip | `scripts/build-mercury --windows --tar` cross-compiles the pinned Mercury for 64-bit Windows with MinGW-w64 (`gcc-mingw-w64-x86-64`, `mingw-w64-x86-64-dev`, `mingw-w64-common`) and checks the import table of `mercury.exe` (the DLLs of Windows alone); the job checks the tarball's name and files and that the program says the pinned version; the tarball is the artifact `mercury-windows`, which the `windows` job takes (build material, not a file of the release). The program cannot be run on Linux: the `windows` job starts it |
| `hamlib-windows` | Linux in a `debian:trixie` container, as `mercury-windows` | `scripts/build-hamlib --windows --tar` cross-compiles the pinned Hamlib's rigctld for 64-bit Windows with MinGW-w64 (with `g++-mingw-w64-x86-64` and `pkg-config`, which Hamlib's configure script asks for), the library, winpthread and the compiler's runtime linked in (`-all-static`), and checks the import table (the DLLs of Windows alone) and the version's bytes; the tarball (`rigctld.exe`, `COPYING`, `COPYING.LIB`, `LICENSE`, `AUTHORS`, `SOURCE.txt`) is the artifact `hamlib-windows`. The `windows` job puts it in `bin\hamlib\` (`bundle_tool.py hamlib`), and `packaging/windows/smoke_hamlib.py` asks it for `--version` and starts it once on Hamlib's Dummy rig on a loopback port (`netstat -ano`: 127.0.0.1 alone), before the installer and from the installed app; the frozen app's doctor must find it for a radio model |
| `hamlib` | Linux in an `ubuntu:22.04` container, a runner for each architecture | `scripts/build-hamlib --tar` builds the pinned rigctld with the library linked in; the build checks that it needs libc and libm alone, prints the newest glibc it asks for, and starts the Dummy rig on 127.0.0.1; the tarball is the artifact `hamlib-amd64` or `hamlib-arm64`, which `appimage` and `deb` take (`--hamlib`); their smoke tests, a bare Debian 12 and the container image of the .deb (`scripts/check-container`) run `smoke_hamlib.py` on it. The `macos` job builds it on the Mac (`MACOSX_DEPLOYMENT_TARGET` the app's 14.0, `otool -L` the system's libraries alone) and `scripts/build-macos-app --hamlib` carries it |
| `mercury` | Linux in an `ubuntu:22.04` container (glibc 2.35, the floor the AppImage and the .deb document), a runner for each architecture (`ubuntu-26.04`, `ubuntu-24.04-arm`) | `scripts/build-mercury --tar` builds the pinned Mercury from source; `mercury -V` must say the pinned version; the tarball is the artifact `mercury-amd64` or `mercury-arm64`, which the two jobs below take (it is build material and not a file of the release) |
| `appimage` | Linux (`ubuntu-22.04`: glibc 2.35, the floor of Mercury and `gi`) | `scripts/build-gi --docker` builds `gi` in an `ubuntu:22.04` container; `scripts/build-appimage --wheel` on the wheel of the `wheel` job, `--gi` on that tarball and `--mercury` on the tarball of `mercury-amd64` (it prints the tree and the file's size); then `scripts/smoke-appimage` on the file with the system's WebKitGTK installed, which also starts the Mercury inside and the window on an Xvfb; the picture of the screen is the artifact `appimage-screenshot` |
| `appimage-update` | Linux (`ubuntu-26.04`) | [Update now end to end](#update-now-end-to-end) of the file of the `appimage` job, to a copy of it with only `VERSION` changed (`scripts/build-appimage --retag`): once mounted with FUSE, once with `--appimage-extract-and-run`; then from the desktop app of the released 0.28.0 Qt AppImage to it (`--app`, on an Xvfb with a session bus): the old app starts again as the new one with its window, its daemon and the data kept |
| `macos` | macOS (`macos-26`, Apple silicon) | `scripts/build-mercury --tar` builds the pinned Mercury from source on the Mac (CoreAudio alone, for macOS 14 and newer; Rhizomatica's own universal build asks for macOS 26); `scripts/build-macos-app --wheel` on the wheel of the `wheel` job and `--mercury` on that tarball makes `NeoAPRS.app` and its disk image, signed ad hoc (it prints what `bin/python3.13` links, the tree and the image's size); then `scripts/smoke-macos-app` opens the image and runs the app: the signature, `--version`, the Mercury inside, the install kind (`macos-app`, `arm64`), `scripts/smoke.py` against the launcher, the daemon with no radio, the launchd agent `service install` writes (it must run the Python inside the bundle) and the app with its window on WKWebView, which must draw the map and route its links and downloads; the pictures of the screen and of the web view are the artifact `macos-screenshot`. Nobody on the project has a Mac: this job is the only place the app is built and started |
| `deb` | Linux, a runner for each architecture (`ubuntu-26.04` for amd64, `ubuntu-24.04-arm` for arm64: two LTS releases on purpose) | `scripts/build-deb --arch ARCH --wheel` on the wheel of the `wheel` job and `--mercury` on the tarball of `mercury-ARCH` (it prints whether the archive's Python has `_dbm`, the tree and the file's size); then, on that runner, `sudo apt install ./neoaprs_<version>_<arch>.deb`, `neoaprs --version`, the kind the package detects (`deb`, with the right architecture), `scripts/smoke.py` against `/usr/bin/neoaprs` run by the package's own Python, `service install` with a `HOME` and a `systemctl` of the test's own (the unit must start `/opt/neoaprs/bin/python3`), an install over itself (the upgrade message) and `apt remove` (the files go, the data stays). The bundled `/opt/neoaprs/tools/mercury/mercury -V` must say the pinned version, and in a `debian:bookworm-slim` container that has no ALSA library the package is installed and `ldd` of Mercury finds no library missing and the bundled `libasound.so.2`, and `mercury -V` and `mercury -z` run with the package's own ALSA configuration |
| `assemble` | Linux | after every job above (a failed update test stops the release here): the six artifacts of the release (by name: never the logs a failed update test left) in one folder, the wheel taken out (it is build material: the supported installs are the ones that carry Mercury), `SHA256SUMS`, and the release notes (`scripts/release-notes.py`: the section of `CHANGELOG.md` for the version) |
| `release` | Linux, tags only | attests the files (`actions/attest-build-provenance`) and runs `gh release create v<version> --verify-tag --draft` with the notes and the 14 files; the release stays a draft, and `scripts/release` signs its `SHA256SUMS`, uploads `SHA256SUMS.sig` (the 15th file) and publishes it, so that no half of a release and no unsigned one is ever seen; a version with a dash (`1.0.0-rc1`) is marked a pre-release, which GitHub never makes `latest`. When the draft of the tag is there already (an earlier run got this far), its files are written over (`gh release upload --clobber`), its `SHA256SUMS.sig` deleted and the notes set again; a release that is published is refused, never written over. The only job with `contents: write` |

Started by hand on a branch (Actions, release, *Run workflow*, or `gh workflow run release.yml --ref BRANCH`) it is a build for testing: the same builds and checks on that
branch, `verify` and `release` skipped, nothing published, and the files kept for a few days as the artifacts of the run (`gh run download RUN_ID`; the run is named "build for testing" in the list;
[`docs/MAINTAINING.md`](MAINTAINING.md#a-build-for-testing) says how to get the files). Started by hand on a tag (`gh workflow run release.yml --ref v<version>`) it is the tag's run again: verified and
published like a pushed tag.

A tag run that failed is run again, never retagged: *Re-run failed jobs* (`gh run rerun RUN_ID --failed`) for a runner, a download or a flaky test (every artifact
is uploaded with `overwrite`, and `assemble` picks the release's artifacts by name, so an attempt after a failed one works); a failure that needs a change in the
code gets the change on `master` and a tag of the next number. The tag of a release stays on the commit it was made for, and the same tag never names two commits.

Nothing signs the installer: Windows SmartScreen says "Windows protected your PC" for an unsigned file the first times, which the README says.

### What is shipped

What each download carries stays reasonably small, never too lean: every DLL and module the program needs is shipped, and each cut is proven before it stays.

- **The printout.** `scripts/shipped-size` prints, in every release job, the tree before it is packed (by group and its 30 largest files) and the finished file's size, and on the Windows job each program's Python archive by top package (`pyi-archive_viewer -l -r`; only the recursive listing goes into `PYZ.pyz`), with every module of `neoaprs-app.exe`'s in a folded group of the log, so that two builds' modules can be compared; the same goes on the run's page. A size in the changelog is a number from these lines.
- **The must-ship guard.** `packaging/windows/must-ship.txt` lists every `.dll` and `.pyd` of `dist\NeoAPRS` and `base_library.zip`, certifi's `cacert.pem`, the world map and the tray's `icon.ico`, taken from a real build: the job prints the list its build would make (`must_ship.py --write`), in the log and on the run's page; `tests/test_shipped.py` fails while the committed list is not such a list. `packaging/windows/must_ship.py` fails the build, right after PyInstaller, when a listed file is missing, and whatever the list says when one of the never-drop files is (`NEVER_DROP`, each by its exact name so that another processor's copy cannot stand in: the two C runtime DLLs, `python313.dll`, OpenSSL, libffi, sqlite, the standard library's modules the daemon and the app start with, cffi, cryptography's `_rust.pyd`, pydantic_core, pythonnet's runtime, clr_loader's 64-bit loader, pywebview's WebView2 DLLs with the 64-bit WebView2Loader, and the four data files); a folder that lacks one gets no list, and its names are printed instead. A new package's DLLs go into the list in the commit that brings them; a line leaves it only in the commit that removes its file on purpose, and that commit's message names the clean install below. `tests/test_shipped.py` shows the guard failing on a made-up folder that lacks one needed file while another processor's copy of it is still there. When a cut leaves a module out (`excludes` in the spec), PyInstaller's warn file (`build/neoaprs/warn-neoaprs.txt`) says who imports it, and the job fails when that is anything the app runs (`must_ship.py --excluded`).
- **The clean install.** Every Windows trim, and every build after it, passes `scripts/check-windows --install` on the Windows 11 Home N machine from its clean snapshot, with Defender's real-time protection on ([On a real Windows](#on-a-real-windows)). What only a person can do on the same machine: the installer once through its wizard; the first start from the Start menu (the window shows the page; the tray icon at 100 %, 150 % and 250 % display scaling; every tray item: Open, the check marks, start at sign-in, Quit); Task Manager; NeoAPRS support logs from the Start menu (the file on the Desktop opens); on the page, one small area map, the serial port list, HTTPS on and the page over https, an encrypted message to a second station of the demo daemon and the update check (fetched and verified, nothing installed); Update now from the previous release to the build. No transmitter and no real sound card. A SmartScreen or Defender prompt that was not there before is a finding, never clicked past. The installed size and the window's first appearance on the first and a later start go into the commit message beside the previous numbers; a slower start is a reason to stop.
- **What stays.** cryptography and both OpenSSLs (the signature of Update now, the encrypted messages, the HTTPS certificates), pydantic_core, the world map and the `.py` sources beside the bytecode (the code lines of a traceback in a support bundle). Not done: one shared Python archive for the three Windows programs (PyInstaller has none of its own; a hand-made one would lose a DLL lookup without a word), the page stored pre-compressed, `pydantic.v1` out, larger squashfs blocks, UPX and `optimize=2` (every command's `--help` is its docstring).

### The world map

The page has a map from the first second, with no download: `neoaprs/maps/basemap-world.pmtiles` is the world to zoom 4 (6 MB: coastlines, borders, forests, the names of countries and cities), with `neoaprs/maps/basemap-world.json` beside it saying which Protomaps daily build it was cut from. It is
package data, so every package has it where the code is: the wheel (and with it the AppImage's and the .deb's site-packages) as `neoaprs/maps/`, and the Windows app, where PyInstaller puts the package's data files (`collect_data_files("neoaprs")` in `packaging/windows/neoaprs.spec`), as
`_internal\neoaprs\maps\`. `neoaprs/worldmap.py` looks in the package beside the code first, then (for a frozen program) in `sys._MEIPASS` and in `_internal` next to the executable. Nothing is copied to the data folder: the daemon serves the shipped file as
`/basemap-world.pmtiles` when the data folder has no good file of that name (one that an older NeoAPRS made, to zoom 5, wins), and the job of Settings, Map, Download makes no world map where one ships. `.gitignore` lets this one `.pmtiles` file in, and `tests/test_package.py` holds that the wheel carries it.

The file is committed, and is not made by the release workflow. Why: a daily build is kept for a short while on build.protomaps.com, so a pinned build cannot be fetched again for a rebuild of an old tag, and a release that depends on that server being up (and on a map that is still there) could not be repeated;
a wheel built from a clone or from the sdist would have no map; and the map changes slowly (continents do not move), so the 6 MB are in history once a year at the most. To refresh it run `scripts/fetch-worldmap` (the latest build, or `--build YYYYMMDD`): it cuts the whole world to zoom 4 out of the build with the program's own cut (`neoaprs/pmtilescut.py`), refuses a world over 8 MB before a tile is fetched, and writes the two files. Check the result on the page at the world's zoom and at a city's, then commit both. Zoom 5 is 15 MB, so zoom 4 it is; the page draws the file magnified beyond its zoom until the detailed map is there.

The detailed map is made without a click (`neoaprs/services/mapauto.py`): the setup guide sends the place as its Position step is left (`set_config`; `map_wanted` when the daemon has the place), and a new place or that command begins the job of the Download button for `map/radius_km` at `map/maxzoom`, unless the detailed map that is there covers nine tenths of the radius round the place. The row `map/auto` of the settings table says whether a job begun is still owed (`wanted`: tried again at the next start; `done`).
Only the daemon switches it on (`Controller(auto_map=True)` in `neoaprs/daemon.py`), so no test or script starts a download of its own accord. A job that fails (no connection) stays `wanted`, the page is told (`later` of the topic `map`) and the next start of the daemon tries again; the operator's Cancel makes it `done`.

### The AppImage

`scripts/build-appimage` builds it from the wheel: the relocatable CPython of python-build-standalone, the locked dependencies of the extras `app` and `ble`
(`uv export`), the wheel, the tarball of `scripts/build-gi`, and appimagetool with its static runtime, each tool pinned by version and SHA-256 at the top of the
script. The window is pywebview on the system's WebKitGTK, and the file carries neither WebKitGTK nor GTK: a WebKitGTK inside would have to match the computer's
graphics drivers, and the paths of its helper programs are compiled into it. That is what keeps the file at about 50 MB. The tarball brings what a desktop with
WebKitGTK may still lack: `gi` (PyGObject 3.50.2, the last release that builds against girepository-1.0, which Debian 12 and Ubuntu 22.04 have; without pycairo),
the tray's AppIndicator library with what it needs and its typelib, and the WebKitGTK 4.1 typelibs, with each package's version and copyright in its `NOTICES`
folder (`usr/lib/neoaprs-gtk`). `neoaprs/desktop/gtkenv.py` loads them only where the system lacks them, without `LD_LIBRARY_PATH`, and turns WebKit's sandbox
on where bubblewrap can run. `gi` and Mercury are built on Ubuntu 22.04, so the file needs glibc 2.35 or newer. A KDE desktop without WebKitGTK gets the tray and
the browser until the packages the app's log names are installed ([the manual](manual/install.md#linux-appimage)).

`packaging/appimage/prune.py` takes out what is not run (tests and Tk of CPython, the shared `libpython3.13.so`, which the statically linked interpreter does not
load, the type stubs of the packages, and `_dbm`, with its copy of Berkeley DB, which nothing imports); `AppRun` and `neoaprs.desktop` are beside it. The image is
zstd at level 19 in appimagetool's 128 KiB blocks (`--mksquashfs-opt`): smaller, and as fast to read; larger blocks would pack smaller still and make every start
slower. `$APPIMAGE` counts only for an interpreter inside `$APPDIR`, and the unit, `neoaprs open` and the start at sign-in start the AppImage file and not the
mount. At each start the app writes the menu entry `neoaprs.desktop` and the icon into the user's data folder, pointing at the file (`neoaprs/desktop/entry.py`):
a GTK window on Wayland takes its icon from the entry named as its program. Mercury is unpacked from the tarball of `scripts/build-mercury --tar` into
`usr/tools/mercury` (the simulators of its `dev/` folder are left out); `AppRun` is not involved: the daemon starts the program with the ALSA configuration of its
own folder.

### The macOS app

`scripts/build-macos-app` builds it on a Mac with Apple silicon, from the wheel: the relocatable CPython of python-build-standalone for `aarch64-apple-darwin` (pinned by version and SHA-256 at the top of the script, the
same release as the AppImage's), the locked dependencies of the extra `app` (`uv export`) and the wheel, laid out as `NeoAPRS.app/Contents/Resources`, the Python's own prefix (`bin/`, `lib/`), so that `<sys.prefix>/tools`
of `neoaprs/bundled.py` is `Contents/Resources/tools`, where Mercury goes from the tarball `scripts/build-mercury --tar` made on the same Mac (CoreAudio alone; its `dev/` folder left out). `Contents/MacOS/NeoAPRS` is
`packaging/macos/launcher.c`, a small C program with Python embedded through libpython: it tells Python its home (`Contents/Resources`), makes `sys.executable` the `bin/python3.13` there (what the app starts its daemon
with, and what the launchd agent of `service install` runs), and runs `-m neoaprs` with the arguments it was given, `app` with none, like the AppImage's `AppRun`; it is embedded and not a script that execs Python so
that the process is the bundle's own, which is what the Dock, the menu bar and the microphone prompt go by. It is isolated like `python -I` and writes no bytecode (every module is compiled in advance, because the
signature seals the bundle). The window is pywebview on the system's WKWebView, through pyobjc, and the tray icon pystray's, so the app carries no web engine. `packaging/appimage/prune.py --macos`
takes out what is not run, as for the AppImage (the type stubs go, `_dbm` and `libpython3.13.dylib` stay). The wheels of pyobjc and Pillow are universal2: `packaging/macos/thin.py` cuts every fat Mach-O file to its arm64
part with `lipo -thin` (the x86_64 half can never run: the launcher and the Python are arm64 alone), fails on a fat file without arm64, and `thin.py --check` fails the build if one is left. When `otool -L`
says that the archive's `bin/python3.13` names no libpython (Python linked into it a second time), it is replaced by `packaging/macos/python.c`, Python's own `main` on the bundle's `libpython3.13.dylib`. `Info.plist` comes from `packaging/macos/Info.plist.in` (the identifier `eu.oh2gba.neoaprs`, the launchd agent's label, under which macOS also keeps the window's page storage; macOS 14 as the floor, as for Mercury), the icon from the Windows one's PNG
frames (`packaging/macos/make_icns.py`, no tool of a Mac needed), and the microphone sentence macOS shows when a Mercury radio's sound card is first opened is in `packaging/macos/lproj/` in the nine languages of the page.
The Mach-O files that are nobody's program (`packaging/macos/sign_list.py`: not the launcher, which codesign would take for its bundle) and then the bundle are
signed ad hoc (`codesign --sign -`), from the inside out, which Apple silicon requires of code it runs and which is all
there is without an Apple developer account: the first open is a right-click and Open ([the manual](manual/install.md#macos)). `hdiutil` makes the disk image with the app and a link to Applications, lzma-compressed (ULMO: macOS 10.15 and newer; such an image is mounted outside the kernel). The app is for Apple silicon alone, because
python-build-standalone has no universal CPython; its file is `NeoAPRS-<version>-arm64.dmg`, named like the AppImage. `scripts/smoke-macos-app` tries the image, the window included; nobody on the project has a Mac, so the release workflow's `macos` job is where the app is built and started. The install kind is `macos-app`, told by the Python's prefix
being `Resources` of a bundle with its `Info.plist` (`neoaprs/cli/installkind.py`); the update window names the Mac's file and the steps, and the daemon does not replace the bundle itself yet
(`neoaprs/services/selfinstall.py` says why). `tests/test_macos_app.py` builds and runs the launcher on Linux against the venv's Python, prunes a made-up tree, makes the icon and reads the scripts' promises.

### The .deb

`scripts/build-deb` builds it from the wheel with no debhelper: the CPython of python-build-standalone for the architecture (pinned by version and SHA-256 in
the script), the locked dependencies as wheels for that platform (`uv pip install --python-platform`, so either architecture is made on either kind of machine),
the wheel, the files `packaging/deb/` holds (`control.in`, `postinst`, `postrm`, `copyright`, the `neoaprs` command),
`packaging/appimage/prune.py --python-only` for what is not run (as for the AppImage: also the shared libpython, the type stubs and `_dbm`), the bytecode of everything compiled in advance, and `dpkg-deb` with xz at level 9 (65 MiB to unpack, which a Pi Zero 2 W has). The result is the same bytes
each time for the same inputs (`SOURCE_DATE_EPOCH` is the last commit's time unless set). It carries the manual (`docs/manual/`), the README and the changelog
as documents, and Mercury (the tarball of `scripts/build-mercury --tar` for the architecture, in `/opt/neoaprs/tools/mercury`), whose program counts in the glibc the package asks for and whose
licences are named in `packaging/deb/copyright`.

Python is started with `-I`, so that a user's `PYTHONPATH` and user site are not mixed in. The upgrade restarts the service of each logged-in user with
`systemctl --user --machine=UID@.host restart neoaprs`, which writes nothing in their homes.

### The container image

`packaging/container/Dockerfile` installs the release's own .deb into Debian slim (pinned by digest) with the CA certificates and the time zones, as the user `neoaprs` (uid 1000) on the volume `/data`, with `NEOAPRS_CONTAINER=1` (the install kind `container`: `CONVENTIONS.md`, "Environment variables"), a health check that fetches the page on the loopback, and the OCI labels that tie the package to the repository. The .deb is bind-mounted for its install, so no layer keeps it. Nothing is compiled: an image is two native builds, amd64 on `ubuntu-26.04` and arm64 on `ubuntu-24.04-arm`, and a manifest of both.

`.github/workflows/container.yml` makes the published image `ghcr.io/oh2gba/neoaprs`. `scripts/release` starts it on the tag once the release is published (its step `image`); a release that the job token made does not start a workflow by its own event, so it is not started by `release: published`. Each architecture downloads its `neoaprs_<version>_<arch>.deb` with `SHA256SUMS` and its signature, checks them with `scripts/verify-download.py`, builds the image, proves it with `scripts/check-container` and only then pushes it by digest. The job `publish` makes the tags `X.Y.Z`, `X.Y` and, for the newest stable release, `latest` (a pre-release gets its own tag only), attests the build provenance in the registry and verifies it with `gh attestation verify`. The steps that log in and push run only when the run is on the tag it names and that release is published, so a run on a branch (a test) builds and checks and publishes nothing. The package is private until its owner makes it public once in its settings on GitHub.

`scripts/check-container IMAGE VERSION` proves an image on this machine's Docker: the user is not root, the version and the install kind; `ldd`, `mercury -V`, `mercury -z` and Direwolf's banner inside it (`--no-modems` for a .deb without them); the page answers, asks a device for the key, takes the key that the container's log says once, answers to `NEOAPRS_ALLOWED_HOSTS`; the health check holds; a KISS TNC over TCP stand-in (`neoaprs replay` inside the container) passes a frame; `neoaprs service` refuses; `docker stop` ends it in time; a second container on the same volume keeps the call and the key. It uses no device and no network of the host, and removes what it made.

What a container cannot show of the machine: Docker mounts an empty folder over `/proc/asound`, so the names of the sound cards are read from `/sys/class/sound` then (`alsa_card_names`). Docker resolves a `/dev/serial/by-id` link given to `--device` to its device (`DevicesFromPath` in moby's `daemon/pkg/oci/devices_linux.go`). Not tried here: a real USB TNC, a sound card and its keying through `--device`, Podman with `keep-groups`, SELinux hosts, a NAS's own Docker, NFS volumes (flock).

### The Windows installer

Inno Setup, `packaging/windows/neoaprs.iss`, per user with no administrator rights and no UAC prompt, and nothing done to the Windows Firewall: the Mercury it carries binds the loopback, so there is no rule to add or to remove (a block rule that an earlier version added stays, harmless). The tasks, the Start menu group and the uninstaller are
described for the user in [the manual](manual/install.md#windows). The uninstaller runs `neoaprs-app.exe --quit`, `neoaprs.exe stop` and
`neoaprs.exe service remove`, and installing over an older version runs the first two before Setup looks for files in use (its `PrepareToInstall`), so that the user is not asked to close the app and the daemon and the daemon ends cleanly; the same runs again right before the files are replaced, as the safety net. The app is `neoaprs-app.exe` and not
`NeoAPRS.exe`: Windows file names ignore case, and that would be `neoaprs.exe`, the console program.

### Update now

The update the daemon does itself, on a click of the page only (the command `update_now`), for the Windows installer and an AppImage (`neoaprs/services/selfupdate.py`,
`neoaprs/services/selfinstall.py`). The other kinds have the steps on the page (`ui/src/lib/update.ts`); the macOS app is among them for now, its disk image offered as a download (`neoaprs/updateasset.py`
names it), since swapping the bundle under a daemon that imports its modules lazily from it, and restarting the app through launchd, has not been tried on a Mac.

1. `update_now` names a version, which must be the one the update check announced (the `update` of `status`); the command goes over the page's socket, which only
   a page of this computer or one that has logged in with the access key has (`neoaprs/web/access.py`), like every command that changes the daemon.
2. The file for this copy (`neoaprs/updateasset.py`: `NeoAPRS-Setup-<version>.exe`, `NeoAPRS-<version>-x86_64.AppImage`), `SHA256SUMS` and `SHA256SUMS.sig` are fetched from
   `https://github.com/oh2gba/neoaprs/releases/download/v<version>/`. The address is built from the version alone, which must be digits and dots with an
   optional `-rc1`; nothing else of the version page's answer is used (its `url` is never downloaded). A download is https only and may be redirected only to
   `objects.githubusercontent.com` and `release-assets.githubusercontent.com`, where GitHub keeps the files (`neoaprs/updatedownload.py`); TLS is checked by
   the system's certificates. `SHA256SUMS` and its signature come first: a list whose signature does not hold, or that does not name the file once, installs nothing
   (the signature below).
3. The file is written as `<name>.part` while its SHA-256 is computed, with the percent in the topic `update` and `update_cancel` seen between two pieces. A
   SHA-256 that is not the one the signed `SHA256SUMS` gives deletes the file and installs nothing.
4. The installer of the kind puts it in place: on Windows the installer runs silently and detached from the daemon (`installer_argv`: `/VERYSILENT
   /SUPPRESSMSGBOXES /NORESTART /NOCLOSEAPPLICATIONS`, from `update/` of the data folder, where the installer of an earlier update is deleted first, the log in
   `update/install.log`, `/NEOAPRSRESTART=app` when the app holds its lock of the data folder, else `daemon`, and `/NEOAPRSDATA`);
   `packaging/windows/neoaprs.iss` ends the app and the daemon of that folder before it replaces a file and starts again what was running. An AppImage is made
   executable and renamed over the file it runs from (`$APPIMAGE`), the old one kept as `.old` (a hard link, else a copy); the daemon writes
   `neoaprs.restarting` and `neoaprs.stop` into the data folder, ends, and the process runs the file again with its arguments (`neoaprs/selfreplace.py`:
   `execv`, with `APPIMAGE_EXTRACT_AND_RUN=1` when `$APPDIR` is no mount point, an AppImage started with
   `--appimage-extract-and-run`, whose runtime takes the flag away; a file that cannot start puts the old one back). The new version deletes the note and the
   `.old` once it runs; the desktop app, which ends with its daemon, waits for it while the note is fresh. A folder the user cannot write offers no Update now.
   - **Mounted stays mounted.** The mount of an AppImage lives as long as the read end of a pipe that its runtime hands the program (`AppImage/type2-runtime`, `write_pipe_thread`): when the last
     holder closes it, the process that serves the mount ends, unmounts and removes the folder. So `$APPDIR` is asked while the descriptors are open, and they are marked close-on-exec, not closed: the
     exec lets go of them, and the mount is there for as long as the old program runs. Up to 0.20.1 they were closed first and the question came after: a mounted image was taken for an unpacked one and the
     new version ran from some 430 MB in the temporary folder, which is memory where `/tmp` is a tmpfs.
   - **Unpacked.** The runtime of an unpacked image waits for the program and removes its folder when that ends. The program that starts the new file is its child, so the old version's folder stays in the
     temporary folder, beside the new one, until NeoAPRS is stopped. The daemon does not remove it: the app's window, started from the same file, runs from the same folder.
   - **The page's port.** Beside `neoaprs.restarting` the daemon leaves `neoaprs.restart-port`, the port its page is served on, and the daemon that starts while that note is fresh (15 minutes) listens
     there before it looks at `web/port` or `--web-port` (`neoaprs/daemon.py` `kept_port`, `neoaprs/web/listen.py`): the open pages wait at that address, and the settings' port may have been taken, or
     come free, since the first start. A port that cannot be had is a warning, and the daemon listens as at any start. Both notes go once the daemon runs. Before it starts the Windows installer the
     daemon writes the port's note alone (the app there is ended by the installer, and is given no restart to wait for). A note is used, not an argument: the command line is the operator's or the
     service's and is repeated at every later start, and the installer builds its own. A daemon of 0.20.1 or before left no port; after its AppImage's restart the new daemon reads that run's page line
     from the log. Neither is believed further than it must be: the note is a small ordinary file of at most five digits (a link, a pipe or a longer file under its name is no note), an installer
     that could not be started takes it away again, and in the log only a whole line the daemon said itself counts, with the page's address on this computer (the words of a page line inside a
     packet's text name no port).
   - **The window.** The desktop app reads the address the daemon writes (`neoaprs-web.url`) every two seconds and loads the page at a new one (`neoaprs/desktop/session.py` `DaemonWatch`), for its own
     daemon and for one it attached to. Only the port may change: an address on another host than the one the window is on is not followed, whatever the file says. A page in a browser cannot follow to another port. An AppImage's app that started its daemon watches its own file too, and once the new daemon runs it ends as Quit would, leaves the daemon running and runs the new file in its own place with `--owns-daemon`, the owner of that daemon (`neoaprs/desktop/renew.py`); an app that attached to a daemon is left as it is.
5. Still running five minutes later, the update says it did not restart.

**The signature.** Update now believes `SHA256SUMS` only with the project's signature, so that whoever can publish a release on GitHub (a stolen account or token) cannot
make a copy of NeoAPRS install a file of his own. The key is an Ed25519 key whose secret half is in Bitwarden Secrets Manager, on no runner of GitHub; its public half,
the base64 of its 32 raw bytes, is `PUBLIC_KEY` of `neoaprs/updateasset.py`, the only place the program has it (`tests/test_updatesign.py` pins it). The release workflow
leaves the release a draft; `scripts/release` (the step sign) reads the key with `bws secret get` into memory, signs, uploads `SHA256SUMS.sig` (the base64 of the 64-byte
signature), checks it with the public key and publishes the release ([A release](MAINTAINING.md#a-release)). What is signed is the line `NeoAPRS SHA256SUMS v<version>`
followed by `SHA256SUMS` as it is (`signed_message`). The version is bound there and not in the list: the list stays exactly what `sha256sum --check --strict` and the
programs from before the signature read, and the version the check holds it to is the one Update now asked for, never one read from the downloaded bytes, so the signed list
of an older release offered as the newer one does not hold. The list must then name the file once, with no line that is not a checksum line (`signed_checksum`). Every way
this can fail (no signature, one that is not 64 bytes of base64, one made with another key or over another list or for another version, a list that is empty, names the
file twice or not at all) is the one problem `unverified`: the page says the update could not be checked and to download it from the project page, the log has the cause,
and the file is never downloaded. `scripts/verify-download.py` does the same check by hand for a downloaded file.

Programs installed before the signature (0.18.2 and older) know nothing of `SHA256SUMS.sig`: they fetch `SHA256SUMS` and the file and compare the SHA-256, as before, and
update to a signed release like to any other, since the list is unchanged (`tests/test_updatesign.py` reads a release's list with their reader). Once updated, a copy
believes only signed lists. `NEOAPRS_UPDATE_KEY` gives the end-to-end test a key of its own, and only together with the fake release of `NEOAPRS_UPDATE_FROM`.

The build provenance of the release's files (`gh attestation verify FILE --repo oh2gba/neoaprs`) is not checked, since it needs `gh`: it is a possible later
step. `NEOAPRS_INSTALL_KIND` (a simulated kind, for the screenshots) turns the last step into a rehearsal that deletes the file. `NEOAPRS_UPDATE_FROM` takes
the release folder of a fake server on `127.0.0.1` or `localhost` instead of GitHub's, only with a simulated kind or with `NEOAPRS_UPDATE_TEST=1` (the test
below); any other address is ignored. No unit test reaches the network: the downloads have a stand-in opener and the job a fake release
(`tests/support/fakerelease.py`).

#### Update now end to end

`scripts/update-e2e.py` is Update now with the real files of a release, on the release workflow's runners only (it installs and replaces files): in every dry
run and for every tag, so that an updater that does not work stops the release. The newer version is the same build with nothing changed but `VERSION`, the
patch number plus one and `-e2e` (`0.6.8-e2e` for 0.6.7): on Windows a second PyInstaller folder and installer from the build environment, for the AppImage
`scripts/build-appimage --retag FILE VERSION`, which unpacks the file, changes `VERSION` and packs it again with the pinned runtime.

1. The old version is put in place: the installer of the `windows` job, run silently with no task (no start at sign-in, no desktop shortcut), or the AppImage
   copied into a folder of its own, with a home folder of its own.
2. Its data folder (a temporary one, with a blank in its name) gets the settings a user would have: `serial/port` is a fake KISS TNC on the loopback (the
   one of `scripts/smoke.py`), `web/port` a port that the test itself holds while the old daemon starts, so that its page is on the next one, `update/url` the fake version page. The daemon is started with `NEOAPRS_UPDATE_TEST=1` and
   `NEOAPRS_UPDATE_FROM` set to the fake release server, which serves `v<version>/<file>`, `v<version>/SHA256SUMS` and `v<version>/SHA256SUMS.sig` like GitHub, the list signed with a key of the test's own, given to the daemon as `NEOAPRS_UPDATE_KEY`.
3. Over `/ws`, as the page does: the hello names the old version and the install kind, the TNC is connected and packets came, Update now is offered;
   `update_check` finds the new version, the test lets go of the port of the settings, `update_now` names the version, and the topic `update` is followed until the daemon closes the socket. It must reach
   `restarting` and never `error`, and the fake server must have been asked for `SHA256SUMS`, its signature and then the file.
4. A daemon must come up by itself, with its page on the port the old one served it on (not on the port of the settings, free by then), and say the new version in its hello, connect to the same fake TNC (the settings came from the data
   folder) and have at least the packets the old one had; the notes of the restart are gone from the data folder by then. On Windows the old daemon has ended with exit code 0, the installer's log (`update/install.log` of the
   data folder) has the silent command line of Update now and `Installation process succeeded`, the installed `neoaprs.exe` and Windows' list of programs say
   the new version, and `update/` holds that installer and its log alone (an earlier installer the test put there is gone). For the AppImage the same process
   goes on as the new version, the file in the same place is the new one (its SHA-256), executable, and neither `.old` nor `.part` is left beside it; and the new daemon runs the way the old one
   did, read from its own process (`$APPDIR` of the newest process of the file under the test's child): mounted in the run with FUSE, unpacked in the run with `--extract-and-run`.
5. After a stop, the log has the start and the end of the old version and then of the new one and ends with `NeoAPRS ended`, every setting is still there,
   and nothing else changed: on Windows the Run key, the Start menu entries, the desktop and `%LOCALAPPDATA%\NeoAPRS`, and no program of NeoAPRS or
   installer is left running; for the AppImage the home folder and the folder of the file.

On a failure the work folder (the logs, the data folder, the installer's log; not the installers and AppImages) is an artifact of the run,
`update-e2e-windows-logs` or `update-e2e-appimage-logs`.

With a release of 0.20.1 or before as the old file, `--known-old` says what is known of it and does not fail for it: its AppImage starts the new one unpacked though it was mounted, and on Windows it
leaves no note of the page's port. Without the flag, and for any later old version, each is a failure.

**The app in the place of the daemon.** `scripts/update-e2e.py appimage OLD NEW --app` (with `--extract-and-run` too) runs the same proof with the desktop app, the way a user runs the file: the old
version is started as `app --data DIR` with its window on the X server of `DISPLAY` (an Xvfb, with a session bus, as `scripts/smoke-appimage` starts it; an old version of 0.28 or before, whose window
is Qt's, on Qt's offscreen platform): the app's own logic runs, and the daemon it starts gets the test's environment through the app's. Unpacked, the app is started with `APPIMAGE_EXTRACT_AND_RUN=1` rather than the flag, which
the runtime takes away: the daemon the app starts is a run of the file itself, and the variable is what reaches it. The page's port is read from `neoaprs-web.url`, which the app follows. What is read of
the programs comes from their processes (`/proc`: the command line `python3 -I -m neoaprs app|run --data DIR`, `$APPDIR`, the program file, the sockets, `/proc/locks`, the mounts), and held besides
the daemon's proof:
1. Before the update the app runs its window and started its own daemon (`neoaprs-app.log`), one app and one daemon run on the data folder, mounted or unpacked as started, and the app's
   `neoaprs-app.pid`, `neoaprs-app.port` and `neoaprs-app.lock` are its own (its id, a socket it listens on, the lock it holds).
2. After it, the old app has run the new file in its own place: mounted, the same process goes on as the new app; unpacked, that process runs the new file's runtime and the new app is its child. The
   app's folder holds the new `VERSION` and its program file is in it, it runs mounted or unpacked as the old app did, it was started with `--owns-daemon` and its log says it owns its daemon; exactly one
   app and one daemon are left, the app's three files are the new app's, and the mounts in the temporary folder are those of programs that run (an old one that stays beyond 30 s is said, and held gone at the end). The home folder is held for NeoAPRS's own files alone (its data, its start at sign-in, its menu entries): the web view writes there as it runs, and what it wrote is said.
3. `app --quit` of the file ends the app and the daemon within its time with exit code 0, and the daemon's log ends with `NeoAPRS ended`.
4. No process of the test and no mount is left; what the temporary folder holds is said. Unpacked, the app, its daemon and `--quit` are three runs of one file that share one unpacked folder, which the
   first runtime to end removes: an exit code 1 with the runtime's own `Failed to clean up cache directory` is said, not failed.

An app of 0.20.2 or before has no restart as the new version. Whether an old app has it is asked of the program, not of its name (a build of 0.20.2's tree has it, the release 0.20.2 has not):
`app --owns-daemon --quit` on an empty folder, which such an app refuses as an unknown argument. With `--known-old` its app stays the old program, and the proof holds that the daemon came back as the
new version, that the app goes on, and that `app --quit` still ends both; without it, the refusal is a failure. The release workflow runs the daemon's proof; the app's is run by hand from a checkout
with a Python that has the tree installed (`.venv/bin/python scripts/update-e2e.py appimage OLD NEW --app --work DIR` under `dbus-run-session xvfb-run`), on a Linux with FUSE and WebKitGTK.

### The desktop app's tests

The logic runs with no toolkit (fakes of the window and the tray; `tests/README.md`). The web shell is tried against stand-ins for pywebview, pystray, `gi` and
pyobjc on each system's branch (where the real pystray is installed, the CI's jobs, its own code is read for what it asks of the tray's image). The real window
is tried by the smoke tests: `scripts/smoke-appimage` starts it on an Xvfb with a session bus, `scripts/check-installs --only appimage` on each desktop system
with WebKitGTK and without, and `scripts/smoke-macos-app` on GitHub's Mac. A real tray, real Wayland windows and a real WebView2 are what only a desktop can try.
The icon is `neoaprs/desktop/icon.png` (the tray and window of Linux and macOS) and `icon.ico` (the Windows programs and tray: pystray is given the file as it
is, so Windows picks the frame of the display's scaling and no imaging library is shipped; and the macOS icon made of it), made by `scripts/make-icon.py` with
every other raster icon of the page and the site, from the drawing of `ui/public/icons/icon.svg` (`tests/test_icon.py`). The app has one shell on all three
systems, pywebview on the system's own web view with pystray, because that view is already on the computer: nothing like a whole browser is carried, which
keeps the AppImage and the macOS app small, and one shell is one set of code and tests.

### The project page

`site/` is the project page, <https://neo.oh2gba.eu/> (uploaded there by `server/deploy.sh --site`, with `server/neo/`: the host's `.htaccess`, the page-view endpoint, Send logs and the sked board's endpoint), (the old address <https://oh2gba.github.io/neoaprs/> redirects there; `site/frequencies.json` is the list of suggested frequencies the HF radio's box shows, edited by hand and uploaded with the site, no release: at most five entries `{"band": "40 m", "dial": "7.0541 MHz USB"}`, shown by band, the longest first; a new band goes at the end, since a copy of 0.23.3 or older reads the first four): plain files (`index.html`, `style.css`, `site.js`, the icons and `shots/`), a system font
stack, no external file, tracker or framework, and a Content-Security-Policy that lets it load its own files only. `.github/workflows/pages.yml` publishes the
redirect of the old address (`packaging/pages-redirect/`), by hand. `robots.txt` and `sitemap.xml` are the site's own, and every picture has a `.webp` beside its `.png` (made with the thumbnails), which the page offers first. To look
at it: `python -m http.server --directory site`.

The screenshots are made by `scripts/screenshots.py`. It starts a daemon of its own on a temporary data folder, plays a day on the air into it
(`scripts/demoscene.py`: made-up calls round Helsinki, a car, a hiker and a boat moving, two weather stations, messages that are acked, retried or fail,
bulletins, email, the beacon, and objects, items and bulletins of your own) through a KISS TNC on a TCP port of the loopback (radio 1, while the day is played), and takes the shots with Chromium
at 1440 x 900 and 390 x 844, each in the light and the dark scheme (`NAME-dark.png`).

- The station of the shots has three radios, each of a Dummy type, which opens no device and makes up its own air: radio 1, the day's, becomes the Dummy packet radio "2 m" (what it carried stays on it; the day's frames stay
  its own), and the Dummy Mercury radio "40 m" and the Dummy LoRa radio are added (`neoaprs db radios add`) before any daemon of the shots starts. No shot uses the Mercury or the Direwolf type, which would start a
  modem on the machine's sound card (the script refuses them). The Dummy worlds come with every daemon of the shots: the HF cities' first beacons within two minutes of its start, the LoRa stations' within a minute.

- They go to `site/shots/`, with `thumbs/` for the gallery and `og.png` for the link preview. `map`, `weather`, `messages`, `beacon`, `objects`, `bulletins` and
  `setup` are copied to `docs/screenshots/` for the README.
- The close-ups of the delivery chain (`chain.png`, `chain-failed.png`) are taken at twice the pixels.
- The "NeoAPRS `<version>`" beside Check now is hidden in every shot (an inline style sheet the script adds to the page; the space stays, so nothing moves), so that a release by itself makes no shot old: the shots are retaken when the page changes in a way they show. The one shot that names versions is `update.png`: the made-up newer one, which the script makes from `VERSION` (the patch number plus one) and not from a constant kept by hand, and the installed one in the dialog's "You have NeoAPRS ...".
- `update.png` is taken from a second daemon of its own on a copy of the data folder: a version page on the loopback says that newer version is out and `NEOAPRS_INSTALL_KIND` plays a Windows install, so that **Update now** is offered (and would only rehearse). `beacon-de.png` is the My station tab of a browser that speaks German. `beacon-rx.png` and `phone-beacon-rx.png` are taken from another daemon of its own on a copy of the data folder with `station/transmit` set to `false` and `beacon/interval_min` set to `0` (receive only, with the RX only switch on the warn plate at the top right, and the beacon off: the beacon status reads Beacon off and what belongs to the beacon is grey). `nearby.png` is the Nearby tab with the digipeater OH2RCH-2 selected, its range circle fitted on the map. `beacon-gps.png` is the My station tab of a moving station: a daemon of its own on a copy of the data folder with `gps/source` `gpsd`, `gps/host` the address of a `neoaprs gps-replay` that the script starts on the loopback (gpsd's port 2947 when it is free, else any free one) and `beacon/interval_min` 30 (On, SmartBeaconing), taken about 80 seconds after the start, when the car has made its first turn. `stations-hf.png` is the Stations table over a map zoomed out to Warsaw once the six made-up stations of the HF radio have beaconed, each row tagged with its radio (2 m, 40 m); `stations-menu.png` waits until the table has stations of each of the three radios, and `packets.png` until the log has frames of each. `hf-tests.png` is the HF tests tab with two planned tests and the Monitor card over the map, from a daemon of its own on a copy of the data folder whose update check is on: it reads the board from a server on the loopback that the script serves (`NEOAPRS_SKEDS_URL`; two tests to come on 40 m by two of the day's cast), and a version page on the loopback says this version is the latest (`NEOAPRS_NO_DEVICES` shuts every other door). The Dummy HF radio has no scope, so the waterfall is made up in that shot's browser: its socket is told the radio has one, and its rows are made by the script with the daemon's own frames (`scope_page`). `settings-hf.png` is the Radio group with the HF radio's box opened by its arrow, and `settings-tnc.png` the Radio group: the three boxes and Add radio. `station-details.png` is the card of a station that runs a Kenwood TH-D74 (the destination call `APK004` of the made-up day) with Details open. Every daemon of the shots is given a search pattern that matches nothing (`NEOAPRS_SERIAL_PATTERN`), so that no serial port of the machine is ever opened.
- The three Settings shots (`settings.png`, `settings-tnc.png`, `settings-web.png`) end on a whole group of the tab, so that no row is cut at the edge of the panel: the script scrolls the group they are about to the top of the panel (the tab gets room at its end for that) and does not draw the first group that would not end in the view (the panel's own colour shows below the last whole one); a shot scrolled to a box inside a group (`settings-hf.png`) is not cut.
- The 760 px panel of the shots holds all ten tabs, also with the badges of the made-up day; the tab bars of the narrower panels (560 and 640 px) have the More button, and a phone's has the Map button, the tabs that fit and More.
- The network access is on in the demo folder with a key made at random for the run, and the Settings shot shows a made-up key and the phone code of a made-up address and that key (the symbol `shown` of
  `ui/src/lib/qr.fixture.json`) instead of the daemon's own.
- The street map is copied from `data/basemap.pmtiles` (or `--basemap`), which is only read. A run into `site/shots/` or with no `--only` refuses to start without it (a worktree has no `data/`: name the file with `--basemap`), so that the site's shots are never drawn on the placeholder map.
- A run with no `--only` makes everything: every shot in both schemes, their thumbnails and WebP copies, `og.png`, the README's copies, and the `width` and `height` of the pictures of `site/` from their files. A run with `--only` makes the thumbnails and WebP copies of the shots it took, and `og.png` when `map` is one of them; a shot asked for and not taken keeps its earlier copies. At the end it says what of `site/shots/` and `docs/screenshots/` it did not write and why (not asked for, a shot whose daemon did not come up, or one that failed), which picture of `site/` is still declared at another size than its file, and what it never makes (the icons, GitHub's link preview); a run with no `--only` that leaves anything exits 1. `--check` takes nothing: it says what is missing and which picture is declared at another size than its file (`tests/test_scripts.py` holds it on the tree).

```bash
uv run --with playwright --with pillow python scripts/screenshots.py                    # all of them
uv run --with playwright --with pillow python scripts/screenshots.py --only map messages
uv run --with playwright --with pillow python scripts/screenshots.py --chromium PATH --no-sandbox   # a browser Playwright did not install
python scripts/screenshots.py --check                                                        # no browser: every shot's files, and the sizes the site declares
```

## The support bundle

A user with a problem sends one zip ([the log and the support bundle](daemon.md#the-log-and-the-support-bundle) says what is in it; the manual's [support.md](manual/support.md) is for the user). The parts, all in the delivery layer except the SQL:

| module | what it is |
|---|---|
| `neoaprs/cli/supportbundle.py` | the zip as a file: the name, the deflate writing under a temporary name, the secrets taken out of every member, the log files and their budget |
| `neoaprs/cli/supportgather.py` | the gatherers, each a function that returns the text of a member: settings, logs, the doctor, the database, the packets, the journal |
| `neoaprs/cli/supportsummary.py` | `summary.txt`: `Facts` (what was found; any part may be missing) and its layout, and the warnings and errors of a log in groups of the same message |
| `neoaprs/cli/supportreadme.py` | `README.txt`, with the one line for each file (`FILE_HELP`) and what is left out |
| `neoaprs/cli/supportmake.py` | `make_bundle` runs the gatherers (a failed one is `<name>.error.txt`), finds the Desktop and starts the file manager; the daemon, the command and the tray all call it |
| `neoaprs/cli/supportcmd.py` | `neoaprs support` |
| `neoaprs/cli/systemdescription.py` | the system's name for `summary.txt` and for the daemon's second line of the log, apart so that the daemon does not load the modules above to say it |
| `neoaprs/supportsql.py` | the statements, read-only (a home of SQL in `tests/test_architecture.py`) |
| `neoaprs/web/supporthandler.py`, `supportstate.py` | `POST /support/bundle`, and `state.json` from the running parts |
| `neoaprs/web/supportsend.py`, `neoaprs/updatefetch.py` (`post_form`) | `POST /support/send`: the same bundle posted with the note to the project's server (`SUPPORT_URL` of `neoaprs/versions.py`) |
| `neoaprs/web/pageerrors.py`, `supportwire.py`, `browser.py` | `page_error`: the log line, the rate limit and the ring of 100; the command's model; the browser's name from its `User-Agent` |
| `neoaprs/cli/uncaught.py` | what escapes a thread, the main thread and the event loop is logged |

To make a bundle while developing: `.venv/bin/python -m neoaprs support --data ./data --out /tmp` (no daemon needed, none harmed; add `--show` to open the folder). From a running daemon, with the state of its parts:
`curl -s -X POST -H 'Content-Type: application/json' -d '{"page": {}}' http://127.0.0.1:7303/support/bundle -o support.zip`. `tests/support/supportdata.py` makes a data folder for a test (a migrated database with settings and packets, logs). A new part of the bundle is a gatherer
in `supportgather.py`, a step in `collect` of `supportmake.py` and a line in `FILE_HELP`; one that can fail must be a step, so that its failure is a file and not the end of the bundle. The tests are `tests/test_support_bundle.py` (the builder), `tests/test_support_web.py`
(the endpoint and `page_error`) and `tests/test_support_cli.py` (the command, the tray, the log lines, what escapes); the Start menu entry is held by `tests/test_release.py` and checked on Windows by the release workflow.

**Send feedback / logs and its server.** The page's Send feedback / logs ([daemon.md](daemon.md#the-log-and-the-support-bundle)) posts the bundle to `server/neo/support/send.php` on the project's web host (`https://neo.oh2gba.eu/support/send.php`, uploaded with the rest of `server/neo/` by `server/deploy.sh --site`). `tests/test_support_send.py` tests the daemon's side against a fake server of the loopback (`tests/support/fakesupportserver.py`, which reads the multipart form; `NEOAPRS_SUPPORT_URL` points the daemon at it; with the file, with the one that was downloaded, and the note alone), and `tests/test_support_php.py` the endpoint under `php -S` with the mail stubbed (a function `support_send_mail` defined before the page runs; skipped without `php`). The endpoint:

- takes a POST of multipart/form-data (`bundle`, `note`, `call`, `version`, `platform`) and answers JSON, `{"ok": true, "ref": ...}` or `{"ok": false, "reason": ...}`: `405 method`, `413 too_large` (a body over 10 MB is refused from its Content-Length, before anything is read, and so is a file over 10 MB; `server/neo/support/.user.ini` sets PHP's `upload_max_filesize` and `post_max_size` for the folder to 10 and 11 MB: the logs of a bundle are cut to 12 MB of text, which weigh 1 to 2 MB zipped for a real log and 7 MB for the least compressible one), `429 rate` (also when the folder is full), `400 bad_request` or `not_a_bundle`, `500 storage`;
- takes the file for a bundle when it starts with the zip's magic bytes and its list of members, read from the central directory without any zip extension, has `summary.txt` and only names a bundle has (`FILE_HELP` of `neoaprs/cli/supportreadme.py`: the files by name, `logs/NAME`, `NAME.error.txt`);
- cleans what the person's page said: the call to letters, digits and dashes (12), the version and the platform to plain characters, the note to valid text without control characters, 2000 characters at most;
- takes a form with no file at all and no `bundle` for the note alone (the person took the file off in the dialog): the note must have words (`400 bad_request` without), `REF.json` is kept without a zip and says `"file": false` (size 0), and it is counted and bounded as a file is; a `bundle` that is a text field, a file under another name, or a note in a body that is not multipart/form-data, is still a bad request;
- keeps `REF.zip` and `REF.json` (time, call, version, platform, file, size, note; written last, so that its presence says the pair is whole) in `private/support/` of the site (`SUPPORT_DIR` moves it), a folder Apache never serves (`server/neo/private/.htaccess` and a rule of `server/neo/.htaccess`; the endpoint writes a `.htaccess` into the folder too); the reference is `NEO-YYYYmmdd-HHMM-XXXX`, four random hex digits;
- holds a sender to 5 stored files an hour (60 in all) by a hash of its address (an IPv6 address by its first 64 bits) under a salt kept in the folder; only a request that stores a file counts against that shared limit, a request refused as no bundle counts only against its own address (20 an hour, `429 rate`); `rate.json` holds only hashes and the times of the last hour (what is older is written out at the next request, whatever it is), and the address is written nowhere;
- bounds the folder: 200 MB and 300 references, a bundle with its json or the json of a note alone (a file that would pass either is answered `429 rate`, and `private/logs/support.log` says the folder is full; one mail tells the project the first time, and a `full.flag` in the folder keeps it from being mailed again until a file is stored; counting the folder and storing the file are one step under a lock, `store.lock`, so that uploads at the same moment cannot pass the cap together), and at each accepted upload it removes the `NEO-` files that are older than 30 days, so that `server/support-fetch.sh` has 30 days to bring a file;
- sends one plain mail to neo@oh2gba.eu with `mail()` as the status application does (`From: NeoAPRS <noreply@oh2gba.eu>`): the subject has the reference and the cleaned call, the body the reference, call, version, platform, size, time and the note; the call and the note cannot reach a header, and the zip is not attached. For a note alone the subject is `NeoAPRS message REF from CALL` in the place of `NeoAPRS logs ...`, the first line says `A NeoAPRS message was sent, without the support file.`, and there is no size. A mail that fails is a line in `private/logs/support.log` (where the host's rules put an application's log, capped at 256 KB) and the upload still succeeds.

`server/support-fetch.sh` brings the files that are new to `server/support/` (not in git) over SFTP with the account of `deploy.sh`, and prints each with its note (a note alone is its json only, shown with "no file": no zip is asked for it; `tests/test_support_fetch.py`, with a stand-in for curl); `--list` shows what the server holds. Nothing is deleted on the server by it: the endpoint removes a file after 30 days.

**The sked board and its server.** The HF tests tab (the page's name for the sked board) posts to `server/neo/api/v1/skeds.php` (`https://neo.oh2gba.eu/api/v1/skeds.php`, uploaded with the rest of `server/neo/`), and every reader takes the board from the static file the endpoint writes, `https://neo.oh2gba.eu/skeds.json`, beside `frequencies.json` in the root of the site but never in `site/` (a deploy would upload it over the live board, so `server/deploy.sh` refuses to start while `site/skeds.json` exists; `robots.txt` leaves it out). `tests/test_skeds_php.py` tests the endpoint under `php -S` in a folder laid out as the site is (skipped without `php`). The endpoint:

- takes a POST of `application/json` (415 for any other type), at most 2048 bytes (413 `too_large` from the Content-Length before anything is read, and a body without one is read only to the limit): `{"action": "add", "token", "call", "from", "to", "dial", "note"}` answers `{"ok": true, "id": ..., "board": ...}`; `{"action": "remove", "token", "id"}` and `{"action": "refresh"}` answer `{"ok": true, "board": ...}`; the board is the body of `skeds.json`, `{"v": 1, "written", "closed", "skeds": [{"id", "call", "from", "to", "dial", "note"}]}`, sorted by `from`, at most 100 rows, no token and no hash of one;
- refuses with `{"ok": false, "reason": ...}` and the status that says it: `405 method`, `400 bad_request` (a call that is not an amateur call with its SSID, a dial not of the form `7.0541 MHz USB`, a time not of the form `2026-11-14T18:00:00Z` or one that does not exist, `to` not after `from`, a token not of 32 hex digits, an id not of 12), `429 rate`, `403 closed` (the board is closed, or the call is blocked), `403 not_yours`, `409 call_full` (five planned tests for one call whatever its SSID; a sked with the times and dial of one of them joins it), `409 full` (five skeds to come for one token, ten for one call whatever its SSID, a hundred in all), `422 past`, `422 too_long` (over 24 hours), `422 too_far` (a start over 30 days ahead), `500 storage`; only the server's clock decides;
- cleans the note to one line of letters, marks, digits, punctuation, printable ASCII and plain spaces, 80 characters at most (control and invisible characters, bidirectional overrides and symbols beyond ASCII removed); the same sked posted again under the same token is answered with its id;
- keeps each sked as `ID.json` (with the SHA-256 of its token and the time it was posted) in `private/skeds/` of the site, written to a `.part` and renamed, and every change under the one lock (`private/skeds/lock`); at every write the ended skeds, the skeds of a blocked call and any file that is not a sked of ours are removed and the board written again (`skeds.json.part`, renamed; `server/neo/.htaccess` refuses a `.part`);
- holds an address to 10 adds an hour (60 in all) by the hash of the address under a salt of the folder, as Send logs does; an add counts once it is well formed and within the times, a remove with a wrong token and a remove of an id that is gone count as an add, a remove with the right token and a refresh do not (a flood cannot keep the moderator from making the board again), and a refresh writes `skeds.json` only when its rows or `closed` have changed.

`server/skeds.sh` moderates it over SFTP with the account of `deploy.sh`: `--list` (every stored sked with the first digits of its token's hash, so the skeds of one installation are seen together), `rm ID...` and `rm --since TIME`, `close` and `open` (the file `closed`: every add answers `closed` and the board says `"closed": true`), `blocked`, `block CALL` and `unblock CALL` (`blocked.txt`, one call on each line; a call without an SSID blocks every SSID of it); every change ends with a refresh, so the board says it at once.

**The chat and its server.** The chat of the HF tests tab is a second endpoint in the same style, `server/neo/api/v1/chat.php`; what both endpoints share (the JSON answer, the request, the rate limit, the lock, the call and the block list, a line of text, a file written whole) is in `server/neo/private/endpoint.php`, which they require and Apache never serves. A line is `{"action": "say", "token", "call", "text"}` (at most 1024 bytes; the text one line of at most 200 characters without control and invisible characters, `chat_texts` of the vectors); the endpoint keeps the lines in `private/chat/lines.json` with the hash of the token and the next id, and writes `chat.json` in the root of the site, `{"v": 1, "written", "closed", "lines": [{"id", "at", "call", "text"}]}`: the newest 100 lines, ids growing by one, no token. Both files are written to a `.part` and renamed under one lock, so two writers lose no line and a reader never gets half a file. The brake is 6 lines a minute from one address and 200 a minute in all, and the daemon notifies of new lines at most once a minute. `server/deploy.sh` refuses a `site/chat.json` as it does the board; `server/chat.sh` closes and opens the chat, takes a line out (`removed.txt`), and blocks a call through the board's `blocked.txt`. `tests/test_chat_php.py` tests it under `php -S`.

How the daemon knows that the chat changed: Apache serves `chat.json` with a fingerprint of the file (the `ETag`) and the time it was written (`Last-Modified`). Every 15 seconds the daemon asks again, sending back the two it last saw (`If-None-Match`, `If-Modified-Since`); while they still match, the web server answers 304 with no body, which costs next to nothing. A host that sends no ETag is asked by the time alone; one that sends neither is downloaded whole, and the chat counts as unchanged while its `written` and its newest id are the ones of the last download. The wait is jittered by a fifth either way, so installations do not ask in step, and doubles up to ten minutes while the server does not answer. Lines of others newer than the newest seen (the row `update/chat_seen`) notify once for one reading.

## What is in the folder

- `neoaprs/`: the daemon, in the layers of [`docs/ARCHITECTURE.md`](ARCHITECTURE.md). `neoaprs/web/` is the page's server and the wire models; `neoaprs/cli/`
  the `neoaprs` command; `neoaprs/desktop/` the desktop app; `neoaprs/services/` the stateful parts; `neoaprs/page/` the committed build of the page, package
  data of the wheel; `neoaprs/samples/` the sample capture.
- `ui/`: the Vue 3 source of the page; `ui/src/protocol/` is generated.
- `tests/`: the suite (`tests/README.md`). `tests/support/` is what the tests are built from, `tests/safety/` the tests of the database actor, `tests/fixtures/`
  the captured frames and streams of the radio and the parser's cases. `tests/realmodems/` runs five daemons with the real modems on virtual cables, in
  `.github/workflows/realmodems.yml` only (`docs/realmodems.md`). `tests/browser/` is the browser suite, collected only by
  `scripts/check --stage browser` ([The browser suite](#the-browser-suite)).
  `tests/realrig/` starts the shipped rigctld on Hamlib's Dummy (marker `realrig`), skipped where it was not built.
- `scripts/`: the tools (the table above).
- `docs/`: the documents (`docs/README.md` is the index): `docs/manual/` the manual for the person who runs NeoAPRS, `docs/RADIOS.md` the radio guide, this
  file, `docs/daemon.md`, `docs/ARCHITECTURE.md`, `docs/MAINTAINING.md`, `docs/mercury.md` (where every number NeoAPRS fixes for the Mercury modem comes from), and `docs/screenshots/` the pictures of the front page.
- `.github/`: the workflows `ci.yml`, `release.yml`, `audit.yml` (the weekly audit) and `pages.yml`.
- `site/`: the project page.
- `masterclass/`: the Masterclass, slide decks that explain APRS; `tools/build_site.py` makes the site's copy under `site/masterclass/`.
- `server/`: the version page that the update check asks, on the project's web host: `version.php`, `latest.php` (the latest release), `log/.htaccess` (the logs and the cache are not served),
  `deploy.sh` (uploads those files and nothing else, and of the folders only what git tracks), `usage-report.sh` (fetches the logs and counts the starts per day, version and system, and the installations by their id; requests with id 0, which a run from the source tree or a test machine sends, and the numbers of the owner's ignore list are left out and said in a line each; see below), `support-fetch.sh` (fetches the support files that Send logs stored, `neo/support/send.php`), `skeds.sh` (moderates the sked board of `neo/api/v1/skeds.php`), `chat.sh` (moderates the chat of `neo/api/v1/chat.php`) and `psalm.xml` (the settings of Psalm for the stage `security`; not uploaded).
  **Your own runs are not counted.** A run from the source tree and a run on a database with `neoaprs db set update/not_counted true` send `id=0`; `usage-report.sh` leaves them out of every count and says how many they were. The numbers sent before that existed are taken out with an ignore list: a plain file of ids, one to a line, `#` starting a comment, blank lines, CRLF line ends and a byte-order mark allowed, read when it is there from `--ignore FILE`, else from `usage-ignore` in the folder of the `.secrets` file. It is the owner's own file outside the repository: git does not track it and `deploy.sh` does not upload it. The number of an installation is its row `update/install_id`: on that machine `neoaprs db get update/install_id` prints it. `usage-report.sh --local` reports on the logs already fetched and needs no `.secrets` file. `version.php` logs `0` as it is and does not hand it to the status application, so the status page does not count it either. Until that `version.php` is deployed the server writes `-` for it and hands the status application an empty key: the report counts such a request as one without an id.
- `packaging/`: what the release is made from besides the package: `windows/`, `appimage/`, `macos/` (the launcher, `Info.plist.in`, the icon maker, the list of what is signed by itself and the microphone sentence in nine languages), `deb/`, `mercury/` (the five patches and the one C file of the Mercury build) and `ci/` (the Dockerfile of the container `scripts/check-in-container` runs the suite in, and `runner.json`, the GitHub runner it and the workflows follow).
- `systemd/`: the notes on the unit (`systemd/README.md`); the unit itself is the template `neoaprs/cli/neoaprs.service`.
- `.gitattributes`: LF line ends in every checkout (a Windows checkout would otherwise break the tests), the binary files marked.
- `.git-blame-ignore-revs`: the commits that only reformatted the code, so that `git blame` skips them (`git config blame.ignoreRevsFile .git-blame-ignore-revs`).
- `hatch_build.py`: the build hook that adds encrypted messages to a wheel when it is built with `NEOAPRS_ENCRYPTION=1` ([above](#encrypted-messages-are-a-build-switch)); off by default.
- `.gitleaks.toml` and `osv-scanner.toml`: what the security checks set aside, each entry with its reason: the made-up values the secret scan meets in the commits, and the advisories that cannot reach NeoAPRS with the day each entry ends ([`docs/security-checks.md`](security-checks.md)).
- `LICENSE`: the GNU General Public License, version 3 (`pyproject.toml` says `GPL-3.0-or-later`).
- `CONVENTIONS.md`, `PROTOCOL.md`, `ROADMAP.md` and `CHANGELOG.md`: how the code is written, the wire protocol (generated), what is planned, and what each
  release changed. `pyproject.toml` and `uv.lock` are the only list of dependencies.
- `data/` (not in git): the live data folder of a run from this folder.

## Tests and real devices

The tests never open a serial device: `tests/conftest.py` points the search at a path that matches nothing (`NEOAPRS_SERIAL_PATTERN`), and the guards of
`tests/support/guards.py` refuse any device of a serial driver. They never start the Mercury or the Direwolf built into this checkout's `.venv/tools` either, nor those of the main checkout when the
tests run in a worktree of it: a test's radio finds no shipped program, and a start that names one in any way (its path, its cwd, `executable`, the PATH, a shell line) fails. Only the tests of the real Direwolf
start theirs, and only on a configuration whose audio is `null`, `stdin` or `udp:PORT` and that has no PTT line, no serial port and no APRS-IS server. No test connects to a port of this machine where a real modem may listen (Direwolf's 8001 and 8000, Mercury's 10000, the
ports NeoAPRS's Direwolf and Mercury try): the made-up modems run from port 20000 up. No test runs the default alert command or reads the machine's journal. A daemon started by hand for a look at the page is
`scripts/demo-daemon`, which runs it under `NEOAPRS_NO_DEVICES=1`; one started by hand for a test, outside the suite, gets `--port socket://...` (a fake TNC, `neoaprs replay`) or a `serial/pattern`
that matches nothing: a fresh data folder otherwise searches every serial port of the machine, and some boards reset when their port is opened. Everything about the suite is in [`tests/README.md`](../tests/README.md).
