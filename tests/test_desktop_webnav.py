"""Tests for the web window's own routing of links on Linux and macOS (neoaprs/desktop/webnav.py),
against stand-ins for WebKitGTK's policy decisions, pywebview's GTK and Cocoa views and pyobjc."""

import enum
import logging
import sys
import threading
import types
from pathlib import Path
from typing import Any

import pytest

from neoaprs.desktop import webnav

PAGE = "http://127.0.0.1:7303/"


class Kind(enum.Enum):
    NAVIGATION_ACTION = 0
    NEW_WINDOW_ACTION = 1
    RESPONSE = 2


class NavigationType(enum.Enum):
    LINK_CLICKED = 0
    FORM_SUBMITTED = 1
    BACK_FORWARD = 2
    RELOAD = 3
    FORM_RESUBMITTED = 4
    OTHER = 5


class AutoplayPolicy(enum.Enum):
    ALLOW = 0
    ALLOW_WITHOUT_SOUND = 1
    DENY = 2


class WebsitePolicies:
    def __init__(self, autoplay: AutoplayPolicy = AutoplayPolicy.ALLOW_WITHOUT_SOUND) -> None:
        self.autoplay = autoplay


class Decision:
    """WebKitGTK's policy decision for a navigation: by default a click of the operator on a link."""

    def __init__(self, url: str, kind: NavigationType = NavigationType.LINK_CLICKED, gesture: bool = True) -> None:
        self.url, self.kind, self.gesture = url, kind, gesture
        self.ignored = False
        self.policies: WebsitePolicies | None = None

    def use_with_policies(self, policies: WebsitePolicies) -> None:
        self.policies = policies

    def get_navigation_action(self) -> Any:
        return types.SimpleNamespace(
            get_request=lambda: types.SimpleNamespace(get_uri=lambda: self.url),
            get_navigation_type=lambda: self.kind,
            is_user_gesture=lambda: self.gesture,
        )

    def ignore(self) -> None:
        self.ignored = True


class View:
    """WebKitGTK's web view: its `decide-policy` handlers as GObject keeps them."""

    def __init__(self) -> None:
        self.loaded: list[str] = []
        self.handlers: list[tuple[str, Any]] = []
        self.blocked: list[Any] = []

    def load_uri(self, url: str) -> None:
        self.loaded.append(url)

    def connect(self, signal: str, handler: Any) -> None:
        self.handlers.append((signal, handler))

    def handler_block_by_func(self, handler: Any) -> int:
        found = [h for _s, h in self.handlers if h == handler]
        if not found:
            raise TypeError(f"nothing connected to {handler}")
        self.blocked.append(handler)
        return len(found)

    def handler_unblock_by_func(self, handler: Any) -> int:
        self.blocked.remove(handler)
        return 1


@pytest.fixture
def opened(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    said: list[str] = []
    monkeypatch.setattr("neoaprs.desktop.links.webbrowser.open", lambda url: said.append(url) or True)
    return said


@pytest.fixture
def webkit(monkeypatch: pytest.MonkeyPatch) -> None:
    module = types.ModuleType("gi.repository.WebKit2")
    module.PolicyDecisionType = Kind  # type: ignore[attr-defined]
    module.NavigationType = NavigationType  # type: ignore[attr-defined]
    module.WebsitePolicies = WebsitePolicies  # type: ignore[attr-defined]
    module.AutoplayPolicy = AutoplayPolicy  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "gi.repository.WebKit2", module)


def loaded_once(page: str = PAGE) -> webnav.Judge:
    """A judge past the loading page."""
    judge = webnav.Judge(lambda: page)
    assert judge.navigation("file:///opt/neoaprs/") == "window", "the loading page comes first and stays"
    return judge


def test_the_window_is_loaded_through_its_one_time_address_and_a_page_shut_out_gets_another(
    webkit: None, opened: list[str]
) -> None:
    asked = threading.Event()
    judge = webnav.Judge(lambda: PAGE, asked.set)
    assert judge.navigation("file:///opt/neoaprs/") == "window"
    decide = webnav.gtk_policy(judge)
    view = View()
    once = Decision(PAGE + "open/i8svj4V4g6UGHGm3w3iWRNkywzt9j3Sp#app", NavigationType.OTHER, gesture=False)
    decide(view, once, Kind.NAVIGATION_ACTION)
    assert not once.ignored, "the one-time address is how the window gets the page: it is loaded"
    assert not asked.is_set()
    again = Decision(PAGE + "open", NavigationType.OTHER, gesture=False)
    assert decide(view, again, Kind.NAVIGATION_ACTION) is True and again.ignored, "the ask itself is never loaded"
    assert asked.wait(10), "the page that is not let in is loaded again"
    assert opened == [], "and nothing of it goes to the browser"


def test_a_link_to_another_site_goes_to_the_browser_and_the_window_keeps_its_page(
    webkit: None, opened: list[str]
) -> None:
    decide = webnav.gtk_policy(loaded_once())
    view = View()
    outside = Decision("https://neo.oh2gba.eu/")
    assert decide(view, outside, Kind.NAVIGATION_ACTION) is True and outside.ignored
    secure = Decision("https://127.0.0.1:7304/")
    assert decide(view, secure, Kind.NAVIGATION_ACTION) is True and secure.ignored, (
        "the secure page is somebody else's address to the window: the browser shows its certificate"
    )
    assert opened == ["https://neo.oh2gba.eu/", "https://127.0.0.1:7304/"] and view.loaded == []


