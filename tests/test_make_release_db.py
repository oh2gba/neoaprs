"""scripts/make-release-db: which tags are releases, and a commit's tree made again each time."""

import importlib.machinery
import importlib.util
import io
import subprocess
import tarfile
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "make-release-db"


@pytest.fixture
def script() -> ModuleType:
    loader = importlib.machinery.SourceFileLoader("make_release_db", str(SCRIPT))
    spec = importlib.util.spec_from_loader("make_release_db", loader)
    assert spec is not None
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def answering(stdout: str | bytes) -> Any:
    def run(command: list[str], **kwargs: Any) -> subprocess.CompletedProcess[Any]:
        return subprocess.CompletedProcess(command, 0, stdout=stdout, stderr="")

    return run


def test_the_tags_are_the_releases_in_version_order_without_a_pre_release(
    script: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(script.subprocess, "run", answering("v0.10.0\nv0.41.0-rc1\nv0.9.1\nv0.40.0\n"))
    assert script.tags() == ["v0.9.1", "v0.10.0", "v0.40.0"]


def test_a_commits_tree_is_made_again_over_one_left_by_an_earlier_run(
    script: ModuleType, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(script, "WORK", tmp_path)
    stale = tmp_path / "v0.41.0"
    stale.mkdir()
    (stale / "pyproject.toml").write_text("old")
    packed = io.BytesIO()
    with tarfile.open(fileobj=packed, mode="w") as tar:
        info = tarfile.TarInfo("pyproject.toml")
        info.size = 3
        tar.addfile(info, io.BytesIO(b"new"))
    monkeypatch.setattr(script.subprocess, "run", answering(packed.getvalue()))
    assert (script.tree_of("v0.41.0", "abc123") / "pyproject.toml").read_text() == "new"
    assert (script.tree_of("v0.41.0") / "pyproject.toml").read_text() == "new", "a tag's tree is kept"
