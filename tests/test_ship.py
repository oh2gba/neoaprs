"""scripts/ship makes a release in one command from the tree it stands in, and goes on where it stopped. It runs for
real on a clone of a made-up repository with a bare origin, a fake `gh`, a fake `bws`, fake private commands (a
ship.toml of the test's own) and fake stand-ins for scripts/check, the page's build, the release's database and the
pin. Nothing reaches the network."""

import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from tests.test_release_script import (  # noqa: F401  (downloads is a fixture)
    ASSETS,
    CONTENTS,
    SCRIPT,
    SECRET_ID,
    SUMS,
    TAG,
    VERSION,
    Rig,
    downloads,
    make_executable,
)
from tests.support.ptyline import posix_only

pytestmark = posix_only

ROOT = Path(__file__).resolve().parent.parent
SLOW = "runs scripts/ship to its end, a process with fakes of its own"
INSTALLER = f"NeoAPRS-Setup-{VERSION}.exe"
PREVIOUS = "NeoAPRS-Setup-0.9.0.exe"

FAKE_GH = '''#!{python}
"""A gh that keeps the runs, the release, the previous release and the caches in {state}, and logs each call to {log}."""
import json, os, subprocess, sys
STATE, LOG, ORIGIN, TAG = "{state}", "{log}", "{origin}", "{tag}"
args = sys.argv[1:]
open(LOG, "a").write("gh " + " ".join(args) + "\\n")
s = json.load(open(STATE))
def save(): json.dump(s, open(STATE, "w"))
def flag(name): return args[args.index(name) + 1] if name in args else None
def fail(text, code=1):
    sys.stderr.write(text + "\\n"); sys.exit(code)
def new_run(workflow, sha, branch, event):
    n = 100 + len(s["runs"])
    run = {{"workflow": workflow, "databaseId": n, "status": "queued", "conclusion": "", "attempt": 1, "headSha": sha,
           "headBranch": branch, "event": event, "url": "https://github.invalid/runs/%d" % n}}
    s["runs"].append(run)
    return run
def plan_of(run):
    plans = s["plans"]
    return plans.get(run["workflow"] + ":dispatch") if run["event"] == "workflow_dispatch" and run["workflow"] + ":dispatch" in plans else plans.get(run["workflow"], [])
def find(run_id): return next(r for r in s["runs"] if str(r["databaseId"]) == run_id)
if args[:2] == ["auth", "status"]:
    sys.exit(0 if s["auth"] else 1)
if args[:2] == ["run", "list"]:
    workflow, sha, branch, event, status = flag("--workflow"), flag("--commit"), flag("--branch"), flag("--event"), flag("--status")
    if sha is not None and len(sha) != 40:
        fail("--commit needs the full sha")
    found = [r for r in s["runs"] if r["workflow"] == workflow and sha in (None, r["headSha"]) and branch in (None, r["headBranch"])
             and event in (None, r["event"]) and status in (None, r["status"])]
    key = "%s %s %s" % (workflow, sha, branch)
    s["looks"][key] = s["looks"].get(key, 0) + 1
    lazy = (sha or (branch or "").startswith("v")) and event != "workflow_dispatch" and status is None
    if not found and lazy and s["looks"][key] > 1 and s["plans"].get(workflow):
        found = [new_run(workflow, sha or "", branch or "master", event or "push")]
    save(); print(json.dumps(found)); sys.exit(0)
if args[:2] == ["run", "watch"]:
    run = find(args[2]); plan = plan_of(run)
    run["status"], run["conclusion"] = "completed", plan[min(run["attempt"], len(plan)) - 1]
    if run["workflow"] == "release.yml" and run["headBranch"] == TAG and run["conclusion"] == "success":
        s["release"]["made"] = True
    save(); sys.exit(0 if run["conclusion"] == "success" else 1)
if args[:2] == ["run", "view"] and "--log-failed" in args:
    print("python\\tpytest\\t2026-12-10T08:00:00Z FAILED tests/test_x.py::test_it - assert 1 == 2"); sys.exit(0)
if args[:2] == ["run", "view"]:
    run = dict(find(args[2]))
    run.setdefault("jobs", [{{"name": "python", "conclusion": "failure", "steps": []}}] if run["conclusion"] == "failure" else [])
    print(json.dumps(run)); sys.exit(0)
if args[:2] == ["run", "rerun"]:
    run = find(args[2]); run["attempt"] += 1; run["status"] = "queued"; run["conclusion"] = ""; save(); sys.exit(0)
if args[:2] == ["run", "download"]:
    folder = os.path.join(flag("-D"), "release-files"); os.makedirs(folder, exist_ok=True)
    for name, text in s["release"]["files"].items():
        open(os.path.join(folder, name), "w").write(text)
    sys.exit(0)
if args[:2] == ["release", "download"]:
    tag, name = args[2], flag("--pattern")
    if tag == TAG:
        if not s["release"]["made"]:
            fail("release not found")
        files = dict(s["release"]["files"], **({{}} if s["release"]["draft"] else s["release"]["after_publish"]))
    else:
        files = s["previous"]
    if name not in files or flag("--output") != "-":
        fail("no assets match the file pattern")
    sys.stdout.buffer.write(files[name].encode()); sys.exit(0)
if args[:2] == ["release", "upload"]:
    path = args[3]; name = path.rsplit("/", 1)[-1]
    s["release"]["files"][name] = open(path, encoding="ascii").read()
    s["release"]["assets"] = sorted(set(s["release"]["assets"]) | {{name}})
    save(); sys.exit(0)
if args[:2] == ["release", "edit"] and "--draft=false" in args:
    s["release"]["draft"] = False; save(); sys.exit(0)
if args[:2] == ["release", "view"]:
    if not s["release"]["made"]:
        fail("release not found")
    print(json.dumps({{"tagName": args[2], "isDraft": s["release"]["draft"], "isPrerelease": False, "url": "https://github.invalid/releases/" + args[2],
                      "assets": [{{"name": n, "url": s["base"] + "/download/" + n}} for n in s["release"]["assets"]]}})); sys.exit(0)
if args[:2] == ["workflow", "run"]:
    ref = flag("--ref")
    sha = subprocess.run(["git", "-C", ORIGIN, "rev-parse", ref], capture_output=True, text=True).stdout.strip() if ref == "master" else ""
    new_run(args[2], sha, ref, "workflow_dispatch")["inputs"] = [a for a in args if a.startswith("tag=")]
    save(); sys.exit(0)
if args[:2] == ["cache", "list"]:
    print(json.dumps(s["caches"])); sys.exit(0)
if args[:2] == ["cache", "delete"]:
    s["caches"] = [c for c in s["caches"] if str(c["id"]) != args[2]]; save(); sys.exit(0)
if args[:1] == ["api"]:
    answer = s["api"].get(args[1])
    if answer is None:
        fail("gh: Not Found (HTTP 404)")
    if answer != "204":
        print(json.dumps(answer))
    sys.exit(0)
fail("fake gh: no such command: " + " ".join(args), 2)
'''