def test_the_page_itself_its_certificate_and_its_blobs_stay_in_the_window_with_sound_allowed(
    webkit: None, opened: list[str]
) -> None:
    decide = webnav.gtk_policy(loaded_once())
    for url in (
        PAGE + "#app",
        "http://127.0.0.1:7303/?lang=fi#app",
        "http://127.0.0.1:7303/neoaprs-ca.crt",
        "blob:http://127.0.0.1:7303/0f3c",
    ):
        decision = Decision(url)
        assert decide(View(), decision, Kind.NAVIGATION_ACTION) is True and not decision.ignored, (
            "used as WebKit's own use would: the page is loaded, a link with `download` becomes a download"
        )
        assert decision.policies is not None and decision.policies.autoplay is AutoplayPolicy.ALLOW, (
            "the page's chime may start before any click"
        )
    reload = Decision(PAGE + "#app", NavigationType.RELOAD, gesture=False)
    assert decide(View(), reload, Kind.NAVIGATION_ACTION) is True and not reload.ignored
    assert reload.policies is not None and reload.policies.autoplay is AutoplayPolicy.ALLOW
    response = Decision("unused")
    assert decide(View(), response, Kind.RESPONSE) is False and not response.ignored
    assert opened == []


def test_another_address_of_the_daemon_never_replaces_the_page_and_is_logged(
    webkit: None, opened: list[str], caplog: pytest.LogCaptureFixture
) -> None:
    decide = webnav.gtk_policy(loaded_once())
    caplog.set_level(logging.INFO, logger="neoaprs.desktop")
    view = View()
    for url in (
        "http://127.0.0.1:7303/api/v1/support",
        "http://127.0.0.1:7303/ws",
        "http://127.0.0.1:7303/assets/x.js",
    ):
        decision = Decision(url)
        assert decide(view, decision, Kind.NAVIGATION_ACTION) is True and decision.ignored
    own = Decision("http://127.0.0.1:7303/api/v1/support")
    assert decide(view, own, Kind.NEW_WINDOW_ACTION) is True and own.ignored
    assert opened == [] and view.loaded == []
    assert caplog.messages == [
        "not opened: http://127.0.0.1:7303/api/v1/support",
        "not opened: http://127.0.0.1:7303/ws",
        "not opened: http://127.0.0.1:7303/assets/x.js",
        "not opened: http://127.0.0.1:7303/api/v1/support",
    ]


def test_back_and_forward_do_nothing_so_the_loading_page_never_comes_back(
    webkit: None, opened: list[str], caplog: pytest.LogCaptureFixture
) -> None:
    decide = webnav.gtk_policy(loaded_once())
    caplog.set_level(logging.INFO, logger="neoaprs.desktop")
    for url in ("about:blank", PAGE + "#app", "https://neo.oh2gba.eu/"):
        decision = Decision(url, NavigationType.BACK_FORWARD)
        assert decide(View(), decision, Kind.NAVIGATION_ACTION) is True and decision.ignored
    assert opened == []
    assert caplog.messages == [
        "not followed: back or forward to about:blank",
        f"not followed: back or forward to {PAGE}#app",
        "not followed: back or forward to https://neo.oh2gba.eu/",
    ]


def test_the_loading_page_does_not_come_back_once_it_has_gone(webkit: None, opened: list[str]) -> None:
    decide = webnav.gtk_policy(loaded_once())
    blank = Decision("about:blank", NavigationType.OTHER, gesture=False)
    assert decide(View(), blank, Kind.NAVIGATION_ACTION) is True and blank.ignored


def test_only_a_click_of_the_operator_reaches_the_browser(
    webkit: None, opened: list[str], caplog: pytest.LogCaptureFixture
) -> None:
    decide = webnav.gtk_policy(loaded_once())
    caplog.set_level(logging.INFO, logger="neoaprs.desktop")
    view = View()
    script = Decision("https://evil.example/", NavigationType.OTHER, gesture=False)
    assert decide(view, script, Kind.NAVIGATION_ACTION) is True and script.ignored
    popup = Decision("https://evil.example/popup", NavigationType.OTHER, gesture=False)
    assert decide(view, popup, Kind.NEW_WINDOW_ACTION) is True and popup.ignored
    assert opened == [] and view.loaded == []
    assert caplog.messages == [
        "not opened, no click of the operator: https://evil.example/",
        "not opened, no click of the operator: https://evil.example/popup",
    ]
    clicked = Decision("https://www.qrz.com/db/OH2GBA")
    assert decide(view, clicked, Kind.NEW_WINDOW_ACTION) is True and opened == ["https://www.qrz.com/db/OH2GBA"]


def test_a_mail_link_reaches_the_mail_program_without_an_attachment_and_a_long_one_not_at_all(
    webkit: None, opened: list[str], caplog: pytest.LogCaptureFixture
) -> None:
    decide = webnav.gtk_policy(loaded_once())
    caplog.set_level(logging.INFO, logger="neoaprs.desktop")
    mail = Decision("mailto:neo@oh2gba.eu?subject=Hi&attach=/home/oh2gba/.ssh/id_ed25519")
    assert decide(View(), mail, Kind.NEW_WINDOW_ACTION) is True
    long = Decision("mailto:neo@oh2gba.eu?body=" + "x" * 3000)
    assert decide(View(), long, Kind.NAVIGATION_ACTION) is True and long.ignored
    assert opened == ["mailto:neo@oh2gba.eu?subject=Hi"]
    assert caplog.messages == ["not opened: " + long.url]


