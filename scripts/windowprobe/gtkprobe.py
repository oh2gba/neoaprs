"""The smoke test's look into the Linux window's web view (scripts/smoke-appimage), run by the AppImage's
own Python; nothing of it is in the file that is shipped.

  python -I gtkprobe.py app [ARGS]   the desktop app as AppRun starts it, with a unix socket at
                                     NEOAPRS_PROBE_SOCK that evaluates a script in the window's web view
  python -I gtkprobe.py js SCRIPT    evaluate SCRIPT there, print its JSON value; exit code 1 on an error

The script runs in a script world of its own, so nothing is added to the page's own world.
"""

import json
import os
import socket
import sys
import threading
from typing import Any

WORLD = "neoaprs-smoke"
windows: list[Any] = []


def evaluate(script: str, timeout: float = 10.0) -> dict[str, Any]:
    if not windows:
        return {"error": "no window yet"}
    from gi.repository import GLib  # after the app has set GI_TYPELIB_PATH
    from webview.platforms.gtk import BrowserView

    done = threading.Event()
    answer: dict[str, Any] = {}

    def finished(view: Any, task: Any, _data: Any = None) -> None:
        try:
            answer["value"] = json.loads(view.evaluate_javascript_finish(task).to_json(0) or "null")
        except Exception as e:
            answer["error"] = f"{type(e).__name__}: {e}"
        done.set()

    def start() -> bool:
        try:
            view = BrowserView.instances[windows[0].uid].webview
            view.evaluate_javascript(script, -1, WORLD, None, None, finished, None)
        except Exception as e:
            answer["error"] = f"{type(e).__name__}: {e}"
            done.set()
        return False

    GLib.idle_add(start)
    return answer if done.wait(timeout) else {"error": "timeout"}


def serve(path: str) -> None:
    server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    server.bind(path)
    server.listen(4)
    while True:
        conn, _ = server.accept()
        with conn:
            try:
                reply = evaluate(json.loads(conn.makefile("rb").readline())["js"])
            except Exception as e:
                reply = {"error": f"{type(e).__name__}: {e}"}
            conn.sendall((json.dumps(reply) + "\n").encode())


def app(argv: list[str]) -> int:
    import webview

    create = webview.create_window

    def kept(*args: Any, **kwargs: Any) -> Any:
        window = create(*args, **kwargs)
        windows.append(window)
        return window

    webview.create_window = kept
    threading.Thread(target=serve, args=(os.environ["NEOAPRS_PROBE_SOCK"],), name="probe", daemon=True).start()
    from neoaprs.cli import main

    return main(argv)


def js(script: str) -> int:
    conn = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    conn.settimeout(20)
    try:
        conn.connect(os.environ["NEOAPRS_PROBE_SOCK"])
        conn.sendall((json.dumps({"js": f"(function(){{ {script} }})()"}) + "\n").encode())
        reply = json.loads(conn.makefile("rb").readline())
    except (OSError, ValueError) as e:
        print(f"gtkprobe: {e}", file=sys.stderr)
        return 1
    if "error" in reply:
        print(f"gtkprobe: {reply['error']}", file=sys.stderr)
        return 1
    print(json.dumps(reply.get("value")))
    return 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["js"] and len(sys.argv) == 3:
        sys.exit(js(sys.argv[2]))
    sys.exit(app(sys.argv[1:]))