# The private commands: each logs its name and arguments; a flag file of the test makes one fail.
PRIVATE = {
    "deploy": 'echo "deploy" >> "{log}"\n[ -e "{tmp}/deploy-fails" ] && exit 1\nexit 0',
    "hold": 'echo "hold $*" >> "{log}"\n[ -e "{tmp}/hold-fails" ] && exit 1\nexit 0',
    "unhold": 'echo "unhold" >> "{log}"\nexit 0',
    "winvm": 'echo "winvm $*" >> "{log}"\n[ -e "{tmp}/winvm-fails" ] && [ "$1" = --install ] && exit 1\nexit 0',
    "signing-env": f'echo "export BWS_ACCESS_TOKEN=made-up"\necho "NEOAPRS_SIGNING_SECRET_ID={SECRET_ID}"\necho "OTHER=not taken"',
}


def page_hash(page: Path) -> str:
    digest = hashlib.sha256()
    for file in sorted((p for p in page.rglob("*") if p.is_file()), key=lambda p: p.relative_to(page).parts):
        digest.update(file.relative_to(page).as_posix().encode() + b"\0" + file.read_bytes() + b"\0")
    return digest.hexdigest()


def completed(workflow: str, number: int, conclusion: str, jobs: list[dict[str, str]] | None = None) -> dict[str, Any]:
    run = {
        "workflow": workflow,
        "databaseId": number,
        "status": "completed",
        "conclusion": conclusion,
        "attempt": 1,
        "headSha": "0" * 40,
        "headBranch": "master",
        "event": "schedule",
        "url": f"https://github.invalid/runs/{number}",
    }
    if jobs is not None:
        run["jobs"] = jobs
    return run


