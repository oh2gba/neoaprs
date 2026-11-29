"""The Bluetooth sockets of Windows' API are declared without a warning, at the size Windows gives SOCKADDR_BTH."""

import subprocess
import sys

from tests.conftest import ROOT


def test_the_module_imports_with_warnings_as_errors_and_the_address_is_30_bytes() -> None:
    code = "import ctypes, neoaprs.winbluetooth as w; print(ctypes.sizeof(w.SockaddrBth))"
    done = subprocess.run(
        [sys.executable, "-W", "error", "-c", code], cwd=ROOT, capture_output=True, text=True, timeout=60
    )
    assert done.returncode == 0, done.stderr
    assert done.stdout.strip() == "30"
