"""The Android app's way into the daemon (packaging/android): the shell's foreground service calls `run`
on a thread of its own, which returns when the daemon ends, and `stop` when the service is ended.
"""

import os
from pathlib import Path

from . import androidbt, daemon, stopfile
from .web.access import APP_TOKEN_ENV


def run(data_dir: str, web_port: int, bridge_port: int, token: str, page_token: str) -> int:
    """Run the daemon on the app's data folder, its page on the loopback at `web_port` (or the next free port);
    only a request carrying `page_token` in its APP_COOKIE is the operator's."""
    os.environ[androidbt.ENV] = f"{bridge_port} {token}"
    os.environ[APP_TOKEN_ENV] = page_token
    return daemon.main(["--data", data_dir, "--web-port", str(web_port)])


def stop(data_dir: str) -> None:
    stopfile.request(Path(data_dir))
