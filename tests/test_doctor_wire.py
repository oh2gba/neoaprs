"""The check of this computer from the page (`doctor_run`, answered by `doctor_result`, neoaprs/web/doctorhandlers.py):
over the socket, against the daemon, with a stand-in for the doctor's checks, so that nothing of this computer is
looked at. The answer is what `neoaprs doctor` prints, goes to the asking page only, and one run serves every page
that asks while it goes on.
"""

import threading
from pathlib import Path

import pytest

from neoaprs.cli import doctor
from neoaprs.web import doctorhandlers
from neoaprs.web.protocol import TOPIC_NAMES
from tests.support.env import Env
from tests.support.patience import PATIENCE_SEC
from tests.support.wsclient import WsClient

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
        self.gate = threading.Event()
        self.gate.set()
        self.failure: Exception | None = None

    def diagnose(self, data: Path) -> list[doctor.Finding]:
        self.asked.append(data)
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
    tmp_path: Path, checks: Doctor
) -> None:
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
