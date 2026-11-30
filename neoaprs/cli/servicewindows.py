"""The service on Windows: start at login for the current user through the Run registry key.

The value `NeoAPRS` of the Run key holds the command. It is not a Windows service, because a
service has no desktop and no user profile. `winreg` is imported late so tests can stub it."""

import importlib
import ntpath
import shlex
import subprocess
import sys
from typing import Any

from .daemonstate import describe, is_running, page_address
from .logfile import LOG_NAME
from .servicecmd import Plan, ServiceState

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
# where Task Manager's Startup apps keeps an entry turned off: the first byte of the value is odd
APPROVED_KEY = r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run"
VALUE_NAME = "NeoAPRS"
APP_NAME = "neoaprs-app.exe"  # the desktop app: the installer's own entry starts it at sign-in
LOG_HINT = ""
# DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW
DETACHED = 0x00000008 | 0x00000200 | 0x08000000


def launch_argv(plan: Plan) -> list[str]:
    """The program and arguments that start the daemon with no console window."""
    data = str(plan.data)
    if plan.gui_exe:
        return [plan.gui_exe, "run", "--data", data]
    return [plan.pythonw or plan.python, "-I", "-m", "neoaprs", "run", "--data", data]


def command_line(plan: Plan) -> str:
    return subprocess.list2cmdline(launch_argv(plan))


def _registry() -> Any:
    return importlib.import_module("winreg")


def current() -> str | None:
    """Return the command in the Run entry, or None."""
    winreg = _registry()
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            value, _kind = winreg.QueryValueEx(key, VALUE_NAME)
    except FileNotFoundError:
        return None
    return str(value)


def write(command: str) -> None:
    """Set the Run entry to `command`."""
    winreg = _registry()
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
        winreg.SetValueEx(key, VALUE_NAME, 0, winreg.REG_SZ, command)


def delete() -> None:
    winreg = _registry()
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
        winreg.DeleteValue(key, VALUE_NAME)


def ours(command: str) -> bool:
    return "neoaprs" in command.lower()


def installed(plan: Plan) -> tuple[bool, str]:
    command = current()
    if command is None:
        return False, "no Run entry"
    return True, f"the Run entry {VALUE_NAME}: {command}"


def approved() -> bool | None:
    """Return whether the entry is turned on in Task Manager's Startup apps (it is, unless turned off there)."""
    winreg = _registry()
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, APPROVED_KEY) as key:
            value, _kind = winreg.QueryValueEx(key, VALUE_NAME)
    except FileNotFoundError:
        return True
    except OSError:
        return None
    if not isinstance(value, bytes | bytearray) or not value:
        return None
    return not value[0] & 1


def started(command: str) -> tuple[str | None, str | None]:
    """Return the program of a command line and its --data folder, None where it does not say."""
    try:
        words = [w.strip('"') for w in shlex.split(command, posix=False)]
    except ValueError:
        return None, None
    data = words[words.index("--data") + 1] if "--data" in words[:-1] else None
    return (words[0] if words else None), data


def installed_state(plan: Plan) -> ServiceState:
    command = current()
    expected = launch_argv(plan)[0]
    if command is None:
        return ServiceState(False, "no Run entry", expected=expected)
    program, data = started(command)
    if program is not None and app_beside(program, expected):
        expected = program
    return ServiceState(True, f"the Run entry {VALUE_NAME}: {command}", approved(), None, program, data, expected)


def app_beside(program: str, expected: str) -> bool:
    """Whether `program` is the desktop app in the folder of `expected`: the entry the installer makes."""
    folder, name = ntpath.split(program)
    return name.lower() == APP_NAME and ntpath.normcase(folder) == ntpath.normcase(ntpath.dirname(expected))


def spawn(argv: list[str]) -> None:
    """Start the daemon now, detached from this console; the entry only acts at the next login."""
    flags = DETACHED if sys.platform == "win32" else 0
    subprocess.Popen(
        argv,
        creationflags=flags,
        close_fds=True,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def install(plan: Plan) -> int:
    before = current()
    if before is not None and not ours(before):
        print(
            f"the Run entry {VALUE_NAME} exists and is not NeoAPRS's ({before}); remove it in Settings > Apps > Startup or regedit and run this again"
        )
        return 1
    command = command_line(plan)
    plan.data.mkdir(parents=True, exist_ok=True)
    write(command)
    print(
        f"NeoAPRS will start when you log in: {command}"
        if before in (None, command)
        else f"the start at login was changed to: {command}"
    )
    if is_running(plan.data):
        print("a daemon is running on this data folder already; it is left alone")
    else:
        spawn(launch_argv(plan))
        print(
            f"started it now; its log is {plan.data / LOG_NAME}, its page {page_address(plan.data)} (the setting web/port)"
        )
    return 0


def remove(plan: Plan) -> int:
    before = current()
    if before is not None and not ours(before):
        print(f"the Run entry {VALUE_NAME} is not NeoAPRS's ({before}); nothing was changed")
        return 1
    if before is None:
        print("NeoAPRS did not start at login; nothing was changed")
        return 0
    delete()
    print("NeoAPRS no longer starts at login; the data folder is untouched")
    if is_running(plan.data):
        print("the daemon that is running now goes on until you end it (`neoaprs stop`) or log out")
    return 0


def status(plan: Plan) -> int:
    is_set, what = installed(plan)
    print(f"start at login: {'set: ' + what if is_set else 'not set (' + what + ')'}")
    running, line = describe(plan.data)
    print(f"daemon: {line}")
    if not is_set:
        print("set it up with: neoaprs service install")
    return 0 if is_set and running else 1
