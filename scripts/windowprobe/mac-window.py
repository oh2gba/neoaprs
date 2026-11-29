"""Open URL in a pywebview window (WKWebView) for SECONDS, then save the web view's own snapshot
(WKWebView takeSnapshot) to OUT-snapshot.png and the screen (screencapture) to OUT-screen.png.
Run by the app's own Python: round 22's study of the map on GitHub's macOS runner (temporary).

  python -I mac-window.py URL SECONDS OUT [FEATURE=0 ...]

Each FEATURE=0 turns that WebKit feature off (WKPreferences' internal features, by key) in the
window's configuration; every feature whose key names the GPU process is printed with its state.
"""

import subprocess
import sys
import threading
import time

import webview

url, seconds, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]
off = {arg.split("=")[0] for arg in sys.argv[4:] if arg.endswith("=0")}


def tweak(config) -> None:
    import WebKit

    prefs = config.preferences()
    for feature in WebKit.WKPreferences._features():
        key = str(feature.key())
        if key in off:
            prefs._setEnabled_forFeature_(False, feature)
        if "GPU" in key or key in off:
            print(f"mac-window: feature {key} = {bool(prefs._isEnabledForFeature_(feature))}", flush=True)


if off:
    import WebKit
    from webview.platforms import cocoa

    class Configuration:
        @staticmethod
        def alloc():
            return Configuration()

        def init(self):
            config = WebKit.WKWebViewConfiguration.alloc().init()
            tweak(config)
            return config

    class WebKitWithTweak:
        WKWebViewConfiguration = Configuration

        def __getattr__(self, name):
            return getattr(WebKit, name)

    cocoa.WebKit = WebKitWithTweak()
window = webview.create_window("probe", url, width=1100, height=700)


def snapshot() -> None:
    import AppKit
    from PyObjCTools import AppHelper
    from webview.platforms.cocoa import BrowserView

    done = threading.Event()
    view = BrowserView.instances[window.uid].webview

    def handler(image, error):
        if image is None:
            print(f"mac-window: no snapshot: {error}", flush=True)
        else:
            rep = AppKit.NSBitmapImageRep.imageRepWithData_(image.TIFFRepresentation())
            data = rep.representationUsingType_properties_(AppKit.NSBitmapImageFileTypePNG, {})
            data.writeToFile_atomically_(f"{out}-snapshot.png", True)
            print("mac-window: snapshot saved", flush=True)
        done.set()

    AppHelper.callAfter(lambda: view.takeSnapshotWithConfiguration_completionHandler_(None, handler))
    done.wait(20)


def run() -> None:
    time.sleep(seconds)
    snapshot()
    subprocess.run(["screencapture", "-x", f"{out}-screen.png"], check=False)
    window.destroy()


webview.start(run)
