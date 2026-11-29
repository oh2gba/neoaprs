"""Whether another program holds a modem's sound card, read from ALSA's status files (Linux).

A substream's `status` is "closed" when free and names its `owner_pid` when open. That pid is the
thread that opened it, so it is taken to its process. A card ALSA does not name is not known.
"""

import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path

from .mercurycards import endpoints
from .mercuryhelper import alsa_card_names, alsa_root

FREE, NOT_KNOWN = "free", "not_known"
ANCESTORS_MAX = 8  # parents looked through for a child of this process
# hw: and plughw: by number or by name; DEV is 0 when not given, as alsa.conf has it
_HW = re.compile(r"^(?:plug)?hw:(?:CARD=)?(?P<card>[^,=]+)(?:,(?:DEV=)?(?P<dev>\d+))?$")

PROC = Path("/proc")


def _on_linux() -> bool:
    return sys.platform == "linux"


@dataclass(frozen=True)
class Holder:
    pid: int
    program: str


def card_state(setting: str) -> Holder | str:
    """Return who else holds the setting's devices, FREE, or NOT_KNOWN. Blocks."""
    if not _on_linux():
        return NOT_KNOWN
    capture, playback = endpoints(setting)
    found = [_device_state(capture, "c"), _device_state(playback, "p")]
    held = next((f for f in found if isinstance(f, Holder)), None)
    return held if held is not None else NOT_KNOWN if NOT_KNOWN in found else FREE


def threads_of(setting: str, pid: int) -> frozenset[int]:
    """Return the threads of process `pid` that hold a substream of the setting's devices. Blocks."""
    return frozenset(owner for owner in _all_owners(setting) if _process_of(owner) == pid)


def still_open(setting: str, threads: frozenset[int]) -> bool:
    """Return whether any of these threads still holds a substream of the setting's devices. Blocks."""
    return bool(threads) and not threads.isdisjoint(_all_owners(setting))


def _all_owners(setting: str) -> list[int]:
    if not _on_linux():
        return []
    capture, playback = endpoints(setting)
    return [
        owner for name, direction in ((capture, "c"), (playback, "p")) for owner in _owners(name, direction) if owner
    ]


def _device_state(name: str, direction: str) -> Holder | str:
    statuses = _statuses(name, direction)
    if not statuses:
        return NOT_KNOWN
    unknown, holder = False, None
    for text in statuses:
        owner = _owner_pid(text)
        if owner is None:
            return FREE
        pid = _process_of(owner) if owner else None
        if pid is None:
            unknown = True
        elif not ours(pid) and holder is None:
            holder = Holder(pid, _program(pid))
    return holder if holder is not None else NOT_KNOWN if unknown else FREE


def _statuses(name: str, direction: str) -> list[str]:
    match = _HW.match(name.strip())
    if match is None:
        return []
    card = match.group("card")
    number = int(card) if card.isdigit() else next((n for n, id_ in alsa_card_names().items() if id_ == card), None)
    if number is None:
        return []
    texts: list[str] = []
    for status in sorted(
        (alsa_root() / f"card{number}" / f"pcm{match.group('dev') or 0}{direction}").glob("sub*/status")
    ):
        try:
            texts.append(status.read_text(encoding="utf-8", errors="replace"))
        except OSError:
            continue
    return texts


def _owners(name: str, direction: str) -> list[int]:
    return [owner for text in _statuses(name, direction) if (owner := _owner_pid(text)) is not None]


def _owner_pid(text: str) -> int | None:
    """Return the substream's owner thread; None when closed, 0 when the kernel does not say."""
    if text.strip() == "closed":
        return None
    match = re.search(r"^owner_pid\s*:\s*(\d+)", text, re.MULTILINE)
    return int(match.group(1)) if match else 0


def _field(pid: int, name: str) -> int | None:
    try:
        text = (PROC / str(pid) / "status").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    match = re.search(rf"^{name}:\s*(\d+)", text, re.MULTILINE)
    return int(match.group(1)) if match else None


def _process_of(thread: int) -> int | None:
    """Return the process of a thread; the thread itself when /proc no longer has it; None for 0."""
    if thread <= 0:
        return None
    return _field(thread, "Tgid") or thread


def ours(pid: int) -> bool:
    """Return whether the process is this one or one it started (a modem's program)."""
    me = os.getpid()
    for _ in range(ANCESTORS_MAX):
        if pid == me:
            return True
        parent = _field(pid, "PPid")
        if not parent:
            return False
        pid = parent
    return False


def _program(pid: int) -> str:
    try:
        return (PROC / str(pid) / "comm").read_text(encoding="utf-8", errors="replace").strip() or "another program"
    except OSError:
        return "another program"
