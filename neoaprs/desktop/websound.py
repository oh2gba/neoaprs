"""The sound of the web window on Windows: WebView2 may start the page's chime without a click."""

import os
from collections.abc import MutableMapping

# WebView2 appends these arguments to pywebview's own.
WEBVIEW2_ARGUMENTS = "WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS"
AUTOPLAY = "--autoplay-policy"
AUTOPLAY_ALLOWED = f"{AUTOPLAY}=no-user-gesture-required"


def allow_sound(environ: MutableMapping[str, str]) -> None:
    """Let the window's sound start without a click, unless the environment sets its own policy."""
    given = environ.get(WEBVIEW2_ARGUMENTS, "")
    if AUTOPLAY not in given:
        environ[WEBVIEW2_ARGUMENTS] = f"{given} {AUTOPLAY_ALLOWED}".strip()


def prepare(system: str, environ: MutableMapping[str, str] = os.environ) -> None:
    """Before the engine starts: on Windows, let the window's sound start without a click."""
    if system == "win32":
        allow_sound(environ)