def test_an_address_no_browser_should_open_is_left_and_logged(
    webkit: None, opened: list[str], caplog: pytest.LogCaptureFixture
) -> None:
    decide = webnav.gtk_policy(loaded_once())
    caplog.set_level(logging.INFO, logger="neoaprs.desktop")
    for kind in (Kind.NAVIGATION_ACTION, Kind.NEW_WINDOW_ACTION):
        decision = Decision("file:///etc/passwd")
        assert decide(View(), decision, kind) is True and decision.ignored
    assert opened == [] and caplog.messages == ["not opened: file:///etc/passwd"] * 2


def test_the_address_is_judged_against_the_page_the_window_has_now(webkit: None, opened: list[str]) -> None:
    page = ["http://127.0.0.1:7303/"]
    judge = webnav.Judge(lambda: page[0])
    judge.navigation("file:///opt/neoaprs/")
    page[0] = "http://192.168.1.20:7303/"
    assert judge.navigation("http://192.168.1.20:7303/#app") == "window"
    assert judge.navigation("http://127.0.0.1:7303/") == "browser"


class Download:
    """WebKitGTK's download as the save step sees it."""

    def __init__(self) -> None:
        self.destination: str | None = None
        self.cancelled = False
        self.overwrite = False
        self.handlers: dict[str, Any] = {}

    def set_destination(self, uri: str) -> None:
        self.destination = uri

    def get_destination(self) -> str | None:
        return self.destination

    def set_allow_overwrite(self, allowed: bool) -> None:
        self.overwrite = allowed

    def cancel(self) -> None:
        self.cancelled = True

    def connect(self, signal: str, handler: Any) -> None:
        self.handlers[signal] = handler


class FileChooserDialog:
    """GTK's save dialog: answers what the test gave it, and records what it was told."""

    made: list["FileChooserDialog"] = []
    answer: tuple[int, str | None] = (-6, None)

    def __init__(self, title: str, transient_for: Any, action: Any) -> None:
        self.title, self.parent, self.action = title, transient_for, action
        self.told: dict[str, Any] = {}
        self.destroyed = False
        FileChooserDialog.made.append(self)

    def add_buttons(self, *buttons: Any) -> None:
        self.told["buttons"] = buttons

    def set_do_overwrite_confirmation(self, on: bool) -> None:
        self.told["confirm"] = on

    def set_current_folder(self, folder: str) -> None:
        self.told["folder"] = folder

    def set_current_name(self, name: str) -> None:
        self.told["name"] = name

    def run(self) -> int:
        return self.answer[0]

    def get_filename(self) -> str | None:
        return self.answer[1]

    def destroy(self) -> None:
        self.destroyed = True


OK, CANCEL = -5, -6


class PywebviewBrowserView:
    """pywebview's GTK BrowserView: its __init__ connects `self.on_navigation`, as pywebview does,
    before the page is loaded."""

    instances: dict[str, Any] = {}
    asked: list[Any] = []

    def __init__(self, uid: str = "master") -> None:
        self.webview = View()
        self.window = "the GTK window"
        self.localization = {"global.saveFile": "Save file"}
        self.webview.connect("decide-policy", self.on_navigation)
        type(self).instances[uid] = self

    def on_navigation(self, webview: Any, decision: Any, kind: Any) -> None:
        self.asked.append(decision)

    def on_download_decide_destination(self, download: Any, suggested: str) -> None:
        self.asked.append(download)


def gtk_toolkit(monkeypatch: pytest.MonkeyPatch, downloads: str | None, answer: tuple[int, str | None]) -> Any:
    """pywebview's GTK module, GLib (which names `downloads` as the Downloads folder) and GTK (whose save
    dialog answers `answer`)."""
    view = type("BrowserView", (PywebviewBrowserView,), {"instances": {}, "asked": []})
    gtk = types.ModuleType("webview.platforms.gtk")
    gtk.BrowserView = view  # type: ignore[attr-defined]
    glib = types.ModuleType("gi.repository.GLib")
    glib.UserDirectory = types.SimpleNamespace(DIRECTORY_DOWNLOAD="download")  # type: ignore[attr-defined]
    glib.get_user_special_dir = lambda which: downloads  # type: ignore[attr-defined]
    glib.get_home_dir = lambda: "/home/oh2gba"  # type: ignore[attr-defined]
    glib.filename_to_uri = lambda path: "file://" + path  # type: ignore[attr-defined]
    widgets = types.ModuleType("gi.repository.Gtk")
    widgets.FileChooserDialog = FileChooserDialog  # type: ignore[attr-defined]
    widgets.FileChooserAction = types.SimpleNamespace(SAVE="save")  # type: ignore[attr-defined]
    widgets.ResponseType = types.SimpleNamespace(OK=OK, CANCEL=CANCEL)  # type: ignore[attr-defined]
    widgets.STOCK_CANCEL, widgets.STOCK_SAVE = "gtk-cancel", "gtk-save"  # type: ignore[attr-defined]
    FileChooserDialog.made, FileChooserDialog.answer = [], answer
    for name, module in (("webview.platforms.gtk", gtk), ("gi.repository.GLib", glib), ("gi.repository.Gtk", widgets)):
        monkeypatch.setitem(sys.modules, name, module)
    monkeypatch.setattr(webnav, "_gtk_routing", [])
    return view


