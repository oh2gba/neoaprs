"""Links and downloads of the web window on Linux and macOS, decided by the web view itself.

Nothing of ours runs in the page there (its CSP refuses pywebview's script bridge): every navigation
and new window is judged here with `links.in_window`, a download is the web view's own with a save
dialog. Windows keeps the script of links.py. The toolkits are imported inside the functions."""

import contextlib
import importlib
import logging
import os
import threading
from collections.abc import Callable
from typing import Any

from .links import Route, asks_again, in_window, open_external, outward

log = logging.getLogger("neoaprs.desktop")

PageUrl = Callable[[], str]
# the title of the save dialog, as pywebview's own (its localization key)
SAVE_TITLE = "global.saveFile"


class Judge:
    """Where a navigation goes: the first one (the loading page) stays in the window, every later one
    is routed against the page's address at that moment. A page that is not let in goes to `links.ASK_AGAIN`:
    that navigation is not followed, `reopen` loads the page again."""

    def __init__(self, page_url: PageUrl, reopen: Callable[[], None] | None = None) -> None:
        self.page_url = page_url
        self.reopen = reopen
        self._first = True
        self._lock = threading.Lock()

    def navigation(self, url: str) -> Route:
        with self._lock:
            if self._first:
                self._first = False
                return "window"
        if asks_again(url, self.page_url()):
            if self.reopen is not None:
                # (a thread of its own: asking for the address must not hold the window's loop)
                threading.Thread(target=self.reopen, name="neoaprs-app-reopen", daemon=True).start()
            return "block"
        return in_window(url, self.page_url())

    def elsewhere(self, url: str, where: Route, clicked: bool) -> None:
        """Hand an address that does not stay in the window to the browser when the operator clicked it,
        else leave it."""
        target = outward(url) if where == "browser" else None
        if asks_again(url, self.page_url()):
            return
        if target is None:
            log.info("not opened: %s", url)
        elif not clicked:
            log.info("not opened, no click of the operator: %s", url)
        elif not open_external(target, self.page_url()):
            log.warning("no browser could be started for %s", target)


def gtk_policy(judge: Judge) -> Callable[[Any, Any, Any], bool]:
    """Return the handler of WebKitGTK's `decide-policy`; True means it decided."""
    webkit = importlib.import_module("gi.repository.WebKit2")

    def decide(view: Any, decision: Any, kind: Any) -> bool:
        try:
            return route(view, decision, kind)
        except Exception:
            log.error("the window's routing failed: the navigation is blocked", exc_info=True)
            with contextlib.suppress(Exception):
                decision.ignore()
            return True

    def route(view: Any, decision: Any, kind: Any) -> bool:
        if kind == webkit.PolicyDecisionType.RESPONSE:
            return False  # WebKit's own: shown, or a download when it cannot be shown
        action = decision.get_navigation_action()
        url = str(action.get_request().get_uri())
        clicked = bool(action.is_user_gesture())
        if kind == webkit.PolicyDecisionType.NEW_WINDOW_ACTION:
            decision.ignore()
            where = in_window(url, judge.page_url())
            if where == "window":
                view.load_uri(url)  # the page itself in a new window: this window shows it
            else:
                judge.elsewhere(url, where, clicked)
            return True
        if action.get_navigation_type() == webkit.NavigationType.BACK_FORWARD:
            decision.ignore()  # the window has no history to go back in: its first entry is the loading page
            log.info("not followed: back or forward to %s", url)
            return True
        where = judge.navigation(url)
        if where == "window":
            return with_sound(decision, webkit)  # loaded, or a download for a link with `download`
        decision.ignore()
        judge.elsewhere(url, where, clicked)
        return True

    return decide


def with_sound(decision: Any, webkit: Any) -> bool:
    """Load what stays in the window with autoplay allowed, so that the page's chime sounds before any click
    (WebKitGTK's default lets only silent media start); False leaves the decision to WebKit."""
    try:
        decision.use_with_policies(webkit.WebsitePolicies(autoplay=webkit.AutoplayPolicy.ALLOW))
    except Exception:
        log.info("the window's sound waits for a click: this WebKitGTK cannot allow autoplay", exc_info=True)
        return False
    return True


