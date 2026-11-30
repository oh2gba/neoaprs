"""A KISS frame from a radio that came damaged: it cannot be a whole AX.25 UI frame as it came.

Zeros in a call or in the information field, an address field that never ends, a frame that stops
before its control byte or PID, and a frame whose KISS command byte is no data frame (its start was
lost) are damaged. A whole frame whose APRS cannot be read is not.
"""

from . import ax25, kiss

_ADDRESSES_MAX = 2 + ax25.MAX_PATH
START_MISSING = "its start is missing"


def _address_field(data: bytes) -> tuple[int | None, bool, int | None]:
    """Return where the address field ends (None: it does not), whether the frame stops inside it,
    and the offset of the first zero byte in a call."""
    zero: int | None = None
    for index in range(_ADDRESSES_MAX):
        start = index * ax25.ADDRESS_LEN
        chunk = data[start : start + ax25.ADDRESS_LEN]
        if zero is None and 0 in chunk[:6]:
            zero = start + chunk.index(0)
        if len(chunk) < ax25.ADDRESS_LEN:
            return None, True, zero
        if chunk[6] & 0x01:
            return start + ax25.ADDRESS_LEN, False, zero
    return None, False, zero


def damage(frame: kiss.KissFrame) -> str:
    """Return how the frame came damaged ("cut short after 11 bytes"), or "" for a whole one."""
    if frame.command != 0:
        return START_MISSING
    data = frame.payload
    end, cut, zero = _address_field(data)
    ui = end is not None and len(data) > end and data[end] & ax25.UI_MASK == ax25.UI_CONTROL
    if zero is None and ui and end is not None and (found := data.find(0, end + 2)) >= 0:
        zero = found
    if zero is not None:
        return f"zeros from byte {zero + 1} of {len(data)}"
    if cut or (end is not None and (len(data) <= end or (ui and len(data) == end + 1))):
        return f"cut short after {len(data)} bytes"
    if end is None:
        return "its address field does not end"
    return ""