def test_the_gtk_view_connects_the_routing_from_its_start_and_pywebviews_handler_never(
    monkeypatch: pytest.MonkeyPatch, webkit: None, opened: list[str]
) -> None:
    view = gtk_toolkit(monkeypatch, "/home/oh2gba/Downloads", (CANCEL, None))
    webnav.gtk_take_over(loaded_once())
    browser = view()
    ((signal, handler),) = browser.webview.handlers
    assert signal == "decide-policy"
    outside = Decision("https://neo.oh2gba.eu/")
    assert handler(browser.webview, outside, Kind.NAVIGATION_ACTION) is True and outside.ignored
    assert view.asked == [] and opened == ["https://neo.oh2gba.eu/"], "pywebview's own handler is not there"
    webnav.gtk_check(types.SimpleNamespace(uid="master"))
    assert browser.webview.blocked == [], "blocked only to see it is connected"


def test_a_gtk_view_not_as_the_routing_expects_is_refused_before_the_window_is_made(
    monkeypatch: pytest.MonkeyPatch, webkit: None
) -> None:
    view = gtk_toolkit(monkeypatch, None, (CANCEL, None))
    monkeypatch.delattr(PywebviewBrowserView, "on_download_decide_destination")
    with pytest.raises(RuntimeError, match="on_download_decide_destination"):
        webnav.gtk_take_over(loaded_once())
    assert view.on_navigation is PywebviewBrowserView.on_navigation


def test_a_gtk_view_that_connected_another_handler_fails_the_check(
    monkeypatch: pytest.MonkeyPatch, webkit: None
) -> None:
    view = gtk_toolkit(monkeypatch, None, (CANCEL, None))
    webnav.gtk_take_over(loaded_once())
    browser = view()
    browser.webview.handlers.clear()
    with pytest.raises(TypeError, match="nothing connected"):
        webnav.gtk_check(types.SimpleNamespace(uid="master"))
    view.on_navigation = PywebviewBrowserView.on_navigation
    with pytest.raises(RuntimeError, match="another navigation handler"):
        webnav.gtk_check(types.SimpleNamespace(uid="master"))
    monkeypatch.setattr(webnav, "_gtk_routing", [])
    with pytest.raises(RuntimeError, match="another navigation handler"):
        webnav.gtk_check(types.SimpleNamespace(uid="master"))


def test_a_download_is_saved_where_the_dialog_says_which_asks_before_it_replaces_a_file(
    monkeypatch: pytest.MonkeyPatch, webkit: None
) -> None:
    view = gtk_toolkit(monkeypatch, "/home/oh2gba/Downloads", (OK, "/home/oh2gba/Downloads/NeoAPRS-CA.crt"))
    webnav.gtk_take_over(loaded_once())
    browser = view()
    download = Download()
    assert browser.on_download_decide_destination(download, "NeoAPRS-CA.crt") is True
    (dialog,) = FileChooserDialog.made
    assert dialog.title == "Save file" and dialog.parent == "the GTK window" and dialog.action == "save"
    assert dialog.told == {
        "buttons": ("gtk-cancel", CANCEL, "gtk-save", OK),
        "confirm": True,
        "folder": "/home/oh2gba/Downloads",
        "name": "NeoAPRS-CA.crt",
    }
    assert dialog.destroyed and view.asked == []
    assert download.destination == "file:///home/oh2gba/Downloads/NeoAPRS-CA.crt" and not download.cancelled
    assert download.overwrite, "the dialog asked: WebKit may replace the file, which it refuses otherwise"


def test_a_desktop_that_names_no_downloads_folder_saves_from_the_home_folder_and_a_cancel_cancels(
    monkeypatch: pytest.MonkeyPatch, webkit: None
) -> None:
    view = gtk_toolkit(monkeypatch, None, (CANCEL, None))
    webnav.gtk_take_over(loaded_once())
    download = Download()
    view().on_download_decide_destination(download, "neoaprs-support.zip")
    (dialog,) = FileChooserDialog.made
    assert dialog.told["folder"] == "/home/oh2gba", "GTK's dialog refuses no folder (pywebview gave it None)"
    assert download.cancelled and download.destination is None and not download.overwrite and dialog.destroyed
    assert download.handlers == {}, "a cancel is no failure"


def test_a_download_that_fails_is_written_to_the_log(
    monkeypatch: pytest.MonkeyPatch, webkit: None, caplog: pytest.LogCaptureFixture
) -> None:
    view = gtk_toolkit(monkeypatch, "/home/oh2gba/Downloads", (OK, "/home/oh2gba/Downloads/x.zip"))
    webnav.gtk_take_over(loaded_once())
    download = Download()
    view().on_download_decide_destination(download, "x.zip")
    download.handlers["failed"](download, types.SimpleNamespace(message="Error opening file: Permission denied"))
    assert caplog.messages == [
        "the download to file:///home/oh2gba/Downloads/x.zip failed: Error opening file: Permission denied"
    ]


