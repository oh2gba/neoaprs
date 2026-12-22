"""The second try of a failed test on GitHub (tests/support/secondtry.py), on pytest run over test files of its own."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

from tests.conftest import ROOT
from tests.support import secondtry

pytestmark = pytest.mark.slow("starts the daemon, a script or pytest as a process of its own")

FLAKY = """from pathlib import Path
import pytest

@pytest.mark.parametrize("name", ["a@b"])
@pytest.mark.xdist_group("one")
def test_flaky(name):
    been = Path(__file__).with_suffix(".been")
    first = not been.exists()
    been.touch()
    assert not first
"""
BROKEN = "def test_broken():\n    assert False\n"
MANY = f"""import pytest

@pytest.mark.parametrize("n", range({secondtry.MOST + 1}))
def test_many(n):
    assert False
"""


def run_pytest(folder: Path, *more: str, switch: str = "1") -> "subprocess.CompletedProcess[str]":
    env = {**os.environ, secondtry.SWITCH: switch, "PYTHONPATH": str(ROOT), "GITHUB_STEP_SUMMARY": str(folder / "sum")}
    own = ["-p", "tests.support.secondtry", "-p", "no:cacheprovider", "-p", "no:randomly", "--rootdir", str(folder)]
    return subprocess.run(
        [sys.executable, "-m", "pytest", *own, *more, str(folder)],
        cwd=folder,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )


@pytest.mark.parametrize("more", [(), ("-n", "2", "--dist", "loadgroup")], ids=["alone", "workers"])
def test_a_test_that_passes_on_its_second_try_leaves_the_run_green_and_is_named(
    tmp_path: Path, more: tuple[str, ...]
) -> None:
    (tmp_path / "test_flaky.py").write_text(FLAKY, encoding="utf-8")
    done = run_pytest(tmp_path, *more)
    assert done.returncode == 0, done.stdout
    named = "passed on the second try only, to be mended (docs/flakes.md): test_flaky.py::test_flaky[a@b]"
    assert f"\n::warning title=Flaky test::{named}\n" in done.stdout
    assert (tmp_path / "sum").read_text(encoding="utf-8") == f"- Flaky test, {named}\n"


def test_a_test_that_fails_twice_fails_the_run_also_beside_one_that_passes_then(tmp_path: Path) -> None:
    (tmp_path / "test_flaky.py").write_text(FLAKY, encoding="utf-8")
    (tmp_path / "test_broken.py").write_text(BROKEN, encoding="utf-8")
    done = run_pytest(tmp_path)
    assert done.returncode == 1 and "second try: failed again: test_broken.py::test_broken" in done.stdout


def test_many_failed_tests_and_a_run_without_the_switch_get_no_second_try(tmp_path: Path) -> None:
    (tmp_path / "test_many.py").write_text(MANY, encoding="utf-8")
    done = run_pytest(tmp_path)
    assert done.returncode == 1 and "second try" not in done.stdout and "6 failed" in done.stdout, done.stdout
    (tmp_path / "test_many.py").write_text(FLAKY, encoding="utf-8")
    assert run_pytest(tmp_path, switch="0").returncode == 1
