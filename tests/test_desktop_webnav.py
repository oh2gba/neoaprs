"""Tests for the web window's own routing of links on Linux and macOS (neoaprs/desktop/webnav.py),
against stand-ins for WebKitGTK's policy decisions, pywebview's GTK and Cocoa views and pyobjc."""

import enum
import logging
import sys
import types
from typing import Any

import pytest

from neoaprs.desktop import webnav

PAGE = "http://127.0.0.1:7303/"


class Kind(enum.Enum):
    NAVIGATION_ACTION = 0
    NEW_WINDOW_ACTION = 1
    RESPONSE = 2


class Decision:
    def __init__(self, url: str) -> None:
        self.url = url
        self.ignored = False

    def get_navigation_action(self) -> Any:
        return types.SimpleNamespace(get_request=lambda: types.SimpleNamespace(get_uri=lambda: self.url))

    def ignore(self) -> None:
        self.ignored = True


class View:
    def __init__(self) -> None:
        self.loaded: list[str] = []
        self.handlers: list[tuple[str, Any]] = []
        self.disconnected: list[Any] = []

    def load_uri(self, url: str) -> None:
        self.loaded.append(url)

    def connect(self, signal: str, handler: Any) -> None:
        self.handlers.append((signal, handler))

    def disconnect_by_func(self, handler: Any) -> None:
        self.disconnected.append(handler)


@pytest.fixture
def opened(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    said: list[str] = []
    monkeypatch.setattr("neoaprs.desktop.links.webbrowser.open", lambda url: said.append(url) or True)
    return said


@pytest.fixture
def webkit(monkeypatch: pytest.MonkeyPatch) -> None:
    module = types.ModuleType("gi.repository.WebKit2")
    module.PolicyDecisionType = Kind  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "gi.repository.WebKit2", module)


def loaded_once(page: str = PAGE) -> webnav.Judge:
    """A judge past the loading page."""
    judge = webnav.Judge(lambda: page)
    assert judge.navigation("file:///opt/neoaprs/") == "window", "the loading page comes first and stays"
    return judge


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


def test_the_page_itself_and_its_blobs_stay_in_the_window_and_webkit_decides_how(
    webkit: None, opened: list[str]
) -> None:
    decide = webnav.gtk_policy(loaded_once())
    for url in (PAGE + "#app", "http://127.0.0.1:7303/api/v1/https/certificate", "blob:http://127.0.0.1:7303/0f3c"):
        decision = Decision(url)
        assert decide(View(), decision, Kind.NAVIGATION_ACTION) is False and not decision.ignored, (
            "WebKit's own decision: the page is loaded, a link with `download` becomes a download"
        )
    response = Decision("unused")
    assert decide(View(), response, Kind.RESPONSE) is False and not response.ignored
    assert opened == []


def test_a_new_window_is_never_made_another_site_goes_to_the_browser_and_the_page_comes_into_this_window(
    webkit: None, opened: list[str]
) -> None:
    decide = webnav.gtk_policy(loaded_once())
    view = View()
    qrz = Decision("https://www.qrz.com/db/OH2GBA")
    assert decide(view, qrz, Kind.NEW_WINDOW_ACTION) is True and qrz.ignored
    own = Decision(PAGE + "#app")
    assert decide(view, own, Kind.NEW_WINDOW_ACTION) is True and own.ignored
    assert opened == ["https://www.qrz.com/db/OH2GBA"] and view.loaded == [PAGE + "#app"]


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
    def __init__(self) -> None:
        self.destination: str | None = None
        self.cancelled = False

    def set_destination(self, uri: str) -> None:
        self.destination = uri

    def cancel(self) -> None:
        self.cancelled = True