# macOS: pywebview's delegate class stands in for the Objective-C one; objc.super is Python's


class Request:
    def __init__(self, url: str) -> None:
        self.url = url

    def URL(self) -> Any:
        return types.SimpleNamespace(absoluteString=lambda: self.url)


LINK, BACK_FORWARD, OTHER = 0, 2, -1


class Frame:
    def __init__(self, main: bool) -> None:
        self.main = main

    def isMainFrame(self) -> bool:
        return self.main


class Action:
    """WKNavigationAction: by default a click of the operator on a link in the main frame."""

    def __init__(self, url: str, frame: str | None = "main", download: bool = False, kind: int = LINK) -> None:
        self._request, self._download, self._kind = Request(url), download, kind
        self._frame = None if frame is None else Frame(frame == "main")

    def request(self) -> Request:
        return self._request

    def targetFrame(self) -> Frame | None:
        return self._frame

    def shouldPerformDownload(self) -> bool:
        return self._download

    def navigationType(self) -> int:
        return self._kind


class MacView:
    def __init__(self) -> None:
        self.requests: list[str] = []

    def loadRequest_(self, request: Request) -> None:
        self.requests.append(request.url)


class PywebviewDelegate:
    asked: list[str] = []

    def webView_decidePolicyForNavigationAction_decisionHandler_(self, view: Any, action: Any, handler: Any) -> None:
        self.asked.append(action.request().url)
        handler("download" if action.shouldPerformDownload() else "allow")

    def webView_decidePolicyForNavigationResponse_decisionHandler_(
        self, view: Any, response: Any, handler: Any
    ) -> None:
        handler("shown by pywebview")


@pytest.fixture
def cocoa(monkeypatch: pytest.MonkeyPatch) -> Any:
    module = types.ModuleType("webview.platforms.cocoa")
    module.BrowserView = types.SimpleNamespace(BrowserDelegate=PywebviewDelegate)  # type: ignore[attr-defined]
    objc = types.ModuleType("objc")
    objc.super = super  # type: ignore[attr-defined]
    wk = types.ModuleType("WebKit")
    wk.WKNavigationActionPolicyCancel = "cancel"  # type: ignore[attr-defined]
    wk.WKNavigationTypeLinkActivated = LINK  # type: ignore[attr-defined]
    wk.WKNavigationTypeBackForward = BACK_FORWARD  # type: ignore[attr-defined]
    for name, m in (("webview.platforms.cocoa", module), ("objc", objc), ("WebKit", wk)):
        monkeypatch.setitem(sys.modules, name, m)
    monkeypatch.setattr(webnav, "_mac_delegate", [])
    monkeypatch.setattr(webnav, "_mac_judge", [])
    PywebviewDelegate.asked = []
    webnav.mac_take_over(webnav.Judge(lambda: PAGE))
    return module


def decided(delegate: Any, view: MacView, action: Action) -> list[str]:
    said: list[str] = []
    delegate.webView_decidePolicyForNavigationAction_decisionHandler_(view, action, said.append)
    return said


def test_the_mac_window_routes_as_linuxs_and_leaves_its_page_and_downloads_to_pywebview(
    cocoa: Any, opened: list[str]
) -> None:
    delegate = cocoa.BrowserView.BrowserDelegate()
    assert type(delegate).__mro__[1] is PywebviewDelegate
    view = MacView()
    assert decided(delegate, view, Action("file:///Applications/NeoAPRS.app/")) == ["allow"]
    assert decided(delegate, view, Action(PAGE + "#app")) == ["allow"]
    assert decided(delegate, view, Action("https://neo.oh2gba.eu/")) == ["cancel"]
    assert decided(delegate, view, Action("blob:http://127.0.0.1:7303/0f3c", download=True)) == ["download"]
    assert decided(delegate, view, Action("http://127.0.0.1:7303/neoaprs-ca.crt", download=True)) == ["download"]
    assert decided(delegate, view, Action("https://www.qrz.com/db/OH2GBA", frame=None)) == ["cancel"]
    assert decided(delegate, view, Action(PAGE, frame=None)) == ["cancel"] and view.requests == [PAGE]
    created = delegate.webView_createWebViewWithConfiguration_forNavigationAction_windowFeatures_(
        view, None, Action("https://aprs.fi/"), None
    )
    assert created is None
    assert opened == ["https://neo.oh2gba.eu/", "https://www.qrz.com/db/OH2GBA", "https://aprs.fi/"]
    assert PywebviewDelegate.asked == [
        "file:///Applications/NeoAPRS.app/",
        PAGE + "#app",
        "blob:http://127.0.0.1:7303/0f3c",
        "http://127.0.0.1:7303/neoaprs-ca.crt",
    ]


