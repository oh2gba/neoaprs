"""The switches of the Android app (packaging/android), proven here by pretending the platform: the radio
types it offers, a `bt://` port through the shell's Bluetooth bridge, its paired devices, a daemon on a
thread of its own, and a program that starts without the libraries Android lacks.
"""

import asyncio
import functools
import importlib.util
import os
import re
import subprocess
import sys
import threading
from pathlib import Path

import pytest

from neoaprs import androidbt, btpaired, daemon, serialprobe
from neoaprs.kiss import encode
from neoaprs.radiospec import FM_ID
from neoaprs.radiotypes import ANDROID_TYPES, DEFAULT_TYPE, TYPES, types_of, unavailable_types
from neoaprs.serialport import SerialError, SerialPort
from neoaprs.versions import platform_name
from tests.conftest import ROOT
from tests.support.air import on_air
from tests.support.env import Env, until
from tests.support.fakebridge import ADDRESS, TOKEN, FakeBridge
from tests.support.webports import next_web_port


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
    e = Env(tmp_path, radio=False, web=True, operator=False, first_radio=False)
    await e.start(connected=False)
    monkeypatch.setattr(check, "TNC_PORT", next_web_port())  # (after the page took its own)
    monkeypatch.setattr(check, "PLAY_EVERY_SEC", 0.2)
    door = await asyncio.start_server(functools.partial(_pretend_door, check.TNC_PORT), "127.0.0.1", 0)
    monkeypatch.setenv(androidbt.ENV, f"{door.sockets[0].getsockname()[1]} token")
    try:
        monkeypatch.setattr(check, "PAGE_PORT", e.port)
        capture = (ROOT / "tests/fixtures/kiss/thd7-2026-10-21.bin").read_bytes()
        await check.pretend(capture, 60.0)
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
