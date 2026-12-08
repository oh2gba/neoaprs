"""The switches of the Android app (packaging/android), proven here by pretending the platform: the radio
types it offers, a `bt://` port through the shell's Bluetooth bridge, its paired devices, a daemon on a
thread of its own, a program that starts without the libraries Android lacks, and the operator being only
the app's own WebView, which carries the shell's token.
"""

import asyncio
import functools
import importlib.util
import inspect
import os
import re
import subprocess
import sys
import threading
from dataclasses import replace
from pathlib import Path

import pytest
import tornado.httputil
from tornado.httpclient import HTTPClientError

from neoaprs import androidapp, androidbt, btpaired, daemon, serialprobe
from neoaprs.cli.logfile import PAGE_FILE
from neoaprs.config import DEFAULTS
from neoaprs.kiss import encode
from neoaprs.pref import Fired
from neoaprs.radiospec import FM_ID
from neoaprs.radiotypes import ANDROID_TYPES, DEFAULT_TYPE, TYPES, types_of, unavailable_types
from neoaprs.serialport import SerialError, SerialPort
from neoaprs.services.alerts import Alerts
from neoaprs.versions import platform_name
from neoaprs.web.access import APP_COOKIE, APP_TOKEN_ENV, Access, local_cookie
from tests.conftest import ROOT
from tests.support.air import on_air
from tests.support.clock import FixedClock
from tests.support.env import ON_AIR, Env, until
from tests.support.fakebridge import ADDRESS, TOKEN, FakeBridge
from tests.support.webports import next_web_port

PAGE_TOKEN = "f3a9" * 12
SECRET = "5e" * 32
JAVA = ROOT / "packaging/android/app/src/main/java/eu/oh2gba/neoaprs"


