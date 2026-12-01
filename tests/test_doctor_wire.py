"""The check of this computer from the page (`doctor_run`, answered by `doctor_result`, neoaprs/web/doctorhandlers.py):
over the socket, against the daemon, with a stand-in for the doctor's checks, so that nothing of this computer is
looked at. The answer is what `neoaprs doctor` prints, goes to the asking page only, and one run serves every page
that asks while it goes on.
"""

import json
import subprocess
import sys
import threading
from pathlib import Path

import pytest

from neoaprs.cli import doctor
from neoaprs.web import doctorhandlers
from neoaprs.web.protocol import TOPIC_NAMES
from tests.conftest import ROOT
from tests.support.env import Env
from tests.support.patience import PATIENCE_SEC
from tests.support.wsclient import WsClient
from tests.test_main import environment

FINDINGS = [
    doctor.Finding("ok", "Python 3.13.5 (/usr/bin/python3)"),
    doctor.Finding(
        "warn",
        "radio Mercury keys by RTS on /dev/ttyUSB4, the Enhanced COM Port of a CP2105 (the CAT port of Yaesu and other"
        " radios): keying is usually on its Standard COM Port, /dev/ttyUSB5",
        "choose /dev/ttyUSB5 as the radio's keying port",
    ),
    doctor.Finding("fail", "data folder /x is not a folder", "give another folder with --data, or move the file away"),
]


class Doctor:
    """The doctor's checks as a test has them: the findings, the folders asked about, and a gate that
    holds a run until the test opens it."""

    def __init__(self) -> None:
        self.findings = FINDINGS
        self.asked: list[Path] = []
        self.windows: list[bool] = []
        self.before_gate: list[doctor.Finding] = []
        self.gate = threading.Event()
        self.gate.set()
        self.failure: Exception | None = None

    def diagnose(
        self, data: Path, window: bool = True, found: list[doctor.Finding] | None = None
    ) -> list[doctor.Finding]:
        self.asked.append(data)
        self.windows.append(window)
        if found is not None:
            found.extend(self.before_gate)
        assert self.gate.wait(PATIENCE_SEC), "the test never let the run end"
        if self.failure is not None:
            raise self.failure
        return self.findings


@pytest.fixture
def checks(monkeypatch: pytest.MonkeyPatch) -> Doctor:
    stand_in = Doctor()
    monkeypatch.setattr(doctor, "diagnose", stand_in.diagnose)
    return stand_in


async def started(tmp_path: Path) -> tuple[Env, WsClient]:
    e = Env(tmp_path, web=True)
    await e.start()
    page = await e.ws()
    await page.until(lambda: len(page.of("state")) == len(TOPIC_NAMES))
    return e, page


async def test_the_result_is_what_the_doctor_prints_and_goes_to_the_asking_page_only(
    tmp_path: Path, checks: Doctor, capsys: pytest.CaptureFixture[str]
) -> None:
    e, page = await started(tmp_path)
    try:
        other = await e.ws()
        await page.send({"cmd": "doctor_run"})
        result = await page.expect("doctor_result")
        assert result == {
            "type": "doctor_result",
            "header": doctorhandlers.header(),
            "lines": [{"status": f.status, "text": f.text, "fix": f.fix} for f in FINDINGS],
            "summary": "1 to fix, 1 to look at",
        }
        assert checks.asked == [e.ctl.data_dir], "the daemon's own data folder"
        assert checks.windows == [False], "the page's run leaves the window's checks out"
        await other.quiet(0.2)
        assert other.of("doctor_result") == [] and page.of("error") == []
    finally:
        await e.stop()
    capsys.readouterr()
    assert doctor.main(["--data", str(tmp_path)]) == 1
    printed = capsys.readouterr().out.splitlines()
    assert printed[0] == result["header"] and printed[-1] == result["summary"], "the same first and last lines"
    assert printed[1:-1] == doctor.format_findings(FINDINGS)


