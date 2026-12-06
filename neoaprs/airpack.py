"""Packed frames on the Mercury radio: one or more AX.25 UI frames packed into one Mercury frame.

Only NeoAPRS listens on Mercury, so a frame too long for it is packed: the calls in 5 bytes, the fixed
bytes left out, a message's addressee and number packed and its text coded. The layout is in
docs/mercury-packing.md. The lowest bit of a packed frame's first byte is 1 (always 0 in plain AX.25) and
its first byte is below 0x40, a character no AX.25 address has: an older NeoAPRS drops it as damaged.
"""

import json
import re
from collections.abc import Sequence
from dataclasses import dataclass, replace
from functools import cache
from importlib import resources
from typing import Any

from . import TOCALL, ax25

MARK = 0x01
VERSION = 1
MAX_PACKETS = 4
MAX_PACKED = 255  # a packet's length byte
_HEADER_SPARE = 0xC0

_CALL_CHARS = " ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789/#_"
_CALL_INDEX = {c: i for i, c in enumerate(_CALL_CHARS)}
_CALL_VALUES = len(_CALL_CHARS) ** 6
_CALL_ESCAPE = 0xFFFFFFFF
_SSID = 0x0F
_REPEATED = 0x10
_CUT = 0x20
_LAST = 0x40
_FLAG_SPARE = 0x80

# The first byte of a packed packet
_CODING = 0x03
_RAW, _B95, _TABLE = 0, 1, 2
_KIND = 0x0C
_PLAIN, _MESSAGE, _NUMBER2, _NUMBER3 = 0, 1, 2, 3
_OUR_TOCALL = 0x10
_NOT_UI = 0x20
_KIND_SPARE = 0xC0

_ID_CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
_IDS = len(_ID_CHARS) + len(_ID_CHARS) ** 2  # one or two characters
_REPLIES = 2 + _IDS  # none, "}", "}" and an id
_NUMBER = re.compile(rb"\{([0-9A-Z]{1,2})(\}([0-9A-Z]{0,2}))?\Z")
_ADDRESSEE_LEN = 9


class PackError(ValueError):
    """Bytes that are no packed frame of a version this NeoAPRS reads."""


@dataclass(frozen=True)
class Packed:
    """One packet of a packed frame: the frame and whether its path was cut to fit."""

    frame: ax25.Frame
    cut: bool = False

    @property
    def raw(self) -> bytes:
        return ax25.encode(self.frame)


def is_packed(data: bytes) -> bool:
    return bool(data) and bool(data[0] & MARK)


# ---- calls


def _call(address: ax25.Address, flags: int) -> bytes:
    text = address.call.ljust(6)
    if all(c in _CALL_INDEX for c in text):
        value = 0
        for c in reversed(text):
            value = value * len(_CALL_CHARS) + _CALL_INDEX[c]
        head = value.to_bytes(4, "big")
    else:
        letters = address.call.encode("ascii")
        head = _CALL_ESCAPE.to_bytes(4, "big") + bytes([len(letters)]) + letters
    return head + bytes([flags | address.ssid])


def _read_call(data: bytes, pos: int) -> tuple[str, int, int]:
    """Return (call, flags with the SSID, position after it)."""
    if pos + 5 > len(data):
        raise PackError("a call is cut short")
    value = int.from_bytes(data[pos : pos + 4], "big")
    pos += 4
    if value == _CALL_ESCAPE:
        if pos >= len(data):
            raise PackError("a call is cut short")
        size = data[pos]
        call = data[pos + 1 : pos + 1 + size].decode("ascii", "replace")
        pos += 1 + size
        if len(call) != size or pos >= len(data):
            raise PackError("a call is cut short")
    elif value < _CALL_VALUES:
        letters = []
        for _ in range(6):
            value, index = divmod(value, len(_CALL_CHARS))
            letters.append(_CALL_CHARS[index])
        call = "".join(letters).rstrip(" ")
    else:
        raise PackError(f"0x{value:08X} is no call")
    flags = data[pos]
    if flags & _FLAG_SPARE:
        raise PackError("a spare bit of a call is set")
    return call, flags, pos + 1


def _address(call: str, flags: int, repeated: bool = False) -> ax25.Address:
    try:
        return ax25.Address(call, flags & _SSID, repeated)
    except ax25.Ax25Error as e:
        raise PackError(str(e)) from None


# ---- text