def test_the_mac_window_goes_neither_back_nor_forward_nor_to_another_address_of_the_daemon(
    cocoa: Any, opened: list[str], caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, logger="neoaprs.desktop")
    delegate = cocoa.BrowserView.BrowserDelegate()
    view = MacView()
    decided(delegate, view, Action("file:///Applications/NeoAPRS.app/"))
    assert decided(delegate, view, Action(PAGE + "#app", kind=BACK_FORWARD)) == ["cancel"]
    assert decided(delegate, view, Action("http://127.0.0.1:7303/api/v1/support")) == ["cancel"]
    assert decided(delegate, view, Action("http://127.0.0.1:7303/ws", frame=None)) == ["cancel"]
    assert view.requests == [] and opened == []
    assert PywebviewDelegate.asked == ["file:///Applications/NeoAPRS.app/"]
    assert caplog.messages == [
        f"not followed: back or forward to {PAGE}#app",
        "not opened: http://127.0.0.1:7303/api/v1/support",
        "not opened: http://127.0.0.1:7303/ws",
    ]


def test_on_the_mac_only_a_click_of_the_operator_in_the_main_frame_reaches_the_browser(
    cocoa: Any, opened: list[str], caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, logger="neoaprs.desktop")
    delegate = cocoa.BrowserView.BrowserDelegate()
    view = MacView()
    decided(delegate, view, Action("file:///Applications/NeoAPRS.app/"))
    assert decided(delegate, view, Action("https://evil.example/", kind=OTHER)) == ["cancel"]
    assert decided(delegate, view, Action("https://evil.example/frame", frame="sub")) == ["cancel"]
    assert decided(delegate, view, Action("https://evil.example/popup", frame=None, kind=OTHER)) == ["cancel"]
    created = delegate.webView_createWebViewWithConfiguration_forNavigationAction_windowFeatures_(
        view, None, Action("https://evil.example/window", kind=OTHER), None
    )
    assert created is None and opened == []
    assert caplog.messages == [
        "not opened, no click of the operator: https://evil.example/",
        "not opened, no click of the operator: https://evil.example/frame",
        "not opened, no click of the operator: https://evil.example/popup",
        "not opened, no click of the operator: https://evil.example/window",
    ]
    assert decided(delegate, view, Action("mailto:neo@oh2gba.eu?attach=/etc/passwd")) == ["cancel"]
    assert opened == ["mailto:neo@oh2gba.eu"]


def test_the_mac_delegate_is_made_once_and_follows_the_window_made_last(cocoa: Any, opened: list[str]) -> None:
    first = cocoa.BrowserView.BrowserDelegate
    webnav.mac_take_over(webnav.Judge(lambda: "http://127.0.0.1:7400/"))
    assert cocoa.BrowserView.BrowserDelegate is first
    view = MacView()
    delegate = first()
    decided(delegate, view, Action("file:///x/"))
    assert decided(delegate, view, Action("http://127.0.0.1:7400/#app")) == ["allow"]


class SavePanel:
    """NSSavePanel as a sheet: records what it was told; the test answers it."""

    made: list["SavePanel"] = []

    def __init__(self) -> None:
        self.folder: str | None = None
        self.name: str | None = None
        self.window: Any = None
        self.answer: Any = None
        self.chosen: str | None = None
        SavePanel.made.append(self)

    @classmethod
    def savePanel(cls) -> "SavePanel":
        return cls()

    def setDirectoryURL_(self, url: Any) -> None:
        self.folder = url.path()

    def setNameFieldStringValue_(self, name: str) -> None:
        self.name = name

    def beginSheetModalForWindow_completionHandler_(self, window: Any, answer: Any) -> None:
        self.window, self.answer = window, answer

    def URL(self) -> Any:
        return FileURL(self.chosen or "")

    def press(self, chosen: str | None) -> None:
        self.chosen = chosen
        self.answer(OK if chosen is not None else CANCEL)


class FileURL:
    def __init__(self, path: str) -> None:
        self._path = path

    def path(self) -> str:
        return self._path

    @classmethod
    def fileURLWithPath_(cls, path: str) -> "FileURL":
        return cls(path)


OK, CANCEL = 1, 0


class NSObject:
    @classmethod
    def alloc(cls) -> Any:
        return cls()

    def init(self) -> Any:
        return self


class WKDownload:
    def __init__(self, window: Any = "the window") -> None:
        self.delegate: Any = None
        self._view = types.SimpleNamespace(window=lambda: window)

    def setDelegate_(self, delegate: Any) -> None:
        self.delegate = delegate

    def webView(self) -> Any:
        return self._view


class Response:
    """WKNavigationResponse"""

    def __init__(self, shown: bool) -> None:
        self.shown = shown

    def canShowMIMEType(self) -> bool:
        return self.shown


@pytest.fixture
def appkit(cocoa: Any, monkeypatch: pytest.MonkeyPatch, tmp_path: Any) -> Any:
    kit = types.ModuleType("AppKit")
    kit.NSObject = NSObject  # type: ignore[attr-defined]
    kit.NSSavePanel = SavePanel  # type: ignore[attr-defined]
    kit.NSModalResponseOK = OK  # type: ignore[attr-defined]
    foundation = types.ModuleType("Foundation")
    foundation.NSURL = FileURL  # type: ignore[attr-defined]
    sys.modules["WebKit"].WKNavigationResponsePolicyDownload = "download"  # type: ignore[attr-defined]
    sys.modules["WebKit"].WKNavigationResponsePolicyCancel = "cancel response"  # type: ignore[attr-defined]
    for name, m in (("AppKit", kit), ("Foundation", foundation)):
        monkeypatch.setitem(sys.modules, name, m)
    monkeypatch.setattr(webnav, "_mac_downloads", [])
    monkeypatch.setattr(webnav, "_mac_saving", {})
    monkeypatch.setattr(webnav, "_mac_kept", {})
    monkeypatch.setattr(webnav, "_mac_declined", set())
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    SavePanel.made = []
    return kit