# the routing pywebview's GTK view connects, made by `gtk_take_over`
_gtk_routing: list[Callable[..., bool]] = []


def gtk_take_over(judge: Judge) -> None:
    """Make pywebview's GTK view connect the routing as its `decide-policy` handler, and save its
    downloads with `save_dialog`; before the window is made. Raises if the view is not as expected."""
    gtk = importlib.import_module("webview.platforms.gtk")
    webkit = importlib.import_module("gi.repository.WebKit2")
    view = gtk.BrowserView
    for name in ("on_navigation", "on_download_decide_destination", "instances"):
        if not hasattr(view, name):
            raise RuntimeError(f"pywebview's GTK view has no {name}")
    decisions, navigations = webkit.PolicyDecisionType, webkit.NavigationType
    for names, name in (
        (decisions, "NAVIGATION_ACTION"),
        (decisions, "NEW_WINDOW_ACTION"),
        (navigations, "BACK_FORWARD"),
    ):
        getattr(names, name)
    policy = gtk_policy(judge)

    def on_navigation(browser: Any, webview: Any, decision: Any, kind: Any) -> bool:
        return policy(webview, decision, kind)

    def on_download_decide_destination(browser: Any, download: Any, suggested: str) -> bool:
        return save_dialog(browser)(download, suggested)

    view.on_navigation = on_navigation
    view.on_download_decide_destination = on_download_decide_destination
    _gtk_routing[:] = [on_navigation]


def gtk_check(window: Any) -> None:
    """Raise unless the window's web view has the routing connected; in GTK's thread before the page
    loads (pywebview's `before_show`)."""
    browser = importlib.import_module("webview.platforms.gtk").BrowserView.instances[window.uid]
    handler = browser.on_navigation
    if not _gtk_routing or getattr(handler, "__func__", None) is not _gtk_routing[0]:
        raise RuntimeError("pywebview's GTK view has another navigation handler")
    browser.webview.handler_block_by_func(handler)  # TypeError when it is not connected
    browser.webview.handler_unblock_by_func(handler)


def save_dialog(browser: Any) -> Callable[[Any, str], bool]:
    """Return the download's `decide-destination` handler: a save dialog in the Downloads folder, or the
    home folder where the desktop names none, that asks before replacing a file; a cancel cancels."""
    glib = importlib.import_module("gi.repository.GLib")

    def decide(download: Any, suggested: str) -> bool:
        folder = glib.get_user_special_dir(glib.UserDirectory.DIRECTORY_DOWNLOAD) or glib.get_home_dir()
        chosen = choose_file(browser, folder, suggested)
        if chosen is None:
            download.cancel()
            return True
        download.connect("failed", _failed)
        download.set_allow_overwrite(True)  # the dialog asked before an existing file was chosen
        download.set_destination(glib.filename_to_uri(chosen))
        return True

    return decide


def choose_file(browser: Any, folder: str, suggested: str) -> str | None:
    """Return the file chosen in a GTK save dialog over the window, or None when it is cancelled."""
    gtk = importlib.import_module("gi.repository.Gtk")
    dialog = gtk.FileChooserDialog(
        title=browser.localization.get(SAVE_TITLE, "Save file"),
        transient_for=browser.window,
        action=gtk.FileChooserAction.SAVE,
    )
    dialog.add_buttons(gtk.STOCK_CANCEL, gtk.ResponseType.CANCEL, gtk.STOCK_SAVE, gtk.ResponseType.OK)
    dialog.set_do_overwrite_confirmation(True)
    dialog.set_current_folder(folder)
    dialog.set_current_name(suggested)
    try:
        if dialog.run() != gtk.ResponseType.OK:
            return None
        chosen = dialog.get_filename()
        return str(chosen) if chosen else None
    finally:
        dialog.destroy()


def _failed(download: Any, error: Any) -> None:
    log.warning("the download to %s failed: %s", download.get_destination(), getattr(error, "message", error))


