"""Migration 39: a radio's control: its dial in hertz, the operator's rigctld or flrig as its control, status/rigctld on a radio.

A released step is never edited, nor are the helper functions and constants it uses. It reads only the database; the
types that have a Radio control, the programs' usual ports and the rules of an address are written out here."""
import ipaddress
import logging
import math
import re
import sqlite3

log = logging.getLogger(__name__)

_PROGRAMS39 = (("rigctld", 4532), ("flrig", 12345))               # the operator's programs and their usual ports
_HOST39 = "127.0.0.1"                                               # where a program named without an address listens
_CONTROLLED39 = ("direwolf", "direwolf-300", "mercury", "mercury-own")   # the types with a Radio control
_MAX_HZ39 = 999_999_999_999
_LABEL39 = re.compile(r"(?!-)[A-Za-z0-9-]{1,63}(?<!-)")
_RIGCTLD39, _SOURCE39, _TEXT39 = "status/rigctld", "status/source", "station/status"


def _hz39(text: str) -> int | None:
    """The dial of `psk_dial` (`28.1800 MHz USB`) in Hz, rounded; None for a text that is no dial."""
    words = text.split()
    if not words or (len(words) > 1 and words[1].lower() != "mhz"):
        return None
    try:
        mhz = float(words[0])
    except ValueError:
        return None
    hz = round(mhz * 1_000_000) if math.isfinite(mhz) else 0
    return hz if 1 <= hz <= _MAX_HZ39 else None


def _host_ok39(host: str) -> bool:
    if host.startswith("[") and host.endswith("]"):
        try:
            return ipaddress.ip_address(host[1:-1]).version == 6
        except ValueError:
            return False
    return 0 < len(host) <= 253 and all(_LABEL39.fullmatch(label) for label in host.split("."))


def _address39(text: str) -> tuple[str, int] | None:
    """`HOST:PORT` as 0.28 took it (an IPv6 host in brackets), as (host in lower case without brackets, port); else None."""
    host, _, port = text.strip().rpartition(":")
    if not (_host_ok39(host) and port.isascii() and port.isdigit() and 1 <= int(port) <= 65535):
        return None
    return host.removeprefix("[").removesuffix("]").lower(), int(port)


def _program39(text: str) -> tuple[str, str] | None:
    """A 0.28 keying by a program (`flrig`, `rigctld:HOST:PORT`) as (program, address as written); else None."""
    kind, _, address = text.strip().partition(":")
    kind, address = kind.strip().lower(), address.strip()
    if kind not in dict(_PROGRAMS39) or (address and _address39(address) is None):
        return None
    return kind, address


def _where39(rig: str) -> tuple[str, str, int] | None:
    """A `rig` setting that names a program, as (program, host, port) with the usual ones filled in; else None."""
    found = _program39(rig)
    if found is None:
        return None
    kind, address = found
    host, port = (_address39(address) if address else None) or (_HOST39, dict(_PROGRAMS39)[kind])
    return kind, host, port


def _put39(db: sqlite3.Connection, radio: int, key: str, value: str) -> None:
    db.execute("INSERT INTO radio_setting (radio_id, key, value) VALUES (?, ?, ?) ON CONFLICT(radio_id, key) DO UPDATE SET value = excluded.value, rev = radio_setting.rev + 1", (radio, key, value))


def _setting39(db: sqlite3.Connection, key: str) -> str | None:
    row = db.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return None if row is None else str(row[0])


def _dials39(db: sqlite3.Connection) -> None:
    """`psk_dial` (`28.1800 MHz USB`) becomes `dial`, the dial in Hz; an empty one goes, an unreadable one goes with a line in the log."""
    for radio, value in db.execute("SELECT radio_id, value FROM radio_setting WHERE key = 'psk_dial' ORDER BY radio_id").fetchall():
        db.execute("DELETE FROM radio_setting WHERE radio_id = ? AND key = 'psk_dial'", (radio,))
        if not str(value).strip():
            continue
        if (hz := _hz39(str(value))) is None:
            log.info("radio %d: its PSK Reporter dial %r is no frequency and is dropped", radio, value)
            continue
        _put39(db, radio, "dial", str(hz))


def _keyings39(db: sqlite3.Connection) -> None:
    """A keying by the operator's flrig or rigctld becomes that program as the radio's control, keying by it."""
    for radio, value in db.execute("SELECT radio_id, value FROM radio_setting WHERE key = 'keying' ORDER BY radio_id").fetchall():
        if (found := _program39(str(value))) is None:
            continue
        kind, address = found
        _put39(db, radio, "rig", f"{kind}:{address}" if address else kind)
        _put39(db, radio, "keying", "rig")
        log.info("radio %d: keyed by %s, which is now its control, keying by it", radio, kind)


def _status39(db: sqlite3.Connection) -> None:
    """`status/rigctld` goes: it becomes the control of the first radio on, in their order, that can have one and has none, unless a radio on has it
    already, and the status takes its frequency from the radio. Where none can, it is dropped with a line in the log, and a status that took its
    frequency from it becomes the text (when `station/status` has one) or none."""
    stored = _setting39(db, _RIGCTLD39)
    if stored is None:
        return
    db.execute("DELETE FROM settings WHERE key = ?", (_RIGCTLD39,))
    if not stored.strip():
        return
    source = (_setting39(db, _SOURCE39) or "").strip().lower()
    address = _address39(stored)
    marks = ", ".join("?" * len(_CONTROLLED39))
    radios = [int(r[0]) for r in db.execute(f"SELECT id FROM radio WHERE removed_at IS NULL AND enabled = 1 AND type IN ({marks}) ORDER BY position, id", _CONTROLLED39)]
    rigs = {radio: str(row[0]) if (row := db.execute("SELECT value FROM radio_setting WHERE radio_id = ? AND key = 'rig'", (radio,)).fetchone()) else "" for radio in radios}
    moved = address is not None and any(_where39(rig) == ("rigctld", *address) for rig in rigs.values())
    if address is not None and not moved and (free := [radio for radio in radios if not rigs[radio].strip()]):
        _put39(db, free[0], "rig", "rigctld" if address == (_HOST39, dict(_PROGRAMS39)["rigctld"]) else f"rigctld:{stored.strip()}")
        log.info("the status's rigctld %s is now the control of radio %d", stored.strip(), free[0])
        moved = True
    if moved:
        if not source:
            db.execute("INSERT INTO settings (key, value) VALUES (?, 'rig') ON CONFLICT(key) DO UPDATE SET value = excluded.value, rev = settings.rev + 1", (_SOURCE39,))
        return
    log.info("the status's rigctld %s is dropped: no radio that is on can take it as its control", stored.strip())
    if source in ("", "rig"):
        text = "text" if (_setting39(db, _TEXT39) or "").strip() else "off"
        db.execute("INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value, rev = settings.rev + 1", (_SOURCE39, text))


def _v39(db: sqlite3.Connection) -> None:
    """A radio's control. `psk_dial` becomes `dial` in Hz; a keying by the operator's flrig or rigctld becomes the radio's
    control (`rig`) with the keying `rig`; `status/rigctld` becomes the control of a radio, or goes."""
    _dials39(db)
    _keyings39(db)
    _status39(db)