def started(delegate: Any, download: WKDownload) -> list[Any]:
    """The download begun from a link, its destination asked for; returns what WebKit is told."""
    delegate.webView_navigationAction_didBecomeDownload_(None, Action(PAGE + "x", download=True), download)
    told: list[Any] = []
    download.delegate.download_decideDestinationUsingResponse_suggestedFilename_completionHandler_(
        download, None, "NeoAPRS-CA.crt", told.append
    )
    return told


def test_a_mac_download_asks_in_a_sheet_on_the_window_from_the_downloads_folder_and_saves_where_chosen(
    appkit: Any, tmp_path: Any, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, logger="neoaprs.desktop")
    delegate = webnav.mac_delegate()()
    download = WKDownload()
    told = started(delegate, download)
    (panel,) = SavePanel.made
    assert (Path(panel.folder), panel.name, panel.window, told) == (
        tmp_path / "Downloads",
        "NeoAPRS-CA.crt",
        "the window",
        [],
    )
    panel.press(str(tmp_path / "chosen.crt"))
    assert [url.path() for url in told] == [str(tmp_path / "chosen.crt.part")]
    (tmp_path / "chosen.crt.part").write_text("the certificate")
    download.delegate.downloadDidFinish_(download)
    assert (tmp_path / "chosen.crt").read_text() == "the certificate"
    assert caplog.messages == [f"the download is saved to {tmp_path / 'chosen.crt'}"]


def test_a_mac_download_replaces_the_file_the_panel_asked_about_only_when_it_has_finished(
    appkit: Any, tmp_path: Any, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, logger="neoaprs.desktop")
    old = tmp_path / "NeoAPRS-CA.crt"
    old.write_text("an older file of the same name")
    download = WKDownload()
    told = started(webnav.mac_delegate()(), download)
    SavePanel.made[0].press(str(old))
    (part,) = (Path(url.path()) for url in told)
    assert (part.parent, part.exists(), old.read_text()) == (tmp_path, False, "an older file of the same name")
    part.write_text("the new certificate")
    download.delegate.downloadDidFinish_(download)
    assert old.read_text() == "the new certificate" and sorted(tmp_path.iterdir()) == [old]
    assert caplog.messages == [f"the download is saved to {old}"]


@pytest.mark.parametrize("error", ["The disk is full", "cancelled"])
def test_a_mac_download_that_fails_or_is_cancelled_by_webkit_leaves_the_old_file_and_no_part_of_the_new(
    appkit: Any, tmp_path: Any, caplog: pytest.LogCaptureFixture, error: str
) -> None:
    old = tmp_path / "notes.txt"
    old.write_text("the operator's own notes")
    download = WKDownload()
    told = started(webnav.mac_delegate()(), download)
    SavePanel.made[0].press(str(old))
    Path(told[0].path()).write_text("half of the logs")
    download.delegate.download_didFailWithError_resumeData_(download, error, None)
    assert old.read_text() == "the operator's own notes" and sorted(tmp_path.iterdir()) == [old]
    assert [(r.levelname, r.message) for r in caplog.records] == [("WARNING", f"the download to {old} failed: {error}")]


def test_a_mac_download_never_writes_over_a_file_that_has_the_name_of_its_part(appkit: Any, tmp_path: Any) -> None:
    taken = tmp_path / "x.zip.part"
    taken.write_text("someone's")
    download = WKDownload()
    told = started(webnav.mac_delegate()(), download)
    SavePanel.made[0].press(str(tmp_path / "x.zip"))
    part = Path(told[0].path())
    assert part.parent == tmp_path and part != taken and not part.exists()
    part.write_text("the logs")
    download.delegate.downloadDidFinish_(download)
    assert ((tmp_path / "x.zip").read_text(), taken.read_text()) == ("the logs", "someone's")


def test_a_mac_download_onto_a_folder_is_refused_and_the_folder_kept(
    appkit: Any, tmp_path: Any, caplog: pytest.LogCaptureFixture
) -> None:
    folder = tmp_path / "logs"
    folder.mkdir()
    told = started(webnav.mac_delegate()(), WKDownload())
    SavePanel.made[0].press(str(folder))
    assert told == [None] and folder.is_dir()
    assert [r.levelname for r in caplog.records] == ["WARNING"]


def test_a_mac_download_that_fails_before_its_file_is_chosen_is_written_to_the_log(
    appkit: Any, caplog: pytest.LogCaptureFixture
) -> None:
    download = WKDownload()
    webnav.mac_delegate()().webView_navigationResponse_didBecomeDownload_(None, Response(False), download)
    download.delegate.download_didFailWithError_resumeData_(download, "The server is not reachable", None)
    assert [(r.levelname, r.message) for r in caplog.records] == [
        ("WARNING", "the download failed before its file was chosen: The server is not reachable")
    ]


def test_a_cancelled_mac_download_saves_nothing_and_logs_no_failure(
    appkit: Any, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, logger="neoaprs.desktop")
    download = WKDownload()
    told = started(webnav.mac_delegate()(), download)
    SavePanel.made[0].press(None)
    assert told == [None]
    download.delegate.download_didFailWithError_resumeData_(download, "cancelled", None)
    assert caplog.messages == []


