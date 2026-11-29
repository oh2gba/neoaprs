"""The smoke test's look into the macOS app's WKWebView, loaded by a .pth file put into a copy of the
app (scripts/smoke-macos-app); nothing of it is in the app that is shipped.

With NEOAPRS_PROBE_SOCK set, once pywebview's Cocoa module is imported: record.js (NEOAPRS_PROBE_RECORD)
is added to the web view as a user script at document start, in the page's world, and a unix socket
at NEOAPRS_PROBE_SOCK takes one line of JSON and answers {"value": ...} or {"error": ...}, on the
main thread: {"js": SCRIPT} evaluates the script in the window's web view; {"snapshot": PNG} saves
the web view's own picture of itself (WKWebView takeSnapshot); {"save": FOLDER, "name": NAME} answers
the open save panel (a sheet or a window) with that folder and name (the name it offers when none is
given) and ends its sheet as Save does, and says the name; {"cancel": true} presses
its Cancel; {"offered": true} says the name it offers; {"windows": true} lists the app's windows. With NEOAPRS_PROBE_TRACE, each routing and
download step of neoaprs/desktop/webnav.py is written to that file. The daemon, which never imports
pywebview, is left alone.
"""

import importlib.abc
import importlib.util
import json
import os
import socket
import sys
import threading

TARGET = "webview.platforms.cocoa"
SOCK = os.environ.get("NEOAPRS_PROBE_SOCK")
RECORD = os.environ.get("NEOAPRS_PROBE_RECORD")
TRACE = os.environ.get("NEOAPRS_PROBE_TRACE")


def evaluate(cocoa, script: str, timeout: float = 15.0) -> dict:
    from PyObjCTools import AppHelper

    views = list(cocoa.BrowserView.instances.values())
    if not views:
        return {"error": "no window yet"}
    done = threading.Event()
    answer: dict = {}

    def handler(result, error):
        if error is not None:
            answer["error"] = str(error)
        else:
            answer["value"] = None if result is None else str(result)
        done.set()

    def start():
        try:
            views[0].webview.evaluateJavaScript_completionHandler_(script, handler)
        except Exception as e:
            answer["error"] = f"{type(e).__name__}: {e}"
            done.set()

    AppHelper.callAfter(start)
    if not done.wait(timeout):
        return {"error": "timeout"}
    return answer


def on_main(work, timeout: float = 15.0) -> dict:
    """Run `work(done)` on the main thread; it calls `done(answer)` once."""
    from PyObjCTools import AppHelper

    finished = threading.Event()
    answer: dict = {}

    def done(reply: dict) -> None:
        answer.update(reply)
        finished.set()

    def start() -> None:
        try:
            work(done)
        except Exception as e:
            done({"error": f"{type(e).__name__}: {e}"})

    AppHelper.callAfter(start)
    if not finished.wait(timeout):
        return {"error": "timeout"}
    return answer


def snapshot(cocoa, path: str) -> dict:
    import AppKit

    views = list(cocoa.BrowserView.instances.values())
    if not views:
        return {"error": "no window yet"}

    def work(done) -> None:
        def handler(image, error) -> None:
            if image is None:
                done({"error": str(error)})
                return
            rep = AppKit.NSBitmapImageRep.imageRepWithData_(image.TIFFRepresentation())
            data = rep.representationUsingType_properties_(AppKit.NSBitmapImageFileTypePNG, {})
            data.writeToFile_atomically_(path, True)
            done({"value": path})

        views[0].webview.takeSnapshotWithConfiguration_completionHandler_(None, handler)

    return on_main(work)


def windows() -> str:
    import AppKit

    app = AppKit.NSApp
    shown = [
        (str(w.className()), bool(w.isVisible()), w.attachedSheet() and str(w.attachedSheet().className()))
        for w in app.windows()
    ]
    modal = app.modalWindow()
    return f"active {bool(app.isActive())}, modal window {modal and modal.className()}, windows {shown}"


def panel():
    """The open save panel: a sheet on a window or a window of its own, shown or not."""
    import AppKit

    for window in AppKit.NSApp.windows():
        for w in (window.attachedSheet(), window):
            if w is not None and w.isKindOfClass_(AppKit.NSSavePanel):
                return w
    return None