def gtk_window(monkeypatch: pytest.MonkeyPatch, downloads: str | None, chosen: tuple[str, ...]) -> Any:
    """pywebview's GTK view after take-over; GLib names `downloads` as the Downloads folder; the save
    dialog answers `chosen`."""
    view = View()
    asked: list[tuple[Any, ...]] = []
    browser = types.SimpleNamespace(
        webview=view,
        on_navigation=object(),
        on_download_decide_destination=None,
        create_file_dialog=lambda *args: asked.append(args) or chosen,
    )
    gtk = types.ModuleType("webview.platforms.gtk")
    gtk.BrowserView = types.SimpleNamespace(instances={"master": browser})  # type: ignore[attr-defined]
    gtk.FileDialog = types.SimpleNamespace(SAVE=20)  # type: ignore[attr-defined]
    glib = types.ModuleType("gi.repository.GLib")
    glib.UserDirectory = types.SimpleNamespace(DIRECTORY_DOWNLOAD="download")  # type: ignore[attr-defined]
    glib.get_user_special_dir = lambda which: downloads  # type: ignore[attr-defined]
    glib.get_home_dir = lambda: "/home/oh2gba"  # type: ignore[attr-defined]
    glib.filename_to_uri = lambda path: "file://" + path  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "webview.platforms.gtk", gtk)
    monkeypatch.setitem(sys.modules, "gi.repository.GLib", glib)
    webnav.gtk_take_over(types.SimpleNamespace(uid="master"), loaded_once())
    return types.SimpleNamespace(browser=browser, view=view, asked=asked)


def test_the_gtk_window_has_the_routing_in_place_of_pywebviews_handler(
    monkeypatch: pytest.MonkeyPatch, webkit: None
) -> None:
    window = gtk_window(monkeypatch, "/home/oh2gba/Downloads", ("/home/oh2gba/Downloads/NeoAPRS-CA.crt",))
    assert window.view.disconnected == [window.browser.on_navigation]
    ((signal, handler),) = window.view.handlers
    assert signal == "decide-policy" and callable(handler)
    download = Download()
    assert window.browser.on_download_decide_destination(download, "NeoAPRS-CA.crt") is True
    assert window.asked == [(20, "/home/oh2gba/Downloads", False, "NeoAPRS-CA.crt", ())]
    assert download.destination == "file:///home/oh2gba/Downloads/NeoAPRS-CA.crt" and not download.cancelled


def test_a_desktop_that_names_no_downloads_folder_saves_from_the_home_folder_and_a_cancel_cancels(
    monkeypatch: pytest.MonkeyPatch, webkit: None
) -> None:
    window = gtk_window(monkeypatch, None, ())
    download = Download()
    window.browser.on_download_decide_destination(download, "neoaprs-support.zip")
    assert window.asked[0][1] == "/home/oh2gba", "GTK's dialog refuses no folder (pywebview gave it None)"
    assert download.cancelled and download.destination is None


# macOS: pywebview's delegate class stands in for the Objective-C one; objc.super is Python's


class Request:
    def __init__(self, url: str) -> None:
        self.url = url

    def URL(self) -> Any:
        return types.SimpleNamespace(absoluteString=lambda: self.url)


class Action:
    def __init__(self, url: str, frame: object | None = "main", download: bool = False) -> None:
        self._request, self._frame, self._download = Request(url), frame, download

    def request(self) -> Request:
        return self._request

    def targetFrame(self) -> object | None:
        return self._frame

    def shouldPerformDownload(self) -> bool:
        return self._download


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


@pytest.fixture
def cocoa(monkeypatch: pytest.MonkeyPatch) -> Any:
    module = types.ModuleType("webview.platforms.cocoa")
    module.BrowserView = types.SimpleNamespace(BrowserDelegate=PywebviewDelegate)  # type: ignore[attr-defined]
    objc = types.ModuleType("objc")
    objc.super = super  # type: ignore[attr-defined]
    wk = types.ModuleType("WebKit")
    wk.WKNavigationActionPolicyCancel = "cancel"  # type: ignore[attr-defined]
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
    ]


def test_the_mac_delegate_is_made_once_and_follows_the_window_made_last(cocoa: Any, opened: list[str]) -> None:
    first = cocoa.BrowserView.BrowserDelegate
    webnav.mac_take_over(webnav.Judge(lambda: "http://127.0.0.1:7400/"))
    assert cocoa.BrowserView.BrowserDelegate is first
    view = MacView()
    delegate = first()
    decided(delegate, view, Action("file:///x/"))
    assert decided(delegate, view, Action("http://127.0.0.1:7400/#app")) == ["allow"]