class ShipRig(Rig):
    """The made-up repository of tests/test_release_script.py with what ship needs beside it; v0.9.0 is the tag of
    the commit that has all of it, so nothing of the page or the packaging changed since the last release."""

    def __init__(self, tmp: Path, base: str) -> None:
        super().__init__(tmp, base)
        self.private = tmp / "private"
        self.state_home = tmp / "state" / "neoaprs" / "ship"
        self.config = tmp / "config" / "neoaprs" / "ship.toml"
        self.env = {k: v for k, v in self.env.items() if k != "NEOAPRS_SIGNING_SECRET_ID"}
        self.env.update(XDG_CONFIG_HOME=str(tmp / "config"), XDG_STATE_HOME=str(tmp / "state"))
        shutil.copy(ROOT / "scripts" / "ship", self.work / "scripts" / "ship")
        for name, body in PRIVATE.items():
            make_executable(self.private / name, "#!/usr/bin/env bash\n" + body.format(log=self.log, tmp=tmp) + "\n")
        self.write_config()
        checks = (
            f'if [ "${{1:-}}" = --stage ]; then [ -e "{tmp}/browser-fails" ] && {{ echo "browser: FAILED"; exit 1; }}; exit 0; fi\n'
            f'[ -e "{tmp}/check-fails" ] && {{ echo "check: pytest failed"; exit 1; }}\n'
            f'[ -e "{tmp}/check-slow" ] && echo "over 2 s without a reason (mark it slow or nightly): 3.1s tests/test_x.py::test_y"\n'
            "echo 'all green in 1s'\nexit 0"
        )
        make_executable(
            self.work / "scripts" / "check", SCRIPT.format(name="check${1:+ $*}", log=self.log, body=checks)
        )
        make_executable(
            self.work / "scripts" / "make-release-db",
            SCRIPT.format(
                name="make-release-db $*",
                log=self.log,
                body=f'[ -e "{tmp}/db-fails" ] && exit 1\nmkdir -p tests/fixtures/releases\necho db > "tests/fixtures/releases/$1.sqlite.xz"',
            ),
        )
        make_executable(
            self.work / "scripts" / "check-installs",
            SCRIPT.format(
                name="check-installs $*",
                log=self.log,
                body='echo "{\\"version\\": \\"$2\\"}" > packaging/ci/old-release.json',
            ),
        )
        make_executable(
            self.bin / "npx",
            SCRIPT.format(
                name="npx $*",
                log=self.log,
                body=f'mkdir -p "$NEOAPRS_OUT"\nif [ -e "{tmp}/page-differs" ]; then printf other > "$NEOAPRS_OUT/index.html"; else printf page > "$NEOAPRS_OUT/index.html"; fi',
            ),
        )
        make_executable(
            self.bin / "gh",
            FAKE_GH.format(python=sys.executable, state=self.state_file, log=self.log, origin=self.remote, tag=TAG),
        )
        self.write("packaging/ci/old-release.json", '{"version": "0.9.0"}\n')
        self.write("tests/fixtures/releases/v0.9.0.sqlite.xz", "db\n")
        self.write(
            "docs/screenshots/taken-from.json", json.dumps({"page": page_hash(self.work / "neoaprs" / "page")}) + "\n"
        )
        self.write(".gitignore", "__pycache__/\n")
        self.commit("What ship reads")
        self.git("tag", "-f", "v0.9.0")
        self.git("push", "-q", "-f", "origin", "master", "v0.9.0")
        self.state.update(
            plans={"ci.yml": ["success"], "realmodems.yml": ["success"], "release.yml": ["success"]},
            runs=[completed("nightly.yml", 1, "success"), completed("realmodems.yml", 2, "success")],
            previous={
                PREVIOUS: PREVIOUS,
                "SHA256SUMS": f"{hashlib.sha256(PREVIOUS.encode()).hexdigest()}  {PREVIOUS}\n",
            },
            caches=[
                {"id": 1, "ref": "refs/heads/master", "key": "a", "sizeInBytes": 1_000_000},
                {"id": 2, "ref": "refs/heads/ci/r44", "key": "b", "sizeInBytes": 2_000_000},
                {"id": 3, "ref": "refs/tags/v0.9.0", "key": "c", "sizeInBytes": 3_000_000},
            ],
        )
        self.state["release"]["after_publish"] = {}
        self.save_state()
        self.log.write_text("", encoding="utf-8")

    def write_config(self, leave_out: str = "") -> None:
        commands = {
            "deploy": self.private / "deploy",
            "hold": f"{self.private / 'hold'} {{version}}",
            "unhold": self.private / "unhold",
            "winvm": self.private / "winvm",
            "signing_env": self.private / "signing-env",
        }
        self.config.parent.mkdir(parents=True, exist_ok=True)
        self.config.write_text(
            "[commands]\n" + "".join(f'{key} = "{value}"\n' for key, value in commands.items() if key != leave_out),
            encoding="utf-8",
        )

    def ship(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(self.work / "scripts" / "ship"), VERSION, "--interval", "0", *args],
            cwd=self.work,
            env=self.env,
            capture_output=True,
            text=True,
            timeout=300,
        )

    def record(self) -> dict[str, Any]:
        return json.loads((self.state_home / f"{VERSION}.json").read_text(encoding="utf-8"))  # type: ignore[no-any-return]

    def count(self, call: str) -> int:
        return self.calls().count(call)

    def starting(self, prefix: str) -> list[str]:
        return [call for call in self.calls() if call.startswith(prefix)]

    def edit_state(self, **changes: Any) -> None:
        self.state = self.load_state()
        self.state.update(changes)
        self.save_state()