def test_a_mac_window_without_its_window_asks_in_a_panel_of_its_own(appkit: Any, tmp_path: Any) -> None:
    download = WKDownload(window=None)
    told: list[Any] = []
    webnav.mac_delegate()().webView_navigationResponse_didBecomeDownload_(None, Response(False), download)
    ran: list[bool] = []
    SavePanel.runModal = lambda self: ran.append(True) or OK  # type: ignore[attr-defined]
    try:
        download.delegate.download_decideDestinationUsingResponse_suggestedFilename_completionHandler_(
            download, None, "x.txt", told.append
        )
    finally:
        del SavePanel.runModal  # type: ignore[attr-defined]
    assert ran == [True] and len(told) == 1


def test_a_response_the_mac_window_cannot_show_is_a_download_of_its_own_and_one_it_can_is_pywebviews(
    appkit: Any,
) -> None:
    delegate = webnav.mac_delegate()()
    said: list[Any] = []
    delegate.webView_decidePolicyForNavigationResponse_decisionHandler_(None, Response(False), said.append)
    assert said == ["download"]
    delegate.webView_decidePolicyForNavigationResponse_decisionHandler_(None, Response(True), said.append)
    assert said == ["download", "shown by pywebview"]


class Broken(Exception):
    pass


def raises(*args: Any) -> Any:
    raise Broken("a step of the routing failed")


def test_a_fault_in_the_gtk_routing_blocks_the_navigation_and_is_logged_once(
    webkit: None, opened: list[str], caplog: pytest.LogCaptureFixture
) -> None:
    decide = webnav.gtk_policy(loaded_once())
    decision = Decision("https://neo.oh2gba.eu/")
    decision.get_navigation_action = raises  # type: ignore[method-assign]
    assert decide(View(), decision, Kind.NAVIGATION_ACTION) is True
    assert decision.ignored and opened == []
    assert [(r.levelname, r.message) for r in caplog.records] == [
        ("ERROR", "the window's routing failed: the navigation is blocked")
    ]


def test_a_fault_in_the_mac_routing_cancels_the_navigation_and_is_logged_once(
    cocoa: Any, opened: list[str], caplog: pytest.LogCaptureFixture
) -> None:
    delegate = cocoa.BrowserView.BrowserDelegate()
    view = MacView()
    decided(delegate, view, Action("file:///Applications/NeoAPRS.app/"))
    action = Action("https://neo.oh2gba.eu/")
    action.request = raises  # type: ignore[method-assign]
    assert decided(delegate, view, action) == ["cancel"]
    assert opened == [] and view.requests == []
    assert [(r.levelname, r.message) for r in caplog.records] == [
        ("ERROR", "the window's routing failed: the navigation is blocked")
    ]


def test_a_fault_in_a_mac_download_cancels_it_and_is_logged(
    appkit: Any, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setattr(SavePanel, "savePanel", raises)
    told = started(webnav.mac_delegate()(), WKDownload())
    assert told == [None]
    assert [(r.levelname, r.message) for r in caplog.records] == [("ERROR", "the download could not be asked for")]


def test_a_fault_in_a_mac_response_decision_cancels_it(appkit: Any, caplog: pytest.LogCaptureFixture) -> None:
    response = Response(False)
    response.canShowMIMEType = raises  # type: ignore[method-assign]
    said: list[Any] = []
    webnav.mac_delegate()().webView_decidePolicyForNavigationResponse_decisionHandler_(None, response, said.append)
    assert said == ["cancel response"]
    assert [r.levelname for r in caplog.records] == ["ERROR"]


def test_a_fault_in_pywebviews_response_decision_cancels_it_and_is_logged(
    appkit: Any, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setattr(PywebviewDelegate, "webView_decidePolicyForNavigationResponse_decisionHandler_", raises)
    said: list[Any] = []
    webnav.mac_delegate()().webView_decidePolicyForNavigationResponse_decisionHandler_(
        None, Response(True), said.append
    )
    assert said == ["cancel response"]
    assert [(r.levelname, r.message) for r in caplog.records] == [
        ("ERROR", "the window's routing failed: the response is not shown")
    ]


def test_a_fault_in_the_answer_of_the_mac_save_panel_cancels_the_download_and_is_logged(
    appkit: Any, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    download = WKDownload()
    told = started(webnav.mac_delegate()(), download)
    monkeypatch.setattr(SavePanel, "URL", raises)
    SavePanel.made[0].press("/somewhere/x.zip")
    assert told == [None]
    download.delegate.download_didFailWithError_resumeData_(download, "cancelled", None)
    assert [(r.levelname, r.message) for r in caplog.records] == [("ERROR", "the download could not be asked for")]


def test_a_webkit_that_cannot_allow_autoplay_still_loads_the_page_by_its_own_decision(
    webkit: None, opened: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delattr(sys.modules["gi.repository.WebKit2"], "WebsitePolicies")
    decide = webnav.gtk_policy(loaded_once())
    decision = Decision(PAGE + "#app")
    assert decide(View(), decision, Kind.NAVIGATION_ACTION) is False and not decision.ignored
    assert decision.policies is None
