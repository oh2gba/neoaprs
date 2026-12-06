"""A `bt://` or `ble://` port on Android: reached through the Bluetooth bridge of the app's shell.

An Android app's Python has no Bluetooth socket; the shell (packaging/android) listens on the loopback
at the port and with the token of NEOAPRS_ANDROID_BRIDGE ("PORT TOKEN"). A connection says one line:
`NEOAPRS1 <token> OPEN <address>`, answered `OK` (then the bytes are the radio's KISS stream both ways)
or `ERR <code>`; or `NEOAPRS1 <token> LIST`, answered by a line `address<TAB>name` per paired device and
an empty line.
"""

import logging
import os
import socket
import sys
from collections.abc import Mapping

import serial  # type: ignore[import-untyped]
from serial.urlhandler import protocol_socket  # type: ignore[import-untyped]

log = logging.getLogger("neoaprs.androidbt")

ENV = "NEOAPRS_ANDROID_BRIDGE"
HELLO = "NEOAPRS1"
HOST = "127.0.0.1"
# the bridge itself connects to the radio before it answers (a classic connect takes up to 12 s, a BLE
# connect up to 25 s and the switch of its notifications a moment more)
OPEN_SEC = 40.0
LIST_SEC = 5.0
MAX_LINE_BYTES = 1024
# the bridge's codes, in the log's words
WORDS: Mapping[str, str] = {
    "off": "Bluetooth is switched off on the phone",
    "no_permission": "the app may not use Bluetooth (Nearby devices is not allowed)",
    "not_paired": "the device is not paired with the phone",
    "no_answer": "the device does not answer (switched off, asleep or out of range)",
    "no_service": "the device offers no serial port or BLE KISS service",
    "bad_address": "the address is not a Bluetooth address",
    "busy": "the device is in use by another app or another radio",
}


def on_android() -> bool:
    """Return True inside the Android app; a function, so that tests can pretend and mypy does not prune."""
    return sys.platform == "android"


def bridge(environ: Mapping[str, str] = os.environ) -> tuple[int, str] | None:
    """Return the bridge's port and token, or None if the shell gave none."""
    parts = environ.get(ENV, "").split()
    if len(parts) != 2 or not parts[0].isdigit() or not 0 < int(parts[0]) < 65536:
        return None
    return int(parts[0]), parts[1]


def words(code: str) -> str:
    return WORDS.get(code, f"the Bluetooth bridge refused ({code})")


def _read_line(sock: socket.socket) -> str:
    """Return one line without its end, byte by byte so that nothing after it is taken from the stream."""
    got = bytearray()
    while len(got) < MAX_LINE_BYTES:
        byte = sock.recv(1)
        if not byte:
            raise ConnectionResetError("the Bluetooth bridge closed the connection")
        if byte == b"\n":
            return got.decode("utf-8", "replace").rstrip("\r")
        got += byte
    raise OSError("the Bluetooth bridge sent a line that does not end")


def ask(what: str, seconds: float) -> socket.socket:
    """Return a connection to the bridge that has said `what` and been answered OK; raise OSError."""
    if not what.isprintable():
        raise OSError("not a word the Bluetooth bridge takes")
    found = bridge()
    if found is None:
        raise OSError("the app's Bluetooth bridge is not there (NEOAPRS_ANDROID_BRIDGE is not set)")
    port, token = found
    sock = socket.create_connection((HOST, port), timeout=seconds)
    try:
        sock.sendall(f"{HELLO} {token} {what}\n".encode())
        answer = _read_line(sock)
        if answer != "OK":
            code = answer.removeprefix("ERR").strip() or answer
            raise OSError(words(code))
    except BaseException:
        sock.close()
        raise
    return sock


def paired_devices() -> list[tuple[str, str]]:
    """Return the phone's paired devices as (address, name); none if the bridge cannot be asked."""
    try:
        sock = ask("LIST", LIST_SEC)
    except OSError as e:
        log.info("the paired Bluetooth devices could not be listed: %s", e)
        return []
    found: list[tuple[str, str]] = []
    try:
        while line := _read_line(sock):
            address, _, name = line.partition("\t")
            if address:
                found.append((address.strip().upper(), name.strip()))
    except OSError as e:
        log.info("the list of paired Bluetooth devices was cut off: %s", e)
    finally:
        sock.close()
    return found


class BridgeSerial(protocol_socket.Serial):  # type: ignore[misc]
    """pyserial's socket port over the bridge's connection; port parameters are ignored."""

    is_open: bool

    def open(self) -> None:
        self.logger = None
        if self._port is None:
            raise serial.SerialException("Port must be configured before it can be used.")
        if self.is_open:
            raise serial.SerialException("Port is already open.")
        try:
            sock = ask(f"OPEN {self.portstr.strip()}", OPEN_SEC)
        except OSError as e:
            self._socket = None
            raise serial.SerialException(f"Could not open port {self.portstr}: {e}") from e
        log.info("%s: connected through the app's Bluetooth bridge", self.portstr)
        sock.setblocking(False)
        self._socket = sock
        self.is_open = True
        self.reset_input_buffer()
        self.reset_output_buffer()
