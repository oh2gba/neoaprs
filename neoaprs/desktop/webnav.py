"""Links and downloads of the web window on Linux and macOS, decided by the web view itself.

pywebview's script bridge is built with `new Function`, which the page's Content-Security-Policy
refuses, so nothing of ours runs in the page there: the window has no script API, every navigation
and new window is judged here with `links.route`, and a download is the web view's own (a save
dialog). Windows keeps the script of links.py. The toolkits are imported inside the functions."""

import importlib
import logging
import threading
from collections.abc import Callable
from typing import Any

from .links import Route, open_external, route

log = logging.getLogger("neoaprs.desktop")

PageUrl = Callable[[], str]


class Judge:
    """Where a navigation goes: the first one (the loading page) stays in the window, every later one
    is routed against the page's address at that moment."""

    def __init__(self, page_url: PageUrl) -> None:
        self.page_url = page_url
        self._first = True
        self._lock = threading.Lock()

    def navigation(self, url: str) -> Route:
        with self._lock:
            if self._first:
                self._first = False
                return "window"
        return route(url, self.page_url())

    def elsewhere(self, url: str, where: Route) -> None:
        """Hand an address that does not stay in the window to the browser, or leave it."""
        if where == "browser":
            if not open_external(url, self.page_url()):
                log.warning("no browser could be started for %s", url)
        else:
            log.info("not opened: %s", url)


def gtk_policy(judge: Judge) -> Callable[[Any, Any, Any], bool]:
    """Return the handler of WebKitGTK's `decide-policy`; True means it decided."""
    webkit = importlib.import_module("gi.repository.WebKit2")

    def decide(view: Any, decision: Any, kind: Any) -> bool:
        if kind == webkit.PolicyDecisionType.RESPONSE:
            return False  # WebKit's own: shown, or a download when it cannot be shown
        url = str(decision.get_navigation_action().get_request().get_uri())
        if kind == webkit.PolicyDecisionType.NEW_WINDOW_ACTION:
            decision.ignore()
            where = route(url, judge.page_url())
            if where == "window":
                view.load_uri(url)  # the page itself in a new window: this window shows it
            else:
                judge.elsewhere(url, where)
            return True
        where = judge.navigation(url)
        if where == "window":
            return False  # WebKit's own: loaded, or a download for a link with `download`
        decision.ignore()
        judge.elsewhere(url, where)
        return True

    return decide


def gtk_take_over(window: Any, judge: Judge) -> None:
    """Put the routing in place of pywebview's navigation handler; runs in GTK's thread before the
    window is shown (pywebview's `before_show`)."""
    gtk = importlib.import_module("webview.platforms.gtk")
    browser = gtk.BrowserView.instances[window.uid]
    browser.webview.disconnect_by_func(browser.on_navigation)
    browser.webview.connect("decide-policy", gtk_policy(judge))
    # (looked up at each download, so the instance's own takes the place of pywebview's)
    browser.on_download_decide_destination = save_dialog(browser, gtk.FileDialog.SAVE)


def save_dialog(browser: Any, save: Any) -> Callable[[Any, str], bool]:
    """Return the download's `decide-destination` handler: pywebview's save dialog, opened in the
    Downloads folder, or the home folder where the desktop names none; a cancel cancels the download."""
    glib = importlib.import_module("gi.repository.GLib")

    def decide(download: Any, suggested: str) -> bool:
        folder = glib.get_user_special_dir(glib.UserDirectory.DIRECTORY_DOWNLOAD) or glib.get_home_dir()
        chosen = browser.create_file_dialog(save, folder, False, suggested, ())
        if chosen:
            download.set_destination(glib.filename_to_uri(chosen[0]))
        else:
            download.cancel()
        return True

    return decide


_mac_delegate: list[Any] = []
# the judge of the Mac window: the one made last (one window per app)
_mac_judge: list[Judge] = []


def new_window(view: Any, request: Any, judge: Judge) -> None:
    """A new window asked for: the page itself is shown in this window, any other address is not."""
    url = str(request.URL().absoluteString())
    where = route(url, judge.page_url())
    if where == "window":
        view.loadRequest_(request)
    else:
        judge.elsewhere(url, where)


def judge_of_mac() -> Judge | None:
    return _mac_judge[-1] if _mac_judge else None


def mac_delegate() -> Any:
    """Return pywebview's WKWebView delegate with the navigation routed, made once per process."""
    if _mac_delegate:
        return _mac_delegate[0]
    objc = importlib.import_module("objc")
    webkit = importlib.import_module("WebKit")
    base = importlib.import_module("webview.platforms.cocoa").BrowserView.BrowserDelegate
    cancel = getattr(webkit, "WKNavigationActionPolicyCancel", 0)

    class NeoAPRSDelegate(base):  # type: ignore[misc, valid-type]
        def webView_decidePolicyForNavigationAction_decisionHandler_(
            self, view: Any, action: Any, handler: Any
        ) -> None:
            judge = judge_of_mac()
            if judge is not None and not action.shouldPerformDownload():
                if action.targetFrame() is None:
                    handler(cancel)
                    new_window(view, action.request(), judge)
                    return
                url = str(action.request().URL().absoluteString())
                where = judge.navigation(url)
                if where != "window":
                    handler(cancel)
                    judge.elsewhere(url, where)
                    return
            # pywebview's: a download for a link with `download`, else the page is let in
            objc.super(NeoAPRSDelegate, self).webView_decidePolicyForNavigationAction_decisionHandler_(
                view, action, handler
            )

        def webView_createWebViewWithConfiguration_forNavigationAction_windowFeatures_(
            self, view: Any, config: Any, action: Any, features: Any
        ) -> Any:
            judge = judge_of_mac()
            if judge is not None:
                new_window(view, action.request(), judge)
            return None

    _mac_delegate.append(NeoAPRSDelegate)
    return NeoAPRSDelegate


def mac_take_over(judge: Judge) -> None:
    """Make pywebview's Cocoa windows use the routing delegate with `judge`; before the window is made."""
    cocoa = importlib.import_module("webview.platforms.cocoa")
    cocoa.BrowserView.BrowserDelegate = mac_delegate()
    _mac_judge[:] = [judge]
