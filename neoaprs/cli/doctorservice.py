"""The doctor's service line: whether the service is set up, enabled and running, and what it starts; with
none set up, whether the desktop app starts at sign-in by its own entry."""

import os
import sys
from pathlib import Path

from neoaprs.instancelock import is_file

from .servicecmd import ServiceState, autostart_file

INSTALL_FIX = "neoaprs service install"


def _same(a: str, b: str) -> bool:
    return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


def service_finding(state: ServiceState, data: Path) -> tuple[str, str, str]:
    """Return the line (status, text, fix) of a service that is set up (`state.set_up`)."""
    program = state.program or "a program it does not name"
    other_program = state.program is not None and not _same(state.program, state.expected)
    other_data = state.data is not None and not _same(state.data, str(data))
    starts = (
        f"{program}{f' on {state.data}' if other_data else ''}, not {state.expected}{f' on {data}' if other_data else ''}"
        if other_program or other_data
        else program
    )
    if state.enabled is False:
        return ("ok", f"service set up, not enabled: it does not start at login (starts {starts})", "")
    if other_program or other_data:
        return ("warn", f"service set up but it starts another NeoAPRS: {starts}", INSTALL_FIX)
    facts = ["enabled" if state.enabled else "enabled: unknown"]
    if state.running is not None:
        facts.append("running" if state.running else "not running")
    return ("ok", f"service set up, {', '.join(facts)}: starts {program}", "")


def app_starts(platform: str | None = None) -> bool:
    """Whether the desktop app starts at sign-in by its own entry (the tray menu's Start at sign-in): on Linux its
    XDG autostart file. macOS has no such entry; Windows' is the Run entry the service line reads."""
    platform = sys.platform if platform is None else platform
    return platform.startswith("linux") and is_file(autostart_file())