async def test_pages_that_ask_while_a_run_goes_on_get_its_result_and_the_next_ask_runs_again(
    tmp_path: Path, checks: Doctor, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(doctorhandlers, "AGAIN_AFTER_SEC", 0.0)
    checks.gate.clear()
    e, page = await started(tmp_path)
    try:
        other = await e.ws()
        await page.send({"cmd": "doctor_run"})
        await other.send({"cmd": "doctor_run"})
        await other.send({"cmd": "ping"})
        await other.expect("pong")
        checks.gate.set()
        first, second = await page.expect("doctor_result"), await other.expect("doctor_result")
        assert first == second and len(checks.asked) == 1, "one run for both"
        await page.send({"cmd": "doctor_run"})
        await page.until(lambda: len(page.of("doctor_result")) == 2)
        assert len(checks.asked) == 2, "a run that has ended is not given again"
    finally:
        await e.stop()


async def test_a_page_that_asks_again_as_soon_as_the_result_came_is_given_that_result(
    tmp_path: Path, checks: Doctor, monkeypatch: pytest.MonkeyPatch
) -> None:
    clock = [1000.0]
    monkeypatch.setattr(doctorhandlers, "now", lambda: clock[0])
    e, page = await started(tmp_path)
    try:
        for _ in range(3):
            await page.send({"cmd": "doctor_run"})
            await page.expect("doctor_result")
        assert len(checks.asked) == 1 and doctorhandlers.AGAIN_AFTER_SEC == 2.0
        assert page.of("doctor_result")[0] == page.of("doctor_result")[2]
        clock[0] += doctorhandlers.AGAIN_AFTER_SEC
        await page.send({"cmd": "doctor_run"})
        await page.until(lambda: len(page.of("doctor_result")) == 4)
        assert len(checks.asked) == 2, "the next ask after the pause runs again"
    finally:
        await e.stop()


async def test_a_run_that_does_not_end_in_time_is_answered_with_what_it_has_and_that_the_check_stopped(
    tmp_path: Path, checks: Doctor, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(doctorhandlers, "LIMIT_SEC", 0.2)
    monkeypatch.setattr(doctorhandlers, "AGAIN_AFTER_SEC", 0.0)
    checks.gate.clear()
    checks.before_gate = FINDINGS[:1]
    e, page = await started(tmp_path)
    try:
        await page.send({"cmd": "doctor_run"})
        result = await page.expect("doctor_result")
        assert result["lines"] == [
            {"status": "ok", "text": FINDINGS[0].text, "fix": ""},
            {
                "status": "fail",
                "text": "the check stopped: a check did not end within 0.2 s",
                "fix": "the log says where",
            },
        ]
        await page.send({"cmd": "doctor_run"})
        await page.until(lambda: len(page.of("doctor_result")) == 2)
        assert len(checks.asked) == 1, "a check still hung is waited for again, never run beside it"
    finally:
        checks.gate.set()
        await e.stop()


@pytest.mark.expects_errors
async def test_a_check_that_breaks_is_a_failed_line_of_the_result_not_an_error(tmp_path: Path, checks: Doctor) -> None:
    checks.failure = OSError("no such thing")
    e, page = await started(tmp_path)
    try:
        await page.send({"cmd": "doctor_run"})
        result = await page.expect("doctor_result")
        assert result["lines"] == [
            {"status": "fail", "text": "the check stopped: OSError: no such thing", "fix": "the log says where"}
        ]
        assert result["summary"] == "1 to fix, 0 to look at" and page.of("error") == []
    finally:
        await e.stop()


# Run in a fresh Python: the stand-ins keep this computer out, and an import hook refuses (and notes) what loads a
# display's libraries, so that a check that would open a window stops at its import instead.
PAGE_RUN = """
import asyncio, json, os, sys
from pathlib import Path

DISPLAY_LIBRARIES = ("gi", "webview", "pystray", "neoaprs.desktop")
refused = []


class Refuse:
    def find_spec(self, name, path=None, target=None):
        if any(name == top or name.startswith(top + ".") for top in DISPLAY_LIBRARIES):
            refused.append(name)
            raise ImportError(name)
        return None


sys.meta_path.insert(0, Refuse())
from neoaprs.cli import doctor, hostcheck, servicecmd
from neoaprs.web import doctorhandlers


class Service:
    def installed_state(self, plan):
        return servicecmd.ServiceState(False, "no user unit")


doctor.available_ports = lambda: []
doctor.serial_group_check = lambda: hostcheck.GroupCheck("ok", "dialout", "")
doctor.modemmanager_installed = lambda: False
doctor.brltty_grabs = lambda: []
doctor.firefox_flatpak = lambda: None
servicecmd.appimage_file = lambda: "/opt/NeoAPRS-x86_64.AppImage"
doctor.servicecmd.backend_for = lambda system: Service()
doctor.sys.platform = "linux"
before = dict(os.environ)
result = asyncio.run(doctorhandlers.result(Path(sys.argv[1])))
print(json.dumps({"refused": refused, "environment": dict(os.environ) == before, "lines": result["lines"]}))
"""


def test_the_pages_run_loads_no_display_library_and_leaves_the_environment_as_it_was(tmp_path: Path) -> None:
    done = subprocess.run(
        [sys.executable, "-c", PAGE_RUN, str(tmp_path)],
        cwd=ROOT,
        env={
            k: v
            for k, v in environment().items()
            if k not in ("DISPLAY", "WAYLAND_DISPLAY", "DBUS_SESSION_BUS_ADDRESS")
        },
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=PATIENCE_SEC,
        check=True,
    )
    seen = json.loads(done.stdout)
    assert seen["refused"] == [], seen["lines"]
    assert seen["environment"], "the daemon's environment is left as it was"
    assert not any("stopped" in line["text"] for line in seen["lines"]), seen["lines"]
