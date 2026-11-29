"""The mark of a key-down an earlier run may have left: one that cannot be read is taken as this address's, and
a keyer that does not start is never the radio's."""

import logging
import os
import sys
from collections.abc import Callable
from pathlib import Path

import pytest

from neoaprs import rigfollow
from neoaprs.mercury import keying_of
from neoaprs.rigfollow import MARKER_FILE, RigFollow
from neoaprs.rigkeyer import RigKeyer
from neoaprs.rigptt import Flrig, Ptt
from neoaprs.signal import Signal
from tests.support.env import until
from tests.support.rigscript import ScriptedPtt


def not_text(marker: Path) -> None:
    marker.write_bytes(b"\xff\xfe\x00rig:1")


def a_folder(marker: Path) -> None:
    marker.mkdir()


def not_readable(marker: Path) -> None:
    marker.write_text("rig:1", "utf-8")
    marker.chmod(0)
    if os.access(marker, os.R_OK):
        pytest.skip("this user reads a file whatever its mode")


@pytest.mark.parametrize(
    "make",
    [
        not_text,
        a_folder,
        pytest.param(not_readable, marks=pytest.mark.skipif(sys.platform == "win32", reason="a POSIX file mode")),
    ],
)
async def test_a_mark_that_cannot_be_read_is_keyed_up_and_then_gone(
    tmp_path: Path, make: Callable[[Path], None], caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, "neoaprs.rig")
    marker = tmp_path / "rig-keyed"
    make(marker)
    try:
        marker.read_text("utf-8")
    except (OSError, ValueError) as e:
        unread = e
    ptt = ScriptedPtt()
    keyer = RigKeyer(ptt, lambda: None, marker=marker)
    keyer.start()
    try:
        await until(lambda: ptt.done[:1] == [False] and keyer.state is False and not marker.exists())
        assert ptt.ons()[0] is False, "the key-up is the first command"
        assert f"{ptt.describe()}: the mark {marker} cannot be read ({unread}): it is taken as this one's" in [
            r.getMessage() for r in caplog.records
        ]
        keyer.key(True, 5.0)
        await until(lambda: keyer.state is True)
        assert marker.read_text("utf-8") == "rig:1", "a key-down is marked again in its place"
    finally:
        await keyer.stop()


class FlrigControl:
    """The control of a radio whose Radio control is flrig (rigcontrol.RigControl's keying side)."""

    def ptt(self) -> Ptt:
        return Flrig("127.0.0.1", 12345)

    def holds(self) -> str:
        return ""


class Follower(RigFollow):
    def __init__(self, home: Path) -> None:
        self.changed = Signal()
        self.home = home


async def test_a_keyer_that_does_not_start_is_not_the_radios_and_the_next_begin_tries_again(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    starts: list[RigKeyer] = []

    def fails(self: RigKeyer) -> None:
        starts.append(self)
        raise RuntimeError("no start")

    monkeypatch.setattr(rigfollow.RigKeyer, "start", fails)
    radio = Follower(tmp_path)
    radio.control = FlrigControl()
    keying = keying_of("rig")
    with pytest.raises(RuntimeError):
        await radio._rig_begin(keying)
    assert radio.rig is None and radio.rig_problem == ""
    with pytest.raises(RuntimeError):
        await radio._rig_begin(keying)
    assert len(starts) == 2, "the same keying is started again, not taken as running"
    assert not (tmp_path / MARKER_FILE).exists()