# The Mac window's routing: WKWebView's navigation delegate. Kept apart from the GTK part above.

_mac_delegate: list[Any] = []
# the judge of the Mac window: the one made last (one window per app)
_mac_judge: list[Judge] = []
# the download delegate class, made once; each download's delegate (WebKit holds it weakly) and file
_mac_downloads: list[Any] = []
_mac_kept: dict[Any, Any] = {}
# the chosen file and the one WebKit writes; the downloads handed no file
_mac_saving: dict[Any, tuple[str, str]] = {}
_mac_declined: set[Any] = set()


def new_window(view: Any, action: Any, judge: Judge, clicked: bool) -> None:
    """A new window asked for: the page itself is shown in this window, any other address is not."""
    request = action.request()
    url = str(request.URL().absoluteString())
    where = in_window(url, judge.page_url())
    if where == "window":
        view.loadRequest_(request)
    else:
        judge.elsewhere(url, where, clicked)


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
    link = getattr(webkit, "WKNavigationTypeLinkActivated", 0)
    back_forward = getattr(webkit, "WKNavigationTypeBackForward", 2)

    def clicked(action: Any) -> bool:
        frame = action.targetFrame()
        return bool(action.navigationType() == link and (frame is None or frame.isMainFrame()))

    def route(self: Any, view: Any, action: Any, handler: Any) -> None:
        judge = judge_of_mac()
        if judge is not None:
            if action.targetFrame() is None:
                handler(cancel)
                new_window(view, action, judge, clicked(action))
                return
            url = str(action.request().URL().absoluteString())
            if action.navigationType() == back_forward:
                handler(cancel)
                log.info("not followed: back or forward to %s", url)
                return
            where = judge.navigation(url) if action.targetFrame().isMainFrame() else in_window(url, judge.page_url())
            if where != "window":
                handler(cancel)
                judge.elsewhere(url, where, clicked(action))
                return
        # pywebview's: a download for a link with `download`, else the page is let in
        objc.super(NeoAPRSDelegate, self).webView_decidePolicyForNavigationAction_decisionHandler_(
            view, action, handler
        )

    class NeoAPRSDelegate(base):  # type: ignore[misc, valid-type]
        def webView_decidePolicyForNavigationAction_decisionHandler_(
            self, view: Any, action: Any, handler: Any
        ) -> None:
            told: list[Any] = []

            def tell(policy: Any) -> None:
                told.append(policy)
                handler(policy)

            try:
                route(self, view, action, tell)
            except Exception:
                log.error("the window's routing failed: the navigation is blocked", exc_info=True)
                if not told:
                    handler(cancel)

        def webView_createWebViewWithConfiguration_forNavigationAction_windowFeatures_(
            self, view: Any, config: Any, action: Any, features: Any
        ) -> Any:
            judge = judge_of_mac()
            if judge is not None:
                new_window(view, action, judge, clicked(action))
            return None

        def webView_navigationAction_didBecomeDownload_(self, view: Any, action: Any, download: Any) -> None:
            mac_download(download)

        def webView_navigationResponse_didBecomeDownload_(self, view: Any, response: Any, download: Any) -> None:
            mac_download(download)

        def webView_decidePolicyForNavigationResponse_decisionHandler_(
            self, view: Any, response: Any, handler: Any
        ) -> None:
            told: list[Any] = []

            def tell(policy: Any) -> None:
                told.append(policy)
                handler(policy)

            try:
                if response.canShowMIMEType():
                    objc.super(NeoAPRSDelegate, self).webView_decidePolicyForNavigationResponse_decisionHandler_(
                        view, response, tell
                    )
                else:
                    tell(webkit.WKNavigationResponsePolicyDownload)
            except Exception:
                log.error("the window's routing failed: the response is not shown", exc_info=True)
                if not told:
                    handler(webkit.WKNavigationResponsePolicyCancel)

    _mac_delegate.append(NeoAPRSDelegate)
    return NeoAPRSDelegate