@pytest.fixture
def rig(tmp_path: Path, downloads: str) -> ShipRig:  # noqa: F811  (the fixture of the same name)
    return ShipRig(tmp_path, downloads)


STAGES = ["gate", "commit", "check", "browser", "push", "wait", "trial", "tag", "vm", "publish", "after"]


def assert_shipped(rig: ShipRig) -> None:
    """The release commit, tagged here and on origin; the release published and signed; after it the database and
    the pin committed and pushed, so origin's master is HEAD."""
    release = rig.commit_of_release()
    assert rig.git("log", "-1", "--format=%s", release) == f"{VERSION}: the changelog section and the version"
    assert rig.git("rev-parse", f"{TAG}^{{commit}}", cwd=rig.remote) == rig.git("rev-parse", f"{TAG}^{{commit}}")
    assert rig.git("log", "--format=%s", f"{TAG}..HEAD").splitlines() == [
        f"Pin {VERSION} for the install check",
        f"test(releases): {VERSION}'s database, made from its tag",
    ]
    assert rig.git("rev-parse", "master", cwd=rig.remote) == rig.git("rev-parse", "HEAD")
    assert rig.git("status", "--porcelain") == ""
    state = rig.load_state()["release"]
    assert not state["draft"] and "SHA256SUMS.sig" in state["assets"]
    assert all(stage["passed"] for stage in rig.record()["stages"].values())


@pytest.mark.slow(SLOW)
def test_a_release_goes_through_every_stage_in_order_and_ends_published_with_the_after_steps_pushed(
    rig: ShipRig,
) -> None:
    done = rig.ship()
    assert done.returncode == 0, done.stdout + done.stderr
    assert re.findall(r"^\[\d+/11\] (\w+):", done.stdout, flags=re.M) == STAGES
    assert_shipped(rig)
    calls = rig.calls()
    order = [
        "check",
        "check --stage browser",
        "push refs/heads/master",
        "gh workflow run release.yml --ref master",
        "deploy",
        f"push refs/tags/{TAG}",
        "hold 0.9.0",
        "unhold",
        f"gh workflow run container.yml --ref {TAG} -f tag={TAG}",
        f"make-release-db {TAG}",
        f"check-installs --pin {VERSION}",
    ]
    assert [calls.index(call) for call in order] == sorted(calls.index(call) for call in order), calls
    vm = rig.state_home / VERSION / "vm"
    assert rig.starting("winvm --install") == [f"winvm --install {vm / INSTALLER} --snapshot clean"]
    assert rig.starting("winvm --upgrade") == [f"winvm --upgrade {vm / PREVIOUS} {vm / INSTALLER} --snapshot clean"]
    assert (
        calls.index("hold 0.9.0")
        < calls.index(f"bws secret get {SECRET_ID} --output json --server-url https://bws.example.invalid")
        < calls.index("unhold")
    )
    assert calls.index(f"winvm --install {vm / INSTALLER} --snapshot clean") < calls.index("hold 0.9.0")
    assert [c["id"] for c in rig.load_state()["caches"]] == [1, 3], "the cache of a branch that is gone is deleted"
    assert rig.starting("winvm --install") and not (rig.state_home / VERSION / "trial").exists(), (
        "the packaging did not change: the test build is not taken to the machine"
    )
    log = (rig.state_home / f"{VERSION}.log").read_text(encoding="utf-8")
    assert re.search(r"^\d\d:\d\d:\d\d \[1/11\] gate:", log, re.M) and "release 0.9.1 is done" in log
    assert (rig.state_home / VERSION / "check.log").read_text(encoding="utf-8").count("all green") == 1
    assert "A new thing the release brings." in done.stdout, "the notes, to take off the backlog"
    again = rig.ship()
    assert again.returncode == 0, again.stdout
    assert rig.count("check") == 1 and rig.count("hold 0.9.0") == 1 and rig.count(f"push refs/tags/{TAG}") == 1
    assert len(rig.starting("winvm --install")) == 1 and "skipped: passed on this tree" in again.stdout


