"""packaging/ci/ubuntu-sources writes an empty ubuntu.sources of a runner again, and every job on a runner that runs apt
runs it first. The script runs here on files of the test's own, with a `sudo` that only runs its command."""

import re
import subprocess
from pathlib import Path

import pytest

from tests.support.ptyline import posix_only

pytestmark = posix_only

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "packaging" / "ci" / "ubuntu-sources"
WORKFLOWS = ROOT / ".github" / "workflows"


def run(tmp_path: Path, sources: str | None, mirrors: str = "") -> subprocess.CompletedProcess[str]:
    (tmp_path / "bin").mkdir(exist_ok=True)
    sudo = tmp_path / "bin" / "sudo"
    sudo.write_text('#!/bin/sh\nexec "$@"\n', encoding="utf-8")
    sudo.chmod(0o755)
    if sources is not None:
        (tmp_path / "ubuntu.sources").write_text(sources, encoding="utf-8")
    (tmp_path / "mirrors").write_text(mirrors, encoding="utf-8")
    (tmp_path / "os-release").write_text('NAME="Ubuntu"\nVERSION_CODENAME=resolute\n', encoding="utf-8")
    return subprocess.run(
        [str(SCRIPT)],
        env={
            "PATH": f"{tmp_path / 'bin'}:/usr/bin:/bin",
            "NEOAPRS_UBUNTU_SOURCES": str(tmp_path / "ubuntu.sources"),
            "NEOAPRS_APT_MIRRORS": str(tmp_path / "mirrors"),
            "NEOAPRS_OS_RELEASE": str(tmp_path / "os-release"),
        },
        capture_output=True,
        text=True,
        timeout=30,
        check=True,
    )


@pytest.mark.parametrize(
    ("mirrors", "uri"), [("", "http://archive.ubuntu.com/ubuntu"), ("http://m/ubuntu\n", "mirror+file:")]
)
def test_an_empty_ubuntu_sources_is_written_for_the_release_and_the_mirrors_of_the_machine(
    tmp_path: Path, mirrors: str, uri: str
) -> None:
    done = run(tmp_path, "", mirrors)
    written = (tmp_path / "ubuntu.sources").read_text(encoding="utf-8")
    assert (
        f"URIs: {uri}" in written
        and "Suites: resolute resolute-updates resolute-backports resolute-security\n" in written
    )
    assert "::warning::the runner's ubuntu.sources was empty" in done.stdout


@pytest.mark.parametrize("sources", ["Types: deb\nURIs: http://x/ubuntu\n", None])
def test_a_written_ubuntu_sources_or_none_at_all_is_left_as_it_is(tmp_path: Path, sources: str | None) -> None:
    done = run(tmp_path, sources)
    assert "::warning::" not in done.stdout
    path = tmp_path / "ubuntu.sources"
    assert (path.read_text(encoding="utf-8") if path.exists() else None) == sources


def jobs(text: str) -> dict[str, str]:
    body = text.split("\njobs:\n", 1)[1]
    return dict(re.findall(r"^  ([\w-]+):\n((?:(?:    .*)?\n)*)", body, re.M))


def test_every_job_on_a_runner_that_runs_apt_repairs_the_sources_first_and_none_has_a_copy() -> None:
    for path in WORKFLOWS.glob("*.yml"):
        text = path.read_text(encoding="utf-8")
        assert "/etc/apt/sources.list.d/ubuntu.sources" not in text, f"{path.name}: a copy of the script"
        for name, job in jobs(text).items():
            if re.search(r"^    container:", job, re.M) or "runs-on: windows" in job or "runs-on: macos" in job:
                continue
            apt = re.search(r"(^ *|then |&& )(sudo )?apt(-get)? (update|install)", job, re.M)
            if apt is None:
                continue
            repair = job.find("run: packaging/ci/ubuntu-sources")
            assert 0 <= repair < apt.start(), f"{path.name}, job {name}: apt before packaging/ci/ubuntu-sources"