def mac_download(download: Any) -> None:
    """Take a WKDownload over: its file is chosen in a save panel and the outcome logged. pywebview's
    own hands WebKit a file the panel said to replace, which WebKit never writes over."""
    if not _mac_downloads:
        appkit = importlib.import_module("AppKit")

        class NeoAPRSDownload(appkit.NSObject):  # type: ignore[misc, name-defined]
            def download_decideDestinationUsingResponse_suggestedFilename_completionHandler_(
                self, download: Any, response: Any, suggested: str, handler: Any
            ) -> None:
                try:
                    mac_destination(download, str(suggested), handler)
                except Exception:
                    log.error("the download could not be asked for", exc_info=True)
                    _mac_declined.add(download)
                    handler(None)

            def downloadDidFinish_(self, download: Any) -> None:
                _mac_kept.pop(download, None)
                saving = _mac_saving.pop(download, None)
                if saving is None:
                    return
                path, part = saving
                try:
                    os.replace(part, path)
                except OSError as e:
                    log.warning("the download to %s failed: %s", path, e)
                    _remove(part)
                else:
                    log.info("the download is saved to %s", path)

            def download_didFailWithError_resumeData_(self, download: Any, error: Any, data: Any) -> None:
                _mac_kept.pop(download, None)
                saving = _mac_saving.pop(download, None)
                if download in _mac_declined:
                    _mac_declined.discard(download)
                elif saving is None:
                    log.warning("the download failed before its file was chosen: %s", error)
                else:
                    log.warning("the download to %s failed: %s", saving[0], error)
                    _remove(saving[1])

        _mac_downloads.append(NeoAPRSDownload)
    delegate = _mac_kept[download] = _mac_downloads[0].alloc().init()
    download.setDelegate_(delegate)


def _remove(path: str) -> None:
    with contextlib.suppress(FileNotFoundError):
        os.remove(path)


def part_of(path: str) -> str:
    """A name beside `path` that no file has, for the download while it is written."""
    part, n = f"{path}.part", 1
    while os.path.lexists(part):
        part, n = f"{path}.{n}.part", n + 1
    return part


def mac_destination(download: Any, suggested: str, handler: Callable[[Any], None]) -> None:
    """Ask for the download's file in a save panel, a sheet on the window, from the Downloads folder;
    the panel itself asks before a file is replaced. A cancel hands WebKit no file, which cancels.
    WebKit writes to a file of its own beside the chosen one (it never writes over a file), which
    replaces the chosen one when the download has finished."""
    appkit = importlib.import_module("AppKit")
    foundation = importlib.import_module("Foundation")
    panel = appkit.NSSavePanel.savePanel()
    panel.setDirectoryURL_(foundation.NSURL.fileURLWithPath_(os.path.expanduser("~/Downloads")))
    panel.setNameFieldStringValue_(suggested)

    told: list[bool] = []

    def tell(url: Any) -> None:
        told.append(True)
        if url is None:
            _mac_declined.add(download)
        handler(url)

    def answered(response: int) -> None:
        try:
            if response != appkit.NSModalResponseOK:
                tell(None)
                return
            path = str(panel.URL().path())
            if os.path.isdir(path):
                log.warning("the download to %s failed: it is a folder", path)
                tell(None)
                return
            part = part_of(path)
            _mac_saving[download] = (path, part)
            tell(foundation.NSURL.fileURLWithPath_(part))
        except Exception:
            log.error("the download could not be asked for", exc_info=True)
            if not told:
                _mac_saving.pop(download, None)
                tell(None)

    view = download.webView()
    window = view.window() if view is not None else None
    if window is None:
        answered(panel.runModal())
    else:
        panel.beginSheetModalForWindow_completionHandler_(window, answered)


def mac_take_over(judge: Judge) -> None:
    """Make pywebview's Cocoa windows use the routing delegate with `judge`; before the window is made."""
    cocoa = importlib.import_module("webview.platforms.cocoa")
    cocoa.BrowserView.BrowserDelegate = mac_delegate()
    _mac_judge[:] = [judge]
