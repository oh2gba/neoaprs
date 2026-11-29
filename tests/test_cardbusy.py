"""Whether another program holds a modem's sound card (neoaprs/cardbusy.py), on made-up ALSA status
files under NEOAPRS_ALSA_ROOT and a made-up /proc.
"""

import os
import shutil
import sys
import threading
from pathlib import Path

import pytest

from neoaprs import cardbusy
from neoaprs.cardbusy import FREE, NOT_KNOWN, Holder, card_state

pytestmark = pytest.mark.skipif(sys.platform != "linux", reason="ALSA's status files are Linux's")

CLOSED = "closed\n"
# the substream's owner is the thread that opened it (a pid of the kernel's own numbering)
RUNNING = "state: RUNNING\nowner_pid   : {pid}\ntrigger_time: 32.181940350\ntstamp      : 0.000000000\n"
# a process of another program, with the two threads that opened the card (Mercury opens it in threads)
OTHER, OTHER_CAPTURE, OTHER_PLAYBACK = 5024, 5028, 5029


def card(root: Path, number: int, name: str, devices: dict[str, list[str]]) -> None:
    """Make card `number` named `name`, with the substreams' status texts by device (`pcm0c`)."""
    folder = root / f"card{number}"
    folder.mkdir(parents=True)
    (folder / "id").write_text(name + "\n", encoding="utf-8")
    for device, statuses in devices.items():
        for sub, text in enumerate(statuses):
            (folder / device / f"sub{sub}").mkdir(parents=True)
            (folder / device / f"sub{sub}" / "status").write_text(text, encoding="utf-8")


def process(proc: Path, pid: int, tgid: int, ppid: int, comm: str) -> None:
    (proc / str(pid)).mkdir(parents=True)
    (proc / str(pid) / "status").write_text(f"Name:\t{comm}\nTgid:\t{tgid}\nPid:\t{pid}\nPPid:\t{ppid}\n", "utf-8")
    (proc / str(pid) / "comm").write_text(comm + "\n", encoding="utf-8")


@pytest.fixture
def alsa(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    root = tmp_path / "asound"
    root.mkdir()
    monkeypatch.setenv("NEOAPRS_ALSA_ROOT", str(root))
    proc = tmp_path / "proc"
    monkeypatch.setattr(cardbusy, "PROC", proc)
    for pid in (OTHER, OTHER_CAPTURE, OTHER_PLAYBACK):
        process(proc, pid, OTHER, 1, "firefox-bin")
    return root


SETTING = "plughw:CARD=CODEC,DEV=0"


def test_a_closed_card_is_free_by_its_name_and_by_its_number(alsa: Path) -> None:
    card(alsa, 0, "CODEC", {"pcm0c": [CLOSED], "pcm0p": [CLOSED]})
    assert card_state(SETTING) == FREE
    assert card_state("plughw:0,0") == FREE and card_state("hw:CODEC") == FREE


def test_a_card_another_program_holds_names_that_program_and_its_process_not_the_thread(alsa: Path) -> None:
    card(alsa, 0, "CODEC", {"pcm0c": [CLOSED], "pcm0p": [RUNNING.format(pid=OTHER_PLAYBACK)]})
    assert card_state(SETTING) == Holder(OTHER, "firefox-bin")


def test_a_device_with_a_free_substream_is_free_and_another_device_of_the_card_is_read_by_itself(alsa: Path) -> None:
    held = RUNNING.format(pid=OTHER_CAPTURE)
    card(alsa, 0, "CODEC", {"pcm0c": [held, CLOSED], "pcm0p": [CLOSED], "pcm1p": [held]})
    assert card_state(SETTING) == FREE
    assert card_state("plughw:CARD=CODEC,DEV=1") == Holder(OTHER, "firefox-bin"), "DEV 1 is held, its capture unknown"


def test_a_card_our_own_child_another_radios_child_or_this_process_holds_is_not_held_by_another(
    alsa: Path, tmp_path: Path
) -> None:
    proc = tmp_path / "proc"
    process(proc, 7001, 7001, os.getpid(), "mercury")  # this radio's Mercury
    process(proc, 7101, 7100, 7100, "direwolf")  # a thread of another radio's Direwolf
    process(proc, 7100, 7100, os.getpid(), "direwolf")
    for owner in (7001, 7101, os.getpid()):
        shutil.rmtree(alsa / "card0", ignore_errors=True)
        card(alsa, 0, "CODEC", {"pcm0c": [RUNNING.format(pid=owner)], "pcm0p": [CLOSED]})
        assert card_state(SETTING) == FREE, owner


def test_a_thread_of_this_process_on_the_real_proc_is_this_process(alsa: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cardbusy, "PROC", Path("/proc"))
    found: list[int] = []
    thread = threading.Thread(target=lambda: found.append(threading.get_native_id()))
    thread.start()
    thread.join(30)
    assert found and found[0] != os.getpid()
    card(alsa, 0, "CODEC", {"pcm0c": [RUNNING.format(pid=os.getpid())], "pcm0p": [CLOSED]})
    assert cardbusy.ours(os.getpid()) and cardbusy._process_of(threading.get_native_id()) == os.getpid()
    assert card_state(SETTING) == FREE


@pytest.mark.parametrize(
    "setting",
    [
        "",
        "default",
        "sysdefault:CARD=CODEC",
        "pulse:DEVICE=alsa_output.usb",
        "pipewire",
        "dmix:CARD=CODEC",
        "plughw:CARD=GONE",
    ],
)
def test_the_default_a_sound_servers_device_dmix_and_a_card_alsa_does_not_list_are_not_known(
    alsa: Path, setting: str
) -> None:
    card(alsa, 0, "CODEC", {"pcm0c": [RUNNING.format(pid=OTHER_CAPTURE)], "pcm0p": [CLOSED]})
    assert card_state(setting) == NOT_KNOWN


def test_an_owner_the_kernel_does_not_name_in_this_pid_namespace_is_not_known(alsa: Path) -> None:
    """A container or sandbox with its own pids reads `owner_pid : 0`."""
    card(alsa, 0, "CODEC", {"pcm0c": [RUNNING.format(pid=0)], "pcm0p": [CLOSED]})
    assert card_state(SETTING) == NOT_KNOWN


def test_the_threads_of_an_ended_run_are_followed_until_its_substreams_close(alsa: Path) -> None:
    card(
        alsa, 0, "CODEC", {"pcm0c": [RUNNING.format(pid=OTHER_CAPTURE)], "pcm0p": [RUNNING.format(pid=OTHER_PLAYBACK)]}
    )
    threads = cardbusy.threads_of(SETTING, OTHER)
    assert threads == {OTHER_CAPTURE, OTHER_PLAYBACK} and cardbusy.still_open(SETTING, threads)
    for device in ("pcm0c", "pcm0p"):
        (alsa / "card0" / device / "sub0" / "status").write_text(CLOSED, encoding="utf-8")
    assert not cardbusy.still_open(SETTING, threads)
