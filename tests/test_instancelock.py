"""The lock of a data folder (neoaprs/instancelock.py): a lock another process holds is told apart
from a file system that refuses locks."""

import errno
import sys
from pathlib import Path

import pytest

from neoaprs import daemon, instancelock
from neoaprs.instancelock import AlreadyRunning, InstanceLock, NoLocking

pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="flock is POSIX's; Windows has msvcrt.locking")


def refusing(monkeypatch: pytest.MonkeyPatch, code: int) -> None:
    import fcntl

    def flock(fd: int, operation: int) -> None:
        raise OSError(code, "refused")

    monkeypatch.setattr(fcntl, "flock", flock)


def test_a_lock_another_holds_is_another_neoaprs_running(tmp_path: Path) -> None:
    held = InstanceLock(tmp_path)
    held.acquire()
    try:
        with pytest.raises(AlreadyRunning, match="another NeoAPRS is already running") as raised:
            InstanceLock(tmp_path).acquire()
        assert not isinstance(raised.value, NoLocking)
    finally:
        held.release()


@pytest.mark.parametrize("code", [errno.ENOLCK, errno.ENOSYS, errno.EOPNOTSUPP])
def test_a_file_system_that_refuses_locks_is_said_so_and_not_called_another_neoaprs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, code: int
) -> None:
    refusing(monkeypatch, code)
    with pytest.raises(NoLocking, match="cannot be locked .*refuses locks") as raised:
        InstanceLock(tmp_path).acquire()
    assert "already running" not in str(raised.value)


@pytest.mark.parametrize("code", sorted(instancelock.HELD_ERRNOS))
def test_each_answer_of_a_held_lock_is_another_neoaprs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, code: int
) -> None:
    refusing(monkeypatch, code)
    with pytest.raises(AlreadyRunning, match="already running") as raised:
        InstanceLock(tmp_path).acquire()
    assert not isinstance(raised.value, NoLocking)


def test_the_daemon_refuses_a_folder_it_cannot_lock_with_the_true_reason(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    refusing(monkeypatch, errno.ENOLCK)
    assert daemon._take_the_data_folder(tmp_path) is None
    said = capsys.readouterr().err
    assert "cannot be locked" in said and "already running" not in said