@pytest.mark.slow(SLOW)
def test_a_dry_run_runs_the_gate_shows_the_stages_and_changes_nothing(rig: ShipRig) -> None:
    before = rig.changed()
    done = rig.ship("--dry-run")
    assert done.returncode == 0, done.stdout + done.stderr
    assert re.findall(r"^\[\d+/11\] (\w+):", done.stdout, flags=re.M) == STAGES
    assert done.stdout.count("  to do") == 10 and "dry run: nothing was changed" in done.stdout
    after = rig.changed()
    assert {key: after[key] for key in ("head", "origin", "tags", "status")} == {
        key: before[key] for key in ("head", "origin", "tags", "status")
    }
    assert not (rig.tmp / "state").exists(), "no state and no log"
    allowed = ("gh api ", "gh auth status", "gh run list ", "gh run view ", "winvm --who")
    assert all(call.startswith(allowed) for call in rig.calls()), rig.calls()


@pytest.mark.slow(SLOW)
def test_a_private_command_that_is_not_set_stops_before_anything_is_pushed(rig: ShipRig) -> None:
    rig.write_config(leave_out="hold")
    head, origin = rig.git("rev-parse", "HEAD"), rig.git("rev-parse", "master", cwd=rig.remote)
    done = rig.ship()
    assert done.returncode == 1 and "does not set hold under [commands]" in done.stdout, done.stdout
    assert rig.git("rev-parse", "HEAD") == head and rig.git("rev-parse", "master", cwd=rig.remote) == origin
    assert not rig.starting("push ") and "check" not in rig.calls()
    dry = rig.ship("--dry-run")
    assert dry.returncode == 1 and "WOULD REFUSE" in dry.stdout and "does not set hold" in dry.stdout


@pytest.mark.slow(SLOW)
def test_a_red_nightly_stops_the_gate_by_the_failed_jobs_name_and_no_nightly_lets_it_through_with_its_reason(
    rig: ShipRig,
) -> None:
    rig.edit_state(
        runs=[
            completed("nightly.yml", 3, "failure", [{"name": "soak", "conclusion": "failure"}, {"name": "python", "conclusion": "success"}]),
            completed("realmodems.yml", 2, "success"),
            completed("nightly.yml", 1, "success"),
        ]
    )  # fmt: skip
    stopped = rig.ship()
    assert stopped.returncode == 1 and "nightly.yml run on master is failure" in stopped.stdout, stopped.stdout
    assert "failed: soak)" in stopped.stdout and "--no-nightly REASON" in stopped.stdout and "check" not in rig.calls()
    done = rig.ship("--no-nightly", "the soak test's known fault, mended beside")
    assert done.returncode == 0, done.stdout
    log = (rig.state_home / f"{VERSION}.log").read_text(encoding="utf-8")
    assert (
        "let through by --no-nightly" in log and "The reason given: the soak test's known fault, mended beside" in log
    )


def stop_at(rig: ShipRig, stage: str) -> list[str]:
    """Make the stage fail on the first run; return the extra arguments of the second."""
    flags = {"check": "check-fails", "browser": "browser-fails", "push": "reject-heads", "tag": "reject-tags"}
    flags |= {"vm": "winvm-fails", "publish": "hold-fails", "after": "db-fails"}
    if stage in flags:
        rig.flag(flags[stage])
        return []
    rig.edit_state(plans={"ci.yml": ["failure", "success"], "realmodems.yml": ["success"], "release.yml": ["success"]})
    return ["--rerun"]