def save(folder: str, name: str | None) -> dict:
    """Set the open panel's folder and name and end its sheet with Save. (On macOS 26 the panel's own
    window is in another process: its ok: is not implemented here, the sheet's end is.)"""
    import AppKit
    import Foundation

    def work(done) -> None:
        found = panel()
        if found is None:
            done({"error": f"no save panel; {windows()}"})
            return
        if folder:
            found.setDirectoryURL_(Foundation.NSURL.fileURLWithPath_(folder))
        if name:
            found.setNameFieldStringValue_(name)
        chosen = str(found.nameFieldStringValue())
        parent = found.sheetParent()
        if parent is None:
            done({"error": f"the save panel is no sheet; {windows()}"})
            return
        parent.endSheet_returnCode_(found, AppKit.NSModalResponseOK)
        done({"value": chosen})

    return on_main(work)


def offered() -> dict:
    def work(done) -> None:
        found = panel()
        done(
            {"value": str(found.nameFieldStringValue())}
            if found is not None
            else {"error": f"no save panel; {windows()}"}
        )

    return on_main(work)


def cancel() -> dict:
    def work(done) -> None:
        found = panel()
        if found is None:
            done({"error": f"no save panel; {windows()}"})
            return
        found.cancel_(None)
        done({"value": "cancelled"})

    return on_main(work)


def trace(line: str) -> None:
    if TRACE:
        with open(TRACE, "a", encoding="utf-8") as f:
            f.write(line + "\n")


def traced(owner, name: str) -> None:
    """Write each call of owner.name, its arguments and its answer, to the trace file."""
    original = getattr(owner, name)

    def wrapped(*args, **kwargs):
        shown = ", ".join(repr(a)[:200] for a in args)
        try:
            answer = original(*args, **kwargs)
        except Exception as e:
            trace(f"{name}({shown}) raised {type(e).__name__}: {e}")
            raise
        trace(f"{name}({shown}) -> {answer!r}"[:600])
        return answer

    setattr(owner, name, wrapped)


def serve(cocoa) -> None:
    try:
        os.unlink(SOCK)
    except FileNotFoundError:
        pass
    server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    server.bind(SOCK)
    server.listen(4)
    while True:
        conn, _ = server.accept()
        with conn:
            data = b""
            while not data.endswith(b"\n"):
                part = conn.recv(65536)
                if not part:
                    break
                data += part
            try:
                asked = json.loads(data)
                if "snapshot" in asked:
                    reply = snapshot(cocoa, asked["snapshot"])
                elif "save" in asked:
                    reply = save(asked["save"], asked.get("name"))
                elif "cancel" in asked:
                    reply = cancel()
                elif "offered" in asked:
                    reply = offered()
                elif "windows" in asked:
                    reply = on_main(lambda done: done({"value": windows()}))
                else:
                    reply = evaluate(cocoa, asked["js"])
            except Exception as e:
                reply = {"error": f"{type(e).__name__}: {e}"}
            conn.sendall((json.dumps(reply) + "\n").encode())


def patch(cocoa) -> None:
    import WebKit

    source = open(RECORD, encoding="utf-8").read() if RECORD else ""

    def add_recorder(view) -> None:
        if not source or getattr(view, "_neo_probe", False):
            return
        view._neo_probe = True
        script = WebKit.WKUserScript.alloc().initWithSource_injectionTime_forMainFrameOnly_(
            source, WebKit.WKUserScriptInjectionTimeAtDocumentStart, True
        )
        view.webview.configuration().userContentController().addUserScript_(script)

    for name in ("load_url", "load_html"):
        original = getattr(cocoa.BrowserView, name)

        def wrapped(self, *args, _original=original, **kwargs):
            add_recorder(self)
            return _original(self, *args, **kwargs)

        setattr(cocoa.BrowserView, name, wrapped)
    from neoaprs.desktop import webnav

    for name in ("navigation", "elsewhere"):
        traced(webnav.Judge, name)
    for name in ("mac_download", "mac_destination"):
        traced(webnav, name)
    threading.Thread(target=serve, args=(cocoa,), name="smoke-probe", daemon=True).start()


class Finder(importlib.abc.MetaPathFinder):
    def find_spec(self, name, path, target=None):
        if name != TARGET:
            return None
        sys.meta_path.remove(self)
        spec = importlib.util.find_spec(name)
        if spec is None or spec.loader is None:
            return spec
        original = spec.loader.exec_module

        def exec_module(module):
            original(module)
            patch(module)

        spec.loader.exec_module = exec_module
        return spec


if SOCK:
    sys.meta_path.insert(0, Finder())