def _b95(text: bytes) -> bytes | None:
    """The guaranteed coding: printable ASCII as a bijective base-95 number, about 6.6 bits a character."""
    if any(not 0x20 <= b <= 0x7E for b in text):
        return None
    value = 0
    for b in reversed(text):
        value = value * 95 + (b - 0x20 + 1)
    return value.to_bytes((value.bit_length() + 7) // 8, "big")


def _read_b95(data: bytes) -> bytes:
    value = int.from_bytes(data, "big")
    out = bytearray()
    while value:
        value -= 1
        value, digit = divmod(value, 95)
        out.append(digit + 0x20)
    return bytes(out)


_TOP = (1 << 32) - 1
_HALF = 1 << 31
_QUARTER = 1 << 30
_CODE_POINTS = 0x110000
END = ""  # the symbol that ends a text, and the context of its first character


class _Context:
    """The counts of what follows one character: a cumulative range per symbol, and the escape."""

    def __init__(self, counts: dict[str, int], escape: int) -> None:
        self.symbols = sorted(counts)
        self.start: dict[str, int] = {}
        total = 0
        for s in self.symbols:
            self.start[s] = total
            total += counts[s]
        self.counts = counts
        self.seen = total
        self.total = total + escape

    def find(self, target: int) -> str | None:
        """Return the symbol whose range holds `target`; None for the escape."""
        if target >= self.seen:
            return None
        low, high = 0, len(self.symbols) - 1
        while low < high:
            mid = (low + high + 1) // 2
            if self.start[self.symbols[mid]] <= target:
                low = mid
            else:
                high = mid - 1
        return self.symbols[low]


class Model:
    """The built-in table: what follows each character (letter pairs), else the characters alone,
    else any code point."""

    def __init__(self, table: dict[str, Any]) -> None:
        self.version = int(table["version"])
        self.single = _Context(dict(table["single"]), 1)
        self.pairs = {ctx: _Context(dict(after), len(after)) for ctx, after in table["pairs"].items()}


@cache
def model() -> Model:
    text = resources.files("neoaprs").joinpath("packtable.json").read_text(encoding="utf-8")
    return Model(json.loads(text))


class _Encoder:
    def __init__(self) -> None:
        self.low, self.high, self.pending = 0, _TOP, 0
        self.bits: list[int] = []

    def code(self, start: int, size: int, total: int) -> None:
        span = self.high - self.low + 1
        self.high = self.low + span * (start + size) // total - 1
        self.low = self.low + span * start // total
        while True:
            if self.high < _HALF:
                self._emit(0)
            elif self.low >= _HALF:
                self._emit(1)
                self.low -= _HALF
                self.high -= _HALF
            elif self.low >= _QUARTER and self.high < _HALF + _QUARTER:
                self.pending += 1
                self.low -= _QUARTER
                self.high -= _QUARTER
            else:
                break
            self.low, self.high = 2 * self.low, 2 * self.high + 1

    def _emit(self, bit: int) -> None:
        self.bits.append(bit)
        self.bits.extend([1 - bit] * self.pending)
        self.pending = 0

    def finish(self) -> bytes:
        self.pending += 1
        self._emit(0 if self.low < _QUARTER else 1)
        out = bytearray()
        for i in range(0, len(self.bits), 8):
            chunk = self.bits[i : i + 8]
            out.append(int("".join(map(str, chunk)).ljust(8, "0"), 2))
        # the decoder reads zeros after the end
        return bytes(out).rstrip(b"\x00")


class _Decoder:
    def __init__(self, data: bytes) -> None:
        self.data = data
        self.pos = 0
        self.low, self.high = 0, _TOP
        self.value = 0
        for _ in range(32):
            self.value = 2 * self.value + self._bit()

    def _bit(self) -> int:
        byte, bit = divmod(self.pos, 8)
        self.pos += 1
        if byte >= len(self.data):
            if byte > len(self.data) + 64:
                raise PackError("a coded text never ends")
            return 0
        return (self.data[byte] >> (7 - bit)) & 1

    def target(self, total: int) -> int:
        span = self.high - self.low + 1
        return ((self.value - self.low + 1) * total - 1) // span

    def take(self, start: int, size: int, total: int) -> None:
        span = self.high - self.low + 1
        self.high = self.low + span * (start + size) // total - 1
        self.low = self.low + span * start // total
        while True:
            if self.high < _HALF:
                pass
            elif self.low >= _HALF:
                self.low -= _HALF
                self.high -= _HALF
                self.value -= _HALF
            elif self.low >= _QUARTER and self.high < _HALF + _QUARTER:
                self.low -= _QUARTER
                self.high -= _QUARTER
                self.value -= _QUARTER
            else:
                break
            self.low, self.high = 2 * self.low, 2 * self.high + 1
            self.value = 2 * self.value + self._bit()


def _table(text: bytes) -> bytes | None:
    """The table's coding: letter pairs and a range coder; None for bytes that are no UTF-8."""
    try:
        chars = text.decode("utf-8")
    except UnicodeDecodeError:
        return None
    m = model()
    coder = _Encoder()
    before = END
    for symbol in [*chars, END]:
        pair = m.pairs.get(before)
        if pair is not None:
            if symbol in pair.counts:
                coder.code(pair.start[symbol], pair.counts[symbol], pair.total)
                before = symbol
                continue
            coder.code(pair.seen, pair.total - pair.seen, pair.total)
        single = m.single
        if symbol in single.counts:
            coder.code(single.start[symbol], single.counts[symbol], single.total)
        else:
            coder.code(single.seen, 1, single.total)
            coder.code(ord(symbol), 1, _CODE_POINTS)
        before = symbol
    return coder.finish()


def _read_table(data: bytes) -> bytes:
    m = model()
    coder = _Decoder(data)
    before = END
    out: list[str] = []
    while True:
        symbol: str | None = None
        pair = m.pairs.get(before)
        if pair is not None:
            symbol = pair.find(coder.target(pair.total))
            if symbol is not None:
                coder.take(pair.start[symbol], pair.counts[symbol], pair.total)
            else:
                coder.take(pair.seen, pair.total - pair.seen, pair.total)
        if symbol is None:
            single = m.single
            symbol = single.find(coder.target(single.total))
            if symbol is not None:
                coder.take(single.start[symbol], single.counts[symbol], single.total)
            else:
                coder.take(single.seen, 1, single.total)
                point = coder.target(_CODE_POINTS)
                coder.take(point, 1, _CODE_POINTS)
                if 0xD800 <= point <= 0xDFFF:
                    raise PackError("a coded text holds a surrogate")
                symbol = chr(point)
        if symbol == END:
            return "".join(out).encode("utf-8")
        if len(out) >= ax25.MAX_INFO:
            raise PackError("a coded text is longer than a frame holds")
        out.append(symbol)
        before = symbol


def _text(text: bytes) -> tuple[int, bytes]:
    """Return the coding and the bytes of the shortest of raw, the guaranteed coding and the table."""
    best = (_RAW, text)
    for coding, coded in ((_B95, _b95(text)), (_TABLE, _table(text))):
        if coded is not None and len(coded) < len(best[1]):
            best = (coding, coded)
    return best


def _read_text(coding: int, data: bytes) -> bytes:
    if coding == _RAW:
        return data
    if coding == _B95:
        return _read_b95(data)
    if coding == _TABLE:
        return _read_table(data)
    raise PackError(f"text coding {coding} is unknown")


# ---- messages


def _addressee(field: bytes) -> ax25.Address | None:
    """Return the addressee of a message as a call that packs back to the same nine bytes, else None."""
    try:
        text = field.decode("ascii").rstrip(" ")
    except UnicodeDecodeError:
        return None
    call, dash, number = text.rpartition("-")
    if not dash:
        call, number = text, "0"
    if not number.isdigit() or str(int(number)) != number or (dash and number == "0"):
        return None
    try:
        address = ax25.Address(call, int(number))
    except ax25.Ax25Error:
        return None
    return address if str(address).ljust(_ADDRESSEE_LEN).encode("ascii") == field else None


def _id_index(text: bytes) -> int:
    if len(text) == 1:
        return _ID_CHARS.index(chr(text[0]))
    return len(_ID_CHARS) + _ID_CHARS.index(chr(text[0])) * len(_ID_CHARS) + _ID_CHARS.index(chr(text[1]))


def _id_text(index: int) -> bytes:
    if index < len(_ID_CHARS):
        return _ID_CHARS[index].encode()
    first, second = divmod(index - len(_ID_CHARS), len(_ID_CHARS))
    return (_ID_CHARS[first] + _ID_CHARS[second]).encode()


def _number(text: bytes) -> tuple[bytes, int] | None:
    """Return the text before a trailing `{id`, `{id}` or `{id}AA` and the number's value, or None."""
    found = _NUMBER.search(text)
    if found is None:
        return None
    ident, closed, reply = found.groups()
    replies = 0 if closed is None else 1 if not reply else 2 + _id_index(reply)
    return text[: found.start()], replies * _IDS + _id_index(ident)


def _number_text(value: int) -> bytes:
    replies, ident = divmod(value, _IDS)
    if replies >= _REPLIES:
        raise PackError(f"{value} is no message number")
    tail = b"" if replies == 0 else b"}" if replies == 1 else b"}" + _id_text(replies - 2)
    return b"{" + _id_text(ident) + tail


# ---- packets


def pack_packet(frame: ax25.Frame, cut: bool = False) -> bytes:
    """Return the packed bytes of one frame; `cut`: its path was cut, marked on the field after the cut."""
    out = bytearray()
    first = 0
    ours = frame.destination.call == TOCALL and frame.destination.ssid == 0
    if ours:
        first |= _OUR_TOCALL
    else:
        out += _call(frame.destination, 0)
    hops = frame.path
    out += _call(frame.source, (_CUT if cut and not hops else 0) | (_LAST if not hops else 0))
    for i, hop in enumerate(hops):
        flags = (_REPEATED if hop.repeated else 0) | (_LAST if i == len(hops) - 1 else 0)
        out += _call(hop, flags | (_CUT if cut and i == 0 else 0))
    if frame.control != ax25.UI_CONTROL or frame.pid != ax25.PID_NO_LAYER3:
        first |= _NOT_UI
        out.append(frame.control)
        if frame.control & ax25.UI_MASK == ax25.UI_CONTROL:
            out.append(frame.pid)
    info = frame.info
    kind = _PLAIN
    if info[:1] == b":" and info[10:11] == b":" and (addressee := _addressee(info[1:10])) is not None:
        out += _call(addressee, 0)
        info = info[11:]
        kind = _MESSAGE
        if (numbered := _number(info)) is not None:
            info, value = numbered
            kind = _NUMBER2 if value < 1 << 16 else _NUMBER3
            out += value.to_bytes(2 if kind == _NUMBER2 else 3, "big")
    coding, coded = _text(info)
    return bytes([first | kind << 2 | coding]) + bytes(out) + coded


def _read_addresses(first: int, data: bytes) -> tuple[ax25.Address, ax25.Address, list[ax25.Address], bool, int]:
    pos = 1
    if first & _OUR_TOCALL:
        destination = ax25.Address(TOCALL)
    else:
        call, flags, pos = _read_call(data, pos)
        if flags & ~_SSID:
            raise PackError("the destination has flags")
        destination = _address(call, flags)
    call, flags, pos = _read_call(data, pos)
    if flags & _REPEATED:
        raise PackError("the source is marked repeated")
    source = _address(call, flags)
    cut = bool(flags & _CUT)
    hops: list[ax25.Address] = []
    last = bool(flags & _LAST)
    while not last:
        if len(hops) == ax25.MAX_PATH:
            raise PackError(f"more than {ax25.MAX_PATH} digipeaters")
        call, flags, pos = _read_call(data, pos)
        hops.append(_address(call, flags, bool(flags & _REPEATED)))
        cut = cut or bool(flags & _CUT)
        last = bool(flags & _LAST)
    return destination, source, hops, cut, pos


def _read_control(first: int, data: bytes, pos: int) -> tuple[int, int, int]:
    control, pid = ax25.UI_CONTROL, ax25.PID_NO_LAYER3
    if first & _NOT_UI:
        if pos >= len(data):
            raise PackError("the control byte is missing")
        control = data[pos]
        pos += 1
        if control & ax25.UI_MASK == ax25.UI_CONTROL:
            if pos >= len(data):
                raise PackError("the PID is missing")
            pid = data[pos]
            pos += 1
    return control, pid, pos


def _read_message(kind: int, data: bytes, pos: int) -> tuple[bytes, bytes, int]:
    """The addressee before the text and the message number after it, of a packed message."""
    if kind == _PLAIN:
        return b"", b"", pos
    call, flags, pos = _read_call(data, pos)
    if flags & ~_SSID:
        raise PackError("the addressee has flags")
    head = b":" + str(_address(call, flags)).ljust(_ADDRESSEE_LEN).encode("ascii") + b":"
    tail = b""
    if kind in (_NUMBER2, _NUMBER3):
        size = 2 if kind == _NUMBER2 else 3
        if pos + size > len(data):
            raise PackError("the message number is cut short")
        tail = _number_text(int.from_bytes(data[pos : pos + size], "big"))
        pos += size
    return head, tail, pos


def unpack_packet(data: bytes) -> Packed:
    if not data:
        raise PackError("an empty packet")
    first = data[0]
    if first & _KIND_SPARE:
        raise PackError("a spare bit of the packet is set")
    destination, source, hops, cut, pos = _read_addresses(first, data)
    control, pid, pos = _read_control(first, data, pos)
    head, tail, pos = _read_message((first & _KIND) >> 2, data, pos)
    info = head + _read_text(first & _CODING, data[pos:]) + tail
    try:
        frame = ax25.Frame(destination, source, tuple(hops), control, pid, info)
        ax25.encode(frame)
    except ax25.Ax25Error as e:
        raise PackError(str(e)) from None
    return Packed(frame, cut)


def pack(packets: Sequence[Packed]) -> bytes:
    """Return one packed frame holding the packets in order; PackError if they cannot be packed."""
    if not 1 <= len(packets) <= MAX_PACKETS:
        raise PackError(f"a packed frame holds 1 to {MAX_PACKETS} packets")
    out = bytearray([MARK | VERSION << 1 | (len(packets) - 1) << 4])
    for one in packets:
        body = pack_packet(one.frame, one.cut)
        if len(body) > MAX_PACKED:
            raise PackError(f"a packed packet of {len(body)} bytes is longer than {MAX_PACKED}")
        out += bytes([len(body)]) + body
    return bytes(out)


def unpack(data: bytes) -> list[Packed]:
    """Return the packets of a packed frame in order; PackError if it is none this NeoAPRS reads."""
    if not is_packed(data):
        raise PackError("not a packed frame")
    header = data[0]
    if header & _HEADER_SPARE:
        raise PackError("a spare bit of the frame is set")
    if (version := (header >> 1) & 0x07) != VERSION:
        raise PackError(f"packing version {version} is unknown")
    count = ((header >> 4) & 0x03) + 1
    out: list[Packed] = []
    pos = 1
    for _ in range(count):
        if pos >= len(data):
            raise PackError("the frame ends before its packets do")
        size = data[pos]
        body = data[pos + 1 : pos + 1 + size]
        if len(body) != size:
            raise PackError("a packet is cut short")
        out.append(unpack_packet(body))
        pos += 1 + size
    if pos != len(data):
        raise PackError(f"{len(data) - pos} bytes after the last packet")
    return out


def packed_size(packets: Sequence[Packed]) -> int:
    return 1 + sum(1 + len(pack_packet(p.frame, p.cut)) for p in packets)


# ---- fitting a frame to the radio


@dataclass(frozen=True)
class Fit:
    """How a frame goes on the radio: as itself (`raw`, `packed` False) or packed, its path cut or not."""

    packet: Packed
    packed: bool
    size: int
    raw: bytes


def fit(raw: bytes, frame: ax25.Frame, most: int, cut: bool = False) -> Fit | None:
    """Return how the frame fits `most` bytes: plain; else packed; else packed with the path's oldest used
    calls dropped, as few as needed. None if nothing fits. A frame whose path was `cut` before goes packed, to
    keep its mark."""
    if len(raw) <= most and not cut:
        return Fit(Packed(frame), False, len(raw), raw)
    used = next((i for i, hop in enumerate(frame.path) if not hop.repeated), len(frame.path))
    for dropped in range(used + 1):
        one = Packed(replace(frame, path=frame.path[dropped:]), cut or dropped > 0)
        try:
            size = packed_size([one])
        except PackError:
            return None
        if size <= most:
            return Fit(one, True, size, raw)
    return None


def fits_together(fits: Sequence[Fit], most: int) -> bool:
    try:
        return packed_size([f.packet for f in fits]) <= most
    except PackError:
        return False


def air_bytes(fits: Sequence[Fit]) -> bytes:
    """Return the bytes that go to the modem: a lone plain frame as it is, else one packed frame."""
    if len(fits) == 1 and not fits[0].packed:
        return fits[0].raw
    return pack([f.packet for f in fits])


def air_size(raw: bytes, frame: ax25.Frame) -> int:
    """Return the bytes the frame takes on a packing radio: plain, or packed when that is shorter."""
    try:
        return min(len(raw), packed_size([Packed(frame)]))
    except PackError:
        return len(raw)