@pytest.mark.slow(SLOW)
@pytest.mark.parametrize("stage", ["check", "browser", "push", "wait", "tag", "vm", "publish", "after"])
def test_a_stop_at_any_stage_is_recorded_and_the_same_command_goes_on_without_doing_again_what_passed(
    rig: ShipRig, stage: str
) -> None:
    second = stop_at(rig, stage)
    first = rig.ship()
    assert first.returncode == 1 and "stopped:" in first.stdout, first.stdout
    record = rig.record()["stages"]
    assert not record[stage]["passed"] and list(record)[-1] == stage, record
    assert all(record[name]["passed"] for name in STAGES[: STAGES.index(stage)])
    for name in (
        "check-fails",
        "browser-fails",
        "reject-heads",
        "reject-tags",
        "winvm-fails",
        "hold-fails",
        "db-fails",
    ):
        rig.flag(name, False)
    done = rig.ship(*second)
    assert done.returncode == 0, done.stdout + done.stderr
    assert_shipped(rig)
    assert rig.count("check") == (2 if stage == "check" else 1)
    assert rig.count("check --stage browser") == (2 if stage == "browser" else 1)
    assert len(rig.starting("winvm --install")) == (2 if stage == "vm" else 1)
    assert len(rig.starting("bws ")) == 1 and rig.count("unhold") == 1
    assert rig.count(f"make-release-db {TAG}") == (2 if stage == "after" else 1)
    assert len(rig.starting("gh workflow run release.yml")) == 1 and rig.count("deploy") == 1


@pytest.mark.slow(SLOW)
@pytest.mark.parametrize(("fix", "browser_again"), [("fix.txt", False), ("tests/browser/test_fix.py", True)])
def test_a_fix_after_a_red_ci_run_is_the_release_and_its_changed_tree_is_proven_again(
    rig: ShipRig, fix: str, browser_again: bool
) -> None:
    rig.edit_state(plans={"ci.yml": ["failure"], "realmodems.yml": ["success"], "release.yml": ["success"]})
    assert rig.ship().returncode == 1
    release_commit = rig.commit_of_release()
    rig.edit_state(plans={"ci.yml": ["success"], "realmodems.yml": ["success"], "release.yml": ["success"]})
    rig.write(fix, "the fix")
    head = rig.commit("The fix of what CI found")
    done = rig.ship()
    assert done.returncode == 0, done.stdout + done.stderr
    assert f"the release is HEAD {head[:9]}, 1 commit(s) after the release commit {release_commit[:9]}" in done.stdout
    assert rig.git("rev-parse", f"{TAG}^{{commit}}") == head
    assert rig.count("check") == 2, "the tree changed: scripts/check runs again"
    assert rig.count("check --stage browser") == (2 if browser_again else 1)
    assert len(rig.starting("gh workflow run release.yml")) == 2, "a test build of the fix"
    assert rig.count("deploy") == 1 and "the server and the site are unchanged since" in done.stdout


@pytest.mark.slow(SLOW)
def test_a_fix_in_the_site_after_a_red_ci_run_is_deployed_again(rig: ShipRig) -> None:
    rig.edit_state(plans={"ci.yml": ["failure"], "realmodems.yml": ["success"], "release.yml": ["success"]})
    assert rig.ship().returncode == 1
    rig.edit_state(plans={"ci.yml": ["success"], "realmodems.yml": ["success"], "release.yml": ["success"]})
    rig.write("site/index.html", "the fix")
    rig.commit("The fix of the site")
    assert rig.ship().returncode == 0
    assert rig.count("deploy") == 2


@pytest.mark.slow(SLOW)
def test_a_green_check_with_a_test_over_2_s_without_a_reason_passes_with_the_test_named(rig: ShipRig) -> None:
    """Over 5 s, or over the budget, the check itself fails (tests/README.md, Time); 2 s is a note."""
    rig.flag("check-slow")
    done = rig.ship()
    assert done.returncode == 0, done.stdout
    assert (
        "passed; 1 test(s) over 2 s without @pytest.mark.slow and a reason, to mark or make fast: tests/test_x.py::test_y"
        in done.stdout
    )
    assert "over 2 s" not in done.stdout.split("[3/11] check:", 1)[0], "the gate reads no check of an earlier run"


@pytest.mark.slow(SLOW)
def test_rerun_lets_the_releases_own_red_real_modem_run_through_the_gate_and_reruns_what_failed_at_once(
    rig: ShipRig,
) -> None:
    plans = {"ci.yml": ["success"], "realmodems.yml": ["failure", "success"], "release.yml": ["success"]}
    rig.edit_state(plans={**plans, "release.yml:dispatch": ["failure", "success"]})
    first = rig.ship()
    assert first.returncode == 1 and "the realmodems.yml run" in first.stdout and "--rerun" in first.stdout, (
        first.stdout
    )
    rig.log.write_text("", encoding="utf-8")
    plain = rig.ship()
    assert plain.returncode == 1 and "the last realmodems.yml run on master is failure" in plain.stdout, plain.stdout
    assert f"it is the release's own run; for a runner that failed run `scripts/ship {VERSION} --rerun`" in plain.stdout
    rig.log.write_text("", encoding="utf-8")
    done = rig.ship("--rerun")
    assert done.returncode == 0, done.stdout
    assert "the stage wait runs its failed jobs again (--rerun)" in done.stdout
    calls = rig.calls()
    reruns = rig.starting("gh run rerun")
    assert len(reruns) == 2 and all(call.endswith(" --failed") for call in reruns), calls
    watches = rig.starting("gh run watch")
    assert calls.index(reruns[0]) < calls.index(watches[0]), (
        "the red run is started again before anything is waited for"
    )
    assert_shipped(rig)