@pytest.fixture
def android(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(androidbt, "on_android", lambda: True)
    monkeypatch.setattr(btpaired, "_on_windows", lambda: False)
    monkeypatch.setattr(serialprobe, "_on_windows", lambda: False)


@pytest.fixture
async def bridge(monkeypatch: pytest.MonkeyPatch, android: None):
    made = FakeBridge()
    await made.start()
    for key, value in made.environ.items():
        monkeypatch.setenv(key, value)
    yield made
    await made.aclose()


def test_android_offers_only_the_kiss_tnc_and_the_dummy() -> None:
    hidden = unavailable_types("android")
    assert sorted(t.key for t in TYPES if t.key not in hidden) == sorted(ANDROID_TYPES) == ["dummy", "kiss"]
    assert DEFAULT_TYPE["fm"] not in hidden, "a new radio on the phone is the KISS TNC"
    assert all(t.key in hidden for t in (*types_of("hf"), *types_of("lora"))), "no Mercury, no LoRa"
    assert "mercury" not in unavailable_types("linux") and "kiss" not in unavailable_types("darwin")


def test_the_update_check_names_the_phone_android() -> None:
    assert platform_name("android", "aarch64", False) == "android"
    assert platform_name("linux", "aarch64", False) == "linux-arm"


@pytest.mark.parametrize(
    "value, expected",
    [("8102 abc", (8102, "abc")), ("", None), ("8102", None), ("x abc", None), ("70000 abc", None)],
)
def test_the_bridge_is_a_port_and_a_token_from_the_shell(value: str, expected: object) -> None:
    assert androidbt.bridge({androidbt.ENV: value}) == expected


async def test_a_bluetooth_port_on_android_goes_through_the_bridge_and_carries_bytes_both_ways(
    bridge: FakeBridge,
) -> None:
    chunks: list[bytes] = []
    port = SerialPort(bridge.url, 9600)
    port.data.connect(chunks.append)
    await port.open()
    try:
        await bridge.connected()
        assert bridge.asked == [f"NEOAPRS1 {TOKEN} OPEN bt://{ADDRESS}"]
        frame = encode(b"hello", port=0)
        bridge.feed(frame)
        await until(lambda: b"".join(chunks) == frame)
        assert port.write(frame) == len(frame)
        assert await bridge.said(len(frame)) == frame
    finally:
        port.close()


async def test_a_refusal_of_the_bridge_fails_the_open_in_words(bridge: FakeBridge) -> None:
    bridge.refusal = "not_paired"
    with pytest.raises(SerialError, match="not paired with the phone"):
        await SerialPort(bridge.url, 9600).open()


async def test_without_the_bridge_the_open_says_so(android: None, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(androidbt.ENV, raising=False)
    with pytest.raises(SerialError, match="bridge is not there"):
        await SerialPort(f"bt://{ADDRESS}", 9600).open()


async def test_the_paired_devices_come_from_the_bridge_and_the_system_lists_no_serial_port(
    bridge: FakeBridge,
) -> None:
    bridge.paired = [("aa:bb:cc:dd:ee:ff", "Mobilinkd TNC4"), (ADDRESS, "TH-D75")]
    devices = await asyncio.to_thread(btpaired.paired_devices)
    assert [(d.address, d.name) for d in devices] == [("AA:BB:CC:DD:EE:FF", "Mobilinkd TNC4"), (ADDRESS, "TH-D75")]
    ports = await asyncio.to_thread(serialprobe.paired_bluetooth_ports)
    assert [p.device for p in ports] == ["bt://AA:BB:CC:DD:EE:FF", f"bt://{ADDRESS}"]
    assert serialprobe.available_ports() == []


async def test_a_bridge_that_is_not_there_lists_no_device(android: None, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(androidbt.ENV, "1 nobody")
    assert await asyncio.to_thread(btpaired.paired_devices) == []


async def test_the_daemon_hears_a_packet_of_the_pretend_tnc_through_the_bridge(
    tmp_path: Path, bridge: FakeBridge
) -> None:
    e = Env(tmp_path, radio=bridge)
    await e.start()
    try:
        await until(lambda: e.tnc.state.name == "CONNECTED")
        e.feed(on_air("OH2RDG", b"!6010.00N/02456.00E>heard over the phone's Bluetooth"))
        await until(lambda: e.ctl.stationbook.get("OH2RDG") is not None)
        [packet] = await e.packets()
        assert packet.radio_id == FM_ID and bridge.asked[-1].endswith(f"OPEN bt://{ADDRESS}")
    finally:
        await e.stop()


def test_a_daemon_on_a_thread_of_its_own_sets_no_signal_handler() -> None:
    found: list[object] = []

    def run() -> None:
        loop = asyncio.new_event_loop()
        try:
            found.append(daemon._stop_on_signals(loop))
        finally:
            loop.close()

    thread = threading.Thread(target=run)
    thread.start()
    thread.join()
    assert isinstance(found[0], asyncio.Event), found


def test_the_program_imports_on_android_without_the_libraries_android_lacks(tmp_path: Path) -> None:
    """sys.platform is "android" before NeoAPRS is imported (the standard library's own facts of the
    system are read first, from this one); cryptography, bleak, the window's
    libraries and pyserial's port lister (which fails to import on Android) cannot be imported."""
    code = (
        "import platform, sys, sysconfig, uuid, zoneinfo\n"
        "sysconfig.get_config_vars(), platform.uname()\n"
        "sys.platform = 'android'\n"
        "for name in ('cryptography', 'bleak', 'webview', 'pystray', 'PIL', 'serial.tools.list_ports'):\n"
        "    sys.modules[name] = None\n"
        "import neoaprs.androidapp, neoaprs.controller, neoaprs.web.server, neoaprs.daemon\n"
        "from neoaprs.radioregistry import unavailable_types\n"
        "print(sorted(unavailable_types()))\n"
    )
    env = {k: v for k, v in os.environ.items() if k != androidbt.ENV}
    done = subprocess.run(
        [sys.executable, "-c", code], cwd=ROOT, env=env, capture_output=True, text=True, timeout=120, check=False
    )
    assert done.returncode == 0, done.stderr
    assert "'kiss'" not in done.stdout and "'mercury'" in done.stdout and "'direwolf'" in done.stdout


def _emulator_check():
    spec = importlib.util.spec_from_file_location("emulator_check", ROOT / "packaging/android/emulator-check.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


async def _pretend_door(tnc_port: int, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
    """The debug build's bridge (BluetoothBridge.java) for bt://00:00:00:00:00:00: the pretend TNC."""
    words = (await reader.readline()).decode().split()
    if words[2:] != ["OPEN", "bt://00:00:00:00:00:00"]:
        writer.write(b"ERR bad_address\n")
        writer.close()
        return
    tnc_reader, tnc_writer = await asyncio.open_connection("127.0.0.1", tnc_port)
    writer.write(b"OK\n")

    async def copy(source: asyncio.StreamReader, sink: asyncio.StreamWriter) -> None:
        while data := await source.read(4096):
            sink.write(data)
            await sink.drain()
        sink.close()

    await asyncio.gather(copy(reader, tnc_writer), copy(tnc_reader, writer), return_exceptions=True)


async def test_the_emulator_check_of_the_workflow_sees_a_recorded_packet_on_the_page(
    tmp_path: Path, android: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    """android.yml's check, run here against a daemon with the bridge's pretend door in Python."""
    check = _emulator_check()
    monkeypatch.setenv(APP_TOKEN_ENV, PAGE_TOKEN)
    e = Env(tmp_path, radio=False, web=True, operator=False, first_radio=False)
    await e.start(connected=False)
    monkeypatch.setattr(check, "TNC_PORT", next_web_port())  # (after the page took its own)
    monkeypatch.setattr(check, "PLAY_EVERY_SEC", 0.2)
    door = await asyncio.start_server(functools.partial(_pretend_door, check.TNC_PORT), "127.0.0.1", 0)
    monkeypatch.setenv(androidbt.ENV, f"{door.sockets[0].getsockname()[1]} token")
    try:
        monkeypatch.setattr(check, "PAGE_PORT", e.port)
        capture = (ROOT / "tests/fixtures/kiss/thd7-2026-10-21.bin").read_bytes()
        await check.pretend(capture, 60.0, PAGE_TOKEN)
        assert [s.type for s in e.ctl.config.radios] == ["kiss"]
    finally:
        await e.stop()
        door.close()


def test_the_wheels_script_sets_the_cross_variables_for_the_one_build_and_runs_no_host_python_with_them() -> None:
    lines = (ROOT / "packaging/android/build-wheels").read_text(encoding="utf-8").splitlines()
    code = [line for line in lines if not line.lstrip().startswith("#")]
    text = "\n".join(code)
    cross = ("PYO3_CROSS", "PYO3_CROSS_LIB_DIR", "CARGO_TARGET_")
    assert not any(re.match(r"\s*(export|declare)\b.*(" + "|".join(cross) + ")", line) for line in code), (
        "never exported: they would reach every later uv and pip"
    )
    start = next(i for i, line in enumerate(code) if line.lstrip().startswith("env "))
    end = next(i for i, line in enumerate(code) if i >= start and "maturin-env/bin/maturin" in line)
    held = "\n".join(code[start : end + 1])
    assert all(name in held for name in cross[:3]), "the cross variables are on the maturin build's own command"
    assert not any(name in "\n".join(code[:start] + code[end + 1 :]) for name in cross[:3])
    assert not re.search(r"uvx?\s+maturin|uvx\s+(--from\s+\S+\s+)?maturin", text), (
        "maturin is not started by uvx under the cross variables: uv would query the build machine's Python with them"
    )
    assert "uv pip install" in text and "maturin==" in text, "maturin is installed before the variables are set"
    assert text.index("maturin-env/bin/python") < text.index("\n    env ")


async def test_a_port_with_a_line_break_never_reaches_the_bridge(bridge: FakeBridge) -> None:
    with pytest.raises(OSError):
        await asyncio.to_thread(androidbt.ask, f"OPEN bt://{ADDRESS}\nLIST", 5.0)
    assert bridge.asked == []


def test_the_wheels_script_gives_maturin_a_host_python_and_the_target_s_sysconfig_data_by_the_lib_dir() -> None:
    text = (ROOT / "packaging/android/build-wheels").read_text(encoding="utf-8")
    code = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))
    assert 'PATH="$WORK/maturin-env/bin:$PATH"' in code, (
        "maturin's `-i python3.13` runs a host Python found on the PATH"
    )
    assert "_PYTHON_SYSCONFIGDATA_NAME" not in code, "a host Python started with it cannot import the Android data"
    assert 'unzip -q -j -o "$WORK/stdlib.zip" "_sysconfigdata__android_$triple.py" -d "$lib"' in code
    assert 'PYO3_CROSS_LIB_DIR="$lib"' in code and "PYO3_CROSS_PYTHON_VERSION=3.13" in code
    assert 'ANDROID_API_LEVEL="$API"' in code, "the wheel's platform tag is android_<API>_<arch>"
    assert "--interpreter python3.13" in code and '-cp313-cp313-android_${API}_$tag.whl"' in code


# ---- the operator is the app's own WebView -------------------------------------------------------


def loopback(cookie: str | None = None) -> tornado.httputil.HTTPServerRequest:
    headers = {"Host": "127.0.0.1:7303", **({"Cookie": cookie} if cookie is not None else {})}
    request = tornado.httputil.HTTPServerRequest(
        start_line=tornado.httputil.RequestStartLine("GET", "/", "HTTP/1.1"),
        headers=tornado.httputil.HTTPHeaders(headers),
    )
    request.remote_ip = "127.0.0.1"
    return request


def test_on_android_the_loopback_is_the_operator_only_with_the_token_and_with_none_given_never(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def local(cookie: str | None) -> bool:
        access = Access(lambda: DEFAULTS, FixedClock())
        access.secret = SECRET
        return access.is_local(loopback(cookie))

    given = Access(lambda: DEFAULTS, FixedClock())
    given.secret = SECRET
    mine = f"{local_cookie(SECRET)}={given.local_token()}"
    assert not local(None) and local(mine), "a desktop's loopback is its operator with the cookie a ticket gave"
    monkeypatch.setattr(androidbt, "on_android", lambda: True)
    monkeypatch.setenv(APP_TOKEN_ENV, PAGE_TOKEN)
    assert local(f"{APP_COOKIE}={PAGE_TOKEN}")
    assert not local(None) and not local(f"{APP_COOKIE}={PAGE_TOKEN[:-1]}") and not local(f"{APP_COOKIE}=")
    assert not local(f"neoaprs_session={PAGE_TOKEN}"), "the token counts in its own cookie only"
    assert not local(mine), "on Android the token alone is the operator's"
    monkeypatch.setenv(APP_TOKEN_ENV, "")
    assert not local(f"{APP_COOKIE}="), "a shell that gave no token has no operator on the loopback"
    monkeypatch.delenv(APP_TOKEN_ENV)
    assert not local(f"{APP_COOKIE}=")


async def test_on_android_another_app_on_the_loopback_gets_what_a_stranger_gets_and_the_app_s_page_is_the_operator(
    tmp_path: Path, android: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(APP_TOKEN_ENV, PAGE_TOKEN)
    e = Env(tmp_path, radio=False, web=True)
    await e.start(connected=False)
    try:
        own = f"{APP_COOKIE}={PAGE_TOKEN}"
        assert (await e.fetch("/access")).code == 401
        assert (await e.fetch("/access", headers={"Cookie": f"{APP_COOKIE}=guess"})).code == 401
        assert (await e.fetch("/access", headers={"Cookie": own})).code == 204
        assert (await e.fetch("/access", method="POST", body='{"key": ""}')).code == 403, "no key to log in with"
        with pytest.raises(HTTPClientError) as refused:
            await e.ws()
        assert refused.value.code == 401, "no socket: no settings, no packets sent, no command"
        page = await e.ws(cookie=own)
        assert (await page.expect("hello"))["local"] is True
    finally:
        await e.stop()


async def test_on_android_the_alert_command_cannot_be_set_or_tested_even_by_the_app_s_own_page(
    tmp_path: Path, android: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(APP_TOKEN_ENV, PAGE_TOKEN)
    ran = tmp_path / "ran"
    e = Env(tmp_path, radio=False, web=True)
    await e.start(connected=False)
    try:
        page = await e.ws(cookie=f"{APP_COOKIE}={PAGE_TOKEN}")
        await page.expect("hello")
        for values in (
            {"messages/alert_command": f"touch {ran}"},
            {"messages/alert_command_on": "true"},
            {"station/comment": "x", "messages/alert_command": f"touch {ran}"},
        ):
            await page.send({"cmd": "set_config", "values": values})
            assert (await page.expect("error"))["code"] == "setting.local_only", values
        assert e.ctl.config.messages_alert_command == "" and not e.ctl.config.messages_alert_command_on
        assert e.ctl.config.station_comment != "x", "nothing of a refused save is stored"
        await page.send({"cmd": "set_config", "values": {"messages/alert_command_on": "false"}})
        await page.send({"cmd": "alert_test"})
        assert (await page.expect("error"))["code"] == "setting.local_only"
        assert not ran.exists()
    finally:
        await e.stop()


async def test_on_android_a_command_stored_before_is_never_run(monkeypatch: pytest.MonkeyPatch) -> None:
    started: list[str] = []
    config = replace(ON_AIR, messages_alert_command_on=True, messages_alert_command="true")
    alerts = Alerts(lambda: config, FixedClock(), can_popup=lambda: False)
    monkeypatch.setattr(alerts, "_start", lambda command, env, what: started.append(command))
    fired = Fired("OH2RDG", "on_air", "heard", FixedClock()())
    alerts.station(fired)
    assert started == ["true"], "a desktop runs it"
    monkeypatch.setattr(androidbt, "on_android", lambda: True)
    alerts.station(fired)
    assert started == ["true"]
    with pytest.raises(ValueError, match="no alert command"):
        await alerts.test()


def test_the_shell_and_the_daemon_agree_on_the_cookie_the_address_file_and_the_call() -> None:
    service = (JAVA / "NeoService.java").read_text(encoding="utf-8")
    assert f'APP_COOKIE = "{APP_COOKIE}"' in service and f'PAGE_FILE = "{PAGE_FILE}"' in service
    assert re.search(r'callAttr\("run", folder, WEB_PORT, bridgePort, bridgeToken, token\)', service)
    assert list(inspect.signature(androidapp.run).parameters) == [
        "data_dir",
        "web_port",
        "bridge_port",
        "token",
        "page_token",
    ]
    activity = (JAVA / "MainActivity.java").read_text(encoding="utf-8")
    assert "NeoService.APP_COOKIE" in activity and "restoreState" not in activity
    assert "android.permission.WAKE_LOCK" in (ROOT / "packaging/android/app/src/main/AndroidManifest.xml").read_text(
        encoding="utf-8"
    )


def test_androidapp_hands_the_daemon_the_page_s_token(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    given: list[list[str]] = []
    monkeypatch.setattr(daemon, "main", lambda argv: given.append(argv) or 0)
    monkeypatch.setenv(APP_TOKEN_ENV, "")
    monkeypatch.setenv(androidbt.ENV, "")
    assert androidapp.run(str(tmp_path), 7303, 8102, "bridge", PAGE_TOKEN) == 0
    assert os.environ[APP_TOKEN_ENV] == PAGE_TOKEN and androidbt.bridge() == (8102, "bridge")
    assert given == [["--data", str(tmp_path), "--web-port", "7303"]]


def test_the_wheels_come_from_pypi_only_by_the_hashes_of_uv_lock_and_a_release_uses_no_cache() -> None:
    text = (ROOT / "packaging/android/build-wheels").read_text(encoding="utf-8")
    code = [line for line in text.splitlines() if not line.lstrip().startswith("#")]
    assert "--no-hashes" not in "\n".join(code)
    fetches = [line for line in code if re.search(r"\$PIP (download|wheel)\b", line)]
    assert len(fetches) == 3 and all("--require-hashes" in line and " -r " in line for line in fetches), fetches
    workflow = (ROOT / ".github/workflows/android.yml").read_text(encoding="utf-8")
    assert "enable-cache: ${{ inputs.release != true }}" in workflow
    assert "cache-disabled: ${{ inputs.release == true }}" in workflow
