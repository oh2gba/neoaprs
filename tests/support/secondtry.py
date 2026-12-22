"""One second try, on GitHub, for a test that failed: alone, in a pytest of its own.

A test that passes then is named as a warning of the run (docs/flakes.md: it is still mended); one that fails
again fails the run, and so do more than MOST failed tests, which are no accident of a busy machine."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

SWITCH = "NEOAPRS_TEST_SECOND_TRY"
MOST = 5


def plain(nodeid: str) -> str:
    """The test's name without the group pytest-xdist writes behind it (`--dist loadgroup`)."""
    return nodeid[: nodeid.rfind("@")] if nodeid.rfind("@") > nodeid.rfind("]") else nodeid


class SecondTry:
    def __init__(self) -> None:
        self.failed: list[str] = []

    def pytest_runtest_logreport(self, report: pytest.TestReport) -> None:
        name = plain(report.nodeid)
        if report.failed and name not in self.failed:
            self.failed.append(name)

    @pytest.hookimpl(trylast=True)
    def pytest_sessionfinish(self, session: pytest.Session, exitstatus: int) -> None:
        if exitstatus != pytest.ExitCode.TESTS_FAILED or not 0 < len(self.failed) <= MOST:
            return
        out = session.config.pluginmanager.get_plugin("terminalreporter")
        assert out is not None
        out.ensure_newline()  # (GitHub reads a warning at the start of a line only)
        again = [name for name in self.failed if not self._passes(name, session.config, out)]
        if not again:
            session.exitstatus = pytest.ExitCode.OK

    def _passes(self, name: str, config: pytest.Config, out: "pytest.TerminalReporter") -> bool:
        env = {key: value for key, value in os.environ.items() if not key.startswith("PYTEST_")}
        root = str(config.rootpath)
        done = subprocess.run(
            [sys.executable, "-m", "pytest", "-p", "no:randomly", "-p", "no:cacheprovider", "--rootdir", root, name],
            cwd=root,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        if done.returncode != 0:
            out.write_line(f"second try: failed again: {name}")
            out.write_line(done.stdout)
            return False
        text = f"passed on the second try only, to be mended (docs/flakes.md): {name}"
        escaped = text.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
        out.write("\n")
        out.write_line(f"::warning title=Flaky test::{escaped}")
        if summary := os.environ.get("GITHUB_STEP_SUMMARY"):
            with Path(summary).open("a", encoding="utf-8") as file:
                file.write(f"- Flaky test, {text}\n")
        return True


def pytest_configure(config: pytest.Config) -> None:
    # Taken out of the environment: a pytest that a test starts is not this run's
    if os.environ.pop(SWITCH, "") == "1" and not hasattr(config, "workerinput"):
        config.pluginmanager.register(SecondTry())