@pytest.mark.slow(SLOW)
def test_rerun_starts_every_red_run_of_the_release_again_once_before_it_waits(rig: ShipRig) -> None:
    rig.edit_state(plans={"ci.yml": ["failure", "success"], "realmodems.yml": ["success"], "release.yml": ["success"]})
    assert rig.ship().returncode == 1
    runs = rig.load_state()["runs"]
    for run in runs:
        if run["workflow"] == "release.yml" and run["status"] != "completed":
            run.update(status="completed", conclusion="failure")
    real = completed("realmodems.yml", 99, "failure")
    real.update(headSha=rig.commit_of_release(), event="push")
    runs.append(real)
    rig.edit_state(
        runs=runs,
        plans={"ci.yml": ["failure", "success"], "realmodems.yml": ["failure", "success"], "release.yml": ["success"]},
    )
    rig.log.write_text("", encoding="utf-8")
    done = rig.ship("--rerun")
    assert done.returncode == 0, done.stdout
    calls = rig.calls()
    reruns = rig.starting("gh run rerun")
    assert len(reruns) == 3 and len(set(reruns)) == 3, calls
    assert max(calls.index(call) for call in reruns) < calls.index(rig.starting("gh run watch")[0])
    again = rig.ship("--rerun")
    assert again.returncode == 0 and len(rig.starting("gh run rerun")) == 3, "once"


@pytest.mark.slow(SLOW)
def test_from_a_stage_needs_every_stage_before_it_recorded_as_passed(rig: ShipRig) -> None:
    done = rig.ship("--from", "tag")
    assert done.returncode == 1 and "the stage commit before it is not recorded as passed" in done.stdout
    assert not rig.starting("push ")


@pytest.mark.slow(SLOW)
def test_a_committed_page_that_is_not_what_ui_builds_stops_the_gate(rig: ShipRig) -> None:
    rig.write("ui/main.ts", "2")
    rig.publish("The page's source changed")
    rig.flag("page-differs")
    done = rig.ship()
    assert done.returncode == 1 and "the committed page is not what ui/ builds (index.html)" in done.stdout
    assert rig.count("npx vite build") == 1 and "check" not in rig.calls()
    rig.flag("page-differs", False)
    rig.write("docs/screenshots/taken-from.json", '{"page": "an older build"}\n')
    rig.publish("Shots of another build")
    stale = rig.ship()
    assert stale.returncode == 1 and "the screenshots were taken from another build of the page" in stale.stdout


@pytest.mark.slow(SLOW)
def test_a_ci_run_going_on_master_is_superseded_by_the_push_and_the_new_one_is_waited_for(rig: ShipRig) -> None:
    going = completed("ci.yml", 9, "")
    going.update(status="in_progress", event="push")
    rig.edit_state(runs=[*rig.load_state()["runs"], going])
    done = rig.ship()
    assert done.returncode == 0, done.stdout
    assert "a ci.yml run on master was going (https://github.invalid/runs/9)" in done.stdout
    calls = rig.calls()
    assert calls.index("push refs/heads/master") < calls.index("deploy")
    watched = [c for c in calls if c.startswith("gh run watch")]
    assert watched and calls.index(watched[0]) < calls.index("deploy"), "the push stage waits for the new run itself"


@pytest.mark.slow(SLOW)
@pytest.mark.parametrize(
    ("path", "trial"),
    [("packaging/windows/setup.iss", True), ("scripts/build-deb", True), ("packaging/ci/old-release.json", False)],
)
def test_with_the_packaging_changed_the_test_build_is_proven_on_the_machine_before_the_tag(
    rig: ShipRig, path: str, trial: bool
) -> None:
    rig.write(path, "changed")
    rig.publish("The installer changed, or the runners' pin")
    done = rig.ship()
    assert done.returncode == 0, done.stdout
    tried = rig.state_home / VERSION / "trial" / "release-files" / INSTALLER
    calls = rig.calls()
    if trial:
        assert calls.index(f"winvm --install {tried} --snapshot clean") < calls.index(f"push refs/tags/{TAG}")
    assert len(rig.starting("winvm --install")) == (2 if trial else 1), "and the draft after the tag"


