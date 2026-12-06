"""The Android app's way into the daemon (packaging/android): the shell's foreground service calls `run`
on a thread of its own, which returns when the daemon ends, and `stop` when the service is ended.
"""

import os
from pathlib import Path

from . import androidbt, daemon, stopfile


def run(data_dir: str, web_port: int, bridge_port: int, token: str) -> int:
    """Run the daemon on the app's data folder, its page on the loopback at `web_port`."""
    os.environ[androidbt.ENV] = f"{bridge_port} {token}"
    return daemon.main(["--data", data_dir, "--web-port", str(web_port)])


def stop(data_dir: str) -> None:
    stopfile.request(Path(data_dir))