@pytest.mark.slow(SLOW)
def test_a_published_installer_that_is_not_the_proven_one_stops_with_the_version_page_held(rig: ShipRig) -> None:
    rig.state["release"]["after_publish"] = {INSTALLER: "other bytes"}
    rig.save_state()
    done = rig.ship()
    assert done.returncode == 1 and f"the published {INSTALLER} is not the one proven" in done.stdout
    assert "the version page stays held at 0.9.0" in done.stdout and rig.count("unhold") == 0


def test_the_script_answers_help_and_names_its_stages() -> None:
    done = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "ship"), "--help"], capture_output=True, text=True, timeout=30
    )
    assert done.returncode == 0
    for word in ("--dry-run", "--rerun", "--from", "--no-nightly", "--vm-before-tag"):
        assert word in done.stdout


def test_nothing_in_the_script_or_its_documents_names_a_private_place() -> None:
    text = (ROOT / "scripts" / "ship").read_text(encoding="utf-8")
    assert not re.search(r"oh2gba|bitwarden|/home/|\.secrets|neo_ftp|ftp\.", text, re.I)
    example = (
        (ROOT / "docs" / "MAINTAINING.md").read_text(encoding="utf-8").split("[commands]", 1)[1].split("```", 1)[0]
    )
    assert "example" in example and not re.search(r"oh2gba|/home/john|secrets|ftp", example, re.I)


# ---- the workflows a release waits for ----

WORKFLOWS = ROOT / ".github" / "workflows"


def test_a_later_push_cancels_a_superseded_ci_run_but_never_the_run_of_a_release_commit() -> None:
    ci = (WORKFLOWS / "ci.yml").read_text(encoding="utf-8")
    block = ci.split("\nconcurrency:\n", 1)[1].split("\n\n", 1)[0]
    assert "cancel-in-progress: true" in block
    assert (
        "github.event_name == 'push' && contains(github.event.head_commit.message, ': the changelog section and the version')"
        in block
        and "format('-{0}', github.sha)" in block
    ), "a release commit's run has a group of its own"
    assert "the changelog section and the version" in (ROOT / "scripts" / "release").read_text(encoding="utf-8")


def test_every_artifact_has_its_days_and_the_logs_and_pictures_are_kept_when_a_job_failed() -> None:
    for path in WORKFLOWS.glob("*.yml"):
        if path.name in ("mutants.yml", "nightly.yml"):
            continue
        blocks = re.split(r"uses: actions/upload-artifact@[0-9a-f]{40} # v[\d.]+\n", path.read_text(encoding="utf-8"))
        for block in blocks[1:]:
            body = re.split(r"\n\s+- |\n  \w[\w-]*:\n", block, maxsplit=1)[0]
            assert "retention-days:" in body, f"{path.name}: {body}"
    release = (WORKFLOWS / "release.yml").read_text(encoding="utf-8")
    assert "retention-days: ${{ github.ref_type == 'tag' && 1 || 3 }}" in release
    for name in ("appimage-screenshot", "macos-screenshot"):
        assert re.search(r"if: \$\{\{ failure\(\) \}\}\n\s+with:\n\s+name: " + name, release), name
    assert "name: mercury-sim\n" in (WORKFLOWS / "ci.yml").read_text(encoding="utf-8")
    assert re.search(r"if: failure\(\)\n\s+uses: actions/upload-artifact@\S+ # v[\d.]+\n\s+with:\n\s+name: realmodems-stations", (WORKFLOWS / "realmodems.yml").read_text(encoding="utf-8"))  # fmt: skip


def test_the_release_run_only_reads_the_build_cache_and_tries_the_macos_disk_image_again_on_the_runners_fault() -> None:
    release = (WORKFLOWS / "release.yml").read_text(encoding="utf-8")
    assert "path: ~/.cache/neoaprs-build" in release
    for block in release.split("path: ~/.cache/neoaprs-build")[:-1]:
        assert block.rstrip().rsplit("\n", 2)[-2].strip().startswith("- uses: actions/cache/restore@"), block[-200:]
    build = release.split("- name: Build the app and its disk image", 1)[1].split("\n      - ", 1)[0]
    assert "for attempt in 1 2 3" in build and 'grep -q "Resource temporarily unavailable"' in build
    assert "shell: bash" in build and "sleep 60" in build
